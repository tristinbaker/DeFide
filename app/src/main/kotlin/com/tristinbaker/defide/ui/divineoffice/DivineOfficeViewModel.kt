package com.tristinbaker.defide.ui.divineoffice

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.tristinbaker.defide.data.model.DivineOffice
import com.tristinbaker.defide.data.model.DivineOfficeCalendar
import com.tristinbaker.defide.data.model.DivineOfficePsalm
import com.tristinbaker.defide.data.preferences.AppRite
import com.tristinbaker.defide.data.preferences.UserPreferencesRepository
import com.tristinbaker.defide.data.preferences.language
import com.tristinbaker.defide.data.repository.DivineOfficeRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import com.tristinbaker.defide.data.divineoffice.LiturgicalSeason
import com.tristinbaker.defide.data.divineoffice.Martyrology
import com.tristinbaker.defide.data.divineoffice.PaschalAlleluia
import java.time.LocalDate
import javax.inject.Inject

/** Office types of the little hours, as stored in divine_office.office_type. */
val LITTLE_HOURS = listOf("Prime", "Terce", "Sext", "None")

/** Lays a seasonal override row's non-null texts over a ferial little hour. */
private fun DivineOffice.overlaidWith(season: DivineOffice) = copy(
    invitatorium = season.invitatorium ?: invitatorium,
    hymn = season.hymn ?: hymn,
    capitulum = season.capitulum ?: capitulum,
    responsory1 = season.responsory1 ?: responsory1,
    versus = season.versus ?: versus,
    lectio1 = season.lectio1 ?: lectio1,
    matinsAntiphon = season.matinsAntiphon ?: matinsAntiphon,
)

/** Applies the seasonal overrides for the hour's type, in order. */
private fun DivineOffice.withSeason(overrides: List<DivineOffice>) =
    overrides.filter { it.officeType == officeType }.fold(this) { office, season -> office.overlaidWith(season) }

/** Lays a feast's or temporal day's proper texts over the hour, taking on its identity. */
private fun DivineOffice.withProper(proper: DivineOffice) = overlaidWith(proper).copy(
    id = proper.id,
    file = proper.file,
    fileType = proper.fileType,
    title = proper.title,
    psalmDay = proper.psalmDay ?: psalmDay,
)

private fun DivineOffice.withPaschalAlleluias(): DivineOffice {
    val latin = language == "la"
    return copy(
        responsory1 = responsory1?.let { PaschalAlleluia.responsory(it, latin) },
        versus = versus?.let { PaschalAlleluia.versicle(it, latin) },
    )
}

/**
 * Groups offices available for a date into the canonical offices of the day.
 *
 * Matins       – office_type = "Matins" (NULL rows are folded in too)
 * Laudes       – office_type = "Laudes"
 * Prime…None   – office_type = "Prime", "Terce", "Sext", "None" (ferial rows only for now)
 * Vespera      – office_type = "Vespers" or "Vespera"
 * Completorium – office_type = "Completorium" or "Compline"
 */
data class DayOffices(
    val calendarEntry: DivineOfficeCalendar?,
    val matins: List<DivineOffice> = emptyList(),
    val laudes: List<DivineOffice> = emptyList(),
    val prime: List<DivineOffice> = emptyList(),
    val terce: List<DivineOffice> = emptyList(),
    val sext: List<DivineOffice> = emptyList(),
    val none: List<DivineOffice> = emptyList(),
    val vespera: List<DivineOffice> = emptyList(),
    val completorium: List<DivineOffice> = emptyList(),
    val hasData: Boolean = false,
)

@HiltViewModel
class DivineOfficeViewModel @Inject constructor(
    private val repository: DivineOfficeRepository,
    private val prefsRepository: UserPreferencesRepository,
) : ViewModel() {

    // ── Rite / language ──────────────────────────────────────────────────────
    // The DB language to query, derived from the user's rite preference.
    private val language: StateFlow<String> = prefsRepository.preferences
        .map { it.appRite.language }
        .stateIn(viewModelScope, SharingStarted.Eagerly, "en")

    /** Exposed for UI to determine content language for Traditional mode. */
    val currentRite: StateFlow<AppRite> = prefsRepository.preferences
        .map { it.appRite }
        .stateIn(viewModelScope, SharingStarted.Eagerly, AppRite.MODERN)

    // ── Shared state ──────────────────────────────────────────────────────────

    private val _selectedDate = MutableStateFlow(LocalDate.now())
    val selectedDate: StateFlow<LocalDate> = _selectedDate.asStateFlow()

    private val _dayOffices = MutableStateFlow(DayOffices(calendarEntry = null))
    val dayOffices: StateFlow<DayOffices> = _dayOffices.asStateFlow()

    private val _isLoading = MutableStateFlow(false)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    private var loadJob: Job? = null

    // ── Office reader state ───────────────────────────────────────────────────

    /** The office selected by the user to read. */
    private val _selectedOffice = MutableStateFlow<DivineOffice?>(null)
    val selectedOffice: StateFlow<DivineOffice?> = _selectedOffice.asStateFlow()

    /** The psalms for the selected office (based on day-of-week + office type). */
    private val _selectedPsalms = MutableStateFlow<List<DivineOfficePsalm>>(emptyList())
    val selectedPsalms: StateFlow<List<DivineOfficePsalm>> = _selectedPsalms.asStateFlow()

    /** Latin psalms for antiphons — used in Traditional mode. */
    private val _selectedPsalmsLatin = MutableStateFlow<List<DivineOfficePsalm>>(emptyList())
    val selectedPsalmsLatin: StateFlow<List<DivineOfficePsalm>> = _selectedPsalmsLatin.asStateFlow()

    /** Latin office (for hymn + prayer fields in Traditional mode). */
    private val _selectedOfficeLatin = MutableStateFlow<DivineOffice?>(null)
    val selectedOfficeLatin: StateFlow<DivineOffice?> = _selectedOfficeLatin.asStateFlow()

    // ── Init ─────────────────────────────────────────────────────────────────

    init {
        // Re-load whenever the language changes (user toggled rite setting)
        viewModelScope.launch {
            language.collect { lang ->
                loadForDate(_selectedDate.value, lang)
            }
        }
    }

    // ── Date navigation ──────────────────────────────────────────────────────

    fun goToPreviousDay() = setDate(_selectedDate.value.minusDays(1))

    fun goToNextDay() = setDate(_selectedDate.value.plusDays(1))

    fun setDate(date: LocalDate) {
        _selectedDate.value = date
        _selectedOffice.value = null
        _selectedPsalms.value = emptyList()
        loadForDate(date, language.value)
    }

    fun showDatePicker(): Boolean = true  // caller opens system date picker; then calls setDate

    // ── Office selection ──────────────────────────────────────────────────────

    /**
     * dayOfWeek: 0=Sunday … 6=Saturday (Java LocalDate convention).
     * Psalmi major.txt: Day0 = Sunday, Day1 = Monday … Day6 = Saturday.
     * They match perfectly — no conversion needed.
     */
    private val dayOfWeek: Int get() = _selectedDate.value.dayOfWeek.value % 7

    fun selectOffice(office: DivineOffice) {
        // Terce, Sext and None take the collect of the day, which is the one said at Lauds.
        _selectedOffice.value = if (office.officeType in LITTLE_HOURS && office.officeType != "Prime" && office.oratio.isNullOrBlank()) {
            office.copy(oratio = dayCollect(_dayOffices.value.laudes, office.file))
        } else office
        // Little hours of I class feasts and Sundays may take the Sunday psalms.
        val psalmDay = if (office.officeType in LITTLE_HOURS) office.psalmDay ?: dayOfWeek else dayOfWeek
        viewModelScope.launch {
            val lang = language.value
            val rite = currentRite.value
            // officeType from DB: "Laudes", "Vespers", "Matins", "Completorium"
            // Psalm rows use "Compline" instead of "Completorium"
            val rawOt = office.officeType?.takeIf { it.isNotBlank() } ?: "Laudes"
            val ot = if (rawOt == "Completorium") "Compline" else rawOt

            // Load English psalms (hymns/psalms/readings).
            _selectedPsalms.value = repository.getFerialPsalms(psalmDay, ot, lang)

            // In Traditional mode, also load Latin psalms for antiphons and Latin office for hymn/prayers.
            if (rite == AppRite.TRADITIONAL) {
                _selectedPsalmsLatin.value = repository.getFerialPsalmsLatin(psalmDay, ot)
                // Fetch Latin version of the same office for hymn + antiphons + oratio
                val laOffices = repository.getOfficesByFilesLatin(
                    listOfNotNull(_dayOffices.value.calendarEntry?.temporaFile, _dayOffices.value.calendarEntry?.sanctiFile, _dayOffices.value.calendarEntry?.communeFile)
                )
                _selectedOfficeLatin.value = if (office.officeType in LITTLE_HOURS) {
                    composeLittleHours(_selectedDate.value, "la", _dayOffices.value.calendarEntry?.sanctiFile)
                        .find { it.officeType == office.officeType && it.file == office.file }
                        ?.let { it.copy(oratio = it.oratio ?: dayCollect(laOffices.filter { o -> o.officeType == "Laudes" }, it.file)) }
                } else laOffices.find {
                    it.officeType == office.officeType ||
                    (office.officeType == null && it.officeType == null)
                }
            } else {
                _selectedPsalmsLatin.value = emptyList()
                _selectedOfficeLatin.value = null
            }
        }
    }

    /**
     * The day's collect from its Lauds: that of the same office when it has one, otherwise a
     * feast or season over the ferial psalter row.
     */
    private fun dayCollect(laudes: List<DivineOffice>, file: String? = null): String? =
        laudes.firstOrNull { it.file == file && !it.oratio.isNullOrBlank() }?.oratio
            ?: laudes.sortedBy { it.file.startsWith("ferial/") }.firstOrNull { !it.oratio.isNullOrBlank() }?.oratio

    /**
     * The little hours for [date]: the weekday's psalter row, with the season's texts and then each
     * proper office's (the temporal day first, then the saint's) laid over it. One office per proper,
     * or the psalter office alone when the day has none.
     */
    private suspend fun composeLittleHours(date: LocalDate, lang: String, sanctiFile: String?): List<DivineOffice> {
        val dow = date.dayOfWeek.value % 7
        val ferialFile = "ferial/$dow"
        val seasonFiles = LiturgicalSeason.littleHourOverlayFiles(date)
        val properFiles = listOfNotNull(LiturgicalSeason.temporaFile(date)?.let { "tempora/$it" }, sanctiFile).distinct()
        val allRows = repository.getOfficesByFiles(listOf(ferialFile) + seasonFiles + properFiles, lang)
        val rows = allRows.filter { it.officeType in LITTLE_HOURS }
        // Terce, Sext and None of a proper office say the collect of its Lauds.
        val properCollects = allRows.filter { it.officeType == "Laudes" && it.file in properFiles && !it.oratio.isNullOrBlank() }
            .associate { it.file to it.oratio }
        val overrides = seasonFiles.flatMap { f -> rows.filter { it.file == f } }
        val paschal = LiturgicalSeason.isPaschaltide(date)
        val martyrology = martyrologyFor(date, lang)
        return LITTLE_HOURS.flatMap { type ->
            val base = rows.find { it.file == ferialFile && it.officeType == type }?.withSeason(overrides)
                ?: return@flatMap emptyList()
            val propers = properFiles.mapNotNull { f -> rows.find { it.file == f && it.officeType == type } }
            (if (propers.isEmpty()) listOf(base) else propers.map { base.withProper(it) })
                .map { if (type != "Prime" && it.oratio == null) it.copy(oratio = properCollects[it.file]) else it }
                .map { if (paschal) it.withPaschalAlleluias() else it }
                .map { if (type == "Prime") it.copy(martyrology = martyrology) else it }
        }
    }

    /** The Martyrology read at Prime on [date]; the Triduum's rubrics omit it. */
    private suspend fun martyrologyFor(date: LocalDate, lang: String): String? {
        if (LiturgicalSeason.temporaFile(date) in setOf("Quad6-4", "Quad6-5", "Quad6-6")) return null
        val read = date.plusDays(1)
        val dayKey = "%02d-%02d".format(read.monthValue, read.dayOfMonth)
        val mobileKey = Martyrology.mobileKey(date)
        val texts = repository.getMartyrology(listOfNotNull(dayKey, mobileKey, "conclusion"), lang)
        val entry = texts[dayKey] ?: return null
        return Martyrology.assemble(date, lang == "la", entry, mobileKey?.let { texts[it] }, texts["conclusion"])
    }

    fun clearSelection() {
        _selectedOffice.value = null
        _selectedOfficeLatin.value = null
        _selectedPsalms.value = emptyList()
        _selectedPsalmsLatin.value = emptyList()
    }

    // ── Data loading ─────────────────────────────────────────────────────────

    private fun loadForDate(date: LocalDate, lang: String) {
        loadJob?.cancel()
        loadJob = viewModelScope.launch {
            _isLoading.value = true

            val mmDd = "%02d-%02d".format(date.monthValue, date.dayOfMonth)
            val calendarEntry = repository.getCalendarEntry(mmDd, lang)
            val allOffices = repository.getAllOfficesForDate(date, lang)

            val matins = allOffices.filter {
                it.officeType == null || it.officeType == "Matins"
            }
            val laudes = allOffices.filter { it.officeType == "Laudes" }
            val littleHours = composeLittleHours(date, lang, calendarEntry?.sanctiFile).groupBy { it.officeType }
            val vespera = allOffices.filter {
                it.officeType == "Vespers" || it.officeType == "Vespera"
            }
            val completorium = allOffices.filter {
                it.officeType == "Completorium" || it.officeType == "Compline"
            }

            // If no offices found in sancti/tempora for this date, show whatever we have
            // (empty screens for pure-ferial days without sancti entries will be addressed
            // in a future enhancement that maps tempora ferial files by liturgical week)
            val hasAnyOffice = laudes.isNotEmpty() || vespera.isNotEmpty() || matins.isNotEmpty() || completorium.isNotEmpty()

            _dayOffices.value = DayOffices(
                calendarEntry = calendarEntry,
                matins = matins,
                laudes = laudes,
                prime = littleHours["Prime"].orEmpty(),
                terce = littleHours["Terce"].orEmpty(),
                sext = littleHours["Sext"].orEmpty(),
                none = littleHours["None"].orEmpty(),
                vespera = vespera,
                completorium = completorium,
                hasData = allOffices.isNotEmpty(),
            )
            _isLoading.value = false
        }
    }
}

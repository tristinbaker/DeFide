package com.tristinbaker.defide.data.divineoffice

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.Month
import java.time.temporal.ChronoUnit
import java.time.temporal.TemporalAdjusters

/**
 * Season of the 1962 Roman calendar, used to pick the seasonal texts of the little hours.
 * Keys match the "season/<key>" rows built by _compile_little_hours in compile_content.py,
 * and follow DivinumOfficium's gettempora() boundaries.
 */
object LiturgicalSeason {

    /** Override rows to lay over the ferial little hours for [date], in order of application. */
    fun littleHourOverlayFiles(date: LocalDate): List<String> = seasonKeys(date).map { "season/$it" }

    fun seasonKeys(date: LocalDate): List<String> {
        val easter = easterSunday(date.year)
        val christmas = LocalDate.of(date.year, Month.DECEMBER, 25)
        val firstAdvent = christmas.minusWeeks(4).with(TemporalAdjusters.nextOrSame(DayOfWeek.SUNDAY))
        val dow = date.dayOfWeek.value % 7  // 0 = Sunday

        return when {
            date >= firstAdvent && date < christmas -> {
                val week = (ChronoUnit.DAYS.between(firstAdvent, date) / 7 + 1).coerceAtMost(4)
                // Ferias of 17–23 December have their own antiphons.
                if (date.dayOfMonth in 17..23 && dow != 0) listOf("Adv$week", "Adv4-$dow") else listOf("Adv$week")
            }
            date.monthValue == 12 && date.dayOfMonth >= 25 -> listOf("Nat")
            date.monthValue == 1 && date.dayOfMonth <= 5 -> listOf("Nat")
            date.monthValue == 1 && date.dayOfMonth <= 13 -> listOf("Epi")
            date >= easter.minusDays(63) && date < easter.minusDays(42) -> listOf("Quadp")   // Septuagesima to Ash Wednesday week
            date >= easter.minusDays(42) && date < easter.minusDays(14) -> listOf("Quad")    // 1st to 4th Sunday of Lent
            date >= easter.minusDays(14) && date < easter -> listOf("Quad5")                // Passiontide and Holy Week
            date >= easter && date < easter.plusDays(39) -> listOf("Pasch")
            date >= easter.plusDays(39) && date < easter.plusDays(49) -> listOf("Asc")       // Ascension Thursday to Pentecost eve
            date >= easter.plusDays(49) && date < easter.plusDays(56) -> listOf("Pent")      // Pentecost week
            else -> emptyList()
        }
    }

    /** Seasons in which short responsories and versicles take alleluias. */
    fun isPaschaltide(date: LocalDate): Boolean = seasonKeys(date).any { it in setOf("Pasch", "Asc", "Pent") }

    /**
     * The temporal office for [date] as a DivinumOfficium Tempora file stem ("Adv2-0", "Pasc5-4",
     * "Pent01-4", …): season prefix, week number, weekday. Fixed-date days of Christmastide are
     * Sancti files and return null, except the Sunday within the octave and the Holy Name.
     */
    fun temporaFile(date: LocalDate): String? {
        val easter = easterSunday(date.year)
        val christmas = LocalDate.of(date.year, Month.DECEMBER, 25)
        val firstAdvent = christmas.minusWeeks(4).with(TemporalAdjusters.nextOrSame(DayOfWeek.SUNDAY))
        val septuagesima = easter.minusDays(63)
        val firstLent = easter.minusDays(42)
        val trinity = easter.plusDays(56)
        val epiphanyOne = LocalDate.of(date.year, Month.JANUARY, 6).with(TemporalAdjusters.next(DayOfWeek.SUNDAY))
        val dow = date.dayOfWeek.value % 7
        fun week(start: LocalDate) = (ChronoUnit.DAYS.between(start, date) / 7).toInt()

        return when {
            date >= firstAdvent && date < christmas -> "Adv${week(firstAdvent) + 1}-$dow"
            date.monthValue == 12 && date.dayOfMonth in 26..31 && dow == 0 -> "Nat1-0"
            date.monthValue == 1 && date.dayOfMonth in 2..5 -> {
                // Holy Name: the Sunday between 2 and 5 January, otherwise 2 January
                val sunday = (2..5).map { LocalDate.of(date.year, 1, it) }.firstOrNull { it.dayOfWeek == DayOfWeek.SUNDAY }
                if (date == (sunday ?: LocalDate.of(date.year, 1, 2))) "Nat2-0" else null
            }
            date >= epiphanyOne && date < septuagesima -> "Epi${week(epiphanyOne) + 1}-$dow"
            date >= septuagesima && date < firstLent -> "Quadp${week(septuagesima) + 1}-$dow"
            date >= firstLent && date < easter -> "Quad${week(firstLent) + 1}-$dow"
            date >= easter && date < trinity -> "Pasc${week(easter)}-$dow"
            date >= trinity && date < firstAdvent -> "Pent%02d-%d".format(week(trinity) + 1, dow)
            else -> null
        }
    }

    /** Gregorian Easter Sunday (anonymous Gregorian algorithm). */
    fun easterSunday(year: Int): LocalDate {
        val a = year % 19
        val b = year / 100
        val c = year % 100
        val d = b / 4
        val e = b % 4
        val f = (b + 8) / 25
        val g = (b - f + 1) / 3
        val h = (19 * a + b - d - g + 15) % 30
        val i = c / 4
        val k = c % 4
        val l = (32 + 2 * e + 2 * i - h - k) % 7
        val m = (a + 11 * h + 22 * l) / 451
        val month = (h + l - 7 * m + 114) / 31
        val day = (h + l - 7 * m + 114) % 31 + 1
        return LocalDate.of(year, month, day)
    }
}

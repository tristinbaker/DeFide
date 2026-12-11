package com.tristinbaker.defide.data.divineoffice

import java.time.LocalDate
import java.time.Month
import java.time.format.TextStyle
import java.util.Locale

/**
 * The Roman Martyrology as read at Prime: the entry for the following day, announced with the
 * day of the moon, with any movable feast inserted. Ported from DivinumOfficium's specprima.pl
 * (martyrologium, gregor); the texts come from the content database's martyrology table.
 */
object Martyrology {

    private val LATIN_ORDINALS = listOf(
        "prima", "secúnda", "tértia", "quarta", "quinta", "sexta", "séptima", "octáva",
        "nona", "décima", "undécima", "duodécima", "tértia décima", "quarta décima",
        "quinta décima", "sexta décima", "décima séptima", "duodevicésima", "undevicésima",
        "vicésima", "vicésima prima", "vicésima secúnda", "vicésima tértia", "vicésima quarta",
        "vicésima quinta", "vicésima sexta", "vicésima séptima", "vicésima octáva",
        "vicésima nona", "tricésima",
    )
    private val EPACTS = intArrayOf(29, 10, 21, 2, 13, 24, 5, 16, 27, 8, 19, 30, 11, 22, 3, 14, 25, 6, 17)

    /** Day of the ecclesiastical moon (1–30) on [date], by the Gregorian epact tables. */
    fun moonAge(date: LocalDate): Int {
        val year = date.year
        val golden = year % 19
        val lunations = mutableListOf(30, 29, 30, 29, 30, 29, 30, 29, 30, 29, 30, 29, 30, 100)
        lunations[12] = if (golden == 18) 29 else 30
        if (date.isLeapYear && date.monthValue > 2) lunations[1] = 30
        if (golden == 0) lunations.add(0, 30)
        if (golden == 8 || golden == 11) lunations.add(0, 30)
        // The leap day is counted as 24 February, as in the Martyrology itself.
        val day = if (date.isLeapYear && date.monthValue == 2 && date.dayOfMonth == 29) 24 else date.dayOfMonth
        val yearDay = LocalDate.of(year, date.monthValue, day).dayOfYear - 1
        var num = -EPACTS[golden] - 1
        var i = 0
        while (num < yearDay) {
            num += lunations[i]
            i++
        }
        num -= lunations[i - 1]
        return yearDay - num
    }

    private fun englishOrdinal(n: Int): String = n.toString() + when {
        n in 4..20 -> "th"
        n % 10 == 1 -> "st"
        n % 10 == 2 -> "nd"
        n % 10 == 3 -> "rd"
        else -> "th"
    }

    /** Movable-feast notice key ("mobile/…") read at Prime on [today], if any. */
    fun mobileKey(today: LocalDate): String? {
        // Christ the King, the last Sunday of October, is announced the day before.
        if (today.month == Month.OCTOBER && today.dayOfWeek.value == 6 && today.dayOfMonth in 24..30) return "mobile/10-DU"
        return LiturgicalSeason.temporaFile(today.plusDays(1))?.let { "mobile/$it" }
    }

    /**
     * Assembles the reading for Prime on [today] from the following day's [entry], an optional
     * movable-feast [mobile] notice and the closing [conclusion].
     */
    fun assemble(today: LocalDate, latin: Boolean, entry: String, mobile: String?, conclusion: String?): String {
        val read = today.plusDays(1)
        val moon = moonAge(read)
        val lines = entry.lines().toMutableList()
        if (latin) {
            lines[0] = "${lines[0]} Luna ${LATIN_ORDINALS[moon - 1]} Anno Dómini ${read.year}"
        } else {
            val month = read.month.getDisplayName(TextStyle.FULL, Locale.ENGLISH)
            val heading = "$month ${englishOrdinal(read.dayOfMonth)} ${read.year}, the ${englishOrdinal(moon)} day of the Moon,"
            val at = lines.indexOfFirst { Regex("^Up+on.*?$month[, ]*", RegexOption.IGNORE_CASE).containsMatchIn(it) }
            if (at >= 0) {
                lines[at] = lines[at].replaceFirst(Regex("^Up+on.*?$month[, ]*", RegexOption.IGNORE_CASE), "$heading ")
            } else {
                lines.addAll(0, listOf(heading, ""))
            }
        }
        // Easter Monday's notice opens the reading; others follow the date heading.
        if (mobile != null) {
            if (mobileKey(today) == "mobile/Pasc0-1") {
                lines.addAll(0, listOf(mobile, ""))
            } else {
                val gap = lines.indexOfFirst { it.isBlank() }.takeIf { it >= 0 } ?: lines.size
                lines.addAll(gap + 1, listOf(mobile, ""))
            }
        }
        return (lines + listOfNotNull(conclusion?.let { "\n$it" })).joinToString("\n").trim()
    }
}

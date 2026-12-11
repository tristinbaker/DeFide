package com.tristinbaker.defide.data.repository

import java.time.LocalDate

/**
 * A daily streak. When today isn't done yet, [days] still counts the run ending
 * yesterday so the streak doesn't drop to 0 until a day is actually missed.
 */
data class Streak(val days: Int, val doneToday: Boolean) {
    companion object {
        val NONE = Streak(0, false)

        fun fromDates(dates: Set<LocalDate>, today: LocalDate = LocalDate.now()): Streak {
            val doneToday = dates.contains(today)
            var streak = 0
            var day = if (doneToday) today else today.minusDays(1)
            while (dates.contains(day)) {
                streak++
                day = day.minusDays(1)
            }
            return Streak(streak, doneToday)
        }
    }
}

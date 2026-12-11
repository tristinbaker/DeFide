package com.tristinbaker.defide.data.divineoffice

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class MartyrologyTest {

    @Test
    fun paschalFullMoonFallsInTheWeekBeforeEaster() {
        // Easter is the Sunday after the 14th day of the ecclesiastical moon.
        for (year in 2020..2040) {
            val easter = LiturgicalSeason.easterSunday(year)
            val days = (1..7).map { easter.minusDays(it.toLong()) }
            assertTrue("luna xiv before Easter $year", days.any { Martyrology.moonAge(it) == 14 })
        }
    }

    @Test
    fun moonAdvancesDaily() {
        var date = LocalDate.of(2026, 1, 1)
        repeat(365) {
            val next = date.plusDays(1)
            val (a, b) = Martyrology.moonAge(date) to Martyrology.moonAge(next)
            assertTrue("$date $a -> $b", b == a + 1 || b == 1 || (b == a && next.monthValue == 2))
            date = next
        }
    }

    @Test
    fun englishHeadingAndMobileNotice() {
        // Read at Prime on 13 May 2026 (Wednesday): the Martyrology for Ascension Thursday.
        val today = LocalDate.of(2026, 5, 13)
        val moon = Martyrology.moonAge(today.plusDays(1))
        val text = Martyrology.assemble(
            today, latin = false,
            entry = "Upon the 14th day of May, were born into the better life:\n\nAt Rome, St. Boniface.",
            mobile = "On Mount Olivet, the Ascension of our Lord Jesus Christ.",
            conclusion = "V. And elsewhere many other holy martyrs.\nR. Thanks be to God.",
        )
        assertEquals("mobile/Pasc5-4", Martyrology.mobileKey(today))
        assertTrue(text, text.startsWith("May 14th 2026, the ${moon}"))
        assertTrue(text, text.contains("day of the Moon, were born into the better life:\n\nOn Mount Olivet"))
        assertTrue(text, text.endsWith("R. Thanks be to God."))
    }
}

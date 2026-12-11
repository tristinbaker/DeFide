package com.tristinbaker.defide.data.divineoffice

import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate

class LiturgicalSeasonTest {

    private fun keys(y: Int, m: Int, d: Int) = LiturgicalSeason.seasonKeys(LocalDate.of(y, m, d))

    @Test
    fun easterDates() {
        assertEquals(LocalDate.of(2024, 3, 31), LiturgicalSeason.easterSunday(2024))
        assertEquals(LocalDate.of(2025, 4, 20), LiturgicalSeason.easterSunday(2025))
        assertEquals(LocalDate.of(2026, 4, 5), LiturgicalSeason.easterSunday(2026))
        assertEquals(LocalDate.of(2027, 3, 28), LiturgicalSeason.easterSunday(2027))
    }

    @Test
    fun advent() {
        assertEquals(listOf<String>(), keys(2026, 11, 28))           // Saturday before Advent
        assertEquals(listOf("Adv1"), keys(2026, 11, 29))             // 1st Sunday of Advent
        assertEquals(listOf("Adv2"), keys(2026, 12, 10))
        assertEquals(listOf("Adv3"), keys(2026, 12, 13))
        assertEquals(listOf("Adv3", "Adv4-4"), keys(2026, 12, 17))   // Thursday 17 December
        assertEquals(listOf("Adv4"), keys(2026, 12, 20))             // Sunday keeps the Sunday set
        assertEquals(listOf("Adv4"), keys(2026, 12, 24))
    }

    @Test
    fun christmasAndEpiphany() {
        assertEquals(listOf("Nat"), keys(2026, 12, 25))
        assertEquals(listOf("Nat"), keys(2027, 1, 5))
        assertEquals(listOf("Epi"), keys(2027, 1, 6))
        assertEquals(listOf("Epi"), keys(2027, 1, 13))
        assertEquals(listOf<String>(), keys(2027, 1, 14))
    }

    @Test
    fun lentAndEaster2026() {
        // Easter 2026 is 5 April.
        assertEquals(listOf<String>(), keys(2026, 1, 31))
        assertEquals(listOf("Quadp"), keys(2026, 2, 1))     // Septuagesima
        assertEquals(listOf("Quadp"), keys(2026, 2, 18))    // Ash Wednesday
        assertEquals(listOf("Quad"), keys(2026, 2, 22))     // 1st Sunday of Lent
        assertEquals(listOf("Quad5"), keys(2026, 3, 22))    // Passion Sunday
        assertEquals(listOf("Quad5"), keys(2026, 4, 4))     // Holy Saturday
        assertEquals(listOf("Pasch"), keys(2026, 4, 5))
        assertEquals(listOf("Pasch"), keys(2026, 5, 13))    // Wednesday before Ascension
        assertEquals(listOf("Asc"), keys(2026, 5, 14))      // Ascension Thursday
        assertEquals(listOf("Pent"), keys(2026, 5, 24))     // Pentecost
        assertEquals(listOf("Pent"), keys(2026, 5, 30))
        assertEquals(listOf<String>(), keys(2026, 5, 31))   // Trinity Sunday
    }
}

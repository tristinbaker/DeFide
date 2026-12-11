package com.tristinbaker.defide.data.divineoffice

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.time.LocalDate

class TemporaAndAlleluiaTest {

    private fun tempora(y: Int, m: Int, d: Int) = LiturgicalSeason.temporaFile(LocalDate.of(y, m, d))

    @Test
    fun temporaFiles2026() {
        // Easter 2026 is 5 April; Advent begins 29 November.
        assertEquals("Adv2-4", tempora(2026, 12, 10))
        assertEquals("Adv3-0", tempora(2026, 12, 13))
        assertEquals("Nat1-0", tempora(2026, 12, 27))
        assertNull(tempora(2026, 12, 25))                 // Christmas Day is a Sancti office
        assertEquals("Quadp1-0", tempora(2026, 2, 1))     // Septuagesima
        assertEquals("Quadp3-3", tempora(2026, 2, 18))    // Ash Wednesday
        assertEquals("Quad1-0", tempora(2026, 2, 22))
        assertEquals("Quad6-0", tempora(2026, 3, 29))     // Palm Sunday
        assertEquals("Pasc0-0", tempora(2026, 4, 5))
        assertEquals("Pasc5-4", tempora(2026, 5, 14))     // Ascension
        assertEquals("Pasc7-0", tempora(2026, 5, 24))     // Pentecost
        assertEquals("Pent01-0", tempora(2026, 5, 31))    // Trinity Sunday
        assertEquals("Pent01-4", tempora(2026, 6, 4))     // Corpus Christi
        assertEquals("Pent02-5", tempora(2026, 6, 12))    // Sacred Heart
    }

    @Test
    fun christmastideSundays() {
        assertEquals("Epi1-0", tempora(2027, 1, 10))      // Holy Family: Sunday after Epiphany
        assertEquals("Nat2-0", tempora(2027, 1, 3))       // Holy Name: Sunday 2–5 January
        assertNull(tempora(2027, 1, 2))
        assertEquals("Nat2-0", tempora(2028, 1, 2))       // no such Sunday in 2028 (Jan 2 is Sunday)
        assertEquals("Nat2-0", tempora(2029, 1, 2))       // 2029: Sundays fall on 7th, so 2 January
    }

    @Test
    fun paschalResponsoryAndVersicle() {
        val resp = listOf(
            "R.br. Christe, Fili Dei vivi, * Miserére nobis.",
            "R. Christe, Fili Dei vivi, * Miserére nobis.",
            "V. Qui surrexísti a mórtuis.",
            "R. Miserére nobis.",
            "V. Glória Patri, et Fílio, * et Spirítui Sancto.",
            "R. Christe, Fili Dei vivi, * Miserére nobis.",
        ).joinToString("\n")
        assertEquals(
            listOf(
                "R.br. Christe, Fili Dei vivi, * Miserére nobis, allelúja, allelúja.",
                "R. Christe, Fili Dei vivi, * Miserére nobis, allelúja, allelúja.",
                "V. Qui surrexísti a mórtuis.",
                "R. Allelúja, allelúja.",
                "V. Glória Patri, et Fílio, * et Spirítui Sancto.",
                "R. Christe, Fili Dei vivi, * Miserére nobis, allelúja, allelúja.",
            ).joinToString("\n"),
            PaschalAlleluia.responsory(resp, latin = true),
        )
        assertEquals(
            "V. Arise, O Christ, and help us, alleluia.\nR. And deliver us, alleluia.",
            PaschalAlleluia.versicle("V. Arise, O Christ, and help us.\nR. And deliver us, alleluia.", latin = false),
        )
    }
}

package com.tristinbaker.defide.data.divineoffice

/**
 * Paschaltide alleluias for the little hours' short responsory and versicle, as DivinumOfficium's
 * horas.pl postprocess_short_resp does: a double alleluia on the responsory, "Alleluia, alleluia"
 * as the response to its verse, and a single alleluia on the versicle. Texts that already end in
 * alleluia are left alone, so applying this twice is harmless.
 */
object PaschalAlleluia {
    private val endsWithAlleluia = Regex("allel[uú][ij]a[.!]?\\s*$", RegexOption.IGNORE_CASE)

    private fun words(latin: Boolean) =
        if (latin) Triple("allelúja", "Allelúja, allelúja.", "Glória Patri") else Triple("alleluia", "Alleluia, alleluia.", "Glory be")

    private fun add(line: String, alleluia: String, double: Boolean): String {
        if (endsWithAlleluia.containsMatchIn(line)) return line
        val body = line.trimEnd().trimEnd('.', ',', ';', ':')
        return if (double) "$body, $alleluia, $alleluia." else "$body, $alleluia."
    }

    fun responsory(text: String, latin: Boolean): String {
        val (alleluia, duplex, gloria) = words(latin)
        var afterVerse = false
        return text.lines().joinToString("\n") { line ->
            when {
                line.startsWith("V.") && !line.removePrefix("V.").trim().startsWith(gloria) -> { afterVerse = true; line }
                line.startsWith("R.") && afterVerse -> { afterVerse = false; "R. $duplex" }
                line.startsWith("R") -> add(line, alleluia, double = true)
                else -> line
            }
        }
    }

    fun versicle(text: String, latin: Boolean): String {
        val (alleluia, _, _) = words(latin)
        return text.lines().joinToString("\n") { line ->
            if (line.startsWith("V.") || line.startsWith("R.")) add(line, alleluia, double = false) else line
        }
    }
}

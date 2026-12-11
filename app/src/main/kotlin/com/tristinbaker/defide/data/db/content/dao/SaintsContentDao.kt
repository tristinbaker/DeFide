package com.tristinbaker.defide.data.db.content.dao

import android.database.sqlite.SQLiteDatabase
import com.tristinbaker.defide.data.db.content.firstOrNull
import com.tristinbaker.defide.data.db.content.mapRows
import com.tristinbaker.defide.data.db.content.toSaint
import com.tristinbaker.defide.data.model.Saint
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class SaintsContentDao @Inject constructor(private val db: SQLiteDatabase) {

    // Languages without their own saint text (or saints not yet translated) fall back to English.
    private fun withEnglishFallback(where: String) = """
        SELECT * FROM saints WHERE language = ? AND $where
        UNION ALL
        SELECT * FROM saints e WHERE e.language = 'en' AND $where
            AND NOT EXISTS (SELECT 1 FROM saints t WHERE t.id = e.id AND t.language = ?)
        ORDER BY name
    """

    fun getAll(language: String = "en"): List<Saint> =
        db.rawQuery(withEnglishFallback("1"), arrayOf(language, language)).mapRows { toSaint() }

    fun getById(id: String, language: String = "en"): Saint? =
        db.rawQuery(
            "SELECT * FROM saints WHERE id = ? AND language IN (?, 'en') ORDER BY language = 'en' LIMIT 1",
            arrayOf(id, language),
        ).firstOrNull { toSaint() }

    fun getByCategory(category: String, language: String = "en"): List<Saint> =
        db.rawQuery(
            withEnglishFallback("category = ?"),
            arrayOf(language, category, category, language),
        ).mapRows { toSaint() }

    /** English feast dates by saint id, used to sort by feast in any language. */
    fun getEnglishFeastDates(): Map<String, String> =
        db.rawQuery("SELECT id, feast_date FROM saints WHERE language = 'en'", null)
            .mapRows { getString(0) to (getString(1) ?: "") }
            .toMap()
}

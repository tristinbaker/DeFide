package com.tristinbaker.defide.data.repository

import com.tristinbaker.defide.data.db.content.dao.BibleDao
import com.tristinbaker.defide.data.db.user.dao.BibleBookmarkDao
import com.tristinbaker.defide.data.db.user.dao.BibleChapterReadDao
import com.tristinbaker.defide.data.db.user.dao.BibleHighlightDao
import com.tristinbaker.defide.data.db.user.entity.BibleBookmarkEntity
import com.tristinbaker.defide.data.db.user.entity.BibleChapterReadEntity
import com.tristinbaker.defide.data.db.user.entity.BibleHighlightEntity
import com.tristinbaker.defide.data.model.Book
import com.tristinbaker.defide.data.model.Translation
import com.tristinbaker.defide.data.model.Verse
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class BibleRepository @Inject constructor(
    private val bibleDao: BibleDao,
    private val bookmarkDao: BibleBookmarkDao,
    private val highlightDao: BibleHighlightDao,
    private val chapterReadDao: BibleChapterReadDao,
) {
    suspend fun getTranslations(): List<Translation> =
        withContext(Dispatchers.IO) { bibleDao.getTranslations() }

    suspend fun getBooks(translationId: String): List<Book> =
        withContext(Dispatchers.IO) { bibleDao.getBooks(translationId) }

    suspend fun getBook(translationId: String, bookNumber: Int): Book? =
        withContext(Dispatchers.IO) { bibleDao.getBook(translationId, bookNumber) }

    suspend fun getChapterCount(bookId: Int): Int =
        withContext(Dispatchers.IO) { bibleDao.getChapterCount(bookId) }

    suspend fun getVerses(bookId: Int, chapter: Int): List<Verse> =
        withContext(Dispatchers.IO) { bibleDao.getVerses(bookId, chapter) }

    suspend fun getVerseOfDay(translationId: String): Pair<Verse, Book>? =
        withContext(Dispatchers.IO) {
            val epochDay = LocalDate.now().toEpochDay()
            val verse = bibleDao.getVerseOfDay(translationId, epochDay) ?: return@withContext null
            val book = bibleDao.getBookById(verse.bookId, translationId) ?: return@withContext null
            Pair(verse, book)
        }

    suspend fun getBookById(bookId: Int, translationId: String): Book? =
        withContext(Dispatchers.IO) { bibleDao.getBookById(bookId, translationId) }

    /** Loads verses by bookNumber + chapter, bypassing the books StateFlow. */
    suspend fun getVersesByBookNumber(translationId: String, bookNumber: Int, chapter: Int): Pair<Book, List<Verse>>? =
        withContext(Dispatchers.IO) {
            val book = bibleDao.getBook(translationId, bookNumber) ?: return@withContext null
            val verses = bibleDao.getVerses(book.id, chapter)
            Pair(book, verses)
        }

    suspend fun search(translationId: String, query: String): List<Verse> =
        withContext(Dispatchers.IO) { bibleDao.searchVerses(translationId, query) }

    // Bookmarks
    fun getBookmarks(): Flow<List<BibleBookmarkEntity>> = bookmarkDao.getAll()

    fun getBookmarksForBook(
        translationId: String,
        bookNumber: Int,
    ): Flow<List<BibleBookmarkEntity>> = bookmarkDao.getForBook(translationId, bookNumber)

    suspend fun addBookmark(
        translationId: String,
        bookNumber: Int,
        chapter: Int,
        verse: Int,
        note: String? = null,
    ) = withContext(Dispatchers.IO) {
        bookmarkDao.insert(
            BibleBookmarkEntity(
                id = UUID.randomUUID().toString(),
                translationId = translationId,
                bookNumber = bookNumber,
                chapter = chapter,
                verse = verse,
                note = note,
                createdAt = System.currentTimeMillis(),
            )
        )
    }

    suspend fun deleteBookmark(id: String) =
        withContext(Dispatchers.IO) { bookmarkDao.delete(id) }

    // Highlights
    fun getAllHighlights(): Flow<List<BibleHighlightEntity>> = highlightDao.getAll()

    fun getHighlightsForVerse(verseId: Int): Flow<List<BibleHighlightEntity>> =
        highlightDao.getForVerse(verseId)

    suspend fun addHighlight(verseId: Int, color: String) =
        withContext(Dispatchers.IO) {
            highlightDao.deleteByVerseId(verseId)
            highlightDao.insert(
                BibleHighlightEntity(
                    id = UUID.randomUUID().toString(),
                    verseId = verseId,
                    color = color,
                    createdAt = System.currentTimeMillis(),
                )
            )
        }

    suspend fun removeHighlight(verseId: Int) =
        withContext(Dispatchers.IO) { highlightDao.deleteByVerseId(verseId) }

    suspend fun deleteHighlight(id: String) =
        withContext(Dispatchers.IO) { highlightDao.delete(id) }

    // Chapter read tracking
    fun getReadChapters(bookNumber: Int): Flow<List<Int>> =
        chapterReadDao.getReadChapters(bookNumber)

    suspend fun markChapterRead(bookNumber: Int, chapter: Int) =
        withContext(Dispatchers.IO) {
            chapterReadDao.markRead(BibleChapterReadEntity(bookNumber, chapter))
        }

    suspend fun unmarkChapterRead(bookNumber: Int, chapter: Int) =
        withContext(Dispatchers.IO) { chapterReadDao.unmarkRead(bookNumber, chapter) }

    suspend fun resetBookProgress(bookNumber: Int) =
        withContext(Dispatchers.IO) { chapterReadDao.resetBook(bookNumber) }

    fun getAllReadHistory(): Flow<List<BibleChapterReadEntity>> = chapterReadDao.getAll()

    companion object {
        fun computeBibleStreak(
            readHistory: List<BibleChapterReadEntity>,
            goalPerDay: Int,
        ): Streak {
            val zone = ZoneId.systemDefault()
            val byDate = readHistory
                .groupBy { Instant.ofEpochMilli(it.readAt).atZone(zone).toLocalDate() }
                .filterValues { it.size >= goalPerDay }
                .keys
            return Streak.fromDates(byDate)
        }
    }
}

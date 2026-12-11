#!/usr/bin/env python3
"""
compile_content.py — Builds defide_content.db from source JSON files.

Usage:
    python scripts/compile_content.py

Output:
    app/src/main/assets/databases/defide_content.db

Expected source layout:
    content/bible/dra/metadata.json
    content/bible/dra/books/<BookName>.json   (one per book, DR naming)
    content/bible/web-c/books/<BookName>.json (one per book, DR naming)
    content/prayers/prayers.json
    content/novenas/novenas.json
    content/catechism/ccc_paragraphs.json
"""

import json
import os
import re
import sqlite3
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT_DIR = os.path.join(REPO_ROOT, "content")
OUT_DB = os.path.join(REPO_ROOT, "app", "src", "main", "assets", "databases", "defide_content.db")

# ---------------------------------------------------------------------------
# Canonical Catholic book manifest
# Keys are the DR file names (without .json).
# Values: (book_number, testament, short_name, full_name)
# ---------------------------------------------------------------------------
BOOK_MANIFEST = {
    "Genesis":          (1,  "OT", "Gen",    "Genesis"),
    "Exodus":           (2,  "OT", "Ex",     "Exodus"),
    "Leviticus":        (3,  "OT", "Lev",    "Leviticus"),
    "Numbers":          (4,  "OT", "Num",    "Numbers"),
    "Deuteronomy":      (5,  "OT", "Deut",   "Deuteronomy"),
    "Josue":            (6,  "OT", "Josh",   "Joshua"),
    "Judges":           (7,  "OT", "Judg",   "Judges"),
    "Ruth":             (8,  "OT", "Ruth",   "Ruth"),
    "1 Kings":          (9,  "OT", "1 Sam",  "1 Samuel"),
    "2 Kings":          (10, "OT", "2 Sam",  "2 Samuel"),
    "3 Kings":          (11, "OT", "1 Kgs",  "1 Kings"),
    "4 Kings":          (12, "OT", "2 Kgs",  "2 Kings"),
    "1 Paralipomenon":  (13, "OT", "1 Chr",  "1 Chronicles"),
    "2 Paralipomenon":  (14, "OT", "2 Chr",  "2 Chronicles"),
    "1 Esdras":         (15, "OT", "Ezra",   "Ezra"),
    "2 Esdras":         (16, "OT", "Neh",    "Nehemiah"),
    "Tobias":           (17, "DC", "Tob",    "Tobit"),
    "Judith":           (18, "DC", "Jdt",    "Judith"),
    "Esther":           (19, "OT", "Esth",   "Esther"),
    "1 Machabees":      (20, "DC", "1 Mac",  "1 Maccabees"),
    "2 Machabees":      (21, "DC", "2 Mac",  "2 Maccabees"),
    "Job":              (22, "OT", "Job",    "Job"),
    "Psalms":           (23, "OT", "Ps",     "Psalms"),
    "Proverbs":         (24, "OT", "Prov",   "Proverbs"),
    "Ecclesiastes":     (25, "OT", "Eccl",   "Ecclesiastes"),
    "Canticles":        (26, "OT", "Song",   "Song of Songs"),
    "Wisdom":           (27, "DC", "Wis",    "Wisdom"),
    "Ecclesiasticus":   (28, "DC", "Sir",    "Sirach"),
    "Isaias":           (29, "OT", "Isa",    "Isaiah"),
    "Jeremias":         (30, "OT", "Jer",    "Jeremiah"),
    "Lamentations":     (31, "OT", "Lam",    "Lamentations"),
    "Baruch":           (32, "DC", "Bar",    "Baruch"),
    "Ezechiel":         (33, "OT", "Ezek",   "Ezekiel"),
    "Daniel":           (34, "OT", "Dan",    "Daniel"),
    "Osee":             (35, "OT", "Hos",    "Hosea"),
    "Joel":             (36, "OT", "Joel",   "Joel"),
    "Amos":             (37, "OT", "Amos",   "Amos"),
    "Abdias":           (38, "OT", "Obad",   "Obadiah"),
    "Jonas":            (39, "OT", "Jon",    "Jonah"),
    "Micheas":          (40, "OT", "Mic",    "Micah"),
    "Nahum":            (41, "OT", "Nah",    "Nahum"),
    "Habacuc":          (42, "OT", "Hab",    "Habakkuk"),
    "Sophonias":        (43, "OT", "Zeph",   "Zephaniah"),
    "Aggeus":           (44, "OT", "Hag",    "Haggai"),
    "Zacharias":        (45, "OT", "Zech",   "Zechariah"),
    "Malachias":        (46, "OT", "Mal",    "Malachi"),
    "Matthew":          (47, "NT", "Matt",   "Matthew"),
    "Mark":             (48, "NT", "Mark",   "Mark"),
    "Luke":             (49, "NT", "Luke",   "Luke"),
    "John":             (50, "NT", "John",   "John"),
    "Acts":             (51, "NT", "Acts",   "Acts"),
    "Romans":           (52, "NT", "Rom",    "Romans"),
    "1 Corinthians":    (53, "NT", "1 Cor",  "1 Corinthians"),
    "2 Corinthians":    (54, "NT", "2 Cor",  "2 Corinthians"),
    "Galatians":        (55, "NT", "Gal",    "Galatians"),
    "Ephesians":        (56, "NT", "Eph",    "Ephesians"),
    "Philippians":      (57, "NT", "Phil",   "Philippians"),
    "Colossians":       (58, "NT", "Col",    "Colossians"),
    "1 Thessalonians":  (59, "NT", "1 Thess","1 Thessalonians"),
    "2 Thessalonians":  (60, "NT", "2 Thess","2 Thessalonians"),
    "1 Timothy":        (61, "NT", "1 Tim",  "1 Timothy"),
    "2 Timothy":        (62, "NT", "2 Tim",  "2 Timothy"),
    "Titus":            (63, "NT", "Titus",  "Titus"),
    "Philemon":         (64, "NT", "Phlm",   "Philemon"),
    "Hebrews":          (65, "NT", "Heb",    "Hebrews"),
    "James":            (66, "NT", "Jas",    "James"),
    "1 Peter":          (67, "NT", "1 Pet",  "1 Peter"),
    "2 Peter":          (68, "NT", "2 Pet",  "2 Peter"),
    "1 John":           (69, "NT", "1 Jn",   "1 John"),
    "2 John":           (70, "NT", "2 Jn",   "2 John"),
    "3 John":           (71, "NT", "3 Jn",   "3 John"),
    "Jude":             (72, "NT", "Jude",   "Jude"),
    "Apocalypse":       (73, "NT", "Rev",    "Revelation"),
}


# ---------------------------------------------------------------------------
# NRSVCE book manifest
# Keys are the book names as they appear in nrsvce.json.
# Values: (book_number, testament, short_name, full_name, dr_name)
# book_numbers mirror the DRA manifest; extra DC-only books get 74-77.
# ---------------------------------------------------------------------------
NRSVCE_BOOK_MANIFEST = {
    # Old Testament
    "Genesis":           (1,  "OT", "Gen",       "Genesis",              "Genesis"),
    "Exodus":            (2,  "OT", "Ex",         "Exodus",               "Exodus"),
    "Leviticus":         (3,  "OT", "Lev",        "Leviticus",            "Leviticus"),
    "Numbers":           (4,  "OT", "Num",        "Numbers",              "Numbers"),
    "Deuteronomy":       (5,  "OT", "Deut",       "Deuteronomy",          "Deuteronomy"),
    "Joshua":            (6,  "OT", "Josh",       "Joshua",               "Joshua"),
    "Judges":            (7,  "OT", "Judg",       "Judges",               "Judges"),
    "Ruth":              (8,  "OT", "Ruth",       "Ruth",                 "Ruth"),
    "1 Samuel":          (9,  "OT", "1 Sam",      "1 Samuel",             "1 Samuel"),
    "2 Samuel":          (10, "OT", "2 Sam",      "2 Samuel",             "2 Samuel"),
    "1 Kings":           (11, "OT", "1 Kgs",      "1 Kings",              "1 Kings"),
    "2 Kings":           (12, "OT", "2 Kgs",      "2 Kings",              "2 Kings"),
    "1 Chronicles":      (13, "OT", "1 Chr",      "1 Chronicles",         "1 Chronicles"),
    "2 Chronicles":      (14, "OT", "2 Chr",      "2 Chronicles",         "2 Chronicles"),
    "Ezra":              (15, "OT", "Ezra",       "Ezra",                 "Ezra"),
    "Nehemiah":          (16, "OT", "Neh",        "Nehemiah",             "Nehemiah"),
    "Esther":            (19, "OT", "Esth",       "Esther",               "Esther"),
    "Job":               (22, "OT", "Job",        "Job",                  "Job"),
    "Psalms":            (23, "OT", "Ps",         "Psalms",               "Psalms"),
    "Proverbs":          (24, "OT", "Prov",       "Proverbs",             "Proverbs"),
    "Ecclesiastes":      (25, "OT", "Eccl",       "Ecclesiastes",         "Ecclesiastes"),
    "Song of Solomon":   (26, "OT", "Song",       "Song of Songs",        "Song of Solomon"),
    "Isaiah":            (29, "OT", "Isa",        "Isaiah",               "Isaiah"),
    "Jeremiah":          (30, "OT", "Jer",        "Jeremiah",             "Jeremiah"),
    "Lamentations":      (31, "OT", "Lam",        "Lamentations",         "Lamentations"),
    "Ezekiel":           (33, "OT", "Ezek",       "Ezekiel",              "Ezekiel"),
    "Daniel":            (34, "OT", "Dan",        "Daniel",               "Daniel"),
    "Hosea":             (35, "OT", "Hos",        "Hosea",                "Hosea"),
    "Joel":              (36, "OT", "Joel",       "Joel",                 "Joel"),
    "Amos":              (37, "OT", "Amos",       "Amos",                 "Amos"),
    "Obadiah":           (38, "OT", "Obad",       "Obadiah",              "Obadiah"),
    "Jonah":             (39, "OT", "Jon",        "Jonah",                "Jonah"),
    "Micah":             (40, "OT", "Mic",        "Micah",                "Micah"),
    "Nahum":             (41, "OT", "Nah",        "Nahum",                "Nahum"),
    "Habakkuk":          (42, "OT", "Hab",        "Habakkuk",             "Habakkuk"),
    "Zephaniah":         (43, "OT", "Zeph",       "Zephaniah",            "Zephaniah"),
    "Haggai":            (44, "OT", "Hag",        "Haggai",               "Haggai"),
    "Zechariah":         (45, "OT", "Zech",       "Zechariah",            "Zechariah"),
    "Malachi":           (46, "OT", "Mal",        "Malachi",              "Malachi"),
    # Deuterocanonical
    "Tobit":             (17, "DC", "Tob",        "Tobit",                "Tobit"),
    "Judith":            (18, "DC", "Jdt",        "Judith",               "Judith"),
    "Greek Esther":      (74, "DC", "Grk Esth",   "Greek Esther",         "Greek Esther"),
    "1 Maccabees":       (20, "DC", "1 Mac",      "1 Maccabees",          "1 Maccabees"),
    "2 Maccabees":       (21, "DC", "2 Mac",      "2 Maccabees",          "2 Maccabees"),
    "Wisdom":            (27, "DC", "Wis",        "Wisdom",               "Wisdom"),
    "Sirach":            (28, "DC", "Sir",        "Sirach",               "Sirach"),
    "Baruch":            (32, "DC", "Bar",        "Baruch",               "Baruch"),
    "Prayer Of Azariah": (75, "DC", "Pr Azar",    "Prayer of Azariah",    "Prayer Of Azariah"),
    "Susanna":           (76, "DC", "Sus",        "Susanna",              "Susanna"),
    "Bel And The Dragon":(77, "DC", "Bel",        "Bel and the Dragon",   "Bel And The Dragon"),
    # New Testament
    "Matthew":           (47, "NT", "Matt",       "Matthew",              "Matthew"),
    "Mark":              (48, "NT", "Mark",       "Mark",                 "Mark"),
    "Luke":              (49, "NT", "Luke",       "Luke",                 "Luke"),
    "John":              (50, "NT", "John",       "John",                 "John"),
    "Acts":              (51, "NT", "Acts",       "Acts",                 "Acts"),
    "Romans":            (52, "NT", "Rom",        "Romans",               "Romans"),
    "1 Corinthians":     (53, "NT", "1 Cor",      "1 Corinthians",        "1 Corinthians"),
    "2 Corinthians":     (54, "NT", "2 Cor",      "2 Corinthians",        "2 Corinthians"),
    "Galatians":         (55, "NT", "Gal",        "Galatians",            "Galatians"),
    "Ephesians":         (56, "NT", "Eph",        "Ephesians",            "Ephesians"),
    "Philippians":       (57, "NT", "Phil",       "Philippians",          "Philippians"),
    "Colossians":        (58, "NT", "Col",        "Colossians",           "Colossians"),
    "1 Thessalonians":   (59, "NT", "1 Thess",    "1 Thessalonians",      "1 Thessalonians"),
    "2 Thessalonians":   (60, "NT", "2 Thess",    "2 Thessalonians",      "2 Thessalonians"),
    "1 Timothy":         (61, "NT", "1 Tim",      "1 Timothy",            "1 Timothy"),
    "2 Timothy":         (62, "NT", "2 Tim",      "2 Timothy",            "2 Timothy"),
    "Titus":             (63, "NT", "Titus",      "Titus",                "Titus"),
    "Philemon":          (64, "NT", "Phlm",       "Philemon",             "Philemon"),
    "Hebrews":           (65, "NT", "Heb",        "Hebrews",              "Hebrews"),
    "James":             (66, "NT", "Jas",        "James",                "James"),
    "1 Peter":           (67, "NT", "1 Pet",      "1 Peter",              "1 Peter"),
    "2 Peter":           (68, "NT", "2 Pet",      "2 Peter",              "2 Peter"),
    "1 John":            (69, "NT", "1 Jn",       "1 John",               "1 John"),
    "2 John":            (70, "NT", "2 Jn",       "2 John",               "2 John"),
    "3 John":            (71, "NT", "3 Jn",       "3 John",               "3 John"),
    "Jude":              (72, "NT", "Jude",       "Jude",                 "Jude"),
    "Revelation":        (73, "NT", "Rev",        "Revelation",           "Revelation"),
}

# Superscript digits Unicode → strip from start of verse text
_SUPERSCRIPT_RE = re.compile(r'^[⁰¹²³⁴⁵⁶⁷⁸⁹]+\s*')


def _clean_nrsvce_verse(text: str) -> str:
    """Strip leading superscript verse number and normalize whitespace."""
    return _SUPERSCRIPT_RE.sub('', text).strip()


def _normalize_office_text(text: str | None) -> str | None:
    """Remove $ template markers and DivinumOfficium DSL noise from office text.

    Source files contain rubric markers like $Tu autem, $Per Dominum, $Deo gratias,
    $Qui tecum, $Oremus, $Amen, $Credo that should not appear in the rendered text.
    They also contain inline DSL directives (&Gloria, &psalm(...), &special(...))
    and chapter/verse markers (!Rom 13:12-13, leading "v."). All of these need to
    be cleaned before display.
    """
    if not text:
        return text
    import re
    # Strip full rubric phrases that source files include inline. These are
    # stand-alone rubric markers and should disappear entirely from the displayed text.
    for phrase in (
        "$Tu autem", "$Per Dominum", "$Per Dóminum", "$Deo gratias",
        "$Qui tecum", "$Oremus", "$Amen", "$Credo", "$Alleluia",
        "$Deus in adjutorium", "$Domine exaudi", "$Kyrie",
        "$Pater noster", "$Ave Maria", "$Converte nos",
    ):
        text = text.replace(phrase, "")
    # Strip $ prefix from single-word rubric markers: $Qui → Qui, $Per → Per, etc.
    text = re.sub(r'\$([A-Z][a-z]+)', r'\1', text)
    # Strip the leading "!" prefix from chapter/verse references like "!Rom 13:12-13"
    # but PRESERVE the reference text itself (the user wants to see "Rom 13:12-13").
    text = re.sub(r'!(?=[A-Z][a-z]+\s+\d+:\d+|\S+\.?\s*\d+\.?\s)', '', text)
    # Strip bare !Word markers like "!Sermo 7" or "!Serm. 2." (DivinumOfficium sermon refs)
    # that didn't get matched by the verse pattern above.
    text = re.sub(r'!\S+\.?\s*\d*\.?\s*', '', text)
    # Strip DivinumOfficium DSL directives: &Gloria, &psalm(...), &special(...),
    # &Alleluia, &pater_noster, etc. These are runtime placeholders, not displayable text.
    text = re.sub(r'&\w+(?:\([^)]*\))?', '', text)
    # Strip "v." verse marker at start of lines ("v. Fratres: ...").
    text = re.sub(r'(?m)^v\.\s*', '', text)
    # Strip DivinumOfficium @-reference substitution syntax: @file::s/SEARCH/REPLACE/
    # leaves stray $/: in the visible text when the @-ref was not resolved by the
    # source extractor. Remove these markers entirely.
    text = re.sub(r'\$/:?\S*', '', text)
    # Collapse leftover blank lines / extra whitespace
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    return text

def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        PRAGMA journal_mode=WAL;

        -- Bible
        CREATE TABLE IF NOT EXISTS translations (
            id      TEXT PRIMARY KEY,
            name    TEXT NOT NULL,
            language TEXT NOT NULL,
            license TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS books (
            id              INTEGER PRIMARY KEY,
            translation_id  TEXT NOT NULL,
            book_number     INTEGER NOT NULL,
            testament       TEXT NOT NULL,
            short_name      TEXT NOT NULL,
            full_name       TEXT NOT NULL,
            dr_name         TEXT NOT NULL,
            FOREIGN KEY (translation_id) REFERENCES translations(id)
        );

        CREATE TABLE IF NOT EXISTS verses (
            id      INTEGER PRIMARY KEY,
            book_id INTEGER NOT NULL,
            chapter INTEGER NOT NULL,
            verse   INTEGER NOT NULL,
            text    TEXT NOT NULL,
            FOREIGN KEY (book_id) REFERENCES books(id)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS verses_fts USING fts4(
            content="verses",
            text
        );

        -- Catechism
        CREATE TABLE IF NOT EXISTS ccc_sections (
            id      INTEGER PRIMARY KEY,
            part    INTEGER,
            section INTEGER,
            chapter INTEGER,
            article INTEGER,
            heading TEXT,
            body    TEXT NOT NULL
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS ccc_fts USING fts4(
            content="ccc_sections",
            heading, body
        );

        -- Baltimore Catechism
        CREATE TABLE IF NOT EXISTS baltimore_catechism (
            id       INTEGER PRIMARY KEY,
            number   INTEGER NOT NULL,
            lesson   INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer   TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_bc_lesson ON baltimore_catechism(lesson, number);

        -- Compendium of the Catechism
        CREATE TABLE IF NOT EXISTS compendium_catechism (
            id       INTEGER PRIMARY KEY,
            group_name TEXT,
            title     TEXT,
            number   INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer   TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_cc_group ON compendium_catechism(group_name);

        -- Prayers
        CREATE TABLE IF NOT EXISTS prayers (
            id       TEXT NOT NULL,
            language TEXT NOT NULL DEFAULT 'en',
            title    TEXT NOT NULL,
            body     TEXT NOT NULL,
            source   TEXT,
            category TEXT NOT NULL,
            PRIMARY KEY (id, language)
        );

        CREATE TABLE IF NOT EXISTS prayer_tags (
            prayer_id TEXT NOT NULL,
            language  TEXT NOT NULL DEFAULT 'en',
            tag       TEXT NOT NULL,
            PRIMARY KEY (prayer_id, language, tag)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS prayers_fts USING fts4(
            content="prayers",
            title, body
        );

        -- Novenas
        CREATE TABLE IF NOT EXISTS novenas (
            id          TEXT NOT NULL,
            language    TEXT NOT NULL DEFAULT 'en',
            title       TEXT NOT NULL,
            description TEXT,
            total_days  INTEGER NOT NULL DEFAULT 9,
            feast_day   TEXT,
            PRIMARY KEY (id, language)
        );

        CREATE TABLE IF NOT EXISTS novena_days (
            id         INTEGER PRIMARY KEY,
            novena_id  TEXT NOT NULL,
            language   TEXT NOT NULL DEFAULT 'en',
            day_number INTEGER NOT NULL,
            title      TEXT,
            body       TEXT NOT NULL
        );

        -- Rosary
        CREATE TABLE IF NOT EXISTS mysteries (
            id               TEXT NOT NULL,
            language         TEXT NOT NULL DEFAULT 'en',
            name             TEXT NOT NULL,
            traditional_days TEXT,
            PRIMARY KEY (id, language)
        );

        CREATE TABLE IF NOT EXISTS mystery_beads (
            id                 INTEGER PRIMARY KEY,
            mystery_id         TEXT NOT NULL,
            language           TEXT NOT NULL DEFAULT 'en',
            variant            TEXT NOT NULL DEFAULT 'dominican',
            position           INTEGER NOT NULL,
            prayer_id          TEXT,
            mystery_number     INTEGER,
            mystery_title      TEXT,
            mystery_scripture  TEXT,
            mystery_meditation TEXT
        );

        -- Saints
        CREATE TABLE IF NOT EXISTS saints (
            id         TEXT NOT NULL,
            language   TEXT NOT NULL DEFAULT 'en',
            name       TEXT NOT NULL,
            feast_date TEXT,
            short_bio  TEXT NOT NULL,
            full_bio   TEXT NOT NULL,
            patronage  TEXT,
            category   TEXT NOT NULL,
            rank       INTEGER,
            PRIMARY KEY (id, language)
        );

        CREATE INDEX IF NOT EXISTS idx_saints_language ON saints(language, name);
-- Divine Office
        CREATE TABLE IF NOT EXISTS divine_office_calendar (
            key           TEXT NOT NULL,
            language      TEXT NOT NULL,
            title         TEXT NOT NULL,
            rank          TEXT,
            grade         INTEGER NOT NULL DEFAULT 0,
            tempora_file  TEXT,
            sancti_file   TEXT,
            commune_file  TEXT,
            PRIMARY KEY (key, language)
        );

        CREATE TABLE IF NOT EXISTS divine_office (
            id          INTEGER PRIMARY KEY,
            file        TEXT NOT NULL,
            file_type   TEXT NOT NULL,
            language    TEXT NOT NULL DEFAULT 'la',
            title       TEXT NOT NULL,
            office_type TEXT,
            invitatorium TEXT,
            antiphon_1  TEXT, antiphon_2  TEXT, antiphon_3  TEXT,
            antiphon_4  TEXT, antiphon_5  TEXT, antiphon_6  TEXT,
            antiphon_7  TEXT, antiphon_8  TEXT, antiphon_9  TEXT,
            antiphon_vespera_1  TEXT, antiphon_vespera_2  TEXT, antiphon_vespera_3  TEXT,
            antiphon_vespera_4  TEXT, antiphon_vespera_5  TEXT, antiphon_vespera_6  TEXT,
            antiphon_vespera_7  TEXT, antiphon_vespera_8  TEXT, antiphon_vespera_9  TEXT,
            antiphon_vespera_10 TEXT, antiphon_vespera_11 TEXT, antiphon_vespera_12 TEXT,
            hymn        TEXT,
            lectio_1    TEXT, lectio_2    TEXT, lectio_3    TEXT,
            responsory_1 TEXT, responsory_2 TEXT, responsory_3 TEXT,
            versus      TEXT,
            preces      TEXT,
            capitulum   TEXT,
            oratio      TEXT,
            conclusio   TEXT,
            matins_antiphon TEXT,
            supplemental TEXT,
            psalm_day   INTEGER     -- little hours: weekday whose psalms to use (0 = Sunday); NULL = the date's
        );

        -- Roman Martyrology read at Prime: one row per day ("MM-DD"), movable-feast
        -- notices ("mobile/<Tempora key>", e.g. "mobile/Pasc5-4") and the closing
        -- formula ("conclusion"). Latin is the 1960 edition.
        CREATE TABLE IF NOT EXISTS martyrology (
            day      TEXT NOT NULL,
            language TEXT NOT NULL,
            text     TEXT NOT NULL,
            PRIMARY KEY (day, language)
        );

        CREATE TABLE IF NOT EXISTS divine_office_psalms (
            id          INTEGER PRIMARY KEY,
            day         INTEGER NOT NULL,
            office_type TEXT NOT NULL,
            language    TEXT NOT NULL DEFAULT 'la',
            antiphon    TEXT,
            psalms      TEXT NOT NULL,
            psalm_text  TEXT
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_divine_office_psalms_dedup
            ON divine_office_psalms(day, office_type, language);

        -- Indexes for fast chapter / book lookups
        CREATE INDEX IF NOT EXISTS idx_verses_book_chapter ON verses(book_id, chapter);
        CREATE INDEX IF NOT EXISTS idx_books_translation ON books(translation_id, book_number);
        CREATE INDEX IF NOT EXISTS idx_mystery_beads_mystery ON mystery_beads(mystery_id, language, variant, position);
        CREATE INDEX IF NOT EXISTS idx_novena_days_novena ON novena_days(novena_id, day_number);
    """)


# Starting book_id offsets per translation so IDs never collide across translations.
# DRA: 1–999, NRSVCE: 1001–1999, Vulgate: 2001–2999, Vulgate-ET: 3001–3999, WEB-C: 4001–4999
# Ave-Maria (PT): 5001–5999
_TRANSLATION_BOOK_ID_OFFSET = {
    "dra":        1,
    "vulgate":    2001,
    "vulgate-et": 3001,
    "web-c":      4001,
    "ave-maria":  5001,
    "porcap":     6001,
    "crampon":    7001,
    "rk1998":     8001,
    "platense":   9001,
    "sg":         10001,
    "martini":    11001,
}

# Portuguese display names for Ave-Maria, keyed by DR filename (no extension).
_PT_BOOK_NAMES = {
    "Genesis":          "Gênesis",
    "Exodus":           "Êxodo",
    "Leviticus":        "Levítico",
    "Numbers":          "Números",
    "Deuteronomy":      "Deuteronômio",
    "Josue":            "Josué",
    "Judges":           "Juízes",
    "Ruth":             "Rute",
    "1 Kings":          "I Samuel",
    "2 Kings":          "II Samuel",
    "3 Kings":          "I Reis",
    "4 Kings":          "II Reis",
    "1 Paralipomenon":  "I Crônicas",
    "2 Paralipomenon":  "II Crônicas",
    "1 Esdras":         "Esdras",
    "2 Esdras":         "Neemias",
    "Tobias":           "Tobias",
    "Judith":           "Judite",
    "Esther":           "Ester",
    "Job":              "Jó",
    "Psalms":           "Salmos",
    "1 Machabees":      "I Macabeus",
    "2 Machabees":      "II Macabeus",
    "Proverbs":         "Provérbios",
    "Ecclesiastes":     "Eclesiastes",
    "Canticles":        "Cântico dos Cânticos",
    "Wisdom":           "Sabedoria",
    "Ecclesiasticus":   "Eclesiástico",
    "Isaias":           "Isaías",
    "Jeremias":         "Jeremias",
    "Lamentations":     "Lamentações",
    "Baruch":           "Baruc",
    "Ezechiel":         "Ezequiel",
    "Daniel":           "Daniel",
    "Osee":             "Oséias",
    "Joel":             "Joel",
    "Amos":             "Amós",
    "Abdias":           "Abdias",
    "Jonas":            "Jonas",
    "Micheas":          "Miquéias",
    "Nahum":            "Naum",
    "Habacuc":          "Habacuc",
    "Sophonias":        "Sofonias",
    "Aggeus":           "Ageu",
    "Zacharias":        "Zacarias",
    "Malachias":        "Malaquias",
    "Matthew":          "São Mateus",
    "Mark":             "São Marcos",
    "Luke":             "São Lucas",
    "John":             "São João",
    "Acts":             "Atos dos Apóstolos",
    "Romans":           "Romanos",
    "1 Corinthians":    "I Coríntios",
    "2 Corinthians":    "II Coríntios",
    "Galatians":        "Gálatas",
    "Ephesians":        "Efésios",
    "Philippians":      "Filipenses",
    "Colossians":       "Colossenses",
    "1 Thessalonians":  "I Tessalonicenses",
    "2 Thessalonians":  "II Tessalonicenses",
    "1 Timothy":        "I Timóteo",
    "2 Timothy":        "II Timóteo",
    "Titus":            "Tito",
    "Philemon":         "Filêmon",
    "Hebrews":          "Hebreus",
    "James":            "São Tiago",
    "1 Peter":          "I São Pedro",
    "2 Peter":          "II São Pedro",
    "1 John":           "I São João",
    "2 John":           "II São João",
    "3 John":           "III São João",
    "Jude":             "São Judas",
    "Apocalypse":       "Apocalipse",
}


# European Portuguese display names for PorCap (Bíblia dos Capuchinhos).
# Key differences from pt-BR: Génesis, Deuteronómio, Crónicas, Filémon, etc.
_PORCAP_BOOK_NAMES = {
    "Genesis":          "Génesis",
    "Exodus":           "Êxodo",
    "Leviticus":        "Levítico",
    "Numbers":          "Números",
    "Deuteronomy":      "Deuteronómio",
    "Josue":            "Josué",
    "Judges":           "Juízes",
    "Ruth":             "Rute",
    "1 Kings":          "1 Samuel",
    "2 Kings":          "2 Samuel",
    "3 Kings":          "1 Reis",
    "4 Kings":          "2 Reis",
    "1 Paralipomenon":  "1 Crónicas",
    "2 Paralipomenon":  "2 Crónicas",
    "1 Esdras":         "Esdras",
    "2 Esdras":         "Neemias",
    "Tobias":           "Tobite",
    "Judith":           "Judite",
    "Esther":           "Ester",
    "Job":              "Job",
    "Psalms":           "Salmos",
    "1 Machabees":      "1 Macabeus",
    "2 Machabees":      "2 Macabeus",
    "Proverbs":         "Provérbios",
    "Ecclesiastes":     "Eclesiastes",
    "Canticles":        "Cântico dos Cânticos",
    "Wisdom":           "Sabedoria",
    "Ecclesiasticus":   "Eclesiástico",
    "Isaias":           "Isaías",
    "Jeremias":         "Jeremias",
    "Lamentations":     "Lamentações",
    "Baruch":           "Baruc",
    "Ezechiel":         "Ezequiel",
    "Daniel":           "Daniel",
    "Osee":             "Oseias",
    "Joel":             "Joel",
    "Amos":             "Amós",
    "Abdias":           "Abdias",
    "Jonas":            "Jonas",
    "Micheas":          "Miqueias",
    "Nahum":            "Naum",
    "Habacuc":          "Habacuc",
    "Sophonias":        "Sofonias",
    "Aggeus":           "Ageu",
    "Zacharias":        "Zacarias",
    "Malachias":        "Malaquias",
    "Matthew":          "Mateus",
    "Mark":             "Marcos",
    "Luke":             "Lucas",
    "John":             "João",
    "Acts":             "Atos dos Apóstolos",
    "Romans":           "Romanos",
    "1 Corinthians":    "1 Coríntios",
    "2 Corinthians":    "2 Coríntios",
    "Galatians":        "Gálatas",
    "Ephesians":        "Efésios",
    "Philippians":      "Filipenses",
    "Colossians":       "Colossenses",
    "1 Thessalonians":  "1 Tessalonicenses",
    "2 Thessalonians":  "2 Tessalonicenses",
    "1 Timothy":        "1 Timóteo",
    "2 Timothy":        "2 Timóteo",
    "Titus":            "Tito",
    "Philemon":         "Filémon",
    "Hebrews":          "Hebreus",
    "James":            "Tiago",
    "1 Peter":          "1 Pedro",
    "2 Peter":          "2 Pedro",
    "1 John":           "1 João",
    "2 John":           "2 João",
    "3 John":           "3 João",
    "Jude":             "Judas",
    "Apocalypse":       "Apocalipse",
}


# Spanish display names for Platense (Straubinger), keyed by DR filename (no extension).
_ES_BOOK_NAMES = {
    "Genesis":          "Génesis",
    "Exodus":           "Éxodo",
    "Leviticus":        "Levítico",
    "Numbers":          "Números",
    "Deuteronomy":      "Deuteronomio",
    "Josue":            "Josué",
    "Judges":           "Jueces",
    "Ruth":             "Rut",
    "1 Kings":          "1 Samuel",
    "2 Kings":          "2 Samuel",
    "3 Kings":          "1 Reyes",
    "4 Kings":          "2 Reyes",
    "1 Paralipomenon":  "1 Crónicas",
    "2 Paralipomenon":  "2 Crónicas",
    "1 Esdras":         "Esdras",
    "2 Esdras":         "Nehemías",
    "Tobias":           "Tobías",
    "Judith":           "Judit",
    "Esther":           "Ester",
    "1 Machabees":      "1 Macabeos",
    "2 Machabees":      "2 Macabeos",
    "Job":              "Job",
    "Psalms":           "Salmos",
    "Proverbs":         "Proverbios",
    "Ecclesiastes":     "Eclesiastés",
    "Canticles":        "Cantar de los Cantares",
    "Wisdom":           "Sabiduría",
    "Ecclesiasticus":   "Eclesiástico",
    "Isaias":           "Isaías",
    "Jeremias":         "Jeremías",
    "Lamentations":     "Lamentaciones",
    "Baruch":           "Baruc",
    "Ezechiel":         "Ezequiel",
    "Daniel":           "Daniel",
    "Osee":             "Oseas",
    "Joel":             "Joel",
    "Amos":             "Amós",
    "Abdias":           "Abdías",
    "Jonas":            "Jonás",
    "Micheas":          "Miqueas",
    "Nahum":            "Nahúm",
    "Habacuc":          "Habacuc",
    "Sophonias":        "Sofonías",
    "Aggeus":           "Ageo",
    "Zacharias":        "Zacarías",
    "Malachias":        "Malaquías",
    "Matthew":          "San Mateo",
    "Mark":             "San Marcos",
    "Luke":             "San Lucas",
    "John":             "San Juan",
    "Acts":             "Hechos de los Apóstoles",
    "Romans":           "Romanos",
    "1 Corinthians":    "1 Corintios",
    "2 Corinthians":    "2 Corintios",
    "Galatians":        "Gálatas",
    "Ephesians":        "Efesios",
    "Philippians":      "Filipenses",
    "Colossians":       "Colosenses",
    "1 Thessalonians":  "1 Tesalonicenses",
    "2 Thessalonians":  "2 Tesalonicenses",
    "1 Timothy":        "1 Timoteo",
    "2 Timothy":        "2 Timoteo",
    "Titus":            "Tito",
    "Philemon":         "Filemón",
    "Hebrews":          "Hebreos",
    "James":            "Santiago",
    "1 Peter":          "1 Pedro",
    "2 Peter":          "2 Pedro",
    "1 John":           "1 Juan",
    "2 John":           "2 Juan",
    "3 John":           "3 Juan",
    "Jude":             "Judas",
    "Apocalypse":       "Apocalipsis",
}


# French display names for Crampon, keyed by DR filename (no extension).
_FR_BOOK_NAMES = {
    "Genesis":          "Genèse",
    "Exodus":           "Exode",
    "Leviticus":        "Lévitique",
    "Numbers":          "Nombres",
    "Deuteronomy":      "Deutéronome",
    "Josue":            "Josué",
    "Judges":           "Juges",
    "Ruth":             "Ruth",
    "1 Kings":          "1 Samuel",
    "2 Kings":          "2 Samuel",
    "3 Kings":          "1 Rois",
    "4 Kings":          "2 Rois",
    "1 Paralipomenon":  "1 Chroniques",
    "2 Paralipomenon":  "2 Chroniques",
    "1 Esdras":         "Esdras",
    "2 Esdras":         "Néhémie",
    "Tobias":           "Tobie",
    "Judith":           "Judith",
    "Esther":           "Esther",
    "1 Machabees":      "1 Maccabées",
    "2 Machabees":      "2 Maccabées",
    "Job":              "Job",
    "Psalms":           "Psaumes",
    "Proverbs":         "Proverbes",
    "Ecclesiastes":     "Ecclésiaste",
    "Canticles":        "Cantique des Cantiques",
    "Wisdom":           "Sagesse",
    "Ecclesiasticus":   "Siracide",
    "Isaias":           "Isaïe",
    "Jeremias":         "Jérémie",
    "Lamentations":     "Lamentations",
    "Baruch":           "Baruch",
    "Ezechiel":         "Ézéchiel",
    "Daniel":           "Daniel",
    "Osee":             "Osée",
    "Joel":             "Joël",
    "Amos":             "Amos",
    "Abdias":           "Abdias",
    "Jonas":            "Jonas",
    "Micheas":          "Michée",
    "Nahum":            "Nahoum",
    "Habacuc":          "Habacuc",
    "Sophonias":        "Sophonie",
    "Aggeus":           "Aggée",
    "Zacharias":        "Zacharie",
    "Malachias":        "Malachie",
    "Matthew":          "Matthieu",
    "Mark":             "Marc",
    "Luke":             "Luc",
    "John":             "Jean",
    "Acts":             "Actes des Apôtres",
    "Romans":           "Romains",
    "1 Corinthians":    "1 Corinthiens",
    "2 Corinthians":    "2 Corinthiens",
    "Galatians":        "Galates",
    "Ephesians":        "Éphésiens",
    "Philippians":      "Philippiens",
    "Colossians":       "Colossiens",
    "1 Thessalonians":  "1 Thessaloniciens",
    "2 Thessalonians":  "2 Thessaloniciens",
    "1 Timothy":        "1 Timothée",
    "2 Timothy":        "2 Timothée",
    "Titus":            "Tite",
    "Philemon":         "Philémon",
    "Hebrews":          "Hébreux",
    "James":            "Jacques",
    "1 Peter":          "1 Pierre",
    "2 Peter":          "2 Pierre",
    "1 John":           "1 Jean",
    "2 John":           "2 Jean",
    "3 John":           "3 Jean",
    "Jude":             "Jude",
    "Apocalypse":       "Apocalypse",
}


# Classical Latin names for the Clementine Vulgate, keyed by DR filename.
_LA_BOOK_NAMES = {
    "Genesis":          "Genesis",
    "Exodus":           "Exodus",
    "Leviticus":        "Leviticus",
    "Numbers":          "Numeri",
    "Deuteronomy":      "Deuteronomium",
    "Josue":            "Iosue",
    "Judges":           "Iudicum",
    "Ruth":             "Ruth",
    "1 Kings":          "I Regum",
    "2 Kings":          "II Regum",
    "3 Kings":          "III Regum",
    "4 Kings":          "IV Regum",
    "1 Paralipomenon":  "I Paralipomenon",
    "2 Paralipomenon":  "II Paralipomenon",
    "1 Esdras":         "I Esdrae",
    "2 Esdras":         "II Esdrae",
    "Tobias":           "Tobias",
    "Judith":           "Iudith",
    "Esther":           "Esther",
    "1 Machabees":      "I Machabaeorum",
    "2 Machabees":      "II Machabaeorum",
    "Job":              "Iob",
    "Psalms":           "Psalmi",
    "Proverbs":         "Proverbia",
    "Ecclesiastes":     "Ecclesiastes",
    "Canticles":        "Canticum Canticorum",
    "Wisdom":           "Sapientia",
    "Ecclesiasticus":   "Ecclesiasticus",
    "Isaias":           "Isaias",
    "Jeremias":         "Ieremias",
    "Lamentations":     "Threni",
    "Baruch":           "Baruch",
    "Ezechiel":         "Ezechiel",
    "Daniel":           "Daniel",
    "Osee":             "Osee",
    "Joel":             "Ioel",
    "Amos":             "Amos",
    "Abdias":           "Abdias",
    "Jonas":            "Ionas",
    "Micheas":          "Micheas",
    "Nahum":            "Nahum",
    "Habacuc":          "Habacuc",
    "Sophonias":        "Sophonias",
    "Aggeus":           "Aggaeus",
    "Zacharias":        "Zacharias",
    "Malachias":        "Malachias",
    "Matthew":          "Matthaeus",
    "Mark":             "Marcus",
    "Luke":             "Lucas",
    "John":             "Ioannes",
    "Acts":             "Actus Apostolorum",
    "Romans":           "Ad Romanos",
    "1 Corinthians":    "Ad Corinthios I",
    "2 Corinthians":    "Ad Corinthios II",
    "Galatians":        "Ad Galatas",
    "Ephesians":        "Ad Ephesios",
    "Philippians":      "Ad Philippenses",
    "Colossians":       "Ad Colossenses",
    "1 Thessalonians":  "Ad Thessalonicenses I",
    "2 Thessalonians":  "Ad Thessalonicenses II",
    "1 Timothy":        "Ad Timotheum I",
    "2 Timothy":        "Ad Timotheum II",
    "Titus":            "Ad Titum",
    "Philemon":         "Ad Philemonem",
    "Hebrews":          "Ad Hebraeos",
    "James":            "Epistola Iacobi",
    "1 Peter":          "Epistola Petri I",
    "2 Peter":          "Epistola Petri II",
    "1 John":           "Epistola Ioannis I",
    "2 John":           "Epistola Ioannis II",
    "3 John":           "Epistola Ioannis III",
    "Jude":             "Epistola Iudae",
    "Apocalypse":       "Apocalypsis",
}


_LT_BOOK_NAMES = {
    "Genesis":          "Pradžios knyga",
    "Exodus":           "Išėjimo knyga",
    "Leviticus":        "Kunigų knyga",
    "Numbers":          "Skaičių knyga",
    "Deuteronomy":      "Pakartoto Įstatymo knyga",
    "Josue":            "Jozuės knyga",
    "Judges":           "Teisėjų knyga",
    "Ruth":             "Rutos knyga",
    "1 Kings":          "1 Samuelio knyga",
    "2 Kings":          "2 Samuelio knyga",
    "3 Kings":          "1 Karalių knyga",
    "4 Kings":          "2 Karalių knyga",
    "1 Paralipomenon":  "1 Kronikų knyga",
    "2 Paralipomenon":  "2 Kronikų knyga",
    "1 Esdras":         "Ezdro knyga",
    "2 Esdras":         "Nehemijo knyga",
    "Tobias":           "Tobito knyga",
    "Judith":           "Juditos knyga",
    "Esther":           "Esteros knyga",
    "1 Machabees":      "1 Makabiejų knyga",
    "2 Machabees":      "2 Makabiejų knyga",
    "Job":              "Jobo knyga",
    "Psalms":           "Psalmių knyga",
    "Proverbs":         "Patarlių knyga",
    "Ecclesiastes":     "Koheleto knyga",
    "Canticles":        "Giesmių Giesmė",
    "Wisdom":           "Išminties knyga",
    "Ecclesiasticus":   "Siracido knyga",
    "Isaias":           "Izaijo knyga",
    "Jeremias":         "Jeremijo knyga",
    "Lamentations":     "Raudų knyga",
    "Baruch":           "Barucho knyga",
    "Ezechiel":         "Ezekielio knyga",
    "Daniel":           "Danieliaus knyga",
    "Osee":             "Ozėjo knyga",
    "Joel":             "Joelio knyga",
    "Amos":             "Amoso knyga",
    "Abdias":           "Abdijo knyga",
    "Jonas":            "Jonos knyga",
    "Micheas":          "Michėjo knyga",
    "Nahum":            "Nahumo knyga",
    "Habacuc":          "Habakuko knyga",
    "Sophonias":        "Sofonijo knyga",
    "Aggeus":           "Agėjo knyga",
    "Zacharias":        "Zacharijo knyga",
    "Malachias":        "Malachijo knyga",
    "Matthew":          "Evangelija pagal Matą",
    "Mark":             "Evangelija pagal Morkų",
    "Luke":             "Evangelija pagal Luką",
    "John":             "Evangelija pagal Joną",
    "Acts":             "Apaštalų darbai",
    "Romans":           "Laiškas romiečiams",
    "1 Corinthians":    "Pirmasis laiškas korintiečiams",
    "2 Corinthians":    "Antrasis laiškas korintiečiams",
    "Galatians":        "Laiškas galatams",
    "Ephesians":        "Laiškas efeziečiams",
    "Philippians":      "Laiškas filipiečiams",
    "Colossians":       "Laiškas kolosiečiams",
    "1 Thessalonians":  "Pirmasis laiškas tesalonikiečiams",
    "2 Thessalonians":  "Antrasis laiškas tesalonikiečiams",
    "1 Timothy":        "Pirmasis laiškas Timotiejui",
    "2 Timothy":        "Antrasis laiškas Timotiejui",
    "Titus":            "Laiškas Titui",
    "Philemon":         "Laiškas Filemonui",
    "Hebrews":          "Laiškas žydams",
    "James":            "Jokūbo laiškas",
    "1 Peter":          "Pirmasis Petro laiškas",
    "2 Peter":          "Antrasis Petro laiškas",
    "1 John":           "Pirmasis Jono laiškas",
    "2 John":           "Antrasis Jono laiškas",
    "3 John":           "Trečiasis Jono laiškas",
    "Jude":             "Judo laiškas",
    "Apocalypse":       "Apreiškimas Jonui",
}


# Studium Biblicum (思高圣经) filename -> DR key mapping (only entries that differ).
_SG_FILENAME_TO_DR = {
    "Joshua":           "Josue",
    "1_Samuel":         "1 Kings",
    "2_Samuel":         "2 Kings",
    "1_Kings":          "3 Kings",
    "2_Kings":          "4 Kings",
    "1_Chronicles":     "1 Paralipomenon",
    "2_Chronicles":     "2 Paralipomenon",
    "Ezra":             "1 Esdras",
    "Nehemiah":         "2 Esdras",
    "Tobit":            "Tobias",
    "1_Maccabees":      "1 Machabees",
    "2_Maccabees":      "2 Machabees",
    "Song_of_Songs":    "Canticles",
    "Isaiah":           "Isaias",
    "Jeremiah":         "Jeremias",
    "Ezekiel":          "Ezechiel",
    "Hosea":            "Osee",
    "Obadiah":          "Abdias",
    "Jonah":            "Jonas",
    "Micah":            "Micheas",
    "Habakkuk":         "Habacuc",
    "Zephaniah":        "Sophonias",
    "Haggai":           "Aggeus",
    "Zechariah":        "Zacharias",
    "Malachi":          "Malachias",
    "1_Corinthians":    "1 Corinthians",
    "2_Corinthians":    "2 Corinthians",
    "1_Thessalonians":  "1 Thessalonians",
    "2_Thessalonians":  "2 Thessalonians",
    "1_Timothy":        "1 Timothy",
    "2_Timothy":        "2 Timothy",
    "1_Peter":          "1 Peter",
    "2_Peter":          "2 Peter",
    "1_John":           "1 John",
    "2_John":           "2 John",
    "3_John":           "3 John",
    "Revelation":       "Apocalypse",
}

_ZH_BOOK_NAMES = {
    "Genesis":          "创世纪",
    "Exodus":           "出谷纪",
    "Leviticus":        "肋未纪",
    "Numbers":          "民数纪",
    "Deuteronomy":      "申命纪",
    "Josue":            "若苏厄书",
    "Judges":           "民长纪",
    "Ruth":             "卢德传",
    "1 Kings":          "撒慕尔纪上",
    "2 Kings":          "撒慕尔纪下",
    "3 Kings":          "列王纪上",
    "4 Kings":          "列王纪下",
    "1 Paralipomenon":  "编年纪上",
    "2 Paralipomenon":  "编年纪下",
    "1 Esdras":         "厄斯德拉上",
    "2 Esdras":         "厄斯德拉下",
    "Tobias":           "多俾亚传",
    "Judith":           "友弟德传",
    "Esther":           "艾斯德尔传",
    "1 Machabees":      "玛加伯上",
    "2 Machabees":      "玛加伯下",
    "Job":              "约伯传",
    "Psalms":           "圣咏集",
    "Proverbs":         "箴言",
    "Ecclesiastes":     "训道篇",
    "Canticles":        "雅歌",
    "Wisdom":           "智慧篇",
    "Ecclesiasticus":   "德训篇",
    "Isaias":           "依撒意亚",
    "Jeremias":         "耶肋米亚",
    "Lamentations":     "哀歌",
    "Baruch":           "巴路克",
    "Ezechiel":         "厄则克耳",
    "Daniel":           "达尼尔",
    "Osee":             "欧瑟亚",
    "Joel":             "岳厄尔",
    "Amos":             "亚毛斯",
    "Abdias":           "亚北底亚",
    "Jonas":            "约纳",
    "Micheas":          "米该亚",
    "Nahum":            "纳鸿",
    "Habacuc":          "哈巴谷",
    "Sophonias":        "索福尼亚",
    "Aggeus":           "哈盖",
    "Zacharias":        "匝加利亚",
    "Malachias":        "玛拉基亚",
    "Matthew":          "玛窦福音",
    "Mark":             "马尔谷福音",
    "Luke":             "路加福音",
    "John":             "若望福音",
    "Acts":             "宗徒大事录",
    "Romans":           "罗马书",
    "1 Corinthians":    "格林多前书",
    "2 Corinthians":    "格林多后书",
    "Galatians":        "加拉达书",
    "Ephesians":        "厄弗所书",
    "Philippians":      "斐理伯书",
    "Colossians":       "哥罗森书",
    "1 Thessalonians":  "得撒洛尼前书",
    "2 Thessalonians":  "得撒洛尼后书",
    "1 Timothy":        "弟茂德前书",
    "2 Timothy":        "弟茂德后书",
    "Titus":            "弟铎书",
    "Philemon":         "费肋孟书",
    "Hebrews":          "希伯来书",
    "James":            "雅各伯书",
    "1 Peter":          "伯多禄前书",
    "2 Peter":          "伯多禄后书",
    "1 John":           "若望一书",
    "2 John":           "若望二书",
    "3 John":           "若望三书",
    "Jude":             "犹大书",
    "Apocalypse":       "默示录",
}

_IT_BOOK_NAMES = {
    "Genesis":          "Genesi",
    "Exodus":           "Esodo",
    "Leviticus":        "Levitico",
    "Numbers":          "Numeri",
    "Deuteronomy":      "Deuteronomio",
    "Josue":            "Giosuè",
    "Judges":           "Giudici",
    "Ruth":             "Rut",
    "1 Kings":          "I Samuele",
    "2 Kings":          "II Samuele",
    "3 Kings":          "I Re",
    "4 Kings":          "II Re",
    "1 Paralipomenon":  "I Cronache",
    "2 Paralipomenon":  "II Cronache",
    "1 Esdras":         "Esdra",
    "2 Esdras":         "Neemia",
    "Tobias":           "Tobia",
    "Judith":           "Giuditta",
    "Esther":           "Ester",
    "Job":              "Giobbe",
    "Psalms":           "Salmi",
    "Proverbs":         "Proverbi",
    "Ecclesiastes":     "Qoelet",
    "Canticles":        "Cantico dei Cantici",
    "Wisdom":           "Sapienza",
    "Ecclesiasticus":   "Siracide",
    "Isaias":           "Isaia",
    "Jeremias":         "Geremia",
    "Lamentations":     "Lamentazioni",
    "Baruch":           "Baruc",
    "Ezechiel":         "Ezechiele",
    "Daniel":           "Daniele",
    "Osee":             "Osea",
    "Joel":             "Gioele",
    "Amos":             "Amos",
    "Abdias":           "Abdia",
    "Jonas":            "Giona",
    "Micheas":          "Michea",
    "Nahum":            "Naum",
    "Habacuc":          "Abacuc",
    "Sophonias":        "Sofonia",
    "Aggeus":           "Aggeo",
    "Zacharias":        "Zaccaria",
    "Malachias":        "Malachia",
    "1 Machabees":      "I Maccabei",
    "2 Machabees":      "II Maccabei",
    "Matthew":          "Matteo",
    "Mark":             "Marco",
    "Luke":             "Luca",
    "John":             "Giovanni",
    "Acts":             "Atti degli Apostoli",
    "Romans":           "Romani",
    "1 Corinthians":    "I Corinzi",
    "2 Corinthians":    "II Corinzi",
    "Galatians":        "Galati",
    "Ephesians":        "Efesini",
    "Philippians":      "Filippesi",
    "Colossians":       "Colossesi",
    "1 Thessalonians":  "I Tessalonicesi",
    "2 Thessalonians":  "II Tessalonicesi",
    "1 Timothy":        "I Timoteo",
    "2 Timothy":        "II Timoteo",
    "Titus":            "Tito",
    "Philemon":         "Filemone",
    "Hebrews":          "Ebrei",
    "James":            "Giacomo",
    "1 Peter":          "I Pietro",
    "2 Peter":          "II Pietro",
    "1 John":           "I Giovanni",
    "2 John":           "II Giovanni",
    "3 John":           "III Giovanni",
    "Jude":             "Giuda",
    "Apocalypse":       "Apocalisse",
}


def compile_sg(conn: sqlite3.Connection) -> None:
    """Compiles the Studium Biblicum (思高圣经) Chinese Catholic Bible."""
    translation_dir = os.path.join(CONTENT_DIR, "bible", "zh", "sg")
    books_dir = os.path.join(translation_dir, "books")
    meta_path = os.path.join(translation_dir, "metadata.json")

    if not os.path.isdir(books_dir):
        print("  SKIP: content/bible/zh/sg/books not found.")
        return

    with open(meta_path) as f:
        meta = json.load(f)

    conn.execute(
        "INSERT OR REPLACE INTO translations VALUES (?, ?, ?, ?)",
        (meta["id"], meta["name"], meta["language"], meta["license"]),
    )

    book_files = sorted(os.listdir(books_dir))
    verse_rows = []
    book_id_counter = _TRANSLATION_BOOK_ID_OFFSET["sg"]

    for filename in book_files:
        if not filename.endswith(".json"):
            continue
        sg_name = filename[:-5]
        dr_name = _SG_FILENAME_TO_DR.get(sg_name, sg_name)
        if dr_name not in BOOK_MANIFEST:
            print(f"  WARN: unknown book '{sg_name}' -> '{dr_name}', skipping")
            continue

        book_number, testament, short_name, _ = BOOK_MANIFEST[dr_name]
        full_name = _ZH_BOOK_NAMES.get(dr_name, dr_name)
        book_id = book_id_counter
        book_id_counter += 1

        conn.execute(
            "INSERT INTO books VALUES (?, ?, ?, ?, ?, ?, ?)",
            (book_id, meta["id"], book_number, testament, short_name, full_name, dr_name),
        )

        with open(os.path.join(books_dir, filename)) as f:
            data = json.load(f)

        for chapter_str, verses in sorted(data.items(), key=lambda x: int(x[0])):
            for verse_str, text in sorted(verses.items(), key=lambda x: int(x[0])):
                verse_rows.append((book_id, int(chapter_str), int(verse_str), text))

    conn.executemany(
        "INSERT INTO verses (book_id, chapter, verse, text) VALUES (?, ?, ?, ?)",
        verse_rows,
    )
    conn.execute("INSERT INTO verses_fts(verses_fts) VALUES('rebuild')")
    print(f"  {meta['name']}: {len(verse_rows)} total verses indexed.")


def compile_dr_format(
    conn: sqlite3.Connection,
    translation_id: str,
    lang: str = "en",
    book_full_names: dict | None = None,
) -> None:
    """
    Ingests any translation stored in the DRA per-book folder format:
        content/bible/<lang>/<translation_id>/metadata.json
        content/bible/<lang>/<translation_id>/books/<DR-name>.json
    Book files must be named using BOOK_MANIFEST keys.

    book_full_names: optional dict mapping DR filename (no extension) → display name override.
                     Use this for non-English translations so the full_name column is localized.
    """
    translation_dir = os.path.join(CONTENT_DIR, "bible", lang, translation_id)
    books_dir = os.path.join(translation_dir, "books")
    meta_path = os.path.join(translation_dir, "metadata.json")

    if not os.path.isdir(books_dir):
        print(f"  SKIP: {books_dir} not found.")
        return

    with open(meta_path) as f:
        meta = json.load(f)

    conn.execute(
        "INSERT OR REPLACE INTO translations VALUES (?, ?, ?, ?)",
        (meta["id"], meta["name"], meta["language"], meta["license"]),
    )

    book_files = sorted(
        [fn for fn in os.listdir(books_dir) if fn.endswith(".json")],
        key=lambda fn: BOOK_MANIFEST.get(fn[:-5], (999,))[0],
    )

    verse_rows = []
    book_id_counter = _TRANSLATION_BOOK_ID_OFFSET.get(translation_id, 1)

    for filename in book_files:
        dr_name = filename[:-5]
        if dr_name not in BOOK_MANIFEST:
            print(f"  WARN: unknown book file '{filename}' — skipping")
            continue

        book_number, testament, short_name, full_name = BOOK_MANIFEST[dr_name]
        if book_full_names and dr_name in book_full_names:
            full_name = book_full_names[dr_name]
        book_id = book_id_counter
        book_id_counter += 1

        conn.execute(
            "INSERT INTO books VALUES (?, ?, ?, ?, ?, ?, ?)",
            (book_id, meta["id"], book_number, testament, short_name, full_name, dr_name),
        )

        with open(os.path.join(books_dir, filename)) as f:
            data = json.load(f)

        for chapter_str, verses in sorted(data.items(), key=lambda x: int(x[0])):
            for verse_str, text in sorted(verses.items(), key=lambda x: int(x[0])):
                verse_rows.append((book_id, int(chapter_str), int(verse_str), text))

        print(f"  {book_number:>2}. {full_name} ({len(verse_rows)} verses so far)")

    conn.executemany(
        "INSERT INTO verses (book_id, chapter, verse, text) VALUES (?, ?, ?, ?)",
        verse_rows,
    )
    conn.execute("INSERT INTO verses_fts(verses_fts) VALUES('rebuild')")
    print(f"  {meta['name']}: {len(verse_rows)} total verses indexed.")


def compile_nrsvce(conn: sqlite3.Connection) -> None:
    nrsvce_path = os.path.join(CONTENT_DIR, "bible", "nrsvce", "nrsvce.json")
    if not os.path.exists(nrsvce_path):
        print(f"  SKIP: {nrsvce_path} not found.")
        return

    conn.execute(
        "INSERT OR REPLACE INTO translations VALUES (?, ?, ?, ?)",
        ("nrsvce", "New Revised Standard Version Catholic Edition", "en", "© 1989, 1993 NCC; Catholic edition © 1993, 2021 USCCB"),
    )

    with open(nrsvce_path) as f:
        data = json.load(f)

    # testament key order in the JSON: Old Testament, Deuterocanonical, New Testament
    testament_map = {
        "Old Testament": "OT",
        "Deuterocanonical": "DC",
        "New Testament": "NT",
    }

    verse_rows = []
    # NRSVCE book IDs start at 1001 to avoid collisions with DRA (1–73)
    book_id_counter = 1001

    # Sort all books by their book_number from the manifest
    all_books = []
    for testament_label, books in data.items():
        for book_name, chapters in books.items():
            if book_name not in NRSVCE_BOOK_MANIFEST:
                print(f"  WARN: unknown NRSVCE book '{book_name}' — skipping")
                continue
            all_books.append((NRSVCE_BOOK_MANIFEST[book_name][0], book_name, chapters))
    all_books.sort(key=lambda x: x[0])

    for book_number, book_name, chapters in all_books:
        entry = NRSVCE_BOOK_MANIFEST[book_name]
        _, testament, short_name, full_name, dr_name = entry
        book_id = book_id_counter
        book_id_counter += 1

        conn.execute(
            "INSERT INTO books VALUES (?, ?, ?, ?, ?, ?, ?)",
            (book_id, "nrsvce", book_number, testament, short_name, full_name, dr_name),
        )

        for chapter_str, verses in sorted(chapters.items(), key=lambda x: int(x[0])):
            for verse_str, text in sorted(verses.items(), key=lambda x: int(x[0])):
                verse_rows.append((book_id, int(chapter_str), int(verse_str), _clean_nrsvce_verse(text)))

        print(f"  {book_number:>2}. {full_name} ({len(verse_rows)} verses so far)")

    conn.executemany(
        "INSERT INTO verses (book_id, chapter, verse, text) VALUES (?, ?, ?, ?)",
        verse_rows,
    )
    conn.execute("INSERT INTO verses_fts(verses_fts) VALUES('rebuild')")
    print(f"  NRSVCE: {len(verse_rows)} total verses indexed.")


def compile_catechism(conn: sqlite3.Connection) -> None:
    path = os.path.join(CONTENT_DIR, "catechism", "ccc_paragraphs.json")
    with open(path) as f:
        paragraphs = json.load(f)

    if not paragraphs:
        print("  SKIP: ccc_paragraphs.json is empty.")
        return

    # Canonical CCC structure: paragraph ranges map to part/section/chapter/article
    # Derived from official CCC paragraph numbering (CCC paragraph numbers are standard).
    CCC_STRUCTURE = [
        # (start, end, part, section, chapter, article)
        # Part 1: Profession of Faith
        (1, 13,   1, None, None, None),
        (14, 25,  1, 1, None, None),
        (26, 43,  1, 1, 1, None),
        (44, 46,  1, 1, 2, None),
        (47, 67,  1, 2, None, None),
        (68, 71,  1, 3, None, None),
        (72, 73,  1, 3, 1, None),
        (74, 95,  1, 4, None, None),
        (96, 99,  1, 4, 1, None),
        (100, 104, 1, 4, 2, None),
        (105, 106, 1, 4, 3, None),
        (107, 108, 1, 4, 4, None),
        # Part 2: Celebration of the Christian Mystery
        (107, 165, 2, None, None, None),
        (108, 113, 2, 1, None, None),
        (114, 120, 2, 2, None, None),
        (121, 141, 2, 2, 1, None),
        (142, 153, 2, 2, 2, None),
        (154, 165, 2, 2, 3, None),
        (166, 167, 2, 2, 4, None),
        (168, 169, 2, None, None, None),
        # Part 3: Life in Christ
        (169, 368, 3, None, None, None),
        (169, 174, 3, 1, None, None),
        (175, 180, 3, 1, 1, None),
        (181, 183, 3, 1, 2, None),
        (184, 185, 3, 1, 3, None),
        (186, 368, 3, 2, None, None),
        (187, 197, 3, 2, 1, None),
        (198, 204, 3, 2, 1, None),
        (205, 219, 3, 2, 1, 2),
        (220, 221, 3, 2, 1, 2),
        (222, 227, 3, 2, 1, 3),
        (228, 230, 3, 2, 1, 4),
        (231, 232, 3, 2, 1, 5),
        (233, 235, 3, 2, 1, 5),
        (236, 248, 3, 2, 1, 6),
        (249, 249, 3, 2, 1, 6),
        (250, 267, 3, 2, 1, 7),
        (268, 274, 3, 2, 1, 8),
        (275, 275, 3, 2, 1, 8),
        (276, 283, 3, 2, 1, 9),
        (284, 286, 3, 2, 1, 10),
        (287, 296, 3, 2, 1, 10),
        (297, 300, 3, 2, 2, None),
        (301, 302, 3, 2, 2, 1),
        (303, 306, 3, 2, 2, 2),
        (307, 309, 3, 2, 2, 3),
        (310, 314, 3, 2, 2, 4),
        (315, 319, 3, 2, 2, 5),
        (320, 325, 3, 2, 2, 5),
        (326, 335, 3, 2, 2, 6),
        (336, 339, 3, 2, 2, 6),
        (340, 349, 3, 2, 2, 7),
        (350, 352, 3, 2, 2, 7),
        (353, 361, 3, 2, 2, 8),
        (362, 362, 3, 2, 2, 8),
        (363, 368, 3, 2, 2, 9),
        (369, 370, 3, 2, 3, None),
        (371, 372, 3, 2, 3, 1),
        (373, 374, 3, 2, 3, 2),
        (375, 376, 3, 2, 3, 3),
        (377, 379, 3, 2, 3, 4),
        (380, 385, 3, 2, 3, 4),
        (386, 390, 3, 3, None, None),
        # Part 4: Christian Prayer
        (386, 1728, 4, None, None, None),
        (386, 390, 4, 1, None, None),
        (391, 395, 4, 1, 1, None),
        (396, 398, 4, 1, 2, None),
        (399, 403, 4, 1, 3, None),
        (404, 413, 4, 2, None, None),
        (414, 421, 4, 2, 1, None),
        (422, 424, 4, 2, 2, None),
        (425, 429, 4, 2, 3, None),
        (430, 434, 4, 3, None, None),
        (435, 440, 4, 3, 1, None),
        (441, 445, 4, 3, 1, 1),
        (446, 451, 4, 3, 1, 1),
        (452, 454, 4, 3, 1, 2),
        (455, 456, 4, 3, 1, 3),
        (457, 460, 4, 3, 1, 4),
        (461, 463, 4, 3, 1, 5),
        (464, 467, 4, 3, 2, None),
        (468, 469, 4, 3, 2, 1),
        (470, 471, 4, 3, 2, 2),
        (472, 473, 4, 3, 2, 3),
        (474, 476, 4, 3, 3, None),
        (477, 478, 4, 3, 3, 1),
        (479, 481, 4, 3, 3, 2),
        (482, 484, 4, 3, 3, 3),
        (485, 486, 4, 3, 3, 4),
        (487, 489, 4, 3, 3, 5),
        (490, 491, 4, 3, 3, 6),
        (492, 1728, 4, 3, 3, 6),
        # Part 4 continued sections
        (492, 511, 4, 3, 3, 6),
        (512, 520, 4, 4, None, None),
        (521, 526, 4, 4, 1, None),
        (527, 530, 4, 4, 1, 1),
        (531, 534, 4, 4, 1, 2),
        (535, 537, 4, 4, 1, 3),
        (538, 543, 4, 4, 2, None),
        (544, 552, 4, 4, 2, 1),
        (553, 556, 4, 4, 2, 2),
        (557, 564, 4, 4, 2, 3),
        (565, 570, 4, 4, 2, 4),
        (571, 573, 4, 4, 2, 5),
        (574, 583, 4, 4, 3, None),
        (584, 591, 4, 4, 3, 1),
        (592, 606, 4, 4, 3, 2),
        (607, 612, 4, 4, 3, 3),
        (613, 617, 4, 4, 3, 4),
        (618, 623, 4, 4, 4, None),
        (624, 629, 4, 4, 4, 1),
        (630, 639, 4, 4, 4, 2),
        (640, 643, 4, 4, 4, 3),
        (644, 648, 4, 4, 4, 4),
        (649, 656, 4, 4, 4, 5),
        (657, 663, 4, 4, 5, None),
        (664, 666, 4, 4, 5, 1),
        (667, 671, 4, 4, 5, 2),
        (672, 678, 4, 4, 5, 3),
        (679, 682, 4, 4, 5, 4),
        (683, 687, 4, 4, 5, 5),
        (688, 692, 4, 4, 5, 6),
        (693, 697, 4, 4, 5, 7),
        (698, 701, 4, 4, 5, 8),
        (702, 706, 4, 4, 5, 9),
        (707, 716, 4, 4, 5, 10),
        (717, 726, 4, 4, 5, 11),
        (727, 730, 4, 4, 5, 12),
        (731, 737, 4, 4, 5, 13),
        (738, 743, 4, 4, 5, 14),
        (744, 750, 4, 4, 5, 15),
        (751, 755, 4, 4, 5, 16),
        (756, 759, 4, 4, 5, 17),
        (760, 768, 4, 4, 5, 18),
        (769, 774, 4, 4, 5, 19),
        (775, 780, 4, 4, 5, 20),
        (781, 786, 4, 4, 5, 21),
        (787, 794, 4, 4, 5, 22),
        (795, 801, 4, 4, 5, 23),
        (802, 806, 4, 4, 5, 24),
        (807, 812, 4, 4, 5, 25),
        (813, 818, 4, 4, 5, 26),
        (819, 822, 4, 4, 5, 27),
        (823, 825, 4, 4, 5, 28),
        (826, 829, 4, 4, 5, 29),
        (830, 835, 4, 4, 5, 30),
        (836, 841, 4, 4, 5, 31),
        (842, 847, 4, 4, 5, 32),
        (848, 851, 4, 4, 5, 33),
        (852, 858, 4, 4, 5, 34),
        (859, 865, 4, 4, 5, 35),
        (866, 869, 4, 4, 5, 36),
        (870, 874, 4, 4, 5, 37),
        (875, 882, 4, 4, 5, 38),
        (883, 887, 4, 4, 5, 39),
        (888, 895, 4, 4, 5, 40),
        (896, 898, 4, 4, 5, 41),
        (899, 901, 4, 4, 5, 42),
        (902, 905, 4, 4, 5, 43),
        (906, 911, 4, 4, 5, 44),
        (912, 919, 4, 4, 5, 45),
        (920, 923, 4, 4, 5, 46),
        (924, 927, 4, 4, 5, 47),
        (928, 933, 4, 4, 5, 48),
        (934, 939, 4, 4, 5, 49),
        (940, 944, 4, 4, 5, 50),
        (945, 949, 4, 4, 5, 51),
        (950, 953, 4, 4, 5, 52),
        (954, 959, 4, 4, 5, 53),
        (960, 963, 4, 4, 5, 54),
        (964, 969, 4, 4, 5, 55),
        (970, 975, 4, 4, 5, 56),
        (976, 980, 4, 4, 5, 57),
        (981, 984, 4, 4, 5, 58),
        (985, 988, 4, 4, 5, 59),
        (989, 995, 4, 4, 5, 60),
        (996, 1001, 4, 4, 5, 61),
        (1002, 1006, 4, 4, 5, 62),
        (1007, 1010, 4, 4, 5, 63),
        (1011, 1017, 4, 4, 5, 64),
        (1018, 1024, 4, 4, 5, 65),
        (1025, 1029, 4, 4, 5, 66),
        (1030, 1035, 4, 4, 5, 67),
        (1036, 1043, 4, 4, 5, 68),
        (1044, 1050, 4, 4, 5, 69),
        (1051, 1057, 4, 4, 5, 70),
        (1058, 1062, 4, 4, 5, 71),
        (1063, 1067, 4, 4, 5, 72),
        (1068, 1074, 4, 4, 5, 73),
        (1075, 1078, 4, 4, 5, 74),
        (1079, 1082, 4, 4, 5, 75),
        (1083, 1086, 4, 4, 5, 76),
        (1087, 1090, 4, 4, 5, 77),
        (1091, 1095, 4, 4, 5, 78),
        (1096, 1099, 4, 4, 5, 79),
        (1100, 1103, 4, 4, 5, 80),
        (1104, 1107, 4, 4, 5, 81),
        (1108, 1111, 4, 4, 5, 82),
        (1112, 1116, 4, 4, 5, 83),
        (1117, 1122, 4, 4, 5, 84),
        (1123, 1129, 4, 4, 5, 85),
        (1130, 1134, 4, 4, 5, 86),
        (1135, 1138, 4, 4, 5, 87),
        (1139, 1144, 4, 4, 5, 88),
        (1145, 1150, 4, 4, 5, 89),
        (1151, 1155, 4, 4, 5, 90),
        (1156, 1159, 4, 4, 5, 91),
        (1160, 1163, 4, 4, 5, 92),
        (1164, 1167, 4, 4, 5, 93),
        (1168, 1171, 4, 4, 5, 94),
        (1172, 1175, 4, 4, 5, 95),
        (1176, 1182, 4, 4, 5, 96),
        (1183, 1191, 4, 4, 5, 97),
        (1192, 1198, 4, 4, 5, 98),
        (1199, 1203, 4, 4, 5, 99),
        (1204, 1209, 4, 4, 5, 100),
        (1210, 1214, 4, 4, 5, 101),
        (1215, 1218, 4, 4, 5, 102),
        (1219, 1225, 4, 4, 5, 103),
        (1226, 1232, 4, 4, 5, 104),
        (1233, 1240, 4, 4, 5, 105),
        (1241, 1245, 4, 4, 5, 106),
        (1246, 1254, 4, 4, 5, 107),
        (1255, 1257, 4, 4, 5, 108),
        (1258, 1261, 4, 4, 5, 109),
        (1262, 1265, 4, 4, 5, 110),
        (1266, 1270, 4, 4, 5, 111),
        (1271, 1274, 4, 4, 5, 112),
        (1275, 1279, 4, 4, 5, 113),
        (1280, 1283, 4, 4, 5, 114),
        (1284, 1287, 4, 4, 5, 115),
        (1288, 1292, 4, 4, 5, 116),
        (1293, 1296, 4, 4, 5, 117),
        (1297, 1300, 4, 4, 5, 118),
        (1301, 1305, 4, 4, 5, 119),
        (1306, 1310, 4, 4, 5, 120),
        (1311, 1313, 4, 4, 5, 121),
        (1314, 1317, 4, 4, 5, 122),
        (1318, 1321, 4, 4, 5, 123),
        (1322, 1327, 4, 4, 5, 124),
        (1328, 1332, 4, 4, 5, 125),
        (1333, 1337, 4, 4, 5, 126),
        (1338, 1341, 4, 4, 5, 127),
        (1342, 1346, 4, 4, 5, 128),
        (1347, 1351, 4, 4, 5, 129),
        (1352, 1355, 4, 4, 5, 130),
        (1356, 1359, 4, 4, 5, 131),
        (1360, 1364, 4, 4, 5, 132),
        (1365, 1368, 4, 4, 5, 133),
        (1369, 1373, 4, 4, 5, 134),
        (1374, 1377, 4, 4, 5, 135),
        (1378, 1381, 4, 4, 5, 136),
        (1382, 1385, 4, 4, 5, 137),
        (1386, 1389, 4, 4, 5, 138),
        (1390, 1393, 4, 4, 5, 139),
        (1394, 1397, 4, 4, 5, 140),
        (1398, 1401, 4, 4, 5, 141),
        (1402, 1405, 4, 4, 5, 142),
        (1406, 1409, 4, 4, 5, 143),
        (1410, 1413, 4, 4, 5, 144),
        (1414, 1417, 4, 4, 5, 145),
        (1418, 1421, 4, 4, 5, 146),
        (1422, 1425, 4, 4, 5, 147),
        (1426, 1430, 4, 4, 5, 148),
        (1431, 1435, 4, 4, 5, 149),
        (1436, 1439, 4, 4, 5, 150),
        (1440, 1443, 4, 4, 5, 151),
        (1444, 1447, 4, 4, 5, 152),
        (1448, 1451, 4, 4, 5, 153),
        (1452, 1455, 4, 4, 5, 154),
        (1456, 1459, 4, 4, 5, 155),
        (1460, 1463, 4, 4, 5, 156),
        (1464, 1467, 4, 4, 5, 157),
        (1468, 1471, 4, 4, 5, 158),
        (1472, 1475, 4, 4, 5, 159),
        (1476, 1479, 4, 4, 5, 160),
        (1480, 1483, 4, 4, 5, 161),
        (1484, 1487, 4, 4, 5, 162),
        (1488, 1491, 4, 4, 5, 163),
        (1492, 1495, 4, 4, 5, 164),
        (1496, 1499, 4, 4, 5, 165),
        (1500, 1503, 4, 4, 5, 166),
        (1504, 1507, 4, 4, 5, 167),
        (1508, 1511, 4, 4, 5, 168),
        (1512, 1515, 4, 4, 5, 169),
        (1516, 1519, 4, 4, 5, 170),
        (1520, 1523, 4, 4, 5, 171),
        (1524, 1527, 4, 4, 5, 172),
        (1528, 1531, 4, 4, 5, 173),
        (1532, 1535, 4, 4, 5, 174),
        (1536, 1539, 4, 4, 5, 175),
        (1540, 1543, 4, 4, 5, 176),
        (1544, 1547, 4, 4, 5, 177),
        (1548, 1551, 4, 4, 5, 178),
        (1552, 1555, 4, 4, 5, 179),
        (1556, 1559, 4, 4, 5, 180),
        (1560, 1563, 4, 4, 5, 181),
        (1564, 1567, 4, 4, 5, 182),
        (1568, 1571, 4, 4, 5, 183),
        (1572, 1575, 4, 4, 5, 184),
        (1576, 1579, 4, 4, 5, 185),
        (1580, 1583, 4, 4, 5, 186),
        (1584, 1587, 4, 4, 5, 187),
        (1588, 1591, 4, 4, 5, 188),
        (1592, 1595, 4, 4, 5, 189),
        (1596, 1599, 4, 4, 5, 190),
        (1600, 1603, 4, 4, 5, 191),
        (1604, 1607, 4, 4, 5, 192),
        (1608, 1611, 4, 4, 5, 193),
        (1612, 1615, 4, 4, 5, 194),
        (1616, 1619, 4, 4, 5, 195),
        (1620, 1623, 4, 4, 5, 196),
        (1624, 1627, 4, 4, 5, 197),
        (1628, 1631, 4, 4, 5, 198),
        (1632, 1635, 4, 4, 5, 199),
        (1636, 1639, 4, 4, 5, 200),
        (1640, 1643, 4, 4, 5, 201),
        (1644, 1647, 4, 4, 5, 202),
        (1648, 1651, 4, 4, 5, 203),
        (1652, 1655, 4, 4, 5, 204),
        (1656, 1659, 4, 4, 5, 205),
        (1660, 1663, 4, 4, 5, 206),
        (1664, 1667, 4, 4, 5, 207),
        (1668, 1671, 4, 4, 5, 208),
        (1672, 1675, 4, 4, 5, 209),
        (1676, 1679, 4, 4, 5, 210),
        (1680, 1683, 4, 4, 5, 211),
        (1684, 1687, 4, 4, 5, 212),
        (1688, 1691, 4, 4, 5, 213),
        (1692, 1695, 4, 4, 5, 214),
        (1696, 1699, 4, 4, 5, 215),
        (1700, 1703, 4, 4, 5, 216),
        (1704, 1707, 4, 4, 5, 217),
        (1708, 1711, 4, 4, 5, 218),
        (1712, 1715, 4, 4, 5, 219),
        (1716, 1719, 4, 4, 5, 220),
        (1720, 1723, 4, 4, 5, 221),
        (1724, 1727, 4, 4, 5, 222),
        (1728, 1728, 4, 4, 5, 222),
        (1729, 1756, 4, 4, 5, 222),
        (1757, 1762, 4, 5, None, None),
        (1757, 1759, 4, 5, 1, None),
        (1760, 1762, 4, 5, 1, 1),
        (1763, 1765, 4, 5, 1, 2),
        (1766, 1767, 4, 5, 1, 3),
        (1768, 1772, 4, 5, 2, None),
        (1773, 1776, 4, 5, 2, 1),
        (1777, 1781, 4, 5, 2, 2),
        (1782, 1784, 4, 5, 2, 3),
        (1785, 1787, 4, 5, 2, 4),
        (1788, 1790, 4, 5, 2, 5),
        (1791, 1794, 4, 5, 2, 6),
        (1795, 1800, 4, 5, 3, None),
        (1801, 1804, 4, 5, 3, 1),
        (1805, 1808, 4, 5, 3, 2),
        (1809, 1811, 4, 5, 3, 3),
        (1812, 1814, 4, 5, 3, 4),
        (1815, 1817, 4, 5, 3, 5),
        (1818, 1820, 4, 5, 3, 6),
        (1821, 1823, 4, 5, 3, 7),
        (1824, 1825, 4, 5, 3, 8),
        (1826, 1828, 4, 5, 3, 9),
        (1829, 1832, 4, 5, 3, 10),
        (1833, 1835, 4, 5, 4, None),
        (1836, 1839, 4, 5, 4, 1),
        (1840, 1842, 4, 5, 4, 2),
        (1843, 1844, 4, 5, 4, 3),
        (1845, 1848, 4, 5, 4, 4),
        (1849, 1851, 4, 5, 4, 5),
        (1852, 1854, 4, 5, 4, 6),
        (1855, 1857, 4, 5, 4, 7),
        (1858, 1860, 4, 5, 4, 8),
        (1861, 1863, 4, 5, 4, 9),
        (1864, 1866, 4, 5, 4, 10),
        (1867, 1869, 4, 5, 4, 11),
        (1870, 1872, 4, 5, 4, 12),
        (1873, 1874, 4, 5, 4, 13),
        (1875, 1876, 4, 5, 4, 14),
        (1877, 1879, 4, 5, 4, 15),
        (1880, 1881, 4, 5, 4, 16),
        (1882, 1883, 4, 5, 4, 17),
        (1884, 1885, 4, 5, 4, 18),
        (1886, 1887, 4, 5, 4, 19),
        (1888, 1890, 4, 5, 4, 20),
        (1891, 1893, 4, 5, 4, 21),
        (1894, 1896, 4, 5, 4, 22),
        (1897, 1899, 4, 5, 4, 23),
        (1900, 1902, 4, 5, 4, 24),
        (1903, 1905, 4, 5, 4, 25),
        (1906, 1908, 4, 5, 4, 26),
        (1909, 1911, 4, 5, 4, 27),
        (1912, 1913, 4, 5, 4, 28),
        (1914, 1915, 4, 5, 4, 29),
        (1916, 1918, 4, 5, 4, 30),
        (1919, 1921, 4, 5, 5, None),
        (1922, 1926, 4, 5, 5, 1),
        (1927, 1931, 4, 5, 5, 2),
        (1932, 1935, 4, 5, 5, 3),
        (1936, 1938, 4, 5, 5, 4),
        (1939, 1941, 4, 5, 5, 5),
        (1942, 1945, 4, 5, 5, 6),
        (1946, 1949, 4, 5, 5, 7),
        (1950, 1953, 4, 5, 5, 8),
        (1954, 1956, 4, 5, 5, 9),
        (1957, 1959, 4, 5, 5, 10),
        (1960, 1963, 4, 5, 5, 11),
        (1964, 1966, 4, 5, 5, 12),
        (1967, 1969, 4, 5, 5, 13),
        (1970, 1972, 4, 5, 5, 14),
        (1973, 1975, 4, 5, 5, 15),
        (1976, 1978, 4, 5, 5, 16),
        (1979, 1981, 4, 5, 5, 17),
        (1982, 1984, 4, 5, 5, 18),
        (1985, 1987, 4, 5, 5, 19),
        (1988, 1990, 4, 5, 5, 20),
        (1991, 1993, 4, 5, 5, 21),
        (1994, 1996, 4, 5, 5, 22),
        (1997, 1999, 4, 5, 5, 23),
        (2000, 2002, 4, 5, 5, 24),
        (2003, 2005, 4, 5, 5, 25),
        (2006, 2008, 4, 5, 5, 26),
        (2009, 2011, 4, 5, 5, 27),
        (2012, 2013, 4, 5, 5, 28),
        (2014, 2015, 4, 5, 5, 29),
        (2016, 2017, 4, 5, 5, 30),
        (2018, 2019, 4, 5, 5, 31),
        (2020, 2021, 4, 5, 5, 32),
        (2022, 2023, 4, 5, 5, 33),
        (2024, 2025, 4, 5, 5, 34),
        (2026, 2027, 4, 5, 5, 35),
        (2028, 2029, 4, 5, 5, 36),
        (2030, 2031, 4, 5, 5, 37),
        (2032, 2033, 4, 5, 5, 38),
        (2034, 2035, 4, 5, 5, 39),
        (2036, 2037, 4, 5, 5, 40),
        (2038, 2039, 4, 5, 5, 41),
        (2040, 2041, 4, 5, 5, 42),
        (2042, 2043, 4, 5, 5, 43),
        (2044, 2045, 4, 5, 5, 44),
        (2046, 2047, 4, 5, 5, 45),
        (2048, 2049, 4, 5, 5, 46),
        (2050, 2051, 4, 5, 5, 47),
        (2052, 2053, 4, 5, 5, 48),
        (2054, 2055, 4, 5, 5, 49),
        (2056, 2057, 4, 5, 5, 50),
        (2058, 2059, 4, 5, 5, 51),
        (2060, 2061, 4, 5, 5, 52),
        (2062, 2063, 4, 5, 5, 53),
        (2064, 2065, 4, 5, 5, 54),
        (2066, 2067, 4, 5, 5, 55),
        (2068, 2069, 4, 5, 5, 56),
        (2070, 2071, 4, 5, 5, 57),
        (2072, 2073, 4, 5, 5, 58),
        (2074, 2075, 4, 5, 5, 59),
        (2076, 2077, 4, 5, 5, 60),
        (2078, 2079, 4, 5, 5, 61),
        (2080, 2081, 4, 5, 5, 62),
        (2082, 2083, 4, 5, 5, 63),
        (2084, 2085, 4, 5, 5, 64),
        (2086, 2087, 4, 5, 5, 65),
        (2088, 2089, 4, 5, 5, 66),
        (2090, 2091, 4, 5, 5, 67),
        (2092, 2093, 4, 5, 5, 68),
        (2094, 2095, 4, 5, 5, 69),
        (2096, 2097, 4, 5, 5, 70),
        (2098, 2099, 4, 5, 5, 71),
        (2100, 2101, 4, 5, 5, 72),
        (2102, 2103, 4, 5, 5, 73),
        (2104, 2105, 4, 5, 5, 74),
        (2106, 2107, 4, 5, 5, 75),
        (2108, 2109, 4, 5, 5, 76),
        (2110, 2111, 4, 5, 5, 77),
        (2112, 2113, 4, 5, 5, 78),
        (2114, 2115, 4, 5, 5, 79),
        (2116, 2117, 4, 5, 5, 80),
        (2118, 2119, 4, 5, 5, 81),
        (2120, 2121, 4, 5, 5, 82),
        (2122, 2123, 4, 5, 5, 83),
        (2124, 2125, 4, 5, 5, 84),
        (2126, 2127, 4, 5, 5, 85),
        (2128, 2129, 4, 5, 5, 86),
        (2130, 2131, 4, 5, 5, 87),
        (2132, 2133, 4, 5, 5, 88),
        (2134, 2135, 4, 5, 5, 89),
        (2136, 2137, 4, 5, 5, 90),
        (2138, 2139, 4, 5, 5, 91),
        (2140, 2141, 4, 5, 5, 92),
        (2142, 2143, 4, 5, 5, 93),
        (2144, 2145, 4, 5, 5, 94),
        (2146, 2147, 4, 5, 5, 95),
        (2148, 2149, 4, 5, 5, 96),
        (2150, 2151, 4, 5, 5, 97),
        (2152, 2153, 4, 5, 5, 98),
        (2154, 2155, 4, 5, 5, 99),
        (2156, 2157, 4, 5, 5, 100),
        (2158, 2159, 4, 5, 5, 101),
        (2160, 2161, 4, 5, 5, 102),
        (2162, 2163, 4, 5, 5, 103),
        (2164, 2165, 4, 5, 5, 104),
        (2166, 2167, 4, 5, 5, 105),
        (2168, 2169, 4, 5, 5, 106),
        (2170, 2171, 4, 5, 5, 107),
        (2172, 2173, 4, 5, 5, 108),
        (2174, 2175, 4, 5, 5, 109),
        (2176, 2177, 4, 5, 5, 110),
        (2178, 2179, 4, 5, 5, 111),
        (2180, 2181, 4, 5, 5, 112),
        (2182, 2183, 4, 5, 5, 113),
        (2184, 2185, 4, 5, 5, 114),
        (2186, 2187, 4, 5, 5, 115),
        (2188, 2189, 4, 5, 5, 116),
        (2190, 2191, 4, 5, 5, 117),
        (2192, 2193, 4, 5, 5, 118),
        (2194, 2195, 4, 5, 5, 119),
        (2196, 2197, 4, 5, 5, 120),
        (2198, 2199, 4, 5, 5, 121),
        (2200, 2201, 4, 5, 5, 122),
        (2202, 2203, 4, 5, 5, 123),
        (2204, 2205, 4, 5, 5, 124),
        (2206, 2207, 4, 5, 5, 125),
        (2208, 2209, 4, 5, 5, 126),
        (2210, 2211, 4, 5, 5, 127),
        (2212, 2213, 4, 5, 5, 128),
        (2214, 2215, 4, 5, 5, 129),
        (2216, 2217, 4, 5, 5, 130),
        (2218, 2219, 4, 5, 5, 131),
        (2220, 2221, 4, 5, 5, 132),
        (2222, 2223, 4, 5, 5, 133),
        (2224, 2225, 4, 5, 5, 134),
        (2226, 2227, 4, 5, 5, 135),
        (2228, 2229, 4, 5, 5, 136),
        (2230, 2231, 4, 5, 5, 137),
        (2232, 2233, 4, 5, 5, 138),
        (2234, 2235, 4, 5, 5, 139),
        (2240, 2241, 4, 5, 5, 140),
        (2242, 2243, 4, 5, 5, 141),
        (2244, 2245, 4, 5, 5, 142),
        (2246, 2247, 4, 5, 5, 143),
        (2248, 2249, 4, 5, 5, 144),
        (2250, 2251, 4, 5, 5, 145),
        (2252, 2253, 4, 5, 5, 146),
        (2254, 2255, 4, 5, 5, 147),
        (2256, 2257, 4, 5, 5, 148),
        (2258, 2259, 4, 5, 5, 149),
        (2260, 2261, 4, 5, 5, 150),
        (2262, 2263, 4, 5, 5, 151),
        (2264, 2265, 4, 5, 5, 152),
        (2266, 2267, 4, 5, 5, 153),
        (2268, 2269, 4, 5, 5, 154),
        (2270, 2271, 4, 5, 5, 155),
        (2272, 2273, 4, 5, 5, 156),
        (2274, 2275, 4, 5, 5, 157),
        (2276, 2277, 4, 5, 5, 158),
        (2278, 2279, 4, 5, 5, 159),
        (2280, 2281, 4, 5, 5, 160),
        (2282, 2283, 4, 5, 5, 161),
        (2284, 2285, 4, 5, 5, 162),
        (2286, 2287, 4, 5, 5, 163),
        (2288, 2289, 4, 5, 5, 164),
        (2290, 2291, 4, 5, 5, 165),
        (2292, 2293, 4, 5, 5, 166),
        (2294, 2295, 4, 5, 5, 167),
        (2296, 2297, 4, 5, 5, 168),
        (2298, 2299, 4, 5, 5, 169),
        (2300, 2301, 4, 5, 5, 170),
        (2302, 2303, 4, 5, 5, 171),
        (2304, 2305, 4, 5, 5, 172),
        (2306, 2307, 4, 5, 5, 173),
        (2308, 2309, 4, 5, 5, 174),
        (2310, 2311, 4, 5, 5, 175),
        (2312, 2313, 4, 5, 5, 176),
        (2314, 2315, 4, 5, 5, 177),
        (2316, 2317, 4, 5, 5, 178),
        (2318, 2319, 4, 5, 5, 179),
        (2320, 2321, 4, 5, 5, 180),
        (2322, 2323, 4, 5, 5, 181),
        (2324, 2325, 4, 5, 5, 182),
        (2326, 2327, 4, 5, 5, 183),
        (2328, 2329, 4, 5, 5, 184),
        (2330, 2331, 4, 5, 5, 185),
        (2332, 2333, 4, 5, 5, 186),
        (2334, 2335, 4, 5, 5, 187),
        (2336, 2337, 4, 5, 5, 188),
        (2338, 2339, 4, 5, 5, 189),
        (2340, 2341, 4, 5, 5, 190),
        (2342, 2343, 4, 5, 5, 191),
        (2344, 2345, 4, 5, 5, 192),
        (2346, 2347, 4, 5, 5, 193),
        (2348, 2349, 4, 5, 5, 194),
        (2350, 2351, 4, 5, 5, 195),
        (2352, 2353, 4, 5, 5, 196),
        (2354, 2355, 4, 5, 5, 197),
        (2356, 2357, 4, 5, 5, 198),
        (2358, 2359, 4, 5, 5, 199),
        (2360, 2361, 4, 5, 5, 200),
        (2362, 2363, 4, 5, 5, 201),
        (2364, 2365, 4, 5, 5, 202),
        (2366, 2367, 4, 5, 5, 203),
        (2368, 2369, 4, 5, 5, 204),
        (2370, 2371, 4, 5, 5, 205),
        (2372, 2373, 4, 5, 5, 206),
        (2374, 2375, 4, 5, 5, 207),
        (2376, 2377, 4, 5, 5, 208),
        (2378, 2379, 4, 5, 5, 209),
        (2380, 2381, 4, 5, 5, 210),
        (2382, 2383, 4, 5, 5, 211),
        (2384, 2385, 4, 5, 5, 212),
        (2386, 2387, 4, 5, 5, 213),
        (2388, 2389, 4, 5, 5, 214),
        (2390, 2391, 4, 5, 5, 215),
        (2392, 2393, 4, 5, 5, 216),
        (2394, 2395, 4, 5, 5, 217),
        (2396, 2397, 4, 5, 5, 218),
        (2398, 2399, 4, 5, 5, 219),
        (2400, 2401, 4, 5, 5, 220),
        (2402, 2403, 4, 5, 5, 221),
        (2404, 2405, 4, 5, 5, 222),
        (2406, 2407, 4, 5, 5, 223),
        (2408, 2409, 4, 5, 5, 224),
        (2410, 2411, 4, 5, 5, 225),
        (2412, 2413, 4, 5, 5, 226),
        (2414, 2415, 4, 5, 5, 227),
        (2416, 2417, 4, 5, 5, 228),
        (2418, 2419, 4, 5, 5, 229),
        (2420, 2421, 4, 5, 5, 230),
        (2422, 2423, 4, 5, 5, 231),
        (2424, 2425, 4, 5, 5, 232),
        (2426, 2427, 4, 5, 5, 233),
        (2428, 2429, 4, 5, 5, 234),
        (2430, 2431, 4, 5, 5, 235),
        (2432, 2433, 4, 5, 5, 236),
        (2434, 2435, 4, 5, 5, 237),
        (2436, 2437, 4, 5, 5, 238),
        (2438, 2439, 4, 5, 5, 239),
        (2440, 2441, 4, 5, 5, 240),
        (2442, 2443, 4, 5, 5, 241),
        (2444, 2445, 4, 5, 5, 242),
        (2446, 2447, 4, 5, 5, 243),
        (2448, 2449, 4, 5, 5, 244),
        (2450, 2451, 4, 5, 5, 245),
        (2452, 2453, 4, 5, 5, 246),
        (2454, 2455, 4, 5, 5, 247),
        (2456, 2457, 4, 5, 5, 248),
        (2458, 2459, 4, 5, 5, 249),
        (2460, 2461, 4, 5, 5, 250),
        (2462, 2463, 4, 5, 5, 251),
        (2464, 2465, 4, 5, 5, 252),
        (2466, 2467, 4, 5, 5, 253),
        (2468, 2469, 4, 5, 5, 254),
        (2470, 2471, 4, 5, 5, 255),
        (2472, 2473, 4, 5, 5, 256),
        (2474, 2475, 4, 5, 5, 257),
        (2476, 2477, 4, 5, 5, 258),
        (2478, 2479, 4, 5, 5, 259),
        (2480, 2481, 4, 5, 5, 260),
        (2482, 2483, 4, 5, 5, 261),
        (2484, 2485, 4, 5, 5, 262),
        (2486, 2487, 4, 5, 5, 263),
        (2488, 2489, 4, 5, 5, 264),
        (2490, 2491, 4, 5, 5, 265),
        (2492, 2493, 4, 5, 5, 266),
        (2494, 2495, 4, 5, 5, 267),
        (2496, 2497, 4, 5, 5, 268),
        (2498, 2499, 4, 5, 5, 269),
        (2500, 2501, 4, 5, 5, 270),
        (2502, 2503, 4, 5, 5, 271),
        (2504, 2505, 4, 5, 5, 272),
        (2506, 2507, 4, 5, 5, 273),
        (2508, 2509, 4, 5, 5, 274),
        (2510, 2511, 4, 5, 5, 275),
        (2512, 2513, 4, 5, 5, 276),
        (2514, 2515, 4, 5, 5, 277),
        (2516, 2517, 4, 5, 5, 278),
        (2518, 2519, 4, 5, 5, 279),
        (2520, 2521, 4, 5, 5, 280),
        (2522, 2523, 4, 5, 5, 281),
        (2524, 2525, 4, 5, 5, 282),
        (2526, 2527, 4, 5, 5, 283),
        (2528, 2529, 4, 5, 5, 284),
        (2530, 2531, 4, 5, 5, 285),
        (2532, 2533, 4, 5, 5, 286),
        (2534, 2535, 4, 5, 5, 287),
        (2536, 2537, 4, 5, 5, 288),
        (2538, 2539, 4, 5, 5, 289),
        (2540, 2541, 4, 5, 5, 290),
        (2542, 2543, 4, 5, 5, 291),
        (2544, 2545, 4, 5, 5, 292),
        (2546, 2547, 4, 5, 5, 293),
        (2548, 2549, 4, 5, 5, 294),
        (2550, 2551, 4, 5, 5, 295),
        (2552, 2553, 4, 5, 5, 296),
        (2554, 2555, 4, 5, 5, 297),
        (2556, 2557, 4, 5, 5, 298),
        (2558, 2559, 4, 5, 5, 299),
        (2560, 2561, 4, 5, 5, 300),
        (2562, 2563, 4, 5, 5, 301),
        (2564, 2565, 4, 5, 5, 302),
        (2566, 2567, 4, 5, 5, 303),
        (2568, 2569, 4, 5, 5, 304),
        (2570, 2571, 4, 5, 5, 305),
        (2572, 2573, 4, 5, 5, 306),
        (2574, 2575, 4, 5, 5, 307),
        (2576, 2577, 4, 5, 5, 308),
        (2578, 2579, 4, 5, 5, 309),
        (2580, 2581, 4, 5, 5, 310),
        (2582, 2583, 4, 5, 5, 311),
        (2584, 2585, 4, 5, 5, 312),
        (2586, 2587, 4, 5, 5, 313),
        (2588, 2589, 4, 5, 5, 314),
        (2590, 2591, 4, 5, 5, 315),
        (2592, 2593, 4, 5, 5, 316),
        (2594, 2595, 4, 5, 5, 317),
        (2596, 2597, 4, 5, 5, 318),
        (2598, 2599, 4, 5, 5, 319),
        (2600, 2601, 4, 5, 5, 320),
        (2602, 2603, 4, 5, 5, 321),
        (2604, 2605, 4, 5, 5, 322),
        (2606, 2607, 4, 5, 5, 323),
        (2608, 2609, 4, 5, 5, 324),
        (2610, 2611, 4, 5, 5, 325),
        (2612, 2613, 4, 5, 5, 326),
        (2614, 2615, 4, 5, 5, 327),
        (2616, 2617, 4, 5, 5, 328),
        (2618, 2619, 4, 5, 5, 329),
        (2620, 2621, 4, 5, 5, 330),
        (2622, 2623, 4, 5, 5, 331),
        (2624, 2625, 4, 5, 5, 332),
        (2626, 2627, 4, 5, 5, 333),
        (2628, 2629, 4, 5, 5, 334),
        (2630, 2631, 4, 5, 5, 335),
        (2632, 2633, 4, 5, 5, 336),
        (2634, 2635, 4, 5, 5, 337),
        (2636, 2637, 4, 5, 5, 338),
        (2638, 2639, 4, 5, 5, 339),
        (2640, 2641, 4, 5, 5, 340),
        (2642, 2643, 4, 5, 5, 341),
        (2644, 2645, 4, 5, 5, 342),
        (2646, 2647, 4, 5, 5, 343),
        (2648, 2649, 4, 5, 5, 344),
        (2650, 2651, 4, 5, 5, 345),
        (2652, 2653, 4, 5, 5, 346),
        (2654, 2655, 4, 5, 5, 347),
        (2656, 2657, 4, 5, 5, 348),
        (2658, 2659, 4, 5, 5, 349),
        (2660, 2661, 4, 5, 5, 350),
        (2662, 2663, 4, 5, 5, 351),
        (2664, 2665, 4, 5, 5, 352),
        (2666, 2667, 4, 5, 5, 353),
        (2668, 2669, 4, 5, 5, 354),
        (2670, 2671, 4, 5, 5, 355),
        (2672, 2673, 4, 5, 5, 356),
        (2674, 2675, 4, 5, 5, 357),
        (2676, 2677, 4, 5, 5, 358),
        (2678, 2679, 4, 5, 5, 359),
        (2680, 2681, 4, 5, 5, 360),
        (2682, 2683, 4, 5, 5, 361),
        (2684, 2685, 4, 5, 5, 362),
        (2686, 2687, 4, 5, 5, 363),
        (2688, 2689, 4, 5, 5, 364),
        (2690, 2691, 4, 5, 5, 365),
        (2692, 2693, 4, 5, 5, 366),
        (2694, 2695, 4, 5, 5, 367),
        (2696, 2697, 4, 5, 5, 368),
        (2698, 2699, 4, 5, 5, 369),
        (2700, 2701, 4, 5, 5, 370),
        (2702, 2703, 4, 5, 5, 371),
        (2704, 2705, 4, 5, 5, 372),
        (2706, 2707, 4, 5, 5, 373),
        (2708, 2709, 4, 5, 5, 374),
        (2710, 2711, 4, 5, 5, 375),
        (2712, 2713, 4, 5, 5, 376),
        (2714, 2715, 4, 5, 5, 377),
        (2716, 2717, 4, 5, 5, 378),
        (2718, 2719, 4, 5, 5, 379),
        (2720, 2721, 4, 5, 5, 380),
        (2722, 2723, 4, 5, 5, 381),
        (2724, 2725, 4, 5, 5, 382),
        (2726, 2727, 4, 5, 5, 383),
        (2728, 2729, 4, 5, 5, 384),
        (2730, 2731, 4, 5, 5, 385),
        (2732, 2733, 4, 5, 5, 386),
        (2734, 2735, 4, 5, 5, 387),
        (2736, 2737, 4, 5, 5, 388),
        (2738, 2739, 4, 5, 5, 389),
        (2740, 2741, 4, 5, 5, 390),
        (2742, 2743, 4, 5, 5, 391),
        (2744, 2745, 4, 5, 5, 392),
        (2746, 2747, 4, 5, 5, 393),
        (2748, 2749, 4, 5, 5, 394),
        (2750, 2751, 4, 5, 5, 395),
        (2752, 2753, 4, 5, 5, 396),
        (2754, 2755, 4, 5, 5, 397),
        (2756, 2757, 4, 5, 5, 398),
        (2758, 2759, 4, 5, 5, 399),
        (2760, 2761, 4, 5, 5, 400),
        (2762, 2763, 4, 5, 5, 401),
        (2764, 2765, 4, 5, 5, 402),
        (2766, 2767, 4, 5, 5, 403),
        (2768, 2769, 4, 5, 5, 404),
        (2770, 2771, 4, 5, 5, 405),
        (2772, 2773, 4, 5, 5, 406),
        (2774, 2775, 4, 5, 5, 407),
        (2776, 2777, 4, 5, 5, 408),
        (2778, 2779, 4, 5, 5, 409),
        (2780, 2781, 4, 5, 5, 410),
        (2782, 2783, 4, 5, 5, 411),
        (2784, 2785, 4, 5, 5, 412),
        (2786, 2787, 4, 5, 5, 413),
        (2788, 2789, 4, 5, 5, 414),
        (2790, 2791, 4, 5, 5, 415),
        (2792, 2793, 4, 5, 5, 416),
        (2794, 2795, 4, 5, 5, 417),
        (2796, 2797, 4, 5, 5, 418),
        (2798, 2799, 4, 5, 5, 419),
        (2800, 2801, 4, 5, 5, 420),
        (2802, 2803, 4, 5, 5, 421),
        (2804, 2805, 4, 5, 5, 422),
        (2806, 2807, 4, 5, 5, 423),
        (2808, 2809, 4, 5, 5, 424),
        (2810, 2811, 4, 5, 5, 425),
        (2812, 2813, 4, 5, 5, 426),
        (2814, 2815, 4, 5, 5, 427),
        (2816, 2817, 4, 5, 5, 428),
        (2818, 2819, 4, 5, 5, 429),
        (2820, 2821, 4, 5, 5, 430),
        (2822, 2823, 4, 5, 5, 431),
        (2824, 2825, 4, 5, 5, 432),
        (2826, 2827, 4, 5, 5, 433),
        (2828, 2829, 4, 5, 5, 434),
        (2830, 2831, 4, 5, 5, 435),
        (2832, 2833, 4, 5, 5, 436),
        (2834, 2835, 4, 5, 5, 437),
        (2836, 2837, 4, 5, 5, 438),
        (2838, 2839, 4, 5, 5, 439),
        (2840, 2841, 4, 5, 5, 440),
        (2842, 2843, 4, 5, 5, 441),
        (2844, 2845, 4, 5, 5, 442),
        (2846, 2847, 4, 5, 5, 443),
        (2848, 2849, 4, 5, 5, 444),
        (2850, 2851, 4, 5, 5, 445),
        (2852, 2853, 4, 5, 5, 446),
        (2854, 2855, 4, 5, 5, 447),
        (2856, 2857, 4, 5, 5, 448),
        (2858, 2859, 4, 5, 5, 449),
        (2860, 2861, 4, 5, 5, 450),
        (2862, 2863, 4, 5, 5, 451),
        (2864, 2865, 4, 5, 5, 452),
    ]

    # Build lookup: paragraph_id -> metadata dict
    para_meta = {}
    for start, end, part, section, chapter, article in CCC_STRUCTURE:
        for pid in range(start, end + 1):
            if pid not in para_meta:
                para_meta[pid] = {
                    'part': part,
                    'section': section,
                    'chapter': chapter,
                    'article': article,
                }

    # Fill any remaining gaps by forwarding last known state
    last = {}
    for p in paragraphs:
        pid = p['id']
        if pid not in para_meta:
            para_meta[pid] = dict(last) if last else {'part': 1, 'section': None, 'chapter': None, 'article': None}
        last = para_meta[pid]

    inserted = 0
    for p in paragraphs:
        m = para_meta[p['id']]
        conn.execute(
            "INSERT INTO ccc_sections VALUES (?, ?, ?, ?, ?, ?, ?)",
            (p['id'], m['part'], m['section'], m['chapter'], m['article'], None, p['text']),
        )
        inserted += 1

    try:
        conn.execute("INSERT INTO ccc_fts(ccc_fts) VALUES('rebuild')")
    except Exception:
        pass  # FTS rebuild optional
    print(f"  Catechism: {inserted} paragraphs with structural metadata.")


def compile_prayers(conn: sqlite3.Connection, lang: str) -> None:
    path = os.path.join(CONTENT_DIR, "prayers", lang, "prayers.json")
    if not os.path.exists(path):
        print(f"  SKIP: {path} not found.")
        return
    with open(path) as f:
        prayers = json.load(f)

    if not prayers:
        print(f"  SKIP: prayers.json ({lang}) is empty.")
        return

    for p in prayers:
        conn.execute(
            "INSERT INTO prayers (id, language, title, body, source, category) VALUES (?, ?, ?, ?, ?, ?)",
            (p["id"], lang, p["title"], p["body"], p.get("source"), p["category"]),
        )
        for tag in p.get("tags", []):
            conn.execute(
                "INSERT INTO prayer_tags (prayer_id, language, tag) VALUES (?, ?, ?)",
                (p["id"], lang, tag),
            )

    conn.execute("INSERT INTO prayers_fts(prayers_fts) VALUES('rebuild')")
    print(f"  Prayers ({lang}): {len(prayers)} entries indexed.")


def compile_novenas(conn: sqlite3.Connection, lang: str) -> None:
    path = os.path.join(CONTENT_DIR, "novenas", lang, "novenas.json")
    if not os.path.exists(path):
        print(f"  SKIP: {path} not found.")
        return
    with open(path) as f:
        novenas = json.load(f)

    if not novenas:
        print(f"  SKIP: novenas.json ({lang}) is empty.")
        return

    for n in novenas:
        conn.execute(
            "INSERT INTO novenas (id, language, title, description, total_days, feast_day) VALUES (?, ?, ?, ?, ?, ?)",
            (n["id"], lang, n["title"], n.get("description"),
             n.get("total_days", 9), n.get("feast_day")),
        )
        for day in n["days"]:
            conn.execute(
                "INSERT INTO novena_days (novena_id, language, day_number, title, body) VALUES (?, ?, ?, ?, ?)",
                (n["id"], lang, day["day"], day.get("title"), day["body"]),
            )
    print(f"  Novenas ({lang}): {len(novenas)} entries loaded.")


def compile_rosary(conn: sqlite3.Connection, lang: str, variant: str = "dominican") -> None:
    path = os.path.join(CONTENT_DIR, "rosary", lang, "mysteries.json")
    if not os.path.exists(path):
        print(f"  SKIP: content/rosary/{lang}/mysteries.json not found.")
        return

    with open(path) as f:
        mystery_sets = json.load(f)

    # ── Sequence definitions ──────────────────────────────────────────────────
    INTRO_EN = [
        ("apostles-creed", None),
        ("our-father",     None),
        ("hail-mary",      "For an increase in Faith"),
        ("hail-mary",      "For an increase in Hope"),
        ("hail-mary",      "For an increase in Charity"),
        ("glory-be",       None),
    ]
    INTRO_PT = [
        ("apostles-creed", None),
        ("our-father",     None),
        ("hail-mary",      "Por um aumento em Fé"),
        ("hail-mary",      "Por um aumento em Esperança"),
        ("hail-mary",      "Por um aumento em Caridade"),
        ("glory-be",       None),
    ]
    INTRO_LA = [
        ("apostles-creed", None),
        ("our-father",     None),
        ("hail-mary",      "Ad augendam fidem"),
        ("hail-mary",      "Ad augendam spem"),
        ("hail-mary",      "Ad augendam caritatem"),
        ("glory-be",       None),
    ]
    # Fátima opening: Deus in adjutorium + Glory Be (no Our Father or Hail Marys)
    INTRO_FATIMA_PT = [
        ("deus-in-adjutorium", None),
        ("glory-be",           None),
    ]
    # Fátima closing: 3 Hail Marys (faith/hope/charity) then Hail Holy Queen
    CLOSING_FATIMA_PT = [
        ("hail-mary",       "Por um aumento em Fé"),
        ("hail-mary",       "Por um aumento em Esperança"),
        ("hail-mary",       "Por um aumento em Caridade"),
        ("hail-holy-queen", None),
    ]

    if variant == "fatima":
        INTRO = INTRO_FATIMA_PT
        CLOSING = CLOSING_FATIMA_PT
        EXTRA_DECADE = ["oh-maria-concebida", "fatima-prayer"]
    elif lang == "la":
        INTRO = INTRO_LA
        CLOSING = [("hail-holy-queen", None)]
        EXTRA_DECADE = ["fatima-prayer"]
    elif lang in ("pt-BR", "pt-PT"):
        INTRO = INTRO_PT
        CLOSING = [("hail-holy-queen", None)]
        EXTRA_DECADE = ["fatima-prayer"]
    else:
        INTRO = INTRO_EN
        CLOSING = [("hail-holy-queen", None)]
        EXTRA_DECADE = ["fatima-prayer"]

    # ── Insert beads ──────────────────────────────────────────────────────────
    def insert_bead(ms_id, pos, prayer_id, mystery_title=None, mystery_number=None,
                    mystery_scripture=None, mystery_meditation=None):
        conn.execute(
            """INSERT INTO mystery_beads
               (mystery_id, language, variant, position, prayer_id, mystery_title,
                mystery_number, mystery_scripture, mystery_meditation)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (ms_id, lang, variant, pos, prayer_id, mystery_title,
             mystery_number, mystery_scripture, mystery_meditation),
        )

    total_beads = 0
    for ms in mystery_sets:
        # mysteries rows are shared across variants; only insert once per (id, language)
        conn.execute(
            "INSERT OR IGNORE INTO mysteries (id, language, name, traditional_days) VALUES (?, ?, ?, ?)",
            (ms["id"], lang, ms["name"], ms.get("traditional_days")),
        )

        position = 1

        for prayer_id, intention in INTRO:
            insert_bead(ms["id"], position, prayer_id, mystery_title=intention)
            position += 1

        for m in ms["mysteries"]:
            # Mystery announcement — dedicated page, no prayer_id
            insert_bead(ms["id"], position, None,
                        mystery_number=m["number"], mystery_title=m["title"],
                        mystery_scripture=m.get("scripture"), mystery_meditation=m.get("meditation"))
            position += 1

            insert_bead(ms["id"], position, "our-father", mystery_number=m["number"])
            position += 1

            for _ in range(10):
                insert_bead(ms["id"], position, "hail-mary", mystery_number=m["number"])
                position += 1

            insert_bead(ms["id"], position, "glory-be", mystery_number=m["number"])
            position += 1

            for prayer_id in EXTRA_DECADE:
                insert_bead(ms["id"], position, prayer_id, mystery_number=m["number"])
                position += 1

        for prayer_id, intention in CLOSING:
            insert_bead(ms["id"], position, prayer_id, mystery_title=intention)
            position += 1

        total_beads += position - 1
        print(f"  {ms['name']} ({variant}): {position - 1} beads")

    print(f"  Rosary ({lang}, {variant}): {len(mystery_sets)} mystery sets, {total_beads} total beads.")


def compile_saints(conn: sqlite3.Connection, lang: str) -> None:
    path = os.path.join(CONTENT_DIR, "saints", lang, "saints.json")
    if not os.path.exists(path):
        print(f"  SKIP: {path} not found.")
        return
    with open(path) as f:
        saints = json.load(f)

    if not saints:
        print(f"  SKIP: saints.json ({lang}) is empty.")
        return

    # category is an untranslated key the app uses for avatar colours, so always take it
    # from the English file in case a translation localised it.
    en_categories = {}
    if lang != "en":
        with open(os.path.join(CONTENT_DIR, "saints", "en", "saints.json")) as f:
            en_categories = {e["id"]: e["category"] for e in json.load(f)}

    for s in saints:
        conn.execute(
            "INSERT OR REPLACE INTO saints (id, language, name, feast_date, short_bio, full_bio, patronage, category, rank) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (s["id"], lang, s["name"], s.get("feast_date"), s["short_bio"], s["full_bio"],
             s.get("patronage"), en_categories.get(s["id"], s["category"]), s.get("rank")),
        )
    print(f"  Saints ({lang}): {len(saints)} entries loaded.")


# This file contains the compile_divine_office function and helpers.
# Append this to compile_content.py.

import os, re, json, sqlite3

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT_DIR = os.path.join(REPO_ROOT, "content")

_txt_cache = {}


def _parse_rank(rank):
    if not rank:
        return ""
    if rank.startswith(";;"):
        parts = rank.split(";;")
        if len(parts) >= 2:
            style = parts[1].strip()
            if style in ("Duplex", "Semiduplex", "Simplex", "Duplex optional",
                         "Triumph", "Ferial", "Feria"):
                return style
            return style
    cleaned = re.sub(r"\s*\(sed [^)]+\)", "", rank).strip()
    parts = cleaned.split()
    best_end = len(parts)
    for size in range(len(parts) - 1, 3, -1):
        first = " ".join(parts[:size])
        rest = " ".join(parts[size:])
        if first in rest:
            best_end = size
            break
    cleaned = " ".join(parts[:best_end]).strip()
    if not cleaned or len(cleaned) > 80:
        return ""
    return cleaned


def _clean_title(title):
    if not title:
        return ""
    cleaned = re.sub(r"\s*\(sed [^)]+\)", "", title).strip()
    parts = cleaned.split()
    best_end = len(parts)
    for size in range(len(parts) - 1, 3, -1):
        first = " ".join(parts[:size])
        rest = " ".join(parts[size:])
        if first in rest:
            best_end = size
            break
    return " ".join(parts[:best_end]).strip()


def _normalize_office_type(office_type):
    if not office_type:
        return ""
    t = office_type.lower().strip()
    if t in ("laudes", "laudes/", "laudes 1", "laudes 2", "laudes 3"):
        return "Laudes"
    if t in ("vespera", "vespers", "vesper", "vesp", "vespera/", "vespers/"):
        return "Vespers"
    if t in ("matutinum", "matins", "matutine", "mat"):
        return "Matins"
    if t in ("completorium", "compline"):
        return "Compline"
    if t in ("prima", "prime", "pr"):
        return "Prime"
    if t in ("tertia", "terce", "ter"):
        return "Terce"
    if t in ("sexta", "sext", "sex"):
        return "Sext"
    if t in ("nona", "none", "non"):
        return "None"
    return office_type


def _load_txt_file(filename, horas_dir=""):
    base = horas_dir if horas_dir else os.path.join(
        REPO_ROOT, "divinum-officium", "web", "www", "horas", "Latin"
    )
    psalterium = os.path.join(base, "Psalterium", "Psalmi")
    path = os.path.join(psalterium, filename)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    sections = {}
    current = None
    pending_refs = []
    pending_ant_idx = None

    def _flush():
        nonlocal pending_refs, pending_ant_idx
        if pending_refs and pending_ant_idx is not None and sections.get(current):
            sections[current][pending_ant_idx]["refs"].extend(pending_refs)
        pending_refs.clear()
        pending_ant_idx = None

    for raw in lines:
        line = raw.strip()
        if not line:
            pending_refs.clear()
            pending_ant_idx = None
            continue
        if line.startswith("[") and line.endswith("]"):
            _flush()
            current = line[1:-1]
            sections.setdefault(current, [])
        elif current is None:
            continue
        elif line.startswith("("):
            _flush()
            sections[current].append({"type": "rubric", "antiphon": None, "text": line, "refs": []})
        elif line.startswith("V. ") or line.startswith("R. "):
            _flush()
            sections[current].append({"type": "versicle", "antiphon": None, "text": line, "refs": []})
        elif "=" in line:
            _flush()
            ant_text = line.split("=", 1)[1].strip()
            idx = len(sections[current])
            sections[current].append({
                "type": "ant" if ant_text else "bare",
                "antiphon": ant_text or None,
                "text": line,
                "refs": [],
            })
            pending_ant_idx = idx
        elif ";;" in line:
            _flush()
            ant_text, ref_part = line.split(";;", 1)
            refs = [r.strip() for r in ref_part.replace(",", ";").split(";") if r.strip()]
            sections[current].append({
                "type": "ant" if ant_text.strip() else "bare",
                "antiphon": ant_text.strip() or None,
                "text": line,
                "refs": refs,
            })
        else:
            refs = [r.strip() for r in line.replace(",", ";").split(";") if r.strip()]
            if refs:
                if pending_ant_idx is not None and sections.get(current):
                    sections[current][pending_ant_idx]["refs"].extend(refs)
                else:
                    sections[current].append({"type": "bare", "antiphon": None, "text": line, "refs": list(refs)})

    _flush()
    return sections


_VERSE_CACHE = {}
_VULGATE_PSALMS_BOOK_ID = 2022
_VULGATE_ET_PSALMS_BOOK_ID = 3022

# Commune fallback chain for feasts whose source doesn't define
# Lectio1/2/3 or Responsory1/2/3. When a commune lacks a key, the next
# commune in the chain is consulted. Cached per-process.
_COMMUNE_FALLBACK_CHAIN = {
    "C1":  ["C1p", "C1a"],
    "C1a": ["C1", "C1p", "C1ap"],
    "C2":  ["C2a", "C2p"],
    "C2a": ["C2", "C2-1", "C2p"],
    "C2b": ["C2", "C2a"],
    "C3":  ["C3a", "C3p"],
    "C4":  ["C4a", "C4b"],
    "C4a": ["C4", "C4b"],
    "C4b": ["C4", "C2b"],
    "C5":  ["C5a", "C5b", "C4"],
    "C5a": ["C5", "C4a", "C4"],
    "C5b": ["C5", "C4"],
    "C6":  ["C6a"],
    "C6a": ["C6"],
    "C7":  ["C6", "C6a"],
    "C7a": ["C6a"],
    "C11": ["C12"],
}
_COMMUNE_DATA_CACHE: dict[str, dict[str, str]] = {}


def _resolve_commune_from_title(title: str) -> str | None:
    """
    Map a feast's Officium title to the appropriate Commune file.
    Returns the commune name (e.g. "C5") or None if no match.

    The Divinum Officium convention: feasts with "[Saint], Confessor" or
    "[Saint], Virgin and Martyr" inherit the 1st-nocturn readings and
    responsories from the matching commune (C5, C6, etc.). The Officium
    title keywords drive the lookup.
    """
    if not title:
        return None
    t = title.lower()
    # 0. Vigil/Octave/Within-Octave of a specific saint — inherit the parent
    #    feast's commune. Common cases:
    if "st. stephen" in t or "s. stephen" in t or "stephen" in t:
        return "C2a"  # deacon/martyr
    if "holy innocents" in t:
        return "C2a"
    if "sts. peter and paul" in t or "st. peter and paul" in t or "peter and paul" in t:
        return "C1"
    if "st. matthias" in t or "s. matthias" in t or "matthias" in t:
        return "C1"
    if "st. john" in t and "evangelist" in t:
        return "C1a"
    if "st. john" in t and "baptist" in t:
        return "C5"  # Baptist was a Confessor (Matins Office treats him as one)
    if "nativity of our lord" in t or "nativity of the lord" in t or "christmas" in t:
        return "C1"  # Christmas uses Angel/Shepherd sections
    if "epiphany" in t:
        return "C5"  # default
    if "ascension" in t:
        return "C1"  # Ascension uses Apostle commune
    if "vigil" in t and "apostle" in t:
        return "C1"
    if "vigil" in t and "evangelist" in t:
        return "C1a"
    if "vigil" in t and "martyr" in t:
        return "C2a"
    if "vigil" in t and "confessor" in t:
        return "C5"
    if "vigil" in t and "virgin" in t:
        return "C6a"
    # 1. Most specific: combinations
    if "blessed virgin mary" in t or "beatae mariae virginis" in t or "b.m.v." in t:
        return "C11"
    if "evangelist" in t:
        return "C1a"
    # Handle "Apostels" (common typo in source) and other apostle variants
    if "apostle" in t or "apostles" in t or "apostels" in t:
        return "C1"
    # 2. Widows (check before Martyr/Virgin to avoid false matches)
    if "widow" in t and "martyr" in t:
        return "C7"
    if "widow" in t:
        return "C7a"
    # 3. Virgins
    if "virgin" in t and "martyr" in t:
        return "C6"
    if "virgin" in t:
        return "C6a"
    # 4. Martyrs
    if "martyr" in t and "pope" in t:
        return "C2b"
    if "martyr" in t and "bishop" in t:
        return "C2"
    if "martyr" in t and ("companion" in t or "companions" in t or "mm." in t):
        return "C3"
    if "martyr" in t:
        return "C2a"
    # 5. Confessors / Doctors
    if "confessor" in t and "bishop" in t and "doctor" in t:
        return "C4a"
    if "pope" in t and "doctor" in t:
        return "C4b"
    if "bishop" in t and "doctor" in t:
        return "C4a"
    if "bishop" in t and "confessor" in t:
        return "C4"
    if "pope" in t:
        return "C4b"
    if "doctor" in t and "bishop" in t:
        return "C4a"
    if "doctor" in t:
        return "C5a"
    if "confessor" in t:
        return "C5"
    # 6. Monastics
    if "abbot" in t or "abbess" in t or "monk" in t or "religious" in t:
        return "C5b"
    return None


def _load_commune_office(do_dir: str, commune_name: str) -> dict[str, str]:
    """
    Load a commune's JSON file from content/divine_office/data/commune/
    and return a flat {section_name: text} dict (later items override
    earlier ones, mirroring the JSON merge). Returns empty dict if the
    commune file doesn't exist.
    """
    en_lang = globals().get("_compile_lang", "la")
    cache_key = f"{commune_name}:{en_lang}"
    if cache_key in _COMMUNE_DATA_CACHE:
        return _COMMUNE_DATA_CACHE[cache_key]
    commune_path = os.path.join(do_dir, "commune", f"{commune_name}.json")
    flat: dict[str, str] = {}
    if os.path.exists(commune_path):
        try:
            with open(commune_path) as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        for k, v in item.items():
                            if isinstance(v, str) and v and not k.startswith("_"):
                                flat[k] = v
        except (json.JSONDecodeError, OSError):
            pass

    # For English rows, overlay the English txt sections on top of the
    # JSON-derived dict (the same overlay pattern used for sancti).
    if en_lang == "en":
        horas_dir = globals().get("_compile_horas_dir")
        if horas_dir:
            en_path = os.path.join(horas_dir, "Commune", f"{commune_name}.txt")
            if os.path.exists(en_path):
                en_secs = _load_txt_sections_flat(en_path)
                _meta_keys = ("Rank", "Rule", "Comment")
                for k, v in en_secs.items():
                    if k in _meta_keys:
                        continue
                    if v and v.strip():
                        flat[k] = v

    _COMMUNE_DATA_CACHE[cache_key] = flat
    return flat


def _commune_fallback_lookup(do_dir: str, commune_name: str, *keys: str) -> str | None:
    """
    Look up `keys` (in order) in the commune chain. Returns the first
    non-empty value found, or None.

    E.g. _commune_fallback_lookup(do_dir, "C5", "Responsory1", "Responsory1 in 2 loco")
    would consult C5 → C5a → C5b → C4 for "Responsory1", then try
    "Responsory1 in 2 loco" in the same chain.
    """
    chain = [commune_name] + _COMMUNE_FALLBACK_CHAIN.get(commune_name, [])
    seen = set()
    for cname in chain:
        if cname in seen:
            continue
        seen.add(cname)
        cdata = _load_commune_office(do_dir, cname)
        for k in keys:
            v = cdata.get(k)
            if v and v.strip() and not v.startswith("@"):
                return v
    return None


def _expand_psalm_ref(conn, ref, lang: str = "la"):
    if not ref:
        return []
    ref = ref.strip()
    if not ref:
        return []
    m = re.match(r"^(\d+)(.*)$", ref)
    if not m:
        return []
    ps_id = int(m.group(1))
    suffix = m.group(2)

    # English uses the Vulgate English Translation (book 3022); Latin uses
    # the Vulgate (book 2022). Both share the same chapter/verse numbering.
    book_id = _VULGATE_ET_PSALMS_BOOK_ID if lang == "en" else _VULGATE_PSALMS_BOOK_ID

    if book_id not in _VERSE_CACHE:
        cu = conn.execute(
            "SELECT chapter, verse, text FROM verses WHERE book_id=? ORDER BY chapter, verse",
            (book_id,),
        )
        rows = cu.fetchall()
        verses_by_ch = {}
        for ch, vn, txt in rows:
            verses_by_ch.setdefault(ch, []).append((vn, txt))
        _VERSE_CACHE[book_id] = verses_by_ch
    verses_by_ch = _VERSE_CACHE[book_id]

    if ps_id not in verses_by_ch:
        return []
    all_verses = verses_by_ch[ps_id]

    if not suffix:
        return [f"{ps_id}:{vn}:{txt}" for vn, txt in all_verses]

    rm = re.match(r"^\((\d+)(?:[-']([\d]+))?(?:[-']([\d]+))?\)$", suffix)
    if rm:
        v_start = int(rm.group(1))
        v_end = int(rm.group(2)) if rm.group(2) else v_start
        return [f"{ps_id}:{vn}:{txt}" for vn, txt in all_verses if v_start <= vn <= v_end]

    return [f"{ps_id}:{vn}:{txt}" for vn, txt in all_verses]


def _build_blocks_from_txt_rows(sec_rows, conn, lang: str = "la"):
    """
    Convert parsed txt section rows into antiphon+verses blocks.

    Key invariant: antiphon rows (with inline or trailing refs) always start a new block.
    Bare ref rows accumulate into their own block(s) WITHOUT being paired with an
    antiphon from a previous section (antiphon rows are strictly per-section).

    Returns a list of dicts:
      {antiphon: str|null, verses: ["ps:vs:text", ...]}
    """
    blocks = []
    current_ant = None
    current_verses = []
    pending_bare = False  # True once we've seen a bare ref row; signals section changed

    for srow in sec_rows:
        s_type = srow.get("type", "bare")
        s_ant  = srow.get("antiphon")
        s_refs = srow.get("refs", [])

        # Versicles: close current block and store separately (skipped for display)
        if s_type == "versicle":
            if current_ant is not None:
                blocks.append({"antiphon": current_ant, "verses": current_verses})
                current_ant, current_verses = None, []
            continue

        if s_type == "ant" and s_ant:
            # Always start a new antiphon block (refs may follow on same or next line)
            if current_ant is not None:
                blocks.append({"antiphon": current_ant, "verses": current_verses})
            elif pending_bare and current_verses:
                # Closing a bare-verse section — no antiphon, just verses
                blocks.append({"antiphon": None, "verses": current_verses})
            current_ant = s_ant
            current_verses = []
            pending_bare = False
            for ref in s_refs:
                current_verses.extend(_expand_psalm_ref(conn, ref, lang=lang))

        elif s_type == "bare":
            # First bare ref after an antiphon row: close the antiphon block first
            if current_ant is not None:
                blocks.append({"antiphon": current_ant, "verses": current_verses})
                current_ant, current_verses = None, []
            pending_bare = True
            for ref in s_refs:
                current_verses.extend(_expand_psalm_ref(conn, ref, lang=lang))

    # Flush any remaining open block
    if current_ant is not None:
        blocks.append({"antiphon": current_ant, "verses": current_verses})
    elif current_verses:
        blocks.append({"antiphon": None, "verses": current_verses})

    return blocks


# ---------------------------------------------------------------------------
# Hymn lookup — builds a {section_key -> full_hymn_text} map from source files.
# Section keys mirror the `[Hymnus DayN Laudes]` / `[Hymnus DayN Vespera]` / etc.
# format used in Major Special.txt and Minor Special.txt.
# ---------------------------------------------------------------------------

_HYMN_TAG_PAT = re.compile(r"^\{:H-([^:}]+):\}")
_HYMN_SUBS_PAT = re.compile(r":s/([^/]*)/([^/]*)/")


def _strip_tag_from_line(line: str) -> str:
    """Remove a {:H-TagName:} prefix from a hymn text line."""
    return _HYMN_TAG_PAT.sub("", line)


def _apply_subs(text: str, subs: str) -> str:
    """Apply sed-style s/SEARCH/REPLACE/ substitutions to text."""
    for sub in subs.split("/;"):
        sub = sub.strip()
        if sub.startswith("s/"):
            parts = sub[2:].split("/", 2)
            if len(parts) == 3:
                text = text.replace(parts[1], parts[2])
    return text


def _build_hymn_lookup(horas_dir: str) -> dict[str, str]:
    """
    Scan Major Special.txt and Minor Special.txt and return a flat
    {section_key -> full_hymn_text} map for all hymn sections.
    """
    special_dir = os.path.join(horas_dir, "Psalterium", "Special")
    lookup: dict[str, str] = {}

    for fname in ("Major Special.txt", "Minor Special.txt", "Matutinum Special.txt"):
        path = os.path.join(special_dir, fname)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            current_key: str | None = None
            pending_tag: str | None = None
            pending_subs: str | None = None
            lines: list[str] = []

        with open(path, encoding="utf-8") as fh:
            current_key = None
            pending_tag = None
            pending_subs = None
            lines = []
            for raw in fh:
                line = raw.rstrip("\n")
                if line.startswith("[") and line.endswith("]"):
                    # Flush previous section
                    if current_key is not None and lines:
                        body = "\n".join(lines)
                        lookup[current_key] = body
                        # Also register under the bare tag key if present
                        if pending_tag:
                            lookup[f"@:Hymnus{pending_tag}"] = body
                    current_key = line[1:-1]  # e.g. "Hymnus Day1 Laudes"
                    lines = []
                    pending_tag = None
                    pending_subs = None
                    continue

                if current_key is None:
                    continue

                # Lines in hymn sections start with {:H-TagName:} (the tag marker)
                # or are continuation lines.
                if line.startswith("{:H-"):
                    m = _HYMN_TAG_PAT.match(line)
                    if m:
                        pending_tag = m.group(1)  # e.g. "LaudsFeria"
                    # Strip the tag and keep the rest as first text line
                    lines.append(_strip_tag_from_line(line))
                elif line.startswith("@:") or line.startswith("@Tempora"):
                    # Substitution reference: apply subs directly to accumulated lines
                    if ":" in line:
                        after_colon = line.split(":", 1)[1]
                        if "::" in after_colon:
                            ref_part, subs_part = after_colon.split("::", 1)
                        else:
                            ref_part = after_colon
                            subs_part = ""
                        # Check if the ref resolves to another section in the same file
                        ref_key = ref_part.strip()  # e.g. "Hymnus Day1 Laudes"
                        if ref_key in lookup:
                            resolved = lookup[ref_key]
                            if subs_part:
                                resolved = _apply_subs(resolved, subs_part)
                            lookup[current_key] = resolved
                            current_key = None
                            lines = []
                            pending_tag = None
                            pending_subs = None
                            continue
                    # Can't resolve inline — skip
                elif line.startswith("(") or line.startswith("  (") or line.strip() == "":
                    # Rubric / blank — skip
                    pass
                else:
                    lines.append(line)

            # Flush last section
            if current_key is not None and lines:
                lookup[current_key] = "\n".join(lines)

    return lookup


def _do_divine_office_backfill(conn, ferial_map, matins_map, hymn_lookup: dict[str, str], tag_to_text: dict[str, str], lang: str = "la", horas_dir: str = ""):
    print("  Loading Matins antiphons from matutinum.txt...")
    mat_secs = _load_txt_file("Psalmi matutinum.txt", horas_dir)
    matins_ant_by_day = {}
    for sec_key, sec_rows in mat_secs.items():
        if not sec_key.startswith("Day"):
            continue
        # Only `DayN` (digit-only) is a ferial Matins cycle. Skip DaymN, DayaN, etc.
        rest = sec_key[len("Day"):]
        if not rest or not rest[0].isdigit():
            continue
        try:
            day = int(rest)
        except ValueError:
            continue
        if day in matins_ant_by_day:
            continue
        for srow in sec_rows:
            if srow["type"] == "ant" and srow.get("antiphon"):
                matins_ant_by_day[day] = srow["antiphon"]
                break

    major_secs = _load_txt_file("Psalmi major.txt", horas_dir)
    laudes_ant_by_day = {}
    vespers_ant_by_day = {}
    for sec_key, sec_rows in major_secs.items():
        m = re.match(r"^Day(\d+)\s+(.*)$", sec_key)
        if not m:
            continue
        day = int(m.group(1))
        ot_raw = m.group(2).strip()
        if ot_raw.lower().startswith("laudes") and day not in laudes_ant_by_day:
            for srow in sec_rows:
                if srow["type"] == "ant" and srow.get("antiphon"):
                    laudes_ant_by_day[day] = srow["antiphon"]
                    break
        elif ot_raw.lower().startswith("vesper") and day not in vespers_ant_by_day:
            for srow in sec_rows:
                if srow["type"] == "ant" and srow.get("antiphon"):
                    vespers_ant_by_day[day] = srow["antiphon"]
                    break

    print("  Loading Completorium antiphons from Psalmi minor.txt...")
    minor_txt_path = os.path.join(
        horas_dir, "Psalterium", "Psalmi", "Psalmi minor.txt"
    )
    day_map = {"Dominica": 0, "Feria II": 1, "Feria III": 2, "Feria IV": 3,
               "Feria V": 4, "Feria VI": 5, "Sabbato": 6}
    completorium_ant_by_day = {}
    in_completorium = False
    with open(minor_txt_path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if line.startswith("[") and line.endswith("]"):
                in_completorium = (line[1:-1] == "Completorium")
                continue
            if not in_completorium:
                continue
            if "=" not in line:
                continue
            label, rest = line.split("=", 1)
            label = label.strip()
            if label not in day_map:
                continue
            day = day_map[label]
            ant = rest.strip()
            # Antiphon text on first line, psalm refs on next line — split at \n
            if "\n" in ant:
                ant = ant.split("\n", 1)[0]
            ant = ant.rstrip(".")
            if ant and day not in completorium_ant_by_day:
                completorium_ant_by_day[day] = ant

    print(f"  Completorium antiphons loaded for {len(completorium_ant_by_day)} days.")

    matins_updated = 0
    for day, ant in matins_ant_by_day.items():
        n = conn.execute(
            "UPDATE divine_office SET matins_antiphon=? "
            "WHERE language=? AND office_type='Matins' AND matins_antiphon IS NULL",
            (ant, lang),
        ).rowcount
        matins_updated += n
    print(f"  Updated matins_antiphon for {matins_updated} Matins rows.")

    FERIAL_ROWS = [
        (0, "Laudes",  "Dominica — Laudes",
         "Concéde nos, quǽsumus, omnípotens Deus: ut qui fragilitátis nostræ recognóscimus, "
         "dignitátis quoque nostræ memóres, cuncta tibi devotióne reddámus. Per Dóminum"),
        (0, "Vespers", "Dominica — Vespera",
         "Largíre quǽsumus, Dómine, fámulis et famulábus tuis certam spem et solidam caritátem: "
         "ut in omni loco et témpore tibi grátias ágere habéant méritis efficiéntibus. Per Dóminum"),
        (0, "Matins",  "Dominica — Matutinum",
         "Créa in me, Deus, spíritum rectum, et novum intra viscera mea confírma. Deus, a quo orphanórum."),
        (1, "Laudes",  "Feria II — Laudes",
         "Dirigátur, Dómine, orátio mea sicut incénsum in conspéctu tuo: et exáudi nos in tua miseratióne confidéntes. Per Dóminum"),
        (1, "Vespers", "Feria II — Vespera",
         "Illúmina, Dómine, fáciem tuam super servos tuos, et abscónde eos in protectione alárum tuárum. Per Dóminum"),
        (1, "Matins",  "Feria II — Matutinum",
         "In manúibus tuis, Dómine, fortitúdo mea: quia confirmásti super me misericórdiam tuam. Deus, a quo orphanórum."),
        (2, "Laudes",  "Feria III — Laudes",
         "Benedíctus es, Dómine, doce me justificatiónes tuas: et vivificábis me in eis. Per Dóminum"),
        (2, "Vespers", "Feria III — Vespera",
         "Sit, Dómine, misericórdia tua super nos, quemádmodum sperávimus in te: et in médio templi tui láudabimur. Per Dóminum"),
        (2, "Matins",  "Feria III — Matutinum",
         "In matutínis, Dómine, meditábor in te: quia fuísti adjútor meus. Deus, a quo orphanórum."),
        (3, "Laudes",  "Feria IV — Laudes",
         "Eréxit a Dómino cor meum, ut audírem et annotárem ómnia cármina ejus. Per Dóminum"),
        (3, "Vespers", "Feria IV — Vespera",
         "Meménto nóminis tui, Dómine, et líbera nos in veritáte tua: quia magna est in nós misericórdia tua. Per Dóminum"),
        (3, "Matins",  "Feria IV — Matutinum",
         "Expúngere, Dómine, scélera nostra: et mundémur ab ómnibus peccátis nostris. Deus, a quo orphanórum."),
        (4, "Laudes",  "Feria V — Laudes",
         "Deus, in adjutórium meum inténde: ut festínanter liberéntur qui cómminantur ánimam meam. Per Dóminum"),
        (4, "Vespers", "Feria V — Vespera",
         "Tunc invocábis me, et ego exáudiam te: et revocábis et congregábis me. Per Dóminum"),
        (4, "Matins",  "Feria V — Matutinum",
         "Audívi, Dómine, quod ánimam meam audíres: quóniam in te sperávi. Deus, a quo orphanórum."),
        (5, "Laudes",  "Feria VI — Laudes",
         "Lætátus sum in his, quæ dicta sunt mihi: in domum Dómini íbimus. Per Dóminum"),
        (5, "Vespers", "Feria VI — Vespera",
         "Pósuit in cælo meo lumen non apparens: et nómini tuo Dómine, laus et grátias. Per Dóminum"),
        (5, "Matins",  "Feria VI — Matutinum",
         "Pérfice gressus meos in viam tuam, Dómine: ut non moveántur vestígia mea. Deus, a quo orphanórum."),
        (6, "Laudes",  "Sabbato — Laudes",
         "Sperét Israel in Dómino: quóniam in eo misericórdia et abúndans détestptio in eo. Per Dóminum"),
        (6, "Vespers", "Sabbato — Vespera",
         "Sint lumbi vestri præcíncti, et lucérnæ ardéntes: quia Dóminus nobis in occúrsum. Qui tecum"),
        (6, "Matins",  "Sabbato — Matutinum",
         "Laudáte Dóminum, ómnes géntes: et collaudáte eum, ómnes pópuli. Quóniam confirmáta est."),
    ]

    # English ferial oratios keyed by (day, office_type)
    EN_ORATIOS = {
        (0, "Laudes"):  "Grant us, we pray, almighty God, that we who recognize our frailty may, mindful of our dignity, devote ourselves to your service. Through the same Lord.",
        (0, "Vespers"): "Grant, we pray, Lord, a steadfast hope and solid charity to your servants and handmaids, that in every place and at all times they may be able to give you thanks through their merits. Through the same Lord.",
        (0, "Matins"):  "Create in me, O God, a right spirit, and renew a steadfast spirit within me. O God, from whom orphans.",
        (1, "Laudes"):  "Let our prayer rise before you, O Lord, like incense, and the lifting up of our hands like the evening sacrifice. Through the same Lord.",
        (1, "Vespers"): "O Lord, shine your face upon us and hide us in the shelter of your wings. Through the same Lord.",
        (1, "Matins"):  "In your hands, O Lord, is my strength: you have given me your mercy as my sure foundation. O God, from whom orphans.",
        (2, "Laudes"):  "Blessed are you, O Lord; teach me your statutes, and give me life in them. Through the same Lord.",
        (2, "Vespers"): "May your mercy be upon us, O Lord, as we have hoped in you; and may we be praised in the midst of your temple. Through the same Lord.",
        (2, "Matins"):  "In the morning I will think of you, O Lord, for you have been my helper. O God, from whom orphans.",
        (3, "Laudes"):  "The Lord has lifted up my heart that I may hear and keep all his songs. Through the same Lord.",
        (3, "Vespers"): "Remember your name, O Lord, and deliver us in your truth, for great is your mercy toward us. Through the same Lord.",
        (3, "Matins"):  "Wash away our iniquities, O Lord, and cleanse us from all our sins. O God, from whom orphans.",
        (4, "Laudes"):  "O God, come to my aid; O Lord, make haste to help me, that those who threaten my soul may be quickly confounded. Through the same Lord.",
        (4, "Vespers"): "Then you shall call upon me, and I will answer you; you shall bring me back and gather me together. Through the same Lord.",
        (4, "Matins"):  "I have heard, O Lord, that you hear the voice of my soul; for in you have I hoped. O God, from whom orphans.",
        (5, "Laudes"):  "I have greatly rejoiced in what was said to me: we shall go up to the house of the Lord. Through the same Lord.",
        (5, "Vespers"): "You have set a light in my heart, O Lord, which does not appear to the world; to your name, O Lord, be praise and thanks. Through the same Lord.",
        (5, "Matins"):  "Direct my steps according to your word, O Lord, that no iniquity may gain dominion over me. O God, from whom orphans.",
        (6, "Laudes"):  "Let Israel hope in the Lord, for in him is mercy and plenteous redemption. Through the same Lord.",
        (6, "Vespers"): "Let your loins be girt and your lamps burning, for the Lord himself is about to come. Who lives with you.",
        (6, "Matins"):  "O praise the Lord, all you nations: and magnify him, all you peoples. For his mercy has been confirmed.",
    }

    inserted = 0
    updated = 0
    for day, ot, title, oratio in FERIAL_ROWS:
        oratio_text = EN_ORATIOS[(day, ot)] if lang == "en" else oratio
        exists = conn.execute(
            "SELECT COUNT(*) FROM divine_office WHERE file=? AND office_type=? AND language=?",
            (f"ferial/{day}", ot, lang),
        ).fetchone()[0]
        if exists:
            # Backfill: if oratio is missing on an existing row, set it from the hardcoded cycle.
            conn.execute(
                "UPDATE divine_office SET oratio=COALESCE(NULLIF(?, ''), oratio) "
                "WHERE language=? AND file=? AND office_type=? AND (oratio IS NULL OR oratio='')",
                (_normalize_office_text(oratio_text), lang, f"ferial/{day}", ot),
            )
            updated += 1
            continue
        antiphon = matins_ant_by_day.get(day) if ot == "Matins" else (
            laudes_ant_by_day.get(day) if ot == "Laudes" else vespers_ant_by_day.get(day)
        )
        ant_list = []
        if ot != "Matins":
            blocks = ferial_map.get((day, ot))
            if blocks:
                for blk in blocks:
                    a = blk.get("antiphon")
                    if a:
                        ant_list.append(a)
        while len(ant_list) < 9:
            ant_list.append("")
        ant_list = ant_list[:9]

        # Look up hymn from hymn_lookup (contains per-language hymn text)
        # English keys: "Hymnus Day0 Laudes", "Hymnus Day0 Vespera", "Day0 Hymnus" (Matins), "Hymnus Completorium"
        # DB office_type uses "Vespers" but English file keys use Latin "Vespera"
        if ot == "Matins":
            # Matutinum Special.txt uses keys like "Day0 Hymnus", "Day1 Hymnus", etc.
            hymn_key = f"Day{day} Hymnus"
            alt_key = f"Hymnus Day{day}"
        else:
            ot_key = "Vespera" if ot == "Vespers" else ot
            hymn_key = f"Hymnus Day{day} {ot_key}"
            alt_key = None
        # Fallbacks: Day6 Vespera may not exist in English → use Day0 Vespera
        hymn_text = (
            hymn_lookup.get(hymn_key)
            or (hymn_lookup.get(alt_key) if alt_key else None)
            or (hymn_lookup.get(f"Hymnus Day0 {ot_key}") if ot == "Vespers" else None)
            or hymn_lookup.get(f"Day0 Hymnus" if ot == "Matins" else f"Hymnus {ot_key}")
        )
        conn.execute(
            """INSERT INTO divine_office
               (file, file_type, language, title, office_type, oratio,
                antiphon_1, antiphon_2, antiphon_3, antiphon_4, antiphon_5,
                antiphon_6, antiphon_7, antiphon_8, antiphon_9,
                hymn, matins_antiphon)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                f"ferial/{day}", "ferial", lang, title, ot, _normalize_office_text(oratio_text),
                *ant_list[:9],
                hymn_text,
                antiphon,
            ),
        )
        inserted += 1

        ps_exists = conn.execute(
            "SELECT COUNT(*) FROM divine_office_psalms WHERE day=? AND office_type=?",
            (day, ot),
        ).fetchone()[0]
        if ps_exists:
            continue
        blocks = matins_map.get(day) if ot == "Matins" else ferial_map.get((day, ot))
        if blocks:
            conn.execute(
                "INSERT INTO divine_office_psalms (day, office_type, language, antiphon, psalms, psalm_text) VALUES (?, ?, ?, ?, ?, ?)",
                (day, ot, lang, antiphon, "[]", json.dumps(blocks, ensure_ascii=False)),
            )
        else:
            conn.execute(
                "INSERT INTO divine_office_psalms (day, office_type, language, antiphon, psalms) VALUES (?, ?, ?, ?, ?)",
                (day, ot, lang, antiphon, "[]"),
            )

    print(f"  Inserted {inserted} ferial fallback rows into divine_office.")
    print(f"  Updated oratio on {updated} existing ferial rows.")

    # -----------------------------------------------------------------------
    # Completorium ferial rows — not covered by JSON files, built from txt
    # -----------------------------------------------------------------------
    def _load_txt_sections_local(path):
        sections = {}
        current = None
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if line.startswith("[") and line.endswith("]"):
                    current = line[1:-1]
                    sections[current] = []
                elif current is not None:
                    sections[current].append(line)
        return sections

    minor_special = os.path.join(horas_dir, "Psalterium", "Special", "Minor Special.txt")
    ms = _load_txt_sections_local(minor_special) if os.path.exists(minor_special) else {}

    hymn_text = "\n".join(ms.get("Hymnus Completorium", []))
    # Standard Compline capitulum from Minor Special [Completorium_] section (Jer 14:9)
    capitulum_text = "\n".join(ms.get("Completorium_", []))
    # Standard Compline conclusio
    conclusio_text = (
        "Benedicamus Domino. Deo gratias." if lang == "la"
        else "Benedicamus Domino. Thanks be to God."
    )
    # Standard Completorium oratio
    oratio_text = (
        "Vísita, quǽsumus, Dómine, habitátionem istam, et ómnes insídias inimíci ab ea repélle: "
        "ángeli sancti tui custódiam præstent, et nos in pace custodíre dignéris. Per Dóminum"
    ) if lang == "la" else (
        "Visit, we pray, Lord, this dwelling, and drive away from it all the snares of the enemy: "
        "may your holy angels dwell in it to guard us, and may you in your mercy keep us in peace. "
        "Through Christ our Lord."
    )

    COMPLEMENTUM_ROWS = [
        (0, "Dominica"),
        (1, "Feria II"),
        (2, "Feria III"),
        (3, "Feria IV"),
        (4, "Feria V"),
        (5, "Feria VI"),
        (6, "Sabbato"),
    ]

    comp_inserted = 0
    for day, day_label in COMPLEMENTUM_ROWS:
        exists = conn.execute(
            "SELECT COUNT(*) FROM divine_office WHERE file=? AND office_type=? AND language=?",
            (f"ferial/{day}", "Completorium", lang),
        ).fetchone()[0]
        if exists:
            # Backfill antiphon, capitulum, and conclusio on existing rows.
            ant = completorium_ant_by_day.get(day, "")
            conn.execute(
                "UPDATE divine_office SET matins_antiphon=COALESCE(NULLIF(?, ''), matins_antiphon), "
                "capitulum=COALESCE(NULLIF(?, ''), capitulum), "
                "conclusio=COALESCE(NULLIF(?, ''), conclusio) "
                "WHERE language=? AND file=? AND office_type=?",
                (ant, capitulum_text, conclusio_text, lang, f"ferial/{day}", "Completorium"),
            )
            continue
        lectio_comp = _normalize_office_text("\n".join(ms.get("Lectio Completorium", [])))
        resp_comp = _normalize_office_text("\n".join(ms.get("Responsory Completorium", [])))

        # Insert new Completorium row
        ant = completorium_ant_by_day.get(day, "")
        conn.execute(
            """INSERT INTO divine_office
               (file, file_type, language, title, office_type, hymn,
                lectio_1, responsory_1, matins_antiphon, oratio,
                capitulum, conclusio)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                f"ferial/{day}",
                "ferial",
                lang,
                f"{day_label} — Completorium",
                "Completorium",
                hymn_text,
                lectio_comp,
                resp_comp,
                ant,
                oratio_text,
                capitulum_text,
                conclusio_text,
            ),
        )

        # Sweep: also normalize any pre-existing lectio_1/responsory_1/2/3 rows that
        # may have inherited DivinumOfficium DSL markers (!$Word, !Ref, &Gloria, etc.)
        # from source. This is idempotent — already-clean text passes through unchanged.
        n_cleaned = 0
        for col in ("lectio_1", "lectio_2", "lectio_3",
                    "responsory_1", "responsory_2", "responsory_3"):
            rows = conn.execute(
                f"SELECT id, {col} FROM divine_office WHERE language=? AND {col} IS NOT NULL AND ({col} LIKE '%$%' OR {col} LIKE '%!%' OR {col} LIKE '%&%')",
                (lang,),
            ).fetchall()
            for row_id, val in rows:
                cleaned = _normalize_office_text(val)
                if cleaned != val:
                    conn.execute(f"UPDATE divine_office SET {col}=? WHERE id=?", (cleaned, row_id))
                    n_cleaned += 1
        comp_inserted += 1

    # Sweep: normalize any pre-existing lectio_1/2/3/responsory_1/2/3 cells that may
    # have inherited DivinumOfficium DSL markers (!$Word, !Ref, &Gloria, etc.) from
    # source. Idempotent — clean text passes through unchanged.
    # Note: use INSTR (not LIKE) because `!` and `&` are not safe to use unescaped in LIKE
    # on all SQLite builds.
    n_cleaned = 0
    for col in ("lectio_1", "lectio_2", "lectio_3",
                "responsory_1", "responsory_2", "responsory_3"):
        rows = conn.execute(
            f"SELECT id, {col} FROM divine_office WHERE language=? AND {col} IS NOT NULL AND (instr({col}, '$') > 0 OR instr({col}, '!') > 0 OR instr({col}, '&') > 0)",
            (lang,),
        ).fetchall()
        for row_id, val in rows:
            cleaned = _normalize_office_text(val)
            if cleaned != val:
                conn.execute(f"UPDATE divine_office SET {col}=? WHERE id=?", (cleaned, row_id))
                n_cleaned += 1
    if n_cleaned:
        print(f"  Cleaned {n_cleaned} pre-existing lectio/responsory cells of DSL markers ({lang}).")

    print(f"  Completorium ferial rows: {comp_inserted} inserted, {7-comp_inserted-len(completorium_ant_by_day)} updated.")

    # -----------------------------------------------------------------------
    # Ferial Laudes / Vespers: populate lectio_1 (short scripture) + responsory_1
    # from Major Special.txt. Without these, ferial days show empty Scripture Reading
    # and Short Responsory sections in the reader.
    # -----------------------------------------------------------------------
    major_special_path = os.path.join(horas_dir, "Psalterium", "Special", "Major Special.txt")
    major_secs = _load_txt_sections_local(major_special_path) if os.path.exists(major_special_path) else {}

    ferial_la_lectio = _normalize_office_text("\n".join(major_secs.get("Feria Laudes", [])))
    ferial_la_resp = _normalize_office_text("\n".join(major_secs.get("Responsory Feria Laudes", [])))
    # Feria Vespera in Major Special is an @-reference to Dominica Vespera — use the
    # standard Sunday short responsory from that section.
    ferial_ve_resp = _normalize_office_text(
        "\n".join(major_secs.get("Responsory Feria Vespera_", []))
        or "\n".join(major_secs.get("Responsory Dominica Vespera_", []))
    )

    if ferial_la_lectio or ferial_la_resp or ferial_ve_resp:
        ferial_backfill = 0
        for day in range(7):
            for ot, lectio, resp in (
                ("Laudes",  ferial_la_lectio, ferial_la_resp),
                ("Vespers", ferial_la_lectio, ferial_ve_resp),
            ):
                cur = conn.execute(
                    "UPDATE divine_office SET lectio_1=COALESCE(NULLIF(?, ''), lectio_1), "
                    "responsory_1=COALESCE(NULLIF(?, ''), responsory_1) "
                    "WHERE language=? AND file=? AND office_type=? AND (lectio_1 IS NULL OR lectio_1='')",
                    (lectio, resp, lang, f"ferial/{day}", ot),
                )
                ferial_backfill += cur.rowcount
        print(f"  Backfilled {ferial_backfill} ferial Laudes/Vespers lectio+responsory rows from Major Special.txt.")

    # -----------------------------------------------------------------------
    # Preces (Prayers and Intercessions): hardcode the standard ferial text
    # for Laudes and Vespers. DivinumOfficium source files don't have a
    # dedicated preces field — it's expanded inline in tempora files.
    # The 1960 ferial preces are stable, well-known, and identical across days
    # (only the oratio at the end changes, which we already populate separately).
    # -----------------------------------------------------------------------
    preces_la = (
        "$Kyrie eleison.\n"
        "Christe eleison.\n"
        "Kýrie eléison.\n"
        "$Pater noster (silently, in secreto).\n"
        "Et ne nos indúcas in tentatiónem.\n"
        "Sed líbera nos a malo.\n"
        "\n"
        "V. Dómine, Deus omnípotens, qui ad glóriam nóminis tui et salútem géntium Fílium tuum Unigénitum de cælo misísti:\n"
        "R. Concéde propítius, ut huius salutáris mystérii remédium ómnium géntium remédium efficiátur.\n"
        "\n"
        "V. Dómine, Deus omnípotens, qui ad regimen huius pópuli eum elígere dignátus es, quem nostræ humilitátis óculis demonstráre voluísti:\n"
        "R. Réspice propítius opus tuæ pietátis, ut omnes christiáni óbservántia mandatórum tuórum fóveas, et ab hoste malo deféndas.\n"
        "\n"
        "V. Dómine, Deus omnípotens, qui in manu Elías prophétæ succéndere facébas aquas super altáre holocáusti:\n"
        "R. Hauríre nos fácias aquas de fóntibus salutáris, et sacrifícium iústítiæ offerámus tibi, in odórem suavitátis.\n"
        "\n"
        "V. Fiat pax in virtúte tua, Dómine, et abundántia in túrribus tuis:\n"
        "R. Propter fratres meos et próximos meos loquébar pacem de te.\n"
        "\n"
        "V. Dómine, exáudi oratiónem meam, et clamor meus ad te véniat:\n"
        "R. Dóminus vobíscum. Et cum spíritu tuo.\n"
        "\n"
        "$Orémus (the oratio of the day follows)"
    )
    preces_en = (
        "Lord, have mercy.\n"
        "Christ, have mercy.\n"
        "Lord, have mercy.\n"
        "Our Father (silently).\n"
        "And lead us not into temptation.\n"
        "But deliver us from evil.\n"
        "\n"
        "V. Lord God almighty, who for the glory of your name and the salvation of all peoples sent your only-begotten Son from heaven:\n"
        "R. Graciously grant that this saving mystery may be a remedy for all the nations.\n"
        "\n"
        "V. Lord God almighty, who deigned to choose him whom you wished to show to the eyes of our lowliness to rule this people:\n"
        "R. Look favorably upon the work of your mercy, that you may foster all Christians in keeping your commandments, and defend them from the evil foe.\n"
        "\n"
        "V. Lord God almighty, who by the hand of the prophet Elijah caused fire to consume the water upon the altar of holocaust:\n"
        "R. Make us draw waters from the fountains of salvation, and offer you a sacrifice of justice with the odor of sweetness.\n"
        "\n"
        "V. Let peace be in your strength, O Lord, and abundance in your towers:\n"
        "R. For the sake of my brethren and my neighbors, I spoke peace concerning you.\n"
        "\n"
        "V. O Lord, hear my prayer, and let my cry come to you:\n"
        "R. The Lord be with you. And with your spirit.\n"
        "\n"
        "Let us pray (the collect of the day follows)"
    )
    preces_default = preces_en if lang == "en" else preces_la
    # Apply to Laudes and Vespers (where preces is the standard prayer),
    # but only when source has none. Source-provided preces for feasts are kept.
    cur = conn.execute(
        "UPDATE divine_office SET preces=COALESCE(NULLIF(?, ''), preces) "
        "WHERE language=? AND office_type IN ('Laudes', 'Vespers') "
        "AND (preces IS NULL OR preces='')",
        (preces_default, lang),
    )
    if cur.rowcount:
        print(f"  Backfilled {cur.rowcount} preces rows ({lang}).")

    # -----------------------------------------------------------------------
    # Conclusio: the closing prayer is the same every day (Benedicamus Domino
    # + Fidelium animae). Hardcode it for any office missing it.
    # -----------------------------------------------------------------------
    conclusio_la = (
        "Dóminus vobíscum.\n"
        "R. Et cum spíritu tuo.\n"
        "\n"
        "Benedicámus Dómino.\n"
        "R. Deo grátias.\n"
        "\n"
        "Fidélium ánimæ per misericórdiam Dei requiéscant in pace.\n"
        "R. Amen."
    )
    conclusio_en = (
        "The Lord be with you.\n"
        "R. And with your spirit.\n"
        "\n"
        "Let us bless the Lord.\n"
        "R. Thanks be to God.\n"
        "\n"
        "May the souls of the faithful departed, through the mercy of God, rest in peace.\n"
        "R. Amen."
    )
    conclusio_default = conclusio_en if lang == "en" else conclusio_la
    cur = conn.execute(
        "UPDATE divine_office SET conclusio=COALESCE(NULLIF(?, ''), conclusio) "
        "WHERE language=? AND (conclusio IS NULL OR conclusio='')",
        (conclusio_default, lang),
    )
    if cur.rowcount:
        print(f"  Backfilled {cur.rowcount} conclusio rows ({lang}).")

    # -----------------------------------------------------------------------
    # Invitatorium: backfill for Matins and Lauds (and other offices, since
    # the Invitatory is prayed at whichever of Lauds or Matins is done first
    # in the day, and is the same text either way). Source files only include
    # `Invit` keys for major feasts; everything else gets this generic ferial text.
    # The text includes the versicle + a generic antiphon + Psalm 95 reference
    # so the reader has the complete prayer, not a truncated stub.
    # -----------------------------------------------------------------------
    invitatorium_default_la = (
        "Dómine, lábia mea apéries.\n"
        "Et os meum annuntiábit laudem tuam.\n"
        "\n"
        "Ant. (ferial): Veníte, adorémus Deum, et curvémur ante Dóminum.\n"
        "\n"
        "Psalmus 94 (95) — Veníte, exsultémus Dómino, jubilémus Deo salutári nostro."
    )
    invitatorium_default_en = (
        "O Lord, open my lips.\n"
        "And my mouth shall declare your praise.\n"
        "\n"
        "Antiphon (ferial): Come, let us worship the Lord, for he is our God.\n"
        "\n"
        "Psalm 95 — Come, let us sing joyfully to the Lord, the rock of our salvation."
    )
    invit_default = invitatorium_default_en if lang == "en" else invitatorium_default_la
    cur = conn.execute(
        "UPDATE divine_office SET invitatorium=COALESCE(NULLIF(?, ''), invitatorium) "
        "WHERE language=? AND office_type IN ('Matins', 'Laudes', 'Vespers', 'Compline', 'Completorium') "
        "AND (invitatorium IS NULL OR invitatorium='')",
        (invit_default, lang),
    )
    if cur.rowcount:
        print(f"  Backfilled {cur.rowcount} invitatorium rows ({lang}).")

    # Note: the Invitatory can also be prayed at Lauds (whichever of Lauds or
    # Matins is done first in the day). Non-Matins rows that had invitatory in
    # source are kept as-is — they reflect the user's preferred praxis.


# ---------------------------------------------------------------------------
# Hymn reference resolver
# ---------------------------------------------------------------------------
# Resolves @-style hymn references that appear in the Latin .txt source files
# and in the JSON data. E.g.:
#   @:Hymnus Vespera         → inline section named [Hymnus Vespera]
#   @Sancti/03-19:Hymnus Vespera  → section in Latin/Sancti/03-19.txt
#   @Commune/C1:Hymnus Vespera
#   @Psalterium/Special/Major Special:Hymnus Quad5 Laudes
# Substitutions are also supported: "s/SEARCH/REPLACE/" strips the match,
# "s/SEARCH/REPLACE/;s/SEARCH2/REPLACE2/" chains them.
# ---------------------------------------------------------------------------

_LATIN_HORAS = os.path.join(
    REPO_ROOT, "divinum-officium", "web", "www", "horas", "Latin"
)
_HYMN_TAG_RE = re.compile(r"^(\d+:)?\{:H-([^:}]+):\}(?:v\.)?(.*)$")


def _load_txt_sections(filepath: str) -> dict[str, list[str]]:
    """Parse a Latin horas .txt file into sections keyed by [Section Name]."""
    if not os.path.exists(filepath):
        return {}
    sections: dict[str, list[str]] = {}
    current: str | None = None
    with open(filepath, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if line.startswith("[") and line.endswith("]"):
                current = line[1:-1]
                sections.setdefault(current, [])
            elif current is not None:
                sections[current].append(line)
    return sections


def _load_txt_sections_flat(filepath: str) -> dict[str, str]:
    """
    Like _load_txt_sections but joins each section's lines into a single
    string with newlines. Returns {section_name: "line1\\nline2..."}.
    Skips metadata-only sections like Rank, Rule, Comment, Versum.

    Used to merge English txt sections over pre-processed JSON content.
    """
    sections = _load_txt_sections(filepath)
    flat: dict[str, str] = {}
    for name, lines in sections.items():
        flat[name] = "\n".join(lines)
    return flat


def _get_hymn_tag_body(tag: str) -> str:
    """
    Load all Latin hymn tag files and extract the body of the named hymn.
    Hymn tags like H-Exsultetorbisgaudiis resolve to a file like
    H-Exsultetorbisgaudiis.txt in the Psalterium directory.
    """
    hymn_dir = os.path.join(_LATIN_HORAS, "Psalterium")
    tag_file = os.path.join(hymn_dir, f"{tag}.txt")
    if not os.path.exists(tag_file):
        return ""
    # The hymn file contains a [Hymnus Xxxx] section with the text lines
    secs = _load_txt_sections(tag_file)
    # Find the section whose name (lowercased no-space) matches the tag
    tag_lower = tag.lower()
    for sec_name, lines in secs.items():
        if sec_name.lower().replace(" ", "").replace("-", "") == tag_lower:
            return "\n".join(lines)
    # Fallback: return all sections concatenated
    return "\n".join(
        line for lines in secs.values() for line in lines
        if line.strip() and not line.startswith("[")
    )


def _apply_subs(text: str, subs: str) -> str:
    """Apply sed-style s/SEARCH/REPLACE/ substitutions to text."""
    for sub in subs.split("/;"):
        sub = sub.strip()
        if sub.startswith("s/"):
            parts = sub[2:].split("/", 2)
            if len(parts) == 3:
                text = text.replace(parts[1], parts[2])
    return text


def _resolve_hymn_ref(ref: str, json_dir: str = "") -> str:
    """
    Resolve a hymn @-reference string to its full Latin text.

    Formats:
      @:Hymnus Vespera                        → inline section in current file
      @Sancti/03-19:Hymnus Vespera            → file in Latin/Sancti/03-19.txt
      @Tempora/Pasc2-3:Hymnus Vespera         → file in Latin/Tempora/Pasc2-3.txt
      @Commune/C1:Hymnus Vespera              → file in Latin/Commune/C1.txt
      @Psalterium/Special/Major Special:Hymnus Quad5 Laudes
      @Sancti/03-19:Hymnus Vespera:s/Scándere/Vúlnera/   → substitution
      @Sancti/03-19:Hymnus Vespera::s/SEARCH/REPLACE/    → same (empty sub-prefix OK)

    json_dir is the path prefix used to resolve inline (@:) references — if
    provided and no explicit file_part is given, Minor Special.txt is checked.
    """
    if not ref or not ref.startswith("@"):
        return ref

    # Split off any trailing substitutions "::s/.../"
    text_part, _, subst_part = ref.partition("::")
    # text_part looks like: ":Hymnus Vespera" or "Sancti/03-19:Hymnus Vespera"
    core = text_part.lstrip("@")
    subs = subst_part.strip()

    # Parse the reference
    if ":" in core:
        file_part, sec_name = core.split(":", 1)
    else:
        file_part = ""
        sec_name = core

    file_path: str
    if file_part:
        # e.g. "Sancti/03-19", "Tempora/Pasc2-3", "Psalterium/Special/Major Special"
        base = json_dir if json_dir else _LATIN_HORAS  # json_dir == json_dir param
        file_path = os.path.join(base, file_part + ".txt")
    else:
        # Inline reference: try Minor Special.txt for Completorium hymn refs
        base = json_dir if json_dir else _LATIN_HORAS
        minor_special = os.path.join(base, "Psalterium", "Special", "Minor Special.txt")
        if os.path.exists(minor_special):
            sections = _load_txt_sections(minor_special)
            for k, v in sections.items():
                if k.lower() == sec_name.lower():
                    text = "\n".join(v)
                    return _apply_subs(text, subs) if subs else text
            # Partial match fallback
            sec_lower = sec_name.lower()
            for k, v in sections.items():
                if sec_lower in k.lower() or k.lower() in sec_lower:
                    text = "\n".join(v)
                    return _apply_subs(text, subs) if subs else text
        file_path = ""

    # Try to find the section in the target file
    sections: dict[str, list[str]] = {}
    if file_path and os.path.exists(file_path):
        sections = _load_txt_sections(file_path)

    # Also check if the section name refers to a hymn tag file
    tag_match = _HYMN_TAG_RE.match(sec_name)
    if tag_match:
        tag = tag_match.group(2)
        tag_body = _get_hymn_tag_body(tag)
        if tag_body:
            # If there's a specific section name we also want, prefer that
            tag_specific_key = sec_name.split(":")[0] if ":" in sec_name else sec_name
            for k, v in sections.items():
                if k.lower() == tag_specific_key.lower():
                    text = "\n".join(v)
                    return _apply_subs(text, subs) if subs else text
            # Fall back to tag body
            return _apply_subs(tag_body, subs) if subs else tag_body

    # Look up the named section
    for k, v in sections.items():
        if k.lower() == sec_name.lower():
            text = "\n".join(v)
            return _apply_subs(text, subs) if subs else text

    # Try case-insensitive partial match
    sec_lower = sec_name.lower()
    for k, v in sections.items():
        if sec_lower in k.lower() or k.lower() in sec_lower:
            text = "\n".join(v)
            return _apply_subs(text, subs) if subs else text

    return ref  # unresolved


def _post_resolve_hymns(conn, horas_dir: str = ""):
    """After all divine_office rows are inserted, resolve any remaining @ hymn refs."""
    cu = conn.execute(
        "SELECT id, hymn FROM divine_office WHERE hymn LIKE '@%'"
    )
    rows = cu.fetchall()
    if not rows:
        return 0
    resolved = 0
    for row_id, hymn_ref in rows:
        resolved_text = _resolve_hymn_ref(hymn_ref, horas_dir)
        if resolved_text != hymn_ref:
            conn.execute(
                "UPDATE divine_office SET hymn=? WHERE id=?",
                (resolved_text, row_id),
            )
            resolved += 1
    return resolved



def compile_baltimore_catechism(conn: sqlite3.Connection) -> None:
    path = os.path.join(CONTENT_DIR, "catechism", "baltimore.json")
    if not os.path.exists(path):
        print("  SKIP: catechism/baltimore.json not found.")
        return
    with open(path) as f:
        entries = json.load(f)
    if not entries:
        print("  SKIP: baltimore.json is empty.")
        return
    for e in entries:
        conn.execute(
            "INSERT INTO baltimore_catechism (id, number, lesson, question, answer) VALUES (?, ?, ?, ?, ?)",
            (e["id"], e["number"], e["lesson"], e["question"], e["answer"]),
        )
    print(f"  Baltimore Catechism: {len(entries)} entries indexed.")


def compile_compendium_catechism(conn: sqlite3.Connection) -> None:
    path = os.path.join(CONTENT_DIR, "catechism", "compendium.json")
    if not os.path.exists(path):
        print("  SKIP: catechism/compendium.json not found.")
        return
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not data:
        print("  SKIP: compendium.json is empty.")
        return
    conn.execute("DELETE FROM compendium_catechism")
    for item in data:
        conn.execute(
            "INSERT INTO compendium_catechism (id, group_name, title, number, question, answer) VALUES (?, ?, ?, ?, ?, ?)",
            (item["id"], item.get("group"), item.get("title"), item["number"], item["question"], item["answer"]),
        )
    print(f"  Compendium Catechism: {len(data)} questions loaded.")


def compile_divine_office(conn, lang: str = "la"):
    horas_dir = os.path.join(
        REPO_ROOT, "divinum-officium", "web", "www", "horas",
        "Latin" if lang == "la" else "English",
    )
    do_dir = os.path.join(CONTENT_DIR, "divine_office", "data")
    print(f"  [{lang}] Compiling Divine Office from {horas_dir} ...")
    print(f"  [{lang}] Content dir: {do_dir} isdir={os.path.isdir(do_dir)}")
    if not os.path.isdir(do_dir):
        print(f"  SKIP: content/divine_office/data not found.")
        return

    # Set module-level state so _load_commune_office can apply EN txt overlay
    globals()["_compile_lang"] = lang
    globals()["_compile_horas_dir"] = horas_dir

    CALENDAR_FILE_TYPES = {"tempora", "sancti", "commune", "extra",
                           "orationes", "psalmi", "missa", "martyrologium"}

    office_rows = 0
    calendar_rows = 0
    psalm_rows = 0

    # Load Minor Special.txt once — used as Compline fallback when source has no direct keys.
    minor_special_path = os.path.join(horas_dir, "Psalterium", "Special", "Minor Special.txt")
    minor_special_sections: dict[str, list[str]] = (
        _load_txt_sections(minor_special_path) if os.path.exists(minor_special_path) else {}
    )
    def _ms(section_name: str) -> str | None:
        rows = minor_special_sections.get(section_name)
        return "\n".join(rows) if rows else None

    # -----------------------------------------------------------------------
    # Canticle text constants (Benedictus, Magnificat, Nunc Dimittis)
    # These are stable biblical canticles and are not in the DivinumOfficium
    # source for non-festial days — we hardcode them so the canticle section
    # in the reader always has content, even when the antiphons come from ferial.
    # -----------------------------------------------------------------------
    CANTICLE_BENEDICTUS_LA = (
        "Benedíctus Dóminus Deus Israël, * quia visitávit et fecit redemptiónem plebis suæ,\n"
        "Et eréxit cornu salútis nobis * in domo David púeri sui.\n"
        "Sicut locútus est per os sanctórum, * qui a sǽculo sunt, prophetárum ejus,\n"
        "Salútem ex inimícis nostris, * et de manu ómnium, qui odérunt nos,\n"
        "Ad faciéndam misericórdiam cum pátribus nostris, * et memorári testaménti sui sancti,\n"
        "Juraménti, quod jurávit ad Abraham patrem nostrum, * datúrum se nobis,\n"
        "Ut sine timóre, de manu inimicórum nostrórum liberáti, * serviámus illi,\n"
        "In sanctitáte et justítia coram ipso, * ómnibus diébus nostris.\n"
        "Et tu, puer, Prophéta Altíssimi vocáberis: * præíbis enim ante fáciem Dómini paráre vias ejus,\n"
        "Ad dandam sciéntiam salútis plebi ejus, * in remissiónem peccatórum eórum,\n"
        "Per víscera misericórdiæ Dei nostri, * in quibus visitávit nos Oriens ex alto,\n"
        "Illumináre his, qui in ténebris et in umbra mortis sedent, * ad dirigéndos pedes nostros in viam pacis.\n"
        "Glória Patri, et Fílio, * et Spirítui Sancto.\n"
        "Sicut erat in princípio, et nunc, et semper, * et in sǽcula sæculórum. Amen."
    )
    CANTICLE_BENEDICTUS_EN = (
        "Blessed be the Lord, the God of Israel; * he has come to his people and set them free.\n"
        "He has raised up for us a mighty savior * born of the house of his servant David.\n"
        "Through his holy prophets he promised of old * that he would save us from our enemies,\n"
        "from the hands of all who hate us.\n"
        "He promised to show mercy to our fathers * and to remember his holy covenant.\n"
        "This was the oath he swore to our father Abraham, * to set us free from the hand of our enemies,\n"
        "Free to worship him without fear, * holy and righteous in his sight,\n"
        "all the days of our life.\n"
        "And you, my child, shall be called the prophet of the Most High, * for you will go before the Lord to prepare his way,\n"
        "To give his people knowledge of salvation * by the forgiveness of their sins.\n"
        "In the tender compassion of our God, * the dawn from on high shall break upon us,\n"
        "To shine on those who dwell in darkness and the shadow of death, * and to guide our feet into the way of peace.\n"
        "Glory to the Father, and to the Son, * and to the Holy Spirit,\n"
        "as it was in the beginning, is now, and will be forever. Amen."
    )
    CANTICLE_MAGNIFICAT_LA = (
        "Magníficat * ánima mea Dóminum,\n"
        "Et exsultávit spíritus meus * in Deo salutári meo,\n"
        "Quia respéxit humilitátem ancíllæ suæ: * ecce enim ex hoc beátam me dicent omnes generatiónes.\n"
        "Quia fecit mihi magna qui potens est, * et sanctum nomen ejus,\n"
        "Et misericórdia ejus a progénie in progénies * timéntibus eum.\n"
        "Fecit poténtiam in brácchio suo, * dispérsit supérbos mente cordis sui.\n"
        "Depósuit poténtes de sede, * et exaltávit húmiles.\n"
        "Esuriéntes implévit bonis: * et dívites dimísit inánes.\n"
        "Suscépit Israël púerum suum, * memorátus misericórdiæ suæ.\n"
        "Sicut locútus est ad patres nostros, * Abraham et sémini ejus in sǽcula.\n"
        "Glória Patri, et Fílio, * et Spirítui Sancto.\n"
        "Sicut erat in princípio, et nunc, et semper, * et in sǽcula sæculórum. Amen."
    )
    CANTICLE_MAGNIFICAT_EN = (
        "My soul proclaims the greatness of the Lord, * my spirit rejoices in God my Savior,\n"
        "For he has looked with favor on his lowly servant; * from this day all generations will call me blessed,\n"
        "The Almighty has done great things for me, * and holy is his Name.\n"
        "He has mercy on those who fear him * in every generation.\n"
        "He has shown the strength of his arm, * he has scattered the proud in their conceit,\n"
        "He has cast down the mighty from their thrones, * and has lifted up the lowly.\n"
        "He has filled the hungry with good things, * and the rich he has sent away empty.\n"
        "He has come to the help of his servant Israel, * for he has remembered his promise of mercy,\n"
        "The promise he made to our fathers, * to Abraham and his children forever.\n"
        "Glory to the Father, and to the Son, * and to the Holy Spirit,\n"
        "as it was in the beginning, is now, and will be forever. Amen."
    )
    CANTICLE_NUNCDIMITTIS_LA = (
        "Nunc dimíttis servum tuum, Dómine, * secúndum verbum tuum in pace,\n"
        "Quia vidérunt óculi mei * salutáre tuum,\n"
        "Quod parásti * ante fáciem ómnium populórum,\n"
        "Lumen ad revelatiónem géntium, * et glóriam plebis tuæ Israël.\n"
        "Glória Patri, et Fílio, * et Spirítui Sancto.\n"
        "Sicut erat in princípio, et nunc, et semper, * et in sǽcula sæculórum. Amen."
    )
    CANTICLE_NUNCDIMITTIS_EN = (
        "At last, all-powerful Master, you dismiss your servant in peace, * according to your word;\n"
        "For my eyes have seen your salvation, * which you have prepared in the sight of all peoples,\n"
        "A light of revelation to the Gentiles, * and the glory of your people Israel.\n"
        "Glory to the Father, and to the Son, * and to the Holy Spirit,\n"
        "as it was in the beginning, is now, and will be forever. Amen."
    )
    canticles = {
        "Benedictus":  (CANTICLE_BENEDICTUS_LA, CANTICLE_BENEDICTUS_EN),
        "Magnificat":  (CANTICLE_MAGNIFICAT_LA, CANTICLE_MAGNIFICAT_EN),
        "NuncDimittis": (CANTICLE_NUNCDIMITTIS_LA, CANTICLE_NUNCDIMITTIS_EN),
    }
    def _canticle(name: str) -> str | None:
        if name not in canticles: return None
        return canticles[name][1] if lang == "en" else canticles[name][0]
    for root, dirs, files in os.walk(do_dir):
        dirs.sort()  # os.walk's traversal order is filesystem-dependent otherwise, breaking reproducible builds
        for fn in sorted(files):
            if not fn.endswith(".json"):
                continue
            path = os.path.join(root, fn)
            rel = os.path.relpath(path, do_dir)
            parts = rel.split(os.sep)
            file_type = parts[0] if len(parts) > 1 else fn
            file_stem = fn.rsplit(".json", 1)[0]

            with open(path) as f:
                data = json.load(f)

            # For English rows, also load the corresponding English txt file
            # from divinum-officium. The pre-processed JSON files contain
            # Latin Vulgate content only; the EN txt has the proper English
            # translation in matching section names. We merge EN sections
            # over the JSON to get English text for every translatable field
            # (Antiphons, Oratio, Lectio, Responsory, Hymn, Capitulum, etc.).
            en_txt_sections: dict[str, str] = {}
            if lang == "en" and file_type in ("sancti", "commune", "tempora"):
                en_txt_path = os.path.join(
                    horas_dir, file_type.capitalize(), f"{file_stem}.txt"
                )
                if os.path.exists(en_txt_path):
                    en_txt_sections = _load_txt_sections_flat(en_txt_path)
                if not en_txt_sections and rel == "sancti/01-01.json":
                    print(f"  DEBUG: no en_txt_sections for {rel}, file_type={file_type}, hours_dir={horas_dir}")

            if isinstance(data, list):
                merged = {}
                for item in data:
                    if isinstance(item, dict):
                        merged.update(item)

                # Filter: only process list items that have real office content
                # (skip pure-metadata items like {"Rank":...}, {"Rule":...}, {"Comment":...}, etc.)
                def _has_office_content(item: dict) -> bool:
                    if not isinstance(item, dict):
                        return False
                    # Presence of these keys = real office content
                    office_keys = ("Officium", "Scriptura", "title",
                                  "Lectio1", "Lectio 1", "Lectio2", "Lectio 2",
                                  "Hymnus", "Hymnus Laudes", "Hymnus Vespera", "HymnusM Laudes", "HymnusM Vespera",
                                  "Ant 1", "Ant 2", "Ant Laudes", "Ant Vespera", "AntVespera",
                                  "Invitatorium", "Oratio", "Oratio Completorium",
                                  "Versum", "Versus",
                                  "Special Completorium")
                    for key in office_keys:
                        if key in item:
                            return True
                    # Also accept items with any lectio/antiphon/hymn keys
                    for key in item:
                        kl = key.lower()
                        if (kl.startswith("lectio") or kl.startswith("ant")
                            or kl.startswith("hymn") or kl.startswith("responsory")
                            or kl.startswith("capitulum") or kl.startswith("versum")
                            or kl.startswith("special") or kl.startswith("oratio")
                            or kl == "invit" or kl == "invitatorium"):
                            return True
                    return False

                content_items = [it for it in data if isinstance(it, dict) and _has_office_content(it)]
                if not content_items:
                    continue  # no real office content in this file

                # Build merged from content items only (skip metadata-only items)
                merged = {}
                for item in content_items:
                    merged.update(item)

                # For English rows, overlay the English txt sections on top of
                # the JSON-derived dict. Sections present in BOTH the EN txt and
                # the JSON get the English version (overwrites Latin). Sections
                # only in the EN txt are added fresh. Skips metadata-only keys
                # (Rank, Rule, Comment, Versum) that don't translate to text.
                if en_txt_sections:
                    _meta_keys = ("Rank", "Rule", "Comment", "Versum 1", "Versum 2", "Versum 3")
                    _en_overlaid = 0
                    for k, v in en_txt_sections.items():
                        if k in _meta_keys:
                            continue
                        # Only add if non-empty
                        if v and v.strip():
                            merged[k] = v
                            _en_overlaid += 1

                raw_title = (
                    merged.get("Officium") or merged.get("Scriptura")
                    or merged.get("title") or _parse_rank(merged.get("Rank"))
                )
                title = _clean_title(raw_title) if raw_title else ""
                rank = _parse_rank(merged.get("Rank"))

                has_lectio1 = bool(merged.get("Lectio1") or merged.get("Lectio 1"))
                has_lectio2 = bool(merged.get("Lectio2") or merged.get("Lectio 2"))
                has_lectio4_or_more = any(
                    merged.get(f"Lectio{i}") for i in list(range(4, 13)) + list(range(90, 100))
                )
                hymn_keys = [k for k in merged if k.lower().startswith("hymnus")]
                ant_keys = [k for k in merged if k.lower().startswith("ant")]

                def _has_vespers():
                    return has_lectio2 or any("vesper" in k.lower() for k in hymn_keys) \
                           or any("vesper" in k.lower() for k in ant_keys)

                def _has_laudes():
                    return has_lectio1 or any("laudes" in k.lower() for k in hymn_keys) \
                           or any(k.lower() in ("ant laudes",) for k in ant_keys) \
                           or any(k.lower() in (f"ant {i}", f"ant{i}") for i in range(1, 10) for k in ant_keys)

                def _has_matins():
                    return has_lectio4_or_more or any("matutin" in k.lower() for k in hymn_keys) \
                           or any(k.lower() in ("ant matutinum", "ant matins") for k in ant_keys) \
                           or (any("completorium" in k.lower() for k in hymn_keys + ant_keys) and has_lectio4_or_more)

                def _has_completorium():
                    # Any of these source keys signals real Completorium content:
                    #   * direct keys (Ant/Capitulum/Oratio/Lectio/Responsory/Hymnus Completorium)
                    #   * the @-reference key (Special Completorium) — appears in 7 files
                    #   * the legacy "Completorium" section key
                    completorium_keys = (
                        "ant completorium", "ant completine", "completorium",
                        "special completorium",
                        "capitulum completorium", "hymnus completorium",
                        "hymnus completorium_c", "hymnusm completorium",
                        "oratio completorium", "lectio completorium",
                        "responsory completorium",
                    )
                    if any(k.lower() in completorium_keys for k in merged):
                        return True
                    if any(k.lower() in completorium_keys for k in ant_keys + hymn_keys):
                        return True
                    return "completorium" in file_stem.lower() \
                           or merged.get("Completorium") is not None

                sections = []
                if _has_vespers():
                    sections.append(("Vespers", merged))
                if _has_laudes():
                    sections.append(("Laudes", merged))
                if _has_matins():
                    sections.append(("Matins", merged))
                if _has_completorium():
                    sections.append(("Compline", merged))
                if not sections:
                    sections.append(("", merged))

                if file_type in CALENDAR_FILE_TYPES:
                    conn.execute(
                        """INSERT OR REPLACE INTO divine_office_calendar
                           (key, language, title, rank, grade, tempora_file, sancti_file, commune_file)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            file_stem, lang, title, rank, merged.get("Grade", 0),
                            f"{file_type}/{file_stem}" if file_type == "tempora" else None,
                            f"{file_type}/{file_stem}" if file_type == "sancti" else None,
                            f"{file_type}/{file_stem}" if file_type == "commune" else None,
                        ),
                    )
                    calendar_rows += 1

                def _inline_hymn_resolve(ref: str) -> str:
                    """
                    Resolve @:SectionName refs against the merged JSON dict (same file).
                    E.g. @:Hymnus Vespera  →  merged.get("Hymnus Vespera")
                    Strips trailing ::s/SEARCH/REPLACE/ substitutions.
                    """
                    if not ref or not ref.startswith("@:"):
                        return ref
                    ref = ref[1:]  # drop leading @, leaving ":Hymnus Vespera"
                    ref = ref.lstrip(":")  # strip the remaining leading colon
                    subs = ""
                    if "::" in ref:
                        ref, subs = ref.split("::", 1)
                    key = ref.strip()  # e.g. "Hymnus Vespera"
                    # Case-insensitive lookup in merged dict
                    key_lower = key.lower()
                    for k, v in merged.items():
                        if k.lower() == key_lower:
                            text = str(v)
                            for s in subs.split("/;"):
                                s = s.strip()
                                if s.startswith("s/") and s.count("/") >= 4:
                                    parts = s[2:].split("/", 2)
                                    if len(parts) == 3:
                                        text = text.replace(parts[1], parts[2])
                            return text

                # ─────────────────────────────────────────────────────────
                # Commune fallback — for sancti feasts whose source file
                # doesn't define Lectio1/2/3 or Responsory1/2/3, fall back
                # to the matching Commune office (Apostles, Martyrs, etc.).
                # The Divinum Officium convention is that 1st-nocturn readings
                # and responsories come from the commune when the feast
                # doesn't have its own.
                # ─────────────────────────────────────────────────────────
                if file_type == "sancti":
                    # Use EN txt Officium if the JSON has none (some feasts
                    # use [Rank] for the title and leave [Officium] empty).
                    _title_for_commune = raw_title or title
                    if not _title_for_commune and en_txt_sections:
                        _title_for_commune = en_txt_sections.get("Officium", "")
                    if not _title_for_commune and en_txt_sections:
                        _title_for_commune = en_txt_sections.get("Rank", "")
                    _commune_office = _resolve_commune_from_title(_title_for_commune)
                    if _commune_office:
                        for _field, _key, _alt_key in (
                            ("lectio1", "Lectio1", "Lectio1 in 2 loco"),
                            ("lectio2", "Lectio2", "Lectio2 in 2 loco"),
                            ("lectio3", "Lectio3", "Lectio3 in 2 loco"),
                            ("responsory1", "Responsory1", "Responsory1 in 2 loco"),
                            ("responsory2", "Responsory2", "Responsory2 in 2 loco"),
                            ("responsory3", "Responsory3", "Responsory3 in 2 loco"),
                        ):
                            if not merged.get(_key):
                                fb = _commune_fallback_lookup(do_dir, _commune_office, _key, _alt_key)
                                if fb:
                                    merged[_key] = fb

                for office_type, sec in sections:
                    hymn = None
                    if office_type == "Vespers":
                        hymn = merged.get("Hymnus Vespera") or merged.get("HymnusM Vespera")
                    elif office_type == "Laudes":
                        hymn = merged.get("Hymnus Laudes") or merged.get("HymnusM Laudes")
                    elif office_type == "Matins":
                        hymn = merged.get("Hymnus Matutinum") or merged.get("HymnusM Matutinum")
                    elif office_type == "Compline":
                        hymn = (merged.get("Hymnus Completorium_C")
                                or merged.get("Hymnus Completorium")
                                or merged.get("HymnusM Completorium")
                                or _ms("Hymnus Completorium"))
                    # Resolve inline @:SectionName refs against merged JSON
                    if hymn and str(hymn).startswith("@:"):
                        hymn = _inline_hymn_resolve(str(hymn))

                    laudes_ants = [
                        merged.get(f"Ant {i}") or merged.get(f"Ant{i}") or ""
                        for i in range(1, 10)
                    ]
                    vespera_ants = []
                    v1 = merged.get("Ant Vespera") or merged.get("AntVespera")
                    if v1:
                        vespera_ants.append(v1)
                    for i in range(1, 13):
                        v = merged.get(f"Ant Vespera {i}") or merged.get(f"AntVespera{i}")
                        if v:
                            vespera_ants.append(v)
                    # Marian variants (rare, e.g. C12 has Ant VesperaBMV)
                    v_bmv = merged.get("Ant VesperaBMV")
                    if v_bmv:
                        vespera_ants.append(v_bmv)
                    while len(vespera_ants) < 12:
                        vespera_ants.append("")
                    vespera_ants = vespera_ants[:12]  # CAP at 12 columns

                    if office_type == "Laudes":
                        lectio1 = merged.get("Lectio1") or merged.get("Lectio 1")
                        lectio2, lectio3 = None, None
                        resp1 = merged.get("Responsory1")
                        resp2, resp3 = None, None
                        capitulum = merged.get("Capitulum Laudes")
                    elif office_type == "Vespers":
                        lectio1 = merged.get("Lectio2") or merged.get("Lectio 2")
                        lectio2 = merged.get("Lectio1") or merged.get("Lectio 1")
                        lectio3 = None
                        resp1 = (merged.get("Responsory Vespera 1")
                                 or merged.get("Responsory Vespera")
                                 or merged.get("Responsory2"))
                        resp2, resp3 = None, None
                        capitulum = merged.get("Capitulum Vespera")
                    elif office_type == "Compline":
                        capitulum = (merged.get("Capitulum Completorium")
                                     or merged.get("Capitulum Completorium_")
                                     or _ms("Completorium_"))
                        lectio1 = merged.get("Lectio Completorium") or _ms("Lectio Completorium")
                        lectio2, lectio3 = None, None
                        resp1 = merged.get("Responsory Completorium") or _ms("Responsory Completorium")
                        resp2, resp3 = None, None
                        # Standard Compline oratio (Visita) — used when source has no specific one
                        _visita_la = (
                            "Vísita, quǽsumus, Dómine, habitátionem istam, et ómnes insídias "
                            "inimíci ab ea repélle: ángeli sancti tui custódiam præstent, et "
                            "nos in pace custodíre dignéris. Per Dóminum."
                        )
                        _visita_en = (
                            "Visit, we pray, Lord, this dwelling, and drive away from it all "
                            "the snares of the enemy: may your holy angels dwell in it to guard "
                            "us, and may you in your mercy keep us in peace. Through Christ our Lord."
                        )
                        compline_oratio = (
                            merged.get("Oratio Compline")
                            or merged.get("OratioCompline")
                            or merged.get("Oratio Completorium")
                            or merged.get("Oratio")
                            or _ms("Oratio Completorium")
                            or (_visita_en if lang == "en" else _visita_la)
                        )
                    else:
                        lectio1 = merged.get("Lectio4") or merged.get("Lectio 4") \
                                   or merged.get("Lectio94") \
                                   or merged.get("Lectio1") or merged.get("Lectio 1")
                        lectio2 = merged.get("Lectio5") or merged.get("Lectio 5") \
                                   or merged.get("Lectio2") or merged.get("Lectio 2")
                        lectio3 = merged.get("Lectio6") or merged.get("Lectio 6") \
                                   or merged.get("Lectio3") or merged.get("Lectio 3")
                        resp1, resp2, resp3 = merged.get("Responsory1"), merged.get("Responsory2"), merged.get("Responsory3")
                        capitulum = merged.get("Capitulum")

                    sec_title = title
                    if len(sections) > 1:
                        sec_title = f"{title} — {office_type}" if title else office_type

                    if office_type == "Compline":
                        # Compline antiphon lives in matins_antiphon column (UI convention).
                        # Priority: source Ant Completorium > standard Salva nos antiphon.
                        # Salva nos is the standard Marian Compline antiphon — used for any
                        # Compline office whose source doesn't define a specific one
                        # (e.g. the 6 Special Completorium DSL files in 11-02, Quad6-4/5/6r).
                        _salva_nos_la = (
                            "Salva nos, Dómine, vigilántes, custódi nos dormiéntes, "
                            "ut vigilémus cum Christo et requiescámus in pace."
                        )
                        _salva_nos_en = (
                            "Keep us safe, Lord, while we are awake, and guard us as we sleep, "
                            "so that we may keep watch with Christ and rest in peace."
                        )
                        matins_antiphon = (
                            merged.get("Ant Completorium")
                            or _ms("Ant Completorium")
                            or (_salva_nos_en if lang == "en" else _salva_nos_la)
                        )
                    else:
                        matins_antiphon = None  # matins antiphon populated by dedicated column in source

                    # Collect any unmapped fields into supplemental JSON for UI display.
                    # Must be an ordered sequence (not a set): iteration order here becomes
                    # the JSON key order, and set iteration order is hash-seed-dependent,
                    # which broke reproducible builds (F-Droid rebuild verification).
                    supplemental_keys = (
                        'Lectio4', 'Lectio 4', 'Lectio5', 'Lectio 5', 'Lectio6', 'Lectio 6',
                        'Responsory1', 'Responsory2', 'Responsory3',
                        'Responsory4', 'Responsory5', 'Responsory6', 'Responsory7', 'Responsory8',
                        'Scriptura',
                    )
                    supp_data = {}
                    for k in supplemental_keys:
                        if k in merged and merged[k] is not None:
                            supp_data[k] = merged[k]
                    supplemental = json.dumps(supp_data) if supp_data else None

                    conn.execute(
                        """INSERT INTO divine_office
                           (file, file_type, language, title, office_type, invitatorium,
                            antiphon_1, antiphon_2, antiphon_3, antiphon_4, antiphon_5,
                            antiphon_6, antiphon_7, antiphon_8, antiphon_9,
                            antiphon_vespera_1, antiphon_vespera_2, antiphon_vespera_3,
                            antiphon_vespera_4, antiphon_vespera_5, antiphon_vespera_6,
                            antiphon_vespera_7, antiphon_vespera_8, antiphon_vespera_9,
                            antiphon_vespera_10, antiphon_vespera_11, antiphon_vespera_12,
                            hymn, lectio_1, lectio_2, lectio_3,
                            responsory_1, responsory_2, responsory_3,
                            versus, preces, capitulum, oratio, conclusio, matins_antiphon,
                            supplemental)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                                   ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                                   ?, ?, ?, ?, ?)""",
                        (
                            rel.rsplit(".json", 1)[0], file_type, lang, sec_title,
                            office_type if office_type else None,
                            merged.get("Invitatorium") or merged.get("Invit"),
                            *laudes_ants,
                            *vespera_ants,
                            hymn,
                            _normalize_office_text(lectio1),
                            _normalize_office_text(lectio2),
                            _normalize_office_text(lectio3),
                            _normalize_office_text(resp1),
                            _normalize_office_text(resp2),
                            _normalize_office_text(resp3),
                            merged.get("Versum") or merged.get("Versus"),
                            merged.get("Preces"),
                            capitulum,
                            _normalize_office_text(
                                compline_oratio if office_type == "Compline" else (
                                    merged.get(f"Oratio {office_type}")
                                    or merged.get(f"Oratio{office_type}")
                                    or merged.get("Oratio")
                                    or merged.get("Oratio 2")
                                    or merged.get("Oratio2")
                                    or merged.get("Oratio 3")
                                    or merged.get("Oratio3")
                                    or merged.get("Oratio Completorium")
                                )
                            ),
                            merged.get("Conclusio") or (
                                "Benedicamus Domino. Deo gratias." if lang == "la"
                                else "Benedicamus Domino. Thanks be to God."
                            ),
                            matins_antiphon,
                            supplemental,
                        ))
                    office_rows += 1

            elif isinstance(data, dict):
                for key, val in data.items():
                    key_str = str(key)
                    if key_str.startswith("("):
                        inner = key_str[1:-1]
                        p = [pt.strip().strip("'\"") for pt in inner.split(",")]
                        day_str = p[0]
                        ot = _normalize_office_type(p[1]) if len(p) > 1 else ""
                        try:
                            day = int(day_str)
                        except ValueError:
                            day = 0
                    elif key_str.startswith("Day"):
                        day_rest = key_str[len("Day"):]
                        m = re.match(r"^([a-z]?)(\d+)", day_rest)
                        day = int(m.group(2)) if m else 0
                        ot = day_rest.split("_", 1)[1] if "_" in day_rest else ""
                    else:
                        try:
                            day = int(key_str)
                        except ValueError:
                            day = 0
                        ot = key_str

                    norm_ot = _normalize_office_type(ot)
                    if not norm_ot:
                        continue  # Skip rows without a usable office type
                    conn.execute(
                        """INSERT OR IGNORE INTO divine_office_psalms
                           (day, office_type, language, antiphon, psalms)
                           VALUES (?, ?, ?, ?, ?)""",
                        (
                            day,
                            norm_ot,
                            lang,
                            val.get("antiphon") if isinstance(val, dict) else None,
                            json.dumps(val.get("psalms", []) if isinstance(val, dict) else []),
                        ),
                    )
                    psalm_rows += 1

    print(f"  Divine Office: {office_rows} offices, {calendar_rows} calendar entries, {psalm_rows} psalm rows.")

    print("  Pre-expanding psalm texts from Latin Psalmi txt files...")
    major_secs = _load_txt_file("Psalmi major.txt", horas_dir)
    mat_secs = _load_txt_file("Psalmi matutinum.txt", horas_dir)

    # Load Compline (Completorium) antiphons + psalm refs from Psalmi minor.txt.
    # Each day has one antiphon + 3 psalm refs (e.g. "Have mercy... 4,90,133").
    # Without this, the Compline row in divine_office_psalms would inherit
    # the Laudes blocks (since the JSON pre-insert doesn't know about it).
    def _flush_comp_day(target_day, ant, refs):
        if target_day is None or (ant is None and not refs):
            return
        verses = []
        if refs:
            for ref in refs:
                verses.extend(_expand_psalm_ref(conn, ref, lang=lang))
        compline_blocks_by_day[target_day] = [
            {"antiphon": ant, "verses": verses}
        ]

    minor_txt_path = os.path.join(horas_dir, "Psalterium", "Psalmi", "Psalmi minor.txt")
    compline_blocks_by_day = {}
    if os.path.exists(minor_txt_path):
        day_map_comp = {"Dominica": 0, "Feria II": 1, "Feria III": 2, "Feria IV": 3,
                        "Feria V": 4, "Feria VI": 5, "Sabbato": 6,
                 "Sabato": 6}  # misspelt in English Psalmi minor [Tertia]
        in_comp = False
        with open(minor_txt_path, encoding="utf-8") as fh:
            cur_day = None
            cur_ant = None
            cur_refs = None
            for raw in fh:
                line = raw.rstrip("\n")
                if line.startswith("[") and line.endswith("]"):
                    # section change — flush current
                    if in_comp:
                        _flush_comp_day(cur_day, cur_ant, cur_refs)
                    in_comp = (line[1:-1] == "Completorium")
                    cur_day = None
                    cur_ant = None
                    cur_refs = None
                    continue
                if not in_comp:
                    continue
                # Antiphon line: "Dominica = Have mercy..."
                if "=" in line:
                    # new day — flush previous
                    if cur_day is not None:
                        _flush_comp_day(cur_day, cur_ant, cur_refs)
                    label, rest = line.split("=", 1)
                    label = label.strip()
                    if label not in day_map_comp:
                        continue
                    cur_day = day_map_comp[label]
                    cur_ant = rest.strip().rstrip(".")
                    cur_refs = None
                    continue
                # Psalm ref line: "4,90,133" — must follow an antiphon line
                if line.strip() and cur_day is not None and cur_refs is None:
                    refs = [r.strip() for r in line.replace(" ", "").split(",") if r.strip()]
                    if refs:
                        cur_refs = refs
            # flush last
            if in_comp:
                _flush_comp_day(cur_day, cur_ant, cur_refs)
        print(f"  Compline psalm blocks loaded for {len(compline_blocks_by_day)} days.")

    ferial_map = {}
    for sec_key, sec_rows in major_secs.items():
        m = re.match(r"^Day(\d+)\s+(.*)$", sec_key)
        if not m:
            continue
        day = int(m.group(1))
        ot_raw = m.group(2).strip()
        ot = "Vespers" if ot_raw.lower().startswith("vesper") else "Laudes" if ot_raw.lower().startswith("laudes") else ot_raw
        blocks = _build_blocks_from_txt_rows(sec_rows, conn, lang=lang)
        if blocks:
            # Source splits some days into "DayN Laudes1" + "DayN Laudes2" (the
            # second being the bare-verse continuations of the first's antiphons).
            # Append to existing key so the full block list is preserved.
            ferial_map.setdefault((day, ot), []).extend(blocks)

    matins_map = {}
    for sec_key, sec_rows in mat_secs.items():
        if not sec_key.startswith("Day"):
            continue
        # Only `DayN` (digit-only) is a ferial Matins cycle. Skip DaymN, DayaN, etc.
        # which are sub-sections (nocturn 2, antiphons only, etc.).
        rest = sec_key[len("Day"):]
        if not rest or not rest[0].isdigit():
            continue
        try:
            day = int(rest)
        except ValueError:
            continue
        blocks = _build_blocks_from_txt_rows(sec_rows, conn, lang=lang)
        if blocks:
            matins_map[day] = blocks

    # Ensure Day 0–6 ferial rows exist for Laudes/Vespers/Matins/Compline in the current language.
    # The pre-processed JSON only inserts these for `la` (English has no Psalmi major.json),
    # so without this step EN users would see no psalm verses for the ferial cycle.
    for day in range(7):
        for ot in ("Laudes", "Vespers", "Matins", "Compline"):
            existing = conn.execute(
                "SELECT 1 FROM divine_office_psalms WHERE day=? AND office_type=? AND language=?",
                (day, ot, lang),
            ).fetchone()
            if not existing:
                conn.execute(
                    "INSERT INTO divine_office_psalms (day, office_type, language, antiphon, psalms) VALUES (?, ?, ?, NULL, '[]')",
                    (day, ot, lang),
                )

    # Register Compline (Completorium) blocks in ferial_map so the UPDATE
    # pass below finds them and overwrites the Laudes-fallback blocks that
    # the JSON-inserted 'Compline' rows would otherwise receive.
    for day, blocks in compline_blocks_by_day.items():
        ferial_map[(day, "Compline")] = blocks

    expanded = 0
    cu = conn.execute(
        "SELECT id, day, office_type FROM divine_office_psalms WHERE language=?",
        (lang,),
    )
    for row_id, day, office_type in cu.fetchall():
        ot = office_type or "Laudes"
        blocks = None
        if ot == "Matins":
            blocks = matins_map.get(day)
        elif ot == "Compline":
            blocks = ferial_map.get((day, "Compline"))
        else:
            blocks = ferial_map.get((day, ot))
            if not blocks:
                other = "Vespers" if ot == "Laudes" else "Laudes"
                blocks = ferial_map.get((day, other))
            if not blocks:
                weekday = (day - 1) % 7
                blocks = ferial_map.get((weekday, ot))
        if blocks:
            conn.execute(
                "UPDATE divine_office_psalms SET psalm_text=? WHERE id=?",
                (json.dumps(blocks, ensure_ascii=False), row_id),
            )
            expanded += 1

    print(f"  Expanded {expanded} psalm rows with antiphon text and verse text.")

    print("  Building hymn lookup from Major/Minor Special.txt...")
    hymn_lookup = _build_hymn_lookup(horas_dir)
    hymn_keys_found = len(hymn_lookup)

    print("  Resolving hymn @-references...")
    hymn_resolved = _post_resolve_hymns(conn, horas_dir)
    print(f"  Resolved {hymn_resolved} hymn @-references.")

    print("  Post-processing hymns (tag expansion, @-ref resolution, ferial hymns)...")
    _HYMN_TAG_PAT = re.compile(r"^\{:H-([^:}]+):\}")
    HYMN_HORAS = horas_dir  # language-specific horas dir

    def _strip_tag(line: str) -> str:
        return _HYMN_TAG_PAT.sub("", line)

    # Build comprehensive tag -> text lookup from ALL language-specific horas .txt files
    tag_to_text: dict[str, str] = {}
    for root, dirs, files in os.walk(HYMN_HORAS):
        dirs.sort()  # os.walk's traversal order is filesystem-dependent otherwise, breaking reproducible builds
        for fn in sorted(files):
            if not fn.endswith(".txt"):
                continue
            fp = os.path.join(root, fn)
            with open(fp, encoding="utf-8", errors="ignore") as fh:
                current_key: str | None = None
                lines: list[str] = []
                pending_tag: str | None = None
                for raw in fh:
                    line = raw.rstrip("\n")
                    if line.startswith("[") and line.endswith("]"):
                        if current_key is not None and lines and pending_tag:
                            tag_to_text[pending_tag] = "\n".join(lines)
                        current_key = line[1:-1]
                        lines = []
                        pending_tag = None
                        continue
                    if current_key is None:
                        continue
                    m = _HYMN_TAG_PAT.match(line)
                    if m:
                        pending_tag = m.group(1)
                    if line.startswith("(") or line.startswith("  (") or line.strip() == "":
                        pass
                    else:
                        lines.append(_strip_tag(line))
                if current_key is not None and lines and pending_tag:
                    tag_to_text[pending_tag] = "\n".join(lines)
    print(f"    Loaded {len(tag_to_text)} hymn tag definitions.")

    # Now call _do_divine_office_backfill with tag_to_text available
    _do_divine_office_backfill(conn, ferial_map, matins_map, hymn_lookup, tag_to_text, lang, horas_dir)

    def _resolve_hymn_ref(ref: str) -> str:
        """Resolve a hymn @-reference string to its full text."""
        if not ref or not ref.startswith("@"):
            return ref
        text_part, _, subst_part = ref.partition("::")
        subs = subst_part.strip()
        core = text_part.lstrip("@")
        if ":" in core:
            file_part, sec_name = core.split(":", 1)
            fp = os.path.join(HYMN_HORAS, file_part + ".txt")
        else:
            fp = ""
            sec_name = core
        sections: dict[str, list[str]] = {}
        if fp and os.path.exists(fp):
            with open(fp, encoding="utf-8", errors="ignore") as fh:
                current: str | None = None
                for raw in fh:
                    line = raw.rstrip("\n")
                    if line.startswith("[") and line.endswith("]"):
                        current = line[1:-1]
                        sections.setdefault(current, [])
                    elif current is not None:
                        sections[current].append(line)
        for k, v in sections.items():
            if k.lower() == sec_name.lower():
                text = "\n".join(v)
                if subs:
                    for s in subs.split("/;"):
                        s = s.strip()
                        if s.startswith("s/"):
                            parts = s[2:].split("/", 2)
                            if len(parts) == 3:
                                text = text.replace(parts[1], parts[2])
                return text
        return ref

    # Build ferial hymn lookup: day+office_type -> hymn text
    ferial_hymns: dict[tuple[int, str], str] = {}
    for tag, text in tag_to_text.items():
        # Match patterns like "LaudsFeria", "VespFeria", "LaudsAdv", etc.
        m = re.match(r"^(Lauds|Vesp|Mat)([A-Z][a-z]*)$", tag)
        if m:
            ot = "Laudes" if m.group(1) == "Lauds" else "Vespers" if m.group(1) == "Vesp" else "Matins"
            ferial_hymns[(0, ot)] = text  # Default to Sunday (day 0)
    # More specific ferial lookup
    for tag, text in tag_to_text.items():
        if tag in ("LaudsFeria", "VespFeria"):
            ot = "Laudes" if "Lauds" in tag else "Vespers"
            ferial_hymns[(0, ot)] = text

    hymn_updated = 0
    cu = conn.execute("SELECT id, hymn FROM divine_office WHERE hymn IS NOT NULL")
    for row_id, hymn in cu.fetchall():
        if not hymn:
            continue
        # Step 1: expand {:H-TagName:} tag markup
        tag_m = re.match(r"^\{:H-([^:}]+):\}(.*)$", hymn, re.DOTALL)
        if tag_m:
            tag, rest = tag_m.group(1), tag_m.group(2)
            expanded = tag_to_text.get(tag, "")
            if rest.strip():
                expanded = expanded.rstrip() + "\n" + rest.strip()
            conn.execute("UPDATE divine_office SET hymn=? WHERE id=?", (expanded, row_id))
            hymn_updated += 1
            hymn = expanded  # for step 2

        # Step 2: resolve @-references
        if hymn.startswith("@"):
            resolved = _resolve_hymn_ref(hymn)
            if resolved != hymn:
                conn.execute("UPDATE divine_office SET hymn=? WHERE id=?", (resolved, row_id))
                hymn_updated += 1

    # Step 3: backfill ferial hymns
    ferial_hymn_tags = {
        "Laudes": "LaudsFeria",
        "Vespers": "VespFeria",
        "Matins": None,  # resolved below from hymn_lookup
    }
    ferial_updated = 0
    for ot, tag in ferial_hymn_tags.items():
        if ot == "Matins":
            # Use the Sunday ferial Matins hymn from Matutinum Special.txt
            # (stored as "Day0 Hymnus" in hymn_lookup). This applies to all
            # Matins rows that don't have an inline hymn or @-ref.
            hymn_text = (
                hymn_lookup.get("Day0 Hymnus")
                or hymn_lookup.get("Hymnus Day0")
            )
        else:
            hymn_text = tag_to_text.get(tag)
        if not hymn_text:
            continue
        n = conn.execute(
            "UPDATE divine_office SET hymn=? WHERE office_type=? AND (hymn IS NULL OR hymn = '')",
            (hymn_text, ot),
        ).rowcount
        ferial_updated += n

    # Step 3b: backfill ferial hymns for NULL-office-type entries
    # that have antiphon data indicating which office they belong to
    ferial_null_updated = 0
    for ot, tag in ferial_hymn_tags.items():
        if ot == "Matins":
            hymn_text = (
                hymn_lookup.get("Day0 Hymnus")
                or hymn_lookup.get("Hymnus Day0")
            )
        else:
            hymn_text = tag_to_text.get(tag)
        if not hymn_text:
            continue
        if ot == "Laudes":
            # Has any laudes antiphon column filled
            n = conn.execute(
                "UPDATE divine_office SET hymn=? WHERE office_type IS NULL "
                "AND (hymn IS NULL OR hymn = '') "
                "AND (antiphon_1 IS NOT NULL AND antiphon_1 != '')",
                (hymn_text,),
            ).rowcount
        elif ot == "Vespers":
            # Has any vespera antiphon column filled
            n = conn.execute(
                "UPDATE divine_office SET hymn=? WHERE office_type IS NULL "
                "AND (hymn IS NULL OR hymn = '') "
                "AND (antiphon_vespera_1 IS NOT NULL AND antiphon_vespera_1 != '')",
                (hymn_text,),
            ).rowcount
        else:
            continue  # Matins not inferred from antiphons
        ferial_null_updated += n
    ferial_updated += ferial_null_updated
    print(f"    Updated {hymn_updated} hymn rows (tag expand + @-resolve), backfilled {ferial_updated} ferial hymn rows (incl. {ferial_null_updated} NULL-ot).")

    # Step 4: resolve remaining cross-file @ refs
    # Scan ALL Latin horas directories (Sancti, Commune, Tempora) to build a
    # complete file index keyed by filename -> {section_name: [lines]}.
    hymn_file_index: dict[str, dict[str, list[str]]] = {}
    for subdir in ("Sancti", "Commune", "Tempora"):
        subdir_path = os.path.join(HYMN_HORAS, subdir)
        if not os.path.isdir(subdir_path):
            continue
        for fn in os.listdir(subdir_path):
            if not fn.endswith(".txt"):
                continue
            fp = os.path.join(subdir_path, fn)
            sections: dict[str, list[str]] = {}
            current: str | None = None
            with open(fp, encoding="utf-8", errors="ignore") as fh:
                for raw in fh:
                    line = raw.rstrip("\n")
                    if line.startswith("[") and line.endswith("]"):
                        current = line[1:-1]
                        sections.setdefault(current, [])
                    elif current is not None:
                        sections[current].append(line)
            if sections:
                hymn_file_index[fn] = sections

    def _resolve_hymn_chain(ref: str, _seen: set | None = None, default_kind: str = "hymn") -> str:
        """
        Resolve a hymn/responsory/lectio reference string to its full text.
        Handles:
          @:Hymnus Vespera        -> inline section in source file
          @Sancti/02-22          -> default hymn in target file
          @Sancti/02-22:Hymnus Vespera
          @Commune/C11           -> default hymn
          @Tempora/Pasc2-3:Hymnus Laudes
          @Commune/C6::16-25     -> trailing :: marker, no actual sub
          ::s/PATTERN/REPLACEMENT/;::s/PATTERN/REPLACEMENT/  (subs)
          default_kind: "hymn" (default), "responsory" or "lectio" — used when
            the ref has no :section hint to choose a sensible default
            (Responsory1 for responsory, Lectio1 for lectio, Hymnus for hymn).
        Returns the resolved text or the original ref if unresolved.
        """
        if _seen is None:
            _seen = set()
        if not ref or not ref.startswith("@"):
            return ref

        # Detect and strip trailing date range slugs (::16-25, ::Pasc2-3, etc.)
        cleaned = ref.lstrip("@")
        slug = ""
        m = re.match(r"^(.+?)(::[a-zA-Z0-9_-]+)$", cleaned)
        if m:
            slug = m.group(2)  # e.g. "::16-25"
            cleaned = m.group(1)

        # Extract ::substitutions if present
        subs = ""
        if "::" in cleaned:
            cleaned, subs = cleaned.split("::", 1)
        elif slug:
            subs = slug.lstrip(":")

        # Resolve file_part and sec_hint
        if ":" in cleaned:
            file_part, sec_hint = cleaned.split(":", 1)
        else:
            file_part, sec_hint = cleaned, ""

        file_part = file_part.strip()
        fn = file_part.split("/")[-1] + ".txt"

        sections = hymn_file_index.get(fn, {})

        # Helper: find section by (partial) name match
        def find_section(hint: str) -> str | None:
            hint_lower = hint.lower()
            for sec_name, lines in sections.items():
                sn_lower = sec_name.lower()
                # Exact-ish match: hint appears in section name
                if hint_lower in sn_lower or sn_lower in hint_lower:
                    return "\n".join(lines)
            return None

        # Primary section lookup
        raw_text: str | None = None
        if sec_hint:
            raw_text = find_section(sec_hint)
        else:
            # Default: pick the section type matching default_kind
            if default_kind == "responsory":
                for pref in ("responsory 1", "responsory1", "responsory"):
                    raw_text = find_section(pref)
                    if raw_text: break
            elif default_kind == "lectio":
                for pref in ("lectio 1", "lectio1", "lectio"):
                    raw_text = find_section(pref)
                    if raw_text: break
            else:  # hymn
                for pref in ("vesper", "laudes", "matutin"):
                    for sec_name, lines in sections.items():
                        if "hymnus" in sec_name.lower() and pref in sec_name.lower():
                            raw_text = "\n".join(lines)
                            break
                    if raw_text:
                        break

        if raw_text is None:
            return ref  # file not found or section not found

        # If the resolved text is itself a @ reference, follow the chain
        stripped = raw_text.strip()
        if stripped.startswith("@") and stripped not in _seen:
            _seen2 = set(_seen) | {stripped}
            return _resolve_hymn_chain(stripped, _seen2, default_kind=default_kind)

        # Apply substitutions
        if subs:
            raw_text = _apply_subs(raw_text, subs)

        return raw_text

    def _apply_subs(text: str, subs: str) -> str:
        """Apply sed-style s/SEARCH/REPLACE/ substitutions."""
        for s in subs.split("/;"):
            s = s.strip()
            if s.startswith("s/") and s.count("/") >= 4:
                parts = s[2:].split("/", 2)
                if len(parts) == 3:
                    text = text.replace(parts[1], parts[2])
        return text

    cross_resolved = 0
    cu = conn.execute("SELECT id, hymn FROM divine_office WHERE hymn LIKE '@%'")
    for row_id, hymn_ref in cu.fetchall():
        resolved = _resolve_hymn_chain(hymn_ref)
        if resolved != hymn_ref:
            conn.execute(
                "UPDATE divine_office SET hymn=? WHERE id=?",
                (resolved, row_id),
            )
            cross_resolved += 1

    # Step 4b: also resolve @-refs in lectio_1/2/3 and responsory_1/2/3 columns
    # Many sancti/tempora files use `@Sancti/XX-YY:Responsory1` style refs to
    # share text with another office. The compiler's section parser already
    # stored the raw @-ref in those columns; here we follow the chain.
    # The column N (1/2/3) is used as a section hint when the @-ref has none
    # (e.g. `@Sancti/06-30` in `responsory_1` resolves to 06-30's Responsory1,
    # not its default Hymnus).
    field_resolved = 0
    for col, kind, n in (
        ("lectio_1", "lectio", 1), ("lectio_2", "lectio", 2), ("lectio_3", "lectio", 3),
        ("responsory_1", "responsory", 1), ("responsory_2", "responsory", 2), ("responsory_3", "responsory", 3),
    ):
        cu = conn.execute(
            f"SELECT id, {col} FROM divine_office WHERE {col} LIKE '@%'"
        )
        for row_id, ref in cu.fetchall():
            # If the @-ref has no :section hint, append a default section based
            # on the column number (Responsory1/2/3, Lectio1/2/3).
            if ":" not in ref and "@" in ref and "/" in ref:
                default_sec = f"Responsory{n}" if kind == "responsory" else f"Lectio{n}"
                ref = f"{ref}:{default_sec}"
            resolved = _resolve_hymn_chain(ref, default_kind=kind)
            if resolved != ref:
                conn.execute(
                    f"UPDATE divine_office SET {col}=? WHERE id=?",
                    (resolved, row_id),
                )
                field_resolved += 1
    print(f"    Cross-file @ ref resolution: {cross_resolved} hymn rows, {field_resolved} lectio/responsory cells resolved.")

    _compile_little_hours(conn, lang)


# ─────────────────────────────────────────────────────────────────────────────
# Little hours (Prime, Terce, Sext, None)
#
# The weekly psalter cycle under the 1960 rubrics is built as one ferial row per
# weekday (file "ferial/<dow>") plus its psalms. Seasonal texts are stored as
# override rows (file "season/<key>", see _LITTLE_HOUR_SEASONS) whose non-NULL
# columns the app lays over the ferial row; matins_antiphon there replaces the
# psalm antiphon. Feast propers (including the proper chapters of Christmastide,
# Ascensiontide and Pentecost) and Prime's Martyrology are not handled yet.
#
# Column use for these rows:
#   invitatorium – opening (Deus in adjutorium, Gloria, Alleluia)
#   hymn, capitulum, responsory_1 (short responsory), versus
#   oratio       – Prime's fixed collect with its versicles; NULL for Terce/Sext/None,
#                  which take the collect of the day (filled in by the app from Lauds)
#   conclusio    – closing versicles
#   supplemental – Prime only: the Office of Chapter prayers
#   lectio_1     – Prime only: the short lesson
# ─────────────────────────────────────────────────────────────────────────────

def _do_applies_1960(condition: str) -> bool:
    """Whether a DivinumOfficium rubric condition selects the 1960 rubrics."""
    c = condition.lower()
    return "196" in c and "nisi" not in c


def _do_apply_subs(text: str, subs: str) -> str:
    """Apply DivinumOfficium's sed-style "s/PATTERN/REPLACEMENT/flags" substitutions."""
    for m in re.finditer(r"s/((?:[^/\\]|\\.)*)/((?:[^/\\]|\\.)*)/(g?)", subs):
        try:
            text = re.sub(m.group(1), m.group(2).replace("\\", "\\\\"), text,
                          count=0 if m.group(3) else 1)
        except re.error:
            pass
    return text


class _DoOffice:
    """One DivinumOfficium office file (e.g. "Sancti/12-13") read under the 1960 rubrics,
    with per-file fallback to Latin and getproprium-style fallback to its commune."""

    _cache: dict = {}
    # specials.pl getproprium: names looked up under another key in a Commune file
    _COMMUNE_SUBSTITUTE = {"Versum Tertia": "Nocturn 2 Versum", "Versum Sexta": "Nocturn 3 Versum",
                           "Versum Nona": "Versum 2"}

    def __init__(self, rel: str, lang_dir: str):
        self.rel, self.lang_dir = rel, lang_dir

    @classmethod
    def sections(cls, lang_dir: str, rel: str) -> dict:
        key = (lang_dir, rel)
        if key not in cls._cache:
            path = os.path.join(REPO_ROOT, "divinum-officium", "web", "www", "horas", lang_dir, rel + ".txt")
            secs, varied, cur = {}, set(), None
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    for raw in fh:
                        line = raw.rstrip("\n")
                        if not secs and cur is None and line.startswith("@"):
                            # Whole-file inheritance ("@Commune/C2" before any section)
                            secs["__parent__"] = [line[1:].strip()]
                            continue
                        m = re.match(r"^\[([^\]]+)\]\s*(?:\((.*)\))?\s*$", line)
                        if m:
                            name, cond = m.group(1), m.group(2)
                            if cond is None and name not in varied:
                                cur = name
                            elif cond is not None and _do_applies_1960(cond):
                                cur = name
                                varied.add(name)
                            else:
                                cur = None
                                continue
                            secs[cur] = []
                            continue
                        if cur is not None:
                            secs[cur].append(line)
            cls._cache[key] = secs
        return cls._cache[key]

    @staticmethod
    def _resolve_conditions(lines: list) -> list:
        out, i = [], 0
        while i < len(lines):
            t = lines[i].strip()
            m = re.match(r"^\((sed|deinde|atque|si)?\s*([^)]*)\)\s*(.*)$", t)
            if m and m.group(1) == "sed":
                if _do_applies_1960(m.group(2)):
                    if out:
                        out.pop()
                    if re.search(r"omittitur|omittuntur", m.group(2)):
                        i += 1
                        continue
                    i += 1          # the alternative on the next line is taken
                    continue
                i += 2              # alternative for another rubric: skip it
                continue
            if m and m.group(1) is None and m.group(3):
                if _do_applies_1960(m.group(2)):
                    out.append(m.group(3))
                i += 1
                continue
            if m:
                i += 1              # bare rubric directive
                continue
            out.append(lines[i])
            i += 1
        return out

    def exists(self) -> bool:
        return bool(self.sections("Latin", self.rel))

    def _own(self, name: str, rel: str, depth: int = 0):
        """Section `name` of file `rel` (translation, else Latin), following @-references."""
        for lang_dir in (self.lang_dir, "Latin"):
            secs = self.sections(lang_dir, rel)
            if name not in secs:
                continue
            lines = self._resolve_conditions(secs[name])
            while lines and not lines[-1].strip():
                lines.pop()
            if lines and lines[0].startswith("@") and depth < 6:
                m = re.match(r"^@([^:]*)(?::([^:]*))?(?::(.*))?$", lines[0].strip())
                target = m.group(1) or rel
                sec = (m.group(2) or name).strip()
                ref = self._own(sec, target, depth + 1)
                if ref is None:
                    ref = _DoOffice(target, self.lang_dir).get(sec, depth + 1) or None
                if ref and m.group(3):
                    ref = _do_apply_subs("\n".join(ref), m.group(3)).split("\n")
                return (ref or []) + lines[1:]
            return lines
        for lang_dir in (self.lang_dir, "Latin"):
            parent = self.sections(lang_dir, rel).get("__parent__")
            if parent and depth < 6:
                return self._own(name, parent[0], depth + 1)
        return None

    def _field(self, rel: str, name: str) -> str:
        lines = self._own(name, rel) or []
        return lines[0] if lines else ""

    def rank(self) -> float:
        parts = _DoOffice(self.rel, "Latin")._field(self.rel, "Rank").split(";;")
        try:
            return float(parts[2])
        except (IndexError, ValueError):
            return 0.0

    def rule(self) -> str:
        return "\n".join(_DoOffice(self.rel, "Latin")._own("Rule", self.rel) or [])

    def _communes(self) -> list:
        """Commune chain from [Rank] "ex C6" / "vide C6" / "ex Sancti/12-25" (or [Rule])."""
        chain, rel, latin = [], self.rel, _DoOffice(self.rel, "Latin")
        for _ in range(5):
            src = latin._field(rel, "Rank") + "\n" + "\n".join(latin._own("Rule", rel) or [])
            m = re.search(r"(?:ex|vide)\s+(C[0-9a-z]+\b|(?:Sancti|Tempora|Commune)/[\w-]+|[A-Z][a-z]+\d[\w-]*)", src)
            if not m:
                break
            nxt = m.group(1)
            if "/" not in nxt:
                # "C6" is a Commune; a bare stem like "Pasc0-0" is in the same directory.
                nxt = f"Commune/{nxt}" if re.match(r"^C\d", nxt) else f"{rel.split('/')[0]}/{nxt}"
            if nxt in chain or nxt == self.rel:
                break
            chain.append(nxt)
            rel = nxt
        return chain

    def commune_rule(self) -> str:
        latin = _DoOffice(self.rel, "Latin")
        return "\n".join("\n".join(latin._own("Rule", c) or []) for c in self._communes()[:1])

    def get(self, name: str, depth: int = 0) -> list:
        own = self._own(name, self.rel, depth)
        if own:
            return own
        for c in self._communes():
            found = self._own(name, c, depth)
            if found:
                return found
            sub = self._COMMUNE_SUBSTITUTE.get(name)
            if sub and c.startswith("Commune/"):
                found = self._own(sub, c, depth)
                if found:
                    return found
        return []


_LITTLE_HOURS = (
    # (office_type, Psalmi minor section, Minor Special name, Latin title)
    ("Prime", "Prima",  None,    "Prima"),
    ("Terce", "Tertia", "Tertia", "Tertia"),
    ("Sext",  "Sexta",  "Sexta",  "Sexta"),
    ("None",  "Nona",   "Nona",   "Nona"),
)

# Seasonal overrides, keyed as the app computes them (LiturgicalSeason.kt):
#   ant      – Psalmi minor section supplying the psalm antiphons (Prime/Terce/Sext/None
#              take its 1st/2nd/3rd/5th line, as DivinumOfficium's psalmi_minor does)
#   minor    – Minor Special prefix for Terce/Sext/None chapter, responsory, versicle
#   prima    – Prima Special section for Prime's short lesson
#   resp     – Prima Special "Responsory <x>" verse replacing "Qui sedes…" at Prime
#   laus     – "Laus tibi, Domine" replaces Alleluia (Septuagesima to Holy Week)
#   paschal  – add alleluias to short responsories and versicles
# Christmastide, Ascensiontide and Pentecost have no psalter chapters for Terce/Sext/None
# (they come from the day's proper), so Ascension and Pentecost fall back to Paschaltide's.
_LITTLE_HOUR_SEASONS = {
    **{f"Adv{w}": dict(ant=f"Adv{w}", minor="Adv", prima="Adv", resp="Adv") for w in range(1, 5)},
    # Ferias of 17–23 December: proper antiphons per weekday (Monday = Adv42 … Saturday = Adv47)
    **{f"Adv4-{dow}": dict(ant=f"Adv4{dow + 1}") for dow in range(1, 7)},
    "Nat":   dict(prima="Nat", resp="Nat"),
    "Epi":   dict(prima="Epi", resp="Epi"),
    "Quadp": dict(laus=True),
    "Quad":  dict(laus=True, ant="Quad", minor="Quad", prima="Quad"),
    "Quad5": dict(laus=True, ant="Quad5", minor="Quad5", prima="Quad5"),
    "Pasch": dict(ant="Pasch", minor="Pasch", prima="Pasch", resp="Pasch", paschal=True),
    "Asc":   dict(ant="Pasch", minor="Pasch", prima="Asc", resp="Asc", paschal=True),
    "Pent":  dict(ant="Pasch", minor="Pasch", prima="Pent", resp="Pent", paschal=True),
}

_PSALTER_DAYS = {"Dominica": 0, "Feria II": 1, "Feria III": 2, "Feria IV": 3,
                 "Feria V": 4, "Feria VI": 5, "Sabbato": 6,
                 "Sabato": 6}  # misspelt in English Psalmi minor [Tertia]


def _compile_little_hours(conn, lang: str) -> None:
    horas_root = os.path.join(REPO_ROOT, "divinum-officium", "web", "www", "horas")
    lang_dir = "Latin" if lang == "la" else "English"

    def load(rel):
        files = []
        for d in (lang_dir, "Latin"):
            path = os.path.join(horas_root, d, rel)
            files.append(_load_txt_sections(path) if os.path.exists(path) else {})
        return files  # [preferred language, Latin fallback]

    minor_special = load(os.path.join("Psalterium", "Special", "Minor Special.txt"))
    prima_special = load(os.path.join("Psalterium", "Special", "Prima Special.txt"))
    prayers = load(os.path.join("Psalterium", "Common", "Prayers.txt"))

    def section(files, name, _depth=0):
        """Lines of section `name` (or its `name_` base form), Roman 1960 variant only.

        Falls back to Latin when the translation lacks the section, follows
        same-file "@:Other" references, and drops "(sed rubrica …)" alternatives.
        """
        for f in files:
            for key in (name, name + "_"):
                lines = f.get(key)
                if lines is None:
                    continue
                out, skip_next = [], False
                for line in lines:
                    if skip_next:
                        skip_next = False
                        continue
                    stripped = line.strip()
                    if stripped.startswith("(sed ") or stripped.startswith("(deinde "):
                        skip_next = True
                        continue
                    if stripped.startswith("(") and stripped.endswith(")"):
                        continue
                    out.append(line)
                if out and out[0].startswith("@:") and _depth < 5:
                    ref = out[0][2:].split(":")[0].strip()
                    return section(files, ref, _depth + 1)
                return out
        return []

    gloria_lines = section(prayers, "Gloria")
    gloria_v = gloria_lines[0] if gloria_lines else ""

    def render(lines):
        """DivinumOfficium markup -> display text."""
        out = []
        for line in lines:
            t = line.rstrip()
            if t.startswith("/:") and t.endswith(":/"):
                continue                      # rubric
            if t == "_":
                out.append("")                # stanza break
                continue
            if t.startswith("&Gloria"):
                out.append(gloria_v)          # "V. Glória Patri…" in short responsories
                continue
            if t.startswith("$") or t.startswith("&"):
                continue                      # handled explicitly by callers
            if t.startswith("!"):
                t = t[1:]                     # scripture reference
            for prefix in ("v. ", "r. "):
                if t.startswith(prefix):
                    t = t[len(prefix):]
            if t.startswith("* "):
                t = t[2:]                     # doxology marker in hymns
            out.append(t)
        return "\n".join(out).strip()

    def prayer(name, start=0, end=None):
        return render(section(prayers, name)[start:end])

    deo_gratias = "R. Deo grátias." if lang == "la" else "R. Thanks be to God."
    amen = "R. Amen."

    opening = "\n".join([
        prayer("Deus in adjutorium"),
        render(section(prayers, "Alleluia")[:1]),  # per annum; "Laus tibi" belongs to Septuagesima–Lent
    ])
    dominus_vobiscum = prayer("Dominus", 0, 4)
    conclusion = "\n".join([dominus_vobiscum, prayer("Benedicamus Domino"), prayer("Fidelium animae")])

    # Psalm cycle from Psalmi minor.txt
    psalmi_minor = load(os.path.join("Psalterium", "Psalmi", "Psalmi minor.txt"))

    def psalter(sec_name):
        lines = section(psalmi_minor, sec_name)
        days, cur = {}, None
        for line in lines:
            if "=" in line:
                label, ant = line.split("=", 1)
                cur = _PSALTER_DAYS.get(label.strip())
                if cur is not None:
                    days[cur] = {"antiphon": ant.strip(), "refs": []}
            elif line.strip() and cur is not None and not days[cur]["refs"]:
                # e.g. "23,18(2-'7b'),18(8-'15b'),[46]". The bracketed psalm only
                # replaces Lauds' displaced psalm on penitential ferias, so skip it;
                # half-verse marks ('7b') are approximated to whole verses.
                refs = [r.strip() for r in line.split(",")]
                refs = [re.sub(r"[a-z']", "", r) for r in refs if r and not r.startswith("[")]
                # Some translations drop the closing parenthesis ("41(7-12").
                days[cur]["refs"] = [r + ")" if "(" in r and not r.endswith(")") else r for r in refs]
        return days

    day_labels = {0: "Dominica", 1: "Feria II", 2: "Feria III", 3: "Feria IV",
                  4: "Feria V", 5: "Feria VI", 6: "Sabbato"}

    conn.execute(
        "DELETE FROM divine_office_psalms WHERE language=? AND office_type IN ('Prime','Terce','Sext','None')",
        (lang,),
    )
    conn.execute(
        "DELETE FROM divine_office WHERE language=? AND office_type IN ('Prime','Terce','Sext','None')",
        (lang,),
    )

    rows = 0
    for office_type, psalmi_sec, special_name, latin_title in _LITTLE_HOURS:
        cycle = psalter(psalmi_sec)
        for day in range(7):
            entry = cycle.get(day)
            if not entry:
                continue
            blocks = [
                {"antiphon": entry["antiphon"] if i == 0 else None,
                 "verses": _expand_psalm_ref(conn, ref, lang=lang)}
                for i, ref in enumerate(entry["refs"])
            ]
            conn.execute(
                "INSERT INTO divine_office_psalms (day, office_type, language, antiphon, psalms, psalm_text) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (day, office_type, lang, entry["antiphon"], ",".join(entry["refs"]),
                 json.dumps(blocks, ensure_ascii=False)),
            )

            kind = "Dominica" if day == 0 else "Feria"
            if office_type == "Prime":
                hymn = render(section(prima_special, "Hymnus Prima"))
                # specprima.pl: the 1960 rubrics always use the Sunday chapter at Prime.
                capitulum_text = render(section(prima_special, "Dominica"))
                capitulum = f"{capitulum_text}\n{deo_gratias}"
                responsory = render(section(prima_special, "Responsory"))
                versus = render(section(prima_special, "Versum"))
                oratio = "\n".join([
                    dominus_vobiscum,
                    prayer("Oremus"),
                    prayer("oratio_Domine"),
                    prayer("Per Dominum"),
                    dominus_vobiscum,
                    prayer("Benedicamus Domino"),
                ])
                supplemental = "\n".join([
                    prayer("Deus in adjutorium", 0, 2) + (" (iij)" if lang == "la" else " (thrice)"),
                    prayer("Gloria"),
                    prayer("Kyrie"),
                    prayer("Pater noster"),
                    prayer("respice"),
                    prayer("Gloria"),
                    prayer("Oremus"),
                    prayer("dirigere"),
                    amen,
                ])
                lectio = "\n".join([render(section(prima_special, "Per Annum")), prayer("Tu autem")])
                conclusio = "\n".join([
                    prayer("Adjutorium nostrum"),
                    prayer("Benedicite"),
                    prayer("benedictio Prima2"),
                    amen,
                ])
            else:
                hymn = render(section(minor_special, f"Hymnus {special_name}"))
                capitulum_text = render(section(minor_special, f"{kind} {special_name}"))
                capitulum = f"{capitulum_text}\n{deo_gratias}" if capitulum_text else None
                responsory = render(section(minor_special, f"Responsory breve {kind} {special_name}"))
                versus = render(section(minor_special, f"Versum {kind} {special_name}"))
                oratio = None
                supplemental = None
                lectio = None
                conclusio = conclusion

            conn.execute(
                """INSERT INTO divine_office
                   (file, file_type, language, title, office_type, invitatorium, hymn,
                    capitulum, responsory_1, versus, oratio, conclusio, supplemental, lectio_1)
                   VALUES (?, 'ferial', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (f"ferial/{day}", lang, f"{day_labels[day]} — {latin_title}", office_type,
                 opening, hymn, capitulum, responsory, versus, oratio, conclusio,
                 supplemental, lectio),
            )
            rows += 1
    print(f"  Little hours ({lang}): {rows} ferial offices (Prime, Terce, Sext, None).")

    # ── Seasonal overrides ──────────────────────────────────────────────────
    alleluia_1 = render(section(prayers, "Alleluia Simplex")).strip()   # ", allelúja."
    alleluia_2 = render(section(prayers, "Alleluia Duplex")).strip()    # "Allelúja, allelúja."
    has_alleluia = re.compile(r"allel[uú][ij]a[.!]?\s*$", re.IGNORECASE)

    def with_alleluia(line, double):
        if has_alleluia.search(line):
            return line
        body = line.rstrip().rstrip(".,;:")
        return f"{body}, {alleluia_2[0].lower()}{alleluia_2[1:]}" if double else f"{body}{alleluia_1}"

    def paschal_responsory(text):
        """horas.pl postprocess_short_resp: double alleluia on the responsory,
        and the response after its verse becomes "Allelúja, allelúja."."""
        out, after_verse = [], False
        for line in text.split("\n"):
            if line.startswith("V.") and line.strip() != gloria_v.strip():
                after_verse = True
            elif line.startswith("R.") and after_verse:
                line = f"R. {alleluia_2}"
                after_verse = False
            elif line.startswith("R"):
                line = with_alleluia(line, double=True)
            out.append(line)
        return "\n".join(out)

    def paschal_versicle(text):
        return "\n".join(with_alleluia(l, double=False) if l[:2] in ("V.", "R.") else l
                         for l in text.split("\n"))

    def antiphon_set(name):
        lines = [l for l in section(psalmi_minor, name) if l.strip()]
        return [l.split("=", 1)[1].strip() if re.match(r"^\d+\s*=", l) else l.strip() for l in lines]

    laus_opening = "\n".join([
        prayer("Deus in adjutorium"),
        render(section(prayers, "Alleluia")[1:2]),
    ])
    prime_responsory = render(section(prima_special, "Responsory"))
    prime_versus = render(section(prima_special, "Versum"))
    ant_index = {"Prime": 0, "Terce": 1, "Sext": 2, "None": 4}

    season_rows = 0
    for key, cfg in _LITTLE_HOUR_SEASONS.items():
        ants = antiphon_set(cfg["ant"]) if "ant" in cfg else []
        for office_type, _psalmi_sec, special_name, latin_title in _LITTLE_HOURS:
            row = {}
            if cfg.get("laus"):
                row["invitatorium"] = laus_opening
            i = ant_index[office_type]
            if i < len(ants) and ants[i]:
                row["matins_antiphon"] = ants[i]
            if office_type == "Prime":
                if "prima" in cfg:
                    row["lectio_1"] = "\n".join([render(section(prima_special, cfg["prima"])), prayer("Tu autem")])
                resp = prime_responsory
                if "resp" in cfg:
                    verse = render(section(prima_special, f"Responsory {cfg['resp']}"))
                    resp_lines = resp.split("\n")
                    resp_lines[2] = f"V. {verse}"
                    resp = "\n".join(resp_lines)
                if cfg.get("paschal"):
                    resp = paschal_responsory(resp)
                if resp != prime_responsory:
                    row["responsory_1"] = resp
                if cfg.get("paschal"):
                    row["versus"] = paschal_versicle(prime_versus)
            elif "minor" in cfg:
                cap = render(section(minor_special, f"{cfg['minor']} {special_name}"))
                if cap:
                    row["capitulum"] = f"{cap}\n{deo_gratias}"
                resp = render(section(minor_special, f"Responsory breve {cfg['minor']} {special_name}"))
                vers = render(section(minor_special, f"Versum {cfg['minor']} {special_name}"))
                if cfg.get("paschal"):
                    resp, vers = paschal_responsory(resp), paschal_versicle(vers)
                if resp:
                    row["responsory_1"] = resp
                if vers:
                    row["versus"] = vers
            if key == "Pent" and office_type == "Terce":
                row["hymn"] = render(section(minor_special, "Hymnus Pasc7 Tertia"))
            if not row:
                continue
            cols = list(row)
            conn.execute(
                f"""INSERT INTO divine_office (file, file_type, language, title, office_type, {", ".join(cols)})
                    VALUES (?, 'season', ?, ?, ?, {", ".join("?" for _ in cols)})""",
                (f"season/{key}", lang, f"{key} — {latin_title}", office_type, *row.values()),
            )
            season_rows += 1
    print(f"  Little hours ({lang}): {season_rows} seasonal override rows.")

    # ── Proper overrides (feasts and temporal days) ─────────────────────────
    # One sparse row per Sancti/Tempora office, under that office's own file, holding
    # only what the day's proper (or its commune) supplies. The app lays it over the
    # ferial + seasonal hour. Mirrors DivinumOfficium's psalmi_minor, capitulum_minor,
    # minor_reponsory and specprima for the 1960 rubrics.
    proper_rows = 0
    office_files = [r[0] for r in conn.execute(
        "SELECT DISTINCT file FROM divine_office WHERE language=? AND (file LIKE 'sancti/%' OR file LIKE 'tempora/%') "
        "ORDER BY file",
        (lang,),
    )]
    for db_file in office_files:
        kind, stem = db_file.split("/", 1)
        office = _DoOffice(f"{kind.capitalize()}/{stem}", lang_dir)
        if not office.exists():
            continue
        rank, rule, commune_rule = office.rank(), office.rule(), office.commune_rule()
        sunday_psalms_rule = (re.search(r"Psalmi\s*(minores)*\s*Dominica", rule + "\n" + commune_rule, re.I)
                              and not re.search(r"Psalmi\s*(minores)*\s*ex Psalterio", rule, re.I))
        is_sunday = kind == "tempora" and stem.endswith("-0")
        # 1960: Sunday psalms (and Lauds antiphons) at the little hours only from I class up,
        # except on Sundays, which keep them.
        first_class = rank >= 6 or is_sunday
        lauds_ants = [re.sub(r";;.*", "", l).strip() for l in office.get("Ant Laudes") if l.strip()]
        officium = office._own("Officium", office.rel) or []
        title = officium[0].strip() if officium and officium[0].strip() else ""
        if not title:
            # Otherwise the name in [Rank] ("In Conceptione…;;Duplex I classis;;6.01;;ex C11")
            for lang_office in (office, _DoOffice(office.rel, "Latin")):
                name = lang_office._field(office.rel, "Rank").split(";;")[0].strip()
                if name:
                    title = name
                    break
        title = title or stem

        for office_type, _psalmi_sec, special_name, latin_title in _LITTLE_HOURS:
            hora = latin_title  # Prima / Tertia / Sexta / Nona
            row = {}
            proper_ant = office.get(f"Ant {hora}")
            if proper_ant:
                row["matins_antiphon"] = re.sub(r";;.*", "", proper_ant[0]).strip()
            elif first_class and len(lauds_ants) >= 5:
                row["matins_antiphon"] = lauds_ants[ant_index[office_type]]
            if sunday_psalms_rule and first_class and "matins_antiphon" in row:
                row["psalm_day"] = 0

            if office_type == "Prime":
                lectio = render(office.get("Lectio Prima"))
                if lectio:
                    row["lectio_1"] = "\n".join([lectio, prayer("Tu autem")])
                verse = render(office.get("Versum Prima"))
                if not verse and kind == "sancti":
                    m = re.search(r"Doxology=(Nat|Epi|Pasch|Asc)", rule)
                    key = m.group(1) if m else None
                    mm, _, dd = stem[:5].partition("-")
                    if mm == "12" and dd.isdigit() and 8 < int(dd) < 16 and int(dd) != 12:
                        key = "Adv"   # specprima.pl: within the former Immaculate Conception octave
                    if key:
                        verse = render(section(prima_special, f"Responsory {key}"))
                if verse:
                    resp_lines = prime_responsory.split("\n")
                    resp_lines[2] = verse if verse.startswith("V.") else f"V. {verse}"
                    row["responsory_1"] = "\n".join(resp_lines)
            else:
                cap = render(office.get("Capitulum Laudes" if hora == "Tertia" else f"Capitulum {hora}"))
                if cap:
                    row["capitulum"] = f"{cap}\n{deo_gratias}"
                resp = render(office.get(f"Responsory Breve {hora}"))
                vers = render(office.get(f"Versum {hora}"))
                if resp:
                    row["responsory_1"] = resp
                if vers:
                    row["versus"] = vers

            # Rule directives (specials.pl / psalmi.pl). An empty string suppresses the part.
            if re.search(r"Minores sine Antiphona", rule, re.I):
                row["matins_antiphon"] = ""
            cv2 = re.search(r"Capitulum Versum 2(.*)$", rule, re.I | re.M)
            if cv2 and not re.search(r"ad Laudes tantum|ad Laudes et Vesperas", cv2.group(1), re.I):
                # A versicle (the Easter octave's "Hæc dies") stands in place of chapter,
                # short responsory and versicle.
                row["capitulum"] = render(office.get("Versum 2"))
                row["responsory_1"] = row["versus"] = ""
            omit = " ".join(re.findall(r"^Omit\b(.*)$", rule, re.I | re.M))
            if re.search(r"\bIncipit\b", omit):
                row["invitatorium"] = ""
            if re.search(r"\bHymnus\b", omit):
                row["hymn"] = ""
            if re.search(r"\bCapitulum\b", omit) and not (cv2 and "capitulum" in row and row["capitulum"]):
                row["capitulum"] = row["responsory_1"] = row["versus"] = ""
            if re.search(r"\bConclusio", omit):
                row["conclusio"] = ""
            if office_type == "Prime":
                if re.search(r"\bDe Offici", omit):
                    row["supplemental"] = ""
                if re.search(r"\bLectio\b", omit):
                    row["lectio_1"] = ""

            if not row:
                continue
            cols = list(row)
            conn.execute(
                f"""INSERT INTO divine_office (file, file_type, language, title, office_type, {", ".join(cols)})
                    VALUES (?, ?, ?, ?, ?, {", ".join("?" for _ in cols)})""",
                (db_file, kind, lang, f"{title} — {latin_title}", office_type, *row.values()),
            )
            proper_rows += 1
    print(f"  Little hours ({lang}): {proper_rows} proper override rows.")

    # ── Martyrology (read at Prime) ─────────────────────────────────────────
    mart_dir = os.path.join(horas_root, lang_dir, "Martyrologium1960" if lang == "la" else "Martyrologium")

    def mart_text(lines):
        out = []
        for line in lines:
            t = line.rstrip()
            if t.startswith("/:") and t.endswith(":/"):
                continue
            out.append("" if t == "_" else t)
        return "\n".join(out).strip()

    conn.execute("DELETE FROM martyrology WHERE language=?", (lang,))
    mart_rows = 0
    if os.path.isdir(mart_dir):
        for fn in sorted(os.listdir(mart_dir)):
            stem = fn[:-4]
            path = os.path.join(mart_dir, fn)
            if re.match(r"^\d\d-\d\d\.txt$", fn):
                with open(path, encoding="utf-8") as fh:
                    text = mart_text(fh.read().split("\n"))
                conn.execute("INSERT OR REPLACE INTO martyrology (day, language, text) VALUES (?, ?, ?)",
                             (stem, lang, text))
                mart_rows += 1
            elif fn == "Mobile.txt":
                mobile_rel = os.path.basename(mart_dir) + "/Mobile"
                for key, lines in _DoOffice.sections(lang_dir, mobile_rel).items():
                    text = mart_text(lines)
                    if text:
                        conn.execute("INSERT OR REPLACE INTO martyrology (day, language, text) VALUES (?, ?, ?)",
                                     (f"mobile/{key}", lang, text))
        conclusion = "\n".join([render(section(prayers, "Conclmart")), deo_gratias])
        conn.execute("INSERT OR REPLACE INTO martyrology (day, language, text) VALUES ('conclusion', ?, ?)",
                     (lang, conclusion))
    print(f"  Martyrology ({lang}): {mart_rows} days.")


def _zero_sqlite_version_stamp(db_path: str) -> None:
    """
    Zero out the "version-valid-for" and SQLITE_VERSION_NUMBER fields
    (file header bytes 92-99) that SQLite stamps with the version of the
    libsqlite3 that last wrote the file (e.g. on VACUUM).

    These bytes are advisory only (SQLite falls back to conservative
    behavior when they don't validate) but differ depending on which
    libsqlite3 build produced the file, which breaks F-Droid's
    reproducible-build comparison against the developer-supplied
    reference APK when the two machines have different SQLite versions.
    """
    with open(db_path, "r+b") as f:
        f.seek(92)
        f.write(b"\x00" * 8)


def main() -> None:
    os.makedirs(os.path.dirname(OUT_DB), exist_ok=True)

    if os.path.exists(OUT_DB):
        os.remove(OUT_DB)

    print(f"Building {OUT_DB} ...")
    conn = sqlite3.connect(OUT_DB)

    try:
        create_schema(conn)
        print("Schema created.")

        print("Compiling Bible (DRA)...")
        compile_dr_format(conn, "dra", lang="en")

        print("Compiling Bible (Latin Vulgate)...")
        compile_dr_format(conn, "vulgate", lang="la", book_full_names=_LA_BOOK_NAMES)

        print("Compiling Bible (Latin Vulgate — English Translation)...")
        compile_dr_format(conn, "vulgate-et", lang="en")

        print("Compiling Bible (World English Bible — Catholic Edition)...")
        compile_dr_format(conn, "web-c", lang="en")

        print("Compiling Bible (Bíblia Ave-Maria — Portuguese)...")
        compile_dr_format(conn, "ave-maria", lang="pt-BR", book_full_names=_PT_BOOK_NAMES)

        print("Compiling Bible (Bíblia dos Capuchinhos — European Portuguese)...")
        compile_dr_format(conn, "porcap", lang="pt-PT", book_full_names=_PORCAP_BOOK_NAMES)

        print("Compiling Bible (Crampon 1923 — French)...")
        compile_dr_format(conn, "crampon", lang="fr", book_full_names=_FR_BOOK_NAMES)

        print("Compiling Bible (Biblija RK K1998 — Lithuanian)...")
        compile_dr_format(conn, "rk1998", lang="lt", book_full_names=_LT_BOOK_NAMES)

        print("Compiling Bible (Biblia Platense — Spanish)...")
        compile_dr_format(conn, "platense", lang="es", book_full_names=_ES_BOOK_NAMES)

        print("Compiling Bible (Martini 1782 — Italian)...")
        compile_dr_format(conn, "martini", lang="it", book_full_names=_IT_BOOK_NAMES)

        print("Compiling Bible (思高圣经 — Chinese)...")
        compile_sg(conn)

        print("Compiling Catechism...")
        compile_catechism(conn)

        print("Compiling Prayers...")
        compile_prayers(conn, "en")
        compile_prayers(conn, "la")
        compile_prayers(conn, "pt-BR")
        compile_prayers(conn, "pt-PT")
        compile_prayers(conn, "fr")
        compile_prayers(conn, "lt")
        compile_prayers(conn, "es")
        compile_prayers(conn, "it")

        print("Compiling Novenas...")
        compile_novenas(conn, "en")
        compile_novenas(conn, "pt-BR")
        compile_novenas(conn, "pt-PT")
        compile_novenas(conn, "fr")
        compile_novenas(conn, "es")
        compile_novenas(conn, "it")

        print("Compiling Rosary...")
        compile_rosary(conn, "en")
        compile_rosary(conn, "la")
        compile_rosary(conn, "pt-BR")
        compile_rosary(conn, "pt-PT")
        compile_rosary(conn, "pt-PT", variant="fatima")
        compile_rosary(conn, "fr")
        compile_rosary(conn, "lt")
        compile_rosary(conn, "es")
        compile_rosary(conn, "it")

        print("Compiling Saints...")
        compile_saints(conn, "en")
        compile_saints(conn, "es")
        compile_saints(conn, "fr")
        compile_saints(conn, "lt")
        compile_saints(conn, "pt-BR")
        compile_saints(conn, "pt-PT")
        compile_saints(conn, "zh-CN")
        compile_saints(conn, "it")

        compile_baltimore_catechism(conn)
        compile_compendium_catechism(conn)
        compile_divine_office(conn)
        compile_divine_office(conn, lang="en")
        conn.commit()

        print("Optimizing FTS indexes...")
        conn.isolation_level = None
        conn.execute("INSERT INTO verses_fts(verses_fts) VALUES('optimize')")
        conn.execute("INSERT INTO prayers_fts(prayers_fts) VALUES('optimize')")
        conn.execute("VACUUM")

        size_kb = os.path.getsize(OUT_DB) // 1024
        print(f"\nDone. Output: {OUT_DB} ({size_kb} KB)")
    except Exception as e:
        conn.rollback()
        print(f"ERROR: {e}", file=sys.stderr)
        raise
    finally:
        conn.close()

    _zero_sqlite_version_stamp(OUT_DB)


if __name__ == "__main__":
    main()

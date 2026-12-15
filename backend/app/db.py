"""SQLite access: one schema/seed pass per process, then cheap per-request connections."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator

from app.core.config import db_path
from app.migrations_v4 import kanji_id, migrate_v4
from app.seed_data import KANJI_ITEMS, LESSON_CONTENT, SEED_LESSONS, SEED_TESTS, VOCABULARY_ITEMS, VOCABULARY_SEEDS

SCHEMA = """
CREATE TABLE IF NOT EXISTS lessons (
    id TEXT PRIMARY KEY,
    jlpt_level TEXT NOT NULL,
    lesson_number INTEGER NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('grammar', 'kanji')),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    estimated_duration INTEGER NOT NULL,
    content TEXT NOT NULL DEFAULT '{}',
    published INTEGER NOT NULL DEFAULT 1,
    UNIQUE(jlpt_level, category, lesson_number)
);
CREATE TABLE IF NOT EXISTS lesson_progress (
    user_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL REFERENCES lessons(id),
    status TEXT NOT NULL CHECK(status IN ('not_started', 'in_progress', 'completed')),
    last_position INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(user_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS vocabulary_lessons (
    id TEXT PRIMARY KEY,
    jlpt_level TEXT NOT NULL,
    lesson_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    estimated_duration INTEGER NOT NULL,
    published INTEGER NOT NULL DEFAULT 1,
    UNIQUE(jlpt_level, lesson_number)
);
CREATE TABLE IF NOT EXISTS vocabulary_items (
    id TEXT PRIMARY KEY,
    lesson_id TEXT NOT NULL REFERENCES vocabulary_lessons(id),
    japanese TEXT NOT NULL,
    hiragana TEXT NOT NULL,
    romaji TEXT,
    meaning TEXT NOT NULL,
    usage TEXT NOT NULL,
    example TEXT NOT NULL,
    example_reading TEXT NOT NULL,
    example_romaji TEXT,
    example_translation TEXT NOT NULL,
    published INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS vocabulary_progress (
    user_id TEXT NOT NULL,
    vocabulary_item_id TEXT NOT NULL REFERENCES vocabulary_items(id),
    learned INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(user_id, vocabulary_item_id)
);
CREATE TABLE IF NOT EXISTS vocabulary_lesson_progress (
    user_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL REFERENCES vocabulary_lessons(id),
    status TEXT NOT NULL CHECK(status IN ('not_started', 'in_progress', 'completed')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY(user_id, lesson_id)
);
-- Additive indexes (no data is changed) for the per-lesson lookups.
CREATE INDEX IF NOT EXISTS idx_vocabulary_items_lesson ON vocabulary_items(lesson_id);
CREATE INDEX IF NOT EXISTS idx_vocabulary_progress_item ON vocabulary_progress(vocabulary_item_id);
CREATE INDEX IF NOT EXISTS idx_lesson_progress_lesson ON lesson_progress(lesson_id);

-- Learner accounts (stage 1). Progress tables keep user_id as TEXT = str(users.id).
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    study_level TEXT NOT NULL DEFAULT '',
    token_version INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_settings (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    language TEXT NOT NULL DEFAULT 'uz' CHECK(language IN ('uz', 'ru', 'en', 'ja')),
    theme TEXT NOT NULL DEFAULT 'system' CHECK(theme IN ('light', 'dark', 'system')),
    notifications INTEGER NOT NULL DEFAULT 1,
    daily_word_goal INTEGER NOT NULL DEFAULT 10,
    daily_card_goal INTEGER NOT NULL DEFAULT 20,
    daily_minutes_goal INTEGER NOT NULL DEFAULT 15,
    timezone_offset_minutes INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_avatars (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    token TEXT NOT NULL UNIQUE,
    mime TEXT NOT NULL,
    data BLOB NOT NULL,
    updated_at TEXT NOT NULL
);
-- Learning events used for activity feeds, streaks and statistics.
CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    ref_id TEXT NOT NULL DEFAULT '',
    jlpt_level TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    seconds INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_activity_user_time ON activity_log(user_id, created_at);
CREATE TABLE IF NOT EXISTS tests (
    id TEXT PRIMARY KEY,
    jlpt_level TEXT NOT NULL,
    title TEXT NOT NULL,
    questions TEXT NOT NULL,
    published INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS test_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    test_id TEXT NOT NULL REFERENCES tests(id),
    jlpt_level TEXT NOT NULL,
    correct INTEGER NOT NULL,
    total INTEGER NOT NULL,
    seconds INTEGER NOT NULL DEFAULT 0,
    answers TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_test_attempts_user ON test_attempts(user_id, created_at);
"""

# Server-side sessions: a session can be revoked (logout, password change)
# even though the browser may still hold a copy of the cookie.
SESSIONS_SQL = """
CREATE TABLE IF NOT EXISTS user_sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_user_sessions_user ON user_sessions(user_id);
"""

# Stage 2: individual kanji, word/kanji pictures, flashcard sessions and review history.
FLASHCARDS_SQL = """
CREATE TABLE IF NOT EXISTS kanji_items (
    id TEXT PRIMARY KEY,
    lesson_id TEXT NOT NULL REFERENCES lessons(id),
    position INTEGER NOT NULL DEFAULT 0,
    character TEXT NOT NULL,
    meaning TEXT NOT NULL,
    onyomi TEXT NOT NULL DEFAULT '',
    kunyomi TEXT NOT NULL DEFAULT '',
    stroke_count INTEGER NOT NULL CHECK(stroke_count BETWEEN 1 AND 40),
    example_word TEXT NOT NULL DEFAULT '',
    example_reading TEXT NOT NULL DEFAULT '',
    example_translation TEXT NOT NULL DEFAULT '',
    example_sentence TEXT NOT NULL DEFAULT '',
    sentence_reading TEXT NOT NULL DEFAULT '',
    sentence_translation TEXT NOT NULL DEFAULT '',
    published INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_kanji_items_lesson ON kanji_items(lesson_id, position);

CREATE TABLE IF NOT EXISTS item_images (
    card_type TEXT NOT NULL CHECK(card_type IN ('vocabulary', 'kanji')),
    card_id TEXT NOT NULL,
    token TEXT NOT NULL UNIQUE,
    mime TEXT NOT NULL,
    data BLOB NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(card_type, card_id)
);

-- One study run through a deck. `queue` is the ordered list of card ids still to
-- show (head = current card); `learned` lists cards answered Easy in this run.
CREATE TABLE IF NOT EXISTS flashcard_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    deck_type TEXT NOT NULL CHECK(deck_type IN ('vocabulary', 'kanji')),
    deck_id TEXT NOT NULL,
    jlpt_level TEXT NOT NULL,
    total INTEGER NOT NULL,
    queue TEXT NOT NULL,
    learned TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL CHECK(status IN ('active', 'paused', 'completed')),
    easy INTEGER NOT NULL DEFAULT 0,
    hard INTEGER NOT NULL DEFAULT 0,
    again INTEGER NOT NULL DEFAULT 0,
    seconds INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT
);
-- at most one unfinished run per learner and deck
CREATE UNIQUE INDEX IF NOT EXISTS idx_flashcard_sessions_open
    ON flashcard_sessions(user_id, deck_type, deck_id) WHERE status != 'completed';

-- Long-term state of every card for every learner (used to order the next run).
CREATE TABLE IF NOT EXISTS card_progress (
    user_id TEXT NOT NULL,
    card_type TEXT NOT NULL CHECK(card_type IN ('vocabulary', 'kanji')),
    card_id TEXT NOT NULL,
    jlpt_level TEXT NOT NULL,
    reviews INTEGER NOT NULL DEFAULT 0,
    easy INTEGER NOT NULL DEFAULT 0,
    hard INTEGER NOT NULL DEFAULT 0,
    again INTEGER NOT NULL DEFAULT 0,
    last_rating TEXT,
    mastered INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at TEXT,
    PRIMARY KEY(user_id, card_type, card_id)
);

-- Every answer ever given (history).
CREATE TABLE IF NOT EXISTS flashcard_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    session_id INTEGER NOT NULL REFERENCES flashcard_sessions(id),
    card_type TEXT NOT NULL,
    card_id TEXT NOT NULL,
    jlpt_level TEXT NOT NULL,
    rating TEXT NOT NULL CHECK(rating IN ('easy', 'hard', 'again')),
    seconds INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_flashcard_reviews_user ON flashcard_reviews(user_id, created_at);
"""

KANA_FILE = Path(__file__).resolve().parent / "data" / "kana.json"

KANA_TABLE = """CREATE TABLE IF NOT EXISTS kana_items (
    id TEXT PRIMARY KEY,
    script TEXT NOT NULL CHECK(script IN ('hiragana', 'katakana')),
    row_name TEXT NOT NULL,
    position INTEGER NOT NULL,
    character TEXT NOT NULL,
    romaji TEXT NOT NULL,
    published INTEGER NOT NULL DEFAULT 1
)"""


def migrate_v5(database: sqlite3.Connection) -> None:
    """Kana cards (hiragana/katakana). SQLite cannot change a CHECK constraint in place, so the
    three tables that store the card type are rebuilt with 'kana' allowed; their rows are copied."""
    database.execute("""CREATE TABLE card_progress_v5 (
        user_id TEXT NOT NULL,
        card_type TEXT NOT NULL CHECK(card_type IN ('vocabulary', 'kanji', 'kana')),
        card_id TEXT NOT NULL,
        jlpt_level TEXT NOT NULL,
        reviews INTEGER NOT NULL DEFAULT 0,
        easy INTEGER NOT NULL DEFAULT 0,
        hard INTEGER NOT NULL DEFAULT 0,
        again INTEGER NOT NULL DEFAULT 0,
        last_rating TEXT,
        mastered INTEGER NOT NULL DEFAULT 0,
        last_reviewed_at TEXT,
        PRIMARY KEY(user_id, card_type, card_id))""")
    database.execute("INSERT INTO card_progress_v5 SELECT * FROM card_progress")
    database.execute("DROP TABLE card_progress")
    database.execute("ALTER TABLE card_progress_v5 RENAME TO card_progress")
    database.execute("""CREATE TABLE flashcard_sessions_v5 (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        deck_type TEXT NOT NULL CHECK(deck_type IN ('vocabulary', 'kanji', 'kana')),
        deck_id TEXT NOT NULL,
        jlpt_level TEXT NOT NULL,
        total INTEGER NOT NULL,
        queue TEXT NOT NULL,
        learned TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL CHECK(status IN ('active', 'paused', 'completed')),
        easy INTEGER NOT NULL DEFAULT 0,
        hard INTEGER NOT NULL DEFAULT 0,
        again INTEGER NOT NULL DEFAULT 0,
        seconds INTEGER NOT NULL DEFAULT 0,
        started_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        completed_at TEXT)""")
    database.execute("INSERT INTO flashcard_sessions_v5 SELECT * FROM flashcard_sessions")
    database.execute("DROP TABLE flashcard_sessions")
    database.execute("ALTER TABLE flashcard_sessions_v5 RENAME TO flashcard_sessions")
    database.execute("""CREATE UNIQUE INDEX IF NOT EXISTS idx_flashcard_sessions_open
        ON flashcard_sessions(user_id, deck_type, deck_id) WHERE status != 'completed'""")
    database.execute(KANA_TABLE)


# Ordered, append-only list. Each entry runs exactly once per database, inside a
# transaction, and is recorded in schema_migrations. Never edit an applied entry:
# add a new one instead.
MIGRATIONS: list[tuple[int, "str | Callable[[sqlite3.Connection], None]"]] = [
    (1, SCHEMA),          # baseline (all CREATE ... IF NOT EXISTS: safe on existing databases)
    (2, SESSIONS_SQL),
    (3, FLASHCARDS_SQL),
    (4, migrate_v4),      # textbooks + kanji by JLPT level (Python: rebuilds vocabulary_lessons)
    (5, migrate_v5),      # kana (hiragana/katakana) cards
]

_init_lock = threading.Lock()
_initialized_for: Path | None = None


def _open(path: Path) -> sqlite3.Connection:
    database = sqlite3.connect(path, timeout=10)
    database.row_factory = sqlite3.Row
    database.execute("PRAGMA foreign_keys = ON")
    database.execute("PRAGMA busy_timeout = 10000")
    return database


def migrate(database: sqlite3.Connection) -> list[int]:
    """Apply pending migrations; returns the versions applied now."""
    database.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    database.commit()
    done = {row[0] for row in database.execute("SELECT version FROM schema_migrations")}
    pending = [(version, step) for version, step in MIGRATIONS if version not in done]
    if not pending:
        return []
    applied = []
    # Table rebuilds need foreign keys off (this PRAGMA only works outside a transaction);
    # integrity is checked before they are switched back on.
    database.execute("PRAGMA foreign_keys = OFF")
    try:
        for version, step in pending:
            stamp = datetime.now(timezone.utc).isoformat()
            if callable(step):
                database.execute("BEGIN")
                try:
                    step(database)
                    database.execute("INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)", (version, stamp))
                    problems = database.execute("PRAGMA foreign_key_check").fetchall()
                    if problems:
                        raise RuntimeError(f"Migration {version} broke foreign keys: {problems[:5]}")
                    database.commit()
                except Exception:
                    database.rollback()
                    raise
            else:
                # executescript() runs the whole block, so BEGIN/COMMIT make it all-or-nothing.
                database.executescript(f"BEGIN;\n{step}\nINSERT INTO schema_migrations (version, applied_at) VALUES ({int(version)}, '{stamp}');\nCOMMIT;")
            applied.append(version)
    finally:
        database.execute("PRAGMA foreign_keys = ON")
    return applied


def init_db() -> None:
    """Create missing tables/indexes and insert missing seed rows.

    Runs once per process and database path (formerly it ran on every request).
    Only CREATE ... IF NOT EXISTS, INSERT OR IGNORE and filling of empty lesson
    content are performed, exactly as before: existing rows are never changed
    or removed.
    """
    global _initialized_for
    path = db_path()
    with _init_lock:
        if _initialized_for == path:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        database = _open(path)
        try:
            database.execute("PRAGMA journal_mode = WAL")  # readers do not block the writer
            migrate(database)
            seed_rows = [(*lesson, json.dumps(LESSON_CONTENT.get(lesson[0], {}), ensure_ascii=False)) for lesson in SEED_LESSONS]
            database.executemany(
                """INSERT OR IGNORE INTO lessons
                (id, jlpt_level, lesson_number, category, title, description, estimated_duration, content)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                seed_rows,
            )
            for lesson_id, content in LESSON_CONTENT.items():
                database.execute(
                    "UPDATE lessons SET content = ? WHERE id = ? AND (content = '{}' OR content IS NULL)",
                    (json.dumps(content, ensure_ascii=False), lesson_id),
                )
            database.executemany(
                """INSERT OR IGNORE INTO vocabulary_lessons
                (id, textbook_id, jlpt_level, lesson_number, title, description, estimated_duration)
                VALUES (?, 'topics-' || ?, ?, ?, ?, ?, ?)""",
                [(lesson_id, level, level, number, title, description, minutes)
                 for lesson_id, level, number, title, description, minutes in VOCABULARY_SEEDS],
            )
            seed_textbooks(database)
            seed_kanji(database)
            seed_kana(database)
            for lesson_id, items in VOCABULARY_ITEMS.items():
                database.executemany(
                    """INSERT OR IGNORE INTO vocabulary_items
                    (id, lesson_id, japanese, hiragana, romaji, meaning, usage, example,
                     example_reading, example_romaji, example_translation)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    [(item["id"], lesson_id, item["japanese"], item["hiragana"], item.get("romaji"), item["meaning"],
                      item["usage"], item["example"], item["example_reading"], item.get("example_romaji"),
                      item["example_translation"]) for item in items],
                )
            database.executemany(
                "INSERT OR IGNORE INTO tests (id, jlpt_level, title, questions) VALUES (?, ?, ?, ?)",
                [(test_id, level, title, json.dumps(questions, ensure_ascii=False)) for test_id, level, title, questions in SEED_TESTS],
            )
            database.commit()
        finally:
            database.close()
        _initialized_for = path


# Textbooks whose lessons the administrator fills in by hand (no word lists are shipped).
TEXTBOOKS = (
    ("mnn-1", "Minna no Nihongo I", "n5", 1, range(1, 26)),
    ("mnn-2", "Minna no Nihongo II", "n4", 2, range(26, 51)),
)


def seed_textbooks(database: sqlite3.Connection) -> None:
    for textbook_id, title, level, position, lessons in TEXTBOOKS:
        database.execute("INSERT OR IGNORE INTO textbooks (id, title, jlpt_level, kind, position) VALUES (?, ?, ?, 'textbook', ?)",
                         (textbook_id, title, level, position))
        database.executemany("""INSERT OR IGNORE INTO vocabulary_lessons
            (id, textbook_id, jlpt_level, lesson_number, title, description, estimated_duration)
            VALUES (?, ?, ?, ?, ?, '', 20)""",
            [(f"{textbook_id}-{number:02d}", textbook_id, level, number, f"Lesson {number}") for number in lessons])


KANJI_FILE = Path(__file__).resolve().parent / "data" / "kanji.json"


def seed_kana(database: sqlite3.Connection) -> None:
    """Load app/data/kana.json (hiragana and katakana charts). Re-read only when the file changes."""
    raw = KANA_FILE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    stored = database.execute("SELECT value FROM app_meta WHERE key = 'kana_data_sha256'").fetchone()
    if stored and stored[0] == digest:
        return
    items = json.loads(raw)["kana"]
    database.executemany("""INSERT OR IGNORE INTO kana_items (id, script, row_name, position, character, romaji)
        VALUES (?, ?, ?, ?, ?, ?)""", [(item["id"], item["script"], item["row"], item["position"], item["character"], item["romaji"])
                                      for item in items])
    database.execute("INSERT INTO app_meta (key, value) VALUES ('kana_data_sha256', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                     (digest,))


def seed_kanji(database: sqlite3.Connection) -> None:
    """Load app/data/kanji.json. Only adds missing kanji/examples and fills empty
    Uzbek translations; anything an administrator edited is never overwritten."""
    raw = KANJI_FILE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    stored = database.execute("SELECT value FROM app_meta WHERE key = 'kanji_data_sha256'").fetchone()
    if stored and stored[0] == digest:
        return
    items = json.loads(raw)["kanji"]
    level_position: dict[str, int] = {}
    for item in items:
        level_position[item["level"]] = level_position.get(item["level"], 0) + 1
        database.execute("""INSERT OR IGNORE INTO kanji (id, character, jlpt_level, position, stroke_count, onyomi, kunyomi,
            meaning_uz, meaning_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (item["id"], item["char"], item["level"], level_position[item["level"]], item["strokes"], item["onyomi"],
             item["kunyomi"], item["meaning_uz"], item["meaning_en"]))
        if item["meaning_uz"]:
            database.execute("UPDATE kanji SET meaning_uz = ? WHERE id = ? AND meaning_uz IS NULL AND uz_verified = 0",
                             (item["meaning_uz"], item["id"]))
        for position, example in enumerate(item["examples"], start=1):
            database.execute("""INSERT OR IGNORE INTO kanji_examples (kanji_id, position, word, reading, meaning_uz, meaning_en)
                VALUES (?, ?, ?, ?, ?, ?)""", (item["id"], position, example["word"], example["reading"], example["uz"], example["en"]))
            if example["uz"]:
                database.execute("""UPDATE kanji_examples SET meaning_uz = ? WHERE kanji_id = ? AND position = ? AND meaning_uz IS NULL""",
                                 (example["uz"], item["id"], position))
    # meanings written by hand for the first kanji lessons fill remaining gaps (N3-N1 characters)
    for lesson in KANJI_ITEMS.values():
        for character, meaning, *_ in lesson:
            database.execute("UPDATE kanji SET meaning_uz = ? WHERE id = ? AND meaning_uz IS NULL", (meaning, kanji_id(character)))
    database.execute("INSERT INTO app_meta (key, value) VALUES ('kanji_data_sha256', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                     (digest,))


def connection() -> sqlite3.Connection:
    """Open a connection; the caller must close it. Prefer `with db() as database`."""
    init_db()
    return _open(db_path())


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    database = connection()
    try:
        yield database
    except Exception:
        database.rollback()
        raise
    finally:
        database.close()

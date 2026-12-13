"""SQLite access: one schema/seed pass per process, then cheap per-request connections."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.core.config import db_path
from app.seed_data import LESSON_CONTENT, SEED_LESSONS, SEED_TESTS, VOCABULARY_ITEMS, VOCABULARY_SEEDS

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

_init_lock = threading.Lock()
_initialized_for: Path | None = None


def _open(path: Path) -> sqlite3.Connection:
    database = sqlite3.connect(path, timeout=10)
    database.row_factory = sqlite3.Row
    database.execute("PRAGMA foreign_keys = ON")
    return database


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
            database.executescript(SCHEMA)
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
                (id, jlpt_level, lesson_number, title, description, estimated_duration)
                VALUES (?, ?, ?, ?, ?, ?)""",
                VOCABULARY_SEEDS,
            )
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

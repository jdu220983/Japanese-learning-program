"""Migration 4: textbooks for vocabulary, kanji organised by JLPT level.

* vocabulary_lessons is rebuilt (SQLite cannot drop a UNIQUE constraint in
  place): lessons now belong to a textbook and are unique per textbook, so
  "Minna no Nihongo, lesson 1" and the existing topic lesson 1 can coexist.
  Every existing row is copied unchanged and attached to a "Mavzular"
  (topics) textbook of its own level. Words and learner progress keep pointing
  to the same lesson ids.
* New tables `kanji` (one row per character, linked to a JLPT level) and
  `kanji_examples`. Card progress, review history and pictures of the old
  per-lesson kanji cards are moved to the new card of the same character.
"""
from __future__ import annotations

import sqlite3

LEVELS = ("n5", "n4", "n3", "n2", "n1")
LEVEL_NAMES = {"n5": "N5", "n4": "N4", "n3": "N3", "n2": "N2", "n1": "N1"}


def kanji_id(character: str) -> str:
    return f"kanji-{ord(character):x}"


SCHEMA_V4 = """
CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS textbooks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    jlpt_level TEXT NOT NULL CHECK(jlpt_level IN ('n5', 'n4', 'n3', 'n2', 'n1')),
    kind TEXT NOT NULL DEFAULT 'textbook' CHECK(kind IN ('textbook', 'topics')),
    position INTEGER NOT NULL DEFAULT 0,
    published INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE vocabulary_lessons_v4 (
    id TEXT PRIMARY KEY,
    textbook_id TEXT NOT NULL REFERENCES textbooks(id),
    jlpt_level TEXT NOT NULL,
    lesson_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    estimated_duration INTEGER NOT NULL DEFAULT 20,
    published INTEGER NOT NULL DEFAULT 1,
    complete INTEGER NOT NULL DEFAULT 0,   -- set by an administrator when every word of the lesson is entered
    expected_count INTEGER,                 -- optional: number of words the lesson should have
    UNIQUE(textbook_id, lesson_number)
);

CREATE TABLE IF NOT EXISTS kanji (
    id TEXT PRIMARY KEY,
    character TEXT NOT NULL UNIQUE,
    jlpt_level TEXT NOT NULL CHECK(jlpt_level IN ('n5', 'n4', 'n3', 'n2', 'n1')),
    position INTEGER NOT NULL DEFAULT 0,
    stroke_count INTEGER NOT NULL CHECK(stroke_count BETWEEN 1 AND 40),
    onyomi TEXT NOT NULL DEFAULT '',
    kunyomi TEXT NOT NULL DEFAULT '',
    meaning_uz TEXT,
    meaning_en TEXT NOT NULL DEFAULT '',
    uz_verified INTEGER NOT NULL DEFAULT 0,
    published INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_kanji_level ON kanji(jlpt_level, position);

CREATE TABLE IF NOT EXISTS kanji_examples (
    kanji_id TEXT NOT NULL REFERENCES kanji(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    word TEXT NOT NULL,
    reading TEXT NOT NULL,
    meaning_uz TEXT,
    meaning_en TEXT NOT NULL DEFAULT '',
    PRIMARY KEY(kanji_id, position)
);
"""


def migrate_v4(database: sqlite3.Connection) -> None:
    for statement in [s for s in SCHEMA_V4.split(";\n") if s.strip()]:
        database.execute(statement)

    # 1. a "Mavzular" (topics) textbook per level for the existing lessons
    for position, level in enumerate(LEVELS):
        database.execute("""INSERT OR IGNORE INTO textbooks (id, title, jlpt_level, kind, position)
            VALUES (?, 'Mavzular', ?, 'topics', ?)""", (f"topics-{level}", level, 100 + position))

    # 2. rebuild vocabulary_lessons, copying every row
    database.execute("""INSERT INTO vocabulary_lessons_v4
        (id, textbook_id, jlpt_level, lesson_number, title, description, estimated_duration, published, complete, expected_count)
        SELECT id, 'topics-' || jlpt_level, jlpt_level, lesson_number, title, description, estimated_duration, published, 0, NULL
        FROM vocabulary_lessons""")
    database.execute("DROP TABLE vocabulary_lessons")
    database.execute("ALTER TABLE vocabulary_lessons_v4 RENAME TO vocabulary_lessons")
    database.execute("CREATE INDEX IF NOT EXISTS idx_vocabulary_lessons_textbook ON vocabulary_lessons(textbook_id, lesson_number)")

    # 3. move progress of the old per-lesson kanji cards to the per-character cards
    old_to_new = {row[0]: kanji_id(row[1]) for row in database.execute("SELECT id, character FROM kanji_items")}
    if old_to_new:
        rows = database.execute("SELECT * FROM card_progress WHERE card_type = 'kanji'").fetchall()
        columns = [d[0] for d in database.execute("SELECT * FROM card_progress LIMIT 0").description]
        for row in rows:
            record = dict(zip(columns, row))
            new_id = old_to_new.get(record["card_id"])
            if not new_id:
                continue
            existing = database.execute("SELECT * FROM card_progress WHERE user_id = ? AND card_type = 'kanji' AND card_id = ?",
                                        (record["user_id"], new_id)).fetchone()
            if existing is None:
                database.execute("UPDATE card_progress SET card_id = ? WHERE user_id = ? AND card_type = 'kanji' AND card_id = ?",
                                 (new_id, record["user_id"], record["card_id"]))
            else:  # the same character was in two old lessons (e.g. 木): merge the counters
                target = dict(zip(columns, existing))
                newer = record if (record["last_reviewed_at"] or "") > (target["last_reviewed_at"] or "") else target
                database.execute("""UPDATE card_progress SET reviews = ?, easy = ?, hard = ?, again = ?, last_rating = ?,
                    mastered = ?, last_reviewed_at = ? WHERE user_id = ? AND card_type = 'kanji' AND card_id = ?""",
                    (target["reviews"] + record["reviews"], target["easy"] + record["easy"], target["hard"] + record["hard"],
                     target["again"] + record["again"], newer["last_rating"], newer["mastered"], newer["last_reviewed_at"],
                     record["user_id"], new_id))
                database.execute("DELETE FROM card_progress WHERE user_id = ? AND card_type = 'kanji' AND card_id = ?",
                                 (record["user_id"], record["card_id"]))
        for old, new in old_to_new.items():
            database.execute("UPDATE flashcard_reviews SET card_id = ? WHERE card_type = 'kanji' AND card_id = ?", (new, old))
            database.execute("UPDATE OR IGNORE item_images SET card_id = ? WHERE card_type = 'kanji' AND card_id = ?", (new, old))
        database.execute("UPDATE kanji_items SET published = 0")  # kept for history, no longer shown

    # 4. unfinished runs of the old per-lesson kanji decks are closed (decks are per level now)
    database.execute("""UPDATE flashcard_sessions SET status = 'completed'
        WHERE deck_type = 'kanji' AND status != 'completed' AND deck_id NOT IN ('n5', 'n4', 'n3', 'n2', 'n1')""")

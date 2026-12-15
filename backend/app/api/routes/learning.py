from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.activity import log_event
from app.core.security import require_admin
from app.core.levels import in_levels, require_level, visible_levels
from app.core.sessions import current_user_id
from app.db import connection, db  # noqa: F401  (connection is re-exported for older imports)

router = APIRouter(prefix="/api/v1", tags=["learning"])

JlptLevel = Literal["n5", "n4", "n3", "n2", "n1"]
Status = Literal["not_started", "in_progress", "completed"]
LEVELS = ("n5", "n4", "n3", "n2", "n1")


class LessonCreate(BaseModel):
    id: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    jlpt_level: JlptLevel
    lesson_number: int = Field(ge=1, le=10_000)
    category: Literal["grammar", "kanji"]
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=500)
    estimated_duration: int = Field(ge=1, le=300)
    content: dict = Field(default_factory=dict)


class ProgressUpdate(BaseModel):
    status: Status
    last_position: int = Field(default=0, ge=0, le=1_000_000)


class VocabularyItemCreate(BaseModel):
    id: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    japanese: str = Field(min_length=1, max_length=200)
    hiragana: str = Field(min_length=1, max_length=200)
    romaji: str | None = Field(default=None, max_length=200)
    meaning: str = Field(min_length=1, max_length=500)
    usage: str = Field(default="", max_length=1000)
    example: str = Field(min_length=1, max_length=500)
    example_reading: str = Field(min_length=1, max_length=500)
    example_romaji: str | None = Field(default=None, max_length=500)
    example_translation: str = Field(min_length=1, max_length=500)


class VocabularyLessonCreate(BaseModel):
    id: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    jlpt_level: JlptLevel
    textbook_id: str | None = Field(default=None, max_length=40)  # default: the "Mavzular" textbook of the level
    lesson_number: int = Field(ge=1, le=10_000)
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=500)
    estimated_duration: int = Field(ge=1, le=300)
    items: list[VocabularyItemCreate] = Field(default_factory=list, max_length=500)


class VocabularyLessonProgress(BaseModel):
    status: Status


class VocabularyItemProgress(BaseModel):
    learned: bool


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def percentage(completed: int, total: int) -> int:
    return round(completed / total * 100) if total else 0


def metric(total: int, completed: int) -> dict:
    return {"total": total, "completed": completed, "percentage": percentage(completed, total)}


def as_lesson(row: sqlite3.Row) -> dict:
    lesson = dict(row) | {"published": bool(row["published"])}
    try:
        lesson["content"] = json.loads(lesson["content"] or "{}")
    except (json.JSONDecodeError, TypeError):
        lesson["content"] = {}
    return lesson


def escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("/lessons")
def get_lessons(
    level: str | None = Query(default=None, max_length=10),
    category: str | None = Query(default=None, max_length=20),
    search: str | None = Query(default=None, max_length=100),
    user_id: str = Depends(current_user_id),
):
    with db() as database:
        shown = visible_levels(database, user_id)
    require_level(shown, level)
    clauses = ["l.published = 1"]
    values: list[str] = [user_id]
    clause, params = in_levels("l.jlpt_level", [level.lower()] if level else shown)
    clauses.append(clause)
    values.extend(params)
    if category in {"grammar", "kanji"}:
        clauses.append("l.category = ?")
        values.append(category)
    if search:
        pattern = f"%{escape_like(search)}%"
        clauses.append("(l.title LIKE ? ESCAPE '\\' OR l.description LIKE ? ESCAPE '\\')")
        values.extend([pattern, pattern])
    with db() as database:
        rows = database.execute(
            f"""SELECT l.*, COALESCE(p.status, 'not_started') AS status,
            COALESCE(p.last_position, 0) AS last_position
            FROM lessons l LEFT JOIN lesson_progress p
            ON p.lesson_id = l.id AND p.user_id = ?
            WHERE {' AND '.join(clauses)}
            ORDER BY l.jlpt_level, l.category, l.lesson_number""",
            values,
        ).fetchall()
    return [as_lesson(row) for row in rows]


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: str, user_id: str = Depends(current_user_id)):
    with db() as database:
        row = database.execute(
            """SELECT l.*, COALESCE(p.status, 'not_started') AS status,
            COALESCE(p.last_position, 0) AS last_position
            FROM lessons l LEFT JOIN lesson_progress p
            ON p.lesson_id = l.id AND p.user_id = ? WHERE l.id = ? AND l.published = 1""",
            (user_id, lesson_id),
        ).fetchone()
        shown = visible_levels(database, user_id)
    if row is None or row["jlpt_level"] not in shown:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return as_lesson(row)


@router.post("/lessons", status_code=201, dependencies=[Depends(require_admin)])
def create_lesson(lesson: LessonCreate):
    with db() as database:
        try:
            database.execute(
                """INSERT INTO lessons
                (id, jlpt_level, lesson_number, category, title, description, estimated_duration, content)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (lesson.id, lesson.jlpt_level, lesson.lesson_number, lesson.category,
                 lesson.title, lesson.description, lesson.estimated_duration,
                 json.dumps(lesson.content, ensure_ascii=False)),
            )
            database.commit()
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="Lesson ID or sequence already exists") from error
    return lesson.model_dump() | {"published": True, "status": "not_started", "last_position": 0}


@router.patch("/lessons/{lesson_id}/progress")
def update_progress(lesson_id: str, progress: ProgressUpdate, user_id: str = Depends(current_user_id)):
    now = now_iso()
    with db() as database:
        lesson = database.execute("SELECT * FROM lessons WHERE id = ? AND published = 1", (lesson_id,)).fetchone()
        if lesson is None or lesson["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Lesson not found")
        previous = database.execute("SELECT status FROM lesson_progress WHERE user_id = ? AND lesson_id = ?",
                                    (user_id, lesson_id)).fetchone()
        if progress.status == "completed" and (previous is None or previous["status"] != "completed"):
            log_event(database, user_id, "lesson_completed", ref_id=lesson_id, jlpt_level=lesson["jlpt_level"],
                      category=lesson["category"], title=lesson["title"])
        database.execute(
            """INSERT INTO lesson_progress(user_id, lesson_id, status, last_position, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, lesson_id) DO UPDATE SET status=excluded.status,
            last_position=excluded.last_position, updated_at=excluded.updated_at""",
            (user_id, lesson_id, progress.status, progress.last_position, now),
        )
        database.commit()
    return {"lesson_id": lesson_id, **progress.model_dump(), "updated_at": now}


def vocabulary_lesson(row: sqlite3.Row, total_items: int, learned_items: int) -> dict:
    lesson = {key: row[key] for key in row.keys() if key not in {"total_items", "learned_items"}}
    lesson["published"] = bool(row["published"])
    lesson["total_items"] = total_items
    lesson["learned_items"] = learned_items
    return lesson


@router.get("/vocabulary")
def get_vocabulary(
    level: str | None = Query(default=None, max_length=10),
    search: str | None = Query(default=None, max_length=100),
    status: str | None = Query(default=None, max_length=20),
    user_id: str = Depends(current_user_id),
):
    # Item counts are computed in the same query (previously 2 extra queries per lesson).
    values: list[str] = [user_id, user_id]
    clauses = ["l.published = 1"]
    with db() as database:
        shown = visible_levels(database, user_id)
    require_level(shown, level)
    clause, params = in_levels("l.jlpt_level", [level.lower()] if level else shown)
    clauses.append(clause)
    values.extend(params)
    if status in {"not_started", "in_progress", "completed"}:
        clauses.append("COALESCE(p.status, 'not_started') = ?")
        values.append(status)
    if search:
        pattern = f"%{escape_like(search)}%"
        clauses.append("""(l.title LIKE ? ESCAPE '\\' OR EXISTS (SELECT 1 FROM vocabulary_items si
            WHERE si.lesson_id = l.id AND si.published = 1 AND (si.japanese LIKE ? ESCAPE '\\'
            OR si.hiragana LIKE ? ESCAPE '\\' OR COALESCE(si.romaji, '') LIKE ? ESCAPE '\\'
            OR si.meaning LIKE ? ESCAPE '\\')))""")
        values.extend([pattern] * 5)
    with db() as database:
        rows = database.execute(
            f"""SELECT l.*, COALESCE(p.status, 'not_started') AS status,
            (SELECT COUNT(*) FROM vocabulary_items i WHERE i.lesson_id = l.id AND i.published = 1) AS total_items,
            (SELECT COUNT(*) FROM vocabulary_progress vp JOIN vocabulary_items i ON i.id = vp.vocabulary_item_id
             WHERE vp.user_id = ? AND vp.learned = 1 AND i.lesson_id = l.id AND i.published = 1) AS learned_items
            FROM vocabulary_lessons l LEFT JOIN vocabulary_lesson_progress p
            ON p.lesson_id = l.id AND p.user_id = ? WHERE {' AND '.join(clauses)}
            ORDER BY l.jlpt_level, l.lesson_number""",
            values,
        ).fetchall()
    return [vocabulary_lesson(row, row["total_items"], row["learned_items"]) for row in rows]


@router.get("/vocabulary/{lesson_id}")
def get_vocabulary_lesson(lesson_id: str, user_id: str = Depends(current_user_id)):
    with db() as database:
        lesson = database.execute("""SELECT l.*, COALESCE(p.status, 'not_started') AS status
            FROM vocabulary_lessons l LEFT JOIN vocabulary_lesson_progress p
            ON p.lesson_id = l.id AND p.user_id = ? WHERE l.id = ? AND l.published = 1""", (user_id, lesson_id)).fetchone()
        if lesson is None or lesson["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Vocabulary lesson not found")
        items = database.execute("""SELECT i.*, COALESCE(p.learned, 0) AS learned
            FROM vocabulary_items i LEFT JOIN vocabulary_progress p
            ON p.vocabulary_item_id = i.id AND p.user_id = ?
            WHERE i.lesson_id = ? AND i.published = 1 ORDER BY i.id""", (user_id, lesson_id)).fetchall()
    result = vocabulary_lesson(lesson, len(items), sum(int(item["learned"]) for item in items))
    result["items"] = [dict(item) | {"learned": bool(item["learned"])} for item in items]
    return result


@router.post("/vocabulary", status_code=201, dependencies=[Depends(require_admin)])
def create_vocabulary_lesson(lesson: VocabularyLessonCreate):
    with db() as database:
        try:
            database.execute("""INSERT INTO vocabulary_lessons
                (id, textbook_id, jlpt_level, lesson_number, title, description, estimated_duration)
                VALUES (?, ?, ?, ?, ?, ?, ?)""", (lesson.id, lesson.textbook_id or f"topics-{lesson.jlpt_level}", lesson.jlpt_level,
                                                   lesson.lesson_number, lesson.title, lesson.description, lesson.estimated_duration))
            database.executemany("""INSERT INTO vocabulary_items
                (id, lesson_id, japanese, hiragana, romaji, meaning, usage, example, example_reading, example_romaji, example_translation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [(item.id, lesson.id, item.japanese, item.hiragana, item.romaji, item.meaning, item.usage,
                  item.example, item.example_reading, item.example_romaji, item.example_translation)
                 for item in lesson.items])
            database.commit()
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="Vocabulary lesson or item ID already exists") from error
    return {"id": lesson.id, "published": True, "status": "not_started", "total_items": len(lesson.items)}


@router.patch("/vocabulary/{lesson_id}/progress")
def update_vocabulary_lesson_progress(lesson_id: str, progress: VocabularyLessonProgress,
                                      user_id: str = Depends(current_user_id)):
    now = now_iso()
    with db() as database:
        lesson = database.execute("SELECT * FROM vocabulary_lessons WHERE id = ? AND published = 1", (lesson_id,)).fetchone()
        if lesson is None or lesson["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Vocabulary lesson not found")
        previous = database.execute("SELECT status FROM vocabulary_lesson_progress WHERE user_id = ? AND lesson_id = ?",
                                    (user_id, lesson_id)).fetchone()
        if progress.status == "completed" and (previous is None or previous["status"] != "completed"):
            log_event(database, user_id, "vocabulary_lesson_completed", ref_id=lesson_id, jlpt_level=lesson["jlpt_level"],
                      category="vocabulary", title=lesson["title"])
        database.execute("""INSERT INTO vocabulary_lesson_progress(user_id, lesson_id, status, updated_at)
            VALUES (?, ?, ?, ?) ON CONFLICT(user_id, lesson_id) DO UPDATE SET status=excluded.status,
            updated_at=excluded.updated_at""", (user_id, lesson_id, progress.status, now))
        database.commit()
    return {"lesson_id": lesson_id, **progress.model_dump(), "updated_at": now}


@router.patch("/vocabulary/items/{item_id}/progress")
def update_vocabulary_item_progress(item_id: str, progress: VocabularyItemProgress,
                                    user_id: str = Depends(current_user_id)):
    now = now_iso()
    with db() as database:
        item = database.execute("""SELECT i.japanese, l.jlpt_level FROM vocabulary_items i
            JOIN vocabulary_lessons l ON l.id = i.lesson_id WHERE i.id = ? AND i.published = 1""", (item_id,)).fetchone()
        if item is None or item["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Vocabulary item not found")
        previous = database.execute("SELECT learned FROM vocabulary_progress WHERE user_id = ? AND vocabulary_item_id = ?",
                                    (user_id, item_id)).fetchone()
        if progress.learned and (previous is None or not previous["learned"]):
            log_event(database, user_id, "word_learned", ref_id=item_id, jlpt_level=item["jlpt_level"],
                      category="vocabulary", title=item["japanese"])
        database.execute("""INSERT INTO vocabulary_progress(user_id, vocabulary_item_id, learned, updated_at)
            VALUES (?, ?, ?, ?) ON CONFLICT(user_id, vocabulary_item_id) DO UPDATE SET learned=excluded.learned,
            updated_at=excluded.updated_at""", (user_id, item_id, int(progress.learned), now))
        database.commit()
    return {"item_id": item_id, **progress.model_dump(), "updated_at": now}


HAS_WORDS = "EXISTS (SELECT 1 FROM vocabulary_items wi WHERE wi.lesson_id = l.id AND wi.published = 1)"


def answers_summary(attempts) -> dict:
    """Real answer statistics from submitted tests (null answers count as skipped)."""
    correct = sum(row["correct"] for row in attempts)
    attempted = sum(row["total"] for row in attempts)
    skipped = sum(json.loads(row["answers"]).count(None) for row in attempts)
    return {"available": bool(attempts), "correct": correct, "incorrect": attempted - correct - skipped, "skipped": skipped,
            "attempted": attempted, "accuracy": round(correct / attempted * 100) if attempted else None}


@router.get("/progress")
def get_progress(user_id: str = Depends(current_user_id)):
    # Grouped queries replace ~35 separate COUNT queries; the response shape is unchanged.
    with db() as database:
        shown = visible_levels(database, user_id)
        level_sql, level_params = in_levels("l.jlpt_level", shown)
        lesson_totals = database.execute(
            "SELECT jlpt_level, category, COUNT(*) AS n FROM lessons WHERE published = 1 GROUP BY jlpt_level, category").fetchall()
        lesson_done = database.execute(
            """SELECT l.jlpt_level, l.category, COUNT(*) AS n FROM lesson_progress p JOIN lessons l ON l.id = p.lesson_id
            WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1 GROUP BY l.jlpt_level, l.category""",
            (user_id,)).fetchall()
        vocab_totals = database.execute(
            # lessons without any word (e.g. textbook lessons not filled in yet) are not part of the learning load
            "SELECT jlpt_level, COUNT(*) AS n FROM vocabulary_lessons l WHERE published = 1 AND " + HAS_WORDS + " GROUP BY jlpt_level").fetchall()
        vocab_done = database.execute(
            """SELECT l.jlpt_level, COUNT(*) AS n FROM vocabulary_lesson_progress p JOIN vocabulary_lessons l ON l.id = p.lesson_id
            WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1 AND """ + HAS_WORDS + """ GROUP BY l.jlpt_level""",
            (user_id,)).fetchall()
        learned_words = database.execute(f"""SELECT COUNT(*) FROM vocabulary_progress p JOIN vocabulary_items i ON i.id = p.vocabulary_item_id
            JOIN vocabulary_lessons l ON l.id = i.lesson_id
            WHERE p.user_id = ? AND p.learned = 1 AND i.published = 1 AND {level_sql}""", (user_id, *level_params)).fetchone()[0]
        total_words = database.execute(f"""SELECT COUNT(*) FROM vocabulary_items i JOIN vocabulary_lessons l ON l.id = i.lesson_id
            WHERE i.published = 1 AND {level_sql}""", level_params).fetchone()[0]
        activity = database.execute(f"""SELECT title, category, jlpt_level, status, updated_at FROM (
            SELECT l.title, l.category, l.jlpt_level, p.status, p.updated_at FROM lesson_progress p JOIN lessons l ON l.id = p.lesson_id WHERE p.user_id = ?
            UNION ALL
            SELECT l.title, 'vocabulary' AS category, l.jlpt_level, p.status, p.updated_at FROM vocabulary_lesson_progress p JOIN vocabulary_lessons l ON l.id = p.lesson_id WHERE p.user_id = ?
        ) WHERE jlpt_level IN ({','.join('?' * len(shown))}) ORDER BY updated_at DESC LIMIT 8""", (user_id, user_id, *shown)).fetchall()
        attempts = database.execute("SELECT correct, total, answers FROM test_attempts WHERE user_id = ? AND test_id IN (SELECT id FROM tests WHERE published = 1)", (user_id,)).fetchall()
        sessions = database.execute(
            "SELECT seconds FROM activity_log WHERE user_id = ? AND seconds > 0", (user_id,)).fetchall()

    totals = {(row["jlpt_level"], row["category"]): row["n"] for row in lesson_totals}
    done = {(row["jlpt_level"], row["category"]): row["n"] for row in lesson_done}
    for row in vocab_totals:
        totals[(row["jlpt_level"], "vocabulary")] = row["n"]
    for row in vocab_done:
        done[(row["jlpt_level"], "vocabulary")] = row["n"]
    # locked levels do not count towards the learner's totals
    totals = {key: value for key, value in totals.items() if key[0] in shown}
    done = {key: value for key, value in done.items() if key[0] in shown}

    categories = {
        category: metric(sum(n for (_, c), n in totals.items() if c == category),
                         sum(n for (_, c), n in done.items() if c == category))
        for category in ("grammar", "kanji", "vocabulary")
    }
    levels = [
        {"level": level, **{category: metric(totals.get((level, category), 0), done.get((level, category), 0))
                            for category in ("grammar", "kanji", "vocabulary")}}
        for level in shown
    ]
    total_lessons = sum(item["total"] for item in categories.values())
    completed_lessons = sum(item["completed"] for item in categories.values())
    return {
        "overall": metric(total_lessons, completed_lessons),
        "categories": categories,
        "levels": levels,
        "vocabulary": {"learned": learned_words, "total": total_words},
        "answers": answers_summary(attempts),
        "study_time": {"available": bool(sessions), "seconds": sum(row["seconds"] for row in sessions),
                       "average_session_seconds": round(sum(row["seconds"] for row in sessions) / len(sessions)) if sessions else None},
        "difficulty": {"available": False, "easy": 0, "medium": 0, "hard": 0},
        "activity": [dict(item) for item in activity],
    }

from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.api.routes.learning import as_lesson
from app.core.security import authenticate_admin, require_admin, revoke_admin_token
from app.db import db

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


class AdminLogin(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class LessonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, min_length=2, max_length=500)
    published: bool | None = None
    lesson_number: int | None = Field(default=None, ge=1, le=10_000)
    estimated_duration: int | None = Field(default=None, ge=1, le=300)


class LessonCreate(BaseModel):
    id: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    jlpt_level: Literal["n5", "n4", "n3", "n2", "n1"]
    category: Literal["grammar", "kanji"]
    lesson_number: int = Field(ge=1, le=10_000)
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=500)
    # Was missing: the column is NOT NULL, so every admin "create lesson" failed with 409.
    estimated_duration: int = Field(default=20, ge=1, le=300)
    content: dict = Field(default_factory=dict)


# Column names that PATCH may set; the SQL is built only from this fixed list.
UPDATABLE_COLUMNS = ("title", "description", "published", "lesson_number", "estimated_duration")


@router.post("/login")
def admin_login(credentials: AdminLogin, request: Request):
    return authenticate_admin(credentials.username, credentials.password, request)


@router.post("/logout", status_code=204)
def admin_logout(payload: dict = Depends(require_admin)):
    # The token stops working on the server at once, not only in this browser tab.
    revoke_admin_token(payload)
    return Response(status_code=204)


@router.get("/summary", dependencies=[Depends(require_admin)])
def admin_summary():
    with db() as database:
        row = database.execute("""SELECT
            (SELECT COUNT(*) FROM lessons WHERE category = 'grammar' AND published = 1) AS grammar_lessons,
            (SELECT COUNT(*) FROM lessons WHERE category = 'kanji' AND published = 1) AS kanji_lessons,
            (SELECT COUNT(*) FROM vocabulary_lessons WHERE published = 1) AS vocabulary_lessons,
            (SELECT COUNT(*) FROM vocabulary_items WHERE published = 1) AS vocabulary_items,
            (SELECT COUNT(*) FROM lesson_progress WHERE status = 'completed') AS completed_lesson_records,
            (SELECT COUNT(*) FROM vocabulary_lesson_progress WHERE status = 'completed') AS completed_vocabulary_records
        """).fetchone()
    return dict(row)


@router.get("/lessons", dependencies=[Depends(require_admin)])
def admin_lessons(category: Literal["grammar", "kanji"] | None = None):
    with db() as database:
        if category:
            rows = database.execute("SELECT * FROM lessons WHERE category = ? ORDER BY jlpt_level, lesson_number", (category,)).fetchall()
        else:
            rows = database.execute("SELECT * FROM lessons ORDER BY jlpt_level, category, lesson_number").fetchall()
    return [as_lesson(row) for row in rows]


@router.post("/lessons", status_code=201, dependencies=[Depends(require_admin)])
def create_admin_lesson(lesson: LessonCreate):
    with db() as database:
        try:
            database.execute("""INSERT INTO lessons
                (id, jlpt_level, category, lesson_number, title, description, estimated_duration, content)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (lesson.id, lesson.jlpt_level, lesson.category,
                lesson.lesson_number, lesson.title, lesson.description, lesson.estimated_duration,
                json.dumps(lesson.content, ensure_ascii=False)))
            database.commit()
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="Lesson ID or order already exists") from error
        created = database.execute("SELECT * FROM lessons WHERE id = ?", (lesson.id,)).fetchone()
    return as_lesson(created)


@router.patch("/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
def update_lesson(lesson_id: str, lesson: LessonUpdate):
    values = {key: value for key, value in lesson.model_dump(exclude_none=True).items() if key in UPDATABLE_COLUMNS}
    with db() as database:
        current = database.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
        if current is None:
            raise HTTPException(status_code=404, detail="Lesson not found")
        if not values:
            return as_lesson(current)
        assignments = ", ".join(f"{column} = ?" for column in values)
        try:
            database.execute(f"UPDATE lessons SET {assignments} WHERE id = ?", (*values.values(), lesson_id))
            database.commit()
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="Lesson order conflicts with an existing lesson") from error
        updated = database.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    return as_lesson(updated)


@router.delete("/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
def delete_admin_lesson(lesson_id: str):
    with db() as database:
        if database.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Lesson not found")
        database.execute("UPDATE lessons SET published = 0 WHERE id = ?", (lesson_id,))
        database.commit()
    return {"id": lesson_id, "deleted": True, "mode": "soft_delete"}


# ---------- pictures for flashcards (words and kanji) ----------

def _card_table(card_type: str) -> tuple[str, str]:
    if card_type == "vocabulary":
        return "vocabulary_items", "japanese"
    if card_type == "kanji":
        return "kanji", "character"
    raise HTTPException(status_code=404, detail="Unknown card type")


@router.get("/cards", dependencies=[Depends(require_admin)])
def admin_cards(card_type: Literal["vocabulary", "kanji"] = "vocabulary"):
    with db() as database:
        if card_type == "vocabulary":
            rows = database.execute("""SELECT c.id, c.lesson_id, c.japanese AS front, c.meaning AS meaning, i.token
                FROM vocabulary_items c LEFT JOIN item_images i ON i.card_type = 'vocabulary' AND i.card_id = c.id
                WHERE c.published = 1 ORDER BY c.lesson_id, c.rowid""").fetchall()
        else:
            rows = database.execute("""SELECT c.id, UPPER(c.jlpt_level) AS lesson_id, c.character AS front,
                    COALESCE(c.meaning_uz, c.meaning_en) AS meaning, i.token
                FROM kanji c LEFT JOIN item_images i ON i.card_type = 'kanji' AND i.card_id = c.id
                WHERE c.published = 1 ORDER BY CASE c.jlpt_level WHEN 'n5' THEN 1 WHEN 'n4' THEN 2 WHEN 'n3' THEN 3
                    WHEN 'n2' THEN 4 ELSE 5 END, c.position""").fetchall()
    return [{"id": r["id"], "lesson_id": r["lesson_id"], "front": r["front"], "meaning": r["meaning"],
             "image_url": f"/api/v1/images/{r['token']}" if r["token"] else None} for r in rows]


async def _put_image(card_type: str, card_id: str, request: Request) -> dict:
    from app.api.routes.profile import validated_image  # same checks as avatars: type, real content, size, dimensions

    table, _ = _card_table(card_type)
    with db() as database:
        if database.execute(f"SELECT 1 FROM {table} WHERE id = ?", (card_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Card not found")
    data, mime = await validated_image(request)
    token = secrets.token_urlsafe(24)
    with db() as database:
        database.execute("""INSERT INTO item_images (card_type, card_id, token, mime, data, updated_at) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(card_type, card_id) DO UPDATE SET token = excluded.token, mime = excluded.mime, data = excluded.data,
            updated_at = excluded.updated_at""", (card_type, card_id, token, mime, data, datetime.now(timezone.utc).isoformat()))
        database.commit()
    return {"image_url": f"/api/v1/images/{token}"}


def _delete_image(card_type: str, card_id: str) -> dict:
    with db() as database:
        database.execute("DELETE FROM item_images WHERE card_type = ? AND card_id = ?", (card_type, card_id))
        database.commit()
    return {"image_url": None}


@router.put("/vocabulary/items/{card_id}/image", dependencies=[Depends(require_admin)])
async def put_vocabulary_image(card_id: str, request: Request):
    return await _put_image("vocabulary", card_id, request)


@router.delete("/vocabulary/items/{card_id}/image", dependencies=[Depends(require_admin)])
def delete_vocabulary_image(card_id: str):
    return _delete_image("vocabulary", card_id)


@router.put("/kanji/{card_id}/image", dependencies=[Depends(require_admin)])
async def put_kanji_image(card_id: str, request: Request):
    return await _put_image("kanji", card_id, request)


@router.delete("/kanji/{card_id}/image", dependencies=[Depends(require_admin)])
def delete_kanji_image(card_id: str):
    return _delete_image("kanji", card_id)



# ---------- textbooks and vocabulary (entered by hand) ----------

class TextbookCreate(BaseModel):
    id: str = Field(min_length=2, max_length=40, pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=2, max_length=120)
    jlpt_level: Literal["n5", "n4", "n3", "n2", "n1"]
    first_lesson: int = Field(default=1, ge=1, le=500)
    last_lesson: int = Field(ge=1, le=500)


class LessonPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    complete: bool | None = None
    expected_count: int | None = Field(default=None, ge=0, le=2000)


class WordIn(BaseModel):
    japanese: str = Field(min_length=1, max_length=100)
    hiragana: str = Field(min_length=1, max_length=100)
    romaji: str | None = Field(default=None, max_length=100)
    meaning: str = Field(min_length=1, max_length=300)
    usage: str = Field(default="", max_length=500)
    example: str = Field(default="", max_length=300)
    example_reading: str = Field(default="", max_length=300)
    example_romaji: str | None = Field(default=None, max_length=300)
    example_translation: str = Field(default="", max_length=300)

    @field_validator("japanese", "hiragana", "meaning", "example", "example_reading", "example_translation", "usage")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()


class WordPatch(BaseModel):
    japanese: str | None = Field(default=None, min_length=1, max_length=100)
    hiragana: str | None = Field(default=None, min_length=1, max_length=100)
    romaji: str | None = Field(default=None, max_length=100)
    meaning: str | None = Field(default=None, min_length=1, max_length=300)
    usage: str | None = Field(default=None, max_length=500)
    example: str | None = Field(default=None, max_length=300)
    example_reading: str | None = Field(default=None, max_length=300)
    example_romaji: str | None = Field(default=None, max_length=300)
    example_translation: str | None = Field(default=None, max_length=300)


WORD_COLUMNS = ("japanese", "hiragana", "romaji", "meaning", "usage", "example", "example_reading", "example_romaji", "example_translation")


class ImportRequest(BaseModel):
    items: list[dict] = Field(max_length=500)
    dry_run: bool = True


def _lesson_or_404(database: sqlite3.Connection, lesson_id: str) -> sqlite3.Row:
    lesson = database.execute("SELECT * FROM vocabulary_lessons WHERE id = ?", (lesson_id,)).fetchone()
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson


def _word(row: sqlite3.Row) -> dict:
    return {column: row[column] for column in ("id", "lesson_id", *WORD_COLUMNS)}


def _insert_word(database: sqlite3.Connection, lesson_id: str, word: WordIn) -> str:
    number = database.execute("SELECT COUNT(*) FROM vocabulary_items WHERE lesson_id = ?", (lesson_id,)).fetchone()[0] + 1
    while database.execute("SELECT 1 FROM vocabulary_items WHERE id = ?", (f"{lesson_id}-w{number:03d}",)).fetchone():
        number += 1
    word_id = f"{lesson_id}-w{number:03d}"
    database.execute(f"""INSERT INTO vocabulary_items (id, lesson_id, {', '.join(WORD_COLUMNS)})
        VALUES (?, ?, {', '.join('?' * len(WORD_COLUMNS))})""", (word_id, lesson_id, *[getattr(word, c) for c in WORD_COLUMNS]))
    return word_id


@router.get("/textbooks", dependencies=[Depends(require_admin)])
def admin_textbooks():
    with db() as database:
        books = database.execute("SELECT * FROM textbooks ORDER BY position").fetchall()
        lessons = database.execute("""SELECT l.*, (SELECT COUNT(*) FROM vocabulary_items i WHERE i.lesson_id = l.id AND i.published = 1) AS word_count
            FROM vocabulary_lessons l ORDER BY l.lesson_number""").fetchall()
    result = []
    for book in books:
        result.append({**dict(book), "published": bool(book["published"]), "lessons": [
            {"id": l["id"], "lesson_number": l["lesson_number"], "title": l["title"], "word_count": l["word_count"],
             "complete": bool(l["complete"]), "expected_count": l["expected_count"], "published": bool(l["published"])}
            for l in lessons if l["textbook_id"] == book["id"]]})
    return result


@router.post("/textbooks", status_code=201, dependencies=[Depends(require_admin)])
def create_textbook(body: TextbookCreate):
    if body.last_lesson < body.first_lesson or body.last_lesson - body.first_lesson >= 200:
        raise HTTPException(status_code=422, detail="Invalid lesson range")
    with db() as database:
        try:
            position = database.execute("SELECT COALESCE(MAX(position), 0) + 1 FROM textbooks WHERE kind = 'textbook'").fetchone()[0]
            database.execute("INSERT INTO textbooks (id, title, jlpt_level, kind, position) VALUES (?, ?, ?, 'textbook', ?)",
                             (body.id, body.title, body.jlpt_level, position))
            database.executemany("""INSERT INTO vocabulary_lessons (id, textbook_id, jlpt_level, lesson_number, title)
                VALUES (?, ?, ?, ?, ?)""", [(f"{body.id}-{n:02d}", body.id, body.jlpt_level, n, f"Lesson {n}")
                                            for n in range(body.first_lesson, body.last_lesson + 1)])
            database.commit()
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="Textbook or lesson id already exists") from error
    return {"id": body.id}


@router.patch("/vocabulary/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
def patch_vocabulary_lesson(lesson_id: str, body: LessonPatch):
    values = body.model_dump(exclude_unset=True)
    with db() as database:
        _lesson_or_404(database, lesson_id)
        if "complete" in values:
            values["complete"] = int(values["complete"])
        if values:
            assignments = ", ".join(f"{column} = ?" for column in values)  # columns come from LessonPatch
            database.execute(f"UPDATE vocabulary_lessons SET {assignments} WHERE id = ?", (*values.values(), lesson_id))
            database.commit()
        return dict(_lesson_or_404(database, lesson_id))


@router.get("/vocabulary/lessons/{lesson_id}/items", dependencies=[Depends(require_admin)])
def admin_lesson_words(lesson_id: str):
    with db() as database:
        _lesson_or_404(database, lesson_id)
        rows = database.execute("SELECT * FROM vocabulary_items WHERE lesson_id = ? AND published = 1 ORDER BY rowid", (lesson_id,)).fetchall()
    return [_word(row) for row in rows]


@router.post("/vocabulary/lessons/{lesson_id}/items", status_code=201, dependencies=[Depends(require_admin)])
def add_word(lesson_id: str, word: WordIn):
    with db() as database:
        _lesson_or_404(database, lesson_id)
        word_id = _insert_word(database, lesson_id, word)
        database.commit()
        return _word(database.execute("SELECT * FROM vocabulary_items WHERE id = ?", (word_id,)).fetchone())


@router.patch("/vocabulary/items/{item_id}", dependencies=[Depends(require_admin)])
def edit_word(item_id: str, body: WordPatch):
    values = {k: (v.strip() if isinstance(v, str) else v) for k, v in body.model_dump(exclude_unset=True).items() if k in WORD_COLUMNS}
    for required in ("japanese", "hiragana", "meaning"):
        if required in values and not values[required]:
            raise HTTPException(status_code=422, detail=f"{required} cannot be empty")
    with db() as database:
        if database.execute("SELECT 1 FROM vocabulary_items WHERE id = ?", (item_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Word not found")
        if values:
            assignments = ", ".join(f"{column} = ?" for column in values)  # columns come from WORD_COLUMNS
            database.execute(f"UPDATE vocabulary_items SET {assignments} WHERE id = ?", (*values.values(), item_id))
            database.commit()
        return _word(database.execute("SELECT * FROM vocabulary_items WHERE id = ?", (item_id,)).fetchone())


@router.delete("/vocabulary/items/{item_id}", dependencies=[Depends(require_admin)])
def delete_word(item_id: str):
    with db() as database:
        if database.execute("SELECT 1 FROM vocabulary_items WHERE id = ?", (item_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Word not found")
        # soft delete: learners' progress and review history stay valid
        database.execute("UPDATE vocabulary_items SET published = 0 WHERE id = ?", (item_id,))
        database.commit()
    return {"id": item_id, "deleted": True, "mode": "soft_delete"}


@router.post("/vocabulary/lessons/{lesson_id}/import", dependencies=[Depends(require_admin)])
def import_words(lesson_id: str, body: ImportRequest):
    """Validate a list of words (from CSV/JSON in the admin page). Nothing is saved
    unless dry_run is false and every row is valid."""
    errors, words = [], []
    with db() as database:
        _lesson_or_404(database, lesson_id)
        existing = {row[0] for row in database.execute(
            "SELECT japanese FROM vocabulary_items WHERE lesson_id = ? AND published = 1", (lesson_id,))}
        seen = set()
        for index, raw in enumerate(body.items, start=1):
            try:
                word = WordIn.model_validate(raw)
            except ValidationError as error:
                errors.append({"row": index, "errors": [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in error.errors()]})
                continue
            if word.japanese in existing or word.japanese in seen:
                errors.append({"row": index, "errors": [f"duplicate word in this lesson: {word.japanese}"]})
                continue
            seen.add(word.japanese)
            words.append(word)
        saved = 0
        if not body.dry_run and not errors:
            for word in words:
                _insert_word(database, lesson_id, word)
            database.commit()
            saved = len(words)
    return {"valid": len(words), "errors": errors, "saved": saved, "dry_run": body.dry_run}


# ---------- kanji translations ----------

class KanjiExamplePatch(BaseModel):
    position: int = Field(ge=1, le=20)
    meaning_uz: str | None = Field(default=None, max_length=300)


class KanjiPatch(BaseModel):
    meaning_uz: str | None = Field(default=None, max_length=300)
    uz_verified: bool | None = None
    examples: list[KanjiExamplePatch] | None = Field(default=None, max_length=20)


@router.get("/kanji", dependencies=[Depends(require_admin)])
def admin_kanji(level: Literal["n5", "n4", "n3", "n2", "n1"] = "n5",
                status: Literal["all", "unverified", "untranslated"] = "all"):
    condition = {"all": "1 = 1", "unverified": "k.uz_verified = 0", "untranslated": "k.meaning_uz IS NULL"}[status]
    with db() as database:
        rows = database.execute(f"""SELECT * FROM kanji k WHERE k.jlpt_level = ? AND {condition} ORDER BY k.position""", (level,)).fetchall()
        examples: dict[str, list] = {}
        for row in database.execute("""SELECT e.* FROM kanji_examples e JOIN kanji k ON k.id = e.kanji_id WHERE k.jlpt_level = ?
                ORDER BY e.kanji_id, e.position""", (level,)):
            examples.setdefault(row["kanji_id"], []).append(dict(row))
    return [{"id": r["id"], "character": r["character"], "meaning_uz": r["meaning_uz"], "meaning_en": r["meaning_en"],
             "uz_verified": bool(r["uz_verified"]), "onyomi": r["onyomi"], "kunyomi": r["kunyomi"],
             "examples": examples.get(r["id"], [])} for r in rows]


@router.patch("/kanji/{kanji_id}", dependencies=[Depends(require_admin)])
def patch_kanji(kanji_id: str, body: KanjiPatch):
    values = body.model_dump(exclude_unset=True)
    with db() as database:
        if database.execute("SELECT 1 FROM kanji WHERE id = ?", (kanji_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Kanji not found")
        if "meaning_uz" in values:
            meaning = (values["meaning_uz"] or "").strip() or None
            database.execute("UPDATE kanji SET meaning_uz = ? WHERE id = ?", (meaning, kanji_id))
        if "uz_verified" in values:
            database.execute("UPDATE kanji SET uz_verified = ? WHERE id = ?", (int(values["uz_verified"]), kanji_id))
        for example in body.examples or []:
            database.execute("UPDATE kanji_examples SET meaning_uz = ? WHERE kanji_id = ? AND position = ?",
                             ((example.meaning_uz or "").strip() or None, kanji_id, example.position))
        database.commit()
    return admin_kanji_one(kanji_id)


def admin_kanji_one(kanji_id: str) -> dict:
    with db() as database:
        row = database.execute("SELECT * FROM kanji WHERE id = ?", (kanji_id,)).fetchone()
        examples = [dict(e) for e in database.execute("SELECT * FROM kanji_examples WHERE kanji_id = ? ORDER BY position", (kanji_id,))]
    return {"id": row["id"], "character": row["character"], "meaning_uz": row["meaning_uz"], "meaning_en": row["meaning_en"],
            "uz_verified": bool(row["uz_verified"]), "examples": examples}

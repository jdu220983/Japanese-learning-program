from __future__ import annotations

import json
import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.api.routes.learning import as_lesson
from app.core.security import authenticate_admin, require_admin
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

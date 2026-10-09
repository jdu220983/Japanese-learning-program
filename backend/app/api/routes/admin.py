from __future__ import annotations

import os
import sqlite3
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from jose import JWTError, jwt
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from app.api.routes.learning import connection

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
TOKEN_ALGORITHM = "HS256"
load_dotenv(Path(__file__).resolve().parents[3] / ".env")


class AdminLogin(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


async def require_admin(authorization: str | None = Header(default=None)) -> None:
    secret = os.getenv("ADMIN_JWT_SECRET")
    if not secret:
        raise HTTPException(status_code=503, detail="Admin authentication is not configured")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Administrator login required")
    try:
        payload = jwt.decode(authorization.removeprefix("Bearer "), secret, algorithms=[TOKEN_ALGORITHM])
        if payload.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Administrator authorization required")
    except JWTError as error:
        raise HTTPException(status_code=401, detail="Invalid or expired administrator session") from error


@router.post("/login")
def admin_login(credentials: AdminLogin):
    username = os.getenv("ADMIN_USERNAME")
    password = os.getenv("ADMIN_PASSWORD")
    secret = os.getenv("ADMIN_JWT_SECRET")
    if not username or not password or not secret:
        raise HTTPException(status_code=503, detail="Admin authentication is not configured")
    if credentials.username != username or credentials.password != password:
        raise HTTPException(status_code=401, detail="Invalid administrator credentials")
    expires = datetime.now(timezone.utc) + timedelta(hours=8)
    token = jwt.encode({"sub": username, "role": "admin", "exp": expires}, secret, algorithm=TOKEN_ALGORITHM)
    return {"access_token": token, "token_type": "bearer", "expires_at": expires.isoformat()}


class LessonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, min_length=2, max_length=500)
    published: bool | None = None
    lesson_number: int | None = Field(default=None, ge=1)


class LessonCreate(BaseModel):
    id: str = Field(min_length=2, max_length=80)
    jlpt_level: Literal["n5", "n4", "n3", "n2", "n1"]
    category: Literal["grammar", "kanji"]
    lesson_number: int = Field(ge=1)
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=500)
    content: dict = {}


@router.get("/summary", dependencies=[Depends(require_admin)])
def admin_summary():
    database = connection()
    result = {
        "grammar_lessons": database.execute("SELECT COUNT(*) FROM lessons WHERE category = 'grammar' AND published = 1").fetchone()[0],
        "kanji_lessons": database.execute("SELECT COUNT(*) FROM lessons WHERE category = 'kanji' AND published = 1").fetchone()[0],
        "vocabulary_lessons": database.execute("SELECT COUNT(*) FROM vocabulary_lessons WHERE published = 1").fetchone()[0],
        "vocabulary_items": database.execute("SELECT COUNT(*) FROM vocabulary_items WHERE published = 1").fetchone()[0],
        "completed_lesson_records": database.execute("SELECT COUNT(*) FROM lesson_progress WHERE status = 'completed'").fetchone()[0],
        "completed_vocabulary_records": database.execute("SELECT COUNT(*) FROM vocabulary_lesson_progress WHERE status = 'completed'").fetchone()[0],
    }
    database.close()
    return result


@router.get("/lessons", dependencies=[Depends(require_admin)])
def admin_lessons(category: Literal["grammar", "kanji"] | None = None):
    database = connection()
    if category:
        rows = database.execute("SELECT * FROM lessons WHERE category = ? ORDER BY jlpt_level, lesson_number", (category,)).fetchall()
    else:
        rows = database.execute("SELECT * FROM lessons ORDER BY jlpt_level, category, lesson_number").fetchall()
    database.close()
    return [dict(row) for row in rows]


@router.post("/lessons", status_code=201, dependencies=[Depends(require_admin)])
def create_admin_lesson(lesson: LessonCreate):
    database = connection()
    try:
        database.execute("""INSERT INTO lessons
            (id, jlpt_level, category, lesson_number, title, description, content)
            VALUES (?, ?, ?, ?, ?, ?, ?)""", (lesson.id, lesson.jlpt_level, lesson.category,
            lesson.lesson_number, lesson.title, lesson.description, json.dumps(lesson.content, ensure_ascii=False)))
        database.commit()
    except sqlite3.IntegrityError as error:
        database.rollback()
        database.close()
        raise HTTPException(status_code=409, detail="Lesson ID or order already exists") from error
    created = database.execute("SELECT * FROM lessons WHERE id = ?", (lesson.id,)).fetchone()
    database.close()
    return dict(created)


@router.patch("/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
def update_lesson(lesson_id: str, lesson: LessonUpdate):
    database = connection()
    current = database.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    if current is None:
        database.close()
        raise HTTPException(status_code=404, detail="Lesson not found")
    values = lesson.model_dump(exclude_none=True)
    if not values:
        database.close()
        return dict(current)
    assignments = ", ".join(f"{key} = ?" for key in values)
    try:
        database.execute(f"UPDATE lessons SET {assignments} WHERE id = ?", (*values.values(), lesson_id))
        database.commit()
    except sqlite3.IntegrityError as error:
        database.rollback()
        database.close()
        raise HTTPException(status_code=409, detail="Lesson order conflicts with an existing lesson") from error
    updated = database.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    database.close()
    return dict(updated)


@router.delete("/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
def delete_admin_lesson(lesson_id: str):
    database = connection()
    current = database.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    if current is None:
        database.close()
        raise HTTPException(status_code=404, detail="Lesson not found")
    database.execute("UPDATE lessons SET published = 0 WHERE id = ?", (lesson_id,))
    database.commit()
    database.close()
    return {"id": lesson_id, "deleted": True, "mode": "soft_delete"}

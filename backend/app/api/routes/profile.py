from __future__ import annotations

import secrets
import sqlite3
import struct
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Literal

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator, model_validator

from app.activity import local_day, streak, today
from app.api.routes.auth import USERNAME_RE, error, normalize_email, public_user, validate_password
from app.core.security import LoginThrottle, hash_password
from app.core.levels import level_index, unlocked_index, visible_levels
from app.core.sessions import current_user, issue_session, revoke_all_sessions
from app.db import db

router = APIRouter(prefix="/api/v1", tags=["profile"])
LEVELS = ("n5", "n4", "n3", "n2", "n1")
MAX_AVATAR_BYTES = 2 * 1024 * 1024
MAX_AVATAR_SIDE = 4096
TEST_PASS_RATIO = 0.6


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# 5 wrong "current password" answers per account lock these forms for 15 minutes,
# so a stolen session cannot be used to guess the real password.
current_password_guard = LoginThrottle(max_failures=5)


def check_password(user: sqlite3.Row, password: str) -> bool:
    key = f"user:{user['id']}"
    wait = current_password_guard.retry_after(key)
    if wait:
        raise HTTPException(status_code=429, detail={"code": "too_many_attempts", "message": "Too many wrong passwords. Try again later."},
                            headers={"Retry-After": str(wait)})
    encoded = password.encode()
    valid = len(encoded) <= 72 and bcrypt.checkpw(encoded, user["password_hash"].encode())
    if valid:
        current_password_guard.success(key)
    else:
        current_password_guard.failure(key)
    return valid


# ---------- personal information ----------

class ProfileUpdate(BaseModel):
    username: str | None = Field(default=None, max_length=30)
    display_name: str | None = Field(default=None, max_length=80)
    study_level: str | None = Field(default=None, max_length=40)

    @field_validator("study_level")
    @classmethod
    def _study_level(cls, value: str | None) -> str | None:
        if value is not None and level_index(value) is None:
            raise ValueError("Level must be one of n5, n4, n3, n2, n1")
        return value.lower() if value is not None else None

    @field_validator("username")
    @classmethod
    def _username(cls, value: str | None) -> str | None:
        if value is not None and not USERNAME_RE.match(value.strip()):
            raise ValueError("Username: 3-30 characters, letters, digits, _ . -")
        return value.strip() if value is not None else None

    @field_validator("display_name")
    @classmethod
    def _display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Name is too short")
        return value


@router.patch("/me/profile")
def update_profile(body: ProfileUpdate, user: sqlite3.Row = Depends(current_user)):
    values = body.model_dump(exclude_none=True)
    with db() as database:
        if "study_level" in values:
            if level_index(values["study_level"]) > unlocked_index(database, user["id"]):
                raise error(403, "level_locked", "Pass the test of the current level to open the next one")
        if values:
            assignments = ", ".join(f"{column} = ?" for column in values)  # columns come from the model above
            try:
                database.execute(f"UPDATE users SET {assignments}, updated_at = ? WHERE id = ?",
                                 (*values.values(), now_iso(), user["id"]))
                database.commit()
            except sqlite3.IntegrityError as exc:
                raise error(409, "username_taken", "This username is already taken") from exc
        fresh = database.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        return public_user(fresh, database)


# ---------- account: login (email) and password ----------

class EmailChange(BaseModel):
    new_email: str = Field(max_length=254)
    current_password: str = Field(min_length=1, max_length=200)

    @field_validator("new_email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(max_length=200)
    confirm_password: str = Field(max_length=200)

    @field_validator("new_password")
    @classmethod
    def _strength(cls, value: str) -> str:
        return validate_password(value)

    @model_validator(mode="after")
    def _match(self) -> "PasswordChange":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        if self.new_password == self.current_password:
            raise ValueError("New password must differ from the current one")
        return self


@router.post("/me/email")
def change_email(body: EmailChange, user: sqlite3.Row = Depends(current_user)):
    if not check_password(user, body.current_password):
        raise error(403, "wrong_password", "Current password is incorrect")
    with db() as database:
        try:
            database.execute("UPDATE users SET email = ?, updated_at = ? WHERE id = ?", (body.new_email, now_iso(), user["id"]))
            database.commit()
        except sqlite3.IntegrityError as exc:
            raise error(409, "email_taken", "An account with this email already exists") from exc
        fresh = database.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        return public_user(fresh, database)


@router.post("/me/password")
def change_password(body: PasswordChange, response: Response, user: sqlite3.Row = Depends(current_user)):
    if not check_password(user, body.current_password):
        raise error(403, "wrong_password", "Current password is incorrect")
    with db() as database:
        # token_version + 1 signs out every other device that used the old password.
        database.execute("UPDATE users SET password_hash = ?, token_version = token_version + 1, updated_at = ? WHERE id = ?",
                         (hash_password(body.new_password), now_iso(), user["id"]))
        database.commit()
        fresh = database.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    revoke_all_sessions(fresh["id"])  # every device, including copies of old cookies
    issue_session(response, fresh["id"], fresh["token_version"])
    return {"ok": True}


# ---------- interface settings ----------

class SettingsUpdate(BaseModel):
    language: Literal["uz", "ru", "en", "ja"] | None = None
    theme: Literal["light", "dark", "system"] | None = None
    notifications: bool | None = None
    daily_word_goal: int | None = Field(default=None, ge=1, le=500)
    daily_card_goal: int | None = Field(default=None, ge=1, le=1000)
    daily_minutes_goal: int | None = Field(default=None, ge=1, le=600)
    timezone_offset_minutes: int | None = Field(default=None, ge=-14 * 60, le=14 * 60)


@router.patch("/me/settings")
def update_settings(body: SettingsUpdate, user: sqlite3.Row = Depends(current_user)):
    values = body.model_dump(exclude_none=True)
    if "notifications" in values:
        values["notifications"] = int(values["notifications"])
    with db() as database:
        if values:
            assignments = ", ".join(f"{column} = ?" for column in values)  # columns come from the model above
            database.execute(f"UPDATE user_settings SET {assignments}, updated_at = ? WHERE user_id = ?",
                             (*values.values(), now_iso(), user["id"]))
            database.commit()
        return public_user(user, database)["settings"]


# ---------- avatar ----------

def image_size(data: bytes, mime: str) -> tuple[int, int] | None:
    """Read width/height from the file header; None if the file is not a valid image of that type."""
    try:
        if mime == "image/png":
            if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
                return None
            return struct.unpack(">II", data[16:24])
        if mime == "image/jpeg":
            if data[:3] != b"\xff\xd8\xff":
                return None
            index = 2
            while index + 9 < len(data):
                if data[index] != 0xFF:
                    index += 1
                    continue
                marker = data[index + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    height, width = struct.unpack(">HH", data[index + 5:index + 9])
                    return width, height
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                    index += 2
                    continue
                index += 2 + struct.unpack(">H", data[index + 2:index + 4])[0]
            return None
        if mime == "image/webp":
            if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
                return None
            chunk = data[12:16]
            if chunk == b"VP8X":
                width = 1 + int.from_bytes(data[24:27], "little")
                height = 1 + int.from_bytes(data[27:30], "little")
                return width, height
            if chunk == b"VP8L" and data[20] == 0x2F:
                bits = int.from_bytes(data[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            if chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
                width, height = struct.unpack("<HH", data[26:30])
                return width & 0x3FFF, height & 0x3FFF
            return None
    except (struct.error, IndexError):
        return None
    return None


async def read_limited_body(request: Request, limit: int) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise error(413, "file_too_large", "Image must be at most 2 MB")
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise error(413, "file_too_large", "Image must be at most 2 MB")
        chunks.append(chunk)
    return b"".join(chunks)


async def validated_image(request: Request) -> tuple[bytes, str]:
    mime = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if mime not in {"image/png", "image/jpeg", "image/webp"}:
        raise error(415, "unsupported_type", "Only PNG, JPEG or WebP images are allowed")
    data = await read_limited_body(request, MAX_AVATAR_BYTES)
    if not data:
        raise error(400, "empty_file", "The file is empty")
    size = image_size(data, mime)
    if size is None:
        raise error(415, "invalid_image", "The file is not a valid image of the declared type")
    if not (1 <= size[0] <= MAX_AVATAR_SIDE and 1 <= size[1] <= MAX_AVATAR_SIDE):
        raise error(422, "bad_dimensions", "Image must be at most 4096×4096 pixels")
    return data, mime


@router.put("/me/avatar")
async def upload_avatar(request: Request, user: sqlite3.Row = Depends(current_user)):
    data, mime = await validated_image(request)
    token = secrets.token_urlsafe(24)
    with db() as database:
        database.execute("""INSERT INTO user_avatars (user_id, token, mime, data, updated_at) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET token = excluded.token, mime = excluded.mime, data = excluded.data,
            updated_at = excluded.updated_at""", (user["id"], token, mime, data, now_iso()))
        database.commit()
    return {"avatar_url": f"/api/v1/avatars/{token}"}


@router.delete("/me/avatar")
def delete_avatar(user: sqlite3.Row = Depends(current_user)):
    with db() as database:
        database.execute("DELETE FROM user_avatars WHERE user_id = ?", (user["id"],))
        database.commit()
    return {"avatar_url": None}


@router.get("/avatars/{token}")
def get_avatar(token: str):
    if len(token) > 64:
        raise HTTPException(status_code=404)
    with db() as database:
        row = database.execute("SELECT mime, data FROM user_avatars WHERE token = ?", (token,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Avatar not found")
    # A new random token is issued on every upload, so the image can be cached.
    return Response(row["data"], media_type=row["mime"], headers={
        "Cache-Control": "private, max-age=31536000, immutable",
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "Content-Disposition": "inline",
    })


@router.get("/images/{token}")
def get_card_image(token: str):
    """Picture of a word or kanji (uploaded by an administrator)."""
    if len(token) > 64:
        raise HTTPException(status_code=404)
    with db() as database:
        row = database.execute("SELECT mime, data FROM item_images WHERE token = ?", (token,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return Response(row["data"], media_type=row["mime"], headers={
        "Cache-Control": "public, max-age=31536000, immutable",
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "Content-Disposition": "inline",
    })


# ---------- statistics ----------

def metric(completed: int, total: int) -> dict:
    return {"completed": completed, "total": total, "percentage": round(completed / total * 100) if total else 0}


@router.get("/me/stats")
def get_stats(user: sqlite3.Row = Depends(current_user)):
    uid = str(user["id"])
    with db() as database:
        settings = database.execute("SELECT * FROM user_settings WHERE user_id = ?", (user["id"],)).fetchone()
        offset = settings["timezone_offset_minutes"] if settings else 0
        shown = visible_levels(database, user["id"])
        lesson_rows = database.execute("""SELECT l.jlpt_level, l.category, COUNT(*) AS total,
            SUM(CASE WHEN p.status = 'completed' THEN 1 ELSE 0 END) AS done
            FROM lessons l LEFT JOIN lesson_progress p ON p.lesson_id = l.id AND p.user_id = ?
            WHERE l.published = 1 GROUP BY l.jlpt_level, l.category""", (uid,)).fetchall()
        vocab_lesson_rows = database.execute("""SELECT l.jlpt_level, COUNT(*) AS total,
            SUM(CASE WHEN p.status = 'completed' THEN 1 ELSE 0 END) AS done
            FROM vocabulary_lessons l LEFT JOIN vocabulary_lesson_progress p ON p.lesson_id = l.id AND p.user_id = ?
            WHERE l.published = 1 AND EXISTS (SELECT 1 FROM vocabulary_items wi WHERE wi.lesson_id = l.id AND wi.published = 1)
            GROUP BY l.jlpt_level""", (uid,)).fetchall()
        word_rows = database.execute("""SELECT l.jlpt_level, COUNT(*) AS total, SUM(COALESCE(p.learned, 0)) AS done
            FROM vocabulary_items i JOIN vocabulary_lessons l ON l.id = i.lesson_id
            LEFT JOIN vocabulary_progress p ON p.vocabulary_item_id = i.id AND p.user_id = ?
            WHERE i.published = 1 AND l.published = 1 GROUP BY l.jlpt_level""", (uid,)).fetchall()
        kanji_rows = database.execute("""SELECT k.jlpt_level, COUNT(*) AS total, SUM(COALESCE(p.mastered, 0)) AS done
            FROM kanji k LEFT JOIN card_progress p ON p.card_type = 'kanji' AND p.card_id = k.id AND p.user_id = ?
            WHERE k.published = 1 GROUP BY k.jlpt_level""", (uid,)).fetchall()
        cards_reviewed = database.execute("SELECT jlpt_level, COUNT(*) AS n FROM flashcard_reviews WHERE user_id = ? GROUP BY jlpt_level",
                                          (uid,)).fetchall()
        test_rows = database.execute("""SELECT jlpt_level, test_id, correct, total, seconds FROM test_attempts
            WHERE user_id = ? AND test_id IN (SELECT id FROM tests WHERE published = 1)""", (uid,)).fetchall()
        events = database.execute("""SELECT kind, jlpt_level, category, title, seconds, created_at FROM activity_log
            WHERE user_id = ? ORDER BY created_at DESC""", (uid,)).fetchall()

    lessons = defaultdict(lambda: {"grammar": [0, 0], "kanji": [0, 0], "vocabulary": [0, 0]})
    for row in lesson_rows:
        lessons[row["jlpt_level"]][row["category"]] = [row["done"] or 0, row["total"]]
    for row in vocab_lesson_rows:
        lessons[row["jlpt_level"]]["vocabulary"] = [row["done"] or 0, row["total"]]
    words = {row["jlpt_level"]: [row["done"] or 0, row["total"]] for row in word_rows}
    kanji_chars = {row["jlpt_level"]: [row["done"] or 0, row["total"]] for row in kanji_rows}
    reviews_by_level = {row["jlpt_level"]: row["n"] for row in cards_reviewed}

    tests = defaultdict(lambda: {"passed": set(), "attempts": 0, "correct": 0, "answered": 0, "seconds": 0})
    for row in test_rows:
        bucket = tests[row["jlpt_level"]]
        bucket["attempts"] += 1
        bucket["correct"] += row["correct"]
        bucket["answered"] += row["total"]
        if row["total"] and row["correct"] / row["total"] >= TEST_PASS_RATIO:
            bucket["passed"].add(row["test_id"])

    seconds_by_level: dict[str, int] = defaultdict(int)
    days_by_level: dict[str, set] = defaultdict(set)
    all_days = set()
    for event in events:
        day = local_day(event["created_at"], offset)
        all_days.add(day)
        days_by_level[event["jlpt_level"]].add(day)
        seconds_by_level[event["jlpt_level"]] += event["seconds"]

    levels = []
    for level in shown:
        lesson = lessons[level]
        done_lessons = sum(v[0] for v in lesson.values())
        total_lessons = sum(v[1] for v in lesson.values())
        word_done, word_total = words.get(level, [0, 0])
        kanji_done, kanji_total = kanji_chars.get(level, [0, 0])
        test = tests[level]
        levels.append({
            "level": level,
            "words": metric(word_done, word_total),
            "kanji": metric(*kanji_chars.get(level, [0, 0])),        # individual kanji answered "easy"
            "kanji_lessons": metric(*lesson["kanji"]),
            "cards_reviewed": reviews_by_level.get(level, 0),
            "grammar": metric(*lesson["grammar"]),
            "vocabulary_lessons": metric(*lesson["vocabulary"]),
            "lessons": metric(done_lessons, total_lessons),
            "tests": {"passed": len(test["passed"]), "attempts": test["attempts"],
                      "accuracy": round(test["correct"] / test["answered"] * 100) if test["answered"] else None},
            "study_seconds": seconds_by_level[level],
            "overall": metric(done_lessons + word_done + kanji_done, total_lessons + word_total + kanji_total),
            "streak": streak(days_by_level[level], offset),
        })

    current_day = today(offset)
    daily = []
    for back in range(13, -1, -1):
        day = current_day - timedelta(days=back)
        daily.append({"date": day.isoformat(), "events": sum(1 for e in events if local_day(e["created_at"], offset) == day)})
    todays = [e for e in events if local_day(e["created_at"], offset) == current_day]
    total_correct = sum(t["correct"] for t in tests.values())
    total_answered = sum(t["answered"] for t in tests.values())
    return {
        "streak": streak(all_days, offset),
        "study_seconds": sum(seconds_by_level.values()),
        "accuracy": round(total_correct / total_answered * 100) if total_answered else None,
        "levels": levels,
        "daily_activity": daily,
        "today": {
            "words_learned": sum(1 for e in todays if e["kind"] == "word_learned"),
            "cards_reviewed": sum(1 for e in todays if e["kind"] == "card_reviewed"),
            "lessons_completed": sum(1 for e in todays if e["kind"] in {"lesson_completed", "vocabulary_lesson_completed"}),
            "tests_completed": sum(1 for e in todays if e["kind"] == "test_completed"),
            "study_seconds": sum(e["seconds"] for e in todays),
        },
        "recent": [{"kind": e["kind"], "title": e["title"], "jlpt_level": e["jlpt_level"], "category": e["category"],
                    "created_at": e["created_at"]} for e in events[:10]],
    }

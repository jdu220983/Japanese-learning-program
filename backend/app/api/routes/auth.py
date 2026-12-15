from __future__ import annotations

import logging
import re
import sqlite3
from datetime import datetime, timezone

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

from app.core.config import migrate_demo_progress
from app.core.levels import LEVELS, unlocked_level, visible_levels
from app.core.security import AttemptGuard, LoginThrottle, client_key, hash_password
from app.core.sessions import clear_cookie, current_user, issue_session, revoke_current_session
from app.db import db

logger = logging.getLogger("app.auth")
router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
user_login_throttle = AttemptGuard()
# Every registration attempt counts (not only failures): at most 10 per client per hour.
registration_limiter = LoginThrottle(max_failures=10, window=3600, lockout=3600)

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")
_DUMMY_HASH = bcrypt.hashpw(b"timing-equaliser", bcrypt.gensalt(rounds=12))


def error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def validate_password(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(value.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes")
    if value.isdigit() or value.isalpha():
        raise ValueError("Password must contain letters and digits or symbols")
    return value


def normalize_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254 or not EMAIL_RE.match(value):
        raise ValueError("Invalid email")
    return value


class RegisterRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)
    study_level: str = Field(default="", max_length=40)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)

    @field_validator("password")
    @classmethod
    def _password(cls, value: str) -> str:
        return validate_password(value)

    @field_validator("display_name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Name is too short")
        return value


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=200)


def public_user(user: sqlite3.Row, database: sqlite3.Connection) -> dict:
    settings = database.execute("SELECT * FROM user_settings WHERE user_id = ?", (user["id"],)).fetchone()
    avatar = database.execute("SELECT token FROM user_avatars WHERE user_id = ?", (user["id"],)).fetchone()
    return {
        "id": user["id"],
        "email": user["email"],
        "username": user["username"],
        "display_name": user["display_name"],
        "study_level": user["study_level"],
        "created_at": user["created_at"],
        # selected level (study_level) is what the learner studies; unlocked_level is the highest one they may pick
        "unlocked_level": unlocked_level(database, user["id"]),
        "visible_levels": list(visible_levels(database, user["id"])),
        "avatar_url": f"/api/v1/avatars/{avatar['token']}" if avatar else None,
        "settings": {
            "language": settings["language"],
            "theme": settings["theme"],
            "notifications": bool(settings["notifications"]),
            "daily_word_goal": settings["daily_word_goal"],
            "daily_card_goal": settings["daily_card_goal"],
            "daily_minutes_goal": settings["daily_minutes_goal"],
            "timezone_offset_minutes": settings["timezone_offset_minutes"],
        } if settings else None,
    }


def unique_username(database: sqlite3.Connection, email: str) -> str:
    base = re.sub(r"[^a-z0-9_.-]", "", email.split("@", 1)[0].lower())[:24] or "user"
    if len(base) < 3:
        base = f"{base}user"
    candidate, suffix = base, 1
    while database.execute("SELECT 1 FROM users WHERE username = ?", (candidate,)).fetchone():
        suffix += 1
        candidate = f"{base}{suffix}"
    return candidate


PROGRESS_TABLES = ("lesson_progress", "vocabulary_progress", "vocabulary_lesson_progress")


@router.post("/register", status_code=201)
def register(body: RegisterRequest, request: Request, response: Response):
    client = client_key(request)
    wait = registration_limiter.retry_after(client)
    if wait:
        raise HTTPException(status_code=429, detail={"code": "too_many_attempts", "message": "Too many attempts. Try again later."},
                            headers={"Retry-After": str(wait)})
    registration_limiter.failure(client)
    now = datetime.now(timezone.utc).isoformat()
    password_hash = hash_password(body.password)
    with db() as database:
        try:
            database.execute("BEGIN IMMEDIATE")
            is_first_user = database.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
            cursor = database.execute(
                """INSERT INTO users (email, username, display_name, password_hash, study_level, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (body.email, unique_username(database, body.email), body.display_name, password_hash,
                 LEVELS[0], now, now))  # everyone starts at N5; higher levels are unlocked by passing tests
            user_id = cursor.lastrowid
            database.execute("INSERT INTO user_settings (user_id, updated_at) VALUES (?, ?)", (user_id, now))
            if is_first_user and migrate_demo_progress():
                # Progress recorded before accounts existed belongs to the shared demo
                # profile; hand it to the first account so nothing is lost.
                for table in PROGRESS_TABLES:
                    database.execute(f"UPDATE {table} SET user_id = ? WHERE user_id = 'demo_user'", (str(user_id),))
            database.commit()
        except sqlite3.IntegrityError as exc:
            database.rollback()
            raise error(409, "email_taken", "An account with this email already exists") from exc
        user = database.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        result = public_user(user, database)
    issue_session(response, user["id"], user["token_version"])
    return result


@router.post("/login")
def login(body: LoginRequest, request: Request, response: Response):
    client = client_key(request)
    identifier = body.login.strip()
    with db() as database:
        user = database.execute("SELECT * FROM users WHERE email = ? OR username = ?", (identifier.lower(), identifier)).fetchone()
    # One counter per account, whether the person typed the email or the username.
    account = f"user:{user['id']}" if user else f"unknown:{identifier.lower()[:254]}"
    wait = user_login_throttle.retry_after(client, account)
    if wait:
        raise HTTPException(status_code=429, detail={"code": "too_many_attempts", "message": "Too many failed attempts. Try again later."},
                            headers={"Retry-After": str(wait)})
    with db() as database:
        password = body.password.encode()
        valid = False
        if len(password) <= 72:
            valid = bcrypt.checkpw(password, user["password_hash"].encode() if user else _DUMMY_HASH) and user is not None
        if not valid:
            user_login_throttle.failure(client, account)
            logger.warning("Failed learner login from %s", client)
            raise error(401, "invalid_credentials", "Wrong email/username or password")
        user_login_throttle.success(client, account)
        result = public_user(user, database)
    issue_session(response, user["id"], user["token_version"])
    return result


@router.post("/logout")
def logout(request: Request, response: Response):
    revoke_current_session(request)  # the cookie stops working on the server, not only in this browser
    clear_cookie(response)
    return {"ok": True}


@router.get("/me")
def me(user: sqlite3.Row = Depends(current_user)):
    with db() as database:
        return public_user(user, database)

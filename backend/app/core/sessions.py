"""Learner sessions: a signed token in an httpOnly cookie, backed by a database row.

* The token is a HS256 JWT {sub: user id, sid: session id, ver: token_version}.
* Every session has a row in user_sessions. Logout deletes that row, and a
  password change deletes all rows of the user, so a copied cookie stops
  working immediately on the server, not only in the browser.
* The cookie is httpOnly (JavaScript cannot read it) and SameSite=Strict.
* State-changing requests must also carry `X-Requested-With: fetch`
  (see app.main.csrf_guard), which a cross-site form cannot send.
"""
from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, Request, Response

from app.core.config import cookie_secure, session_days, session_secret
from app.db import db

COOKIE_NAME = "jlp_session"
TOKEN_AUDIENCE = "japanese-learning-user"
ALGORITHM = "HS256"
CSRF_HEADER = "x-requested-with"
CSRF_VALUE = "fetch"


def issue_session(response: Response, user_id: int, token_version: int) -> None:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=session_days())
    session_id = secrets.token_urlsafe(24)
    with db() as database:
        database.execute("DELETE FROM user_sessions WHERE expires_at < ?", (now.isoformat(),))  # housekeeping
        database.execute("INSERT INTO user_sessions (id, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                         (session_id, user_id, now.isoformat(), expires.isoformat()))
        database.commit()
    token = jwt.encode({"sub": str(user_id), "sid": session_id, "ver": token_version, "aud": TOKEN_AUDIENCE,
                        "iat": now, "exp": expires}, session_secret(), algorithm=ALGORITHM)
    response.set_cookie(COOKIE_NAME, token, max_age=session_days() * 86400, httponly=True,
                        secure=cookie_secure(), samesite="strict", path="/")


def clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=cookie_secure(), samesite="strict")


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail={"code": "not_authenticated", "message": "Please sign in"})


def _payload(request: Request) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        return jwt.decode(token, session_secret(), algorithms=[ALGORITHM], audience=TOKEN_AUDIENCE,
                          options={"require": ["exp", "sub", "sid", "ver"]})
    except jwt.PyJWTError:
        return None


def revoke_current_session(request: Request) -> None:
    payload = _payload(request)
    if payload:
        with db() as database:
            database.execute("DELETE FROM user_sessions WHERE id = ?", (str(payload["sid"]),))
            database.commit()


def revoke_all_sessions(user_id: int) -> None:
    with db() as database:
        database.execute("DELETE FROM user_sessions WHERE user_id = ?", (user_id,))
        database.commit()


def current_user(request: Request) -> sqlite3.Row:
    payload = _payload(request)
    if payload is None:
        raise _unauthorized()
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as error:
        raise _unauthorized() from error
    now = datetime.now(timezone.utc).isoformat()
    with db() as database:
        user = database.execute(
            """SELECT u.* FROM users u JOIN user_sessions s ON s.user_id = u.id
            WHERE u.id = ? AND s.id = ? AND s.expires_at > ?""", (user_id, str(payload["sid"]), now)).fetchone()
    if user is None or user["token_version"] != payload["ver"]:
        raise _unauthorized()
    return user


def current_user_id(request: Request) -> str:
    """Id under which the signed-in learner's progress is stored (TEXT column)."""
    return str(current_user(request)["id"])

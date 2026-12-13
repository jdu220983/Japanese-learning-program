"""Learner sessions: signed token in an httpOnly cookie.

* The token is a HS256 JWT {sub: user id, ver: token_version}. Changing the
  password increments token_version, which invalidates every older session.
* The cookie is httpOnly (JavaScript cannot read it) and SameSite=Strict.
* State-changing requests must also carry the header `X-Requested-With: fetch`
  (see app.main.csrf_guard), which a cross-site form cannot send.
"""
from __future__ import annotations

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
    token = jwt.encode({"sub": str(user_id), "ver": token_version, "aud": TOKEN_AUDIENCE, "iat": now, "exp": expires},
                       session_secret(), algorithm=ALGORITHM)
    response.set_cookie(COOKIE_NAME, token, max_age=session_days() * 86400, httponly=True,
                        secure=cookie_secure(), samesite="strict", path="/")


def clear_session(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=cookie_secure(), samesite="strict")


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail={"code": "not_authenticated", "message": "Please sign in"})


def current_user(request: Request) -> sqlite3.Row:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise _unauthorized()
    try:
        payload = jwt.decode(token, session_secret(), algorithms=[ALGORITHM], audience=TOKEN_AUDIENCE,
                             options={"require": ["exp", "sub", "ver"]})
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError) as error:
        raise _unauthorized() from error
    with db() as database:
        user = database.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None or user["token_version"] != payload["ver"]:
        raise _unauthorized()
    return user


def current_user_id(request: Request) -> str:
    """Id under which the signed-in learner's progress is stored (TEXT column)."""
    return str(current_user(request)["id"])

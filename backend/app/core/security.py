"""Administrator authentication, login throttling and the current-user dependency."""
from __future__ import annotations

import hmac
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Header, HTTPException, Request

from app.core.config import MIN_SECRET_LENGTH, WEAK_SECRETS, admin_token_hours

logger = logging.getLogger("app.security")

TOKEN_ALGORITHM = "HS256"
TOKEN_AUDIENCE = "japanese-learning-admin"

# A valid bcrypt hash used when the username is wrong, so a failed login takes
# the same time whether or not the username exists.
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password-for-timing", bcrypt.gensalt(rounds=12))


class AdminConfig:
    def __init__(self, username: str, password_hash: bytes, secret: str):
        self.username = username
        self.password_hash = password_hash
        self.secret = secret


def _admin_config() -> AdminConfig:
    username = os.getenv("ADMIN_USERNAME", "").strip()
    password_hash = os.getenv("ADMIN_PASSWORD_HASH", "").strip()
    secret = os.getenv("ADMIN_JWT_SECRET", "")
    if os.getenv("ADMIN_PASSWORD") and not password_hash:
        logger.error("ADMIN_PASSWORD (plain text) is no longer accepted; set ADMIN_PASSWORD_HASH instead")
    if not username or not password_hash or not secret:
        raise HTTPException(status_code=503, detail="Admin authentication is not configured")
    if len(secret) < MIN_SECRET_LENGTH or secret.lower() in WEAK_SECRETS:
        logger.error("ADMIN_JWT_SECRET is too weak; use at least %d random characters", MIN_SECRET_LENGTH)
        raise HTTPException(status_code=503, detail="Admin authentication is not configured securely")
    if not password_hash.startswith(("$2a$", "$2b$", "$2y$")):
        logger.error("ADMIN_PASSWORD_HASH is not a bcrypt hash")
        raise HTTPException(status_code=503, detail="Admin authentication is not configured securely")
    return AdminConfig(username, password_hash.encode(), secret)


def hash_password(password: str) -> str:
    if len(password.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes for bcrypt")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def _check_password(password: str, password_hash: bytes) -> bool:
    encoded = password.encode()
    if len(encoded) > 72:
        bcrypt.checkpw(b"x", _DUMMY_HASH)
        return False
    try:
        return bcrypt.checkpw(encoded, password_hash)
    except ValueError:
        return False


class LoginThrottle:
    """Per-client limit on failed admin logins (in memory, one process).

    After MAX_FAILURES failed attempts inside WINDOW seconds the client is
    blocked for LOCKOUT seconds. Successful login clears the counter.
    """

    MAX_FAILURES = 5
    WINDOW = 15 * 60
    LOCKOUT = 15 * 60

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = {}
        self._blocked_until: dict[str, float] = {}
        self._lock = threading.Lock()

    def retry_after(self, key: str) -> int:
        with self._lock:
            until = self._blocked_until.get(key, 0)
            remaining = until - time.monotonic()
            if remaining <= 0:
                self._blocked_until.pop(key, None)
                return 0
            return int(remaining) + 1

    def failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            recent = [moment for moment in self._failures.get(key, []) if now - moment < self.WINDOW]
            recent.append(now)
            if len(recent) >= self.MAX_FAILURES:
                self._blocked_until[key] = now + self.LOCKOUT
                recent = []
            self._failures[key] = recent
            if len(self._failures) > 10_000:  # keep memory bounded
                self._failures = {k: v for k, v in self._failures.items() if v and now - v[-1] < self.WINDOW}

    def success(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
            self._blocked_until.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()
            self._blocked_until.clear()


login_throttle = LoginThrottle()


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def authenticate_admin(username: str, password: str, request: Request) -> dict:
    key = client_key(request)
    wait = login_throttle.retry_after(key)
    if wait:
        raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.",
                            headers={"Retry-After": str(wait)})
    config = _admin_config()
    username_ok = hmac.compare_digest(username.encode(), config.username.encode())
    password_ok = _check_password(password, config.password_hash if username_ok else _DUMMY_HASH)
    if not (username_ok and password_ok):
        login_throttle.failure(key)
        logger.warning("Failed administrator login from %s", key)
        raise HTTPException(status_code=401, detail="Invalid administrator credentials")
    login_throttle.success(key)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=admin_token_hours())
    token = jwt.encode({"sub": config.username, "role": "admin", "aud": TOKEN_AUDIENCE, "iat": now, "exp": expires},
                       config.secret, algorithm=TOKEN_ALGORITHM)
    return {"access_token": token, "token_type": "bearer", "expires_at": expires.isoformat()}


async def require_admin(authorization: str | None = Header(default=None)) -> None:
    config = _admin_config()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Administrator login required")
    try:
        payload = jwt.decode(authorization.removeprefix("Bearer "), config.secret,
                             algorithms=[TOKEN_ALGORITHM], audience=TOKEN_AUDIENCE,
                             options={"require": ["exp", "sub", "role"]})
    except jwt.PyJWTError as error:
        raise HTTPException(status_code=401, detail="Invalid or expired administrator session") from error
    if payload.get("role") != "admin" or payload.get("sub") != config.username:
        raise HTTPException(status_code=403, detail="Administrator authorization required")

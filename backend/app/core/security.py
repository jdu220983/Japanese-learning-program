"""Administrator authentication, login throttling and the current-user dependency."""
from __future__ import annotations

import hmac
import logging
import os
import secrets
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
    """Sliding-window failure counter (in memory, one process).

    After `max_failures` failed attempts within `window` seconds the key is
    blocked for `lockout` seconds. Every instance counts its own keys.
    """

    def __init__(self, max_failures: int = 5, window: int = 15 * 60, lockout: int = 15 * 60) -> None:
        self.max_failures = max_failures
        self.window = window
        self.lockout = lockout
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
            recent = [moment for moment in self._failures.get(key, []) if now - moment < self.window]
            recent.append(now)
            if len(recent) >= self.max_failures:
                self._blocked_until[key] = now + self.lockout
                recent = []
            self._failures[key] = recent
            if len(self._failures) > 10_000:  # keep memory bounded
                self._failures = {k: v for k, v in self._failures.items() if v and now - v[-1] < self.window}

    def success(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
            self._blocked_until.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()
            self._blocked_until.clear()


class AttemptGuard:
    """Brute-force protection for one kind of credential check.

    Three independent limits apply at the same time:
      * client + account pair: 5 failures   (normal typos of one person)
      * account, from anywhere: 20 failures  (distributed guessing of one account)
      * client, any account:    50 failures  (one client spraying many accounts)
    A successful check clears only the counters of *that* account, so logging in
    to your own account can no longer reset the counter for someone else's.
    """

    def __init__(self, pair_limit: int = 5, account_limit: int = 20, client_limit: int = 50) -> None:
        self.pair = LoginThrottle(pair_limit)
        self.account = LoginThrottle(account_limit)
        self.client = LoginThrottle(client_limit)

    def _keys(self, client: str, account: str):
        return ((self.pair, f"{client}|{account}"), (self.account, account), (self.client, client))

    def retry_after(self, client: str, account: str) -> int:
        return max(throttle.retry_after(key) for throttle, key in self._keys(client, account))

    def failure(self, client: str, account: str) -> None:
        for throttle, key in self._keys(client, account):
            throttle.failure(key)

    def success(self, client: str, account: str) -> None:
        self.pair.success(f"{client}|{account}")
        self.account.success(account)

    def reset(self) -> None:
        for throttle in (self.pair, self.account, self.client):
            throttle.reset()


login_throttle = AttemptGuard()  # administrator login


def _trusted_proxies() -> set[str]:
    return {item.strip() for item in os.getenv("TRUSTED_PROXIES", "127.0.0.1,::1").split(",") if item.strip()}


def client_key(request: Request) -> str:
    """Address of the real client.

    X-Forwarded-For is used only when the direct peer is a trusted proxy (by
    default the local Vite dev proxy), so remote clients cannot forge it.
    """
    peer = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and peer in _trusted_proxies():
        trusted = _trusted_proxies()
        for address in reversed([part.strip() for part in forwarded.split(",") if part.strip()]):
            if address not in trusted:
                return address[:64]
    return peer


def authenticate_admin(username: str, password: str, request: Request) -> dict:
    key = client_key(request)
    wait = login_throttle.retry_after(key, "admin")
    if wait:
        raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.",
                            headers={"Retry-After": str(wait)})
    config = _admin_config()
    username_ok = hmac.compare_digest(username.encode(), config.username.encode())
    password_ok = _check_password(password, config.password_hash if username_ok else _DUMMY_HASH)
    if not (username_ok and password_ok):
        login_throttle.failure(key, "admin")
        logger.warning("Failed administrator login from %s", key)
        raise HTTPException(status_code=401, detail="Invalid administrator credentials")
    login_throttle.success(key, "admin")
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=admin_token_hours())
    token = jwt.encode({"sub": config.username, "role": "admin", "aud": TOKEN_AUDIENCE, "iat": now, "exp": expires,
                        "jti": secrets.token_urlsafe(16)},
                       config.secret, algorithm=TOKEN_ALGORITHM)
    return {"access_token": token, "token_type": "bearer", "expires_at": expires.isoformat()}


class RevokedTokens:
    """Ids (jti) of administrator tokens that were signed out before they expired.

    Kept in memory until the token's own expiry, so the set stays small. Like the
    login throttle it is per process: with several workers, use a shared store.
    """

    def __init__(self) -> None:
        self._until: dict[str, float] = {}
        self._lock = threading.Lock()

    def revoke(self, jti: str, expires_at: float) -> None:
        now = time.time()
        with self._lock:
            self._until = {key: until for key, until in self._until.items() if until > now}
            self._until[jti] = expires_at

    def is_revoked(self, jti: str) -> bool:
        with self._lock:
            until = self._until.get(jti)
        return until is not None and until > time.time()

    def reset(self) -> None:
        with self._lock:
            self._until.clear()


revoked_admin_tokens = RevokedTokens()


def revoke_admin_token(payload: dict) -> None:
    revoked_admin_tokens.revoke(str(payload["jti"]), float(payload["exp"]))


async def require_admin(authorization: str | None = Header(default=None)) -> dict:
    config = _admin_config()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Administrator login required")
    try:
        payload = jwt.decode(authorization.removeprefix("Bearer "), config.secret,
                             algorithms=[TOKEN_ALGORITHM], audience=TOKEN_AUDIENCE,
                             options={"require": ["exp", "sub", "role", "jti"]})
    except jwt.PyJWTError as error:
        raise HTTPException(status_code=401, detail="Invalid or expired administrator session") from error
    if payload.get("role") != "admin" or payload.get("sub") != config.username:
        raise HTTPException(status_code=403, detail="Administrator authorization required")
    if revoked_admin_tokens.is_revoked(str(payload["jti"])):
        raise HTTPException(status_code=401, detail="Administrator session has ended")
    return payload

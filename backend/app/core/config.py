"""Runtime configuration read from environment variables (and backend/.env)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"

# Values that must never be accepted as a secret, whatever .env says.
WEAK_SECRETS = {"change_me", "changeme", "secret", "superadmmin123", "password", "admin"}
MIN_SECRET_LENGTH = 32


def is_production() -> bool:
    """APP_ENV=production switches every security-relevant default to its safe value."""
    return os.getenv("APP_ENV", "development").strip().lower() == "production"


def db_path() -> Path:
    custom = os.getenv("LEARNING_DB_PATH")
    return Path(custom) if custom else BACKEND_DIR / "data" / "learning.db"


def cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]


def api_docs_enabled() -> bool:
    return os.getenv("ENABLE_API_DOCS", "false" if is_production() else "true").lower() in {"1", "true", "yes"}


def admin_token_hours() -> int:
    try:
        return max(1, min(24, int(os.getenv("ADMIN_TOKEN_HOURS", "8"))))
    except ValueError:
        return 8


def session_secret() -> str:
    """Secret for learner session tokens.

    Uses USER_JWT_SECRET when set; otherwise a random secret is generated once and
    stored next to the database (backend/data/, ignored by Git), so sessions survive
    restarts without any manual setup.
    """
    configured = os.getenv("USER_JWT_SECRET", "")
    if not configured and is_production():
        raise RuntimeError("USER_JWT_SECRET must be set when APP_ENV=production")
    if configured:
        if len(configured) < MIN_SECRET_LENGTH or configured.lower() in WEAK_SECRETS:
            raise RuntimeError("USER_JWT_SECRET is too weak; use at least 32 random characters")
        return configured
    path = db_path().parent / ".session_secret"
    if path.exists():
        return path.read_text(encoding="ascii").strip()
    import secrets

    path.parent.mkdir(parents=True, exist_ok=True)
    value = secrets.token_urlsafe(48)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:  # created by another worker at the same moment
        return path.read_text(encoding="ascii").strip()
    with os.fdopen(fd, "w", encoding="ascii") as handle:
        handle.write(value)
    return value


def session_days() -> int:
    try:
        return max(1, min(90, int(os.getenv("SESSION_DAYS", "14"))))
    except ValueError:
        return 14


def cookie_secure() -> bool:
    """Send the session cookie over HTTPS only (enable in production)."""
    if is_production():
        return True  # never send the session cookie over plain HTTP in production
    return os.getenv("COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}


def migrate_demo_progress() -> bool:
    """Give progress saved before accounts existed (user 'demo_user') to the first account.

    Useful once on an existing development database; off in production.
    """
    default = "false" if is_production() else "true"
    return os.getenv("MIGRATE_DEMO_PROGRESS", default).lower() in {"1", "true", "yes"}


MAX_REQUEST_BYTES = 1024 * 1024  # JSON bodies; avatar/image uploads have their own limit

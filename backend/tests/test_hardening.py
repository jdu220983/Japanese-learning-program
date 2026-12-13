"""Regression tests for the findings of the final audit (H1, M1-M6, L1, L7, L19)."""
from __future__ import annotations

import sqlite3

import pytest

from conftest import TEST_DB, USER_PASSWORD, new_client, register


def login(c, who, password):
    return c.post("/api/v1/auth/login", json={"login": who, "password": password})


# H1: logging in to your own account no longer resets the counter for someone else's
def test_own_login_does_not_reset_victim_counter(client):
    with new_client() as attacker:
        register(attacker, "attacker@example.com")
        codes = []
        for round_ in range(3):
            for guess in range(4):
                codes.append(login(attacker, "first@example.com", f"guess-{round_}-{guess}").status_code)
            assert login(attacker, "attacker@example.com", USER_PASSWORD).status_code == 200
        assert 429 in codes, codes
        assert codes.index(429) == 5  # the 6th wrong guess is blocked


def test_lockout_is_per_account_username_and_email_share_one_counter(client):
    username = client.get("/api/v1/auth/me").json()["username"]
    with new_client() as c:
        for i in range(5):
            login(c, username if i % 2 else "first@example.com", f"wrong-{i}")
        assert login(c, "first@example.com", USER_PASSWORD).status_code == 429


# M1: one client's failures on one account do not lock other accounts or other clients
def test_other_accounts_are_not_locked_out(client):
    with new_client() as c:
        register(c, "second-victim@example.com")
        for i in range(5):
            login(c, "first@example.com", f"wrong-{i}")
        assert login(c, "second-victim@example.com", USER_PASSWORD).status_code == 200


def test_forwarded_for_is_trusted_only_from_trusted_proxy(client, monkeypatch):
    from app.core.security import client_key

    class Req:
        def __init__(self, peer, xff):
            self.client = type("C", (), {"host": peer})()
            self.headers = {"x-forwarded-for": xff} if xff else {}
    monkeypatch.setenv("TRUSTED_PROXIES", "127.0.0.1")
    assert client_key(Req("127.0.0.1", "203.0.113.7")) == "203.0.113.7"          # via the Vite proxy
    assert client_key(Req("198.51.100.9", "203.0.113.7")) == "198.51.100.9"      # forged by a remote client
    assert client_key(Req("127.0.0.1", "10.9.9.9, 127.0.0.1")) == "10.9.9.9"


# M2: logout and password change revoke the session on the server
def test_logout_revokes_copied_cookie(client):
    with new_client() as a, new_client() as thief:
        register(a, "logout@example.com")
        thief.cookies.set("jlp_session", a.cookies.get("jlp_session"))
        assert thief.get("/api/v1/auth/me").status_code == 200
        a.post("/api/v1/auth/logout")
        assert thief.get("/api/v1/auth/me").status_code == 401


def test_password_change_revokes_copied_cookie(client):
    with new_client() as a, new_client() as thief:
        register(a, "revoke@example.com")
        thief.cookies.set("jlp_session", a.cookies.get("jlp_session"))
        a.post("/api/v1/me/password", json={"current_password": USER_PASSWORD, "new_password": "brand-new-9",
                                            "confirm_password": "brand-new-9"})
        assert thief.get("/api/v1/auth/me").status_code == 401
        assert a.get("/api/v1/auth/me").status_code == 200


# M3: wrong "current password" answers are limited
def test_current_password_checks_are_throttled(other_user):
    codes = [other_user.post("/api/v1/me/email", json={"new_email": "z@example.com", "current_password": f"bad-{i}"}).status_code
             for i in range(6)]
    assert codes[:5] == [403] * 5 and codes[5] == 429
    blocked = other_user.post("/api/v1/me/email", json={"new_email": "z@example.com", "current_password": USER_PASSWORD})
    assert blocked.status_code == 429  # even the right password waits until the lockout ends


# M4: oversized bodies are refused before parsing
def test_oversized_json_body_is_rejected(anon):
    big = '{"login":"a","password":"' + "x" * 2_000_000 + '"}'
    assert anon.post("/api/v1/auth/login", content=big, headers={"Content-Type": "application/json"}).status_code == 413


def test_oversized_chunked_body_is_rejected(anon):
    def chunks():
        for _ in range(30):
            yield b"x" * 65536
    response = anon.post("/api/v1/auth/login", content=chunks(), headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_normal_bodies_and_avatar_limit_unchanged(other_user):
    assert other_user.patch("/api/v1/me/profile", json={"display_name": "Still Works"}).status_code == 200
    huge_avatar = b"\x89PNG\r\n\x1a\n" + b"\x00" * (3 * 1024 * 1024)
    assert other_user.put("/api/v1/me/avatar", content=huge_avatar, headers={"Content-Type": "image/png"}).status_code == 413


# M5: production mode forces safe defaults
def test_production_defaults(monkeypatch):
    from app.core import config
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.delenv("ENABLE_API_DOCS", raising=False)
    monkeypatch.delenv("MIGRATE_DEMO_PROGRESS", raising=False)
    assert config.cookie_secure() is True
    assert config.api_docs_enabled() is False
    assert config.migrate_demo_progress() is False
    monkeypatch.delenv("USER_JWT_SECRET")
    with pytest.raises(RuntimeError):
        config.session_secret()


# M6 / L7: migrations are recorded once; WAL is on
def test_migrations_are_recorded_and_idempotent(client):
    from app.db import MIGRATIONS, _open, migrate
    database = _open(TEST_DB)
    try:
        versions = [row[0] for row in database.execute("SELECT version FROM schema_migrations ORDER BY version")]
        assert versions == [version for version, _ in MIGRATIONS]
        assert migrate(database) == []  # nothing left to apply
        assert database.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        database.close()


def test_migration_baseline_keeps_existing_data(tmp_path):
    """An old database (created by the original app, no schema_migrations table) is upgraded in place."""
    from app.db import MIGRATIONS, _open, migrate
    old = tmp_path / "old.db"
    with sqlite3.connect(old) as database:
        database.executescript("""CREATE TABLE lessons (id TEXT PRIMARY KEY, jlpt_level TEXT NOT NULL, lesson_number INTEGER NOT NULL,
            category TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL, estimated_duration INTEGER NOT NULL,
            content TEXT NOT NULL DEFAULT '{}', published INTEGER NOT NULL DEFAULT 1);
            CREATE TABLE lesson_progress (user_id TEXT NOT NULL, lesson_id TEXT NOT NULL, status TEXT NOT NULL,
            last_position INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL, PRIMARY KEY(user_id, lesson_id));
            INSERT INTO lessons VALUES ('x', 'n5', 1, 'grammar', 'T', 'D', 10, '{}', 1);
            INSERT INTO lesson_progress VALUES ('demo_user', 'x', 'completed', 0, '2026-01-01');""")
    database = _open(old)
    try:
        assert migrate(database) == [version for version, _ in MIGRATIONS]
        assert database.execute("SELECT COUNT(*) FROM lesson_progress").fetchone()[0] == 1
        assert database.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 1
        assert database.execute("SELECT name FROM sqlite_master WHERE name = 'user_sessions'").fetchone()
    finally:
        database.close()


# L1: registrations per client are limited
def test_registration_rate_limit(anon):
    codes = [register(anon, f"bulk{i}@example.com").status_code for i in range(11)]
    assert codes[:10] == [201] * 10 and codes[10] == 429

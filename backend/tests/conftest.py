"""Test setup: every test session uses its own temporary SQLite file.

The real database (backend/data/learning.db) is never opened by the tests.
"""
from __future__ import annotations

import os
import secrets
import sys
import tempfile
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

_TMP = tempfile.mkdtemp(prefix="jlp-tests-")
TEST_DB = Path(_TMP) / "test.db"
ADMIN_USERNAME = "test-admin"
ADMIN_PASSWORD = secrets.token_urlsafe(16)

os.environ["LEARNING_DB_PATH"] = str(TEST_DB)
os.environ["ADMIN_USERNAME"] = ADMIN_USERNAME
os.environ["ADMIN_JWT_SECRET"] = secrets.token_urlsafe(48)
os.environ["USER_JWT_SECRET"] = secrets.token_urlsafe(48)
os.environ.pop("ADMIN_PASSWORD", None)

import bcrypt  # noqa: E402

os.environ["ADMIN_PASSWORD_HASH"] = bcrypt.hashpw(ADMIN_PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()

from fastapi.testclient import TestClient  # noqa: E402

from app.api.routes.auth import registration_limiter, user_login_throttle  # noqa: E402
from app.api.routes.profile import current_password_guard  # noqa: E402
from app.core.security import login_throttle  # noqa: E402
from app.main import app  # noqa: E402


CSRF = {"X-Requested-With": "fetch"}
USER_PASSWORD = "learner-pass-1"


def new_client() -> TestClient:
    return TestClient(app, headers=CSRF)


def register(test_client: TestClient, email: str, name: str = "Test Learner"):
    return test_client.post("/api/v1/auth/register", json={"display_name": name, "email": email,
                                                            "password": USER_PASSWORD, "study_level": "Beginner"})


@pytest.fixture(scope="session")
def client():
    """Signed-in learner #1 (the first account, which also receives old demo_user progress)."""
    assert "data" not in TEST_DB.parts[-2:], "tests must not use the real database"
    with new_client() as test_client:
        # progress saved before accounts existed (shared demo profile)
        import sqlite3
        with sqlite3.connect(TEST_DB) as database:
            database.execute("INSERT INTO lesson_progress VALUES ('demo_user', 'n5-grammar-3', 'completed', 0, '2026-01-01')")
        response = register(test_client, "first@example.com", "First Learner")
        assert response.status_code == 201, response.text
        yield test_client


@pytest.fixture()
def anon(client):
    with new_client() as test_client:
        yield test_client


@pytest.fixture()
def other_user(client):
    with new_client() as test_client:
        response = register(test_client, f"user{secrets.token_hex(4)}@example.com", "Other Learner")
        assert response.status_code == 201, response.text
        yield test_client


@pytest.fixture(autouse=True)
def _reset_throttle():
    guards = (login_throttle, user_login_throttle, registration_limiter, current_password_guard)
    for guard in guards:
        guard.reset()
    yield
    for guard in guards:
        guard.reset()


@pytest.fixture()
def admin_headers(client):
    response = client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}

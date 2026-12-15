"""Admin sign-out revokes the token on the server; API responses carry hardening headers."""
from __future__ import annotations

import os
import time

import jwt

from conftest import ADMIN_USERNAME


def test_admin_logout_revokes_token(client, admin_headers):
    assert client.get("/api/v1/admin/summary", headers=admin_headers).status_code == 200
    assert client.post("/api/v1/admin/logout", headers=admin_headers).status_code == 204
    # the same token no longer works anywhere, even before it expires
    assert client.get("/api/v1/admin/summary", headers=admin_headers).status_code == 401


def test_logout_of_one_admin_session_keeps_others(client, admin_headers):
    from conftest import ADMIN_PASSWORD
    other = client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}).json()["access_token"]
    client.post("/api/v1/admin/logout", headers=admin_headers)
    assert client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {other}"}).status_code == 200


def test_admin_token_without_jti_is_rejected(client):
    token = jwt.encode({"sub": ADMIN_USERNAME, "role": "admin", "aud": "japanese-learning-admin",
                        "exp": int(time.time()) + 600}, os.environ["ADMIN_JWT_SECRET"], algorithm="HS256")
    assert client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_logout_requires_a_valid_token(client):
    assert client.post("/api/v1/admin/logout").status_code == 401


def test_api_security_headers(client):
    headers = client.get("/api/v1/tests").headers  # 401 for anonymous, headers must still be there
    assert headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert "camera=()" in headers["Permissions-Policy"]
    assert "Strict-Transport-Security" not in headers  # only with APP_ENV=production

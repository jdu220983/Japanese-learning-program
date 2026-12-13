from __future__ import annotations

import sqlite3
import struct
import zlib

from conftest import TEST_DB, USER_PASSWORD, new_client, register


def png(width: int = 2, height: int = 2) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\x00" + b"\x00\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


JPEG = bytes.fromhex("ffd8ffe000104a46494600010100000100010000ffc0000b080010002001011100ffd9")  # 32x16 header


# ---------- registration and sign-in ----------

def test_demo_progress_moves_to_first_account(client):
    assert client.get("/api/v1/lessons/n5-grammar-3").json()["status"] == "completed"
    with sqlite3.connect(TEST_DB) as database:
        assert database.execute("SELECT COUNT(*) FROM lesson_progress WHERE user_id = 'demo_user'").fetchone()[0] == 0


def test_password_is_stored_as_bcrypt_hash(client):
    with sqlite3.connect(TEST_DB) as database:
        stored = database.execute("SELECT password_hash FROM users WHERE email = 'first@example.com'").fetchone()[0]
    assert stored.startswith("$2b$") and USER_PASSWORD not in stored


def test_session_cookie_is_http_only(client):
    with new_client() as c:
        response = register(c, "cookie@example.com")
        cookie = response.headers["set-cookie"].lower()
        assert "httponly" in cookie and "samesite=strict" in cookie


def test_register_validation(anon):
    bad = [
        {"display_name": "A", "email": "a@b.co", "password": "abc12345"},
        {"display_name": "Abc", "email": "not-an-email", "password": "abc12345"},
        {"display_name": "Abc", "email": "a@b.co", "password": "short1"},
        {"display_name": "Abc", "email": "a@b.co", "password": "onlyletters"},
    ]
    for body in bad:
        assert anon.post("/api/v1/auth/register", json=body).status_code == 422
    assert register(anon, "FIRST@example.com").status_code == 409  # case-insensitive duplicate


def test_login_logout_and_me(anon):
    assert anon.get("/api/v1/auth/me").status_code == 401
    assert anon.post("/api/v1/auth/login", json={"login": "first@example.com", "password": "wrong-pass-1"}).status_code == 401
    me = anon.post("/api/v1/auth/login", json={"login": "First@Example.com", "password": USER_PASSWORD}).json()
    assert me["email"] == "first@example.com" and me["settings"]["theme"] == "system"
    assert anon.post("/api/v1/auth/login", json={"login": me["username"], "password": USER_PASSWORD}).status_code == 200
    assert anon.get("/api/v1/auth/me").status_code == 200
    anon.post("/api/v1/auth/logout")
    assert anon.get("/api/v1/auth/me").status_code == 401


def test_login_brute_force_lockout(anon):
    for _ in range(5):
        anon.post("/api/v1/auth/login", json={"login": "first@example.com", "password": "wrong-pass-1"})
    assert anon.post("/api/v1/auth/login", json={"login": "first@example.com", "password": USER_PASSWORD}).status_code == 429


def test_forged_session_cookie_is_rejected(anon):
    anon.cookies.set("jlp_session", "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIiwidmVyIjowfQ.")
    assert anon.get("/api/v1/auth/me").status_code == 401


# ---------- profile ----------

def test_update_username_and_display_name(other_user, client):
    updated = other_user.patch("/api/v1/me/profile", json={"username": "new_name.1", "display_name": "  New   Name "}).json()
    assert updated["username"] == "new_name.1" and updated["display_name"] == "New Name"
    taken = client.get("/api/v1/auth/me").json()["username"]
    assert other_user.patch("/api/v1/me/profile", json={"username": taken.upper()}).status_code == 409
    assert other_user.patch("/api/v1/me/profile", json={"username": "a b"}).status_code == 422


def test_change_email_requires_current_password(other_user):
    assert other_user.post("/api/v1/me/email", json={"new_email": "x1@example.com", "current_password": "nope-1234"}).status_code == 403
    assert other_user.post("/api/v1/me/email", json={"new_email": "first@example.com", "current_password": USER_PASSWORD}).status_code == 409
    assert other_user.post("/api/v1/me/email", json={"new_email": "Changed@Example.com", "current_password": USER_PASSWORD}).json()["email"] == "changed@example.com"


def test_change_password_flow_and_other_sessions_are_signed_out(client):
    with new_client() as a, new_client() as b:
        register(a, "pw@example.com")
        b.post("/api/v1/auth/login", json={"login": "pw@example.com", "password": USER_PASSWORD})
        assert a.post("/api/v1/me/password", json={"current_password": "bad-pass-1", "new_password": "new-pass-22",
                                                   "confirm_password": "new-pass-22"}).status_code == 403
        assert a.post("/api/v1/me/password", json={"current_password": USER_PASSWORD, "new_password": "new-pass-22",
                                                   "confirm_password": "other-pass-22"}).status_code == 422
        assert a.post("/api/v1/me/password", json={"current_password": USER_PASSWORD, "new_password": "new-pass-22",
                                                   "confirm_password": "new-pass-22"}).status_code == 200
        assert a.get("/api/v1/auth/me").status_code == 200      # this device gets a fresh session
        assert b.get("/api/v1/auth/me").status_code == 401      # other devices are signed out
        assert b.post("/api/v1/auth/login", json={"login": "pw@example.com", "password": USER_PASSWORD}).status_code == 401
        assert b.post("/api/v1/auth/login", json={"login": "pw@example.com", "password": "new-pass-22"}).status_code == 200


def test_settings_persist_across_sign_in(client):
    saved = client.patch("/api/v1/me/settings", json={"language": "ru", "theme": "dark", "notifications": False,
                                                      "timezone_offset_minutes": 300}).json()
    assert saved["language"] == "ru" and saved["theme"] == "dark" and saved["notifications"] is False
    assert client.patch("/api/v1/me/settings", json={"theme": "neon"}).status_code == 422
    with new_client() as again:
        me = again.post("/api/v1/auth/login", json={"login": "first@example.com", "password": USER_PASSWORD}).json()
        assert me["settings"]["language"] == "ru" and me["settings"]["theme"] == "dark"


# ---------- avatar ----------

def test_avatar_upload_replace_and_delete(other_user, anon):
    first = other_user.put("/api/v1/me/avatar", content=png(), headers={"Content-Type": "image/png"})
    assert first.status_code == 200
    url = first.json()["avatar_url"]
    image = anon.get(url)
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"
    assert "sandbox" in image.headers["content-security-policy"]
    second = other_user.put("/api/v1/me/avatar", content=JPEG, headers={"Content-Type": "image/jpeg"}).json()["avatar_url"]
    assert second != url and anon.get(url).status_code == 404
    assert other_user.get("/api/v1/auth/me").json()["avatar_url"] == second
    other_user.delete("/api/v1/me/avatar")
    assert other_user.get("/api/v1/auth/me").json()["avatar_url"] is None


def test_avatar_validation(other_user):
    def put(data, mime):
        return other_user.put("/api/v1/me/avatar", content=data, headers={"Content-Type": mime}).status_code
    assert put(b"<svg xmlns='http://www.w3.org/2000/svg'/>", "image/svg+xml") == 415
    assert put(b"GIF89a....", "image/gif") == 415
    assert put(b"<html>not an image</html>", "image/png") == 415          # spoofed content type
    assert put(JPEG, "image/png") == 415                                    # wrong declared type
    assert put(png() + b"\x00" * (2 * 1024 * 1024), "image/png") == 413     # over 2 MB
    assert put(png(5000, 1), "image/png") == 422                             # absurd dimensions
    assert put(b"", "image/png") == 400


def test_avatar_requires_sign_in(anon):
    assert anon.put("/api/v1/me/avatar", content=png(), headers={"Content-Type": "image/png"}).status_code == 401


# ---------- tests and statistics ----------

def test_tests_are_graded_on_server(other_user):
    tests = other_user.get("/api/v1/tests").json()
    assert tests[0]["id"] == "n5-reading-1" and tests[0]["attempts"] == 0
    detail = other_user.get("/api/v1/tests/n5-reading-1").json()
    assert all("answer" not in q for q in detail["questions"])                 # answers are not leaked
    assert other_user.post("/api/v1/tests/n5-reading-1/attempts", json={"answers": [0]}).status_code == 422
    result = other_user.post("/api/v1/tests/n5-reading-1/attempts", json={"answers": [0, 0, 1, 1, None], "seconds": 90}).json()
    assert result["correct"] == 3 and result["total"] == 5 and result["percentage"] == 60
    assert other_user.get("/api/v1/tests").json()[0]["best_percentage"] == 60


def test_stats_are_per_level_and_per_user(other_user):
    empty = other_user.get("/api/v1/me/stats").json()
    assert [level["level"] for level in empty["levels"]] == ["n5", "n4", "n3", "n2", "n1"]
    assert empty["streak"] == 0 and empty["levels"][0]["words"]["completed"] == 0
    other_user.patch("/api/v1/vocabulary/items/n5-vocab-1-ohayou/progress", json={"learned": True})
    other_user.patch("/api/v1/vocabulary/items/n5-vocab-1-ohayou/progress", json={"learned": True})  # no double count
    other_user.patch("/api/v1/lessons/n4-grammar-1/progress", json={"status": "completed"})
    other_user.post("/api/v1/tests/n5-reading-1/attempts", json={"answers": [0, 0, 1, 0, 2], "seconds": 120})
    stats = other_user.get("/api/v1/me/stats").json()
    n5, n4 = stats["levels"][0], stats["levels"][1]
    assert n5["words"]["completed"] == 1 and n5["tests"] == {"passed": 1, "attempts": 1, "accuracy": 100}
    assert n5["study_seconds"] == 120 and n4["lessons"]["completed"] == 1 and n4["grammar"]["completed"] == 1
    assert stats["streak"] == 1 and stats["today"]["words_learned"] == 1 and stats["today"]["tests_completed"] == 1
    assert stats["daily_activity"][-1]["events"] == 3
    assert {e["kind"] for e in stats["recent"]} == {"word_learned", "lesson_completed", "test_completed"}


def test_user_cannot_read_another_users_stats(client, other_user):
    other_user.patch("/api/v1/lessons/n3-grammar-1/progress", json={"status": "completed"})
    mine = client.get("/api/v1/me/stats").json()
    assert mine["levels"][2]["grammar"]["completed"] == 0


def test_legacy_progress_report_uses_real_answers(other_user):
    empty = other_user.get("/api/v1/progress").json()
    assert empty["answers"]["available"] is False and empty["study_time"]["available"] is False
    other_user.post("/api/v1/tests/n5-reading-1/attempts", json={"answers": [0, 1, None, 0, 2], "seconds": 60})
    data = other_user.get("/api/v1/progress").json()
    assert data["answers"] == {"available": True, "correct": 3, "incorrect": 1, "skipped": 1, "attempted": 5, "accuracy": 60}
    assert data["study_time"] == {"available": True, "seconds": 60, "average_session_seconds": 60}

from __future__ import annotations

import os
import time

import jwt
import pytest

from conftest import ADMIN_PASSWORD, ADMIN_USERNAME, TEST_DB


# ---------- public learning API ----------

def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_lessons_list_and_detail(client, other_user):
    lessons = other_user.get("/api/v1/lessons").json()
    assert len(lessons) == 23
    assert all(lesson["status"] == "not_started" for lesson in lessons)
    detail = client.get("/api/v1/lessons/n5-grammar-1").json()
    assert detail["content"]["structure"] == "Noun + です"
    assert client.get("/api/v1/lessons/does-not-exist").status_code == 404


def test_lessons_filters(client):
    assert {l["category"] for l in client.get("/api/v1/lessons?category=kanji").json()} == {"kanji"}
    assert {l["jlpt_level"] for l in client.get("/api/v1/lessons?level=N4").json()} == {"n4"}
    assert [l["id"] for l in client.get("/api/v1/lessons?search=Demonstratives").json()] == ["n5-grammar-4"]


def test_search_wildcards_are_literal(client):
    # "%" and "_" used to match everything.
    assert client.get("/api/v1/lessons?search=%25").json() == []
    assert client.get("/api/v1/lessons?search=_").json() == []


def test_sql_injection_payloads_are_harmless(client):
    for payload in ["' OR 1=1 --", "\"; DROP TABLE lessons; --", "n5' UNION SELECT * FROM lessons --"]:
        assert client.get("/api/v1/lessons", params={"search": payload}).json() == []
        response = client.get("/api/v1/lessons", params={"level": payload[:10]})
        assert response.status_code == 403 and response.json()["detail"]["code"] == "level_locked"  # not a level at all
        assert client.get(f"/api/v1/lessons/{payload}").status_code == 404
    assert len(client.get("/api/v1/lessons").json()) == 23  # table intact


def test_lesson_progress_roundtrip(client):
    response = client.patch("/api/v1/lessons/n5-grammar-2/progress", json={"status": "completed", "last_position": 3})
    assert response.status_code == 200
    detail = client.get("/api/v1/lessons/n5-grammar-2").json()
    assert detail["status"] == "completed" and detail["last_position"] == 3
    assert client.patch("/api/v1/lessons/n5-grammar-2/progress", json={"status": "bogus"}).status_code == 422
    assert client.patch("/api/v1/lessons/nope/progress", json={"status": "completed"}).status_code == 404


def test_vocabulary_counts_and_progress(client):
    lessons = {l["id"]: l for l in client.get("/api/v1/vocabulary").json()}
    assert {f"n5-vocab-{n}" for n in range(1, 13)} | {"n4-vocab-1", "n3-vocab-1", "n2-vocab-1", "n1-vocab-1"} <= set(lessons)
    assert lessons["n5-vocab-1"]["total_items"] == 3 and lessons["n5-vocab-1"]["learned_items"] == 0
    assert client.patch("/api/v1/vocabulary/items/n5-vocab-1-ohayou/progress", json={"learned": True}).status_code == 200
    lessons = {l["id"]: l for l in client.get("/api/v1/vocabulary").json()}
    assert lessons["n5-vocab-1"]["learned_items"] == 1
    detail = client.get("/api/v1/vocabulary/n5-vocab-1").json()
    assert detail["learned_items"] == 1 and len(detail["items"]) == 3
    assert client.patch("/api/v1/vocabulary/n5-vocab-1/progress", json={"status": "completed"}).status_code == 200
    filtered = client.get("/api/v1/vocabulary?status=completed").json()
    assert [l["id"] for l in filtered] == ["n5-vocab-1"]
    assert [l["id"] for l in client.get("/api/v1/vocabulary?search=gakusei").json()] == ["n5-vocab-3"]


def test_progress_shape(client):
    data = client.get("/api/v1/progress").json()
    assert set(data) == {"overall", "categories", "levels", "vocabulary", "answers", "study_time", "difficulty", "activity"}
    assert data["categories"]["grammar"]["total"] == 14
    assert data["categories"]["kanji"]["total"] == 9
    assert [level["level"] for level in data["levels"]] == ["n5", "n4", "n3", "n2", "n1"]
    assert data["overall"]["total"] == 14 + 9 + 3  # only vocabulary lessons that contain words count


# ---------- access control between learners ----------

def test_learning_api_requires_sign_in(anon):
    assert anon.get("/api/v1/lessons").status_code == 401
    assert anon.get("/api/v1/progress").status_code == 401
    assert anon.patch("/api/v1/lessons/n5-grammar-1/progress", json={"status": "completed"}).status_code == 401


def test_learners_cannot_see_each_others_progress(client, other_user):
    client.patch("/api/v1/lessons/n5-kanji-3/progress", json={"status": "in_progress"})
    assert client.get("/api/v1/lessons/n5-kanji-3").json()["status"] == "in_progress"
    assert other_user.get("/api/v1/lessons/n5-kanji-3").json()["status"] == "not_started"
    # a user_id parameter does not let anyone read or write somebody else's data
    first_id = str(client.get("/api/v1/auth/me").json()["id"])
    assert other_user.get(f"/api/v1/lessons/n5-kanji-3?user_id={first_id}").json()["status"] == "not_started"
    other_user.patch(f"/api/v1/lessons/n5-kanji-4/progress?user_id={first_id}", json={"status": "completed"})
    assert client.get("/api/v1/lessons/n5-kanji-4").json()["status"] == "not_started"


def test_mutations_without_csrf_header_are_rejected(client):
    response = client.patch("/api/v1/lessons/n5-grammar-1/progress", json={"status": "completed"},
                            headers={"X-Requested-With": ""})
    assert response.status_code == 403


# ---------- content creation requires an administrator ----------

@pytest.mark.parametrize("path,body", [
    ("/api/v1/lessons", {"id": "x-1", "jlpt_level": "n5", "lesson_number": 50, "category": "grammar",
                         "title": "Title", "description": "Desc", "estimated_duration": 10}),
    ("/api/v1/vocabulary", {"id": "v-1", "jlpt_level": "n5", "lesson_number": 50, "title": "Title",
                            "description": "Desc", "estimated_duration": 10, "items": []}),
])
def test_public_create_endpoints_require_admin(client, path, body):
    assert client.post(path, json=body).status_code == 401
    assert client.post(path, json=body, headers={"Authorization": "Bearer forged"}).status_code == 401


def test_admin_create_lesson_works(client, admin_headers):
    body = {"id": "n5-grammar-99", "jlpt_level": "n5", "category": "grammar", "lesson_number": 99,
            "title": "New lesson", "description": "Created in a test"}
    response = client.post("/api/v1/admin/lessons", json=body, headers=admin_headers)
    assert response.status_code == 201, response.text
    assert response.json()["estimated_duration"] == 20
    assert client.post("/api/v1/admin/lessons", json=body, headers=admin_headers).status_code == 409
    assert client.get("/api/v1/lessons/n5-grammar-99").status_code == 200


def test_admin_update_and_soft_delete(client, admin_headers):
    assert client.patch("/api/v1/admin/lessons/n5-kanji-5", json={"title": "Renamed"}, headers=admin_headers).json()["title"] == "Renamed"
    assert client.patch("/api/v1/admin/lessons/n5-kanji-5", json={"lesson_number": 1}, headers=admin_headers).status_code == 409
    assert client.delete("/api/v1/admin/lessons/n5-kanji-5", headers=admin_headers).json()["mode"] == "soft_delete"
    # unpublished lessons are hidden from learners and cannot receive progress
    assert client.get("/api/v1/lessons/n5-kanji-5").status_code == 404
    assert client.patch("/api/v1/lessons/n5-kanji-5/progress", json={"status": "completed"}).status_code == 404
    assert any(l["id"] == "n5-kanji-5" and not l["published"] for l in client.get("/api/v1/admin/lessons", headers=admin_headers).json())
    client.patch("/api/v1/admin/lessons/n5-kanji-5", json={"published": True}, headers=admin_headers)
    assert client.get("/api/v1/lessons/n5-kanji-5").status_code == 200


def test_admin_create_vocabulary(client, admin_headers):
    body = {"id": "n5-vocab-99", "jlpt_level": "n5", "lesson_number": 99, "title": "Test words",
            "description": "Created in a test", "estimated_duration": 10,
            "items": [{"id": "n5-vocab-99-a", "japanese": "犬", "hiragana": "いぬ", "meaning": "it",
                       "example": "犬です。", "example_reading": "いぬです。", "example_translation": "It is a dog."}]}
    assert client.post("/api/v1/vocabulary", json=body, headers=admin_headers).status_code == 201
    bad = dict(body, id="n5-vocab-98", lesson_number=98, items=[{"id": "x"}])
    assert client.post("/api/v1/vocabulary", json=bad, headers=admin_headers).status_code == 422


def test_admin_summary(client, admin_headers):
    summary = client.get("/api/v1/admin/summary", headers=admin_headers).json()
    assert set(summary) == {"grammar_lessons", "kanji_lessons", "vocabulary_lessons", "vocabulary_items",
                            "completed_lesson_records", "completed_vocabulary_records"}


# ---------- admin authentication ----------

def test_admin_endpoints_reject_missing_or_bad_tokens(client):
    assert client.get("/api/v1/admin/summary").status_code == 401
    assert client.get("/api/v1/admin/summary", headers={"Authorization": "Bearer x.y.z"}).status_code == 401
    none_token = jwt.encode({"sub": ADMIN_USERNAME, "role": "admin"}, key=None, algorithm="none")
    assert client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {none_token}"}).status_code == 401


def test_admin_token_signed_with_other_secret_is_rejected(client):
    token = jwt.encode({"sub": ADMIN_USERNAME, "role": "admin", "aud": "japanese-learning-admin",
                        "exp": int(time.time()) + 600}, "x" * 48, algorithm="HS256")
    assert client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_expired_admin_token_is_rejected(client):
    token = jwt.encode({"sub": ADMIN_USERNAME, "role": "admin", "aud": "japanese-learning-admin",
                        "exp": int(time.time()) - 10}, os.environ["ADMIN_JWT_SECRET"], algorithm="HS256")
    assert client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_non_admin_role_is_forbidden(client):
    token = jwt.encode({"sub": ADMIN_USERNAME, "role": "student", "aud": "japanese-learning-admin", "jti": "test",
                        "exp": int(time.time()) + 600}, os.environ["ADMIN_JWT_SECRET"], algorithm="HS256")
    assert client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_wrong_credentials(client):
    assert client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": "wrong"}).status_code == 401
    assert client.post("/api/v1/admin/login", json={"username": "nobody", "password": ADMIN_PASSWORD}).status_code == 401


def test_brute_force_lockout(client):
    for _ in range(5):
        assert client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": "wrong"}).status_code == 401
    blocked = client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD})
    assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0


def test_plaintext_password_config_is_refused(client, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD_HASH")
    monkeypatch.setenv("ADMIN_PASSWORD", "plain-text")
    assert client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": "plain-text"}).status_code == 503


@pytest.mark.parametrize("secret", ["Superadmmin123", "change_me", "short-secret"])
def test_weak_jwt_secret_is_refused(client, monkeypatch, secret):
    monkeypatch.setenv("ADMIN_JWT_SECRET", secret)
    assert client.post("/api/v1/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}).status_code == 503


# ---------- HTTP hardening ----------

def test_cors_only_allows_configured_origins(client):
    allowed = client.options("/api/v1/lessons", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-credentials" not in allowed.headers
    denied = client.get("/api/v1/lessons", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in denied.headers


def test_security_headers(client):
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_input_limits(client):
    assert client.get("/api/v1/lessons", params={"search": "a" * 101}).status_code == 422
    assert client.patch("/api/v1/lessons/n5-grammar-1/progress", json={"status": "completed", "last_position": -1}).status_code == 422

"""Level access: a learner sees the chosen level and the easier ones; the next level opens after a passed test."""
from __future__ import annotations

import json
import sqlite3

from conftest import CSRF, TEST_DB, new_client, register


def _fresh_learner(email: str):
    client = new_client()
    assert register(client, email).status_code == 201
    return client


def _pass_n5_test(client) -> None:
    with sqlite3.connect(TEST_DB) as database:
        questions = database.execute("SELECT questions FROM tests WHERE id = 'n5-reading-1'").fetchone()[0]
    answers = [q["answer"] for q in json.loads(questions)]
    response = client.post("/api/v1/tests/n5-reading-1/attempts", json={"answers": answers, "seconds": 30})
    assert response.status_code == 201, response.text
    assert response.json()["percentage"] == 100


def test_new_learner_sees_only_n5(client):
    learner = _fresh_learner("levels-new@example.com")
    me = learner.get("/api/v1/auth/me").json()
    assert me["visible_levels"] == ["n5"]
    assert me["unlocked_level"] == "n5"
    levels = {lesson["jlpt_level"] for lesson in learner.get("/api/v1/lessons").json()}
    assert levels <= {"n5"}
    assert learner.get("/api/v1/lessons?level=n4").status_code == 403
    assert learner.get("/api/v1/textbooks?level=n4").status_code == 403
    assert learner.get("/api/v1/kanji?level=n4").status_code == 403


def test_locked_level_content_is_not_found(client):
    learner = _fresh_learner("levels-hidden@example.com")
    assert learner.get("/api/v1/lessons/n4-grammar-1").status_code == 404
    assert learner.get("/api/v1/tests/unlock-n4").status_code == 404


def test_cannot_choose_locked_level(client):
    learner = _fresh_learner("levels-choose@example.com")
    response = learner.patch("/api/v1/me/profile", json={"study_level": "n4"})
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "level_locked"


def test_passing_a_test_unlocks_next_level(client):
    learner = _fresh_learner("levels-pass@example.com")
    _pass_n5_test(learner)
    me = learner.get("/api/v1/auth/me").json()
    assert me["unlocked_level"] == "n4"
    assert learner.patch("/api/v1/me/profile", json={"study_level": "n4"}).status_code == 200
    visible = learner.get("/api/v1/auth/me").json()["visible_levels"]
    assert visible == ["n5", "n4"]
    levels = {lesson["jlpt_level"] for lesson in learner.get("/api/v1/lessons").json()}
    assert levels <= {"n5", "n4"}
    assert learner.get("/api/v1/lessons?level=n3").status_code == 403


def test_failed_test_does_not_unlock(client):
    learner = _fresh_learner("levels-fail@example.com")
    response = learner.post("/api/v1/tests/n5-reading-1/attempts", json={"answers": [None] * 5, "seconds": 5})
    assert response.status_code == 201
    assert learner.get("/api/v1/auth/me").json()["unlocked_level"] == "n5"


def test_can_always_go_down_a_level(client):
    learner = _fresh_learner("levels-down@example.com")
    _pass_n5_test(learner)
    learner.patch("/api/v1/me/profile", json={"study_level": "n4"})
    assert learner.patch("/api/v1/me/profile", json={"study_level": "n5"}).status_code == 200
    assert learner.get("/api/v1/auth/me").json()["visible_levels"] == ["n5"]


def test_invalid_level_is_rejected(client):
    learner = _fresh_learner("levels-bad@example.com")
    assert learner.patch("/api/v1/me/profile", json={"study_level": "Advanced"}).status_code == 422
    assert learner.patch("/api/v1/me/profile", json={"study_level": "N9"}).status_code == 422


def test_registration_always_starts_at_n5(client):
    client2 = new_client()
    response = client2.post("/api/v1/auth/register", json={"display_name": "Start Level", "email": "levels-start@example.com",
                                                          "password": "learner-pass-1", "study_level": "N1"})
    assert response.status_code == 201
    assert response.json()["visible_levels"] == ["n5"]

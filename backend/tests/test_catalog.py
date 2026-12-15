"""Vocabulary by textbook/lesson, kanji by JLPT level, manual word entry, migration 4."""
from __future__ import annotations

import sqlite3

import pytest

from conftest import new_client, register


def kid(character: str) -> str:
    return f"kanji-{ord(character):x}"


# ---------- textbooks and lessons ----------

def test_textbooks_by_level(client):
    n5 = client.get("/api/v1/textbooks?level=n5").json()
    assert [b["title"] for b in n5] == ["Minna no Nihongo I", "Mavzular"]
    mnn = n5[0]
    assert [l["lesson_number"] for l in mnn["lessons"]] == list(range(1, 26))
    assert all(l["word_count"] == 0 and l["complete"] is False for l in mnn["lessons"])   # nothing shipped, nothing claimed
    n4 = client.get("/api/v1/textbooks?level=n4").json()
    assert n4[0]["title"] == "Minna no Nihongo II" and [l["lesson_number"] for l in n4[0]["lessons"]][:2] == [26, 27]
    assert client.get("/api/v1/textbooks?level=x9").status_code == 422


def test_manual_word_entry_flow(client, admin_headers):
    lesson = "mnn-1-01"
    word = {"japanese": "わたし", "hiragana": "わたし", "romaji": "watashi", "meaning": "men",
            "example": "わたしは学生です。", "example_reading": "わたしは がくせいです。", "example_translation": "Men talabaman."}
    assert client.post(f"/api/v1/admin/vocabulary/lessons/{lesson}/items", json=word).status_code == 401
    created = client.post(f"/api/v1/admin/vocabulary/lessons/{lesson}/items", json=word, headers=admin_headers)
    assert created.status_code == 201
    word_id = created.json()["id"]
    assert client.post(f"/api/v1/admin/vocabulary/lessons/{lesson}/items", json={**word, "meaning": ""},
                       headers=admin_headers).status_code == 422
    edited = client.patch(f"/api/v1/admin/vocabulary/items/{word_id}", json={"meaning": "men (o‘zim)"}, headers=admin_headers).json()
    assert edited["meaning"] == "men (o‘zim)"
    assert client.patch(f"/api/v1/admin/vocabulary/items/{word_id}", json={"japanese": "  "}, headers=admin_headers).status_code == 422

    # learner side: the lesson now has 1 word, is NOT marked complete, and has its own flashcard deck
    lessons = {l["id"]: l for l in client.get("/api/v1/textbooks?level=n5").json()[0]["lessons"]}
    assert lessons[lesson]["word_count"] == 1 and lessons[lesson]["complete"] is False
    deck = client.post("/api/v1/flashcards/sessions", json={"deck_type": "vocabulary", "deck_id": lesson}).json()
    card = deck["current"]
    assert card["front"] == "わたし" and card["meaning"] == "men (o‘zim)" and card["example_translation"] == "Men talabaman."

    # administrator marks the lesson complete -> shown as complete
    client.patch(f"/api/v1/admin/vocabulary/lessons/{lesson}", json={"complete": True, "expected_count": 1}, headers=admin_headers)
    lessons = {l["id"]: l for l in client.get("/api/v1/textbooks?level=n5").json()[0]["lessons"]}
    assert lessons[lesson]["complete"] is True and lessons[lesson]["expected_count"] == 1

    # soft delete
    client.delete(f"/api/v1/admin/vocabulary/items/{word_id}", headers=admin_headers)
    lessons = {l["id"]: l for l in client.get("/api/v1/textbooks?level=n5").json()[0]["lessons"]}
    assert lessons[lesson]["word_count"] == 0 and lessons[lesson]["complete"] is False  # an empty lesson is never "complete"


def test_import_validates_before_saving(client, admin_headers):
    lesson = "mnn-1-02"
    rows = [
        {"japanese": "これ", "hiragana": "これ", "meaning": "bu", "example": "これは本です。", "example_translation": "Bu kitob."},
        {"japanese": "それ", "hiragana": "それ", "meaning": "u (sizdagi)"},
        {"japanese": "", "hiragana": "あれ", "meaning": "anavi"},              # invalid: empty word
        {"japanese": "これ", "hiragana": "これ", "meaning": "bu"},              # duplicate in the file
    ]
    url = f"/api/v1/admin/vocabulary/lessons/{lesson}/import"
    report = client.post(url, json={"items": rows, "dry_run": False}, headers=admin_headers).json()
    assert report["saved"] == 0 and [e["row"] for e in report["errors"]] == [3, 4]   # nothing saved while errors exist
    assert client.get(f"/api/v1/admin/vocabulary/lessons/{lesson}/items", headers=admin_headers).json() == []
    preview = client.post(url, json={"items": rows[:2]}, headers=admin_headers).json()
    assert preview == {"valid": 2, "errors": [], "saved": 0, "dry_run": True}
    saved = client.post(url, json={"items": rows[:2], "dry_run": False}, headers=admin_headers).json()
    assert saved["saved"] == 2
    words = client.get(f"/api/v1/admin/vocabulary/lessons/{lesson}/items", headers=admin_headers).json()
    assert [w["japanese"] for w in words] == ["これ", "それ"]                         # lesson order is kept
    again = client.post(url, json={"items": rows[:1], "dry_run": True}, headers=admin_headers).json()
    assert again["errors"][0]["errors"][0].startswith("duplicate")                    # already in the lesson


def test_admin_creates_a_textbook(client, admin_headers):
    body = {"id": "genki-1", "title": "Genki I", "jlpt_level": "n5", "first_lesson": 1, "last_lesson": 12}
    assert client.post("/api/v1/admin/textbooks", json=body, headers=admin_headers).status_code == 201
    assert client.post("/api/v1/admin/textbooks", json=body, headers=admin_headers).status_code == 409
    books = {b["id"]: b for b in client.get("/api/v1/textbooks?level=n5").json()}
    assert len(books["genki-1"]["lessons"]) == 12


# ---------- kanji by level ----------

def test_kanji_levels_and_list(client):
    levels = {row["level"]: row for row in client.get("/api/v1/kanji/levels").json()}
    assert {k: v["total"] for k, v in levels.items()} == {"n5": 79, "n4": 166, "n3": 367, "n2": 367, "n1": 1232}
    assert levels["n5"]["uzbek"] == 79 and levels["n4"]["uzbek"] == 166 and levels["n5"]["verified"] == 0
    n5 = client.get("/api/v1/kanji?level=n5").json()
    assert len(n5) == 79 and len({k["character"] for k in n5}) == 79
    assert {"日", "一", "人", "学", "雨"} <= {k["character"] for k in n5}


@pytest.mark.parametrize("term,expected", [("人", "人"), ("suv", "水"), ("みず", "水"), ("スイ", "水"), ("すい", "水")])
def test_kanji_search(client, term, expected):
    found = [k["character"] for k in client.get("/api/v1/kanji", params={"level": "n5", "search": term}).json()]
    assert expected in found


def test_kanji_detail(client):
    detail = client.get(f"/api/v1/kanji/{kid('学')}").json()
    assert detail["front"] == "学" and detail["jlpt_level"] == "n5" and detail["kunyomi"] == "まな(ぶ)"
    assert detail["meaning"] == "o‘qish; ilm" and detail["meaning_en"].startswith("Study")
    assert any(e["word"] == "大学" for e in detail["examples"]) or len(detail["examples"]) >= 1
    assert client.get("/api/v1/kanji/kanji-zzzz").status_code == 404


def test_admin_reviews_kanji_translation(client, admin_headers):
    k = kid("経")
    assert client.patch(f"/api/v1/admin/kanji/{k}", json={"uz_verified": True}).status_code == 401
    untranslated = client.get("/api/v1/admin/kanji?level=n3&status=untranslated", headers=admin_headers).json()
    assert any(row["id"] == k for row in untranslated) or client.get(f"/api/v1/kanji/{k}").json()["meaning_lang"] == "uz"
    updated = client.patch(f"/api/v1/admin/kanji/{k}", headers=admin_headers, json={
        "meaning_uz": "o‘tmoq; boshqarmoq", "uz_verified": True, "examples": [{"position": 1, "meaning_uz": "o‘tmoq (vaqt)"}]}).json()
    assert updated["uz_verified"] is True and updated["examples"][0]["meaning_uz"] == "o‘tmoq (vaqt)"
    card = client.get(f"/api/v1/kanji/{k}").json()
    assert card["meaning"] == "o‘tmoq; boshqarmoq" and card["meaning_lang"] == "uz" and card["uz_verified"] is True
    # re-seeding never overwrites what an administrator wrote
    from app.db import _open, seed_kanji
    from conftest import TEST_DB
    database = _open(TEST_DB)
    database.execute("DELETE FROM app_meta WHERE key = 'kanji_data_sha256'")
    seed_kanji(database)
    database.commit()
    database.close()
    assert client.get(f"/api/v1/kanji/{k}").json()["meaning"] == "o‘tmoq; boshqarmoq"


# ---------- migration 4 on an old database ----------

def test_migration_4_keeps_data_and_merges_kanji_progress(tmp_path):
    from app.db import MIGRATIONS, _open, migrate
    path = tmp_path / "old.db"
    database = _open(path)
    old_versions = [(v, step) for v, step in MIGRATIONS if v < 4]
    import app.db as dbmodule
    original = dbmodule.MIGRATIONS
    dbmodule.MIGRATIONS = old_versions
    try:
        migrate(database)   # database as it was after stage 2
    finally:
        dbmodule.MIGRATIONS = original
    database.executescript("""
        INSERT INTO lessons VALUES ('n5-kanji-2', 'n5', 2, 'kanji', 'Days', 'x', 20, '{}', 1);
        INSERT INTO lessons VALUES ('n5-kanji-4', 'n5', 4, 'kanji', 'Nature', 'x', 20, '{}', 1);
        INSERT INTO kanji_items (id, lesson_id, position, character, meaning, stroke_count) VALUES
            ('n5-kanji-2-5', 'n5-kanji-2', 5, '木', 'daraxt', 4), ('n5-kanji-4-3', 'n5-kanji-4', 3, '木', 'daraxt', 4),
            ('n5-kanji-4-1', 'n5-kanji-4', 1, '山', 'tog‘', 3);
        INSERT INTO vocabulary_lessons VALUES ('n5-vocab-1', 'n5', 1, 'Greetings', 'd', 15, 1);
        INSERT INTO vocabulary_items (id, lesson_id, japanese, hiragana, meaning, usage, example, example_reading, example_translation)
            VALUES ('w1', 'n5-vocab-1', 'こんにちは', 'こんにちは', 'Salom', '', 'e', 'e', 't');
        INSERT INTO vocabulary_progress VALUES ('7', 'w1', 1, '2026-01-01');
        INSERT INTO card_progress (user_id, card_type, card_id, jlpt_level, reviews, easy, hard, again, last_rating, mastered, last_reviewed_at)
            VALUES ('7', 'kanji', 'n5-kanji-2-5', 'n5', 2, 1, 1, 0, 'easy', 1, '2026-01-02'),
                   ('7', 'kanji', 'n5-kanji-4-3', 'n5', 1, 0, 0, 1, 'again', 0, '2026-01-05'),
                   ('7', 'kanji', 'n5-kanji-4-1', 'n5', 1, 1, 0, 0, 'easy', 1, '2026-01-03');
        INSERT INTO flashcard_sessions (user_id, deck_type, deck_id, jlpt_level, total, queue, status, started_at, updated_at)
            VALUES ('7', 'kanji', 'n5-kanji-4', 'n5', 4, '["n5-kanji-4-3"]', 'active', 'x', 'x');
    """)
    database.commit()
    assert migrate(database) == [4, 5]
    assert database.execute("SELECT textbook_id, lesson_number, title FROM vocabulary_lessons WHERE id = 'n5-vocab-1'").fetchone()[:] == ("topics-n5", 1, "Greetings")
    assert database.execute("SELECT COUNT(*) FROM vocabulary_items").fetchone()[0] == 1
    assert database.execute("SELECT * FROM vocabulary_progress").fetchall()[0][:] == ("7", "w1", 1, "2026-01-01")
    rows = {row[0]: row[1:] for row in database.execute(
        "SELECT card_id, reviews, easy, hard, again, last_rating, mastered FROM card_progress WHERE card_type = 'kanji'")}
    assert rows == {kid("木"): (3, 1, 1, 1, "again", 0), kid("山"): (1, 1, 0, 0, "easy", 1)}   # 木 from two lessons merged
    assert database.execute("SELECT status FROM flashcard_sessions").fetchone()[0] == "completed"
    assert database.execute("PRAGMA foreign_key_check").fetchall() == []
    assert database.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    database.close()

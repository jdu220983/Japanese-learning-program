"""Hiragana and katakana: the alphabet charts and their flashcard decks."""
from __future__ import annotations

from conftest import new_client, register


def test_charts_have_full_alphabet(client):
    for script in ("hiragana", "katakana"):
        items = client.get("/api/v1/kana", params={"script": script}).json()
        assert len(items) == 71
        assert items[0]["romaji"] == "a" and items[4]["character"] == ("お" if script == "hiragana" else "オ")
        assert {item["script"] for item in items} == {script}
        assert all(item["mastered"] is False for item in items)


def test_invalid_script_is_rejected(client):
    assert client.get("/api/v1/kana", params={"script": "kanji"}).status_code == 422


def test_kana_is_open_to_a_new_learner_at_any_level(client):
    learner = new_client()
    assert register(learner, "kana-new@example.com").status_code == 201
    assert len(learner.get("/api/v1/kana", params={"script": "katakana"}).json()) == 71
    decks = {d["deck_id"]: d for d in learner.get("/api/v1/flashcards/decks").json() if d["deck_type"] == "kana"}
    assert set(decks) == {"hiragana", "katakana"} and decks["hiragana"]["total"] == 71


def test_kana_flashcard_session_and_rating(client):
    learner = new_client()
    assert register(learner, "kana-cards@example.com").status_code == 201
    started = learner.post("/api/v1/flashcards/sessions", json={"deck_type": "kana", "deck_id": "hiragana"})
    assert started.status_code == 200, started.text
    card = started.json()["current"]
    assert card["type"] == "kana" and card["front"] == "あ" and card["meaning"] == "a"
    session_id = started.json()["id"]
    rated = learner.post(f"/api/v1/flashcards/sessions/{session_id}/answer", json={"card_id": card["id"], "rating": "easy"})
    assert rated.status_code == 200, rated.text
    kana = learner.get("/api/v1/kana", params={"script": "hiragana"}).json()
    assert kana[0]["mastered"] is True and kana[1]["mastered"] is False  # the rated card is now mastered, the rest are not


def test_unknown_kana_deck_is_not_found(client):
    response = client.post("/api/v1/flashcards/sessions", json={"deck_type": "kana", "deck_id": "kanji"})
    assert response.status_code == 404

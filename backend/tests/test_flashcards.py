from __future__ import annotations

import pytest

from app.flashcards import QueueError, apply_rating, initial_order
from conftest import new_client, open_all_levels, register
from test_accounts import png

CARDS = [f"c{i}" for i in range(1, 11)]


# ---------- queue rules (unit) ----------

def test_easy_removes_card_for_the_rest_of_the_run():
    assert apply_rating(CARDS, "c1", "easy") == CARDS[1:]


def test_hard_returns_after_next_six_cards():
    # card 1 answered Hard -> cards 2..7 are shown, then card 1 again
    queue = apply_rating(CARDS, "c1", "hard")
    assert queue[:7] == ["c2", "c3", "c4", "c5", "c6", "c7", "c1"]


def test_again_returns_after_next_one_card():
    # card 1 answered Again -> card 2 is shown, then card 1 again
    queue = apply_rating(CARDS, "c1", "again")
    assert queue[:3] == ["c2", "c1", "c3"]


def test_again_repeats_until_easy():
    queue = ["a", "b", "c"]
    shown = []
    ratings = {"a": iter(["again", "again", "easy"]), "b": iter(["easy"]), "c": iter(["easy"])}
    while queue:
        card = queue[0]
        shown.append(card)
        queue = apply_rating(queue, card, next(ratings[card]))
    assert shown == ["a", "b", "a", "c", "a"]


def test_short_queue_and_single_card():
    assert apply_rating(["x", "y"], "x", "hard") == ["y", "x"]       # fewer than 6 left -> goes to the end
    assert apply_rating(["x"], "x", "again") == ["x"]                 # the only card stays on screen
    assert apply_rating(["x"], "x", "easy") == []


def test_no_duplicates_ever():
    queue = list(CARDS)
    for rating in ["again", "hard", "again", "hard", "again"] * 10:
        queue = apply_rating(queue, queue[0], rating)
        assert len(queue) == len(set(queue))
    assert sorted(queue) == sorted(CARDS)


def test_only_current_card_can_be_answered():
    with pytest.raises(QueueError):
        apply_rating(CARDS, "c2", "easy")
    with pytest.raises(QueueError):
        apply_rating([], "c1", "easy")


def test_initial_order_puts_difficult_cards_first():
    progress = {"c1": {"last_rating": "easy", "mastered": 1}, "c2": {"last_rating": "hard", "mastered": 0},
                "c3": {"last_rating": "again", "mastered": 0}}
    assert initial_order(["c1", "c2", "c3", "c4"], progress) == ["c3", "c4", "c2", "c1"]


# ---------- API ----------

@pytest.fixture()
def learner(client):
    with new_client() as c:
        import secrets
        assert register(c, f"cards{secrets.token_hex(4)}@example.com").status_code == 201
        open_all_levels(c)
        yield c


def start(c, deck_type="kanji", deck_id="n5", restart=False):
    response = c.post("/api/v1/flashcards/sessions", json={"deck_type": deck_type, "deck_id": deck_id, "restart": restart})
    assert response.status_code == 200, response.text
    return response.json()


def answer(c, state, rating, seconds=5):
    return c.post(f"/api/v1/flashcards/sessions/{state['id']}/answer",
                  json={"card_id": state["current"]["id"], "rating": rating, "seconds": seconds})


KANJI_TOTALS = {"n5": 79, "n4": 166, "n3": 367, "n2": 367, "n1": 1232}


def test_decks_words_by_lesson_and_kanji_by_level(learner):
    decks = learner.get("/api/v1/flashcards/decks").json()
    kanji = {d["deck_id"]: d["total"] for d in decks if d["deck_type"] == "kanji"}
    assert kanji == KANJI_TOTALS                                         # one deck per JLPT level, every kanji a card
    vocabulary = {d["deck_id"]: d for d in decks if d["deck_type"] == "vocabulary"}
    assert {"n5-vocab-1", "n5-vocab-2", "n5-vocab-3"} <= set(vocabulary)  # every lesson that has words
    assert "n4-vocab-1" not in vocabulary and "mnn-1-01" not in vocabulary  # empty lessons have no deck
    assert vocabulary["n5-vocab-1"]["textbook"] == "Mavzular" and vocabulary["n5-vocab-1"]["complete"] is False
    assert {d["deck_id"] for d in learner.get("/api/v1/flashcards/decks?level=n2").json()} == {"n2"}


def test_kanji_card_contents(learner):
    card = start(learner, "kanji", "n5")["current"]
    assert card["front"] == "日" and card["meaning"] == "kun; quyosh; Yaponiya" and card["meaning_lang"] == "uz"
    assert card["uz_verified"] is False and card["onyomi"] == "ニチ, ジツ" and card["stroke_count"] == 4
    assert [e["word"] for e in card["examples"]] == ["日", "今日", "休日"] and card["examples"][1]["meaning"] == "bugun"
    assert card["image_url"] is None
    n1 = start(learner, "kanji", "n1")["current"]
    assert n1["meaning_lang"] in ("uz", "en") and n1["examples"] is not None  # N3-N1: English until translated


def test_full_run_with_api_follows_the_rules(learner):
    state = start(learner, "vocabulary", "n5-vocab-1")  # 3 words: A, B, C
    a, order = state["current"]["id"], []
    plan = iter(["again", "easy", "easy", "hard", "easy"])
    while state["current"]:
        order.append(state["current"]["id"])
        state = answer(learner, state, next(plan)).json()
    b, c = order[1], order[3]
    # A again -> returns right after B; B easy; A easy; C hard -> only card left -> shown again; C easy
    assert order == [a, b, a, c, c] and len({a, b, c}) == 3
    assert state["status"] == "completed" and state["learned"] == 3 and state["counts"] == {"easy": 3, "hard": 1, "again": 1}
    assert state["summary"]["reviews"] == 5 and state["summary"]["first_try_easy"] == 1


def test_hard_returns_after_six_cards_in_a_big_deck(learner):
    state = start(learner, "kanji", "n4")
    first = state["current"]["id"]
    state = answer(learner, state, "hard").json()
    shown = []
    for _ in range(6):
        shown.append(state["current"]["id"])
        state = answer(learner, state, "easy").json()
    assert first not in shown and state["current"]["id"] == first


def test_progress_survives_reload_and_pause(learner):
    state = start(learner, "kanji", "n3")
    state = answer(learner, state, "easy").json()
    current = state["current"]["id"]
    paused = learner.post(f"/api/v1/flashcards/sessions/{state['id']}/pause").json()
    assert paused["status"] == "paused"
    resumed = start(learner, "kanji", "n3")
    assert resumed["id"] == state["id"] and resumed["status"] == "active"
    assert resumed["current"]["id"] == current and resumed["learned"] == 1 and resumed["remaining"] == 366


def test_double_submit_and_stale_card_are_rejected(learner):
    state = start(learner, "kanji", "n2")
    first = answer(learner, state, "hard")
    assert first.status_code == 200
    again = answer(learner, state, "hard")
    assert again.status_code == 409 and again.json()["detail"]["code"] == "not_current_card"
    assert again.json()["detail"]["state"]["current"]["id"] == first.json()["current"]["id"]


def test_restart_starts_a_new_run_with_hard_cards_first(learner):
    state = start(learner, "vocabulary", "n5-vocab-1")
    first_card = state["current"]["id"]
    state = answer(learner, state, "easy").json()
    second_card = state["current"]["id"]
    answer(learner, state, "again")
    fresh = start(learner, "vocabulary", "n5-vocab-1", restart=True)
    assert fresh["id"] != state["id"] and fresh["learned"] == 0 and fresh["remaining"] == 3
    assert fresh["current"]["id"] == second_card and first_card != second_card


def test_sessions_are_private(learner, other_user):
    state = start(learner, "kanji", "n1")
    assert other_user.get(f"/api/v1/flashcards/sessions/{state['id']}").status_code == 404
    assert other_user.post(f"/api/v1/flashcards/sessions/{state['id']}/answer",
                           json={"card_id": state["current"]["id"], "rating": "easy"}).status_code == 404
    assert other_user.post(f"/api/v1/flashcards/sessions/{state['id']}/pause").status_code == 404
    assert start(other_user, "kanji", "n1")["id"] != state["id"]


def test_validation(learner, anon):
    assert anon.post("/api/v1/flashcards/sessions", json={"deck_type": "kanji", "deck_id": "n5"}).status_code == 401
    assert learner.post("/api/v1/flashcards/sessions", json={"deck_type": "grammar", "deck_id": "n5-grammar-1"}).status_code == 422
    for deck_type, deck_id in [("kanji", "nope"), ("kanji", "n5-kanji-1"), ("vocabulary", "n4-vocab-1"), ("vocabulary", "mnn-1-01")]:
        assert learner.post("/api/v1/flashcards/sessions", json={"deck_type": deck_type, "deck_id": deck_id}).status_code == 404
    state = start(learner, "kanji", "n5")
    bad = learner.post(f"/api/v1/flashcards/sessions/{state['id']}/answer", json={"card_id": state["current"]["id"], "rating": "good"})
    assert bad.status_code == 422
    too_long = learner.post(f"/api/v1/flashcards/sessions/{state['id']}/answer",
                            json={"card_id": state["current"]["id"], "rating": "easy", "seconds": 3600})
    assert too_long.status_code == 422


def test_easy_word_counts_as_learned_and_feeds_statistics(learner):
    state = start(learner, "vocabulary", "n5-vocab-2")
    while state["current"]:
        state = answer(learner, state, "easy", seconds=20).json()
    words = {item["id"]: item["learned"] for item in learner.get("/api/v1/vocabulary/n5-vocab-2").json()["items"]}
    assert all(words.values())
    kanji_state = start(learner, "kanji", "n5", restart=True)
    answer(learner, kanji_state, "easy", seconds=10)
    stats = learner.get("/api/v1/me/stats").json()
    n5 = stats["levels"][0]
    assert n5["words"]["completed"] == 2 and n5["kanji"] == {"completed": 1, "total": 79, "percentage": 1}
    assert n5["cards_reviewed"] == 3 and stats["today"]["cards_reviewed"] == 3
    kanji_levels = {row["level"]: row for row in learner.get("/api/v1/kanji/levels").json()}
    assert kanji_levels["n5"]["mastered"] == 1 and kanji_levels["n5"]["total"] == 79   # kanji progress kept apart from words


# ---------- pictures (admin) ----------

def test_admin_uploads_card_pictures(learner, admin_headers, anon):
    cards = anon.get("/api/v1/admin/cards?card_type=kanji")
    assert cards.status_code == 401
    yama = f"kanji-{ord('山'):x}"
    assert learner.put(f"/api/v1/admin/kanji/{yama}/image", content=png(), headers={"Content-Type": "image/png"}).status_code == 401
    listing = learner.get("/api/v1/admin/cards?card_type=kanji", headers=admin_headers).json()
    assert len(listing) == 2211 and listing[0]["image_url"] is None
    uploaded = learner.put(f"/api/v1/admin/kanji/{yama}/image", content=png(),
                           headers={**admin_headers, "Content-Type": "image/png"})
    assert uploaded.status_code == 200
    url = uploaded.json()["image_url"]
    image = anon.get(url)
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"
    detail = learner.get(f"/api/v1/kanji/{yama}").json()
    assert detail["front"] == "山"
    assert detail["image_url"] == url
    assert learner.put(f"/api/v1/admin/kanji/{yama}/image", content=b"<svg/>",
                       headers={**admin_headers, "Content-Type": "image/svg+xml"}).status_code == 415
    assert learner.put("/api/v1/admin/kanji/missing/image", content=png(),
                       headers={**admin_headers, "Content-Type": "image/png"}).status_code == 404
    learner.delete(f"/api/v1/admin/kanji/{yama}/image", headers=admin_headers)
    assert anon.get(url).status_code == 404


def test_concurrent_start_requests_share_one_run(learner):
    """Two simultaneous 'start' calls (double click / React StrictMode) must not fail."""
    from concurrent.futures import ThreadPoolExecutor

    def call(_):
        return learner.post("/api/v1/flashcards/sessions", json={"deck_type": "kanji", "deck_id": "n4"})
    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(call, range(6)))
    assert [r.status_code for r in responses] == [200] * 6
    assert len({r.json()["id"] for r in responses}) == 1

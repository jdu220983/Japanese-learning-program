from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.activity import log_event
from app.core.levels import in_levels, require_level, visible_levels
from app.core.sessions import current_user_id
from app.db import db
from app.flashcards import QueueError, apply_rating, initial_order

router = APIRouter(prefix="/api/v1/flashcards", tags=["flashcards"])
DeckType = Literal["vocabulary", "kanji", "kana"]
KANA_SCRIPTS = ("hiragana", "katakana")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def image_urls(database: sqlite3.Connection, card_type: str) -> dict[str, str]:
    return {row["card_id"]: f"/api/v1/images/{row['token']}" for row in database.execute(
        "SELECT card_id, token FROM item_images WHERE card_type = ?", (card_type,))}


def load_deck(database: sqlite3.Connection, deck_type: str, deck_id: str) -> tuple[sqlite3.Row, list[dict]]:
    """Published lesson + its published cards in lesson order; 404 if missing."""
    if deck_type == "vocabulary":
        lesson = database.execute("""SELECT l.id, l.jlpt_level, l.title, l.lesson_number, t.title AS textbook FROM vocabulary_lessons l
                                  LEFT JOIN textbooks t ON t.id = l.textbook_id WHERE l.id = ? AND l.published = 1""",
                                  (deck_id,)).fetchone()
        rows = database.execute("SELECT * FROM vocabulary_items WHERE lesson_id = ? AND published = 1 ORDER BY id", (deck_id,)).fetchall()
        images = image_urls(database, "vocabulary")
        cards = [{
            "id": row["id"], "type": "vocabulary", "front": row["japanese"], "reading": row["hiragana"], "romaji": row["romaji"],
            "meaning": row["meaning"], "usage": row["usage"], "example": row["example"], "example_reading": row["example_reading"],
            "example_romaji": row["example_romaji"], "example_translation": row["example_translation"], "image_url": images.get(row["id"]),
        } for row in rows]
    elif deck_type == "kana":
        # Kana decks are the two charts (not tied to a JLPT level): deck_id is "hiragana" or "katakana".
        if deck_id not in KANA_SCRIPTS:
            raise HTTPException(status_code=404, detail="Deck not found")
        lesson = {"id": deck_id, "jlpt_level": "kana", "title": f"{deck_id.capitalize()} · Kana", "lesson_number": 0, "textbook": None}
        rows = database.execute("SELECT * FROM kana_items WHERE script = ? AND published = 1 ORDER BY position", (deck_id,)).fetchall()
        cards = [kana_card(row) for row in rows]
    else:
        # Kanji decks are whole JLPT levels: deck_id is "n5" ... "n1".
        if deck_id not in LEVELS:
            raise HTTPException(status_code=404, detail="Deck not found")
        lesson = {"id": deck_id, "jlpt_level": deck_id, "title": f"JLPT {deck_id.upper()} Kanji", "lesson_number": 0, "textbook": None}
        rows = database.execute("SELECT * FROM kanji WHERE jlpt_level = ? AND published = 1 ORDER BY position", (deck_id,)).fetchall()
        examples = kanji_examples(database, [row["id"] for row in rows])
        images = image_urls(database, "kanji")
        cards = [kanji_card(row, examples.get(row["id"], []), images.get(row["id"])) for row in rows]
    if lesson is None or not cards:
        raise HTTPException(status_code=404, detail="Deck not found")
    return lesson, cards


LEVELS = ("n5", "n4", "n3", "n2", "n1")


def kanji_examples(database: sqlite3.Connection, ids: list[str]) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = {}
    for index in range(0, len(ids), 500):  # SQLite parameter limit
        chunk = ids[index:index + 500]
        for row in database.execute(f"""SELECT * FROM kanji_examples WHERE kanji_id IN ({','.join('?' * len(chunk))})
                ORDER BY kanji_id, position""", chunk):
            result.setdefault(row["kanji_id"], []).append({
                "word": row["word"], "reading": row["reading"],
                "meaning": row["meaning_uz"] or row["meaning_en"], "lang": "uz" if row["meaning_uz"] else "en"})
    return result


def kanji_card(row: sqlite3.Row, examples: list[dict], image_url: str | None) -> dict:
    return {
        "id": row["id"], "type": "kanji", "front": row["character"], "reading": None, "romaji": None,
        "meaning": row["meaning_uz"] or row["meaning_en"], "meaning_lang": "uz" if row["meaning_uz"] else "en",
        "uz_verified": bool(row["uz_verified"]), "onyomi": row["onyomi"], "kunyomi": row["kunyomi"],
        "stroke_count": row["stroke_count"], "examples": examples, "example": "", "example_reading": "",
        "example_romaji": None, "example_translation": "", "image_url": image_url,
    }


def kana_card(row: sqlite3.Row) -> dict:
    """A kana card: the character on the front, its romaji reading on the back."""
    return {
        "id": row["id"], "type": "kana", "front": row["character"], "reading": None, "romaji": None,
        "meaning": row["romaji"], "meaning_lang": "en", "examples": [], "example": "", "example_reading": "",
        "example_romaji": None, "example_translation": "", "image_url": None,
    }


def card_progress(database: sqlite3.Connection, user_id: str, deck_type: str) -> dict[str, dict]:
    return {row["card_id"]: dict(row) for row in database.execute(
        "SELECT * FROM card_progress WHERE user_id = ? AND card_type = ?", (user_id, deck_type))}


def owned_session(database: sqlite3.Connection, session_id: int, user_id: str) -> sqlite3.Row:
    row = database.execute("SELECT * FROM flashcard_sessions WHERE id = ? AND user_id = ?", (session_id, user_id)).fetchone()
    if row is None:  # also for other users' sessions: do not reveal that they exist
        raise HTTPException(status_code=404, detail="Session not found")
    return row


def session_state(database: sqlite3.Connection, session: sqlite3.Row, user_id: str) -> dict:
    lesson, cards = load_deck(database, session["deck_type"], session["deck_id"])
    by_id = {card["id"]: card for card in cards}
    queue = [card_id for card_id in json.loads(session["queue"]) if card_id in by_id]  # cards unpublished meanwhile are skipped
    learned = [card_id for card_id in json.loads(session["learned"]) if card_id in by_id]
    state = {
        "id": session["id"], "deck_type": session["deck_type"], "deck_id": session["deck_id"], "title": lesson["title"],
        "textbook": lesson["textbook"], "lesson_number": lesson["lesson_number"],
        "jlpt_level": session["jlpt_level"], "status": session["status"], "total": len(cards),
        "learned": len(learned), "remaining": len(queue), "counts": {k: session[k] for k in ("easy", "hard", "again")},
        "seconds": session["seconds"], "current": by_id[queue[0]] if queue and session["status"] != "completed" else None,
        "started_at": session["started_at"], "completed_at": session["completed_at"], "summary": None,
    }
    if session["status"] == "completed":
        reviews = database.execute("SELECT card_id, rating FROM flashcard_reviews WHERE session_id = ? AND user_id = ?",
                                   (session["id"], user_id)).fetchall()
        again = Counter(r["card_id"] for r in reviews if r["rating"] == "again")
        first = {}
        for review in reviews:
            first.setdefault(review["card_id"], review["rating"])
        state["summary"] = {
            "reviews": len(reviews),
            "first_try_easy": sum(1 for rating in first.values() if rating == "easy"),
            "hardest": [{"id": card_id, "front": by_id[card_id]["front"], "again": count}
                        for card_id, count in again.most_common(5) if card_id in by_id],
        }
    return state


@router.get("/decks")
def list_decks(level: str | None = Query(default=None, max_length=4), user_id: str = Depends(current_user_id)):
    with db() as database:
        shown = visible_levels(database, user_id)
        require_level(shown, level)
        vocab = database.execute("""SELECT l.id, l.jlpt_level, l.title, l.lesson_number, l.complete, t.id AS textbook_id,
                t.title AS textbook, COUNT(i.id) AS total
            FROM vocabulary_lessons l JOIN textbooks t ON t.id = l.textbook_id AND t.published = 1
            JOIN vocabulary_items i ON i.lesson_id = l.id AND i.published = 1
            WHERE l.published = 1 GROUP BY l.id ORDER BY t.position, l.lesson_number""").fetchall()
        kanji = database.execute("""SELECT jlpt_level AS id, jlpt_level, 'JLPT ' || UPPER(jlpt_level) || ' Kanji' AS title, 0 AS lesson_number,
                1 AS complete, NULL AS textbook_id, NULL AS textbook, COUNT(*) AS total
            FROM kanji WHERE published = 1 GROUP BY jlpt_level""").fetchall()
        kana = database.execute("""SELECT script AS id, 'kana' AS jlpt_level, UPPER(SUBSTR(script, 1, 1)) || SUBSTR(script, 2) AS title, 0 AS lesson_number,
                1 AS complete, NULL AS textbook_id, NULL AS textbook, COUNT(*) AS total
            FROM kana_items WHERE published = 1 GROUP BY script""").fetchall()
        mastered = Counter()
        for row in database.execute("""SELECT p.card_type, COALESCE(i.lesson_id, k.jlpt_level, n.script) AS deck FROM card_progress p
            LEFT JOIN vocabulary_items i ON p.card_type = 'vocabulary' AND i.id = p.card_id
            LEFT JOIN kanji k ON p.card_type = 'kanji' AND k.id = p.card_id
            LEFT JOIN kana_items n ON p.card_type = 'kana' AND n.id = p.card_id
            WHERE p.user_id = ? AND p.mastered = 1""", (user_id,)):
            mastered[(row["card_type"], row["deck"])] += 1
        open_sessions = {(row["deck_type"], row["deck_id"]): row for row in database.execute(
            "SELECT * FROM flashcard_sessions WHERE user_id = ? AND status != 'completed'", (user_id,))}
    decks = []
    for deck_type, rows in (("vocabulary", vocab), ("kanji", kanji), ("kana", kana)):
        for row in rows:
            if deck_type == "kana":
                if level:  # kana decks belong to no JLPT level: shown only in the unfiltered list
                    continue
            elif row["jlpt_level"] not in shown or (level and row["jlpt_level"] != level.lower()):
                continue
            session = open_sessions.get((deck_type, row["id"]))
            decks.append({
                "deck_type": deck_type, "deck_id": row["id"], "title": row["title"], "jlpt_level": row["jlpt_level"],
                "lesson_number": row["lesson_number"], "total": row["total"], "mastered": mastered[(deck_type, row["id"])],
                "textbook_id": row["textbook_id"], "textbook": row["textbook"], "complete": bool(row["complete"]),
                "open_session": {"id": session["id"], "status": session["status"], "remaining": len(json.loads(session["queue"])),
                                 "learned": len(json.loads(session["learned"]))} if session else None,
            })
    decks.sort(key=lambda d: (LEVELS.index(d["jlpt_level"]) if d["jlpt_level"] in LEVELS else 9, d["deck_type"] != "kanji"))
    return decks


class StartRequest(BaseModel):
    deck_type: DeckType
    deck_id: str = Field(min_length=1, max_length=80)
    restart: bool = False


@router.post("/sessions")
def start_session(body: StartRequest, user_id: str = Depends(current_user_id)):
    """Resume the unfinished run of this deck, or start a new one."""
    now = now_iso()
    with db() as database:
        # Serialise "start" calls: two requests at the same moment (double click, React
        # StrictMode, two tabs) must end up in the same run, not in an error.
        database.execute("BEGIN IMMEDIATE")
        lesson, cards = load_deck(database, body.deck_type, body.deck_id)
        if body.deck_type != "kana" and lesson["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Deck not found")
        existing = database.execute("""SELECT * FROM flashcard_sessions WHERE user_id = ? AND deck_type = ? AND deck_id = ?
            AND status != 'completed'""", (user_id, body.deck_type, body.deck_id)).fetchone()
        if existing and not body.restart:
            database.execute("UPDATE flashcard_sessions SET status = 'active', updated_at = ? WHERE id = ?", (now, existing["id"]))
            database.commit()
            return session_state(database, owned_session(database, existing["id"], user_id), user_id)
        if existing:  # restart: close the old run without a completion date (= abandoned)
            database.execute("UPDATE flashcard_sessions SET status = 'completed', updated_at = ? WHERE id = ?", (now, existing["id"]))
        queue = initial_order([card["id"] for card in cards], card_progress(database, user_id, body.deck_type))
        cursor = database.execute("""INSERT INTO flashcard_sessions
            (user_id, deck_type, deck_id, jlpt_level, total, queue, status, started_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
            (user_id, body.deck_type, body.deck_id, lesson["jlpt_level"], len(cards), json.dumps(queue), now, now))
        database.commit()
        return session_state(database, owned_session(database, cursor.lastrowid, user_id), user_id)


@router.get("/sessions/{session_id}")
def get_session(session_id: int, user_id: str = Depends(current_user_id)):
    with db() as database:
        return session_state(database, owned_session(database, session_id, user_id), user_id)


class AnswerRequest(BaseModel):
    card_id: str = Field(min_length=1, max_length=120)
    rating: Literal["easy", "hard", "again"]
    seconds: int = Field(default=0, ge=0, le=300)  # time spent on this card; longer pauses are not counted


@router.post("/sessions/{session_id}/answer")
def answer(session_id: int, body: AnswerRequest, user_id: str = Depends(current_user_id)):
    now = now_iso()
    with db() as database:
        database.execute("BEGIN IMMEDIATE")  # one answer at a time per database: no lost updates from two tabs
        session = owned_session(database, session_id, user_id)
        if session["status"] == "completed":
            raise HTTPException(status_code=409, detail={"code": "session_completed", "message": "This run is already finished"})
        lesson, cards = load_deck(database, session["deck_type"], session["deck_id"])
        by_id = {card["id"]: card for card in cards}
        queue = [card_id for card_id in json.loads(session["queue"]) if card_id in by_id]
        try:
            queue = apply_rating(queue, body.card_id, body.rating)
        except QueueError as error:
            # e.g. the same answer sent twice, or from an old tab: tell the client what is current now
            database.rollback()
            raise HTTPException(status_code=409, detail={"code": "not_current_card", "message": str(error),
                                                         "state": session_state(database, session, user_id)}) from error
        learned = json.loads(session["learned"])
        if body.rating == "easy" and body.card_id not in learned:
            learned.append(body.card_id)
        finished = not queue
        database.execute(f"""UPDATE flashcard_sessions SET queue = ?, learned = ?, {body.rating} = {body.rating} + 1,
            seconds = seconds + ?, status = ?, updated_at = ?, completed_at = ? WHERE id = ?""",
            (json.dumps(queue), json.dumps(learned), body.seconds, "completed" if finished else "active", now,
             now if finished else None, session_id))
        database.execute("""INSERT INTO flashcard_reviews (user_id, session_id, card_type, card_id, jlpt_level, rating, seconds, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (user_id, session_id, session["deck_type"], body.card_id, session["jlpt_level"],
                                                  body.rating, body.seconds, now))
        database.execute(f"""INSERT INTO card_progress (user_id, card_type, card_id, jlpt_level, reviews, {body.rating}, last_rating,
                mastered, last_reviewed_at) VALUES (?, ?, ?, ?, 1, 1, ?, ?, ?)
            ON CONFLICT(user_id, card_type, card_id) DO UPDATE SET reviews = reviews + 1, {body.rating} = {body.rating} + 1,
                last_rating = excluded.last_rating,
                mastered = CASE excluded.last_rating WHEN 'easy' THEN 1 WHEN 'again' THEN 0 ELSE mastered END,
                last_reviewed_at = excluded.last_reviewed_at""",
            (user_id, session["deck_type"], body.card_id, session["jlpt_level"], body.rating,
             1 if body.rating == "easy" else 0, now))
        card = by_id[body.card_id]
        log_event(database, user_id, "card_reviewed", ref_id=body.card_id, jlpt_level=session["jlpt_level"],
                  category=session["deck_type"], title=card["front"], seconds=body.seconds)
        if session["deck_type"] == "vocabulary" and body.rating == "easy":
            # An "easy" word counts as learned on the vocabulary page and in the statistics too.
            previous = database.execute("SELECT learned FROM vocabulary_progress WHERE user_id = ? AND vocabulary_item_id = ?",
                                        (user_id, body.card_id)).fetchone()
            if previous is None or not previous["learned"]:
                database.execute("""INSERT INTO vocabulary_progress (user_id, vocabulary_item_id, learned, updated_at) VALUES (?, ?, 1, ?)
                    ON CONFLICT(user_id, vocabulary_item_id) DO UPDATE SET learned = 1, updated_at = excluded.updated_at""",
                                 (user_id, body.card_id, now))
                log_event(database, user_id, "word_learned", ref_id=body.card_id, jlpt_level=session["jlpt_level"],
                          category="vocabulary", title=card["front"])
        database.commit()
        return session_state(database, owned_session(database, session_id, user_id), user_id)


@router.post("/sessions/{session_id}/pause")
def pause(session_id: int, user_id: str = Depends(current_user_id)):
    with db() as database:
        session = owned_session(database, session_id, user_id)
        if session["status"] == "active":
            database.execute("UPDATE flashcard_sessions SET status = 'paused', updated_at = ? WHERE id = ?", (now_iso(), session_id))
            database.commit()
        return session_state(database, owned_session(database, session_id, user_id), user_id)

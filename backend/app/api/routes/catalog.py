"""Browsing: vocabulary by textbook and lesson, kanji by JLPT level."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.routes.flashcards import LEVELS, image_urls, kanji_card, kanji_examples
from app.api.routes.learning import escape_like
from app.core.levels import in_levels, require_level, visible_levels
from app.core.sessions import current_user_id
from app.db import db

router = APIRouter(prefix="/api/v1", tags=["catalog"])


def level_param(level: str | None) -> str | None:
    if level is None:
        return None
    level = level.lower()
    if level not in LEVELS:
        raise HTTPException(status_code=422, detail="level must be one of n5, n4, n3, n2, n1")
    return level


@router.get("/textbooks")
def list_textbooks(level: str | None = Query(default=None, max_length=4), user_id: str = Depends(current_user_id)):
    """Textbooks of a level with their lessons. A lesson is shown as complete only
    when an administrator marked it so; otherwise the real word count is shown."""
    level = level_param(level)
    with db() as database:
        shown = visible_levels(database, user_id)
        require_level(shown, level)
        clause, params = in_levels("jlpt_level", [level] if level else shown)
        books = database.execute(f"""SELECT * FROM textbooks WHERE published = 1 AND {clause}
            ORDER BY position""", params).fetchall()
        lessons = database.execute("""SELECT l.id, l.textbook_id, l.lesson_number, l.title, l.description, l.complete, l.expected_count,
                COALESCE(p.status, 'not_started') AS status,
                (SELECT COUNT(*) FROM vocabulary_items i WHERE i.lesson_id = l.id AND i.published = 1) AS word_count,
                (SELECT COUNT(*) FROM vocabulary_progress vp JOIN vocabulary_items i ON i.id = vp.vocabulary_item_id
                 WHERE vp.user_id = ? AND vp.learned = 1 AND i.lesson_id = l.id AND i.published = 1) AS learned
            FROM vocabulary_lessons l LEFT JOIN vocabulary_lesson_progress p ON p.lesson_id = l.id AND p.user_id = ?
            WHERE l.published = 1 ORDER BY l.lesson_number""", (user_id, user_id)).fetchall()
    by_book: dict[str, list[dict]] = {}
    for row in lessons:
        by_book.setdefault(row["textbook_id"], []).append({
            "id": row["id"], "lesson_number": row["lesson_number"], "title": row["title"], "description": row["description"],
            "word_count": row["word_count"], "learned": row["learned"], "status": row["status"],
            "complete": bool(row["complete"]) and row["word_count"] > 0, "expected_count": row["expected_count"],
        })
    return [{"id": book["id"], "title": book["title"], "jlpt_level": book["jlpt_level"], "kind": book["kind"],
             "lessons": by_book.get(book["id"], []),
             "word_count": sum(lesson["word_count"] for lesson in by_book.get(book["id"], []))}
            for book in books]


@router.get("/kanji/levels")
def kanji_levels(user_id: str = Depends(current_user_id)):
    with db() as database:
        shown = visible_levels(database, user_id)
        rows = database.execute("""SELECT k.jlpt_level, COUNT(*) AS total, SUM(k.meaning_uz IS NOT NULL) AS uzbek,
                SUM(k.uz_verified) AS verified, SUM(COALESCE(p.mastered, 0)) AS mastered
            FROM kanji k LEFT JOIN card_progress p ON p.card_type = 'kanji' AND p.card_id = k.id AND p.user_id = ?
            WHERE k.published = 1 GROUP BY k.jlpt_level""", (user_id,)).fetchall()
    stats = {row["jlpt_level"]: row for row in rows}
    return [{"level": level, "total": stats[level]["total"] if level in stats else 0,
             "mastered": stats[level]["mastered"] if level in stats else 0,
             "uzbek": stats[level]["uzbek"] if level in stats else 0,
             "verified": stats[level]["verified"] if level in stats else 0} for level in shown]


def _katakana(text: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)


@router.get("/kanji")
def list_kanji(level: str = Query(max_length=4), search: str | None = Query(default=None, max_length=50),
               user_id: str = Depends(current_user_id)):
    level = level_param(level)
    with db() as database:
        shown = visible_levels(database, user_id)
    require_level(shown, level)
    clauses, values = ["k.published = 1"], [user_id]
    clause, params = in_levels("k.jlpt_level", [level] if level else shown)
    clauses.append(clause)
    values.extend(params)
    if search and search.strip():
        term = search.strip()
        pattern, kata = f"%{escape_like(term)}%", f"%{escape_like(_katakana(term))}%"
        clauses.append("""(k.character = ? OR k.meaning_uz LIKE ? ESCAPE '\\' OR k.meaning_en LIKE ? ESCAPE '\\'
            OR k.onyomi LIKE ? ESCAPE '\\' OR k.kunyomi LIKE ? ESCAPE '\\')""")
        values.extend([term, pattern, pattern, kata, pattern])
    with db() as database:
        rows = database.execute(f"""SELECT k.*, COALESCE(p.mastered, 0) AS mastered, p.last_rating FROM kanji k
            LEFT JOIN card_progress p ON p.card_type = 'kanji' AND p.card_id = k.id AND p.user_id = ?
            WHERE {' AND '.join(clauses)} ORDER BY k.position""", values).fetchall()
    return [{"id": row["id"], "character": row["character"], "meaning": row["meaning_uz"] or row["meaning_en"],
             "meaning_lang": "uz" if row["meaning_uz"] else "en", "uz_verified": bool(row["uz_verified"]),
             "onyomi": row["onyomi"], "kunyomi": row["kunyomi"], "stroke_count": row["stroke_count"],
             "mastered": bool(row["mastered"]), "last_rating": row["last_rating"]} for row in rows]


@router.get("/kanji/{kanji_id}")
def get_kanji(kanji_id: str, user_id: str = Depends(current_user_id)):
    with db() as database:
        row = database.execute("SELECT * FROM kanji WHERE id = ? AND published = 1", (kanji_id,)).fetchone()
        if row is None or row["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Kanji not found")
        card = kanji_card(row, kanji_examples(database, [row["id"]]).get(row["id"], []), image_urls(database, "kanji").get(row["id"]))
        progress = database.execute("SELECT * FROM card_progress WHERE user_id = ? AND card_type = 'kanji' AND card_id = ?",
                                    (user_id, kanji_id)).fetchone()
    card["jlpt_level"] = row["jlpt_level"]
    card["meaning_en"] = row["meaning_en"]
    card["progress"] = {"reviews": progress["reviews"], "mastered": bool(progress["mastered"]),
                        "last_rating": progress["last_rating"]} if progress else None
    return card

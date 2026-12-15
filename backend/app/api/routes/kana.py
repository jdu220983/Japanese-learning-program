"""Hiragana and katakana charts: the alphabet lessons. Not limited by JLPT level."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends

from app.core.sessions import current_user_id
from app.db import db

router = APIRouter(prefix="/api/v1/kana", tags=["kana"])


@router.get("")
def list_kana(script: Literal["hiragana", "katakana"], user_id: str = Depends(current_user_id)):
    with db() as database:
        rows = database.execute("""SELECT k.*, COALESCE(p.mastered, 0) AS mastered FROM kana_items k
            LEFT JOIN card_progress p ON p.card_type = 'kana' AND p.card_id = k.id AND p.user_id = ?
            WHERE k.script = ? AND k.published = 1 ORDER BY k.position""", (user_id, script)).fetchall()
    return [{"id": row["id"], "script": row["script"], "row": row["row_name"], "character": row["character"],
             "romaji": row["romaji"], "mastered": bool(row["mastered"])} for row in rows]

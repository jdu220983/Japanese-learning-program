from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.activity import log_event
from app.core.levels import in_levels, require_level, visible_levels
from app.core.sessions import current_user_id
from app.db import db

router = APIRouter(prefix="/api/v1/tests", tags=["tests"])


def public_test(row, with_answers: bool = False) -> dict:
    questions = json.loads(row["questions"])
    return {
        "id": row["id"], "jlpt_level": row["jlpt_level"], "title": row["title"], "question_count": len(questions),
        "questions": [{"question": q["question"], "options": q["options"], **({"answer": q["answer"]} if with_answers else {})}
                      for q in questions],
    }


class AttemptRequest(BaseModel):
    answers: list[int | None] = Field(max_length=200)
    seconds: int = Field(default=0, ge=0, le=6 * 3600)


@router.get("")
def list_tests(user_id: str = Depends(current_user_id)):
    with db() as database:
        shown = visible_levels(database, user_id)
        clause, params = in_levels("jlpt_level", shown)
        rows = database.execute(f"SELECT * FROM tests WHERE published = 1 AND {clause} ORDER BY jlpt_level DESC, id",
                                params).fetchall()
        best = {r["test_id"]: r for r in database.execute(
            """SELECT test_id, MAX(CAST(correct AS REAL) / total) AS ratio, COUNT(*) AS attempts
            FROM test_attempts WHERE user_id = ? AND total > 0 GROUP BY test_id""", (user_id,)).fetchall()}
    result = []
    for row in rows:
        item = public_test(row)
        del item["questions"]
        stats = best.get(row["id"])
        item["best_percentage"] = round(stats["ratio"] * 100) if stats else None
        item["attempts"] = stats["attempts"] if stats else 0
        result.append(item)
    return result


@router.get("/{test_id}")
def get_test(test_id: str, user_id: str = Depends(current_user_id)):
    with db() as database:
        row = database.execute("SELECT * FROM tests WHERE id = ? AND published = 1", (test_id,)).fetchone()
        shown = visible_levels(database, user_id)
    if row is None or row["jlpt_level"] not in shown:
        raise HTTPException(status_code=404, detail="Test not found")
    return public_test(row)  # correct answers are never sent before submitting


@router.post("/{test_id}/attempts", status_code=201)
def submit_attempt(test_id: str, body: AttemptRequest, user_id: str = Depends(current_user_id)):
    with db() as database:
        row = database.execute("SELECT * FROM tests WHERE id = ? AND published = 1", (test_id,)).fetchone()
        if row is None or row["jlpt_level"] not in visible_levels(database, user_id):
            raise HTTPException(status_code=404, detail="Test not found")
        questions = json.loads(row["questions"])
        if len(body.answers) != len(questions):
            raise HTTPException(status_code=422, detail="One answer (or null) is required per question")
        results = [{"selected": a, "answer": q["answer"], "correct": a == q["answer"]} for a, q in zip(body.answers, questions)]
        correct = sum(r["correct"] for r in results)
        database.execute("""INSERT INTO test_attempts (user_id, test_id, jlpt_level, correct, total, seconds, answers, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (user_id, test_id, row["jlpt_level"], correct, len(questions), body.seconds,
                                                 json.dumps(body.answers), datetime.now(timezone.utc).isoformat()))
        log_event(database, user_id, "test_completed", ref_id=test_id, jlpt_level=row["jlpt_level"], category="test",
                  title=row["title"], seconds=body.seconds)
        database.commit()
    return {"correct": correct, "total": len(questions), "percentage": round(correct / len(questions) * 100) if questions else 0,
            "results": results}

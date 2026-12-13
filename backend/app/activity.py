"""Learning events (activity feed, streaks, study time)."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta, timezone

EVENT_KINDS = {"lesson_completed", "vocabulary_lesson_completed", "word_learned", "test_completed", "card_reviewed"}


def log_event(database: sqlite3.Connection, user_id: str, kind: str, *, ref_id: str = "", jlpt_level: str = "",
              category: str = "", title: str = "", seconds: int = 0) -> None:
    assert kind in EVENT_KINDS
    database.execute(
        """INSERT INTO activity_log (user_id, kind, ref_id, jlpt_level, category, title, seconds, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, kind, ref_id, jlpt_level, category, title, max(0, int(seconds)), datetime.now(timezone.utc).isoformat()),
    )


def local_day(iso_timestamp: str, offset_minutes: int) -> date:
    moment = datetime.fromisoformat(iso_timestamp)
    return (moment + timedelta(minutes=offset_minutes)).date()


def today(offset_minutes: int) -> date:
    return (datetime.now(timezone.utc) + timedelta(minutes=offset_minutes)).date()


def streak(days: set[date], offset_minutes: int) -> int:
    """Consecutive study days ending today (or yesterday, if today has no activity yet)."""
    current = today(offset_minutes)
    if current not in days:
        current -= timedelta(days=1)
    count = 0
    while current in days:
        count += 1
        current -= timedelta(days=1)
    return count

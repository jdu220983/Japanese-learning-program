"""JLPT levels a learner can see, and the levels they may move up to.

* The learner picks a level in the profile (study_level). Only that level and the
  easier ones below it are shown: N4 shows N5 and N4, N1 shows everything.
* A level is unlocked by passing a test of the level before it (score at least
  PASS_RATIO). N5 is open from the start, so passing the N5 test opens N4, and so on.
* The learner can always go down a level, but cannot choose a level that is not
  unlocked yet.
Nothing here is stored: the unlocked level is worked out from the test history.
"""
from __future__ import annotations

import sqlite3

from fastapi import HTTPException

LEVELS = ("n5", "n4", "n3", "n2", "n1")
PASS_RATIO = 0.6


def level_index(value: str | None) -> int | None:
    """Position of a JLPT level (0 = N5). Anything else (old free-text values, empty) is None."""
    if not value:
        return None
    value = str(value).strip().lower()
    return LEVELS.index(value) if value in LEVELS else None


def unlocked_index(database: sqlite3.Connection, user_id) -> int:
    rows = database.execute("""SELECT jlpt_level, correct, total FROM test_attempts
        WHERE user_id = ? AND total > 0""", (str(user_id),)).fetchall()
    unlocked = 0
    for row in rows:
        index = level_index(row["jlpt_level"])
        if index is not None and row["correct"] / row["total"] >= PASS_RATIO:
            unlocked = max(unlocked, min(index + 1, len(LEVELS) - 1))
    return unlocked


def unlocked_level(database: sqlite3.Connection, user_id) -> str:
    return LEVELS[unlocked_index(database, user_id)]


def visible_levels(database: sqlite3.Connection, user_id) -> tuple[str, ...]:
    """Levels whose content the learner may see now: from N5 up to the chosen level."""
    row = database.execute("SELECT study_level FROM users WHERE id = ?", (int(user_id),)).fetchone()
    selected = level_index(row["study_level"] if row else None) or 0
    return LEVELS[: min(selected, unlocked_index(database, user_id)) + 1]


def in_levels(column: str, levels) -> tuple[str, list[str]]:
    """SQL condition `column IN (...)` with its parameters."""
    return f"{column} IN ({','.join('?' * len(levels))})", list(levels)


def require_level(levels, level: str | None) -> None:
    """For an explicit ?level= filter: say clearly that the level is locked."""
    if level and level.lower() not in levels:
        raise HTTPException(status_code=403, detail={"code": "level_locked",
                                                    "message": "This level is not open yet"})

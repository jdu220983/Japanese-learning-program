"""Flashcard review queue.

The queue is an ordered list of card ids; its head is the card on screen.
Answering the head card:

* easy  ("Oson")     -> the card leaves the queue for the rest of this run.
* hard  ("Qiyin")    -> the card comes back after the next 6 cards.
* again ("Murakkab") -> the card comes back after the next 1 card, and keeps
                        coming back until it is answered "easy".

A card is never present twice in the queue. When fewer cards remain than the
gap, the card goes to the end of the queue (or stays at the head if it is the
only card left).
"""
from __future__ import annotations

from typing import Literal

Rating = Literal["easy", "hard", "again"]
GAPS: dict[str, int] = {"hard": 6, "again": 1}


class QueueError(ValueError):
    pass


def apply_rating(queue: list[str], card_id: str, rating: Rating) -> list[str]:
    if not queue or queue[0] != card_id:
        raise QueueError("Only the current card can be answered")
    if rating not in ("easy", "hard", "again"):
        raise QueueError(f"Unknown rating {rating!r}")
    rest = [card for card in queue[1:] if card != card_id]  # defensive: never keep duplicates
    if rating == "easy":
        return rest
    position = min(GAPS[rating], len(rest))
    return rest[:position] + [card_id] + rest[position:]


def initial_order(card_ids: list[str], progress: dict[str, dict]) -> list[str]:
    """Order for a new run: cards that need work first, mastered cards last.

    Priority: never reviewed / last answer "again" -> "hard" -> mastered.
    Within a group the lesson order is kept.
    """
    def rank(card_id: str) -> int:
        state = progress.get(card_id)
        if state is None or state["last_rating"] == "again":
            return 0
        if state["last_rating"] == "hard" or not state["mastered"]:
            return 1
        return 2
    order = {card_id: index for index, card_id in enumerate(card_ids)}  # O(n), decks can hold 1000+ kanji
    return sorted(card_ids, key=lambda card_id: (rank(card_id), order[card_id]))

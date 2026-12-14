"""
The next moment the runtime view of a state changes without a transition.

Two things turn over on their own: an open challenge expires at its deadline,
and a lockout ends at ``locked_until``. Nothing writes the state then, so the
coordinator plans a refresh for the earliest of those moments
(:func:`next_wakeup`) -- otherwise ``phase``, ``locked`` and ``expired`` would
stay stale until some unrelated change, and an automation on them never fires.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .timestamps import parse_timestamp
from .workflow_phases import deadline_of, resolved_challenge_ids

if TYPE_CHECKING:
    from datetime import datetime

    from .models import State

__all__ = ["next_wakeup"]


def next_wakeup(state: State, now: str) -> datetime | None:
    """Return the earliest future deadline or lockout end, or ``None``."""
    moment = parse_timestamp("now", now)
    resolved = resolved_challenge_ids(state)
    candidates = [
        parse_timestamp("deadline", deadline_of(challenge))
        for challenge in state.challenges
        if challenge.challenge_id not in resolved and challenge.issued_at
    ]
    candidates += [
        parse_timestamp("child.locked_until", child.locked_until)
        for child in state.children
        if child.locked_until is not None
    ]
    future = [candidate for candidate in candidates if candidate > moment]
    return min(future, default=None)

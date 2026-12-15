"""
The result history and its window.

The history is the record of what the children solved -- and it is **not**
infinite: the entry's Options dialog names a window (``history_max_days``) and
everything older falls out of it. The findings of AP34 were that this knob was
validated, stored and then ignored: the pruning used the constant of
``const.py`` instead, so the window the parent set never bit.

This module owns both halves of the window:

* :func:`history_days_from_options` reads the knob from the entry's options
  (the same mapping the other budgets come from), and
* :func:`prune_history` applies the window: the results that fell out of it go
  -- and their challenges with them, so no result points at a challenge that
  is gone (``validate_state`` would reject that).

Without an explicit window the constant of ``const.py`` decides, which is the
behaviour before AP34.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING

from ..const import HISTORY_MAX_DAYS
from .options import HISTORY_KEY, normalise_options, validate_history_days
from .timestamps import parse_timestamp

if TYPE_CHECKING:
    from .models import State, TaskResult

__all__ = ["history_days_from_options", "prune_history"]


def history_days_from_options(options: object) -> int:
    """
    Return the history window in days the entry's options name.

    The ``history_max_days`` knob of the Options dialog is the window the
    pruning uses. Without this the constant of ``const.py`` would
    decide and the knob would be validated, stored and then ignored -- the
    knob would have to *bite*.

    The options are normalised first, so a partial mapping (only the knob the
    caller cares about) is filled with the defaults and an invalid value is
    rejected here instead of reaching the pruning. The shape mirrors
    :func:`logic.options.entry_budgets`, the other entry-knob mapping the
    coordinator hands down.
    """
    knobs = normalise_options(options)
    return validate_history_days(knobs[HISTORY_KEY], HISTORY_KEY)


def prune_history(state: State, now: str, history_days: int | None = None) -> State:
    """
    Drop the results older than the history window -- and their challenges.

    The window is the number of days the entry's options name
    (``history_days``); without one the constant of ``const.py`` decides, which
    is the behaviour before AP34.
    """
    window = (
        HISTORY_MAX_DAYS
        if history_days is None
        else validate_history_days(history_days, HISTORY_KEY)
    )
    cutoff = parse_timestamp("now", now) - timedelta(days=window)
    kept_results: list[TaskResult] = []
    dropped_challenge_ids: set[str] = set()
    for result in state.results:
        resolved = parse_timestamp(
            f"result {result.challenge_id}.resolved_at",
            result.resolved_at,
        )
        if resolved < cutoff:
            dropped_challenge_ids.add(result.challenge_id)
        else:
            kept_results.append(result)
    if not dropped_challenge_ids:
        return state
    kept_challenges = tuple(
        challenge
        for challenge in state.challenges
        if challenge.challenge_id not in dropped_challenge_ids
    )
    # ``replace`` keeps the task sets, the exercises and their runs.
    return replace(state, challenges=kept_challenges, results=tuple(kept_results))

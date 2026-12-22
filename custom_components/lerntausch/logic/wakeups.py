"""
The next moment the runtime view of a state changes without a transition.

Things turn over on their own: an open challenge expires at its deadline, a
lockout ends at ``locked_until``, an assignment window opens or closes, a
failed run's retry wait ends and a recurring exercise's next period begins.
Nothing writes the state then, so the coordinator plans a refresh and the
auto-offer for the earliest of those moments (:func:`next_wakeup`) --
otherwise ``phase``, ``locked`` and ``expired`` would stay stale and the next
task of an active assignment would not arrive until some unrelated change.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import TYPE_CHECKING

from .exercise_periods import next_period_start, parse_day
from .exercise_run_model import FAILED, assignment_of, exercise_of
from .timestamps import add_minutes, default_timezone, parse_timestamp
from .workflow_phases import deadline_of, resolved_challenge_ids

if TYPE_CHECKING:
    from .models import State

__all__ = ["next_wakeup"]


def _window_moments(state: State) -> list[datetime]:
    """Return the start and end boundaries of enabled assignment windows."""
    zone = default_timezone()
    candidates: list[datetime] = []
    for assignment in state.assignments:
        if not assignment.enabled:
            continue
        start = parse_day(assignment.start_date, "start_date")
        if start is not None:
            candidates.append(datetime.combine(start, time.min, tzinfo=zone))
        end = parse_day(assignment.end_date, "end_date")
        if end is not None:
            candidates.append(datetime.combine(end + timedelta(days=1), time.min, tzinfo=zone))
    return candidates


def _retry_moments(state: State) -> list[datetime]:
    """Return the retry waits of failed runs whose assignment can start again."""
    candidates: list[datetime] = []
    for run in state.exercise_runs:
        if run.status != FAILED or not run.finished_at:
            continue
        exercise = exercise_of(state, run)
        assignment = assignment_of(state, run)
        if exercise is None or assignment is None:
            continue
        if not (exercise.enabled and assignment.enabled):
            continue
        if exercise.repeat == "once" and not exercise.retry_minutes:
            continue
        retry = add_minutes("finished_at", run.finished_at, exercise.retry_minutes)
        candidates.append(parse_timestamp("retry_at", retry))
    return candidates


def _period_moments(state: State, moment: datetime) -> list[datetime]:
    """Return the next period boundaries of exercises with enabled assignments."""
    assigned_exercises = {
        assignment.exercise_id for assignment in state.assignments if assignment.enabled
    }
    candidates: list[datetime] = []
    for exercise in state.exercises:
        if not exercise.enabled or exercise.exercise_id not in assigned_exercises:
            continue
        boundary = next_period_start(exercise, moment.isoformat())
        if boundary is not None:
            candidates.append(boundary)
    return candidates


def next_wakeup(state: State, now: str) -> datetime | None:
    """Return the earliest future deadline, lockout, window or period moment."""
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
    candidates += _window_moments(state)
    candidates += _retry_moments(state)
    candidates += _period_moments(state, moment)
    future = [candidate for candidate in candidates if candidate > moment]
    return min(future, default=None)

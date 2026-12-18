"""
The resets a parent can ask for: one exercise run, one subject, one child.

Three pure steps, from the smallest to the largest:

* :func:`reset_run` takes a child's open or failed run of one exercise away
  (a new one may start at once).
* :func:`reset_subject` takes the **grade of one subject** away: every run of
  the child that counted for the subject, finished or not.
* :func:`reset_child` starts the child over: every run, challenge and result,
  the points, counters, streaks, badges, privileges and the lockout. The
  configuration (name, class, account, filters) stays.

A run that goes also takes the challenges it handed out, and their results, with
it (a result always points at its challenge), so the child is not left with a
task of a round that no longer exists.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from .exercise_run_model import ExerciseRun
    from .models import State

__all__ = ["reset_child", "reset_run", "reset_subject"]


def _drop_runs(state: State, doomed: Callable[[ExerciseRun], bool]) -> tuple[State, int]:
    """Return the state without the runs ``doomed`` picks, and how many went."""
    gone = [run for run in state.exercise_runs if doomed(run)]
    if not gone:
        return state, 0
    challenge_ids = {one for run in gone for one in run.challenge_ids}
    kept = tuple(run for run in state.exercise_runs if run not in gone)
    return (
        replace(
            state,
            exercise_runs=kept,
            challenges=tuple(c for c in state.challenges if c.challenge_id not in challenge_ids),
            results=tuple(r for r in state.results if r.challenge_id not in challenge_ids),
        ),
        len(gone),
    )


def reset_run(state: State, exercise_id: str, child_id: str) -> tuple[State, int]:
    """Take the open run (and the wait after a failed one) off one child."""
    return _drop_runs(
        state,
        lambda run: run.exercise_id == exercise_id
        and run.child_id == child_id
        and run.status in ("open", "failed"),
    )


def reset_subject(state: State, child_id: str, subject: str) -> tuple[State, int]:
    """Take every run of the child for one subject away: its grade starts over."""
    return _drop_runs(state, lambda run: run.child_id == child_id and run.subject == subject)


def reset_child(state: State, child_id: str) -> tuple[State, int]:
    """Start one child over; return the state and how many runs went."""
    state, removed = _drop_runs(state, lambda run: run.child_id == child_id)
    children = tuple(
        replace(
            child,
            privileges=(),
            locked_until=None,
            lockout_count=0,
            streak=0,
            points=0,
            total_solved=0,
            total_correct=0,
            day_streak=0,
            last_active_day=None,
            badges=(),
        )
        if child.child_id == child_id
        else child
        for child in state.children
    )
    return (
        replace(
            state,
            children=children,
            results=tuple(r for r in state.results if r.child_id != child_id),
            challenges=tuple(c for c in state.challenges if c.child_id != child_id),
        ),
        removed,
    )

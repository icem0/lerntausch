"""
Where a child stands in its exercises (v0.17.2), as plain records.

The card shows a child the progress of its current run ("Mathe-Woche: 5 von 7
richtig, noch 4 Aufgaben") and, once a run ended, the outcome ("Geschafft!" or
"Nicht geschafft. Neuer Anlauf ab 15:30"); a sensor per child and exercise
carries the same record; the bus reports every run that started or ended.

Every function here is pure and reads counts only: no task id and no answer
(a math task id is a slug of its operands), so a record may travel to an
entity attribute, the card and an event alike.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .exercise_periods import run_expired
from .exercise_runs import EXPIRED, FAILED, OPEN, PASSED, exercise_of, open_run
from .exercises import exercise_reaches
from .timestamps import add_minutes

if TYPE_CHECKING:
    from .exercise_runs import ExerciseRun
    from .exercises import Exercise
    from .models import State

__all__ = ["PROGRESS_FIELDS", "child_progress", "exercise_progress", "run_changes", "run_progress"]

#: The keys of one progress record, in a fixed order.
PROGRESS_FIELDS: tuple[str, ...] = (
    "exercise_id", "exercise", "run_id", "status", "right", "wrong", "done", "left", "count",
    "required", "needed", "reward", "started_at", "finished_at", "retry_at",
)


def _retry_at(exercise: Exercise, run: ExerciseRun) -> str | None:
    """When a failed run may start anew; ``None`` when it never may or need not wait."""
    if run.status != FAILED or not run.finished_at:
        return None
    if exercise.repeat == "once" and not exercise.retry_minutes:
        return None
    return add_minutes("finished_at", run.finished_at, exercise.retry_minutes)


def run_progress(state: State, run: ExerciseRun, now: str) -> dict[str, Any]:
    """Return the record of one run; an open run whose period ran out reads ``expired``."""
    exercise = exercise_of(state, run)
    status = run.status
    if exercise is not None and status == OPEN and run_expired(exercise, run.started_at, now):
        status = EXPIRED
    required = exercise.required if exercise is not None else 0
    done = len(run.right) + len(run.wrong)
    return {
        "exercise_id": run.exercise_id,
        "exercise": exercise.name if exercise is not None else run.exercise_id,
        "run_id": run.run_id,
        "status": status,
        "right": len(run.right),
        "wrong": len(run.wrong),
        "done": done,
        "left": max(0, len(run.task_ids) - done),
        "count": len(run.task_ids),
        "required": required,
        "needed": max(0, required - len(run.right)),
        "reward": exercise.reward if exercise is not None else "",
        "started_at": run.started_at,
        "finished_at": run.finished_at or None,
        "retry_at": _retry_at(exercise, run) if exercise is not None else None,
    }


def _blank(exercise: Exercise) -> dict[str, Any]:
    record: dict[str, Any] = dict.fromkeys(PROGRESS_FIELDS)
    record.update(
        exercise_id=exercise.exercise_id, exercise=exercise.name, status="not_started",
        right=0, wrong=0, done=0, left=exercise.count, count=exercise.count,
        required=exercise.required, needed=exercise.required, reward=exercise.reward,
    )
    return record


def exercise_progress(state: State, exercise: Exercise, child_id: str, now: str) -> dict[str, Any]:
    """Return the newest run of one child at one exercise, or a ``not_started`` record."""
    runs = [
        run for run in state.exercise_runs
        if run.child_id == child_id and run.exercise_id == exercise.exercise_id
    ]
    return run_progress(state, runs[-1], now) if runs else _blank(exercise)


def child_progress(state: State, child_id: str, now: str) -> dict[str, Any] | None:
    """Return the child's open run, else its newest finished one, else ``None``."""
    run = open_run(state, child_id)
    if run is None:
        finished = [
            one for one in state.exercise_runs
            if one.child_id == child_id and one.status != OPEN
            and (exercise := exercise_of(state, one)) is not None
            and exercise_reaches(exercise, child_id)
        ]
        run = max(finished, key=lambda one: one.finished_at, default=None)
    return run_progress(state, run, now) if run is not None else None


def run_changes(before: State, after: State) -> tuple[tuple[str, ExerciseRun], ...]:
    """Return ``(started|passed|failed|expired, run)`` for every run the transition moved."""
    known = {run.run_id: run.status for run in before.exercise_runs}
    changes: list[tuple[str, ExerciseRun]] = []
    for run in after.exercise_runs:
        previous = known.get(run.run_id)
        if previous is None:
            changes.append(("started", run))
        if run.status in (PASSED, FAILED, EXPIRED) and previous in (None, OPEN):
            changes.append((run.status, run))
    return tuple(changes)

"""
How the challenge lifecycle (:mod:`.workflow`) follows the exercises.

Once an entry configures an exercise (``State.exercises``), a child gets only
the tasks of its open run (:mod:`.exercise_runs`):

* :func:`exercise_offer` starts the run the child is due for and picks one of
  its open tasks -- drawing the next task live from the pool; or refuses: a
  child without a due assignment gets nothing;
* :func:`exercise_budgets` and :func:`exercise_approval` read the attempt
  budget, the window and the confirmation switch of the task's exercise;
* :func:`exercise_settle` counts the decided first tries after every
  transition and closes the runs that passed or failed.

An entry without any exercise keeps the rotation of before (free tasks
through the task sets).
"""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from .exercise_runs import (
    add_next_task,
    ensure_run,
    exercise_of,
    open_run,
    pending_task_ids,
    record_challenge,
    run_of_task,
    sync_runs,
)
from .workflow_phases import budgets_for

if TYPE_CHECKING:
    from .models import State, Task

__all__ = [
    "exercise_approval",
    "exercise_budgets",
    "exercise_offer",
    "exercise_record",
    "exercise_settle",
]


def exercise_offer(
    state: State,
    child_id: str,
    now: str,
    rng: random.Random | None = None,
    seed: int | None = None,
) -> tuple[State, Task]:
    """Return the state with the child's run started and the task to offer next."""
    source = rng if rng is not None else random.Random(seed)  # noqa: S311 -- picks tasks only
    ready = ensure_run(sync_runs(state, now), child_id, now)
    run = open_run(ready, child_id)
    if run is None:
        msg = f"start_challenge: child {child_id!r} has no exercise task right now"
        raise ValueError(msg)
    pending = pending_task_ids(ready, run)
    if pending:
        task_id = source.choice(pending)
        task = next(one for one in ready.tasks if one.task_id == task_id)
        return ready, task
    ready, _run, drawn = add_next_task(ready, run, source)
    if drawn is None:
        msg = f"start_challenge: child {child_id!r} has no exercise task right now"
        raise ValueError(msg)
    return ready, drawn


def exercise_budgets(
    state: State,
    child_id: str,
    task: Task,
    budgets: tuple[int, int, int] | None,
) -> tuple[int, int, int] | None:
    """Return the budgets of the task's exercise over the entry's, or ``budgets`` unchanged."""
    run = run_of_task(state, child_id, task.task_id)
    exercise = exercise_of(state, run) if run is not None else None
    if exercise is None:
        return budgets
    attempts, window, lockout = budgets_for(state, task, budgets)
    return (
        exercise.max_attempts or attempts,
        exercise.expiry_minutes or window,
        lockout,
    )


def exercise_approval(state: State, child_id: str, task: Task) -> bool | None:
    """Return the confirmation switch of the task's exercise, ``None`` outside one."""
    run = run_of_task(state, child_id, task.task_id)
    exercise = exercise_of(state, run) if run is not None else None
    return None if exercise is None else exercise.require_approval


def exercise_record(state: State, challenge_id: str, child_id: str, task: Task) -> State:
    """Note a new challenge in its run."""
    return record_challenge(state, challenge_id, child_id, task.task_id)


def exercise_settle(state: State, now: str) -> State:
    """Count the decided first tries and close the runs that ended."""
    return sync_runs(state, now) if state.exercise_runs else state

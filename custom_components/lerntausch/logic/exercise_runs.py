"""
The **runs** of an exercise: one child's attempt at X tasks, Y right to pass.

A run (:class:`ExerciseRun`) is drawn when a child is due for an exercise and
lives in the stored state (``State.exercise_runs``), so it survives a restart.
The rules of v0.17.0:

* a child gets **only** tasks of its runs once the entry configures any
  exercise -- no free tasks; the exercises of a child run **one after the
  other**, in configuration order;
* only the **first** try of a task counts: right on the first answer (and,
  where a parent confirms, confirmed) is right, everything else is wrong;
* a task whose window closed without an answer counts as **not tried**: it is
  neither right nor wrong and comes back later in the same run;
* the run **passes** once ``required`` tasks are right and **fails** once that
  can no longer happen; a pass grants the exercise's reward once
  (:func:`passed_pairs`) and adds the reward to the child's privileges;
* afterwards the next run is due as :func:`due_exercise` says: ``once`` ends
  with a pass, ``again`` starts anew, ``daily``/``weekly``/``monthly`` wait for
  the next period (v0.17.1, :mod:`.exercise_periods`; an open run whose period
  or dates ran out **expires**: neither passed nor failed); a failed run waits
  ``retry_minutes`` (``once`` without a wait never starts again). A new run
  prefers tasks the last run did not have; the last ``KEPT_RUNS`` stay.

Everything here is pure: a function takes a state and returns a new one.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from .catalog import catalog_topics_of
from .catalog_query import task_subject_of
from .exercise_periods import in_window, period_start, run_expired
from .exercises import exercise_reaches
from .json_helpers import _as_mapping
from .selector_pool import is_generated, task_grade, task_offered
from .timestamps import add_minutes, parse_timestamp
from .workflow_phases import is_expiry_miss

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .exercises import Exercise
    from .models import Child, State, Task

__all__ = [
    "ExerciseRun",
    "due_exercise",
    "ensure_run",
    "exercise_candidates",
    "exercise_of",
    "open_run",
    "passed_pairs",
    "pending_task_ids",
    "record_challenge",
    "run_from_json",
    "run_of_task",
    "sync_runs",
]

OPEN, PASSED, FAILED, EXPIRED = "open", "passed", "failed", "expired"
#: The finished runs kept per child and exercise (the history).
KEPT_RUNS = 30


@dataclass(frozen=True)
class ExerciseRun:
    """One child's run at one exercise: the drawn tasks and what came of them."""

    run_id: str
    exercise_id: str
    child_id: str
    started_at: str
    task_ids: tuple[str, ...]
    status: str = OPEN
    right: tuple[str, ...] = ()
    wrong: tuple[str, ...] = ()
    #: The challenges of this run, and the ones already counted.
    challenge_ids: tuple[str, ...] = ()
    counted: tuple[str, ...] = ()
    finished_at: str = ""


_TEXT = ("run_id", "exercise_id", "child_id", "started_at", "status", "finished_at")
_LISTS = ("task_ids", "right", "wrong", "challenge_ids", "counted")


def run_from_json(value: object) -> ExerciseRun:
    """Build a run from its stored JSON, refusing a broken one."""
    mapping = _as_mapping(value, "exercise run")
    fields: dict[str, object] = {}
    for key in _TEXT:
        text = mapping.get(key, "" if key == "finished_at" else None)
        if not isinstance(text, str):
            msg = f"exercise run: {key} must be text, got {text!r}"
            raise ValueError(msg)
        fields[key] = text
    for key in _LISTS:
        items = mapping.get(key, [])
        if not isinstance(items, list) or not all(isinstance(one, str) for one in items):
            msg = f"exercise run: {key} must be a list of ids"
            raise ValueError(msg)
        fields[key] = tuple(items)
    if fields["status"] not in (OPEN, PASSED, FAILED, EXPIRED):
        msg = f"exercise run: unknown status {fields['status']!r}"
        raise ValueError(msg)
    return ExerciseRun(**fields)  # type: ignore[arg-type]


def exercise_of(state: State, run: ExerciseRun) -> Exercise | None:
    """Return the configured exercise of a run, ``None`` when it is gone."""
    return next((one for one in state.exercises if one.exercise_id == run.exercise_id), None)


def _child(state: State, child_id: str) -> Child | None:
    return next((one for one in state.children if one.child_id == child_id), None)


def _matches(state: State, exercise: Exercise, task: Task) -> bool:
    """Whether a task passes the filter of a filter exercise."""
    payload = task.payload
    if exercise.filter_subject and (
        task_subject_of(task.task_id, task.kind.value, payload) != exercise.filter_subject
    ):
        return False
    if exercise.filter_grade is not None and task_grade(task) != exercise.filter_grade:
        return False
    if exercise.filter_lang and payload.get("lang") != exercise.filter_lang:
        return False
    if exercise.filter_tags:
        own = payload.get("tags")
        tags = {*(own if isinstance(own, list) else ()), *catalog_topics_of(task.task_id)}
        if not tags & set(exercise.filter_tags):
            return False
    if exercise.filter_set_ids:
        members = {
            task_id
            for one in state.task_sets
            if one.set_id in exercise.filter_set_ids
            for task_id in one.task_ids
        }
        if task.task_id not in members:
            return False
    return True


def exercise_candidates(state: State, exercise: Exercise, child: Child) -> list[Task]:
    """
    Return the tasks a run of this exercise may draw for this child.

    A fixed list is taken as the parent chose it (only the child's exceptions
    take a task away); a filter works on what the child gets through its task
    sets (class switch and exceptions included).
    """
    tasks = [task for task in state.tasks if not is_generated(task)]
    hidden = set(child.blocked_task_ids)
    if exercise.source == "tasks":
        by_id = {task.task_id: task for task in tasks}
        return [
            by_id[task_id]
            for task_id in exercise.task_ids
            if task_id in by_id and task_id not in hidden
        ]
    from .selector import next_grade  # noqa: PLC0415 -- the selector imports this module's peers

    grade = next_grade(child)
    return [
        task
        for task in tasks
        if task_offered(child, grade, task, state.task_sets) and _matches(state, exercise, task)
    ]


def open_run(state: State, child_id: str) -> ExerciseRun | None:
    """Return the child's open run whose exercise still reaches it, if any."""
    for run in state.exercise_runs:
        if run.child_id != child_id or run.status != OPEN:
            continue
        exercise = exercise_of(state, run)
        if exercise is not None and exercise_reaches(exercise, child_id):
            return run
    return None


def _later(now: str, finished_at: str, minutes: int) -> bool:
    """Whether ``minutes`` passed since ``finished_at``."""
    due = add_minutes("finished_at", finished_at or now, minutes)
    return parse_timestamp("now", now) >= parse_timestamp("due", due)


def due_exercise(state: State, child_id: str, now: str) -> Exercise | None:
    """Return the first exercise this child is due for, in configuration order."""
    for exercise in state.exercises:
        if not exercise_reaches(exercise, child_id) or not in_window(exercise, now):
            continue
        start = period_start(exercise, now)
        runs = [
            run
            for run in state.exercise_runs
            if run.child_id == child_id
            and run.exercise_id == exercise.exercise_id
            and (start is None or parse_timestamp("started_at", run.started_at) >= start)
        ]
        if not runs:
            return exercise
        if any(run.status == OPEN for run in runs):
            continue
        last = runs[-1]
        if exercise.repeat != "again" and any(run.status == PASSED for run in runs):
            continue
        if last.status in (PASSED, EXPIRED):
            return exercise
        if exercise.repeat == "once" and not exercise.retry_minutes:
            continue
        if _later(now, last.finished_at, exercise.retry_minutes):
            return exercise
    return None


def _draw(
    candidates: Sequence[Task], count: int, last: Sequence[str], source: random.Random
) -> tuple[str, ...]:
    """Draw ``count`` tasks, the ones the last run did not have first."""
    fresh = [task.task_id for task in candidates if task.task_id not in last]
    known = [task.task_id for task in candidates if task.task_id in last]
    source.shuffle(fresh)
    source.shuffle(known)
    return tuple((fresh + known)[:count])


def ensure_run(
    state: State,
    child_id: str,
    now: str,
    rng: random.Random | None = None,
    seed: int | None = None,
) -> State:
    """Start the run the child is due for, unless one is open; return the new state."""
    child = _child(state, child_id)
    if child is None or open_run(state, child_id) is not None:
        return state
    source = rng if rng is not None else random.Random(seed)  # noqa: S311 -- picks tasks only
    skipped: set[str] = set()
    while (exercise := due_exercise(_without(state, skipped), child_id, now)) is not None:
        candidates = exercise_candidates(state, exercise, child)
        if len(candidates) < exercise.count:
            # Too few tasks: the panel says so; the next exercise may still start.
            skipped.add(exercise.exercise_id)
            continue
        earlier = [
            run
            for run in state.exercise_runs
            if run.child_id == child_id and run.exercise_id == exercise.exercise_id
        ]
        last = earlier[-1].task_ids if earlier else ()
        number = 1 + max((_number(one.run_id) for one in earlier), default=0)
        run = ExerciseRun(
            run_id=f"{exercise.exercise_id}:{child_id}:{number}",
            exercise_id=exercise.exercise_id,
            child_id=child_id,
            started_at=now,
            task_ids=_draw(candidates, exercise.count, last, source),
        )
        kept = earlier[: max(0, len(earlier) - KEPT_RUNS + 1)]
        runs = tuple(one for one in state.exercise_runs if one not in kept or one.status == OPEN)
        return replace(state, exercise_runs=(*runs, run))
    return state


def _number(run_id: str) -> int:
    tail = run_id.rsplit(":", 1)[-1]
    return int(tail) if tail.isdigit() else 0


def _without(state: State, skipped: set[str]) -> State:
    """Return the state without the exercises that cannot start now."""
    if not skipped:
        return state
    return replace(
        state, exercises=tuple(one for one in state.exercises if one.exercise_id not in skipped)
    )


def pending_task_ids(state: State, run: ExerciseRun) -> tuple[str, ...]:
    """Return the tasks of a run that are neither decided nor on the child's desk."""
    done = {result.challenge_id for result in state.results}
    busy = {
        challenge.task.task_id
        for challenge in state.challenges
        if challenge.child_id == run.child_id and challenge.challenge_id not in done
    }
    decided = set(run.right) | set(run.wrong)
    return tuple(task for task in run.task_ids if task not in decided and task not in busy)


def run_of_task(state: State, child_id: str, task_id: str) -> ExerciseRun | None:
    """Return the child's open run that holds this task, if any."""
    run = open_run(state, child_id)
    return run if run is not None and task_id in run.task_ids else None


def record_challenge(state: State, challenge_id: str, child_id: str, task_id: str) -> State:
    """Note a new challenge in the run it belongs to."""
    run = run_of_task(state, child_id, task_id)
    if run is None:
        return state
    updated = replace(run, challenge_ids=(*run.challenge_ids, challenge_id))
    return _put(state, run, updated)


def _put(state: State, old: ExerciseRun, new: ExerciseRun) -> State:
    runs = tuple(new if one.run_id == old.run_id else one for one in state.exercise_runs)
    return replace(state, exercise_runs=runs)


def _outcome(state: State, challenge_id: str) -> str | None:
    """``right``, ``wrong``, ``skip`` (not tried) or ``None`` (not decided yet)."""
    result = next((one for one in state.results if one.challenge_id == challenge_id), None)
    challenge = next((one for one in state.challenges if one.challenge_id == challenge_id), None)
    if result is None or challenge is None:
        return None
    if result.correct:
        if result.approved is None:
            return None
        return "right" if result.attempts == 1 and result.approved else "wrong"
    if is_expiry_miss(challenge, result) and challenge.attempts_used == 0:
        return "skip"
    return "wrong"


def _settle(
    run: ExerciseRun, exercise: Exercise, child: Child, now: str
) -> tuple[ExerciseRun, Child]:
    """Close a run that passed or can no longer pass; a pass grants the reward."""
    if len(run.right) >= exercise.required:
        run = replace(run, status=PASSED, finished_at=now)
        if exercise.reward and exercise.reward not in child.privileges:
            child = replace(child, privileges=(*child.privileges, exercise.reward))
    elif len(run.wrong) > len(run.task_ids) - exercise.required:
        run = replace(run, status=FAILED, finished_at=now)
    return run, child


def _count(state: State, run: ExerciseRun) -> ExerciseRun:
    """Return the run with its decided first tries counted."""
    right, wrong, counted = list(run.right), list(run.wrong), list(run.counted)
    for challenge_id in run.challenge_ids:
        outcome = None if challenge_id in counted else _outcome(state, challenge_id)
        if outcome is None:
            continue
        counted.append(challenge_id)
        task_id = next(
            one.task.task_id for one in state.challenges if one.challenge_id == challenge_id
        )
        if outcome == "skip" or task_id in right or task_id in wrong:
            continue
        (right if outcome == "right" else wrong).append(task_id)
    return replace(run, right=tuple(right), wrong=tuple(wrong), counted=tuple(counted))


def sync_runs(state: State, now: str) -> State:
    """Count the decided first tries of every open run; settle the runs that ended."""
    result_state = state
    for run in state.exercise_runs:
        exercise = exercise_of(state, run) if run.status == OPEN else None
        child = _child(result_state, run.child_id)
        if exercise is None or child is None:
            continue
        if run_expired(exercise, run.started_at, now):
            # Its period or its dates ran out: neither passed nor failed (v0.17.1).
            result_state = _put(result_state, run, replace(run, status=EXPIRED, finished_at=now))
            continue
        updated, settled_child = _settle(_count(state, run), exercise, child, now)
        if updated == run and settled_child == child:
            continue
        result_state = _put(result_state, run, updated)
        if settled_child is not child:
            children = tuple(
                settled_child if one.child_id == child.child_id else one
                for one in result_state.children
            )
            result_state = replace(result_state, children=children)
    return result_state


def passed_pairs(before: State, after: State) -> tuple[tuple[str, str], ...]:
    """Return ``(child id, reward)`` for every run that passed in the transition."""
    passed = {run.run_id for run in before.exercise_runs if run.status == PASSED}
    pairs: list[tuple[str, str]] = []
    for run in after.exercise_runs:
        if run.status != PASSED or run.run_id in passed:
            continue
        exercise = exercise_of(after, run)
        if exercise is not None and exercise.reward:
            pairs.append((run.child_id, exercise.reward))
    return tuple(pairs)

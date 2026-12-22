"""
The **runs** of an exercise: one child's attempt at ``count`` tasks, graded 1..6.

A run (:class:`ExerciseRun`) is drawn when a child is due for an assignment and
lives in the stored state (``State.exercise_runs``), so it survives a restart.
The rules of v0.20.0:

* a child gets **only** tasks of its runs once the entry configures any
  exercise -- no free tasks; a child is due for an **assignment**
  (:mod:`.assignments`): enabled, meant for it and inside its date window;
* the tasks are drawn **live**: when a task is offered, the next one is picked
  at random from the filtered pool (never twice in the same run);
* only the **first** try of a task counts: right on the first answer (and,
  where a parent confirms, confirmed) is right, everything else is wrong;
* a task whose window closed without an answer counts as **not tried**: it is
  neither right nor wrong and comes back later in the same run;
* once all ``count`` tasks are answered the run gets a **grade** 1..6
  (:mod:`.grades`); it **passes** when the grade is at least as good as the
  assignment's ``pass_grade`` -- then the assignment's reward is granted once;
* afterwards the next run is due as :func:`due_assignment` says: ``once`` ends
  with a pass, ``again`` starts anew, ``daily``/``weekly``/``monthly`` wait for
  the next period (:mod:`.exercise_periods`); a failed run waits
  ``retry_minutes`` (``once`` without a wait never starts again). An open run
  past the assignment's window or period **expires**: neither passed nor failed.

Everything here is pure: a function takes a state and returns a new one.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .assignments import ExerciseAssignment, assignment_active
from .exercise_candidates import candidates_for, exercise_subject_of
from .exercise_periods import period_start, run_expired
from .exercise_run_model import (
    EXPIRED,
    FAILED,
    KEPT_RUNS,
    OPEN,
    PASSED,
    ExerciseRun,
    assignment_of,
    exercise_of,
    run_from_json,
)
from .grades import grade_for
from .timestamps import add_minutes, parse_timestamp
from .workflow_phases import is_expiry_miss

if TYPE_CHECKING:
    import random

    from .exercises import Exercise
    from .models import Child, State, Task

__all__ = [
    "ExerciseRun",
    "add_next_task",
    "assignment_of",
    "due_assignment",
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

def _child(state: State, child_id: str) -> Child | None:
    return next((one for one in state.children if one.child_id == child_id), None)


def open_run(state: State, child_id: str) -> ExerciseRun | None:
    """Return the child's open run whose exercise still exists, if any."""
    for run in state.exercise_runs:
        if run.child_id != child_id or run.status != OPEN:
            continue
        if exercise_of(state, run) is not None:
            return run
    return None


def _later(now: str, finished_at: str, minutes: int) -> bool:
    """Whether ``minutes`` passed since ``finished_at``."""
    due = add_minutes("finished_at", finished_at or now, minutes)
    return parse_timestamp("now", now) >= parse_timestamp("due", due)


def due_assignment(
    state: State, child_id: str, now: str
) -> tuple[ExerciseAssignment, Exercise] | None:
    """Return the first assignment this child is due for, in configuration order."""
    for assignment in state.assignments:
        if not assignment_active(assignment, child_id, now):
            continue
        exercise = next(
            (one for one in state.exercises if one.exercise_id == assignment.exercise_id), None
        )
        if exercise is None or not exercise.enabled:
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
            return assignment, exercise
        if any(run.status == OPEN for run in runs):
            continue
        last = runs[-1]
        if exercise.repeat != "again" and any(run.status == PASSED for run in runs):
            continue
        if last.status in (PASSED, EXPIRED):
            return assignment, exercise
        if exercise.repeat == "once" and not exercise.retry_minutes:
            continue
        if _later(now, last.finished_at, exercise.retry_minutes):
            return assignment, exercise
    return None


def ensure_run(state: State, child_id: str, now: str) -> State:
    """
    Start the run the child is due for, unless one is open; return the new state.

    The run starts **empty**: its tasks are drawn live, one after the other,
    when the child works through it (:func:`add_next_task`).
    """
    child = _child(state, child_id)
    if child is None or open_run(state, child_id) is not None:
        return state
    skipped: set[str] = set()
    while (found := due_assignment(_without(state, skipped), child_id, now)) is not None:
        assignment, exercise = found
        candidates = candidates_for(state, exercise, child)
        if len(candidates) < exercise.count:
            # Too few tasks: the panel says so; the next assignment may still start.
            skipped.add(assignment.assignment_id)
            continue
        earlier = [
            run
            for run in state.exercise_runs
            if run.child_id == child_id and run.exercise_id == exercise.exercise_id
        ]
        number = 1 + max((_number(one.run_id) for one in earlier), default=0)
        run = ExerciseRun(
            run_id=f"{exercise.exercise_id}:{child_id}:{number}",
            exercise_id=exercise.exercise_id,
            child_id=child_id,
            started_at=now,
            assignment_id=assignment.assignment_id,
            subject=exercise_subject_of(exercise, candidates),
        )
        kept = earlier[: max(0, len(earlier) - KEPT_RUNS + 1)]
        runs = tuple(one for one in state.exercise_runs if one not in kept or one.status == OPEN)
        return replace(state, exercise_runs=(*runs, run))
    return state


def _number(run_id: str) -> int:
    tail = run_id.rsplit(":", 1)[-1]
    return int(tail) if tail.isdigit() else 0


def _without(state: State, skipped: set[str]) -> State:
    """Return the state without the assignments that cannot start now."""
    if not skipped:
        return state
    return replace(
        state,
        assignments=tuple(one for one in state.assignments if one.assignment_id not in skipped),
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


def add_next_task(
    state: State, run: ExerciseRun, source: random.Random
) -> tuple[State, ExerciseRun, Task | None]:
    """Draw the next task live from the filtered pool and append it to the run."""
    exercise = exercise_of(state, run)
    child = _child(state, run.child_id)
    if exercise is None or child is None or len(run.task_ids) >= exercise.count:
        return state, run, None
    candidates = candidates_for(state, exercise, child)
    drawn = set(run.task_ids)
    fresh = [task for task in candidates if task.task_id not in drawn]
    if not fresh:
        return state, run, None
    earlier = [
        other
        for other in state.exercise_runs
        if other.child_id == run.child_id
        and other.exercise_id == run.exercise_id
        and other.run_id != run.run_id
    ]
    last_ids = set(earlier[-1].task_ids) if earlier else set()
    preferred = [task for task in fresh if task.task_id not in last_ids] or fresh
    pick = source.choice(preferred)
    updated = replace(run, task_ids=(*run.task_ids, pick.task_id))
    return _put(state, run, updated), updated, pick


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
    run: ExerciseRun,
    exercise: Exercise,
    assignment: ExerciseAssignment | None,
    child: Child,
    now: str,
) -> tuple[ExerciseRun, Child]:
    """Close a run once all ``count`` tasks are answered; grade it and grant the reward."""
    decided = len(run.right) + len(run.wrong)
    if decided < exercise.count:
        return run, child
    grade = grade_for(len(run.right), decided)
    passed = (
        assignment is not None and grade is not None and grade <= assignment.pass_grade
    )
    run = replace(
        run, status=PASSED if passed else FAILED, finished_at=now, grade=grade
    )
    if (
        passed
        and assignment is not None
        and assignment.reward
        and assignment.reward not in child.privileges
    ):
        child = replace(child, privileges=(*child.privileges, assignment.reward))
    return run, child


def _count(state: State, run: ExerciseRun) -> ExerciseRun:
    """Return the run with its decided first tries counted."""
    right, wrong, counted = list(run.right), list(run.wrong), list(run.counted)
    task_ids = list(run.task_ids)
    for challenge_id in run.challenge_ids:
        outcome = None if challenge_id in counted else _outcome(state, challenge_id)
        if outcome is None:
            continue
        counted.append(challenge_id)
        task_id = next(
            one.task.task_id for one in state.challenges if one.challenge_id == challenge_id
        )
        if outcome == "skip":
            # Not tried: it leaves the run and may be drawn again later.
            if task_id in task_ids and task_id not in right and task_id not in wrong:
                task_ids.remove(task_id)
            continue
        if task_id in right or task_id in wrong:
            continue
        (right if outcome == "right" else wrong).append(task_id)
    return replace(
        run,
        right=tuple(right),
        wrong=tuple(wrong),
        counted=tuple(counted),
        task_ids=tuple(task_ids),
    )


def sync_runs(state: State, now: str) -> State:
    """Count the decided first tries of every open run; settle the runs that ended."""
    result_state = state
    for run in state.exercise_runs:
        if run.status != OPEN:
            continue
        exercise = exercise_of(state, run)
        child = _child(result_state, run.child_id)
        assignment = assignment_of(state, run)
        if exercise is None or child is None:
            continue
        if (
            not exercise.enabled
            or assignment is None
            or not assignment.enabled
            or run_expired(exercise, assignment, run.started_at, now)
        ):
            # The exercise or its assignment is paused or gone, or its period or window ran out.
            result_state = _put(result_state, run, replace(run, status=EXPIRED, finished_at=now))
            continue
        updated, settled_child = _settle(_count(state, run), exercise, assignment, child, now)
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
        assignment = assignment_of(after, run)
        if assignment is not None and assignment.reward:
            pairs.append((run.child_id, assignment.reward))
    return tuple(pairs)


def exercise_candidates(state: State, exercise: Exercise, child: Child) -> list[Task]:
    """Return the candidate tasks of an exercise for one child."""
    return candidates_for(state, exercise, child)

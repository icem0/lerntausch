"""
Task allocation and adaptive scheduling for LernTausch (AP05).

The selector decides which learning tasks to hand to which child. Two concerns
are separated and then wired together:

Allocation (``allocate``)
    Distributes a pool of candidate tasks fairly over the enrolled children in a
    round-robin fashion (fair-share): the per-child task counts differ by at most
    one, a child never receives the same task twice within one batch, and every
    candidate task is handed out at most once. A task matches a child only when
    its difficulty grade equals the child's effective grade (grade-matched
    rotation); tasks without a grade marker (the non-math kinds) are grade-neutral
    and match every child. The randomness that chooses tasks and rotates the child
    order is injectable and seedable, so a fixed seed reproduces the exact same
    allocation. The standard library PRNG is deliberate here (see ``generators.py``
    for the same rationale): allocations must be reproducible for tests and the
    workflow layer and never protect anything.

Adaptive grading (``next_grade``)
    Each child's effective grade tracks recent performance: after two consecutive
    correct results it steps up (capped at ``MAX_GRADE``), after two consecutive
    wrong results it steps down (floored at ``MIN_GRADE``); anything else leaves it
    unchanged. ``generate_allocation`` feeds this back into allocation by generating
    each child's task pool at that child's ``next_grade`` before distributing it.

Challenge lifecycle (AP02)
    Children who are currently locked out are skipped: a child whose ``locked_until``
    timestamp lies in the future relative to ``now`` receives no task. The ``max_attempts``
    and ``expiry_minutes`` windows live on the ``Challenge`` objects that the workflow
    layer (AP06) builds from these ``Assignment`` results and are validated there.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from .generators import generate_math_batch, seeded_random
from .validation import MAX_GRADE, MIN_GRADE, validate_grade

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .models import Child, State, Task, TaskResult

_RANDOM = random.Random
ADAPTIVE_STREAK = 2

__all__ = [
    "ADAPTIVE_STREAK",
    "Assignment",
    "allocate",
    "eligible_children",
    "generate_allocation",
    "next_grade",
    "results_for_child",
    "task_grade",
]


@dataclass(frozen=True)
class Assignment:
    """One task handed to one child: the selector's public outcome."""

    child_id: str
    task: Task


def _rng_source(rng: random.Random | None, seed: int | None) -> random.Random:
    """Return the randomness to use: an explicit ``rng`` wins over ``seed``."""
    if rng is not None:
        return rng
    if seed is not None:
        return seeded_random(seed)
    return _RANDOM()


def task_grade(task: Task) -> int | None:
    """
    Read the school grade encoded in a task id, or ``None`` if untagged.

    Math task ids embed the grade (``math:g7:12/4``); other kinds carry no
    difficulty marker and are therefore grade-neutral.
    """
    prefix = "math:g"
    if not task.task_id.startswith(prefix):
        return None
    number, separator, _ = task.task_id[len(prefix):].partition(":")
    if not separator or not number.isdigit():
        return None
    grade = int(number)
    if grade < MIN_GRADE or grade > MAX_GRADE:
        return None
    return grade


def _grade_ok(grade: int, task: Task) -> bool:
    """Accept a task when its grade matches the child's grade or is untagged."""
    task_grade_value = task_grade(task)
    return task_grade_value is None or task_grade_value == grade


def _is_locked(child: Child, now: str | None) -> bool:
    """
    Decide whether a child's lockout is still active at ``now``.

    Without ``now`` a set ``locked_until`` is treated as active (conservative);
    otherwise the ISO-8601 timestamp is compared directly.
    """
    if child.locked_until is None:
        return False
    if now is None:
        return True
    return datetime.fromisoformat(child.locked_until) > datetime.fromisoformat(now)


def results_for_child(state: State, child_id: str) -> tuple[TaskResult, ...]:
    """Return this child's recorded results in stored (oldest to newest) order."""
    return tuple(result for result in state.results if result.child_id == child_id)


def eligible_children(state: State, now: str | None = None) -> tuple[Child, ...]:
    """Return the children who are not currently locked out, in document order."""
    return tuple(child for child in state.children if not _is_locked(child, now))


def next_grade(child: Child, recent_results: Sequence[TaskResult]) -> int:
    """
    Adapt a child's grade from its two most recent results.

    Two consecutive correct results step the grade up (never past ``MAX_GRADE``),
    two consecutive wrong results step it down (never below ``MIN_GRADE``); a
    mixed pair, a single result or none leave the grade unchanged. Only one step
    is taken per call regardless of a longer streak.
    """
    grade = validate_grade(child.grade, "child.grade")
    outcomes = [result.correct for result in recent_results if result.child_id == child.child_id]
    if len(outcomes) < ADAPTIVE_STREAK:
        return grade
    recent = outcomes[-ADAPTIVE_STREAK:]
    if all(recent):
        return min(grade + 1, MAX_GRADE)
    if not any(recent):
        return max(grade - 1, MIN_GRADE)
    return grade


def _effective_grade(state: State, child: Child) -> int:
    """Return the grade this child should be served at, given its recorded history."""
    return next_grade(child, results_for_child(state, child.child_id))


def _eligible_lists(
    state: State,
    active: Sequence[Child],
    pool: Sequence[Task],
    source: random.Random,
) -> dict[str, list[Task]]:
    """Return the grade-matching candidates per child, shuffled deterministically."""
    eligible: dict[str, list[Task]] = {}
    for child in active:
        grade = _effective_grade(state, child)
        matching = [task for task in pool if _grade_ok(grade, task)]
        source.shuffle(matching)
        eligible[child.child_id] = matching
    return eligible


def _hand_out(
    order: Sequence[Child],
    eligible: dict[str, list[Task]],
    rounds: int,
) -> dict[str, list[Task]]:
    """Serve candidate tasks round-robin so per-child counts stay balanced."""
    used: set[str] = set()
    pointers = dict.fromkeys(eligible, 0)
    taken: dict[str, list[Task]] = {key: [] for key in eligible}
    for _ in range(rounds):
        progressed = False
        for child in order:
            key = child.child_id
            bucket = eligible[key]
            index = pointers[key]
            while index < len(bucket) and bucket[index].task_id in used:
                index += 1
            if index >= len(bucket):
                pointers[key] = index
                continue
            task = bucket[index]
            pointers[key] = index + 1
            used.add(task.task_id)
            taken[key].append(task)
            progressed = True
        if not progressed:
            break
    return taken


def allocate(
    state: State,
    candidates: Sequence[Task],
    rng: random.Random | None = None,
    *,
    now: str | None = None,
    seed: int | None = None,
    per_child: int | None = None,
) -> list[Assignment]:
    """
    Distribute a task pool fairly over the children who are not locked out.

    Children are served round-robin so their task counts differ by at most one; a
    task is only offered to a child whose (effective) grade matches the task's
    difficulty grade, and each candidate task is used at most once, so no child
    ever receives the same task twice within one batch. ``per_child`` caps the
    number of tasks each child receives; without it the whole pool is consumed.
    The randomness (task choice plus child rotation) is injectable through ``rng``
    or ``seed``; a fixed seed reproduces the identical allocation. Locked-out
    children (``locked_until`` in the future relative to ``now``) are skipped.
    """
    active = eligible_children(state, now)
    pool = tuple(candidates)
    if per_child is not None and per_child < 1:
        msg = f"allocation: expected at least one task per child, got {per_child!r}"
        raise ValueError(msg)
    if not active or not pool:
        return []
    source = _rng_source(rng, seed)
    eligible = _eligible_lists(state, active, pool, source)
    offset = source.randrange(len(active))
    order = active[offset:] + active[:offset]
    rounds = per_child if per_child is not None else len(pool)
    taken = _hand_out(order, eligible, rounds)
    assignments: list[Assignment] = []
    for child in active:
        for task in taken[child.child_id]:
            assignments.append(Assignment(child_id=child.child_id, task=task))
    return assignments


def generate_allocation(
    state: State,
    rng: random.Random | None = None,
    *,
    seed: int | None = None,
    now: str | None = None,
    per_child: int = 1,
) -> list[Assignment]:
    """
    Build each child's pool at its adaptive ``next_grade`` and allocate it fairly.

    This wires the adaptive rules into allocation: before distributing, every
    eligible child's candidate tasks are generated at that child's effective grade
    (the grade ``next_grade`` would move them to given recent results), so harder
    or easier tasks follow performance. The pool is then handed to ``allocate``
    using the same randomness stream, keeping the whole run reproducible for a
    fixed seed.
    """
    active = eligible_children(state, now)
    if not active:
        return []
    source = _rng_source(rng, seed)
    pool: list[Task] = []
    for child in active:
        grade = _effective_grade(state, child)
        pool.extend(generate_math_batch(grade, per_child, source))
    return allocate(state, pool, source, now=now, per_child=per_child)

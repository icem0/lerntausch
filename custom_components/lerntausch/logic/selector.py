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

Filters (AP58)
    The **filters** of a child (``Child.allowed_task_ids``/``allowed_topics`` and
    ``blocked_task_ids``/``blocked_topics``, **Q17** of ``docs/WORKINGPLAN.md``
    §13) are applied here too, through :func:`task_allowed` of
    :mod:`.task_filters`: a **non-empty whitelist** restricts the candidates
    first, the **blacklist** removes afterwards, and a task that is struck out
    never reaches the randomness that picks one. Because this module is the only
    place a task is picked, it is the only place the filters exist -- and a
    child without filters keeps behaving exactly as before.

Adaptive grading (``next_grade``)
    Each child's effective grade is their school-year class plus the streak they
    have collected: two correct answers in a row lift the class one step, two
    wrong answers in a row lower it, anything else leaves it standing. The
    streak is persisted **on the child** (AP38), so the class no longer wobbles
    with the last two results and survives the pruning of the result history.
    ``generate_allocation`` feeds this back into allocation by generating each
    child's task pool at that child's ``next_grade`` before distributing it.
    A result of a task that carries **no** grade does not steer the grade at all
    (AP33): its difficulty is unknown, so it must not move a child up or down.

The pool (AP33)
    The pool is the tasks the entry **configures** (``state.tasks``) -- they are
    what a rule names, so they are what unlocks a privilege -- plus the generated
    math tasks as a **fallback** for the children no configured task fits. The
    configured tasks are handed out first, so a configured task is never crowded
    out by a generated one, and a task the child already solved is not offered
    again (the rule may well name a second task that is still open).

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
from .task_filters import filters_configured, task_allowed
from .validation import MAX_GRADE, MIN_GRADE, clamp_streak, validate_grade, validate_streak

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
    "grade_matches",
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
    Read the school grade of a task, or ``None`` if it carries none.

    The **payload** comes first (AP33): a task the entry configures by hand
    names its class there (``{"grade": 3}``), because its id (``math-7-3``) says
    nothing about the difficulty. Only a generated math task encodes the class in
    its id (``math:g7:12/4``); other kinds carry no difficulty marker and are
    therefore grade-neutral.
    """
    payload_grade = task.payload.get("grade")
    if isinstance(payload_grade, int) and not isinstance(payload_grade, bool):
        if MIN_GRADE <= payload_grade <= MAX_GRADE:
            return payload_grade
        return None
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
    """
    Accept a task when its grade matches the child's class -- or is one step off.

    A task **without** a class is accepted for every child: its difficulty is
    unknown, so it says nothing about the child's level (AP33).

    The tolerance of one class exists because the class follows the child's
    streak (AP38) and the streak is bounded to one step. A task of the child's
    **school-year** class is therefore always within reach: without the
    tolerance a child who answered twice in a row would lose the tasks the
    entry configures -- and with them the privileges those rules unlock. The
    rotation must not become unreachable because a child learned something.
    """
    task_grade_value = task_grade(task)
    if task_grade_value is None:
        return True
    return abs(task_grade_value - grade) <= 1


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


def next_grade(child: Child) -> int:
    """
    Return the class a child is served at: their school-year class plus their streak.

    The streak lives on the child (``Child.streak``, AP38) and counts the class
    steps their streaks of answers have earned: two correct answers in a row
    lift the class one step, two wrong answers in a row lower it, and a mixed
    pair leaves the class where it stands.  Because the streak belongs to the
    child, the class no longer wobbles with the last two results and survives
    the pruning of the result history.
    """
    grade = validate_grade(child.grade, "child.grade")
    streak = clamp_streak(validate_streak(child.streak, "child.streak"))
    return min(max(grade + streak, MIN_GRADE), MAX_GRADE)


def _effective_grade(child: Child) -> int:
    """Return the grade this child should be served at."""
    return next_grade(child)


def grade_matches(child: Child, task: Task) -> bool:
    """
    Report whether the task fits the child's class -- the selector's own rule.

    This is the question :func:`_grade_ok` answers for the allocation, in the
    shape a caller **outside** the selector needs: the **reward request** of
    **AP61** offers a task a rule names, and it may only offer one the child
    could work on -- the same rule the allocation follows, so a requested task
    is never a task the rotation would have refused.
    """
    return _grade_ok(_effective_grade(child), task)


def _eligible_lists(
    state: State,
    active: Sequence[Child],
    pool: Sequence[Task],
    source: random.Random,
) -> dict[str, list[Task]]:
    """Return the grade- and filter-matching candidates per child, shuffled deterministically."""
    eligible: dict[str, list[Task]] = {}
    for child in active:
        grade = _effective_grade(child)
        matching = [
            task
            for task in pool
            if _grade_ok(grade, task) and task_allowed(child, task)
        ]
        source.shuffle(matching)
        eligible[child.child_id] = matching
    return eligible


def _hand_out(
    order: Sequence[Child],
    eligible: dict[str, list[Task]],
    rounds: int,
    reusable: frozenset[str] = frozenset(),
) -> dict[str, list[Task]]:
    """
    Serve candidate tasks round-robin so per-child counts stay balanced.

    A task in ``reusable`` -- one the entry **configures** (AP33) -- is a
    template: several children may work on it at the same time, so it is not
    consumed. A generated task is handed out once, so no child gets the same
    sum twice in one batch.
    """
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
            if task.task_id not in reusable:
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
    reusable: frozenset[str] = frozenset(),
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

    The tasks named in ``reusable`` are exempt from the "at most once" rule: a
    task the entry **configures** is a template that several children may work
    on at the same time (AP33).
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
    # **AP58** (**Q17**): filters that strike out the **whole** pool are a setting
    # the parent cannot read off the card, so the children at fault are named --
    # but only when a child actually configures a filter, so an unmatched pool
    # without filters keeps its old meaning of "nothing to hand out".
    filtered = tuple(child.child_id for child in active if filters_configured(child))
    if filtered and not any(eligible[child.child_id] for child in active):
        msg = (
            f"allocation: the task filters of children {filtered} leave no candidate "
            f"task in the pool of {len(pool)}"
        )
        raise ValueError(msg)
    offset = source.randrange(len(active))
    order = active[offset:] + active[:offset]
    rounds = per_child if per_child is not None else len(pool)
    taken = _hand_out(order, eligible, rounds, reusable)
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

    The pool is built in two layers (AP33):

    1. the tasks the entry **configures** (``state.tasks``) -- they are what a
       rule names, so they are what unlocks a privilege. A configured task
       reaches the child whose class it fits; a task that carries no class is
       offered to every child (backwards compatibility).
    2. the **generated** math tasks as the fallback for the children no
       configured task fits -- so a child without configured tasks still gets
       something to do.

    A task the child already solved is not offered again, so a rule that names
    two tasks still has its second one open. The allocation itself is the same
    fair distribution as before, using the same randomness stream, so a fixed
    seed reproduces the identical allocation.
    """
    active = eligible_children(state, now)
    if not active:
        return []
    source = _rng_source(rng, seed)
    solved = {result.task_id for result in state.results if result.correct}
    configured = [task for task in state.tasks if task.task_id not in solved]
    reusable = frozenset(task.task_id for task in configured)
    pool: list[Task] = []
    for child in active:
        grade = _effective_grade(child)
        fitting = [
            task
            for task in configured
            if _grade_ok(grade, task) and task_allowed(child, task)
        ]
        if fitting:
            pool.extend(fitting[:per_child])
            continue
        generated = generate_math_batch(grade, per_child, source)
        fallback = [task for task in generated if task_allowed(child, task)]
        if fallback:
            pool.extend(fallback)
            continue
        # **AP58** (**Q17**): filters that leave a child **without any task** are a
        # setting the parent cannot read off an empty card, so name the child and
        # its lists -- the generated fallback does not help, since a generated
        # task is no catalog entry and therefore carries no topic at all.
        if filters_configured(child):
            allowed = child.allowed_task_ids + child.allowed_topics
            blocked = child.blocked_task_ids + child.blocked_topics
            msg = (
                f"generate_allocation: child {child.child_id!r} has no task left to offer: "
                f"the whitelist {allowed} names no fitting task and the blacklist {blocked} "
                "strikes the rest -- a generated task carries no topic, so only a task "
                "id whitelists one"
            )
            raise ValueError(msg)
    return allocate(state, pool, source, now=now, per_child=per_child, reusable=reusable)

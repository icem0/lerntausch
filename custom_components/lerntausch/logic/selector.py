"""
Task allocation and adaptive scheduling for LernTausch.

The selector decides which learning tasks to hand to which child. Two concerns
are separated and then wired together:

Allocation (``allocate``)
    Distributes a pool of candidate tasks fairly over the enrolled children in a
    round-robin fashion (fair-share): the per-child task counts differ by at most
    one, a child never receives the same task twice within one batch, and every
    candidate task is handed out at most once. A task matches a child when its
    class fits the child's (effective) grade: a **configured** task keeps the
    tolerance of one class, so the tasks the entry configures stay
    reachable when the streak moves the class; a **generated** task belongs to
    **exactly** the class it was generated for, so the questions of a class are
    that class's own. Tasks without a grade marker (the non-math kinds) are
    grade-neutral and match every child. The randomness that chooses tasks and
    rotates the child order is injectable and seedable, so a fixed seed
    reproduces the exact same allocation. The standard library PRNG is
    deliberate here (see ``generators.py`` for the same rationale): allocations
    must be reproducible for tests and the workflow layer and never protect
    anything.

Filters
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
    streak is persisted **on the child**, so the class no longer wobbles
    with the last two results and survives the pruning of the result history.
    ``generate_allocation`` feeds this back into allocation by generating each
    child's task pool at that child's ``next_grade`` before distributing it.
    A result of a task that carries **no** grade does not steer the grade at all:
    its difficulty is unknown, so it must not move a child up or down.

The pool
    The pool is the tasks the entry **configures** (``state.tasks``) -- they are
    what a rule names, so they are what unlocks a privilege -- plus the generated
    math tasks as a **fallback** for the children no configured task fits. The
    configured tasks are handed out first, so a configured task is never crowded
    out by a generated one, and a task the child already solved is not offered
    again (the rule may well name a second task that is still open).

    The **questions of a class are drawn once** (:mod:`.selector_pool`): every
    child of a class that waits for a question shares one batch of pairwise
    distinct questions, and each of them takes one. Before AP78 every child
    drew a batch of their own, two batches of the same class could hold the same
    question, and the second child of the class then received **nothing** --
    the "no new challenge" the workflow reported. One batch per class makes
    that impossible, and the class's capacity bounds it honestly: a class that
    runs out of distinct questions says so instead of repeating one.

The class of a task
    The class of a task is read in exactly one place (:func:`task_grade` of
    :mod:`.selector_pool`, re-exported here), so the selector, the progress
    account and the reward request cannot disagree about it.

Challenge lifecycle
    Children who are currently locked out are skipped: a child whose ``locked_until``
    timestamp lies in the future relative to ``now`` receives no task. The ``max_attempts``
    and ``expiry_minutes`` windows live on the ``Challenge`` objects that the workflow
    layer builds from these ``Assignment`` results and are validated there.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .generators import seeded_random
from .selector_pool import build_pool, grade_ok, is_generated, task_grade
from .task_filters import filters_configured, task_allowed
from .timestamps import parse_timestamp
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
    "offered_task_ids",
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
    return parse_timestamp("child.locked_until", child.locked_until) > parse_timestamp(
        "now", now
    )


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

    This is the question :func:`.selector_pool.grade_ok` answers for the
    allocation, in the shape a caller **outside** the selector needs: the
    **reward request** of **AP61** offers a task a rule names, and it may only
    offer one the child could work on -- the same rule the allocation follows,
    so a requested task is never a task the rotation would have refused.
    """
    return grade_ok(_effective_grade(child), task)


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
            if grade_ok(grade, task) and task_allowed(child, task, state.task_sets)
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

    A task in ``reusable`` -- one the entry **configures** -- is a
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
    on at the same time.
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
    # Filters that strike out the **whole** pool are a setting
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

    The pool is built in two layers:

    1. the **templates** -- the tasks the entry **configures**
       (``state.tasks``) -- they are what a rule names, so they are what
       unlocks a privilege. They are *reusable*: several children may work on
       the same one at the same time. A configured task reaches the child whose
       class it fits; a task that carries no class is offered to every child
       (backwards compatibility).
    2. the **computations** -- the generated math questions as the fallback for
       the children no configured task reaches -- so a child without configured
       tasks still gets something to do. The questions of a class are drawn
       **once** and handed out one by one, so two children of the same
       class never receive the same sum.

    A task the child already solved is not offered again, so a rule that names
    two tasks still has its second one open. The allocation itself is the same
    fair distribution as before, using the same randomness stream, so a fixed
    seed reproduces the identical allocation.
    """
    active = eligible_children(state, now)
    if not active:
        return []
    source = _rng_source(rng, seed)
    grades = {child.child_id: _effective_grade(child) for child in active}
    pool = build_pool(state, active, grades, source, per_child)
    assignments = allocate(
        state,
        pool.tasks,
        source,
        now=now,
        per_child=per_child,
        reusable=pool.reusable,
    )
    served: dict[str, list[Task]] = {}
    for assignment in assignments:
        served.setdefault(assignment.child_id, []).append(assignment.task)
    ordered: list[Assignment] = []
    for child in active:
        for task in served.get(child.child_id, []):
            ordered.append(Assignment(child_id=child.child_id, task=task))
        for task in pool.questions.get(child.child_id, ()):
            ordered.append(Assignment(child_id=child.child_id, task=task))
    return ordered


def offered_task_ids(state: State, child: Child) -> tuple[str, ...]:
    """
    Return the configured tasks the rotation may offer this child, in order.

    The same rule the allocation follows -- the class (with the streak), the
    task sets and the child's filters -- so the panel can show who gets what.
    A solved task is not left out: the question here is the assignment.
    """
    grade = _effective_grade(child)
    return tuple(
        task.task_id
        for task in state.tasks
        if not is_generated(task)
        and grade_ok(grade, task)
        and task_allowed(child, task, state.task_sets)
    )

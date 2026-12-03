"""Allocation and adaptive scheduling tests for the LernTausch selector (AP05)."""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    ADAPTIVE_STREAK,
    MAX_GRADE,
    MIN_GRADE,
    Assignment,
    Child,
    State,
    Task,
    TaskKind,
    TaskResult,
    allocate,
    eligible_children,
    generate_allocation,
    generate_math_batch,
    next_grade,
    seeded_random,
    task_grade,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def result(child_id: str, correct: bool) -> TaskResult:
    """Build one result for ``child_id`` with the given verdict."""
    return TaskResult(
        challenge_id=f"ch-{child_id}",
        child_id=child_id,
        task_id="t1",
        correct=correct,
        attempts=1,
        given_answer=1 if correct else None,
        resolved_at="2026-12-03T16:00:00",
    )


def grade_of(assignments: list[Assignment]) -> dict[str, list[Task]]:
    """Group assigned tasks by child id, preserving allocation order."""
    grouped: dict[str, list[Task]] = {}
    for assignment in assignments:
        grouped.setdefault(assignment.child_id, []).append(assignment.task)
    return grouped


def test_allocation_fair_share() -> None:
    """Round-robin keeps per-child counts within one and never repeats a task."""
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Ben", grade=3),
        Child(child_id="c3", name="Cid", grade=3),
    )
    state = State(children=children)
    pool = generate_math_batch(3, 7, seed=5)
    assignments = allocate(state, pool, seeded_random(9))
    grouped = grade_of(assignments)
    counts = [len(grouped.get(child.child_id, [])) for child in children]
    expect(sum(counts) == 7, "every task handed out exactly once")
    expect(max(counts) - min(counts) <= 1, "fair-share: counts differ by at most one")
    ids = tuple(assignment.task.task_id for assignment in assignments)
    expect(len(set(ids)) == len(ids), "no candidate task reused across children")
    for child in children:
        child_ids = [task.task_id for task in grouped.get(child.child_id, [])]
        expect(len(set(child_ids)) == len(child_ids), "a child never gets the same task twice")


def test_allocation_deterministic_with_seed() -> None:
    """The same pool and the same seed reproduce the identical allocation."""
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Ben", grade=3),
    )
    state = State(children=children)
    first = allocate(state, generate_math_batch(3, 4, seed=7), seeded_random(11), per_child=2)
    second = allocate(state, generate_math_batch(3, 4, seed=7), seeded_random(11), per_child=2)
    expect(tuple(first) == tuple(second), "a fixed seed replays the allocation")
    expect(len(first) == 4, "both children received their cap of two tasks")
    replay = seeded_random(11)
    stream = allocate(state, generate_math_batch(3, 4, seed=7), replay, per_child=2)
    expect(tuple(stream) == tuple(second), "replay matches regardless of instance identity")


def test_allocation_grade_matched() -> None:
    """Each child only receives tasks matching their own difficulty grade."""
    state = State(
        children=(
            Child(child_id="lo", name="Low", grade=2),
            Child(child_id="hi", name="High", grade=9),
        )
    )
    pool = generate_math_batch(2, 2, seed=1) + generate_math_batch(9, 2, seed=2)
    assignments = allocate(state, pool, seeded_random(3), per_child=2)
    grouped = grade_of(assignments)
    expect(len(grouped.get("lo", [])) == 2, "the grade-2 child got two tasks")
    expect(len(grouped.get("hi", [])) == 2, "the grade-9 child got two tasks")
    for task in grouped.get("lo", []):
        expect(task_grade(task) == 2, "grade-2 child only saw grade-2 tasks")
    for task in grouped.get("hi", []):
        expect(task_grade(task) == 9, "grade-9 child only saw grade-9 tasks")


def test_allocation_no_locked_child_and_rotation() -> None:
    """A locked-out child is skipped; the rest still share the pool fairly."""
    now = "2026-12-04T00:00:00"
    state = State(
        children=(
            Child(child_id="free", name="Free", grade=3),
            Child(child_id="gone", name="Gone", grade=3, locked_until="2026-12-05T00:00:00"),
        )
    )
    active = eligible_children(state, now=now)
    expect(tuple(child.child_id for child in active) == ("free",), "the locked child is skipped")
    pool = generate_math_batch(3, 4, seed=4)
    assignments = allocate(state, pool, seeded_random(2), now=now, per_child=2)
    assigned = {assignment.child_id for assignment in assignments}
    expect(assigned == {"free"}, "the locked child receives no task")
    expect(len(assignments) == 2, "the free child still got their share")
    later = "2026-12-06T00:00:00"
    expect(len(eligible_children(state, later)) == 2, "the lockout expires after now")
    no_now = eligible_children(state)
    expect(len(no_now) == 1, "without now a set lockout counts as active")


def test_next_grade_adaptive_thresholds() -> None:
    """Two-in-a-row steers the grade, everything else leaves it unchanged."""
    child = Child(child_id="c1", name="Ada", grade=5)
    expect(ADAPTIVE_STREAK == 2, "streak length is two")
    up = next_grade(child, [result("c1", True), result("c1", True)])
    expect(up == 6, "two correct grades up")
    down = next_grade(child, [result("c1", False), result("c1", False)])
    expect(down == 4, "two wrong grades down")
    mixed = next_grade(child, [result("c1", True), result("c1", False)])
    expect(mixed == 5, "a mixed pair leaves the grade unchanged")
    expect(next_grade(child, [result("c1", True)]) == 5, "a single result changes nothing")
    expect(next_grade(child, []) == 5, "no results leaves the grade unchanged")
    three = [result("c1", True), result("c1", True), result("c1", True)]
    expect(next_grade(child, three) == 6, "only one step per call, no ramping")
    capped = Child(child_id="top", name="Top", grade=MAX_GRADE)
    expect(next_grade(capped, [result("top", True), result("top", True)]) == MAX_GRADE, "cap 12")
    floor = Child(child_id="low", name="Low", grade=MIN_GRADE)
    expect(next_grade(floor, [result("low", False), result("low", False)]) == MIN_GRADE, "floor 1")
    expect(
        next_grade(child, [result("other", True), result("other", True), result("c1", False)]) == 5,
        "results of other children are ignored",
    )
    with pytest.raises(ValueError, match="between 1 and 12"):
        next_grade(Child(child_id="bad", name="Bad", grade=0), [])


def test_generate_allocation_adaptive_grade() -> None:
    """Generation happens at each child's adaptive ``next_grade``."""
    down_child = Child(child_id="weak", name="Weak", grade=4)
    state_down = State(
        children=(down_child,),
        results=(result("weak", False), result("weak", False)),
    )
    assignments = generate_allocation(state_down, seeded_random(6), per_child=2)
    expect(len(assignments) == 2, "the child got their share")
    for assignment in assignments:
        expect(task_grade(assignment.task) == 3, "tasks generated one grade lower")
    up_child = Child(child_id="sharp", name="Sharp", grade=4)
    state_up = State(
        children=(up_child,),
        results=(result("sharp", True), result("sharp", True)),
    )
    for assignment in generate_allocation(state_up, seeded_random(6), per_child=2):
        expect(task_grade(assignment.task) == 5, "tasks generated one grade higher")


def test_generate_allocation_skips_locked_and_empty() -> None:
    """No children means no tasks; a locked child gets nothing."""
    expect(generate_allocation(State(), seeded_random(1)) == [], "no children, no tasks")
    locked = State(
        children=(Child(child_id="gone", name="Gone", grade=3, locked_until="2026-12-05T00:00:00"),)
    )
    later_alloc = generate_allocation(locked, seeded_random(1), now="2026-12-04T00:00:00")
    expect(later_alloc == [], "locked only")


def test_allocate_rejects_bad_per_child() -> None:
    """A non-positive per-child cap is rejected in the validation style."""
    state = State(children=(Child(child_id="c1", name="Ada", grade=3),))
    pool = generate_math_batch(3, 2, seed=1)
    with pytest.raises(ValueError, match="at least one task per child"):
        allocate(state, pool, seeded_random(1), per_child=0)
    with pytest.raises(ValueError, match="at least one task per child"):
        allocate(state, pool, seeded_random(1), per_child=-2)


def test_ungraded_task_matches_every_child() -> None:
    """A task without a grade marker (mc) is offered to every child."""
    mc = Task(task_id="mc:r1", kind=TaskKind.MC, payload={"question": "Red?", "options": ["red"]})
    state = State(children=(Child(child_id="c1", name="Ada", grade=11),))
    assignments = allocate(state, (mc,), seeded_random(1), per_child=1)
    expect(len(assignments) == 1, "the ungraded task was handed out")
    expect(assignments[0].child_id == "c1", "the only child received it")
    expect(task_grade(mc) is None, "mc tasks carry no grade")

"""Tests for the invariant-repair hook (AP09)."""

from __future__ import annotations

from custom_components.lerntausch.choreops_adapter import repair_state
from custom_components.lerntausch.logic import (
    Challenge,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    TaskResult,
    validate_state,
)

NOW = "2026-12-03T16:00:00"
LATER = "2026-12-03T17:00:00"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


TASK = Task(task_id="t1", kind=TaskKind.MATH, payload={"question": "2 + 2 = ?", "expected": 4})
VALID_CHILD = Child(child_id="c1", name="Ada", grade=3)
VALID_STATE = State(
    children=(VALID_CHILD,),
    tasks=(TASK,),
    rules=(
        Rule(
            rule_id="r1",
            privilege="garden",
            task_ids=("t1",),
            max_attempts=2,
            expiry_minutes=30,
            lockout_minutes=15,
        ),
    ),
    challenges=(
        Challenge(
            challenge_id="ch1",
            child_id="c1",
            task=TASK,
            max_attempts=2,
            expiry_minutes=30,
            attempts_used=1,
            issued_at=NOW,
        ),
    ),
    results=(
        TaskResult(
            challenge_id="ch1",
            child_id="c1",
            task_id="t1",
            correct=True,
            attempts=1,
            given_answer=4,
            resolved_at=LATER,
        ),
    ),
)


def test_repair_preserves_valid_state() -> None:
    """A valid document is returned unchanged with no fixes and passes validation."""
    repaired, fixes = repair_state(VALID_STATE)
    expect(fixes == [], "a valid state needs no repairs")
    expect(repaired == VALID_STATE, "valid state preserved by identity")
    expect(validate_state(repaired) is repaired, "still valid")


def test_repair_is_idempotent() -> None:
    """Running the repair twice never changes an already-repaired document."""
    once, _ = repair_state(VALID_STATE)
    twice, fixes = repair_state(once)
    expect(twice == once, "second repair is a no-op")
    expect(fixes == [], "no further fixes reported")


def test_grade_out_of_range_clamped() -> None:
    """Grades outside 1..12 are normalised to the nearest legal bound."""
    broken = State(
        children=(
            Child(child_id="c1", name="Ada", grade=99),
            Child(child_id="c2", name="Bo", grade=0),
        )
    )
    repaired, fixes = repair_state(broken)
    expect("child_grade_out_of_range" in fixes, "grade fix recorded")
    expect(repaired.children[0].grade == 12, "99 clamped to the maximum")
    expect(repaired.children[1].grade == 1, "0 clamped to the minimum")
    expect(validate_state(repaired) is repaired, "repaired state is valid")


def test_duplicate_task_ids_dropped() -> None:
    """Duplicate task ids collapse to the first occurrence."""
    dup_a = Task(task_id="t1", kind=TaskKind.MATH, payload={"question": "first"})
    dup_b = Task(task_id="t1", kind=TaskKind.MATH, payload={"question": "second"})
    broken = State(children=(VALID_CHILD,), tasks=(dup_a, dup_b))
    repaired, fixes = repair_state(broken)
    expect(len(repaired.tasks) == 1, "one task remains")
    expect("duplicate_task_id" in fixes, "duplicate recorded")
    expect(validate_state(repaired) is repaired, "repaired state is valid")


def test_dangling_result_challenge_ref_dropped() -> None:
    """A result referencing a missing challenge is dropped, keeping the valid one."""
    challenge = Challenge(
        challenge_id="ch1",
        child_id="c1",
        task=TASK,
        max_attempts=2,
        expiry_minutes=30,
        attempts_used=1,
        issued_at=NOW,
    )
    good = TaskResult(
        challenge_id="ch1",
        child_id="c1",
        task_id="t1",
        correct=True,
        attempts=1,
        given_answer=4,
        resolved_at=LATER,
    )
    ghost = TaskResult(
        challenge_id="ghost",
        child_id="c1",
        task_id="t1",
        correct=False,
        attempts=1,
        given_answer=None,
        resolved_at=LATER,
    )
    broken = State(
        children=(VALID_CHILD,),
        tasks=(TASK,),
        challenges=(challenge,),
        results=(good, ghost),
    )
    repaired, fixes = repair_state(broken)
    expect("result_unknown_challenge_ref" in fixes, "dangling result dropped")
    expect(len(repaired.results) == 1, "only the valid result remains")
    expect(validate_state(repaired) is repaired, "repaired state is valid")


def test_dangling_challenge_ref_dropped() -> None:
    """A challenge referencing an unknown child is dropped."""
    ghost_child = Child(child_id="c1", name="Ada", grade=3)
    broken = State(
        children=(ghost_child,),
        tasks=(TASK,),
        challenges=(
            Challenge(
                challenge_id="ch-ghost",
                child_id="nobody",
                task=TASK,
                max_attempts=2,
                expiry_minutes=30,
                attempts_used=0,
                issued_at=NOW,
            ),
        ),
    )
    repaired, fixes = repair_state(broken)
    expect("challenge_unknown_ref" in fixes, "dangling challenge dropped")
    expect(repaired.challenges == (), "no challenge remains")
    expect(validate_state(repaired) is repaired, "repaired state is valid")


def test_repair_stabilises_after_full_cascade() -> None:
    """A drop that only cascades on the next pass reaches a fixed point."""
    ghost_challenge = Challenge(
        challenge_id="ch1",
        child_id="ghost",
        task=TASK,
        max_attempts=2,
        expiry_minutes=30,
        attempts_used=1,
        issued_at=NOW,
    )
    result = TaskResult(
        challenge_id="ch1",
        child_id="c1",
        task_id="t1",
        correct=True,
        attempts=1,
        given_answer=4,
        resolved_at=LATER,
    )
    broken = State(
        children=(VALID_CHILD,),
        tasks=(TASK,),
        challenges=(ghost_challenge,),
        results=(result,),
    )
    once, _ = repair_state(broken)
    expect(validate_state(once) is once, "cascade result is valid")
    expect(once.challenges == (), "challenge dropped by its unknown child")
    expect(once.results == (), "result dropped only after the challenge was gone")
    twice, fixes = repair_state(once)
    expect(fixes == [] and twice == once, "cascade reaches a fixed point")

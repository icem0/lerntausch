"""Validation tests for scalar domain values and model consistency (AP02)."""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    Child,
    Rule,
    validate_attempt_count,
    validate_child,
    validate_expiry_minutes,
    validate_grade,
    validate_lockout_minutes,
    validate_max_attempts,
    validate_result_attempts,
    validate_rule,
    validate_version,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_grade_bounds() -> None:
    """Grades 1..12 are valid, everything else raises ValueError."""
    expect(validate_grade(1) == 1, "grade 1 boundary")
    expect(validate_grade(12) == 12, "grade 12 boundary")
    with pytest.raises(ValueError, match="grade must be between"):
        validate_grade(0)
    with pytest.raises(ValueError, match="grade must be between"):
        validate_grade(13)
    with pytest.raises(ValueError, match="expected an integer"):
        validate_grade("3")


def test_expiry_must_be_positive() -> None:
    """Expiry minutes must be strictly greater than zero."""
    expect(validate_expiry_minutes(1) == 1, "expiry 1 boundary")
    expect(validate_expiry_minutes(30) == 30, "expiry 30 minutes")
    with pytest.raises(ValueError, match="greater than 0"):
        validate_expiry_minutes(0)
    with pytest.raises(ValueError, match="greater than 0"):
        validate_expiry_minutes(-5)


def test_max_attempts_at_least_one() -> None:
    """max_attempts must be >= 1."""
    expect(validate_max_attempts(1) == 1, "max_attempts 1 boundary")
    with pytest.raises(ValueError, match="at least 1"):
        validate_max_attempts(0)
    with pytest.raises(ValueError, match="expected an integer"):
        validate_max_attempts(True)


def test_lockout_may_be_zero() -> None:
    """lockout_minutes must be >= 0 (zero disables the lockout)."""
    expect(validate_lockout_minutes(0) == 0, "lockout 0 boundary")
    expect(validate_lockout_minutes(15) == 15, "lockout 15 minutes")
    with pytest.raises(ValueError, match="at least 0"):
        validate_lockout_minutes(-1)


def test_attempt_counts() -> None:
    """Used attempts may be zero for open challenges, results need >= 1."""
    expect(validate_attempt_count(0) == 0, "open challenge without attempts")
    with pytest.raises(ValueError, match="must not be negative"):
        validate_attempt_count(-1)
    expect(validate_result_attempts(1) == 1, "result with one attempt")
    with pytest.raises(ValueError, match="at least one attempt"):
        validate_result_attempts(0)


def test_document_version() -> None:
    """The stored document version must be >= 1."""
    expect(validate_version(1) == 1, "version 1 boundary")
    with pytest.raises(ValueError, match="at least 1"):
        validate_version(0)


def test_child_with_bad_grade() -> None:
    """validate_child propagates the grade range check."""
    child = Child(child_id="c1", name="Ada", grade=13)
    with pytest.raises(ValueError, match="grade must be between"):
        validate_child(child)


def test_child_with_duplicate_privileges() -> None:
    """Duplicate privileges on a child are rejected."""
    child = Child(child_id="c1", name="Ada", grade=3, privileges=("garden", "garden"))
    with pytest.raises(ValueError, match="duplicate entries"):
        validate_child(child)


def test_child_with_blank_name() -> None:
    """Blank names are rejected."""
    child = Child(child_id="c1", name="  ", grade=3)
    with pytest.raises(ValueError, match="must not be empty"):
        validate_child(child)


def test_child_with_bad_locked_until() -> None:
    """locked_until must be null or an ISO-8601 timestamp."""
    child = Child(child_id="c1", name="Ada", grade=3, locked_until="sometime")
    with pytest.raises(ValueError, match="ISO-8601"):
        validate_child(child)


def test_rule_needs_tasks() -> None:
    """A rule without task ids is invalid."""
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=(),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    with pytest.raises(ValueError, match="at least one task id"):
        validate_rule(rule)


def test_rule_negative_lockout() -> None:
    """A negative lockout penalty is invalid."""
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=("t1",),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=-1,
    )
    with pytest.raises(ValueError, match="at least 0"):
        validate_rule(rule)

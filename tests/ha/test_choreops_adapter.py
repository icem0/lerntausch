"""Tests for the ChoreOps -> LernTausch adapter mapping (AP09)."""

from __future__ import annotations

import pytest

from custom_components.lerntausch.choreops_adapter import from_choreops
from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.logic import (
    State,
    TaskKind,
    validate_state,
)

NOW = "2026-12-03T16:00:00"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


# A ChoreOps schema-160 document (abbreviated, faithful key/shape names).
CHOREOPS_DOC = {
    "meta": {"schema_version": 160, "pending_evaluations": []},
    "users": {
        "u-1": {
            "internal_id": "u-1",
            "name": "Ada",
            "points": 12.0,
            "reward_data": {"rew-1": {"state": "redeemed"}},
            "chore_data": {
                "ch-2": {
                    "state": "approved",
                    "pending_claim_count": 1,
                    "last_approved": "2026-12-02T18:00:00",
                }
            },
        },
        "u-2": {
            "internal_id": "u-2",
            "name": "Ben",
            "points": 0.0,
            "chore_data": {
                "ch-1": {
                    "state": "overdue",
                    "overdue_started_at": "2026-12-01T08:00:00",
                    "last_overdue": "2026-12-01T08:00:00",
                }
            },
        },
    },
    "chores": {
        "ch-1": {
            "internal_id": "ch-1",
            "name": "Tidy the playroom",
            "state": "claimed",
            "default_points": 2.0,
            "assigned_assignees": ["u-1", "u-2"],
            "overdue_handling_type": "at_due_date",
            "completion_criteria": "SHARED",
            "due_date": "2026-12-02T12:00:00",
        },
        "ch-2": {
            "internal_id": "ch-2",
            "name": "Homework maths",
            "state": "approved",
            "default_points": 3.0,
            "assigned_assignees": ["u-1"],
            "overdue_handling_type": "at_due_date_mark_missed_and_lock",
            "chore_labels": ["math"],
            "due_window_offset": "1d 6h 30m",
        },
        "ch-3": {
            "internal_id": "ch-3",
            "name": "Quiet reading",
            "overdue_handling_type": "never_overdue",
        },
    },
    "rewards": {
        "rew-1": {"internal_id": "rew-1", "name": "garden access", "cost": 10.0}
    },
    "badges": {},
    "penalties": {},
    "bonuses": {},
    "achievements": {},
    "challenges": {},
    "notifications": {},
}


def fragments_to_state(fragments: dict[str, tuple[object, ...]]) -> State:
    """Assemble the fragment mapping into a full LernTausch ``State``."""
    return State(
        children=fragments["children"],
        tasks=fragments["tasks"],
        rules=fragments["rules"],
        challenges=fragments["challenges"],
        results=fragments["results"],
    )


def test_mapping_validates_against_state() -> None:
    """A real ChoreOps document maps to fragments that pass ``validate_state``."""
    fragments = from_choreops(CHOREOPS_DOC, now=NOW)
    state = fragments_to_state(fragments)
    expect(validate_state(state) is state, "mapped fragments must form a valid state")


def test_assignees_become_children() -> None:
    """Each ChoreOps assignee maps to a child keeping its UUID id and rewards."""
    fragments = from_choreops(CHOREOPS_DOC, now=NOW)
    by_id = {child.child_id: child for child in fragments["children"]}
    expect(len(by_id) == 2, "both assignees mapped")
    expect(by_id["u-1"].name == "Ada", "name preserved")
    expect(by_id["u-1"].privileges == ("garden access",), "redeemed reward becomes a privilege")
    expect(by_id["u-2"].privileges == (), "u-2 has no rewards")
    expect(by_id["u-1"].grade == 2, "grade derived from privilege count")


def test_chores_become_tasks_and_rules() -> None:
    """Each chore maps to a task and a privilege rule keyed by the same UUID."""
    fragments = from_choreops(CHOREOPS_DOC, now=NOW)
    task_ids = {task.task_id for task in fragments["tasks"]}
    rule_ids = {rule.rule_id for rule in fragments["rules"]}
    expect(task_ids == {"ch-1", "ch-2", "ch-3"}, "three chore tasks")
    expect(rule_ids == {"ch-1", "ch-2", "ch-3"}, "three chore rules")
    expect(all(isinstance(t.kind, TaskKind) for t in fragments["tasks"]), "task kinds valid")


def test_overdue_policy_drives_lockout_and_window() -> None:
    """``overdue_handling_type`` maps to lockout and ``due_window_offset`` to expiry."""
    fragments = from_choreops(CHOREOPS_DOC, now=NOW)
    rules = {rule.rule_id: rule for rule in fragments["rules"]}
    lock = {rule.rule_id: rule.lockout_minutes for rule in fragments["rules"]}
    expect(lock["ch-3"] == 0, "never_overdue disables the lockout")
    expect(lock["ch-2"] == DEFAULT_LOCKOUT_MIN, "mark_missed_and_lock applies the lockout")
    expect(rules["ch-2"].expiry_minutes == 1440 + 360 + 30, "1d 6h 30m parsed to minutes")
    expect(
        rules["ch-1"].expiry_minutes == DEFAULT_CHALLENGE_EXPIRY_MIN,
        "missing window uses default",
    )


def test_completed_and_open_assignee_states() -> None:
    """An approved pairing yields a challenge plus a result; overdue stays open."""
    fragments = from_choreops(CHOREOPS_DOC, now=NOW)
    challenge_ids = {challenge.challenge_id for challenge in fragments["challenges"]}
    result_ids = {result.challenge_id for result in fragments["results"]}
    expect(challenge_ids == {"u-2-ch-1", "u-1-ch-2"}, "one open + one completed challenge")
    expect(result_ids == {"u-1-ch-2"}, "only the approved pairing has a result")


def test_max_attempts_constant_applied() -> None:
    """Challenge and rule attempt budgets use the integration default."""
    fragments = from_choreops(CHOREOPS_DOC, now=NOW)
    challenge_budgets = {challenge.max_attempts for challenge in fragments["challenges"]}
    rule_budgets = {rule.max_attempts for rule in fragments["rules"]}
    expect(challenge_budgets == {DEFAULT_MAX_ATTEMPTS}, "challenge budgets use the default")
    expect(rule_budgets == {DEFAULT_MAX_ATTEMPTS}, "rule budgets use the default")


def test_incompatible_internal_id_shape_rejected() -> None:
    """A ChoreOps entry whose internal_id is not its key is rejected."""
    doc = {
        "users": {"u-1": {"internal_id": "u-WRONG", "name": "Ada"}},
        "chores": {},
        "rewards": {},
    }
    with pytest.raises(ValueError, match="does not match the bucket key"):
        from_choreops(doc, now=NOW)


def test_unknown_overdue_handling_rejected() -> None:
    """An unknown overdue_handling_type value is an incompatible shape."""
    doc = {
        "users": {},
        "chores": {
            "ch-1": {
                "internal_id": "ch-1",
                "name": "x",
                "overdue_handling_type": "explode",
            }
        },
        "rewards": {},
    }
    with pytest.raises(ValueError, match="overdue_handling_type"):
        from_choreops(doc, now=NOW)


def test_non_mapping_document_rejected() -> None:
    """A non-mapping ChoreOps document fails before any mapping happens."""
    with pytest.raises(ValueError, match="expected a JSON object"):
        from_choreops(["not", "a", "mapping"], now=NOW)


def test_invalid_now_rejected() -> None:
    """The ``now`` timestamp must be ISO-8601 or the adapter refuses."""
    with pytest.raises(ValueError, match="expected an ISO-8601 timestamp"):
        from_choreops(CHOREOPS_DOC, now="yesterday")

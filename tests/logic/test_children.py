"""
Tests for the child config-subentry shape and its reconciliation (AP15).

**Q3** of ``docs/WORKINGPLAN.md`` §6 is pinned here: the child *config subentry* is
the source of truth for what an entry configures about a child, while the stored
``State`` keeps the runtime data. So the tests check both directions -- submitted
form input to the mapping core stores as ``ConfigSubentry.data``, that mapping plus
the stored child to a validated ``Child``, and a ``State`` child without a subentry
being **dropped** together with its runtime references (rule 5 of §5).

The subentry is handled as the ``(unique_id, data)`` pair, never as a core object,
so these tests need no Home Assistant shim.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    CHILD_DATA_KEYS,
    CHILD_ID_KEY,
    CHILD_SUBENTRY_TYPE,
    GRADE_KEY,
    HA_USER_ID_KEY,
    MAX_GRADE,
    MIN_GRADE,
    NAME_KEY,
    PIN_KEY,
    PRIVILEGES_KEY,
    Challenge,
    Child,
    State,
    Task,
    TaskKind,
    TaskResult,
    child_from_subentry,
    child_id_for,
    child_id_from_name,
    child_to_subentry,
    children_from_subentries,
    normalise_child_data,
    reconcile_children,
    validate_child,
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
STORED = Child(
    child_id="ada",
    name="Ada",
    grade=4,
    privileges=("garden",),
    ha_user_id="user-1",
    locked_until=LATER,
)
STATE_WITH_RUNTIME = State(
    children=(
        STORED,
        Child(child_id="bo", name="Bo", grade=2),
    ),
    tasks=(TASK,),
    challenges=(
        Challenge(
            challenge_id="ch1",
            child_id="ada",
            task=TASK,
            max_attempts=2,
            expiry_minutes=30,
            issued_at=NOW,
        ),
        Challenge(
            challenge_id="ch2",
            child_id="bo",
            task=TASK,
            max_attempts=2,
            expiry_minutes=30,
            issued_at=NOW,
        ),
    ),
    results=(
        TaskResult(
            challenge_id="ch1",
            child_id="ada",
            task_id="t1",
            correct=True,
            attempts=1,
            given_answer=4,
            resolved_at=LATER,
        ),
        TaskResult(
            challenge_id="ch2",
            child_id="bo",
            task_id="t1",
            correct=False,
            attempts=2,
            given_answer=5,
            resolved_at=LATER,
        ),
    ),
)


def test_subentry_type_and_keys() -> None:
    """The subentry type and the config keys of one child are pinned."""
    expect(CHILD_SUBENTRY_TYPE == "child", "the subentry type is child")
    expect(
        CHILD_DATA_KEYS == (NAME_KEY, GRADE_KEY, PRIVILEGES_KEY, HA_USER_ID_KEY, PIN_KEY),
        "the config keys are name, grade, privileges, account link and PIN",
    )
    expect(CHILD_ID_KEY not in CHILD_DATA_KEYS, "the child id is the subentry's unique_id")


def test_child_id_is_a_slug_of_the_name() -> None:
    """An omitted child id is derived from the name: lowercased, dash-joined."""
    expect(child_id_from_name(" Ada Bo ") == "ada-bo", "spaces become one dash")
    expect(child_id_from_name("Ada2") == "ada2", "digits are kept")
    expect(child_id_for("custom", "Ignored") == "custom", "an explicit id wins")
    expect(child_id_for(None, "Ignored") == "ignored", "a missing id falls back to the slug")


def test_name_without_letters_has_no_child_id() -> None:
    """A name of punctuation alone cannot address a subentry."""
    with pytest.raises(ValueError, match="no child id"):
        child_id_from_name("?!")


def test_normalise_gives_complete_data() -> None:
    """A name-only submission fills every key, with ``None`` for an unnamed grade."""
    data = normalise_child_data({"name": " Ada "})
    expect(set(data) == set(CHILD_DATA_KEYS), "the complete config shape is stored")
    expect(data[NAME_KEY] == "Ada", "the name is trimmed")
    expect(data[GRADE_KEY] is None, "an unnamed grade stays unnamed, not reset")
    expect(data[PRIVILEGES_KEY] == (), "no privileges configured")
    expect(data[HA_USER_ID_KEY] is None, "no account link configured")
    expect(data[PIN_KEY] is None, "no PIN configured")


def test_normalise_keeps_every_configured_field() -> None:
    """A full submission is validated and stored as complete subentry data."""
    data = normalise_child_data(
        {
            "name": "Ada",
            "grade": 4,
            "privileges": ["garden", "library"],
            "ha_user_id": " user-1 ",
            "pin": " 1234 ",
        }
    )
    expect(data[GRADE_KEY] == 4, "the grade is kept as an int")
    expect(data[PRIVILEGES_KEY] == ("garden", "library"), "privileges keep the order")
    expect(data[HA_USER_ID_KEY] == "user-1", "the account link is trimmed")
    expect(data[PIN_KEY] == "1234", "the PIN placeholder is kept in the subentry")


def test_normalise_rejects_malformed_input() -> None:
    """A missing, blank, unknown or invalid value never reaches core."""
    with pytest.raises(ValueError, match="missing keys"):
        normalise_child_data({"grade": 3})
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_child_data({"name": "Ada", "grade_min": 2})
    with pytest.raises(ValueError, match="must not be empty"):
        normalise_child_data({"name": "   "})
    with pytest.raises(ValueError, match="grade must be between"):
        normalise_child_data({"name": "Ada", "grade": MAX_GRADE + 1})
    with pytest.raises(ValueError, match="duplicate entries"):
        normalise_child_data({"name": "Ada", "privileges": ["same", "same"]})


def test_subentry_wins_over_the_stored_child() -> None:
    """The subentry names identity: grade, privileges and link come from it."""
    merged = child_from_subentry(
        "ada", {NAME_KEY: "Ada", GRADE_KEY: 7, PRIVILEGES_KEY: ["school"]}, STORED
    )
    expect(merged.grade == 7, "a configured grade wins over the stored one")
    expect(
        merged.privileges == ("school", "garden"),
        "configured privileges come first, extras stay",
    )
    expect(merged.name == "Ada", "the name comes from the subentry")
    fresh = child_from_subentry("ada", {NAME_KEY: "Ada", GRADE_KEY: 7, PRIVILEGES_KEY: ["school"]})
    expect(child_from_subentry("ada", child_to_subentry(fresh)) == fresh, "a roundtrip is stable")


def test_stored_runtime_data_survives() -> None:
    """An unnamed grade, an unlinked account and a lockout stay from the document."""
    child = child_from_subentry("ada", {"name": "Ada"}, STORED)
    expect(child.grade == 4, "an unnamed grade keeps the stored one, not the default")
    expect(child.privileges == ("garden",), "the privilege the workflow unlocked stays")
    expect(child.ha_user_id == "user-1", "a stored account link survives")
    expect(child.locked_until == LATER, "a lockout is runtime data, always kept")
    fresh = child_from_subentry("ada", {"name": "Ada"})
    expect(fresh.grade == MIN_GRADE, "a new child without a grade gets the default")
    expect(fresh.locked_until is None, "a new child is not locked out")


def test_pin_is_never_rights() -> None:
    """The configured PIN placeholder never reaches the child's rights."""
    child = child_from_subentry("ada", {"name": "Ada", PIN_KEY: "9999"}, None)
    expect(child.privileges == (), "the PIN unlocks nothing")
    expect(PIN_KEY not in child_to_subentry(child), "the model has no PIN to roundtrip")


def test_children_follow_subentry_order() -> None:
    """Every subentry pair builds one child, in the order the entry holds them."""
    children = children_from_subentries(
        (
            ("bo", {NAME_KEY: "Bo"}),
            ("ada", {NAME_KEY: "Ada", GRADE_KEY: 5}),
        )
    )
    expect(tuple(child.child_id for child in children) == ("bo", "ada"), "subentry order is kept")
    expect(
        tuple(child.grade for child in children) == (MIN_GRADE, 5),
        "each child reads its own data",
    )
    expect(children_from_subentries(()) == (), "an entry without subentries configures nobody")
    validate_child(children[1])


def test_duplicate_child_ids_are_rejected() -> None:
    """Two subentries addressing one child would make the document ambiguous."""
    with pytest.raises(ValueError, match="duplicate"):
        children_from_subentries(
            (("ada", {NAME_KEY: "Ada"}), ("ada", {NAME_KEY: "Ada Bo"}))
        )


def test_duplicate_account_links_are_rejected() -> None:
    """AP13 resolves a child role through a unique account link."""
    with pytest.raises(ValueError, match="duplicate"):
        children_from_subentries(
            (
                ("ada", {NAME_KEY: "Ada", HA_USER_ID_KEY: "user-1"}),
                ("bo", {NAME_KEY: "Bo", HA_USER_ID_KEY: "user-1"}),
            )
        )


def test_reconcile_keeps_configured_children() -> None:
    """A subentry-matching child keeps its stored runtime data (Q3)."""
    configured = children_from_subentries((("ada", {"name": "Ada"}),), STATE_WITH_RUNTIME)
    reconciled, issues = reconcile_children(STATE_WITH_RUNTIME, configured)
    expect(configured == (STORED,), "the subentry only adds nothing, the stored child survives")
    expect(reconciled.children == configured, "the configured child is kept")
    expect(len(reconciled.challenges) == 1, "its runtime data survives")
    expect(len(reconciled.results) == 1, "its runtime data survives")
    expect(
        issues
        == (
            "state_children_without_subentry: ['bo']",
            "pruned_runtime_of_dropped_children: 1 challenges, 1 results",
        ),
        "the dropped child and its runtime data are reported",
    )
    validate_state(reconciled)


def test_reconcile_drops_state_children_without_subentry() -> None:
    """A stored child with no subentry is dropped, never kept alive (rule 5)."""
    configured = children_from_subentries((("ada", {"name": "Ada"}),), STATE_WITH_RUNTIME)
    reconciled, _ = reconcile_children(STATE_WITH_RUNTIME, configured)
    expect(
        tuple(child.child_id for child in reconciled.children) == ("ada",),
        "only the configured child stays",
    )
    expect(
        tuple(result.child_id for result in reconciled.results) == ("ada",),
        "its orphan results are pruned",
    )
    expect(
        {challenge.child_id for challenge in reconciled.challenges} == {"ada"},
        "orphan challenges are pruned too",
    )


def test_reconcile_of_an_unchanged_entry_is_a_no_op() -> None:
    """Re-reading every stored child changes nothing and reports nothing."""
    configured = children_from_subentries(
        (
            ("ada", child_to_subentry(STORED)),
            ("bo", child_to_subentry(Child(child_id="bo", name="Bo", grade=2))),
        ),
        STATE_WITH_RUNTIME,
    )
    reconciled, issues = reconcile_children(STATE_WITH_RUNTIME, configured)
    expect(reconciled == STATE_WITH_RUNTIME, "the document is unchanged")
    expect(issues == (), "nothing was repaired")

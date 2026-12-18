"""
Tests for the shape and the consistency of the ``parent`` config subentries (AP55).

**Q14** of ``docs/WORKINGPLAN.md`` §13 gives every parent a ``parent``
subentry that carries its **account**, its own **notify target** and two
**switches**. Every configured parent account holds the parent role and may
approve; a ``Parent`` is **config**, never a model of the stored document
(**Q3**: the ``State`` knows the children only), so these tests pin both
directions: submitted form data to the mapping core stores as
``ConfigSubentry.data``, and that mapping back to a validated ``Parent`` -- plus
the inconsistency the coordinator may only **report** (**§13.4**'s Leitplanken).

The subentry is handled as the ``(unique_id, data)`` pair, never as a core object,
so these tests need no Home Assistant shim.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.const import NOTIFY_SERVICE_KEY, NOTIFY_TARGET_NONE
from custom_components.lerntausch.logic import (
    HA_USER_ID_KEY,
    NOTIFY_ENABLED_KEY,
    OWN_VIEW_KEY,
    PARENT_DATA_KEYS,
    PARENT_REQUIRED_KEYS,
    PARENT_SUBENTRY_TYPE,
    Parent,
    generic_note_needed,
    normalise_parent_data,
    parent_account_ids,
    parent_conflicts,
    parent_from_subentry,
    parent_id_for,
    parent_notify_targets,
    parent_receives_notes,
    parent_to_subentry,
    parents_from_subentries,
    parents_without_child_accounts,
    usable_parents_from_subentries,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_normalise_parent_data_fills_the_defaults() -> None:
    """The account is trimmed; without a target and without switches it is all on."""
    data = normalise_parent_data({"ha_user_id": "  u-cem  "})
    expect(data[HA_USER_ID_KEY] == "u-cem", "the account is trimmed")
    expect(data[NOTIFY_SERVICE_KEY] is None, "without a target the parent has none")
    expect(data[NOTIFY_ENABLED_KEY] is True, "the note switch defaults to on")
    expect(data[OWN_VIEW_KEY] is True, "the own-view switch defaults to on")
    expect(
        set(data) == set(PARENT_DATA_KEYS),
        f"the keys of one parent subentry are {PARENT_DATA_KEYS}",
    )
    expect(
        PARENT_REQUIRED_KEYS == (HA_USER_ID_KEY,),
        f"only the account is required, the rest defaults: {PARENT_REQUIRED_KEYS}",
    )


def test_the_account_is_the_handle_of_a_parent() -> None:
    """The ``unique_id`` of a parent subentry **is** its account id (**Q12**)."""
    expect(parent_id_for("  u-cem ") == "u-cem", "no id is ever typed: the account names it")
    with pytest.raises(ValueError, match="must not be empty"):
        parent_id_for("   ")


def test_an_unknown_key_invents_no_config() -> None:
    """A typo in the parent form is refused, not stored as a key nobody reads."""
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_parent_data({"ha_user_id": "u-cem", "own_viewe": True})


def test_a_switch_that_is_not_a_switch_is_refused() -> None:
    """The boolean selector sends a boolean; anything else is no switch."""
    with pytest.raises(ValueError, match=f"{NOTIFY_ENABLED_KEY}: expected a switch"):
        normalise_parent_data({"ha_user_id": "u-cem", NOTIFY_ENABLED_KEY: "yes"})


def test_parents_from_subentries_refuses_one_account_twice() -> None:
    """One account is one parent, so a second subentry for it is rejected."""
    pairs = (("u-cem", {"ha_user_id": "u-cem"}), ("u-cem-2", {"ha_user_id": "u-cem"}))
    with pytest.raises(ValueError, match="parent subentry ha_user_id"):
        parents_from_subentries(pairs)


def test_a_parent_is_config_only() -> None:
    """No ``Parent`` joins the stored document: the ``State`` knows the children."""
    from custom_components.lerntausch.logic import State

    expect(PARENT_SUBENTRY_TYPE == "parent", "the subentry type is ``parent``")
    with pytest.raises(TypeError, match="unexpected keyword"):
        State(children=(), tasks=(), rules=(), parents=())
    fields = {field.name for field in Parent.__dataclass_fields__.values()}
    expect(
        fields == {
            "parent_id",
            HA_USER_ID_KEY,
            NOTIFY_SERVICE_KEY,
            NOTIFY_ENABLED_KEY,
            OWN_VIEW_KEY,
        },
        "a parent is its handle, its account, its target and its two switches",
    )
    expect("name" not in fields and "grade" not in fields, "a parent carries no person data")


def test_parent_to_subentry_round_trips() -> None:
    """Re-reading what the coordinator took over yields the same parent again."""
    parent = Parent(
        parent_id="u-cem",
        ha_user_id="u-cem",
        notify_service="mobile_app_cem",
        notify_enabled=True,
        own_view=False,
    )
    data = parent_to_subentry(parent)
    expect(HA_USER_ID_KEY in data, "the account is a data key")
    expect("parent_id" not in data, "the handle stays out of the data")
    expect(parent_from_subentry("u-cem", data) == parent, "the parent round-trips")


def test_a_child_account_is_dropped_and_named() -> None:
    """A child is never a parent (**Q6**): the subentry is dropped and reported."""
    parents = (
        Parent(
            parent_id="u-ada",
            ha_user_id="u-ada",
            notify_service="mobile_app_ada",
            notify_enabled=True,
            own_view=True,
        ),
        Parent(
            parent_id="u-cem",
            ha_user_id="u-cem",
            notify_service="mobile_app_cem",
            notify_enabled=True,
            own_view=True,
        ),
    )
    kept = parents_without_child_accounts(parents, ["u-ada"])
    expect(
        tuple(parent.ha_user_id for parent in kept) == ("u-cem",),
        "the child's subentry is dropped",
    )
    issues = parent_conflicts(parents, ["u-ada"])
    expect(
        any(issue.startswith("parent_account_is_child") for issue in issues),
        f"the drop is named: {issues}",
    )


def test_a_configured_parent_needs_no_extra_rights() -> None:
    """Every configured parent is a parent; no separate rights list is checked."""
    parents = (
        Parent(
            parent_id="u-cem",
            ha_user_id="u-cem",
            notify_service=None,
            notify_enabled=True,
            own_view=True,
        ),
    )
    expect(parent_conflicts(parents, []) == (), "a parent account has no conflict")
    expect(len(parents_without_child_accounts(parents, [])) == 1, "the subentry is kept")


def test_parent_notify_targets_skips_targetless_and_switched_off() -> None:
    """Only a parent that can actually be reached is in the mapping."""
    parents = (
        Parent("u-a", "u-a", "mobile_app_a", True, True),
        Parent("u-b", "u-b", None, True, True),
        Parent("u-c", "u-c", "mobile_app_c", False, True),
    )
    targets = parent_notify_targets(parents)
    expect(targets == {"u-a": "mobile_app_a"}, "the targetless and the off parent are out")
    expect(
        set(targets) <= set(parent_account_ids(parents)),
        f"the targets are keyed by the accounts {parent_account_ids(parents)}",
    )
    expect(
        parent_account_ids(parents) == ("u-a", "u-b", "u-c"),
        "the accounts keep the subentry order",
    )


def test_the_dropdown_sentinel_is_read_as_no_target() -> None:
    """The empty choice of the dropdown names no service -- it is *no target*."""
    data = normalise_parent_data(
        {
            HA_USER_ID_KEY: "u-mum",
            NOTIFY_SERVICE_KEY: NOTIFY_TARGET_NONE,
            NOTIFY_ENABLED_KEY: True,
            OWN_VIEW_KEY: True,
        }
    )
    expect(
        data[NOTIFY_SERVICE_KEY] is None,
        f"the sentinel is no target, not a service name: {data[NOTIFY_SERVICE_KEY]!r}",
    )
    parent = parent_from_subentry("u-mum", data)
    expect(parent.notify_service is None, "the parent has no target")
    expect(not parent_receives_notes(parent), "so no note can reach it")
    expect(
        parent_notify_targets((parent,)) == {},
        "and it is not in the mapping of the reachable parents",
    )


def test_a_targetless_parent_is_not_notified() -> None:
    """A switch on a parent without a target delivers nothing (§13.4)."""
    with_target = Parent("u-a", "u-a", "mobile_app_a", True, True)
    without_target = Parent("u-b", "u-b", None, True, True)
    switched_off = Parent("u-c", "u-c", "mobile_app_c", False, True)
    expect(parent_receives_notes(with_target), "the targeted parent is notified")
    expect(not parent_receives_notes(without_target), "the targetless one is not")
    expect(not parent_receives_notes(switched_off), "the switched-off one is not")


def test_the_generic_note_is_the_last_resort() -> None:
    """The sidebar note is placed only when no parent has a target of their own."""
    targeted = Parent("u-a", "u-a", "mobile_app_a", True, True)
    targetless = Parent("u-b", "u-b", None, True, True)
    expect(
        not generic_note_needed((targeted,)),
        "a parent with a target is told there -- no note for the whole household",
    )
    expect(
        generic_note_needed((targetless,)),
        "without a target the note is the only way left",
    )
    expect(
        not generic_note_needed((targeted, targetless)),
        "one reachable parent is enough to leave the household alone",
    )
    expect(generic_note_needed(()), "an entry without a parent keeps the note")


def test_usable_parents_from_subentries_survives_a_broken_document() -> None:
    """An entry has to load, so an unreadable subentry is dropped, not raised."""
    pairs = (
        ("u-cem", {"ha_user_id": "u-cem"}),
        ("u-bo", {"ha_user_id": "", "notify_enabled": True}),
        ("u-ada", {"ha_user_id": "u-ada", "name": "Ada"}),
    )
    kept = usable_parents_from_subentries(pairs)
    expect(
        tuple(parent.ha_user_id for parent in kept) == ("u-cem",),
        "the empty account and the unknown key are dropped",
    )
    with pytest.raises(ValueError, match="unknown keys"):
        parents_from_subentries((("u-ada", {"ha_user_id": "u-ada", "name": "Ada"}),))
    with pytest.raises(ValueError, match="must not be empty"):
        parents_from_subentries((("u-bo", {"ha_user_id": "", "notify_enabled": True}),))

"""
Tests for the shape and the consistency of the ``parent`` config subentries (AP55).

**Q14** of ``docs/WORKINGPLAN.md`` §13 gives every parent a ``parent``
subentry that carries its **account**, its own **notify target** and one
**switch** (whether the parent gets their own view). Every configured parent
account holds the parent role and may approve; a ``Parent`` is **config**, never
a model of the stored document (**Q3**: the ``State`` knows the children only),
so these tests pin both directions: submitted form data to the mapping core
stores as ``ConfigSubentry.data``, and that mapping back to a validated
``Parent`` -- plus the inconsistency the coordinator may only **report**
(**§13.4**'s Leitplanken).

There is **no separate switch for notifications**: a parent without a notify
target gets no notification -- there is nothing to switch off.

The subentry is handled as the ``(unique_id, data)`` pair, never as a core object,
so these tests need no Home Assistant shim.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.const import NOTIFY_SERVICE_KEY, NOTIFY_TARGET_NONE
from custom_components.lerntausch.logic import (
    HA_USER_ID_KEY,
    OWN_VIEW_KEY,
    PARENT_DATA_KEYS,
    PARENT_REQUIRED_KEYS,
    PARENT_SUBENTRY_TYPE,
    Parent,
    normalise_parent_data,
    parent_account_ids,
    parent_conflicts,
    parent_from_subentry,
    parent_id_for,
    parent_notify_targets,
    parent_receives_notes,
    parent_shared_target_notes,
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
    """The account is trimmed; without a target there is no notification."""
    data = normalise_parent_data({"ha_user_id": "  u-cem  "})
    expect(data[HA_USER_ID_KEY] == "u-cem", "the account is trimmed")
    expect(data[NOTIFY_SERVICE_KEY] is None, "without a target the parent has none")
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
            OWN_VIEW_KEY,
        },
        "a parent is its handle, its account, its target and its switch",
    )
    expect("name" not in fields and "grade" not in fields, "a parent carries no person data")


def test_parent_to_subentry_round_trips() -> None:
    """Re-reading what the coordinator took over yields the same parent again."""
    parent = Parent(
        parent_id="u-cem",
        ha_user_id="u-cem",
        notify_service="mobile_app_cem",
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
            own_view=True,
        ),
        Parent(
            parent_id="u-cem",
            ha_user_id="u-cem",
            notify_service="mobile_app_cem",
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
            own_view=True,
        ),
    )
    expect(parent_conflicts(parents, []) == (), "a parent account has no conflict")
    expect(len(parents_without_child_accounts(parents, [])) == 1, "the subentry is kept")


def test_parent_notify_targets_skips_targetless() -> None:
    """Only a parent that actually has a target is in the mapping."""
    parents = (
        Parent("u-a", "u-a", "mobile_app_a", True),
        Parent("u-b", "u-b", None, True),
        Parent("u-c", "u-c", "persistent_notification", True),
    )
    targets = parent_notify_targets(parents)
    expect(targets == {"u-a": "mobile_app_a"}, "targetless and shared targets are out")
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
    """A parent without a notify target gets no notification (§13.4)."""
    with_target = Parent("u-a", "u-a", "mobile_app_a", True)
    without_target = Parent("u-b", "u-b", None, True)
    expect(parent_receives_notes(with_target), "the targeted parent is notified")
    expect(not parent_receives_notes(without_target), "the targetless one is not")


def test_a_shared_service_is_not_a_parent_target() -> None:
    """``persistent_notification`` is read by every account and is no parent target."""
    parent = Parent("u-mum", "u-mum", "persistent_notification", True)
    expect(not parent_receives_notes(parent), "the shared store is no parent target")
    expect(parent_notify_targets((parent,)) == {}, "and it is not in the mapping")


def test_the_generic_broadcast_service_is_not_a_parent_target() -> None:
    """``notify.notify`` broadcasts to every push device when called without a target."""
    for target in ("notify", "notify.notify"):
        parent = Parent("u-mum", "u-mum", target, True)
        expect(not parent_receives_notes(parent), f"the broadcast service {target!r} is refused")
        expect(parent_notify_targets((parent,)) == {}, "and it is not in the mapping")
        expect(
            parent_shared_target_notes((parent,))
            == ("notify_target_shared_service: notify",),
            f"the broadcast target is reported for {target!r}",
        )


def test_the_prefix_does_not_hide_a_shared_service() -> None:
    """``notify.persistent_notification`` is the same service -- and no target."""
    data = normalise_parent_data(
        {
            HA_USER_ID_KEY: "u-mum",
            NOTIFY_SERVICE_KEY: "notify.persistent_notification",
            OWN_VIEW_KEY: True,
        }
    )
    parent = parent_from_subentry("u-mum", data)
    expect(
        parent.notify_service == "persistent_notification",
        f"the name is normalised: {parent.notify_service!r}",
    )
    expect(not parent_receives_notes(parent), "the shared store is no parent target")
    expect(parent_notify_targets((parent,)) == {}, "and it is not in the mapping")
    expect(
        parent_shared_target_notes((parent,))
        == ("notify_target_shared_service: persistent_notification",),
        "and the entry says why the note stays out",
    )


def test_the_prefix_is_stripped_from_a_parent_target() -> None:
    """``notify.mobile_app_ada`` and ``mobile_app_ada`` are one service."""
    data = normalise_parent_data(
        {
            HA_USER_ID_KEY: "u-mum",
            NOTIFY_SERVICE_KEY: "notify.mobile_app_mum",
            OWN_VIEW_KEY: True,
        }
    )
    parent = parent_from_subentry("u-mum", data)
    expect(
        parent.notify_service == "mobile_app_mum",
        f"the name is normalised: {parent.notify_service!r}",
    )
    expect(parent_receives_notes(parent), "the parent is reachable")
    expect(
        parent_notify_targets((parent,)) == {"u-mum": "mobile_app_mum"},
        "and the mapping holds the bare name",
    )
    expect(parent_shared_target_notes((parent,)) == (), "no note about a shared service")


def test_a_legacy_parent_notify_enabled_key_is_ignored_not_dropped() -> None:
    """Old parent subentries keep their account; the removed switch is ignored."""
    for legacy in (True, False):
        data = normalise_parent_data(
            {
                HA_USER_ID_KEY: "u-mum",
                NOTIFY_SERVICE_KEY: NOTIFY_TARGET_NONE,
                "notify_enabled": legacy,
                OWN_VIEW_KEY: True,
            }
        )
        expect(data[NOTIFY_SERVICE_KEY] is None, "the sentinel is still no target")
        expect("notify_enabled" not in data, "the legacy switch is not stored again")
    pairs = (
        (
            "u-mum",
            {
                "ha_user_id": "u-mum",
                "notify_service": "mobile_app_mum",
                "notify_enabled": True,
            },
        ),
        (
            "u-dad",
            {
                "ha_user_id": "u-dad",
                "notify_service": NOTIFY_TARGET_NONE,
                "notify_enabled": True,
            },
        ),
    )
    kept = usable_parents_from_subentries(pairs)
    expect(
        tuple(parent.parent_id for parent in kept) == ("u-mum", "u-dad"),
        "the old switch does not make either parent subentry unreadable",
    )
    expect(
        parent_notify_targets(kept) == {"u-mum": "mobile_app_mum"},
        "only the parent with a real target is reachable, the sentinel is none",
    )


def test_a_directly_built_parent_with_prefixed_shared_service_is_refused() -> None:
    """The shared-service guard reads the same normalised name as the delivery."""
    parent = Parent("u-mum", "u-mum", "notify.persistent_notification", True)
    expect(not parent_receives_notes(parent), "the prefixed shared store is no target")
    expect(parent_notify_targets((parent,)) == {}, "and it is not in the mapping")
    expect(
        parent_shared_target_notes((parent,))
        == ("notify_target_shared_service: persistent_notification",),
        "and it is reported under the service name that is actually called",
    )


def test_usable_parents_from_subentries_survives_a_broken_document() -> None:
    """An entry has to load, so an unreadable subentry is dropped, not raised."""
    pairs = (
        ("u-cem", {"ha_user_id": "u-cem"}),
        ("u-bo", {"ha_user_id": ""}),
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
        parents_from_subentries((("u-bo", {"ha_user_id": ""}),))

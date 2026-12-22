"""
The coordinator taking the ``parent`` config subentries over (AP55).

**Q14** of ``docs/WORKINGPLAN.md`` §13 makes the *account* the parent: every
configured ``parent`` subentry grants the parent role, admins stay parents, and
the coordinator derives the rights registry from the usable parent accounts on
setup and reload. No ``Parent`` joins the stored ``State`` (**Q3**); the subentry
also decides how a parent is reached: its own notify target. There is no
separate switch for notifications: no notify target, no notification.

The subentries are built the way core stores the ``(unique_id, data)`` pair
(:mod:`custom_components.lerntausch.logic` validates that shape), so these tests
pin the takeover and its **notes** of **§13.4**'s Leitplanken: an
inconsistent subentry never crashes and never gets silently dropped without a
name -- an entry has to load.
"""

from __future__ import annotations

import asyncio

from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch.const import NOTIFY_SERVICE_KEY
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    OWN_VIEW_KEY,
    PARENT_SUBENTRY_TYPE,
    parent_account_ids,
)
from custom_components.lerntausch.ws_registry import approver_ids

#: The account the parent subentry names, and the account of the entry's child.
CEM = User("u-cem", name="Cem")
ADA = User("u-ada", name="Ada")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def family_entry(options: dict[str, object] | None = None) -> tuple[HomeAssistant, ConfigEntry]:
    """Return a loaded entry of a family whose child has Ada's account."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Familie"}, options=options)
    asyncio.run(hass.config_entries.async_add(entry))
    hass.auth.async_add_user(CEM)
    hass.auth.async_add_user(ADA)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={"name": "Ada", HA_USER_ID_KEY: ADA.id, "birth_year": 2016, "school_type": None},
            subentry_type=CHILD_SUBENTRY_TYPE,
            title="Ada",
            unique_id="ada",
        ),
    )
    return hass, entry


def parent_subentry(
    account: str,
    target: str | None = None,
    *,
    own_view: bool = True,
    extra: dict[str, object] | None = None,
) -> ConfigSubentry:
    """Return a ``parent`` subentry for ``account``, named by its account id."""
    data: dict[str, object] = {
        HA_USER_ID_KEY: account,
        NOTIFY_SERVICE_KEY: target,
        OWN_VIEW_KEY: own_view,
    }
    data.update(extra or {})
    return ConfigSubentry(
        data=data,
        subentry_type=PARENT_SUBENTRY_TYPE,
        title=account,
        unique_id=account,
    )


def loaded(hass: HomeAssistant, entry: ConfigEntry) -> LernTauschCoordinator:
    """Run a fresh setup of the coordinator and return it."""
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    return coordinator


def test_the_coordinator_loads_the_parent_subentries() -> None:
    """The subentry is taken over: its handle keys its target, its switch stays."""
    hass, entry = family_entry()
    hass.config_entries.async_add_subentry(
        entry,
        parent_subentry(CEM.id, target="mobile_app_cem", own_view=False),
    )
    coordinator = loaded(hass, entry)
    expect(parent_account_ids(coordinator.parents) == (CEM.id,), "the parent was taken over")
    expect(
        coordinator.parent_targets == {CEM.id: "mobile_app_cem"},
        "the target of the parent is keyed by the subentry's handle",
    )
    expect(
        tuple(parent.own_view for parent in coordinator.parents) == (False,),
        "the switch of the subentry is the one the coordinator sees",
    )
    expect(coordinator.repair_issues == (), "a configured parent is a parent: nothing to report")
    expect(
        approver_ids(hass) == (CEM.id,),
        "the parent account is registered from its parent subentry",
    )
    expect(
        {parent.notify_service for parent in coordinator.parents}
        == set(coordinator.parent_targets.values()),
        "only a parent that can be reached is in the targets",
    )


def test_a_parent_without_a_target_decides_nothing() -> None:
    """Without a target the parent gets no note, which is the safe default."""
    hass, entry = family_entry()
    hass.config_entries.async_add_subentry(entry, parent_subentry(CEM.id))
    coordinator = loaded(hass, entry)
    expect(parent_account_ids(coordinator.parents) == (CEM.id,), "the parent is still taken over")
    expect(coordinator.parent_targets == {}, "no target: nothing to deliver to (**§13.4**)")
    expect(coordinator.repair_issues == (), "a targetless parent is no inconsistency")


def test_a_stored_sentinel_reads_as_no_target() -> None:
    """
    An entry that stored the dropdown's sentinel heals itself.

    The parent form once wrote the empty choice verbatim, so a subentry of an
    older version carries the string ``"none"``. It names no service, so it is
    read as **no target** -- the entry needs no migration to be right again.
    """
    hass, entry = family_entry()
    hass.config_entries.async_add_subentry(
        entry,
        parent_subentry(CEM.id, target="none"),
    )
    coordinator = loaded(hass, entry)
    expect(
        coordinator.parents[0].notify_service is None,
        "the sentinel is no target",
    )
    expect(coordinator.parent_targets == {}, "so nothing is delivered to it")
    expect(coordinator.repair_issues == (), "and it is no inconsistency")


def test_a_legacy_parent_subentry_with_the_old_switch_is_still_kept() -> None:
    """The removed notify_enabled switch is ignored, not treated as a broken entry."""
    hass, entry = family_entry()
    hass.auth.async_add_user(User("u-dad", name="Dad"))
    hass.config_entries.async_add_subentry(
        entry,
        parent_subentry(
            CEM.id,
            target="mobile_app_cem",
            extra={"notify_enabled": True},
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        parent_subentry(
            "u-dad",
            target="none",
            extra={"notify_enabled": True},
        ),
    )
    coordinator = loaded(hass, entry)
    expect(
        parent_account_ids(coordinator.parents) == (CEM.id, "u-dad"),
        "both old parent subentries keep their parent role",
    )
    expect(
        coordinator.parent_targets == {CEM.id: "mobile_app_cem"},
        "only the parent with a real target is reachable",
    )
    expect(coordinator.repair_issues == (), "the old switch is no inconsistency")
    expect(approver_ids(hass) == (CEM.id, "u-dad"), "both accounts stay parents")


def test_the_coordinator_reports_a_parent_that_is_a_child() -> None:
    """A subentry naming a child's account is dropped and named, never a crash."""
    hass, entry = family_entry()
    hass.config_entries.async_add_subentry(
        entry,
        parent_subentry(ADA.id, target="mobile_app_cem"),
    )
    coordinator = loaded(hass, entry)
    expect(
        any(issue.startswith("parent_account_is_child") for issue in coordinator.repair_issues),
        "the contradiction of **Q6** is reported",
    )
    expect(parent_account_ids(coordinator.parents) == (), "the subentry is dropped")
    expect(coordinator.parent_targets == {}, "and its target is ignored")
    expect(approver_ids(hass) == (), "a child's account gets no parent rights")


def test_a_configured_parent_holds_parent_rights_without_being_admin() -> None:
    """Every configured parent account is a parent; no separate approver list."""
    hass, entry = family_entry()
    hass.config_entries.async_add_subentry(entry, parent_subentry(CEM.id, target="mobile_app_cem"))
    coordinator = loaded(hass, entry)
    expect(coordinator.repair_issues == (), "a configured parent is no inconsistency")
    expect(
        parent_account_ids(coordinator.parents) == (CEM.id,),
        "the config the user entered is kept",
    )
    expect(coordinator.parent_targets == {CEM.id: "mobile_app_cem"}, "the target is taken over")
    expect(
        approver_ids(hass) == (CEM.id,),
        "the non-admin parent account holds the parent role",
    )


def test_an_unreadable_parent_subentry_does_not_break_the_entry() -> None:
    """A subentry the entry cannot make sense of is counted, the entry loads."""
    hass, entry = family_entry()
    hass.config_entries.async_add_subentry(
        entry,
        parent_subentry(CEM.id, extra={"name": "Cem"}),
    )
    coordinator = loaded(hass, entry)
    expect(
        any(issue.startswith("parent_subentry_unreadable") for issue in coordinator.repair_issues),
        "the unusable subentry is counted",
    )
    expect(coordinator.parent_targets == {}, "and it decides no target")
    expect(coordinator.parents == (), "no parent is invented out of a broken subentry")

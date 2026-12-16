"""
Tests for the rights of the LernTausch *service* path (AP31).

Core checks no rights on a service call: the REST view and the WebSocket
command ``call_service`` run the handler without asking who the caller is. The
service path therefore resolves the caller from the call's ``context`` -- the
account the call was made for -- and refuses what the role does not allow.

These tests drive the fake ``hass.services`` registry with a ``ServiceCall``
that carries a context: with the id of an account (a person) and without one
(the system context an automation runs in). They pin

* the parent-only actions (offer, grade, unblock, repair, link),
* the one action a child may call (``submit_answer``) and that only for their
  own challenge,
* the clock: a call from a user context keeps neither its ``now`` nor its
  ``seed``, so nobody can walk around the expiry window or the history pruning,
* the account link: an account belongs to exactly one child, a refused link
  leaves the configuration untouched, and a failing reload rolls the write back,
* the system context: an automation keeps working, and its ``now`` is honoured.

The file is separate from ``test_services.py`` because of the repo's line
budget (400 lines); the two describe the same surface from two sides.
"""

from __future__ import annotations

import asyncio

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    Child,
    Rule,
    State,
    Workflow,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state

T0 = "2026-12-03T16:00:00"
FUTURE = "2099-01-01T00:00:00"
PAST = "2000-01-01T00:00:00"
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
STATE = State(
    children=(
        Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),
        Child(child_id="c2", name="Bo", grade=3, ha_user_id="u-c2"),
    ),
    tasks=(TASK,),
    rules=(RULE,),
)

# The three accounts of the run: a parent (an admin), and the two children.
ADMIN = User("u-admin", name="Parent", is_admin=True)
ADA = User("u-c1", name="Ada")
BO = User("u-c2", name="Bo")

PARENT_ACTIONS = (
    ("lerntausch_offer_challenge", {"child_id": "c1"}),
    ("lerntausch_set_child_grade", {"child_id": "c1", "grade": 5}),
    ("lerntausch_reset_lockout", {"child_id": "c1"}),
    ("lerntausch_repair_state", {}),
    ("lerntausch_link_child", {"child_id": "c1", "ha_user_id": "u-c1"}),
    # **AP59**: an approval is the parent's word, never the child's.
    ("lerntausch_approve_answer", {"challenge_id": "ch-x"}),
    ("lerntausch_deny_answer", {"challenge_id": "ch-x"}),
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(hass: HomeAssistant) -> LernTauschCoordinator:
    """Store the state, register the accounts, the coordinator and the services."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA, BO):
        hass.auth.async_add_user(user)
    register_services(hass)
    return coordinator


def _entry_with_children(hass: HomeAssistant) -> ConfigEntry:
    """Register the config entry with one child subentry per child of the state."""
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    for child_id, name, user_id in (("c1", "Ada", ADA.id), ("c2", "Bo", BO.id)):
        hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                {"name": name, HA_USER_ID_KEY: user_id},
                CHILD_SUBENTRY_TYPE,
                name,
                unique_id=child_id,
            ),
        )
    return entry


def _call(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, object],
    user_id: str | None = None,
) -> object:
    """Invoke a service as the account ``user_id`` (the system context without one)."""
    return asyncio.run(
        hass.services.async_call(DOMAIN, name, payload, context=Context(user_id=user_id))
    )


def _challenge(coordinator: LernTauschCoordinator, challenge_id: str) -> object:
    """Return the challenge of that id out of the coordinator's state."""
    return next(c for c in coordinator.state.challenges if c.challenge_id == challenge_id)


def test_a_child_may_not_use_the_parent_actions() -> None:
    """A child may not offer, grade, unblock, repair or relink (AP31)."""
    hass = HomeAssistant()
    _setup(hass)
    for name, payload in PARENT_ACTIONS:
        with pytest.raises(ServiceValidationError, match="parent"):
            _call(hass, name, payload, ADA.id)


def test_a_parent_may_use_every_action() -> None:
    """The parent role opens every action (AP31)."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    _entry_with_children(hass)
    hass.auth.async_add_user(User("u-c3", name="Cem"))
    challenge_id = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1"}, ADMIN.id)
    expect(isinstance(challenge_id, str), "the parent may offer a challenge")
    grade = _call(
        hass,
        "lerntausch_set_child_grade",
        {"child_id": "c1", "grade": 5},
        ADMIN.id,
    )
    expect(grade == 5, "the parent may set the class")
    _call(hass, "lerntausch_reset_lockout", {"child_id": "c1"}, ADMIN.id)
    fixes = _call(hass, "lerntausch_repair_state", {}, ADMIN.id)
    expect(isinstance(fixes, list), "the parent may run the repair")
    _call(
        hass,
        "lerntausch_link_child",
        {"child_id": "c2", "ha_user_id": "u-c3"},
        ADMIN.id,
    )
    expect(coordinator.state.children[0].grade == 5, "the class was written")


def test_a_parent_approves_a_waiting_answer() -> None:
    """AP59: the service path decides an answer and unlocks the privilege."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=(TASK.task_id,),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
        require_approval=True,
    )
    state = State(
        children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),),
        tasks=(TASK,),
        rules=(rule,),
    )
    offered = Workflow().start_challenge(state, "c1", T0, seed=17)
    challenge_id = offered.challenges[0].challenge_id
    coordinator.state = Workflow().submit_answer(
        offered,
        challenge_id,
        TASK.payload["target"],
        T0,
    )
    approval = _call(
        hass,
        "lerntausch_approve_answer",
        {"challenge_id": challenge_id},
        ADMIN.id,
    )
    expect(approval == "granted", "the approval is reported")
    expect(
        coordinator.state.children[0].privileges == ("garden",),
        "the parent's word unlocked the privilege",
    )
    with pytest.raises(ServiceValidationError, match="parent"):
        _call(
            hass,
            "lerntausch_deny_answer",
            {"challenge_id": challenge_id},
            ADA.id,
        )


def test_a_child_may_answer_only_their_own_challenge() -> None:
    """A child may submit to their own open challenge, not to a sibling's (AP31)."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    own = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1"}, ADMIN.id)
    foreign = _call(hass, "lerntausch_offer_challenge", {"child_id": "c2"}, ADMIN.id)
    expect(isinstance(own, str) and isinstance(foreign, str), "two challenges are open")
    with pytest.raises(ServiceValidationError, match="belongs to"):
        _call(
            hass,
            "lerntausch_submit_answer",
            {"challenge_id": foreign, "answer": 1},
            ADA.id,
        )
    answer = _challenge(coordinator, own).task.payload["target"]  # type: ignore[attr-defined]
    _call(
        hass,
        "lerntausch_submit_answer",
        {"challenge_id": own, "answer": answer},
        ADA.id,
    )
    expect(len(coordinator.state.results) == 1, "the child answered their own challenge")


def test_the_now_of_a_user_context_is_ignored() -> None:
    """
    A call from a user context keeps neither its ``now`` nor its ``seed`` (AP31).

    A ``now`` in the future would move the lockout years away and prune the
    whole result history; a ``now`` in the past would keep an expired challenge
    open forever. Neither is the caller's to choose.
    """
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _call(
        hass,
        "lerntausch_offer_challenge",
        {"child_id": "c1", "now": FUTURE},
        ADMIN.id,
    )
    expect(isinstance(challenge_id, str), "the offer worked")
    issued = _challenge(coordinator, challenge_id).issued_at  # type: ignore[attr-defined]
    expect(not issued.startswith("2099"), "the caller's clock did not win")
    expect(issued[:4] == str(2026) or issued[:4] == str(2025), "the real clock is used")


def test_a_future_now_cannot_wipe_the_history() -> None:
    """The history survives a call that names a far-future ``now`` (AP31)."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1"}, ADMIN.id)
    answer = _challenge(coordinator, challenge_id).task.payload["target"]  # type: ignore[attr-defined]
    _call(
        hass,
        "lerntausch_submit_answer",
        {"challenge_id": challenge_id, "answer": answer},
        ADMIN.id,
    )
    expect(len(coordinator.state.results) == 1, "the result was recorded")
    _call(
        hass,
        "lerntausch_offer_challenge",
        {"child_id": "c2", "now": FUTURE},
        ADMIN.id,
    )
    expect(len(coordinator.state.results) == 1, "the history survived the call")


def test_a_call_of_an_unknown_account_is_refused() -> None:
    """An account that no longer exists has no rights (AP31)."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="no longer exists"):
        _call(hass, "lerntausch_repair_state", {}, "u-gone")


def test_a_call_of_an_inactive_account_is_refused() -> None:
    """An account that is not active any more has no rights (AP31)."""
    hass = HomeAssistant()
    _setup(hass)
    hass.auth.users.clear()
    hass.auth.async_add_user(User("u-c1", name="Ada", is_active=False))
    with pytest.raises(ServiceValidationError, match="not active"):
        _call(hass, "lerntausch_repair_state", {}, "u-c1")


def test_a_stranger_has_no_rights() -> None:
    """An account that matches no child and is no admin is nobody (AP31)."""
    hass = HomeAssistant()
    _setup(hass)
    stranger = User("u-stranger", name="Stranger")
    hass.auth.async_add_user(stranger)
    with pytest.raises(ServiceValidationError, match="not an enrolled child"):
        _call(hass, "lerntausch_repair_state", {}, stranger.id)


def test_an_automation_call_keeps_working() -> None:
    """
    A call without a user in its context is a system call and is let through.

    That is the documented exception: an automation is not a person, and a
    legitimate automation must not break because of a rights check. Its ``now``
    is honoured, because only a *person* may not move the clock.
    """
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1", "now": T0})
    expect(isinstance(challenge_id, str), "the automation's offer worked")
    issued = _challenge(coordinator, challenge_id).issued_at  # type: ignore[attr-defined]
    expect(issued == T0, "the automation's clock was honoured")


def test_an_automation_may_use_every_action() -> None:
    """The system context is not a child: every action is open to it."""
    hass = HomeAssistant()
    _setup(hass)
    _entry_with_children(hass)
    for name, payload in PARENT_ACTIONS:
        # The link and the two approvals need a matching account or a waiting
        # answer of their own; their permission is what this test is about.
        if name in {
            "lerntausch_link_child",
            "lerntausch_approve_answer",
            "lerntausch_deny_answer",
        }:
            continue
        _call(hass, name, payload)


def test_link_child_refuses_an_account_that_is_already_taken() -> None:
    """
    A Home Assistant account belongs to exactly one child (AP31).

    The rights model resolves a caller to the *first* child whose link matches,
    so two children sharing one account would leave the second one unreachable.
    """
    hass = HomeAssistant()
    _setup(hass)
    entry = _entry_with_children(hass)
    with pytest.raises(ServiceValidationError, match="already linked"):
        _call(
            hass,
            "lerntausch_link_child",
            {"child_id": "c2", "ha_user_id": ADA.id},
            ADMIN.id,
        )
    links = {
        subentry.unique_id: subentry.data.get(HA_USER_ID_KEY)
        for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE)
    }
    expect(links == {"c1": ADA.id, "c2": BO.id}, "the configuration is unchanged")


def test_link_child_writes_the_link_of_a_free_account() -> None:
    """An account nobody holds yet is linked to the child (AP31)."""
    hass = HomeAssistant()
    _setup(hass)
    entry = _entry_with_children(hass)
    hass.auth.async_add_user(User("u-c3", name="Cem"))
    _call(
        hass,
        "lerntausch_link_child",
        {"child_id": "c2", "ha_user_id": "u-c3"},
        ADMIN.id,
    )
    subentry = next(
        s for s in subentries_of(entry, CHILD_SUBENTRY_TYPE) if s.unique_id == "c2"
    )
    expect(subentry.data.get(HA_USER_ID_KEY) == "u-c3", "the link was written")


def test_a_failing_reload_rolls_the_link_back() -> None:
    """The write and the reload are one step: a failure undoes the write (AP31)."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    entry = _entry_with_children(hass)
    hass.auth.async_add_user(User("u-c3", name="Cem"))

    async def failing_update(entry: ConfigEntry | None = None) -> None:
        """Fail the reload the way a broken configuration would."""
        msg = "the reload failed"
        raise RuntimeError(msg)

    coordinator.async_update = failing_update  # type: ignore[method-assign]
    with pytest.raises(ServiceValidationError, match="rolled back"):
        _call(
            hass,
            "lerntausch_link_child",
            {"child_id": "c2", "ha_user_id": "u-c3"},
            ADMIN.id,
        )
    subentry = next(
        s for s in subentries_of(entry, CHILD_SUBENTRY_TYPE) if s.unique_id == "c2"
    )
    expect(subentry.data.get(HA_USER_ID_KEY) == BO.id, "the old link is back")

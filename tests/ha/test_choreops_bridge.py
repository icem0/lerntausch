"""
Tests for the AP76 ChoreOps bridge (**Q20** of §13).

The bridge is the live half of the ChoreOps mapping of AP75: it watches the
**reward-status sensor** of every mapped pair, offers the learning task when
the sensor says ``requested``, and reports the parents' decision back to
ChoreOps. These tests drive the real coordinator, the real service handlers
and the real bridge and pin what the bridge promises:

* the **trigger** is the state ``requested`` -- and only that state,
* the request is **idempotent**: one open challenge per child and reward,
* the decision is reported with the **names** ChoreOps takes, with the
  ``config_entry_id`` and with the **context of the parent who decided**,
* a **failure** is the repair note ``choreops_link_broken`` -- and never a
  crash, and never a decision taken back,
* a decision **without an approver** still reports, naming the deciding
  parent's account,
* the bonus ("Lernen bringt Punkte") runs only where the mapping names one,
* the listener is gone when the entry is unloaded.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from conftest import User, platform_integration
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry

from custom_components.lerntausch import async_setup_entry
from custom_components.lerntausch.choreops_bridge import ChoreOpsBridge
from custom_components.lerntausch.const import (
    DOMAIN,
    NOTIFY_SERVICE_KEY,
    SERVICE_APPROVE_ANSWER,
    SERVICE_DENY_ANSWER,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_SUBMIT_ANSWER,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    RULE_SUBENTRY_TYPE,
    Child,
    Rule,
    State,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state

TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
PRIVILEGE = "garden"
NOTIFY_TARGET = "mobile_app_ada"
USER_NAME = "Ada"
REWARD_NAME = "Bildschirmzeit"
APPROVER_NAME = "Mama"
CHOREOPS_ENTRY_ID = "choreops-1"
PAIR_UNIQUE_ID = f"{CHOREOPS_ENTRY_ID}_ada_screen_reward_status"
LATER = "2030-01-01T00:00:00"

RULE = Rule(
    rule_id="r1",
    privilege=PRIVILEGE,
    task_ids=(TASK_ID,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
    require_approval=True,
)
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),),
    tasks=(TASK,),
    rules=(RULE,),
)
ADMIN = User("u-admin", name="Parent", is_admin=True)
ADA = User("u-c1", name="Ada")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


class ChoreOpsCalls:
    """The ChoreOps calls a run recorded, with their data and their context."""

    def __init__(self) -> None:
        """Start without a call."""
        self.calls: list[tuple[str, dict[str, Any], Any]] = []

    def of(self, service: str) -> list[tuple[str, dict[str, Any], Any]]:
        """Return the calls of one service."""
        return [call for call in self.calls if call[0] == service]

    def names(self) -> list[str]:
        """Return the names of the services that were called."""
        return [call[0] for call in self.calls]


def _register_choreops(hass: HomeAssistant, calls: ChoreOpsCalls, *, fail: bool = False) -> None:
    """Register the three ChoreOps services the bridge calls."""

    async def handler(call: Any) -> None:
        """Record one call and fail when the test wants a broken ChoreOps."""
        calls.calls.append((call.service, dict(call.data), call.context))
        if fail:
            msg = "choreops: the name is unknown"
            raise RuntimeError(msg)

    for service in ("approve_reward", "disapprove_reward", "apply_bonus"):
        hass.services.async_register("choreops", service, handler)


def _choreops_entry(hass: HomeAssistant) -> ConfigEntry:
    """Return a ChoreOps config entry of the fake Home Assistant."""
    entry = ConfigEntry(CHOREOPS_ENTRY_ID, {"title": "ChoreOps"})
    entry.domain = "choreops"
    entry.title = "ChoreOps"
    asyncio.run(hass.config_entries.async_add(entry))
    return entry


def _pair_sensor(hass: HomeAssistant, choreops: ConfigEntry) -> str:
    """Register the reward-status sensor of the pair and return its entity id."""
    sensor = entity_registry.async_get(hass).async_get_or_create(
        "sensor",
        "choreops",
        PAIR_UNIQUE_ID,
        config_entry=choreops,
        original_name="Reward status - {reward_name}",
    )
    hass.states.async_set(
        sensor.entity_id,
        "available",
        {
            "friendly_name": "Ada Reward status - Bildschirmzeit",
            "user_name": USER_NAME,
            "reward_name": REWARD_NAME,
        },
    )
    return sensor.entity_id


def _link_data(**overrides: object) -> dict[str, object]:
    """Return the data of a mapping, with the given fields replaced."""
    data: dict[str, object] = {
        "choreops_entry_id": CHOREOPS_ENTRY_ID,
        "privilege": PRIVILEGE,
        "user_name": USER_NAME,
        "reward_name": REWARD_NAME,
        "approver_name": APPROVER_NAME,
        "cost_override": None,
        "bonus_name": None,
    }
    data.update(overrides)
    return data


def _setup(
    hass: HomeAssistant,
    *,
    link: dict[str, object] | None = None,
    calls: ChoreOpsCalls | None = None,
    fail: bool = False,
) -> tuple[LernTauschCoordinator, ChoreOpsCalls, str]:
    """Return a coordinator whose entry knows the child, the rule and the mapping."""
    recorded = calls if calls is not None else ChoreOpsCalls()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA):
        hass.auth.async_add_user(user)
    register_services(hass)
    _register_choreops(hass, recorded, fail=fail)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"name": "Ada", HA_USER_ID_KEY: ADA.id, NOTIFY_SERVICE_KEY: NOTIFY_TARGET},
            CHILD_SUBENTRY_TYPE,
            "Ada",
            unique_id="c1",
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"privilege": PRIVILEGE, "task_ids": [TASK_ID], "require_approval": True},
            RULE_SUBENTRY_TYPE,
            PRIVILEGE,
            unique_id="r1",
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            link if link is not None else _link_data(),
            CHOREOPS_SUBENTRY_TYPE,
            "Ada",
            unique_id="choreops_link:c1",
        ),
    )
    asyncio.run(coordinator.async_update(entry))
    # The notify target of the child: the note of the offer goes there.
    hass.services.async_register("notify", NOTIFY_TARGET, lambda call: None, None)
    choreops = _choreops_entry(hass)
    entity_id = _pair_sensor(hass, choreops)
    bridge = ChoreOpsBridge(hass, "eid", coordinator)
    coordinator.choreops_bridge = bridge
    asyncio.run(bridge.async_setup())
    return coordinator, recorded, entity_id


def _call(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, object],
    user_id: str | None = ADMIN.id,
) -> Any:
    """Invoke a service as the account ``user_id`` (the system context without one)."""
    return asyncio.run(
        hass.services.async_call(DOMAIN, name, payload, context=Context(user_id=user_id)),
    )


async def _settle() -> None:
    """Let the tasks of the event loop run (the bridge answers in one)."""
    for _ in range(10):
        await asyncio.sleep(0)


def _set_state(hass: HomeAssistant, entity_id: str, state: str) -> None:
    """Write the state of the pair sensor and let the bridge answer."""

    async def run() -> None:
        """Write the state and wait for the bridge's task."""
        hass.states.async_set(entity_id, state)
        await _settle()

    asyncio.run(run())


def _challenge_of(coordinator: LernTauschCoordinator, challenge_id: str) -> Any:
    """Return the challenge record of one challenge id."""
    return next(
        one for one in coordinator.state.challenges if one.challenge_id == challenge_id
    )


def _answer(hass: HomeAssistant, coordinator: LernTauschCoordinator, challenge_id: str) -> None:
    """Answer the open challenge correctly, as the child does."""
    challenge = _challenge_of(coordinator, challenge_id)
    _call(
        hass,
        SERVICE_SUBMIT_ANSWER,
        {"challenge_id": challenge_id, "answer": challenge.task.payload["target"]},
        ADA.id,
    )


def test_the_requested_state_offers_the_task_of_the_privilege() -> None:
    """The sensor says ``requested``: the child gets the task of the privilege."""
    hass = HomeAssistant()
    coordinator, _calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    expect(len(coordinator.state.challenges) == 1, "exactly one challenge was offered")
    challenge = coordinator.state.challenges[0]
    expect(challenge.child_id == "c1", "the challenge belongs to the mapped child")
    expect(challenge.task.task_id == TASK_ID, "it offers the task of the privilege")


def test_the_request_comes_from_choreops() -> None:
    """The request of the bridge carries the source ``choreops`` (AP61)."""
    hass = HomeAssistant()
    coordinator, _calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    requests = coordinator.reward_requests.open_requests()
    expect(len(requests) == 1, "the bridge asked for a reward")
    expect(requests[0].source == "choreops", "the source is the bridge")
    expect(requests[0].child_id == "c1", "the request names the child")
    expect(requests[0].privilege == PRIVILEGE, "the request names the privilege")


def test_a_second_requested_offers_no_second_task() -> None:
    """One open challenge per child and reward: the second claim waits."""
    hass = HomeAssistant()
    coordinator, _calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    _set_state(hass, entity_id, "requested")
    expect(len(coordinator.state.challenges) == 1, "still exactly one challenge")
    expect(
        len(coordinator.reward_requests) == 1,
        "and still exactly one open request",
    )
    expect(
        not any(issue.startswith("choreops_") for issue in coordinator.repair_issues),
        "the second claim is not even a refusal -- the bridge simply waits",
    )


def test_another_state_offers_no_task() -> None:
    """Only ``requested`` is the trigger -- the other states are nothing."""
    hass = HomeAssistant()
    coordinator, _calls, entity_id = _setup(hass)
    for state in ("locked", "available", "approved"):
        _set_state(hass, entity_id, state)
    expect(coordinator.state.challenges == (), "no challenge was offered")
    expect(len(coordinator.reward_requests) == 0, "and no request was made")


def test_the_approval_reports_the_reward_to_choreops() -> None:
    """The parent's word reaches ChoreOps -- with the names and the context."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": challenge_id})
    expect(calls.names() == ["approve_reward"], "the reward was approved")
    _name, data, context = calls.of("approve_reward")[0]
    expect(data["user_name"] == USER_NAME, "the ChoreOps user is named")
    expect(data["reward_name"] == REWARD_NAME, "the ChoreOps reward is named")
    expect(data["approver_name"] == APPROVER_NAME, "the ChoreOps approver is named")
    expect(
        data["config_entry_id"] == CHOREOPS_ENTRY_ID,
        "the call names the ChoreOps instance",
    )
    expect(context.user_id == ADMIN.id, "the call carries the context of the parent")


def test_the_cost_override_is_only_sent_when_it_is_set() -> None:
    """The cost override goes with the call only when the mapping names one."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass, link=_link_data(cost_override=0))
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": challenge_id})
    _name, data, _context = calls.of("approve_reward")[0]
    expect(data["cost_override"] == 0, "a gifted reward costs nothing in ChoreOps")


def test_without_a_cost_override_the_call_carries_none() -> None:
    """A mapping without a cost leaves the price to ChoreOps."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": challenge_id})
    _name, data, _context = calls.of("approve_reward")[0]
    expect("cost_override" not in data, "the call carries no cost override")


def test_the_refusal_reports_the_reward_to_choreops() -> None:
    """A refusal reaches ChoreOps as ``disapprove_reward``."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_DENY_ANSWER, {"challenge_id": challenge_id})
    expect(calls.names() == ["disapprove_reward"], "the reward was refused")
    _name, data, context = calls.of("disapprove_reward")[0]
    expect(data["user_name"] == USER_NAME, "the ChoreOps user is named")
    expect(data["reward_name"] == REWARD_NAME, "the ChoreOps reward is named")
    expect(data["approver_name"] == APPROVER_NAME, "the ChoreOps approver is named")
    expect(context.user_id == ADMIN.id, "the call carries the context of the parent")


def test_the_expiry_reports_the_reward_to_choreops() -> None:
    """The window closed: ChoreOps is told that the reward was not earned."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass)
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    # The answer arrives long after the window closed: the workflow records the
    # auto-miss and reports the expiry.
    with pytest.raises(ServiceValidationError, match="expired"):
        _call(
            hass,
            SERVICE_SUBMIT_ANSWER,
            {
                "challenge_id": challenge_id,
                "answer": TASK.payload["target"],
                "now": LATER,
            },
            None,
        )
    expect(calls.names() == ["disapprove_reward"], "the reward was refused")
    _name, data, _context = calls.of("disapprove_reward")[0]
    expect(data["reward_name"] == REWARD_NAME, "the ChoreOps reward is named")
    expect(data["approver_name"] == APPROVER_NAME, "the ChoreOps approver is named")


def test_a_failing_choreops_call_is_a_repair_note() -> None:
    """A broken ChoreOps is reported -- and the approval stays as it is."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass, fail=True)
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": challenge_id})
    expect(
        any(issue.startswith("choreops_link_broken") for issue in coordinator.repair_issues),
        "the failure is a repair note",
    )
    child = next(one for one in coordinator.state.children if one.child_id == "c1")
    expect(
        PRIVILEGE in child.privileges,
        "the LernTausch approval stands -- ChoreOps does not take it back",
    )
    expect(len(calls.calls) == 1, "the call was tried once")


def test_without_an_approver_the_deciding_parent_is_named() -> None:
    """No mapped approver: the call still runs and names the deciding account."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass, link=_link_data(approver_name=None))
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": challenge_id})
    expect(calls.names() == ["approve_reward"], "ChoreOps is called without an approver")
    _name, data, context = calls.of("approve_reward")[0]
    expect(data["approver_name"] == ADMIN.name, "the deciding parent is named")
    expect(context.user_id == ADMIN.id, "and the call carries the parent's context")
    expect(
        not any(issue.startswith("choreops_link_broken") for issue in coordinator.repair_issues),
        "a mapping without an approver is no broken link",
    )


def test_an_expiry_without_an_approver_names_the_bridge() -> None:
    """Nobody decided the expiry: the label falls back to the bridge's name."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass, link=_link_data(approver_name=None))
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    with pytest.raises(ServiceValidationError, match="expired"):
        _call(
            hass,
            SERVICE_SUBMIT_ANSWER,
            {
                "challenge_id": challenge_id,
                "answer": TASK.payload["target"],
                "now": LATER,
            },
            None,
        )
    _name, data, _context = calls.of("disapprove_reward")[0]
    expect(data["approver_name"] == "LernTausch", "the bridge names itself")


def test_the_bonus_runs_only_with_a_bonus_in_the_mapping() -> None:
    """A granted task without a reward awards the bonus of the mapping."""
    hass = HomeAssistant()
    coordinator, calls, _entity_id = _setup(hass, link=_link_data(bonus_name="Extra-Punkte"))
    challenge_id = _call(hass, SERVICE_OFFER_CHALLENGE, {"child_id": "c1"})
    _answer(hass, coordinator, str(challenge_id))
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": str(challenge_id)})
    expect(calls.names() == ["apply_bonus"], "the bonus was awarded")
    _name, data, context = calls.of("apply_bonus")[0]
    expect(data["bonus_name"] == "Extra-Punkte", "the ChoreOps bonus is named")
    expect(data["user_name"] == USER_NAME, "the ChoreOps user is named")
    expect(context.user_id == ADMIN.id, "the call carries the context of the parent")


def test_without_a_bonus_no_bonus_is_awarded() -> None:
    """A mapping without a bonus awards none."""
    hass = HomeAssistant()
    coordinator, calls, _entity_id = _setup(hass)
    challenge_id = _call(hass, SERVICE_OFFER_CHALLENGE, {"child_id": "c1"})
    _answer(hass, coordinator, str(challenge_id))
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": str(challenge_id)})
    expect(calls.calls == [], "no ChoreOps call at all")


def test_a_reward_task_gets_no_bonus() -> None:
    """A task that came from ChoreOps is the reward itself -- no bonus on top."""
    hass = HomeAssistant()
    coordinator, calls, entity_id = _setup(hass, link=_link_data(bonus_name="Extra-Punkte"))
    _set_state(hass, entity_id, "requested")
    challenge_id = coordinator.state.challenges[0].challenge_id
    _answer(hass, coordinator, challenge_id)
    _call(hass, SERVICE_APPROVE_ANSWER, {"challenge_id": challenge_id})
    expect(calls.names() == ["approve_reward"], "only the reward is reported")


def test_a_mapping_without_a_pair_sensor_is_reported() -> None:
    """A mapping whose sensor does not exist is a repair note, not a crash."""
    hass = HomeAssistant()
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(async_save_state(hass, STATE))
    asyncio.run(coordinator.async_update())
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            _link_data(),
            CHOREOPS_SUBENTRY_TYPE,
            "Ada",
            unique_id="choreops_link:c1",
        ),
    )
    asyncio.run(coordinator.async_update(entry))
    bridge = ChoreOpsBridge(hass, "eid", coordinator)
    coordinator.choreops_bridge = bridge
    asyncio.run(bridge.async_setup())
    expect(
        any(issue.startswith("choreops_link_broken") for issue in coordinator.repair_issues),
        "the missing sensor is reported",
    )


def test_the_listener_is_removed_when_the_entry_is_unloaded() -> None:
    """An unloaded entry keeps no listener -- and no coordinator."""
    hass = HomeAssistant()
    coordinator, _calls, entity_id = _setup(hass)
    entry = hass.config_entries.async_get_entry("eid")
    expect(entry is not None, "the entry is known")
    bridge = coordinator.choreops_bridge
    expect(bridge is not None, "the entry has a bridge")
    expect(hass.tracked_state_changes() == 1, "the bridge watches one sensor")
    asyncio.run(bridge.async_unload())
    expect(hass.tracked_state_changes() == 0, "the listener is gone")
    _set_state(hass, entity_id, "requested")
    expect(coordinator.state.challenges == (), "the unloaded bridge offers no task")


def test_the_integration_unloads_the_bridge_with_its_entry() -> None:
    """The bridge is registered with ``entry.async_on_unload`` -- and goes with it."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"name": "Ada", HA_USER_ID_KEY: ADA.id, NOTIFY_SERVICE_KEY: NOTIFY_TARGET},
            CHILD_SUBENTRY_TYPE,
            "Ada",
            unique_id="c1",
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"privilege": PRIVILEGE, "task_ids": [TASK_ID], "require_approval": True},
            RULE_SUBENTRY_TYPE,
            PRIVILEGE,
            unique_id="r1",
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(_link_data(), CHOREOPS_SUBENTRY_TYPE, "Ada", unique_id="choreops_link:c1"),
    )
    choreops = _choreops_entry(hass)
    entity_id = _pair_sensor(hass, choreops)
    asyncio.run(async_setup_entry(hass, entry))
    coordinator = entry.runtime_data
    expect(coordinator.choreops_bridge is not None, "the entry has a bridge")
    expect(hass.tracked_state_changes() == 1, "the bridge watches one sensor")
    # Core runs the callbacks of the entry after the integration unloaded.
    asyncio.run(
        entry.async_unload(hass, integration=platform_integration(hass, "lerntausch")),
    )
    expect(hass.tracked_state_changes() == 0, "the listener is gone with the entry")
    _set_state(hass, entity_id, "requested")
    expect(coordinator.state.challenges == (), "the unloaded bridge offers no task")


def test_the_bridge_uses_core_helper_not_a_hass_method() -> None:
    """
    The bridge listens through core's ``helpers.event`` function (0.7.2).

    Core's ``HomeAssistant`` has no ``async_track_state_change_event`` method;
    the shim used to offer one, and the bridge called it -- green here, an
    ``AttributeError`` at entry setup in real Home Assistant.
    """
    from homeassistant.helpers import event as core_event

    from custom_components.lerntausch import choreops_bridge

    expect(
        not hasattr(HomeAssistant, "async_track_state_change_event"),
        "the shim must not offer a method core does not have",
    )
    expect(
        choreops_bridge.async_track_state_change_event
        is core_event.async_track_state_change_event,
        "the bridge imports core's helper function",
    )
    expect(
        getattr(ChoreOpsBridge._on_state_change, "_hass_callback", False),
        "the listener is a @callback, so core runs it in the loop",
    )

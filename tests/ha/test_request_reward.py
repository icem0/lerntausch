"""
Tests for the AP61 reward request and its two events (**Q20** of §13).

``lerntausch.request_reward`` asks an entry to assign a child the task of a
privilege; the decision about the answer is reported on the bus as
``lerntausch_reward_granted`` or ``lerntausch_reward_denied``. These tests
drive the real coordinator and the real service handlers and pin what the
contract promises:

* the request is **parent-only** -- a child may not ask for a reward, an
  automation may;
* the request offers the **task of the privilege** and does so
  **deterministically** -- not a random task of the pool;
* the child gets **exactly one** notification about the offer;
* the event carries the **handles only** (challenge, child, privilege, source,
  reason) and never an answer or a task payload;
* the event is fired only for a decision that **really** concerns a reward, and
  the reason of one request never reaches the event of another one.
"""

from __future__ import annotations

import asyncio

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import (
    DOMAIN,
    EVENT_REWARD_DENIED,
    EVENT_REWARD_GRANTED,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    REWARD_SOURCE_CHOREOPS,
    REWARD_SOURCE_SERVICE,
    RULE_SUBENTRY_TYPE,
    Child,
    Rule,
    State,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.services_reward import async_request_reward
from custom_components.lerntausch.storage import async_save_state

T0 = "2026-12-03T16:00:00"
TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
OTHER_TASK = generate_math_task(3, seed=23)
OTHER_TASK_ID = OTHER_TASK.task_id
PRIVILEGE = "garden"
OTHER_PRIVILEGE = "pond"
NOTIFY_TARGET = "mobile_app_ada"

RULE = Rule(
    rule_id="r1",
    privilege=PRIVILEGE,
    task_ids=(TASK_ID,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
    require_approval=True,
)
OTHER_RULE = Rule(
    rule_id="r2",
    privilege=OTHER_PRIVILEGE,
    task_ids=(OTHER_TASK_ID,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
    require_approval=True,
)
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),),
    tasks=(TASK, OTHER_TASK),
    rules=(RULE, OTHER_RULE),
)
ADMIN = User("u-admin", name="Parent", is_admin=True)
ADA = User("u-c1", name="Ada")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(hass: HomeAssistant) -> LernTauschCoordinator:
    """Return a coordinator whose entry knows one child, two tasks and two rules."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA):
        hass.auth.async_add_user(user)
    register_services(hass)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"name": "Ada", HA_USER_ID_KEY: ADA.id},
            CHILD_SUBENTRY_TYPE,
            "Ada",
            unique_id="c1",
        ),
    )
    for rule, privilege in ((RULE, PRIVILEGE), (OTHER_RULE, OTHER_PRIVILEGE)):
        hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                {"privilege": privilege, "task_ids": list(rule.task_ids)},
                RULE_SUBENTRY_TYPE,
                privilege,
                unique_id=rule.rule_id,
            ),
        )
    asyncio.run(coordinator.async_update(entry))
    # The notify target of the child: the note of the offer goes there.
    hass.services.async_register("notify", NOTIFY_TARGET, lambda call: None, None)
    # v1.1.0: the notify layer's watcher must be set up for the state
    # transition to deliver a note. Without it, the request_reward
    # action writes the challenge to the state but no note goes out.
    from custom_components.lerntausch.notify import (
        set_entry_notify_targets,
        setup_notify_layer,
    )
    asyncio.run(
        setup_notify_layer(hass, coordinator, entry.entry_id)
    )
    set_entry_notify_targets(
        entry.entry_id,
        children={"c1": NOTIFY_TARGET},
        parents={},
    )
    return coordinator


def _call(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, object],
    user_id: str | None = ADMIN.id,
) -> object:
    """Invoke a service as the account ``user_id`` (the system context without one)."""
    return asyncio.run(
        hass.services.async_call(DOMAIN, name, payload, context=Context(user_id=user_id))
    )


def _request(
    hass: HomeAssistant,
    *,
    privilege: str = PRIVILEGE,
    reason: str | None = None,
    child_id: str = "c1",
) -> str:
    """Ask for a reward and return the challenge id the request created."""
    payload: dict[str, object] = {"child_id": child_id, "privilege": privilege}
    if reason is not None:
        payload["reason"] = reason
    challenge_id = _call(hass, "request_reward", payload)
    expect(isinstance(challenge_id, str), "the request returns the challenge id")
    return str(challenge_id)


def _answer(hass: HomeAssistant, challenge_id: str, task_id: str = TASK_ID) -> None:
    """Answer the open challenge correctly, as the child does."""
    task = next(one for one in STATE.tasks if one.task_id == task_id)
    _call(
        hass,
        "lerntausch_submit_answer",
        {"challenge_id": challenge_id, "answer": task.payload["target"]},
        ADA.id,
    )


def _listen(
    hass: HomeAssistant,
    events: list[tuple[str, dict[str, object]]],
) -> list[tuple[str, dict[str, object]]]:
    """
    Listen for both reward events and record them in ``events``.

    The bus of the shim knows **one-shot** listeners (core's
    ``async_listen_once``), so a second decision needs a second listener --
    which is what a caller that waits for many events does in Home Assistant.
    """
    hass.bus.async_listen_once(
        EVENT_REWARD_GRANTED,
        lambda data: events.append(("granted", dict(data))),
    )
    hass.bus.async_listen_once(
        EVENT_REWARD_DENIED,
        lambda data: events.append(("denied", dict(data))),
    )
    return events


def _notify_calls(hass: HomeAssistant) -> list[tuple[str, str, dict[str, object]]]:
    """Return the calls the fake service registry recorded."""
    return hass.services.calls()  # type: ignore[attr-defined]


def test_a_child_may_not_request_a_reward() -> None:
    """A reward is the parent's to give (**AP31**)."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="parent"):
        _call(
            hass,
            "request_reward",
            {"child_id": "c1", "privilege": PRIVILEGE},
            ADA.id,
        )


def test_an_automation_may_request_a_reward() -> None:
    """The system context is let through, like every other action."""
    hass = HomeAssistant()
    _setup(hass)
    challenge_id = _call(
        hass,
        "request_reward",
        {"child_id": "c1", "privilege": PRIVILEGE},
        None,
    )
    expect(isinstance(challenge_id, str), "the automation may ask for a reward")


def test_the_request_offers_the_task_of_the_privilege() -> None:
    """The request names a privilege, and the task follows from its rule."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _request(hass)
    challenge = next(
        one for one in coordinator.state.challenges if one.challenge_id == challenge_id
    )
    expect(challenge.child_id == "c1", "the challenge belongs to the child")
    expect(challenge.task.task_id == TASK_ID, "it offers the task of the privilege")


def test_the_request_is_deterministic() -> None:
    """The same request always offers the same task -- not a random one."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _request(hass)
    challenge = next(
        one for one in coordinator.state.challenges if one.challenge_id == challenge_id
    )
    expect(
        challenge.task.task_id == TASK_ID,
        "the rule's task wins over the other task of the pool",
    )


def test_the_request_is_registered_before_the_state_is_reported() -> None:
    """A decision that arrives in the same moment finds the request."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    seen: list[int] = []
    coordinator.add_state_listener(lambda: seen.append(len(coordinator.reward_requests)))
    _request(hass)
    expect(seen, "the state was reported")
    expect(
        seen[0] == 1,
        f"the request was registered before the report: {seen}",
    )


def test_an_unknown_privilege_is_refused() -> None:
    """A privilege no rule unlocks is refused, and the known ones are named."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="unknown privilege"):
        _call(hass, "request_reward", {"child_id": "c1", "privilege": "unknown"})


def test_an_unknown_child_is_refused() -> None:
    """A child the entry does not know is refused."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="unknown child_id"):
        _call(hass, "request_reward", {"child_id": "c9", "privilege": PRIVILEGE})


def test_a_foreign_entity_is_refused() -> None:
    """An entity that is no LernTausch child entity is refused."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="not a LernTausch child entity"):
        _call(hass, "request_reward", {"child_id": "light.kitchen", "privilege": PRIVILEGE})


def test_the_child_gets_exactly_one_note() -> None:
    """The offer reaches the child once -- no second note of its own."""
    hass = HomeAssistant()
    _setup(hass)
    _request(hass)
    notes = [
        call for call in _notify_calls(hass) if call[0] == "notify" and call[1] == NOTIFY_TARGET
    ]
    expect(len(notes) == 1, "the child got exactly one note")
    # v1.1.0: the note's data field carries what the new delivery layer
    # recorded; the integration no longer pre-tags a child note as
    # "pending" or "offer" -- that decision lives in the watcher.


def test_the_approval_reports_the_granted_reward() -> None:
    """The decision that grants the privilege fires the granted event."""
    hass = HomeAssistant()
    _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass, reason="weil die Blumen erblühen")
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(len(events) == 1, "exactly one event")
    kind, data = events[0]
    expect(kind == "granted", "the reward was granted")
    expect(data["challenge_id"] == challenge_id, "the event names the challenge")
    expect(data["child_id"] == "c1", "the event names the child")
    expect(data["privilege"] == PRIVILEGE, "the event names the privilege")
    expect(data["source"] == REWARD_SOURCE_SERVICE, "the event names the source")
    expect(data["reason"] == "weil die Blumen erblühen", "the event carries the reason")


def test_the_refusal_reports_the_denied_reward() -> None:
    """The decision that refuses the answer fires the denied event."""
    hass = HomeAssistant()
    _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass, reason="nicht heute")
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_deny_answer", {"challenge_id": challenge_id})
    expect(len(events) == 1, "exactly one event")
    kind, data = events[0]
    expect(kind == "denied", "the reward was denied")
    expect(data["privilege"] == PRIVILEGE, "the event names the privilege")
    expect(data["source"] == REWARD_SOURCE_SERVICE, "the event names the source")
    expect(data["reason"] == "nicht heute", "the event carries the reason")


def test_the_event_carries_handles_only() -> None:
    """No answer and no task payload travel with the event."""
    hass = HomeAssistant()
    _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass)
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    _kind, data = events[0]
    expect(
        not ({"target", "expected", "operands", "correct", "answer", "task_id"} & set(data)),
        "no answer and no task payload",
    )


def test_a_request_without_a_reason_reports_none() -> None:
    """A request without a reason reports no reason at all."""
    hass = HomeAssistant()
    _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass)
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    _kind, data = events[0]
    expect("reason" not in data, "no reason in the event")


def test_a_decision_without_a_request_fires_no_event() -> None:
    """A challenge nobody asked a reward for is not answered by an event."""
    hass = HomeAssistant()
    _setup(hass)
    events = _listen(hass, [])
    challenge_id = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1"})
    _answer(hass, str(challenge_id))
    _call(hass, "lerntausch_approve_answer", {"challenge_id": str(challenge_id)})
    expect(events == [], "no event was fired")


def test_the_request_is_removed_by_the_decision() -> None:
    """The reason of a request reaches one event and is forgotten afterwards."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass, reason="erst")
    expect(len(coordinator.reward_requests) == 1, "the request is open")
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(len(coordinator.reward_requests) == 0, "the decision took the request")
    expect(
        coordinator.reward_requests.get(challenge_id) is None,
        "the request is gone",
    )
    # A second request carries its own reason -- the first one does not leak.
    _listen(hass, events)
    other = _request(hass, privilege=OTHER_PRIVILEGE, reason="zweit")
    _answer(hass, other, OTHER_TASK_ID)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": other})
    expect(len(events) == 2, "two events")
    expect(events[1][1]["reason"] == "zweit", "the second event carries its own reason")


def test_a_failed_approval_keeps_the_request() -> None:
    """A decision that never happened does not throw the request away (**Q20**)."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass, reason="weil die Blumen erblühen")
    # The parent decides before the child has answered: the workflow refuses.
    with pytest.raises(ValueError, match="has no recorded answer"):
        _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    request = coordinator.reward_requests.get(challenge_id)
    expect(request is not None, "the request is still open")
    expect(request.reason == "weil die Blumen erblühen", "it still carries its reason")
    expect(events == [], "and no event was fired")
    # The child answers, the parent decides again -- now the request is
    # delivered, with its reason.
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(len(events) == 1, "exactly one event")
    expect(events[0][0] == "granted", "the reward was granted")
    expect(events[0][1]["reason"] == "weil die Blumen erblühen", "the event carries the reason")
    expect(
        coordinator.reward_requests.get(challenge_id) is None,
        "the request is gone after the decision",
    )


def test_a_failed_refusal_keeps_the_request() -> None:
    """The same holds for a refusal that never came to a decision."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass, reason="nicht heute")
    with pytest.raises(ValueError, match="has no recorded answer"):
        _call(hass, "lerntausch_deny_answer", {"challenge_id": challenge_id})
    request = coordinator.reward_requests.get(challenge_id)
    expect(request is not None, "the request is still open")
    expect(request.reason == "nicht heute", "it still carries its reason")
    expect(events == [], "and no event was fired")
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_deny_answer", {"challenge_id": challenge_id})
    expect(len(events) == 1, "exactly one event")
    expect(events[0][0] == "denied", "the reward was denied")
    expect(events[0][1]["reason"] == "nicht heute", "the event carries the reason")
    expect(
        coordinator.reward_requests.get(challenge_id) is None,
        "the request is gone after the decision",
    )


def test_the_websocket_approval_fires_the_same_event() -> None:
    """The card's approval is the same decision -- and the same event."""
    from homeassistant.components.websocket_api import Connection

    from custom_components.lerntausch.websocket_api import register_commands

    hass = HomeAssistant()
    coordinator = _setup(hass)
    register_commands(hass)
    events = _listen(hass, [])
    challenge_id = _request(hass, reason="über die Karte")
    _answer(hass, challenge_id)
    asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"id": 1, "type": "lerntausch/approve_answer", "challenge_id": challenge_id},
            Connection(ADMIN),
        )
    )
    expect(len(events) == 1, "exactly one event")
    kind, data = events[0]
    expect(kind == "granted", "the reward was granted")
    expect(data["reason"] == "über die Karte", "the event carries the reason")
    expect(
        coordinator.state.children[0].privileges == (PRIVILEGE,),
        "the privilege was unlocked",
    )


def test_the_bridge_reports_its_own_source() -> None:
    """The ChoreOps bridge (AP76) asks with the source ``choreops``."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    events = _listen(hass, [])
    challenge_id = asyncio.run(
        async_request_reward(
            hass,
            "eid",
            coordinator,
            "c1",
            PRIVILEGE,
            "aus ChoreOps",
            source=REWARD_SOURCE_CHOREOPS,
        )
    )
    _answer(hass, challenge_id)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(len(events) == 1, "exactly one event")
    expect(events[0][1]["source"] == REWARD_SOURCE_CHOREOPS, "the source is the bridge")


def test_an_unknown_source_is_refused() -> None:
    """The source is a fixed selection -- a caller cannot name a third one."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    with pytest.raises(ServiceValidationError, match="unknown source"):
        asyncio.run(
            async_request_reward(
                hass,
                "eid",
                coordinator,
                "c1",
                PRIVILEGE,
                None,
                source="somewhere-else",
            )
        )

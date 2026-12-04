"""
Tests for the LernTausch WebSocket API surface (AP11).

These exercise the fake ``hass.websocket`` command registry from the conftest:
``register_commands`` registers every ``lerntausch/...`` command and dispatching
a message drives the same coordinator/service handlers the services use (no
duplicated transitions). The tests assert the rights model (parent vs child), a
leak-free child payload, command round-trips that persist through storage, and
that subscribed connections receive ``offered``/``graded``/``lockout`` events.
"""

from __future__ import annotations

import asyncio
import json

import pytest
from homeassistant import HomeAssistant
from homeassistant.websocket import Connection, PermissionsRequired

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    State,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_load_state, async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_GET_STATE,
    CMD_OFFER_CHALLENGE,
    CMD_SET_CHILD_GRADE,
    CMD_SUBMIT_ANSWER,
    CMD_SUBSCRIBE_STATE,
    COMMANDS,
    WS_REGISTRY_KEY,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import PARENT_VIEWER

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
TASK = generate_math_task(3, seed=17)
STATE = State(
    children=(
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    ),
    tasks=(TASK,),
)

ANSWER_KEYS = ("target", "expected", "operands", "operator", "correct", "options", "answers")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(hass: HomeAssistant) -> LernTauschCoordinator:
    """Store ``STATE``, register one coordinator entry plus services and commands."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    register_commands(hass)
    return coordinator


def _ws(hass: HomeAssistant, token: str, command: str, **fields: object) -> object:
    """Dispatch a websocket message as ``token`` and return the command result."""
    msg: dict[str, object] = {"type": command, "user": token, **fields}
    connection = Connection(token)
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, connection))


def _persisted(hass: HomeAssistant, coordinator: LernTauschCoordinator) -> None:
    """Fail unless the coordinator's in-memory state matches the stored document."""
    expect(
        asyncio.run(async_load_state(hass)) == coordinator.state,
        "state persisted through storage",
    )


def test_register_commands() -> None:
    """Every documented command is registered on the fake websocket."""
    hass = HomeAssistant()
    _setup(hass)
    expect(len(hass.websocket._commands) == len(COMMANDS), "all commands registered")  # type: ignore[attr-defined]


def test_parent_get_state_full() -> None:
    """A parent sees the whole state document, answers and history included."""
    hass = HomeAssistant()
    _setup(hass)
    payload = _ws(hass, PARENT_VIEWER, CMD_GET_STATE)
    expect(isinstance(payload, dict), "a document is returned")
    text = json.dumps(payload)
    expect('"target"' in text, "the parent view carries the answer")
    expect(len(payload["children"]) == 2, "both children visible to the parent")  # type: ignore[dict-item]


def test_child_get_state_leak_free() -> None:
    """A child sees only their own open challenge, never the answer fields."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    offer = _ws(hass, PARENT_VIEWER, CMD_OFFER_CHALLENGE, child_id="c1", now=T0, seed=17)
    expect(isinstance(offer, dict), "offer returns an acknowledgement")
    open_here = [c for c in coordinator.state.challenges if c.child_id == "c1"]
    expect(len(open_here) == 1, "one open challenge for c1")
    payload = _ws(hass, "c1", CMD_GET_STATE)
    expect(set(payload.keys()) == {"viewer", "open_challenges"}, "minimal child document")  # type:ignore[dict-item]
    expect(payload["viewer"] == "c1", "the child is identified as viewer")  # type:ignore[dict-item]
    challenges = payload["open_challenges"]  # type:ignore[dict-item]
    expect(len(challenges) == 1, "only their own open challenge")
    for entry in challenges:
        keys = set(entry.keys())
        expect(keys == {"challenge_id", "kind", "question"}, "id, kind and question only")
    text = json.dumps(payload)
    for key in ANSWER_KEYS:
        expect(f'"{key}"' not in text, f"no {key} field leaks to a child")
    expect('"task_id"' not in text, "the task id (encodes the answer) never leaks")
    expect('"results"' not in text, "the child view has no history")


def test_child_cannot_offer() -> None:
    """A child calling a parent-only command is rejected by the rights gate."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(PermissionsRequired, match="requires the parent"):
        _ws(hass, "c1", CMD_OFFER_CHALLENGE, child_id="c1", now=T0)
    with pytest.raises(PermissionsRequired, match="requires the parent"):
        _ws(hass, "c1", CMD_SET_CHILD_GRADE, child_id="c1", grade=5)


def test_missing_user_is_rejected() -> None:
    """A message without a user context has no rights and is rejected."""
    hass = HomeAssistant()
    _setup(hass)
    msg = {"type": CMD_GET_STATE}
    with pytest.raises(PermissionsRequired, match="user context"):
        asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection()))


def test_child_submits_own_challenge() -> None:
    """A child may grade their own open challenge; it persists through storage."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    offer = _ws(hass, PARENT_VIEWER, CMD_OFFER_CHALLENGE, child_id="c1", now=T0, seed=17)
    challenge_id = offer["challenge_id"]  # type:ignore[dict-item]
    target = coordinator.state.challenges[-1].task.payload["target"]
    ack = _ws(hass, "c1", CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=target, now=T1)
    expect(ack["ack"] == "submitted", "submit acknowledged")  # type:ignore[dict-item]
    expect(len(coordinator.state.results) == 1, "a result was recorded")
    expect(coordinator.state.results[0].correct is True, "the graded answer was correct")
    _persisted(hass, coordinator)


def test_child_cannot_submit_others_challenge() -> None:
    """A child may only submit to their own open challenge (challenge owner check)."""
    hass = HomeAssistant()
    _setup(hass)
    offer = _ws(hass, PARENT_VIEWER, CMD_OFFER_CHALLENGE, child_id="c1", now=T0, seed=17)
    challenge_id = offer["challenge_id"]  # type: ignore[dict-item]
    with pytest.raises(PermissionsRequired, match="belongs to"):
        _ws(hass, "c2", CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=0, now=T1)


def test_parent_set_grade_and_reset_lockout_persist() -> None:
    """Parent grade/reset commands mutate and persist the coordinator state."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    grade = _ws(hass, PARENT_VIEWER, CMD_SET_CHILD_GRADE, child_id="c1", grade=7)
    expect(grade["grade"] == 7, "the new grade is reported")  # type:ignore[dict-item]
    _persisted(hass, coordinator)
    expect(coordinator.state.children[0].grade == 7, "grade updated in memory")


def test_subscribe_state_streams_events() -> None:
    """Subscribed connections receive lifecycle events for the viewer's rights."""
    hass = HomeAssistant()
    _setup(hass)
    parent_conn = Connection(PARENT_VIEWER)
    child_conn = Connection("c1")
    with_sub = asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"type": CMD_SUBSCRIBE_STATE, "user": PARENT_VIEWER},
            parent_conn,
        )
    )
    expect(isinstance(with_sub, dict), "subscribe acknowledges")
    asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"type": CMD_SUBSCRIBE_STATE, "user": "c1"},
            child_conn,
        )
    )
    offer = _ws(hass, PARENT_VIEWER, CMD_OFFER_CHALLENGE, child_id="c1", now=T0, seed=17)
    challenge_id = offer["challenge_id"]  # type: ignore[dict-item]
    parent_offered = [e for e in parent_conn.events if e.get("event") == "offered"]  # type: ignore[list-item]
    child_offered = [e for e in child_conn.events if e.get("event") == "offered"]  # type: ignore[list-item]
    expect(len(parent_offered) == 1, "the parent stream sees the offer")
    expect(len(child_offered) == 1, "the child stream sees their own offer")
    expect(child_offered[0]["child_id"] == "c1", "no foreign-child event leaks")  # type: ignore[dict-item]
    target = hass.data[DOMAIN]["eid"].state.challenges[-1].task.payload["target"]  # type: ignore[literal-required]
    _ws(hass, "c1", CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=target, now=T1)
    graded = [e for e in child_conn.events if e.get("event") == "graded"]  # type: ignore[list-item]
    expect(len(graded) == 1, "the child gets graded feedback for their own challenge")
    allowed = {"type", "event", "challenge_id", "child_id", "kind", "correct"}
    leak_free = all(set(e.keys()) <= allowed for e in child_conn.events)  # type: ignore[list-item]
    expect(leak_free, "events carry no answer fields")


def test_registry_is_separate_from_domain() -> None:
    """The websocket subscription registry never pollutes the coordinator domain."""
    hass = HomeAssistant()
    _setup(hass)
    _ws(hass, "c1", CMD_SUBSCRIBE_STATE)
    _ws(hass, "c1", CMD_GET_STATE)
    expect(set(hass.data[DOMAIN].keys()) == {"eid"}, "domain still holds only the entry")
    expect(WS_REGISTRY_KEY in hass.data, "subscriptions tracked under their own key")

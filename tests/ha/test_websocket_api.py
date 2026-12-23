"""
Tests for the LernTausch WebSocket API surface (AP11, rights migrated AP13).

These exercise the fake ``hass.websocket`` command registry from the conftest:
``register_commands`` registers every ``lerntausch/...`` command and dispatching
a message drives the same coordinator/service handlers the services use (no
duplicated transitions). The tests assert the rights model built on the
**connection's** core ``User`` record (admin or explicitly approved -> parent
role, ``Child.ha_user_id`` -> child role, unknown/missing/inactive -> rejected),
a leak-free child payload, command round-trips that persist through storage, and
that subscribed connections receive ``offered``/``graded``/``lockout`` events.

Since AP32 the wire protocol is core's: every message carries the ``id`` core
requires and only the fields the command declares -- no ``now``, no ``seed``
(see ``tests/ha/test_websocket_protocol.py`` for the protocol tests).
"""

from __future__ import annotations

import asyncio
import json
from itertools import count

import probatio
import pytest
from homeassistant import HomeAssistant
from homeassistant.components.websocket_api import Connection, User

from custom_components.lerntausch import ws_payload_filter
from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    Rule,
    State,
    Workflow,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_load_state, async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_APPROVE_ANSWER,
    CMD_DENY_ANSWER,
    CMD_GET_STATE,
    CMD_OFFER_CHALLENGE,
    CMD_SET_CHILD_GRADE,
    CMD_SUBMIT_ANSWER,
    CMD_SUBSCRIBE_STATE,
    COMMANDS,
    WS_CONNECTIONS_KEY,
    WS_REGISTRY_KEY,
    register_commands,
    set_approvers,
)
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

T0 = "2026-12-03T16:00:00"
TASK = generate_math_task(3, seed=17)
STATE = State(
    children=(
        Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),
        Child(child_id="c2", name="Bo", grade=3),
    ),
    tasks=(TASK,),
)

# The connection's authenticated core user; nothing identifies the caller inside
# ``msg``. ``c2`` has no ``ha_user_id`` link, so its ``child_id`` is the token.
ADMIN = User("u-admin", name="Admin User", is_admin=True)
APPROVER = User("u-approver", name="Approver User")
ADA = User("u-c1", name="Ada")
BO = User("c2", name="Bo")
OUTSIDER = User("u-outsider", name="Stranger")
INACTIVE = User("u-c1", name="Ada", is_active=False)

# The payload keys that carry or identify the answer. The **options** of a
# multiple-choice task are not one of them: they are the alternatives of the
# question and the child needs them to answer -- only ``correct`` (the key that
# names the right one) may not travel (AP35/F14).
ANSWER_KEYS = ("target", "expected", "operands", "operator", "correct", "answers", "word")

# Core requires every websocket message to carry an ``id``
# (``components/websocket_api/messages.py``:31), and the ids have to increase.
_MESSAGE_IDS = count(1)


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


def _ws(hass: HomeAssistant, user: User | None, command: str, **fields: object) -> object:
    """Dispatch a websocket message over a connection authenticated as ``user``."""
    msg: dict[str, object] = {"id": next(_MESSAGE_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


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


def test_handlers_use_the_core_argument_order() -> None:
    """
    Every handler takes ``(hass, connection, msg)`` -- the order core calls them.

    Core dispatches a websocket command as ``func(hass, connection, msg)``
    (``components/websocket_api/decorators.py``:26). A handler that takes
    ``(hass, msg, connection)`` gets the connection as the message and the
    message as the connection -- in real Home Assistant the user would then be
    read off the message dictionary (``None``) and every command would end as
    *unauthorized*. The shim calls the handlers in core's order, so this test
    pins the convention the shim and core share.
    """
    import inspect

    from custom_components.lerntausch import (
        websocket_answers,
        websocket_api,
        ws_assignments,
        ws_config,
        ws_dashboard,
        ws_exercises,
        ws_people,
    ws_reset,
        ws_rewards,
        ws_state,
        ws_task_sets,
        ws_tasks,
        ws_tip,
    )

    handlers = [
        getattr(websocket_api, name)
        for name in dir(websocket_api)
        if name.startswith("_handle_") and inspect.isfunction(getattr(websocket_api, name))
    ]
    # **AP59**: the approval handlers live in ``websocket_answers`` and are
    # imported into ``websocket_api``; they obey the same argument order.
    handlers += [
        getattr(websocket_answers, name)
        for name in websocket_answers.__all__
        if name.startswith("handle_")
    ]
    # **AP80**: the configuration command of the panel lives in ``ws_config``.
    handlers.append(ws_config.handle_get_config)
    # **AP88**: the dashboard command of the two cards lives in ``ws_dashboard``.
    handlers.append(ws_dashboard.handle_get_dashboard)
    # The state command lives in ``ws_state`` since AP88.
    handlers.append(ws_state.handle_get_state)
    # **AP81**: the task exchange of the panel lives in ``ws_tasks``.
    handlers += [ws_tasks.handle_export_tasks, ws_tasks.handle_import_tasks]
    # The pictures and the generator of the task page live there too.
    handlers += [ws_tasks.handle_set_task_image, ws_tasks.handle_generate_tasks]
    # The task management (delete, task sets) lives in ``ws_task_sets``.
    handlers += [
        getattr(ws_task_sets, name) for name in ws_task_sets.__all__ if name.startswith("handle_")
    ]
    # The rewards page of the panel lives in ``ws_rewards``.
    handlers += [
        getattr(ws_rewards, name) for name in ws_rewards.__all__ if name.startswith("handle_")
    ]
    # The exercises page of the panel lives in ``ws_exercises``.
    handlers += [
        getattr(ws_exercises, name) for name in ws_exercises.__all__ if name.startswith("handle_")
    ]
    # The assignments page of the panel lives in ``ws_assignments`` (v0.20.0).
    handlers += [
        getattr(ws_assignments, name)
        for name in ws_assignments.__all__
        if name.startswith("handle_")
    ]
    # The children and parents pages of the panel live in ``ws_people`` (v1.4.0).
    handlers += [
        getattr(ws_people, name) for name in ws_people.__all__ if name.startswith("handle_")
    ]
    # The reset page of the panel lives in ``ws_reset`` (v0.23.0).
    handlers += [
        getattr(ws_reset, name) for name in ws_reset.__all__ if name.startswith("handle_")
    ]
    # The child's "Give me a tip" lives in ``ws_tip``.
    handlers += [getattr(ws_tip, name) for name in ws_tip.__all__ if name.startswith("handle_")]
    expect(len(handlers) == len(COMMANDS), "every command has a handler")
    for handler in handlers:
        parameters = list(inspect.signature(handler).parameters)
        expect(
            parameters == ["hass", "connection", "msg"],
            f"{handler.__name__} takes (hass, connection, msg), not {parameters}",
        )


def test_admin_get_state_full() -> None:
    """An admin (``connection.user.is_admin``) sees the whole state document."""
    hass = HomeAssistant()
    _setup(hass)
    payload = _ws(hass, ADMIN, CMD_GET_STATE)
    expect(isinstance(payload, dict), "a document is returned")
    text = json.dumps(payload)
    expect('"target"' in text, "the admin view carries the answer")
    expect(len(payload["children"]) == 2, "both children visible to the admin")  # type: ignore[dict-item]


def test_approver_get_state_full() -> None:
    """A non-admin listed as approver gets the same rights as an admin."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(PermissionsRequired, match="not an enrolled child"):
        _ws(hass, APPROVER, CMD_GET_STATE)
    set_approvers(hass, (APPROVER.id,))
    payload = _ws(hass, APPROVER, CMD_GET_STATE)
    expect('"target"' in json.dumps(payload), "the approver view carries the answer")
    expect(
        set(hass.data[DOMAIN]) == {"eid"},
        "the approver registry lives outside the domain bucket",
    )


def test_the_parent_view_carries_no_approver_list() -> None:
    """The separate approver list is gone from the state document too."""
    hass = HomeAssistant()
    _setup(hass)
    set_approvers(hass, (APPROVER.id,))
    payload = _ws(hass, APPROVER, CMD_GET_STATE)
    expect("approvers" not in payload, "no approver field in the parent view")  # type: ignore[operator]
    child = _ws(hass, ADA, CMD_GET_STATE)
    expect("approvers" not in child, "nor in the child view")


def test_a_child_in_the_parent_list_stays_a_child() -> None:
    """
    A child's account stays a child, even when it is listed as a parent.

    A child is never a parent (**Q6**): the parent form refuses such an account,
    and the rights model does not hand out the parent role either.
    """
    hass = HomeAssistant()
    _setup(hass)
    set_approvers(hass, (ADA.id,))
    payload = _ws(hass, ADA, CMD_GET_STATE)
    expect(
        set(payload.keys()) == {"viewer", "status", "open_challenges"},  # type: ignore[dict-item]
        "the child document: the viewer, their own status and their challenges",
    )
    expect(payload["viewer"] == "c1", "the child is identified by their child_id")  # type: ignore[dict-item]
    with pytest.raises(PermissionsRequired, match="requires the parent"):
        _ws(hass, ADA, CMD_OFFER_CHALLENGE, child_id="c1")


def test_child_get_state_leak_free() -> None:
    """A child (``connection.user.id == Child.ha_user_id``) sees no answer field."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    offer = _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c1")
    expect(isinstance(offer, dict), "offer returns an acknowledgement")
    open_here = [c for c in coordinator.state.challenges if c.child_id == "c1"]
    expect(len(open_here) == 1, "one open challenge for c1")
    payload = _ws(hass, ADA, CMD_GET_STATE)
    expect(
        set(payload.keys()) == {"viewer", "status", "open_challenges"},  # type:ignore[dict-item]
        "the child document: the viewer, their own status and their challenges",
    )
    expect(payload["viewer"] == "c1", "the child is identified by their child_id")  # type:ignore[dict-item]
    status = payload["status"]  # type:ignore[index]
    expect(status["phase"] == "offered", "the status knows the phase")
    expect(status["attempts_used"] == 0, "and the attempts")
    expect(status["child_name"] == "Ada", "and the child's own name")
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
    expect('"ha_user_id"' not in text, "the account link is not part of a child view")
    expect("Bo" not in text, "the sibling is not part of a child view")


def test_child_without_ha_user_id_falls_back() -> None:
    """Without an account link the child is resolved from their ``child_id``."""
    hass = HomeAssistant()
    _setup(hass)
    payload = _ws(hass, BO, CMD_GET_STATE)
    expect(
        set(payload.keys()) == {"viewer", "status", "open_challenges"},  # type:ignore[dict-item]
        "the child document: the viewer, their own status and their challenges",
    )
    expect(payload["viewer"] == "c2", "the fallback token is the child_id")  # type:ignore[dict-item]


def test_child_cannot_offer_or_grade() -> None:
    """A child calling a parent-only command is rejected by the rights gate."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(PermissionsRequired, match="requires the parent"):
        _ws(hass, ADA, CMD_OFFER_CHALLENGE, child_id="c1")
    with pytest.raises(PermissionsRequired, match="requires the parent"):
        _ws(hass, ADA, CMD_SET_CHILD_GRADE, child_id="c1", grade=5)


def test_unknown_user_is_rejected() -> None:
    """A connection user that matches nobody has no rights."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(PermissionsRequired, match="not an enrolled child"):
        _ws(hass, OUTSIDER, CMD_GET_STATE)


def test_missing_connection_user_is_rejected() -> None:
    """A connection without an authenticated user is rejected (nothing in ``msg``)."""
    hass = HomeAssistant()
    _setup(hass)
    msg = {"id": 41, "type": CMD_GET_STATE}
    with pytest.raises(PermissionsRequired, match="no authenticated user"):
        asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection()))


def test_inactive_user_is_rejected() -> None:
    """An inactive user record has no rights (core gates on the active state)."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(PermissionsRequired, match="not active"):
        _ws(hass, INACTIVE, CMD_GET_STATE)


def test_user_field_in_msg_has_no_rights() -> None:
    """Rights never come from ``msg``: a legacy user field cannot grant anything."""
    hass = HomeAssistant()
    _setup(hass)
    msg = {"id": 42, "type": CMD_GET_STATE, "user": "parent"}
    with pytest.raises(probatio.Invalid):
        asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(None)))
    payload = _ws(hass, ADA, CMD_GET_STATE, **{})
    expect(payload["viewer"] == "c1", "the connection user decides, not msg")  # type:ignore[dict-item]


def test_no_magic_parent_token() -> None:
    """The privilege-holder token of AP11 is gone from the rights filter."""
    exported = {name for name in dir(ws_payload_filter) if not name.startswith("_")}
    expect("PARENT_VIEWER" not in exported, "no magic parent token is exported")
    expect("ROLE_PARENT" in exported, "the role constant replaced it")


def test_child_submits_own_challenge() -> None:
    """A child may grade their own open challenge; it persists through storage."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    offer = _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c1")
    challenge_id = offer["challenge_id"]  # type:ignore[dict-item]
    target = coordinator.state.challenges[-1].task.payload["target"]
    ack = _ws(hass, ADA, CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=target)
    expect(ack["ack"] == "submitted", "submit acknowledged")  # type:ignore[dict-item]
    expect(len(coordinator.state.results) == 1, "a result was recorded")
    expect(coordinator.state.results[0].correct is True, "the graded answer was correct")
    _persisted(hass, coordinator)


def test_child_cannot_submit_others_challenge() -> None:
    """A child may only submit to their own open challenge (challenge owner check)."""
    hass = HomeAssistant()
    _setup(hass)
    offer = _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c1")
    challenge_id = offer["challenge_id"]  # type: ignore[dict-item]
    with pytest.raises(PermissionsRequired, match="belongs to"):
        _ws(hass, BO, CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=0)


def test_admin_set_grade_and_reset_lockout_persist() -> None:
    """Admin grade/reset commands mutate and persist the coordinator state."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    grade = _ws(hass, ADMIN, CMD_SET_CHILD_GRADE, child_id="c1", grade=7)
    expect(grade["grade"] == 7, "the new grade is reported")  # type:ignore[dict-item]
    _persisted(hass, coordinator)
    expect(coordinator.state.children[0].grade == 7, "grade updated in memory")
    expect(coordinator.state.children[0].ha_user_id == "u-c1", "the account link survives")


def test_subscribe_state_streams_events() -> None:
    """Subscribed connections receive lifecycle events for the viewer's rights."""
    hass = HomeAssistant()
    _setup(hass)
    admin_conn = Connection(ADMIN)
    child_conn = Connection(ADA)
    with_sub = asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"id": 51, "type": CMD_SUBSCRIBE_STATE},
            admin_conn,
        )
    )
    expect(isinstance(with_sub, dict), "subscribe acknowledges")
    asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"id": 52, "type": CMD_SUBSCRIBE_STATE},
            child_conn,
        )
    )
    offer = _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c1")
    challenge_id = offer["challenge_id"]  # type: ignore[dict-item]
    admin_offered = [e for e in admin_conn.events if e.get("event") == "offered"]  # type: ignore[list-item]
    child_offered = [e for e in child_conn.events if e.get("event") == "offered"]  # type: ignore[list-item]
    expect(len(admin_offered) == 1, "the admin stream sees the offer")
    expect(len(child_offered) == 1, "the child stream sees their own offer")
    expect(child_offered[0]["child_id"] == "c1", "no foreign-child event leaks")  # type: ignore[dict-item]
    target = hass.data[DOMAIN]["eid"].state.challenges[-1].task.payload["target"]  # type: ignore[literal-required]
    _ws(hass, ADA, CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=target)
    graded = [e for e in child_conn.events if e.get("event") == "graded"]  # type: ignore[list-item]
    expect(len(graded) == 1, "the child gets graded feedback for their own challenge")
    allowed = {"type", "event", "challenge_id", "child_id", "kind", "correct", "approval"}
    leak_free = all(set(e.keys()) <= allowed for e in child_conn.events)  # type: ignore[list-item]
    expect(leak_free, "events carry no answer fields")


def _pending_coordinator(coordinator: LernTauschCoordinator) -> str:
    """Replace the coordinator state by one whose only answer waits for a parent."""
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
    return challenge_id


def test_a_child_cannot_approve_and_a_parent_can() -> None:
    """AP59: the decision is parent-only, and granting unlocks the privilege."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _pending_coordinator(coordinator)
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ADA, CMD_APPROVE_ANSWER, challenge_id=challenge_id)
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ADA, CMD_DENY_ANSWER, challenge_id=challenge_id)
    ack = _ws(hass, ADMIN, CMD_APPROVE_ANSWER, challenge_id=challenge_id)
    expect(ack["approval"] == "granted", "the grant is reported")  # type: ignore[index]
    expect(
        coordinator.state.children[0].privileges == ("garden",),
        "the privilege is unlocked",
    )
    _persisted(hass, coordinator)


def test_the_child_sees_the_decision() -> None:
    """A subscribed child receives the ``approval`` event of the decision."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    child_conn = Connection(ADA)
    asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"id": 61, "type": CMD_SUBSCRIBE_STATE},
            child_conn,
        )
    )
    challenge_id = _pending_coordinator(coordinator)
    _ws(hass, ADMIN, CMD_DENY_ANSWER, challenge_id=challenge_id)
    decisions = [e for e in child_conn.events if e.get("event") == "approval"]  # type: ignore[list-item]
    expect(len(decisions) == 1, "the child sees the decision")
    expect(decisions[0]["approval"] == "denied", "the refusal is reported")  # type: ignore[index]


def test_registry_is_separate_from_domain() -> None:
    """The websocket subscription/approver registry never disturbs the entry data."""
    hass = HomeAssistant()
    _setup(hass)
    _ws(hass, BO, CMD_SUBSCRIBE_STATE)
    _ws(hass, BO, CMD_GET_STATE)
    expect(set(hass.data[DOMAIN].keys()) == {"eid"}, "domain still holds only the entry")
    expect(WS_REGISTRY_KEY in hass.data, "subscriptions tracked under their own key")


def test_the_subscription_registry_does_not_grow() -> None:
    """
    A repeated subscribe must not register the connection twice (AP39).

    The card subscribes again after every dashboard reload; before, every call
    appended the connection again, so the registry grew without bound.
    """
    hass = HomeAssistant()
    _setup(hass)
    connection = Connection(ADMIN)
    connection.subscriptions = {"lerntausch/state": object()}
    msg = {"id": 1, "type": CMD_SUBSCRIBE_STATE}
    asyncio.run(hass.websocket.async_handle_message(hass, msg, connection))
    asyncio.run(hass.websocket.async_handle_message(hass, msg, connection))
    registry = hass.data[WS_REGISTRY_KEY][WS_CONNECTIONS_KEY]
    expect(len(registry) == 1, "the connection is registered once")


def test_a_closed_connection_is_dropped_from_the_registry() -> None:
    """
    A connection without a subscription is gone (AP39).

    The registry kept every closed socket for the whole life of the process.
    """
    hass = HomeAssistant()
    _setup(hass)
    gone = Connection(ADMIN)
    gone.subscriptions = {}
    alive = Connection(ADMIN)
    alive.subscriptions = {"lerntausch/state": object()}
    msg = {"id": 1, "type": CMD_SUBSCRIBE_STATE}
    asyncio.run(hass.websocket.async_handle_message(hass, msg, gone))
    asyncio.run(hass.websocket.async_handle_message(hass, msg, alive))
    registry = hass.data[WS_REGISTRY_KEY][WS_CONNECTIONS_KEY]
    expect(
        all(connection is not gone for connection, _ in registry),
        "the closed connection is gone",
    )
    expect(any(connection is alive for connection, _ in registry), "the open one stays")

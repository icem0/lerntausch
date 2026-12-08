"""
Home Assistant WebSocket API surface for LernTausch (AP11, rights AP13, AP32).

Registers ``lerntausch/...`` websocket commands that mirror the service
semantics of ``services.py`` -- they reuse the same schema validators and
``svc_*`` handlers (plus the coordinator's ``async_save``) so no state
transition is duplicated here.

Commands:

* ``lerntausch/subscribe_state`` -- stream ``offered``/``graded``/``lockout``
  events to the connection.
* ``lerntausch/offer_challenge`` -- open a challenge (parent role only).
* ``lerntausch/submit_answer`` -- grade one attempt on the viewer's own
  open challenge (or any for a parent role).
* ``lerntausch/get_state`` -- the rights-filtered state view (see
  :mod:`ws_payload_filter`). A parent gets the whole state (plus the repair
  notes of the entry) and the ``approvers`` field -- the accounts the entry
  names as approvers and the account that is asking (AP36); a child gets their
  own status and their own open challenges -- with the options of a
  multiple-choice task, but never the key that names the right one
  (AP35/F14).
* ``lerntausch/set_child_grade`` and ``lerntausch/reset_lockout`` -- parent-role
  adjustments.

**The wire protocol is core's, not ours (AP32).** Core validates every message
before a handler sees it (``components/websocket_api/connection.py``:325 calls
``schema(msg)``) and the schema **rejects unknown keys**: ``probatio``'s
default ``PREVENT_EXTRA``, which ``BASE_COMMAND_MESSAGE_SCHEMA``
(``components/websocket_api/messages.py``:31) does not override. So the fields
declared here are the whole protocol -- a message with a field that is not
declared is refused with core's ``invalid_format`` instead of being silently
ignored. Every command therefore declares an optional ``config_entry_id`` (the
entry it works on) and **neither ``now`` nor ``seed``**: the clock is the
coordinator's, not the caller's -- a caller that could move it would walk
around the expiry window and the lockout (the rule the service path applies
in the user context, see :mod:`custom_components.lerntausch.services_rights`).

Rights come from the authenticated user **on the connection** (core's
``ActiveConnection.user``, a ``User`` record with ``id``/``name``/``is_admin``/
``is_owner``) -- never from a field inside ``msg``, which a real frontend cannot
populate anyway. :func:`ws_payload_filter.viewer_for_connection` resolves that
record (plus the optional ``Child.ha_user_id`` link) to a viewer; a missing,
inactive or unknown user raises :exc:`~.ws_payload_filter.PermissionsRequired`
(a core ``Unauthorized``).

Every handler resolves the **entry** first and the viewer **against that very
entry**: the targeted entry's coordinator decides which children exist, so a
viewer resolved against another entry would be resolved against the wrong
children (AP32 -- the old order resolved the viewer against the singleton and
broke every command as soon as a second entry was set up). Every handler then
runs ``require_role`` before it does anything at all, and ``submit_answer``
runs ``require_challenge_owner`` on top of it. See ``docs/ws_api.md`` for the
full wire protocol.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import probatio
from homeassistant.components import websocket_api

from .logic import State
from .services import (
    schema_offer_challenge,
    schema_reset_lockout,
    schema_set_child_grade,
    schema_submit_answer,
    svc_offer_challenge,
    svc_reset_lockout,
    svc_set_child_grade,
    svc_submit_answer,
)
from .services_target import resolve_entry
from .ws_payload_filter import (
    PermissionsRequired,
    Viewer,
    filter_payload,
    is_parent,
    require_challenge_owner,
    require_role,
    transition_events,
    viewer_for_connection,
    visible_events,
)
from .ws_registry import (
    WS_APPROVERS_KEY,
    WS_CONNECTIONS_KEY,
    WS_REGISTRY_KEY,
    approver_ids,
    set_approvers,
)

if TYPE_CHECKING:
    from typing import Any

    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = [
    "CMD_GET_STATE",
    "CMD_OFFER_CHALLENGE",
    "CMD_RESET_LOCKOUT",
    "CMD_SET_CHILD_GRADE",
    "CMD_SUBSCRIBE_STATE",
    "CMD_SUBMIT_ANSWER",
    "COMMANDS",
    "WS_APPROVERS_KEY",
    "WS_CONNECTIONS_KEY",
    "WS_REGISTRY_KEY",
    "register_commands",
    "set_approvers",
]

CMD_GET_STATE = "lerntausch/get_state"
CMD_OFFER_CHALLENGE = "lerntausch/offer_challenge"
CMD_RESET_LOCKOUT = "lerntausch/reset_lockout"
CMD_SET_CHILD_GRADE = "lerntausch/set_child_grade"
CMD_SUBSCRIBE_STATE = "lerntausch/subscribe_state"
CMD_SUBMIT_ANSWER = "lerntausch/submit_answer"

COMMANDS: tuple[str, ...] = (
    CMD_SUBSCRIBE_STATE,
    CMD_OFFER_CHALLENGE,
    CMD_SUBMIT_ANSWER,
    CMD_GET_STATE,
    CMD_SET_CHILD_GRADE,
    CMD_RESET_LOCKOUT,
)


def _call_data(msg: dict[str, Any], **fields: Any) -> dict[str, Any]:
    """
    Build the service call data of a message: its own fields plus the target.

    The message carries **no** clock and **no** seed -- the wire protocol does
    not have such fields (core refuses a message with an unknown key), and the
    clock is not the caller's to choose. Only the entry target is taken from
    the message; every other field is named by the handler, so nothing can slip
    in behind the protocol.
    """
    data = dict(fields)
    entry_id = msg.get("config_entry_id")
    if isinstance(entry_id, str) and entry_id.strip():
        data["config_entry_id"] = entry_id.strip()
    return data


def _registry(hass: HomeAssistant) -> list[tuple[Any, Viewer]]:
    """Return the per-hass list of subscribed ``(connection, viewer)`` pairs."""
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    connections = bucket.setdefault(WS_CONNECTIONS_KEY, [])
    if not isinstance(connections, list):
        msg = "websocket: subscription registry is malformed"
        raise PermissionsRequired(msg)
    return connections


def _target(hass: HomeAssistant, msg: dict[str, Any]) -> LernTauschCoordinator:
    """
    Return the coordinator of the entry a message targets.

    The message's ``config_entry_id`` names the entry; with a single entry set
    up that one is the implicit target. Several entries and no target is an
    error that **names the entries** the caller may choose from.
    """
    _entry_id, coordinator = resolve_entry(hass, _call_data(msg), source="websocket")
    return coordinator


def _viewer(
    hass: HomeAssistant,
    connection: Any,
    coordinator: LernTauschCoordinator,
) -> Viewer:
    """Resolve the rights viewer behind ``connection`` against the target entry."""
    return viewer_for_connection(connection, coordinator.state, approver_ids(hass))


async def _broadcast(hass: HomeAssistant, before: State, after: State) -> None:
    """Push the lifecycle events of a transition to every subscribed connection."""
    events = transition_events(before, after)
    if not events:
        return
    for connection, viewer in _registry(hass):
        for event in visible_events(viewer, events):
            connection.send_message(event)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SUBSCRIBE_STATE,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
async def _handle_subscribe_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Subscribe ``connection`` and emit the current lifecycle events."""
    coordinator = _target(hass, msg)
    viewer = _viewer(hass, connection, coordinator)
    require_role(CMD_SUBSCRIBE_STATE, viewer)
    events = visible_events(
        viewer,
        transition_events(State(), coordinator.state),
    )
    for event in events:
        connection.send_message(event)
    _registry(hass).append((connection, viewer))
    return {"ack": "subscribed", "events": events}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_OFFER_CHALLENGE,
        probatio.Required("child_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
async def _handle_offer_challenge(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Offer a fresh challenge to a child (parent role only); persist it."""
    coordinator = _target(hass, msg)
    viewer = _viewer(hass, connection, coordinator)
    require_role(CMD_OFFER_CHALLENGE, viewer)
    call_data = schema_offer_challenge(_call_data(msg, child_id=msg["child_id"]))
    before = coordinator.state
    challenge_id = await svc_offer_challenge(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"challenge_id": challenge_id}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SUBMIT_ANSWER,
        probatio.Required("challenge_id"): str,
        probatio.Required("answer"): object,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
async def _handle_submit_answer(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Grade an answer on the viewer's own open challenge and persist it."""
    coordinator = _target(hass, msg)
    viewer = _viewer(hass, connection, coordinator)
    require_role(CMD_SUBMIT_ANSWER, viewer)
    call_data = schema_submit_answer(
        _call_data(msg, challenge_id=msg["challenge_id"], answer=msg["answer"]),
    )
    require_challenge_owner(coordinator.state, str(call_data["challenge_id"]), viewer)
    before = coordinator.state
    await svc_submit_answer(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"ack": "submitted", "challenge_id": str(call_data["challenge_id"])}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GET_STATE,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
async def _handle_get_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """
    Return the rights-filtered state document for the viewer.

    A **parent** also learns **who** holds the parent role (AP36): the
    accounts the entry names as approvers and the account that is asking. The
    list is no secret -- it is the entry's own setting -- but a child has no
    use for it, so the child document stays as it is.
    """
    coordinator = _target(hass, msg)
    viewer = _viewer(hass, connection, coordinator)
    require_role(CMD_GET_STATE, viewer)
    payload = filter_payload(
        viewer,
        coordinator.state,
        coordinator.clock(),
        coordinator.repair_issues,
    )
    if is_parent(viewer):
        payload["approvers"] = {
            "viewer": viewer.user_id,
            "ids": list(approver_ids(hass)),
        }
    return payload


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SET_CHILD_GRADE,
        probatio.Required("child_id"): str,
        probatio.Required("grade"): int,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
async def _handle_set_child_grade(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Set one child's grade (parent role only) and persist it."""
    coordinator = _target(hass, msg)
    viewer = _viewer(hass, connection, coordinator)
    require_role(CMD_SET_CHILD_GRADE, viewer)
    call_data = schema_set_child_grade(
        _call_data(msg, child_id=msg["child_id"], grade=msg["grade"]),
    )
    before = coordinator.state
    grade = await svc_set_child_grade(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"child_id": str(call_data["child_id"]), "grade": grade}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_RESET_LOCKOUT,
        probatio.Required("child_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
async def _handle_reset_lockout(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Clear one child's lockout penalty (parent role only) and persist it."""
    coordinator = _target(hass, msg)
    viewer = _viewer(hass, connection, coordinator)
    require_role(CMD_RESET_LOCKOUT, viewer)
    call_data = schema_reset_lockout(_call_data(msg, child_id=msg["child_id"]))
    before = coordinator.state
    previous = await svc_reset_lockout(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"child_id": str(call_data["child_id"]), "locked_until": previous}


def register_commands(hass: HomeAssistant) -> None:
    """Register every LernTausch websocket command on ``hass``."""
    for command in (
        _handle_subscribe_state,
        _handle_offer_challenge,
        _handle_submit_answer,
        _handle_get_state,
        _handle_set_child_grade,
        _handle_reset_lockout,
    ):
        websocket_api.async_register_command(hass, command)

"""
Home Assistant WebSocket API surface for LernTausch (AP11, rights AP13).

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
  :mod:`ws_payload_filter`).
* ``lerntausch/set_child_grade`` and ``lerntausch/reset_lockout`` -- parent-role
  adjustments.

Rights come from the authenticated user **on the connection** (core's
``ActiveConnection.user``, a ``User`` record with ``id``/``name``/``is_admin``/
``is_owner``) -- never from a field inside ``msg``, which a real frontend cannot
populate anyway. :func:`ws_payload_filter.viewer_for_connection` resolves that
record (plus the optional ``Child.ha_user_id`` link) to a viewer; a missing,
inactive or unknown user raises :exc:`~.ws_payload_filter.PermissionsRequired`
(a core ``Unauthorized``). See
``docs/ws_api.md`` for the full wire protocol.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components import websocket_api

from .const import DOMAIN
from .logic import State
from .services import (
    _resolve_coordinator,
    schema_offer_challenge,
    schema_reset_lockout,
    schema_set_child_grade,
    schema_submit_answer,
    svc_offer_challenge,
    svc_reset_lockout,
    svc_set_child_grade,
    svc_submit_answer,
)
from .ws_payload_filter import (
    PermissionsRequired,
    Viewer,
    filter_payload,
    require_challenge_owner,
    require_role,
    transition_events,
    viewer_for_connection,
    visible_events,
)

if TYPE_CHECKING:
    from typing import Any

    from homeassistant import HomeAssistant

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

WS_REGISTRY_KEY = f"{DOMAIN}.ws"
WS_CONNECTIONS_KEY = "connections"
WS_APPROVERS_KEY = "approvers"


def _call_data(msg: dict[str, Any]) -> dict[str, Any]:
    """
    Strip the routing key (``type``) to build raw service data.

    The message carries no user/rights field at all: the authenticated user is
    on the connection. Any other stray key is ignored downstream, because every
    ``schema_*`` validator rebuilds a fresh mapping from its known fields.
    """
    return {key: value for key, value in msg.items() if key != "type"}


def _registry(hass: HomeAssistant) -> list[tuple[Any, Viewer]]:
    """Return the per-hass list of subscribed ``(connection, viewer)`` pairs."""
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    connections = bucket.setdefault(WS_CONNECTIONS_KEY, [])
    if not isinstance(connections, list):
        msg = "websocket: subscription registry is malformed"
        raise PermissionsRequired(msg)
    return connections


def _approvers(hass: HomeAssistant) -> tuple[str, ...]:
    """Return the explicitly approved (parent-role) user ids recorded on ``hass``."""
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    recorded = bucket.get(WS_APPROVERS_KEY, ())
    if not isinstance(recorded, tuple):
        msg = "websocket: approver registry is malformed"
        raise PermissionsRequired(msg)
    return recorded


def set_approvers(hass: HomeAssistant, user_ids: tuple[str, ...]) -> None:
    """
    Record the explicit parent/approver Home Assistant user ids for this run.

    ``ws_payload_filter`` grants the parent role to those ids as well as to every
    ``user.is_admin``. The config surface that stores such links (entry options in
    AP14, child subentries in AP15) writes through this hook; reading it back
    defaults to the empty tuple, i.e. admins only.
    """
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    bucket[WS_APPROVERS_KEY] = tuple(user_id for user_id in user_ids if user_id.strip())


def _viewer(hass: HomeAssistant, connection: Any) -> Viewer:
    """Resolve the rights viewer behind ``connection`` (core ``ActiveConnection.user``)."""
    coordinator = _resolve_coordinator(hass, {})
    return viewer_for_connection(connection, coordinator.state, _approvers(hass))


async def _broadcast(hass: HomeAssistant, before: State, after: State) -> None:
    """Push the lifecycle events of a transition to every subscribed connection."""
    events = transition_events(before, after)
    if not events:
        return
    for connection, viewer in _registry(hass):
        for event in visible_events(viewer, events):
            connection.send_message(event)


@websocket_api.websocket_command({"type": CMD_SUBSCRIBE_STATE})
@websocket_api.async_response
async def _handle_subscribe_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Subscribe ``connection`` and emit the current lifecycle events."""
    viewer = _viewer(hass, connection)
    coordinator = _resolve_coordinator(hass, _call_data(msg))
    events = visible_events(
        viewer,
        transition_events(State(), coordinator.state),
    )
    for event in events:
        connection.send_message(event)
    _registry(hass).append((connection, viewer))
    return {"ack": "subscribed", "events": events}


@websocket_api.websocket_command({"type": CMD_OFFER_CHALLENGE, "child_id": str})
@websocket_api.async_response
async def _handle_offer_challenge(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Offer a fresh challenge to a child (parent role only); persist it."""
    viewer = _viewer(hass, connection)
    require_role(CMD_OFFER_CHALLENGE, viewer)
    call_data = schema_offer_challenge(_call_data(msg))
    coordinator = _resolve_coordinator(hass, call_data)
    before = coordinator.state
    challenge_id = await svc_offer_challenge(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"challenge_id": challenge_id}


@websocket_api.websocket_command({"type": CMD_SUBMIT_ANSWER, "challenge_id": str, "answer": object})
@websocket_api.async_response
async def _handle_submit_answer(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Grade an answer on the viewer's own open challenge and persist it."""
    viewer = _viewer(hass, connection)
    call_data = schema_submit_answer(_call_data(msg))
    coordinator = _resolve_coordinator(hass, call_data)
    require_challenge_owner(coordinator.state, str(call_data["challenge_id"]), viewer)
    before = coordinator.state
    await svc_submit_answer(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"ack": "submitted", "challenge_id": str(call_data["challenge_id"])}


@websocket_api.websocket_command({"type": CMD_GET_STATE})
@websocket_api.async_response
async def _handle_get_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Return the rights-filtered state document for the viewer."""
    viewer = _viewer(hass, connection)
    coordinator = _resolve_coordinator(hass, _call_data(msg))
    return filter_payload(viewer, coordinator.state)


@websocket_api.websocket_command({"type": CMD_SET_CHILD_GRADE, "child_id": str, "grade": int})
@websocket_api.async_response
async def _handle_set_child_grade(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Set one child's grade (parent role only) and persist it."""
    viewer = _viewer(hass, connection)
    require_role(CMD_SET_CHILD_GRADE, viewer)
    call_data = schema_set_child_grade(_call_data(msg))
    coordinator = _resolve_coordinator(hass, call_data)
    before = coordinator.state
    grade = await svc_set_child_grade(hass, call_data)
    await _broadcast(hass, before, coordinator.state)
    return {"child_id": str(call_data["child_id"]), "grade": grade}


@websocket_api.websocket_command({"type": CMD_RESET_LOCKOUT, "child_id": str})
@websocket_api.async_response
async def _handle_reset_lockout(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Clear one child's lockout penalty (parent role only) and persist it."""
    viewer = _viewer(hass, connection)
    require_role(CMD_RESET_LOCKOUT, viewer)
    call_data = schema_reset_lockout(_call_data(msg))
    coordinator = _resolve_coordinator(hass, call_data)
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

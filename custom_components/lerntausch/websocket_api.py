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
  names as approvers and the account that is asking; a child gets their
  own status and their own open challenges -- with the options of a
  multiple-choice task, but never the key that names the right one
  (AP35/F14).
* ``lerntausch/set_child_grade``/``reset_lockout`` -- parent-role adjustments.

**The wire protocol is core's, not ours.** Core validates every message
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
children (AP32). Every handler then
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
from .websocket_answers import (
    CMD_APPROVE_ANSWER,
    CMD_DENY_ANSWER,
    handle_approve_answer,
    handle_deny_answer,
)
from .ws_commands import broadcast, sends_result, target
from .ws_commands import call_data as message_data
from .ws_commands import viewer as target_viewer
from .ws_config import CMD_GET_CONFIG, handle_get_config
from .ws_exercises import EXERCISE_COMMANDS, EXERCISE_HANDLERS
from .ws_payload_filter import (
    filter_payload,
    is_parent,
    require_challenge_owner,
    require_role,
    transition_events,
    visible_events,
)
from .ws_registry import (
    WS_APPROVERS_KEY,
    WS_CONNECTIONS_KEY,
    WS_REGISTRY_KEY,
    approver_ids,
    set_approvers,
)
from .ws_rewards import (
    CMD_DELETE_REWARD,
    CMD_SAVE_CHOREOPS_CHILD,
    CMD_SAVE_REWARD,
    handle_delete_reward,
    handle_save_choreops_child,
    handle_save_reward,
)
from .ws_subscriptions import register_subscription
from .ws_task_sets import (
    CMD_DELETE_TASK_SET,
    CMD_DELETE_TASKS,
    CMD_SAVE_CHILD_PLAN,
    CMD_SAVE_TASK_SET,
    handle_delete_task_set,
    handle_delete_tasks,
    handle_save_child_plan,
    handle_save_task_set,
)
from .ws_tasks import (
    CMD_EXPORT_TASKS,
    CMD_GENERATE_TASKS,
    CMD_IMPORT_TASKS,
    CMD_SET_TASK_IMAGE,
    handle_export_tasks,
    handle_generate_tasks,
    handle_import_tasks,
    handle_set_task_image,
)

if TYPE_CHECKING:
    from typing import Any

    from homeassistant import HomeAssistant

__all__ = [
    "CMD_APPROVE_ANSWER",
    "CMD_DELETE_TASKS",
    "CMD_DELETE_TASK_SET",
    "CMD_DENY_ANSWER",
    "CMD_EXPORT_TASKS",
    "CMD_GET_CONFIG",
    "CMD_GENERATE_TASKS",
    "CMD_GET_STATE",
    "CMD_IMPORT_TASKS",
    "CMD_OFFER_CHALLENGE",
    "CMD_RESET_LOCKOUT",
    "CMD_SAVE_CHILD_PLAN",
    "CMD_SAVE_TASK_SET",
    "CMD_SAVE_REWARD",
    "CMD_DELETE_REWARD",
    "CMD_SAVE_CHOREOPS_CHILD",
    "CMD_SET_CHILD_GRADE",
    "CMD_SET_TASK_IMAGE",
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
    # The parent's decision about a waiting answer.
    CMD_APPROVE_ANSWER,
    CMD_DENY_ANSWER,
    # The configuration document the config panel reads.
    CMD_GET_CONFIG,
    # The task exchange of the config panel.
    CMD_EXPORT_TASKS,
    CMD_IMPORT_TASKS,
    # The pictures and the generator of the task page.
    CMD_SET_TASK_IMAGE,
    CMD_GENERATE_TASKS,
    CMD_DELETE_TASKS,
    CMD_SAVE_TASK_SET,
    CMD_DELETE_TASK_SET,
    CMD_SAVE_CHILD_PLAN,
    # The rewards page of the config panel.
    CMD_SAVE_REWARD,
    CMD_DELETE_REWARD,
    CMD_SAVE_CHOREOPS_CHILD,
    # The exercises page of the config panel (v0.17.0).
    *EXERCISE_COMMANDS,
)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SUBSCRIBE_STATE,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def _handle_subscribe_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Subscribe ``connection`` and emit the current lifecycle events."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_SUBSCRIBE_STATE, viewer)
    events = visible_events(
        viewer,
        transition_events(State(), coordinator.state),
    )
    for event in events:
        connection.send_message(event)
    # A connection that subscribes again (the card does after every dashboard
    # reload) must not be registered twice.
    register_subscription(hass, connection, viewer)
    return {"ack": "subscribed", "events": events}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_OFFER_CHALLENGE,
        probatio.Required("child_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def _handle_offer_challenge(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Offer a fresh challenge to a child (parent role only); persist it."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_OFFER_CHALLENGE, viewer)
    call_data = schema_offer_challenge(message_data(msg, child_id=msg["child_id"]))
    before = coordinator.state
    challenge_id = await svc_offer_challenge(hass, call_data)
    await broadcast(hass, before, coordinator.state)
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
@sends_result
async def _handle_submit_answer(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Grade an answer on the viewer's own open challenge and persist it."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_SUBMIT_ANSWER, viewer)
    call_data = schema_submit_answer(
        message_data(msg, challenge_id=msg["challenge_id"], answer=msg["answer"]),
    )
    require_challenge_owner(coordinator.state, str(call_data["challenge_id"]), viewer)
    before = coordinator.state
    await svc_submit_answer(hass, call_data)
    await broadcast(hass, before, coordinator.state)
    return {"ack": "submitted", "challenge_id": str(call_data["challenge_id"])}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GET_STATE,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def _handle_get_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """
    Return the rights-filtered state document for the viewer.

    A **parent** also learns **who** holds the parent role: the
    accounts the entry names as approvers and the account that is asking. The
    list is no secret -- it is the entry's own setting -- but a child has no
    use for it, so the child document stays as it is.
    """
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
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
@sends_result
async def _handle_set_child_grade(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Set one child's grade (parent role only) and persist it."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_SET_CHILD_GRADE, viewer)
    call_data = schema_set_child_grade(
        message_data(msg, child_id=msg["child_id"], grade=msg["grade"]),
    )
    before = coordinator.state
    grade = await svc_set_child_grade(hass, call_data)
    await broadcast(hass, before, coordinator.state)
    return {"child_id": str(call_data["child_id"]), "grade": grade}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_RESET_LOCKOUT,
        probatio.Required("child_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def _handle_reset_lockout(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Clear one child's lockout penalty (parent role only) and persist it."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_RESET_LOCKOUT, viewer)
    call_data = schema_reset_lockout(message_data(msg, child_id=msg["child_id"]))
    before = coordinator.state
    previous = await svc_reset_lockout(hass, call_data)
    await broadcast(hass, before, coordinator.state)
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
        handle_approve_answer,
        handle_deny_answer,
        handle_get_config,
        handle_export_tasks,
        handle_import_tasks,
        handle_set_task_image,
        handle_generate_tasks,
        handle_delete_tasks,
        handle_save_task_set,
        handle_delete_task_set,
        handle_save_child_plan,
        handle_save_reward,
        handle_delete_reward,
        handle_save_choreops_child,
        *EXERCISE_HANDLERS,
    ):
        websocket_api.async_register_command(hass, command)

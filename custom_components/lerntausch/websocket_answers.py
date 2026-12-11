"""
The WebSocket commands of the parent's approval (**AP59**, **Q18** of §13).

``lerntausch/approve_answer`` and ``lerntausch/deny_answer`` are the card's way
to decide about an answer that waits in ``awaiting_approval``; they reuse the
service handlers of :mod:`custom_components.lerntausch.services_answers`, so no
state transition is duplicated here. They live in their own module because
``websocket_api.py`` is at the repository's 400-line budget (AP59 split); the
registration there imports the two handlers and adds their names to
:data:`custom_components.lerntausch.websocket_api.COMMANDS`.

The wire protocol is core's: ``challenge_id`` is required, ``config_entry_id``
is optional, and neither ``now`` nor ``seed`` exists -- the clock is the
coordinator's. Only a **parent** may call them: a child's connection can call
the three commands of :data:`custom_components.lerntausch.ws_payload_filter.CHILD_COMMANDS`
and nothing else, so an approval stays the parent's word.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .services_answers import svc_approve_answer, svc_deny_answer
from .services_rights import CALLER_USER_ID_KEY
from .services_schemas import schema_approve_answer, schema_deny_answer
from .ws_commands import broadcast, call_data, sends_result, target, viewer
from .ws_payload_filter import require_role

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "CMD_APPROVE_ANSWER",
    "CMD_DENY_ANSWER",
    "handle_approve_answer",
    "handle_deny_answer",
]

CMD_APPROVE_ANSWER = "lerntausch/approve_answer"
CMD_DENY_ANSWER = "lerntausch/deny_answer"


def _account(connection: Any) -> str | None:
    """Return the account behind a websocket connection, if there is one."""
    user = getattr(connection, "user", None)
    user_id = getattr(user, "id", None)
    if isinstance(user_id, str) and user_id:
        return user_id
    return None


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_APPROVE_ANSWER,
        probatio.Required("challenge_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_approve_answer(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Grant the waiting answer of ``challenge_id`` (parent role only) and persist it."""
    coordinator = target(hass, msg)
    recipient = viewer(hass, connection, coordinator)
    require_role(CMD_APPROVE_ANSWER, recipient)
    data = schema_approve_answer(
        call_data(msg, challenge_id=msg["challenge_id"]),
    )
    # **AP76**: the account of the connection travels with the decision -- it
    # becomes the context of the ChoreOps call.
    data[CALLER_USER_ID_KEY] = _account(connection)
    before = coordinator.state
    approval = await svc_approve_answer(hass, data)
    await broadcast(hass, before, coordinator.state)
    return {
        "ack": "approved",
        "challenge_id": str(data["challenge_id"]),
        "approval": approval,
    }


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_DENY_ANSWER,
        probatio.Required("challenge_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_deny_answer(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Refuse the waiting answer of ``challenge_id`` (parent role only) and persist it."""
    coordinator = target(hass, msg)
    recipient = viewer(hass, connection, coordinator)
    require_role(CMD_DENY_ANSWER, recipient)
    data = schema_deny_answer(
        call_data(msg, challenge_id=msg["challenge_id"]),
    )
    # **AP76**: the account of the connection travels with the decision -- it
    # becomes the context of the ChoreOps call.
    data[CALLER_USER_ID_KEY] = _account(connection)
    before = coordinator.state
    approval = await svc_deny_answer(hass, data)
    await broadcast(hass, before, coordinator.state)
    return {
        "ack": "denied",
        "challenge_id": str(data["challenge_id"]),
        "approval": approval,
    }

"""
The child's "Give me a tip" command.

A task may carry a ``tip``: a small nudge toward the solution. It does not
travel with the open challenge -- the card only learns ``has_tip`` -- and the
child fetches it with ``lerntausch/get_tip`` when they ask for it. A child may
ask for the tip of their own open challenge only (a parent for any), the same
rule as for an answer.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .ws_commands import sends_result, target, viewer
from .ws_payload_filter import PermissionsRequired, require_challenge_owner, require_role

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = ["CMD_GET_TIP", "TIP_COMMANDS", "TIP_HANDLERS", "handle_get_tip"]

CMD_GET_TIP = "lerntausch/get_tip"


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GET_TIP,
        probatio.Required("challenge_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_get_tip(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Return the tip of an open challenge (own challenge for a child)."""
    coordinator = target(hass, msg)
    recipient = viewer(hass, connection, coordinator)
    require_role(CMD_GET_TIP, recipient)
    challenge_id = msg["challenge_id"]
    state = coordinator.state
    require_challenge_owner(state, challenge_id, recipient)
    challenge = next((one for one in state.challenges if one.challenge_id == challenge_id), None)
    if challenge is None:
        msg_text = f"websocket: challenge {challenge_id!r} is not open"
        raise PermissionsRequired(msg_text)
    tip = challenge.task.payload.get("tip")
    return {"challenge_id": challenge_id, "tip": tip if isinstance(tip, str) else ""}


TIP_COMMANDS = (CMD_GET_TIP,)
TIP_HANDLERS = (handle_get_tip,)

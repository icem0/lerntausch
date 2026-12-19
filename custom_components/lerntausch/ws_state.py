"""
The **state command** of the WebSocket API.

``lerntausch/get_state`` hands the rights-filtered state document to the
caller: a parent gets the whole state (plus the repair notes of the entry), a
child gets their own status and their own open challenges -- with the options
of a multiple-choice task, but never the key that names the right one
(AP35/F14).

The command lives in a module of its own because it is the one that reads the
**whole** state: the cards of the dashboard read ``lerntausch/get_dashboard``
instead (AP88), and this command stays for the automations and the exports
that want the state itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .ws_commands import sends_result, target
from .ws_commands import viewer as target_viewer
from .ws_payload_filter import filter_payload, require_role

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = ["CMD_GET_STATE", "handle_get_state"]

CMD_GET_STATE = "lerntausch/get_state"


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GET_STATE,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_get_state(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Return the rights-filtered state document for the viewer."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_GET_STATE, viewer)
    now = coordinator.clock()
    await coordinator.async_auto_offer(now)
    return filter_payload(
        viewer,
        coordinator.state,
        now,
        coordinator.repair_issues,
    )

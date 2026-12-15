"""
The **state command** of the WebSocket API.

``lerntausch/get_state`` hands the rights-filtered state document to the
caller: a parent gets the whole state (plus the repair notes of the entry)
and the accounts that hold the parent role, a child gets their own status and
their own open challenges -- with the options of a multiple-choice task, but
never the key that names the right one (AP35/F14).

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
from .ws_payload_filter import filter_payload, is_parent, require_role
from .ws_registry import approver_ids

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

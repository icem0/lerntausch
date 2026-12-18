"""
The WebSocket command of the panel's reset page (v0.23.0).

``lerntausch/reset_values`` takes the grade of one subject or all values of one
child away. It is **parent-only**; the work is in
:mod:`custom_components.lerntausch.reset_admin`. Restarting one exercise run is
``lerntausch/reset_exercise_run`` (:mod:`.ws_exercises`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .reset_admin import RESET_SCOPES, reset_values
from .ws_commands import sends_result
from .ws_task_sets import parent_entry

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = ["RESET_COMMANDS", "RESET_HANDLERS", "CMD_RESET_VALUES", "handle_reset_values"]

CMD_RESET_VALUES = "lerntausch/reset_values"


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_RESET_VALUES,
        probatio.Required("scope"): probatio.In(RESET_SCOPES),
        probatio.Required("child_id"): str,
        probatio.Optional("subject"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_reset_values(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Reset one subject's grade or all values of one child."""
    entry, coordinator = parent_entry(hass, connection, CMD_RESET_VALUES, msg)
    return await reset_values(
        entry, coordinator, msg["scope"], msg["child_id"], msg.get("subject", "")
    )


RESET_COMMANDS = (CMD_RESET_VALUES,)
RESET_HANDLERS = (handle_reset_values,)

"""
The WebSocket commands of the panel's assignments page (v0.20.0).

``lerntausch/save_assignment`` creates or changes an assignment and
``lerntausch/delete_assignment`` deletes one. Both are **parent-only**; the
work is in :mod:`custom_components.lerntausch.assignment_admin`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .assignment_admin import (
    ASSIGNMENT_FIELDS,
    delete_assignment,
    save_assignment,
)
from .ws_commands import sends_result
from .ws_task_sets import parent_entry

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "ASSIGNMENT_COMMANDS",
    "ASSIGNMENT_HANDLERS",
    "CMD_DELETE_ASSIGNMENT",
    "CMD_SAVE_ASSIGNMENT",
    "handle_delete_assignment",
    "handle_save_assignment",
]

CMD_SAVE_ASSIGNMENT = "lerntausch/save_assignment"
CMD_DELETE_ASSIGNMENT = "lerntausch/delete_assignment"

_FORM: dict[object, object] = {
    probatio.Optional("exercise_id"): str,
    probatio.Optional("child_id"): str,
    probatio.Optional("reward"): str,
    probatio.Optional("pass_grade"): int,
    probatio.Optional("start_date"): str,
    probatio.Optional("end_date"): str,
    probatio.Optional("enabled"): bool,
    probatio.Optional("config_entry_id"): str,
}


def _fields(msg: dict[str, Any]) -> dict[str, Any]:
    return {key: msg[key] for key in ("assignment_id", *ASSIGNMENT_FIELDS) if key in msg}


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_ASSIGNMENT,
        probatio.Optional("assignment_id"): str,
        **_FORM,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_assignment(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Create an assignment or change one."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_ASSIGNMENT, msg)
    return await save_assignment(hass, entry, coordinator, _fields(msg))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_DELETE_ASSIGNMENT,
        probatio.Required("assignment_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_delete_assignment(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Delete one assignment."""
    entry, coordinator = parent_entry(hass, connection, CMD_DELETE_ASSIGNMENT, msg)
    return await delete_assignment(hass, entry, coordinator, msg["assignment_id"])


ASSIGNMENT_COMMANDS = (CMD_SAVE_ASSIGNMENT, CMD_DELETE_ASSIGNMENT)
ASSIGNMENT_HANDLERS = (handle_save_assignment, handle_delete_assignment)

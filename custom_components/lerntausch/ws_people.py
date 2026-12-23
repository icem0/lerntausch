"""
The WebSocket commands of the panel's children and parents pages (v1.4.0).

``lerntausch/save_child`` and ``lerntausch/save_parent`` add a child or a
parent, or change one; the work is in
:mod:`custom_components.lerntausch.people_admin`.

Both are **admin-only**, not just parent-only: they decide which account holds
the parent role, and core's subentry flows -- the other way to write the same
data -- are open to admins only as well.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .people_admin import CHILD_FIELDS, PARENT_FIELDS, save_child, save_parent
from .ws_commands import sends_result
from .ws_payload_filter import PermissionsRequired
from .ws_task_sets import parent_entry

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "CMD_SAVE_CHILD",
    "CMD_SAVE_PARENT",
    "PEOPLE_COMMANDS",
    "PEOPLE_HANDLERS",
    "handle_save_child",
    "handle_save_parent",
    "is_admin",
]

CMD_SAVE_CHILD = "lerntausch/save_child"
CMD_SAVE_PARENT = "lerntausch/save_parent"


def is_admin(connection: Any) -> bool:
    """Report whether the connection belongs to an admin account."""
    return bool(getattr(getattr(connection, "user", None), "is_admin", False))


def _require_admin(connection: Any, command: str) -> None:
    if not is_admin(connection):
        msg = f"websocket: {command} requires an admin account"
        raise PermissionsRequired(msg)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_CHILD,
        probatio.Optional("child_id"): str,
        probatio.Required("ha_user_id"): str,
        probatio.Optional("grade"): probatio.Any(int, None),
        probatio.Optional("birth_year"): probatio.Any(int, None),
        probatio.Optional("school_type"): probatio.Any(str, None),
        probatio.Optional("notify_service"): probatio.Any(str, None),
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_child(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Add a child or change one."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_CHILD, msg)
    _require_admin(connection, CMD_SAVE_CHILD)
    fields = {key: msg[key] for key in CHILD_FIELDS if key in msg}
    return await save_child(hass, entry, coordinator, fields, msg.get("child_id", ""))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_PARENT,
        probatio.Optional("parent_id"): str,
        probatio.Required("ha_user_id"): str,
        probatio.Optional("notify_service"): probatio.Any(str, None),
        probatio.Optional("own_view"): bool,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_parent(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Add a parent or change one."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_PARENT, msg)
    _require_admin(connection, CMD_SAVE_PARENT)
    fields = {key: msg[key] for key in PARENT_FIELDS if key in msg}
    return await save_parent(hass, entry, coordinator, fields, msg.get("parent_id", ""))


PEOPLE_COMMANDS = (CMD_SAVE_CHILD, CMD_SAVE_PARENT)
PEOPLE_HANDLERS = (handle_save_child, handle_save_parent)

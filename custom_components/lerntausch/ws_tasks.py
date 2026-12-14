"""
The WebSocket commands behind the task exchange of the config panel (AP81).

``lerntausch/export_tasks`` and ``lerntausch/import_tasks`` are the panel's way
to the two actions ``lerntausch_export_tasks``/``lerntausch_import_tasks``: the
same validation (``services_tasks``), the same merge-and-rollback writer
(``task_transfer``), the same answer. Both are **parent-only**; the right is
checked here against the targeted entry, not in the frontend.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .services_target import resolve_entry
from .services_tasks import (
    schema_export_tasks,
    schema_import_tasks,
    svc_export_tasks,
    svc_import_tasks,
)
from .ws_commands import call_data as message_data
from .ws_commands import sends_result
from .ws_commands import viewer as target_viewer
from .ws_payload_filter import require_role

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

__all__ = ["CMD_EXPORT_TASKS", "CMD_IMPORT_TASKS", "handle_export_tasks", "handle_import_tasks"]

CMD_EXPORT_TASKS = "lerntausch/export_tasks"
CMD_IMPORT_TASKS = "lerntausch/import_tasks"


def _require_parent(
    hass: HomeAssistant, connection: Any, command: str, data: dict[str, Any]
) -> None:
    """Refuse everybody who is not a parent of the targeted entry."""
    _entry_id, coordinator = resolve_entry(hass, data, source="websocket")
    require_role(command, target_viewer(hass, connection, coordinator))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_EXPORT_TASKS,
        probatio.Optional("format"): str,
        probatio.Optional("deck"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_export_tasks(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Answer with the entry's tasks as a ``lerntausch.tasks`` document."""
    data = message_data(msg, **{key: msg[key] for key in ("format", "deck") if key in msg})
    _require_parent(hass, connection, CMD_EXPORT_TASKS, data)
    return await svc_export_tasks(hass, schema_export_tasks(data))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_IMPORT_TASKS,
        probatio.Required("document"): str,
        probatio.Optional("format"): str,
        probatio.Optional("dry_run"): bool,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_import_tasks(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Check (``dry_run``) or write the tasks of a document into the entry."""
    fields = {key: msg[key] for key in ("document", "format", "dry_run") if key in msg}
    data = message_data(msg, **fields)
    _require_parent(hass, connection, CMD_IMPORT_TASKS, data)
    return await svc_import_tasks(hass, schema_import_tasks(data))

"""
The WebSocket commands behind the task page of the config panel.

``lerntausch/set_task_image`` stores the picture of one task and
``lerntausch/generate_tasks`` asks an AI Task entity for a preview of new
tasks (:mod:`.ai_generation`); both are parent-only, like the exchange.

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
from homeassistant.exceptions import ServiceValidationError

from .ai_generation import async_generate_tasks
from .logic.task_exchange import NOTE_TYPES
from .logic.task_generation import GenerationRequest
from .services_target import resolve_entry
from .services_tasks import (
    schema_export_tasks,
    schema_import_tasks,
    svc_export_tasks,
    svc_import_tasks,
    svc_set_task_image,
)
from .ws_commands import call_data as message_data
from .ws_commands import sends_result
from .ws_commands import viewer as target_viewer
from .ws_payload_filter import require_role

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

__all__ = [
    "CMD_EXPORT_TASKS",
    "CMD_GENERATE_TASKS",
    "CMD_IMPORT_TASKS",
    "CMD_SET_TASK_IMAGE",
    "handle_export_tasks",
    "handle_generate_tasks",
    "handle_import_tasks",
    "handle_set_task_image",
]

CMD_EXPORT_TASKS = "lerntausch/export_tasks"
CMD_IMPORT_TASKS = "lerntausch/import_tasks"
CMD_SET_TASK_IMAGE = "lerntausch/set_task_image"
CMD_GENERATE_TASKS = "lerntausch/generate_tasks"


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
        probatio.Optional("set_id"): str,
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
    fields = {key: msg[key] for key in ("format", "deck", "set_id") if key in msg}
    data = message_data(msg, **fields)
    _require_parent(hass, connection, CMD_EXPORT_TASKS, data)
    return await svc_export_tasks(hass, schema_export_tasks(data))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_IMPORT_TASKS,
        probatio.Required("document"): str,
        probatio.Optional("format"): str,
        probatio.Optional("dry_run"): bool,
        probatio.Optional("set_id"): str,
        probatio.Optional("set_name"): str,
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
    keys = ("document", "format", "dry_run", "set_id", "set_name")
    fields = {key: msg[key] for key in keys if key in msg}
    data = message_data(msg, **fields)
    _require_parent(hass, connection, CMD_IMPORT_TASKS, data)
    return await svc_import_tasks(hass, schema_import_tasks(data))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SET_TASK_IMAGE,
        probatio.Required("task_id"): str,
        probatio.Required("image"): probatio.Any(str, None),
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_set_task_image(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Store the picture of a task (a ``data:`` URL), or remove it with ``None``."""
    data = message_data(msg, task_id=msg["task_id"], image=msg["image"])
    _require_parent(hass, connection, CMD_SET_TASK_IMAGE, data)
    return await svc_set_task_image(hass, data)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GENERATE_TASKS,
        probatio.Required("subject"): str,
        probatio.Required("grade"): int,
        probatio.Optional("count"): int,
        probatio.Optional("language"): str,
        probatio.Optional("prompt"): str,
        probatio.Optional("kinds"): [str],
        probatio.Optional("entity_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_generate_tasks(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Ask an AI Task entity for tasks and answer with the checked preview."""
    data = message_data(msg)
    _require_parent(hass, connection, CMD_GENERATE_TASKS, data)
    entry_id, _coordinator = resolve_entry(hass, data, source="websocket")
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        msg_text = f"ai: no entry {entry_id!r}"
        raise ServiceValidationError(msg_text)
    request = GenerationRequest(
        subject=msg["subject"],
        grade=msg["grade"],
        count=msg.get("count", 5),
        language=msg.get("language", "de"),
        prompt=msg.get("prompt", ""),
        kinds=tuple(msg.get("kinds") or NOTE_TYPES),
    )
    return await async_generate_tasks(hass, entry, request, msg.get("entity_id") or None)

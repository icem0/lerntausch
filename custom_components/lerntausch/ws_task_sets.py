"""
The WebSocket commands of the task management on the panel's task page.

``lerntausch/delete_tasks`` deletes tasks (one or many) together with every
reference to them, ``lerntausch/save_task_set`` creates or changes a task set
(its name, its switch, its children, its tasks) and
``lerntausch/delete_task_set`` deletes one, ``lerntausch/manage_tags`` renames,
merges or deletes tags (:mod:`.tag_admin`), ``lerntausch/save_child_plan`` hides
or shows tasks for one child and switches its calculations (v0.16.0). All are
**parent-only**:
the right is checked here against the targeted entry, not in the frontend.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api
from homeassistant.exceptions import ServiceValidationError

from .child_plan import save_child_plan
from .services_target import resolve_entry
from .tag_admin import manage_tags
from .task_admin import delete_task_set, delete_tasks, save_task_set
from .ws_commands import call_data as message_data
from .ws_commands import sends_result
from .ws_commands import viewer as target_viewer
from .ws_payload_filter import require_role

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = [
    "CMD_DELETE_TASKS",
    "CMD_DELETE_TASK_SET",
    "CMD_SAVE_CHILD_PLAN",
    "CMD_SAVE_TASK_SET",
    "CMD_MANAGE_TAGS",
    "handle_manage_tags",
    "handle_delete_task_set",
    "handle_save_child_plan",
    "parent_entry",
    "handle_delete_tasks",
    "handle_save_task_set",
]

CMD_DELETE_TASKS = "lerntausch/delete_tasks"
CMD_SAVE_TASK_SET = "lerntausch/save_task_set"
CMD_DELETE_TASK_SET = "lerntausch/delete_task_set"
CMD_SAVE_CHILD_PLAN = "lerntausch/save_child_plan"
CMD_MANAGE_TAGS = "lerntausch/manage_tags"

_SET_FIELDS = (
    "set_id", "name", "enabled", "all_children", "child_ids", "match_grade", "task_ids",
    "add_task_ids", "remove_task_ids",
)


def parent_entry(
    hass: HomeAssistant, connection: Any, command: str, msg: dict[str, Any]
) -> tuple[ConfigEntry, LernTauschCoordinator]:
    """Refuse everybody who is not a parent; return the entry and its coordinator."""
    entry_id, coordinator = resolve_entry(hass, message_data(msg), source="websocket")
    require_role(command, target_viewer(hass, connection, coordinator))
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        text = f"tasks: no entry {entry_id!r}"
        raise ServiceValidationError(text)
    return entry, coordinator


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_DELETE_TASKS,
        probatio.Required("task_ids"): [str],
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_delete_tasks(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Delete the named tasks and every reference to them."""
    entry, coordinator = parent_entry(hass, connection, CMD_DELETE_TASKS, msg)
    return await delete_tasks(hass, entry, coordinator, msg["task_ids"])


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_TASK_SET,
        probatio.Optional("set_id"): str,
        probatio.Optional("name"): str,
        probatio.Optional("enabled"): bool,
        probatio.Optional("all_children"): bool,
        probatio.Optional("child_ids"): [str],
        probatio.Optional("match_grade"): bool,
        probatio.Optional("task_ids"): [str],
        probatio.Optional("add_task_ids"): [str],
        probatio.Optional("remove_task_ids"): [str],
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_task_set(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Create a task set or change one."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_TASK_SET, msg)
    fields = {key: msg[key] for key in _SET_FIELDS if key in msg}
    return await save_task_set(hass, entry, coordinator, fields)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_DELETE_TASK_SET,
        probatio.Required("set_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_delete_task_set(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Delete a task set; its tasks stay."""
    entry, coordinator = parent_entry(hass, connection, CMD_DELETE_TASK_SET, msg)
    return await delete_task_set(hass, entry, coordinator, msg["set_id"])


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_CHILD_PLAN,
        probatio.Required("child_id"): str,
        probatio.Optional("hide_task_ids"): [str],
        probatio.Optional("show_task_ids"): [str],
        probatio.Optional("generate_math"): bool,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_child_plan(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Hide or show tasks for one child; switch its calculations."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_CHILD_PLAN, msg)
    return await save_child_plan(
        hass,
        entry,
        coordinator,
        msg["child_id"],
        msg.get("hide_task_ids") or (),
        msg.get("show_task_ids") or (),
        msg.get("generate_math"),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_MANAGE_TAGS,
        probatio.Required("action"): str,
        probatio.Required("tags"): [str],
        probatio.Optional("target"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_manage_tags(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Rename, merge or delete tags of the entry's tasks."""
    entry, coordinator = parent_entry(hass, connection, CMD_MANAGE_TAGS, msg)
    fields: dict[str, object] = {
        key: msg[key] for key in ("action", "tags", "target") if key in msg
    }
    return await manage_tags(hass, entry, coordinator, fields)

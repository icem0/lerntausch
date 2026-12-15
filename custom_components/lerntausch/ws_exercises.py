"""
The WebSocket commands of the panel's exercises page (v0.17.0).

``lerntausch/save_exercise`` creates or changes an exercise,
``lerntausch/delete_exercise`` deletes one, ``lerntausch/preview_exercise``
counts per child how many tasks it could draw, and
``lerntausch/reset_exercise_run`` takes a child's open or failed run away (a
new run may start at once). All are **parent-only**; the work is in
:mod:`custom_components.lerntausch.exercise_admin`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .exercise_admin import (
    EXERCISE_FIELDS,
    delete_exercise,
    preview_exercise,
    reset_runs,
    save_exercise,
)
from .ws_commands import sends_result
from .ws_task_sets import parent_entry

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "CMD_DELETE_EXERCISE",
    "EXERCISE_COMMANDS",
    "EXERCISE_HANDLERS",
    "CMD_PREVIEW_EXERCISE",
    "CMD_RESET_EXERCISE_RUN",
    "CMD_SAVE_EXERCISE",
    "handle_delete_exercise",
    "handle_preview_exercise",
    "handle_reset_exercise_run",
    "handle_save_exercise",
]

CMD_SAVE_EXERCISE = "lerntausch/save_exercise"
CMD_DELETE_EXERCISE = "lerntausch/delete_exercise"
CMD_PREVIEW_EXERCISE = "lerntausch/preview_exercise"
CMD_RESET_EXERCISE_RUN = "lerntausch/reset_exercise_run"

_INT = probatio.Any(None, int)
_FORM: dict[object, object] = {
    probatio.Optional("name"): str,
    probatio.Optional("enabled"): bool,
    probatio.Optional("source"): str,
    probatio.Optional("task_ids"): [str],
    probatio.Optional("filter_subject"): str,
    probatio.Optional("filter_grade"): _INT,
    probatio.Optional("filter_tags"): [str],
    probatio.Optional("filter_set_ids"): [str],
    probatio.Optional("filter_lang"): str,
    probatio.Optional("count"): int,
    probatio.Optional("required"): int,
    probatio.Optional("all_children"): bool,
    probatio.Optional("child_ids"): [str],
    probatio.Optional("reward"): str,
    probatio.Optional("repeat"): str,
    probatio.Optional("retry_minutes"): int,
    probatio.Optional("require_approval"): bool,
    probatio.Optional("max_attempts"): _INT,
    probatio.Optional("expiry_minutes"): _INT,
    probatio.Optional("period_weekday"): int,
    probatio.Optional("period_day"): int,
    probatio.Optional("period_time"): str,
    probatio.Optional("start_date"): str,
    probatio.Optional("end_date"): str,
    probatio.Optional("config_entry_id"): str,
}


def _fields(msg: dict[str, Any]) -> dict[str, Any]:
    return {key: msg[key] for key in ("exercise_id", *EXERCISE_FIELDS) if key in msg}


@websocket_api.websocket_command(
    {probatio.Required("type"): CMD_SAVE_EXERCISE, probatio.Optional("exercise_id"): str, **_FORM}
)
@websocket_api.async_response
@sends_result
async def handle_save_exercise(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Create an exercise or change one."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_EXERCISE, msg)
    return await save_exercise(hass, entry, coordinator, _fields(msg))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_DELETE_EXERCISE,
        probatio.Required("exercise_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_delete_exercise(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Delete one exercise."""
    entry, coordinator = parent_entry(hass, connection, CMD_DELETE_EXERCISE, msg)
    return await delete_exercise(hass, entry, coordinator, msg["exercise_id"])


@websocket_api.websocket_command({probatio.Required("type"): CMD_PREVIEW_EXERCISE, **_FORM})
@websocket_api.async_response
@sends_result
async def handle_preview_exercise(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Count per child how many tasks the exercise could draw."""
    _entry, coordinator = parent_entry(hass, connection, CMD_PREVIEW_EXERCISE, msg)
    return preview_exercise(coordinator, _fields(msg))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_RESET_EXERCISE_RUN,
        probatio.Required("exercise_id"): str,
        probatio.Required("child_id"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_reset_exercise_run(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Take a child's open or failed run of an exercise away."""
    entry, coordinator = parent_entry(hass, connection, CMD_RESET_EXERCISE_RUN, msg)
    return await reset_runs(entry, coordinator, msg["exercise_id"], msg["child_id"])


EXERCISE_COMMANDS = (
    CMD_SAVE_EXERCISE,
    CMD_DELETE_EXERCISE,
    CMD_PREVIEW_EXERCISE,
    CMD_RESET_EXERCISE_RUN,
)
EXERCISE_HANDLERS = (
    handle_save_exercise,
    handle_delete_exercise,
    handle_preview_exercise,
    handle_reset_exercise_run,
)

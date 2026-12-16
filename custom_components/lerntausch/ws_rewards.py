"""
The WebSocket commands of the panel's rewards page (December 2026).

``lerntausch/save_reward`` creates or changes one reward (its name and the
ChoreOps reward it books; since v0.17.0 no tasks, ``task_ids`` is ignored),
``lerntausch/delete_reward`` deletes one, and
``lerntausch/save_choreops_child`` says who a child is in ChoreOps, which
approver the mapping uses and which approver stands for every one of the
parent accounts. All three are **parent-only**; the work is in
:mod:`custom_components.lerntausch.reward_links` and
:mod:`custom_components.lerntausch.reward_children`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .reward_children import save_choreops_child
from .reward_links import delete_reward, save_reward
from .ws_commands import sends_result
from .ws_task_sets import parent_entry

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "CMD_DELETE_REWARD",
    "CMD_SAVE_CHOREOPS_CHILD",
    "CMD_SAVE_REWARD",
    "handle_delete_reward",
    "handle_save_choreops_child",
    "handle_save_reward",
]

CMD_SAVE_REWARD = "lerntausch/save_reward"
CMD_DELETE_REWARD = "lerntausch/delete_reward"
CMD_SAVE_CHOREOPS_CHILD = "lerntausch/save_choreops_child"

_REWARD_FIELDS = (
    "privilege", "task_ids", "require_approval", "choreops_entry_id", "choreops_reward",
    "cost_override",
)
_CHILD_FIELDS = ("child_id", "choreops_entry_id", "user_name", "approver_name", "parent_approvers")


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_REWARD,
        probatio.Required("privilege"): str,
        probatio.Optional("task_ids"): [str],
        probatio.Optional("require_approval"): bool,
        probatio.Optional("choreops_entry_id"): str,
        probatio.Optional("choreops_reward"): str,
        probatio.Optional("cost_override"): probatio.Any(None, probatio.Coerce(float)),
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_reward(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Create or change one reward."""
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_REWARD, msg)
    fields = {key: msg[key] for key in _REWARD_FIELDS if key in msg}
    return await save_reward(hass, entry, coordinator, fields)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_DELETE_REWARD,
        probatio.Required("privilege"): str,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_delete_reward(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """Delete one reward with everything that hangs on it."""
    entry, coordinator = parent_entry(hass, connection, CMD_DELETE_REWARD, msg)
    return await delete_reward(hass, entry, coordinator, msg["privilege"])


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_SAVE_CHOREOPS_CHILD,
        probatio.Required("child_id"): str,
        probatio.Optional("choreops_entry_id"): str,
        probatio.Optional("user_name"): str,
        probatio.Optional("approver_name"): str,
        # The approver of every parent account that has one of its own: the
        # account is the key, an empty name means "no approver of its own".
        probatio.Optional("parent_approvers"): {str: probatio.Any(str, None)},
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_save_choreops_child(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, object]:
    """
    Connect a child to its ChoreOps user and its approvers (or disconnect it).

    The mapping's ``approver_name`` is the approver of every parent without an
    entry of its own; ``parent_approvers`` names one per parent account, so a
    family with several parents confirms each in their own ChoreOps name.
    """
    entry, coordinator = parent_entry(hass, connection, CMD_SAVE_CHOREOPS_CHILD, msg)
    fields = {key: msg[key] for key in _CHILD_FIELDS if key in msg}
    return await save_choreops_child(hass, entry, coordinator, fields)

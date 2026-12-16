"""
The WebSocket command that hands the panel the configuration of an entry.

``lerntausch/get_config`` answers with the document of
:mod:`custom_components.lerntausch.ws_config_view`: what the entry is
configured to do -- its children, its tasks, its rules, its rewards, its ChoreOps
mappings, its ChoreOps rewards and its parents.

It is a command of its own and not the runtime document of
``lerntausch/get_state``, because the two answer different
questions: ``get_state`` is what the **cards** read (the state, the open
challenges, the answers that wait for a decision), this one is what the
**config panel** reads (the configuration). A panel that read the runtime
document showed the children, the tasks and the rules -- and nothing about the
rewards, the ChoreOps mappings or the parents.

**Parent-only.** The command resolves the viewer against the targeted entry and
refuses everybody who does not hold the parent role -- the same rights model
every other command uses (``ws_payload_filter``). The panel is a Settings page
of an administrator, but the right is enforced here and not in the frontend.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .choreops_approvers import approver_suggestions, parent_account_choices
from .flow_approvers import child_account_ids
from .reward_links import choreops_choices, reward_names
from .services_target import resolve_entry
from .ws_commands import call_data as message_data
from .ws_commands import sends_result
from .ws_commands import viewer as target_viewer
from .ws_config_view import config_view
from .ws_payload_filter import require_role
from .ws_registry import approver_ids

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

__all__ = ["CMD_GET_CONFIG", "handle_get_config"]

#: The name of the command on the wire.
CMD_GET_CONFIG = "lerntausch/get_config"


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GET_CONFIG,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_get_config(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """
    Return the configuration document of the targeted entry.

    The entry is resolved first and the viewer **against that very entry** (the
    rule of **AP32**), then the role is required before anything is read: a
    child never sees the configuration of an entry.
    """
    _entry_id, coordinator = resolve_entry(hass, message_data(msg), source="websocket")
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_GET_CONFIG, viewer)
    document = config_view(
        coordinator.state,
        rewards=coordinator.rewards,
        choreops_links=coordinator.choreops_links,
        choreops_rewards=coordinator.choreops_rewards,
        parents=coordinator.parents,
        repair_issues=coordinator.repair_issues,
        approver_ids=approver_ids(hass),
    )
    entry = hass.config_entries.async_get_entry(_entry_id)
    # The real ChoreOps names, so the rewards page offers dropdowns.
    document["choreops"] = choreops_choices(hass)
    parents = [*[parent.ha_user_id for parent in coordinator.parents], *approver_ids(hass)]
    children = child_account_ids(entry)
    document["choreops"]["approver_suggestions"] = await approver_suggestions(
        hass,
        parents,
        children,
    )
    # The accounts a family may name an approver for, with their ids: the panel
    # draws one approver row per parent (a family with several parents).
    document["choreops"]["parent_accounts"] = await parent_account_choices(hass, parents, children)
    # The rewards of v0.17.0: names of their own, an exercise earns them.
    document["reward_defs"] = reward_names(entry) if entry is not None else []
    return document

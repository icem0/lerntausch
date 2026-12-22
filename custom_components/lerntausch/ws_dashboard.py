"""
The **dashboard command** of AP88: the document the two cards read.

``lerntausch/get_dashboard`` is the one command the new cards use. It answers
with the document that fits the **role** of the caller:

* a **child** gets its own card: its status, its open task, its points, its
  level, its day streak, its badges and what its exercise brings;
* a **parent** gets the parent card: the same for every child, the answers
  that wait for a confirmation and the week of every child.

Until AP88 both cards read ``lerntausch/get_state`` -- and the parent
therefore pulled the whole state over the wire, every task payload and every
result of the history window included. This command carries what the cards
show and nothing else.

The document is built by :mod:`custom_components.lerntausch.ws_dashboard_view`,
which is a **whitelist** like every other frontend-visible path: no answer
travels, and a child never learns anything about a sibling.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api

from .logic import badges_enabled_from_options, daily_goal_from_options, normalise_options
from .logic.options_knobs import GRADE_WINDOW_KEY
from .ws_commands import sends_result, target
from .ws_commands import viewer as target_viewer
from .ws_dashboard_view import child_dashboard_view, parent_dashboard_view
from .ws_payload_filter import ROLE_CHILD, is_parent, require_role

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = ["CMD_GET_DASHBOARD", "handle_get_dashboard"]

CMD_GET_DASHBOARD = "lerntausch/get_dashboard"


@websocket_api.websocket_command(
    {
        probatio.Required("type"): CMD_GET_DASHBOARD,
        probatio.Optional("config_entry_id"): str,
    }
)
@websocket_api.async_response
@sends_result
async def handle_get_dashboard(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> dict[str, Any]:
    """Return the dashboard document that fits the role of the caller."""
    coordinator = target(hass, msg)
    viewer = target_viewer(hass, connection, coordinator)
    require_role(CMD_GET_DASHBOARD, viewer)
    now = coordinator.clock()
    await coordinator.async_auto_offer(now)
    goal = daily_goal_from_options(coordinator.options)
    badges = badges_enabled_from_options(coordinator.options)
    window = normalise_options(coordinator.options)[GRADE_WINDOW_KEY]
    grade_window = window if isinstance(window, int) else None
    if is_parent(viewer):
        return parent_dashboard_view(
            coordinator.state,
            now,
            goal=goal,
            badges_enabled=badges,
            grade_window=grade_window,
        )
    child = next(
        (one for one in coordinator.state.children if one.child_id == viewer.child_id),
        None,
    )
    if child is None:
        # A child without its own entry (a link that is gone) gets an empty
        # document of its role -- never the document of somebody else.
        return {"role": ROLE_CHILD, "child_id": viewer.child_id or "", "phase": "idle"}
    return child_dashboard_view(
        coordinator.state,
        child,
        now,
        goal=goal,
        badges_enabled=badges,
        grade_window=grade_window,
    )

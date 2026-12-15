"""
The **scoring events** of AP87.

``lerntausch_points_earned`` and ``lerntausch_level_up`` report the
gamification on the Home Assistant bus, so an automation can react to it
without reading the state:

* ``lerntausch_points_earned`` -- a child earned points: the points of this
  answer, the total and the level it stands at;
* ``lerntausch_level_up`` -- a child reached the next level.

The payload carries **handles and numbers only**: the child, the points and
the level. Never an answer and never a task payload -- the same rule the
WebSocket views follow (``ws_payload_filter.ANSWER_FIELDS``).

The events are fired by the **transition**: the two states (before and after)
are compared, and a child whose points grew gets the event. That way the
event fires wherever the scoring happened -- a plain answer or a parent's
confirmation -- without the caller having to know which path it took.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import EVENT_LEVEL_UP, EVENT_POINTS_EARNED
from .logic import level_of

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .logic import State

__all__ = ["fire_scoring"]


def fire_scoring(hass: HomeAssistant, before: State, after: State) -> None:
    """
    Fire the scoring events of the children whose score changed.

    A child whose points grew gets ``lerntausch_points_earned``; a child that
    reached the next level gets ``lerntausch_level_up`` as well. A child whose
    score did not change gets nothing -- the workflow wrote the state for
    other reasons.
    """
    before_scores = _scores(before)
    for child in after.children:
        old_points, old_level = before_scores.get(child.child_id, (0, 1))
        if child.points == old_points:
            continue
        level = level_of(child.points).level
        hass.bus.async_fire(
            EVENT_POINTS_EARNED,
            {
                "child_id": child.child_id,
                "points": child.points - old_points,
                "total": child.points,
                "level": level,
            },
        )
        if level > old_level:
            hass.bus.async_fire(
                EVENT_LEVEL_UP,
                {"child_id": child.child_id, "level": level},
            )


def _scores(state: State) -> dict[str, tuple[int, int]]:
    """Return the points and the level of every child of a state."""
    return {
        child.child_id: (child.points, level_of(child.points).level)
        for child in state.children
    }

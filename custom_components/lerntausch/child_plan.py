"""
The plan of one child on the panel: its exceptions and its calculations.

Since v0.16.0 a child gets the tasks of the sets ticked for it. Two things are
the child's own and are written here, into its ``child`` subentry:

* the **exceptions** -- tasks of its sets it shall not get
  (``blocked_task_ids``), hidden and shown again one by one or in bulk;
* the switch **"generate calculations"** (``generate_math``): when no task of
  its sets fits, the child gets generated arithmetic instead of nothing.

The tasks of the sets themselves are ticked on the set
(``lerntausch/save_task_set``), not here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import subentries_of
from .logic import (
    BLOCKED_TASK_IDS_KEY,
    CHILD_SUBENTRY_TYPE,
    GENERATE_MATH_KEY,
    TASK_SUBENTRY_TYPE,
)
from .task_admin import commit_writes

if TYPE_CHECKING:
    from collections.abc import Iterable

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["save_child_plan"]


async def save_child_plan(  # noqa: PLR0913 -- one argument per field of the command
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    child_id: str,
    hide: Iterable[str] = (),
    show: Iterable[str] = (),
    generate_math: bool | None = None,
) -> dict[str, object]:
    """Hide or show tasks for one child, switch its calculations; answer with the plan."""
    subentry = next(
        (one for one in subentries_of(entry, CHILD_SUBENTRY_TYPE)
         if str(one.unique_id) == child_id),
        None,
    )
    if subentry is None:
        msg = f"child plan: the entry {entry.title!r} has no child {child_id!r}"
        raise ServiceValidationError(msg)
    tasks = {str(one.unique_id) for one in subentries_of(entry, TASK_SUBENTRY_TYPE)}
    tasks |= {task.task_id for task in coordinator.state.tasks}
    hide = [str(one) for one in hide]
    unknown = [one for one in hide if one not in tasks]
    if unknown:
        msg = f"child plan: unknown tasks {unknown}"
        raise ServiceValidationError(msg)
    shown = {str(one) for one in show}
    blocked = [str(one) for one in subentry.data.get(BLOCKED_TASK_IDS_KEY) or []]
    blocked = [one for one in dict.fromkeys([*blocked, *hide]) if one not in shown]
    data: dict[str, object] = {**subentry.data, BLOCKED_TASK_IDS_KEY: blocked}
    if generate_math is not None:
        data.pop(GENERATE_MATH_KEY, None)
        if not generate_math:
            data[GENERATE_MATH_KEY] = False
    writer = SubentryWriter(hass, entry)
    writer.write(CHILD_SUBENTRY_TYPE, child_id, data, subentry.title)
    await commit_writes(writer, entry, coordinator, "saving the child's plan")
    return {
        "child_id": child_id,
        "exceptions": blocked,
        "generate_math": data.get(GENERATE_MATH_KEY, True) is not False,
    }

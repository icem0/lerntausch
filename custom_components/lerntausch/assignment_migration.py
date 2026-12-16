"""
The one-time migration of v0.16.0: every assignment goes through task sets.

Before v0.16.0 a task reached a child in several ways: a task in no set went to
every child, a set without children went to every child, and the child's four
filters (whitelist and blacklist of task ids and topics) cut that down. Since
v0.16.0 a child gets exactly the tasks of the enabled sets ticked for it, minus
its **exceptions**. The migration keeps what every child got:

* the tasks in no set go into the set **"Allgemein"**, ticked for every child;
* a set of before (no ``all_children`` key) is written with the key: an empty
  child list becomes ``all_children: true``;
* the filters of a child become exceptions: the blocked task ids stay, the
  tasks of a blocked topic join them, and a **whitelist** turns every other
  configured task into an exception. The whitelist and the topics are then
  removed from the child.

It runs once per entry, before the coordinator derives the state, and marks the
entry (``entry.data["assignment_version"] = 2``). Running it again is harmless.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .config_import import SubentryWriter
from .content_store import subentries_of
from .logic import (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    CHILD_SUBENTRY_TYPE,
    TASK_SET_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    catalog_topics_of,
    normalise_task_set_data,
)
from .task_admin import add_tasks_to_set, orphan_task_ids

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["ASSIGNMENT_VERSION", "ASSIGNMENT_VERSION_KEY", "child_exceptions", "migrate_assignment"]

ASSIGNMENT_VERSION_KEY = "assignment_version"
ASSIGNMENT_VERSION = 2


def child_exceptions(data: Mapping[str, object], task_ids: list[str]) -> list[str] | None:
    """Return the exceptions the filters of one child mean, ``None`` without filters."""
    allowed_ids = [str(one) for one in data.get(ALLOWED_TASK_IDS_KEY) or []]
    allowed_topics = {str(one) for one in data.get(ALLOWED_TOPICS_KEY) or []}
    blocked_topics = {str(one) for one in data.get(BLOCKED_TOPICS_KEY) or []}
    if not (allowed_ids or allowed_topics or blocked_topics):
        return None
    blocked = [str(one) for one in data.get(BLOCKED_TASK_IDS_KEY) or []]
    for task_id in task_ids:
        topics = set(catalog_topics_of(task_id))
        outside = (allowed_ids or allowed_topics) and not (
            task_id in allowed_ids or topics & allowed_topics
        )
        if (outside or topics & blocked_topics) and task_id not in blocked:
            blocked.append(task_id)
    return blocked


def migrate_assignment(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Move an entry to the assignment of v0.16.0; return whether it wrote anything."""
    if entry.data.get(ASSIGNMENT_VERSION_KEY, 1) >= ASSIGNMENT_VERSION:
        return False
    writer = SubentryWriter(hass, entry)
    task_ids = [str(one.unique_id) for one in subentries_of(entry, TASK_SUBENTRY_TYPE)]
    for one in subentries_of(entry, TASK_SET_SUBENTRY_TYPE):
        if "all_children" not in one.data:
            data = normalise_task_set_data(dict(one.data))
            writer.write(TASK_SET_SUBENTRY_TYPE, str(one.unique_id), data, one.title)
    orphans = orphan_task_ids(entry)
    if orphans:
        add_tasks_to_set(writer, entry, None, None, orphans)
    for child in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        blocked = child_exceptions(child.data, task_ids)
        if blocked is None:
            continue
        data = {
            key: value
            for key, value in child.data.items()
            if key not in (ALLOWED_TASK_IDS_KEY, ALLOWED_TOPICS_KEY, BLOCKED_TOPICS_KEY)
        }
        data[BLOCKED_TASK_IDS_KEY] = blocked
        writer.write(CHILD_SUBENTRY_TYPE, str(child.unique_id), data, child.title)
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, ASSIGNMENT_VERSION_KEY: ASSIGNMENT_VERSION}
    )
    return bool(writer.created or writer.changed)

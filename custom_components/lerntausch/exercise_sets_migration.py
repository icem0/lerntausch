"""
The one-time migration of v1.3.0: the assignment alone says who practises.

Before v1.3.0 a filter exercise drew only from the task sets **ticked for the
child**, so a child was assigned twice: on the sets and on the assignment.
Since v1.3.0 a filter takes every task that matches it. An exercise stored
before carries no ``legacy_sets`` key and reads as ``true``: it keeps the old
rule, so an update never hands a child more tasks than before.

This migration moves the exercises where both rules mean the **same** tasks for
every assigned child -- at every class step its streak can reach -- to the new
rule. The others keep the old one until the parent saves them on the new form,
where the matches are listed; the panel marks them.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .config_import import SubentryWriter
from .content_store import subentries_of
from .logic.exercise_candidates import candidates_for
from .logic.exercises import EXERCISE_SUBENTRY_TYPE

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

    from .logic import State
    from .logic.exercises import Exercise

__all__ = ["EXERCISE_SETS_KEY", "migrate_exercise_sets", "same_tasks"]

EXERCISE_SETS_KEY = "exercise_sets_version"
EXERCISE_SETS_VERSION = 1
#: The class steps a streak of answers can move a child.
_STEPS = (-1, 0, 1)


def same_tasks(state: State, exercise: Exercise) -> bool:
    """Return whether the old and the new rule mean the same tasks for every assigned child."""
    old, new = replace(exercise, legacy_sets=True), replace(exercise, legacy_sets=False)
    assigned = {
        one.child_id for one in state.assignments if one.exercise_id == exercise.exercise_id
    }
    return all(
        candidates_for(state, old, stepped) == candidates_for(state, new, stepped)
        for child in state.children
        if child.child_id in assigned
        for stepped in (replace(child, streak=step) for step in _STEPS)
    )


def migrate_exercise_sets(hass: HomeAssistant, entry: ConfigEntry, state: State) -> bool:
    """Move the exercises both rules agree on; return whether anything was written."""
    if entry.data.get(EXERCISE_SETS_KEY, 0) >= EXERCISE_SETS_VERSION:
        return False
    writer = SubentryWriter(hass, entry)
    moved = {
        one.exercise_id
        for one in state.exercises
        if one.source == "filter" and one.legacy_sets and same_tasks(state, one)
    }
    for one in list(subentries_of(entry, EXERCISE_SUBENTRY_TYPE)):
        if str(one.unique_id) in moved and one.data.get("source", "filter") == "filter":
            data = {**one.data, "legacy_sets": False}
            writer.write(EXERCISE_SUBENTRY_TYPE, str(one.unique_id), data, one.title)
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, EXERCISE_SETS_KEY: EXERCISE_SETS_VERSION}
    )
    return bool(writer.changed)

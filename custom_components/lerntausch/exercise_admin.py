"""
The exercises page of the config panel: create, change, delete, preview.

An exercise (:mod:`.logic.exercises`) is an ``exercise`` config subentry;
every write goes through the subentry writer of the import (one update of the
coordinator, a rollback when it fails), like the task sets. How many tasks are
right for a reward, who gets the exercise and what it is worth lives in an
**assignment** (:mod:`custom_components.lerntausch.assignment_admin`).
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import all_unique_ids, subentries_of
from .logic import TASK_SUBENTRY_TYPE
from .logic.exercise_runs import exercise_candidates
from .logic.exercises import (
    EXERCISE_SUBENTRY_TYPE,
    exercise_from_subentry,
    exercise_id_for_name,
    normalise_exercise_data,
)
from .logic.resets import reset_run
from .task_admin import commit_writes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["EXERCISE_FIELDS", "delete_exercise", "preview_exercise", "reset_runs", "save_exercise"]

#: The fields of the form (everything of the subentry data).
EXERCISE_FIELDS = (
    "name", "enabled", "source", "task_ids", "filter_subject", "filter_grade",
    "filter_school_type", "filter_tags",
    "filter_set_ids", "filter_lang", "count", "repeat", "retry_minutes", "require_approval",
    "max_attempts", "expiry_minutes", "period_weekday", "period_day", "period_time",
)


#: The fields that say which tasks: saving one of them ends the rule of before v1.3.0.
_PICK_FIELDS = frozenset(
    key for key in EXERCISE_FIELDS if key in ("source", "task_ids") or key.startswith("filter_")
)


def _refuse(text: str) -> ServiceValidationError:
    return ServiceValidationError(f"exercise: {text}")


def _stored(entry: ConfigEntry, exercise_id: str) -> dict[str, object] | None:
    for one in subentries_of(entry, EXERCISE_SUBENTRY_TYPE):
        if str(one.unique_id) == exercise_id:
            return dict(one.data)
    return None


def _check_refs(
    entry: ConfigEntry, coordinator: LernTauschCoordinator, data: Mapping[str, object]
) -> None:
    """Refuse an exercise that names a task the entry does not know."""
    tasks = {task.task_id for task in coordinator.state.tasks}
    tasks |= {str(one.unique_id) for one in subentries_of(entry, TASK_SUBENTRY_TYPE)}
    bad_tasks = [one for one in data.get("task_ids") or [] if one not in tasks]
    if bad_tasks:
        raise _refuse(f"unknown tasks {bad_tasks}")


async def save_exercise(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Create an exercise (no ``exercise_id``) or change one; answer with its data."""
    exercise_id = str(fields.get("exercise_id") or "")
    current: dict[str, object] = {}
    if exercise_id:
        stored = _stored(entry, exercise_id)
        if stored is None:
            msg = f"the entry {entry.title!r} has no exercise {exercise_id!r}"
            raise _refuse(msg)
        current = stored
    merged = {**current, **{key: fields[key] for key in EXERCISE_FIELDS if key in fields}}
    if not exercise_id or _PICK_FIELDS & fields.keys():
        merged["legacy_sets"] = False
    try:
        data = normalise_exercise_data(merged)
    except ValueError as err:
        raise _refuse(str(err)) from err
    _check_refs(entry, coordinator, data)
    if not exercise_id:
        taken = all_unique_ids(entry)
        exercise_id = exercise_id_for_name(data["name"], taken)
    writer = SubentryWriter(hass, entry)
    writer.write(EXERCISE_SUBENTRY_TYPE, exercise_id, data, str(data["name"]))
    await commit_writes(writer, entry, coordinator, "saving the exercise")
    return {"exercise_id": exercise_id, **data}


async def delete_exercise(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    exercise_id: str,
) -> dict[str, object]:
    """Delete one exercise; its runs leave the store, assignments go with it."""
    writer = SubentryWriter(hass, entry)
    if not writer.remove(EXERCISE_SUBENTRY_TYPE, exercise_id):
        msg = f"the entry {entry.title!r} has no exercise {exercise_id!r}"
        raise _refuse(msg)
    from .logic.assignments import ASSIGNMENT_SUBENTRY_TYPE  # noqa: PLC0415

    for one in list(subentries_of(entry, ASSIGNMENT_SUBENTRY_TYPE)):
        if str(one.data.get("exercise_id") or "") == exercise_id:
            writer.remove(ASSIGNMENT_SUBENTRY_TYPE, str(one.unique_id))
    coordinator.state = replace(
        coordinator.state,
        exercise_runs=tuple(
            run for run in coordinator.state.exercise_runs if run.exercise_id != exercise_id
        ),
    )
    await coordinator.async_save(now=True)
    await commit_writes(writer, entry, coordinator, "deleting the exercise")
    return {"exercise_id": exercise_id}


async def reset_runs(
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    exercise_id: str,
    child_id: str,
) -> dict[str, object]:
    """Take the open run (and the wait after a failed one) off one child."""
    coordinator.state, removed = reset_run(coordinator.state, exercise_id, child_id)
    await coordinator.async_save(now=True)
    await coordinator.async_update(entry)
    return {"exercise_id": exercise_id, "child_id": child_id, "removed": removed}


def preview_exercise(
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Count, per child, how many tasks the exercise could draw right now."""
    data = {key: fields[key] for key in EXERCISE_FIELDS if key in fields}
    data.setdefault("name", "Vorschau")
    data["legacy_sets"] = False
    try:
        exercise = exercise_from_subentry("preview", data)
    except ValueError as err:
        raise _refuse(str(err)) from err
    state = coordinator.state
    return {
        "count": exercise.count,
        "children": {
            child.child_id: len(exercise_candidates(state, exercise, child))
            for child in state.children
        },
    }

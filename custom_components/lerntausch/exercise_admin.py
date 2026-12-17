"""
The exercises page of the config panel: create, change, delete, preview.

An exercise (:mod:`.logic.exercises`) is an ``exercise`` config subentry;
every write goes through the subentry writer of the import (one update of the
coordinator, a rollback when it fails), like the task sets. The reward an
exercise names is created when it does not exist yet, so the form can name a
new reward in one step.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import all_unique_ids, subentries_of
from .logic import CHILD_SUBENTRY_TYPE, TASK_SUBENTRY_TYPE
from .logic.exercise_runs import exercise_candidates
from .logic.exercises import (
    EXERCISE_SUBENTRY_TYPE,
    exercise_from_subentry,
    exercise_id_for_name,
    normalise_exercise_data,
)
from .reward_links import write_reward_def
from .task_admin import commit_writes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["EXERCISE_FIELDS", "delete_exercise", "preview_exercise", "reset_runs", "save_exercise"]

#: The fields of the form (everything of the subentry data).
EXERCISE_FIELDS = (
    "name", "enabled", "source", "task_ids", "filter_subject", "filter_grade", "filter_tags",
    "filter_set_ids", "filter_lang", "count", "required", "all_children", "child_ids",
    "reward", "repeat", "retry_minutes", "require_approval", "max_attempts", "expiry_minutes",
    "period_weekday", "period_day", "period_time", "start_date", "end_date",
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
    """
    Refuse an exercise that names a task or a child the entry does not know.

    A task is known when the entry **configures** it or the **state** holds it.
    The state is the list the panel shows in its picker (a task a child
    answered is kept there while its result is in the history, even when it is
    configured no more), the configuration is where every task the parent made
    lives. Each list alone refused tasks the page had just offered: the
    configuration alone the ones only the state keeps, the state alone the ones
    the coordinator had not derived yet -- the parent ticked them and got
    "unknown tasks" back.
    """
    tasks = {task.task_id for task in coordinator.state.tasks}
    tasks |= {str(one.unique_id) for one in subentries_of(entry, TASK_SUBENTRY_TYPE)}
    children = {child.child_id for child in coordinator.state.children}
    children |= {str(one.unique_id) for one in subentries_of(entry, CHILD_SUBENTRY_TYPE)}
    bad_tasks = [one for one in data.get("task_ids") or [] if one not in tasks]
    bad_children = [one for one in data.get("child_ids") or [] if one not in children]
    if bad_tasks or bad_children:
        msg = f"unknown tasks {bad_tasks} or children {bad_children}"
        raise _refuse(msg)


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
    try:
        data = normalise_exercise_data(merged)
    except ValueError as err:
        raise _refuse(str(err)) from err
    _check_refs(entry, coordinator, data)
    if not exercise_id:
        taken = all_unique_ids(entry)
        exercise_id = exercise_id_for_name(data["name"], taken)
    writer = SubentryWriter(hass, entry)
    try:
        if data["reward"]:
            write_reward_def(writer, entry, str(data["reward"]))
    except ServiceValidationError:
        await writer.undo(coordinator)
        raise
    writer.write(EXERCISE_SUBENTRY_TYPE, exercise_id, data, str(data["name"]))
    await commit_writes(writer, entry, coordinator, "saving the exercise")
    return {"exercise_id": exercise_id, **data}


async def delete_exercise(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    exercise_id: str,
) -> dict[str, object]:
    """Delete one exercise; its reward stays, its runs leave the store."""
    writer = SubentryWriter(hass, entry)
    if not writer.remove(EXERCISE_SUBENTRY_TYPE, exercise_id):
        msg = f"the entry {entry.title!r} has no exercise {exercise_id!r}"
        raise _refuse(msg)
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
    kept = tuple(
        run
        for run in coordinator.state.exercise_runs
        if not (run.exercise_id == exercise_id and run.child_id == child_id
                and run.status in ("open", "failed"))
    )
    removed = len(coordinator.state.exercise_runs) - len(kept)
    coordinator.state = replace(coordinator.state, exercise_runs=kept)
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

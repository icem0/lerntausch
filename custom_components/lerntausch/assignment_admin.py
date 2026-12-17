"""
The assignments page of the config panel: create, change, delete (v0.20.0).

An assignment (:mod:`.logic.assignments`) is an ``assignment`` config subentry:
it gives one exercise to one child in a date window, with a reward and the
pass grade. Every write goes through the subentry writer of the import (one
update of the coordinator, a rollback when it fails), like the exercises. A
reward the assignment names is created when it does not exist yet.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import all_unique_ids, subentries_of
from .logic.assignments import (
    ASSIGNMENT_SUBENTRY_TYPE,
    assignment_id_for,
    normalise_assignment_data,
)
from .logic.children import CHILD_SUBENTRY_TYPE
from .logic.exercises import EXERCISE_SUBENTRY_TYPE
from .reward_links import write_reward_def
from .task_admin import commit_writes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["ASSIGNMENT_FIELDS", "delete_assignment", "save_assignment"]

#: The fields of the form (everything of the subentry data).
ASSIGNMENT_FIELDS = (
    "exercise_id", "child_id", "reward", "pass_grade", "start_date", "end_date", "enabled",
)


def _refuse(text: str) -> ServiceValidationError:
    return ServiceValidationError(f"assignment: {text}")


def _stored(entry: ConfigEntry, assignment_id: str) -> dict[str, object] | None:
    for one in subentries_of(entry, ASSIGNMENT_SUBENTRY_TYPE):
        if str(one.unique_id) == assignment_id:
            return dict(one.data)
    return None


def _check_refs(
    entry: ConfigEntry, coordinator: LernTauschCoordinator, data: Mapping[str, object]
) -> None:
    """Refuse an assignment that names an exercise or child the entry does not know."""
    exercises = {one.exercise_id for one in coordinator.state.exercises}
    exercises |= {str(one.unique_id) for one in subentries_of(entry, EXERCISE_SUBENTRY_TYPE)}
    children = {child.child_id for child in coordinator.state.children}
    children |= {str(one.unique_id) for one in subentries_of(entry, CHILD_SUBENTRY_TYPE)}
    bad = []
    if data.get("exercise_id") not in exercises:
        bad.append(f"exercise {data.get('exercise_id')!r}")
    if data.get("child_id") not in children:
        bad.append(f"child {data.get('child_id')!r}")
    if bad:
        raise _refuse("unknown " + " and ".join(bad))


async def save_assignment(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Create an assignment (no ``assignment_id``) or change one; answer with its data."""
    assignment_id = str(fields.get("assignment_id") or "")
    current: dict[str, object] = {}
    if assignment_id:
        stored = _stored(entry, assignment_id)
        if stored is None:
            msg = f"the entry {entry.title!r} has no assignment {assignment_id!r}"
            raise _refuse(msg)
        current = stored
    merged = {**current, **{key: fields[key] for key in ASSIGNMENT_FIELDS if key in fields}}
    try:
        data = normalise_assignment_data(merged)
    except ValueError as err:
        raise _refuse(str(err)) from err
    _check_refs(entry, coordinator, data)
    if not assignment_id:
        assignment_id = assignment_id_for(
            str(data["exercise_id"]), str(data["child_id"]), all_unique_ids(entry)
        )
    writer = SubentryWriter(hass, entry)
    try:
        if data["reward"]:
            write_reward_def(writer, entry, str(data["reward"]))
    except ServiceValidationError:
        await writer.undo(coordinator)
        raise
    title = f"{data['child_id']} – {data['exercise_id']}"
    writer.write(ASSIGNMENT_SUBENTRY_TYPE, assignment_id, data, title)
    await commit_writes(writer, entry, coordinator, "saving the assignment")
    return {"assignment_id": assignment_id, **data}


async def delete_assignment(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    assignment_id: str,
) -> dict[str, object]:
    """Delete one assignment; finished runs stay for the subject grade."""
    writer = SubentryWriter(hass, entry)
    if not writer.remove(ASSIGNMENT_SUBENTRY_TYPE, assignment_id):
        msg = f"the entry {entry.title!r} has no assignment {assignment_id!r}"
        raise _refuse(msg)
    kept = tuple(
        run
        for run in coordinator.state.exercise_runs
        if not (run.assignment_id == assignment_id and run.status == "open")
    )
    if len(kept) != len(coordinator.state.exercise_runs):
        coordinator.state = replace(coordinator.state, exercise_runs=kept)
        await coordinator.async_save(now=True)
    await commit_writes(writer, entry, coordinator, "deleting the assignment")
    return {"assignment_id": assignment_id}

"""
The task management of the config panel: delete tasks, keep the task sets.

Every write goes through the subentry writer of the import
(:data:`.config_import.SubentryWriter`): core's public subentry API, one
update of the coordinator at the end and a rollback of every write when that
update fails.

**Deleting tasks** removes their ``task`` subentries and every reference the
configuration holds to them, so nothing points at a task that is gone:

* a **rule** keeps the tasks it still names; a rule left without any task is
  removed as well (a rule needs at least one task) and reported;
* a **task set** forgets the task;
* an **exercise** of fixed tasks keeps the tasks that are there; one left
  without any task falls back to the filter source (it keeps its name, its
  quota and its reward) and is reported;
* a **child's** exceptions (and the old whitelist) forget it.

A task the entry holds **outside any subentry** -- a calculation the generator
built at runtime, kept in the stored state by its challenges and results --
is deleted from that state, together with them.

Open challenges and recorded results of a deleted task are pruned by the
derive (:func:`.logic.rules.reconcile_tasks_and_rules`), like for a task
removed under Settings.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import all_unique_ids, subentries_of
from .logic import (
    ALLOWED_TASK_IDS_KEY,
    BLOCKED_TASK_IDS_KEY,
    CHILD_SUBENTRY_TYPE,
    PRIVILEGE_KEY,
    RULE_SUBENTRY_TYPE,
    TASK_IDS_KEY,
    TASK_SET_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    normalise_task_set_data,
    set_id_for_name,
)
from .logic.exercises import EXERCISE_SUBENTRY_TYPE

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = [
    "DEFAULT_SET_NAME",
    "commit_writes",
    "add_tasks_to_set",
    "orphan_task_ids",
    "delete_task_set",
    "delete_tasks",
    "save_task_set",
    "set_by_name",
]


def _ids(entry: ConfigEntry, subentry_type: str) -> list[str]:
    """Return the ``unique_id`` of every subentry of one type, in order."""
    return [str(one.unique_id) for one in subentries_of(entry, subentry_type)]


def _all_ids(entry: ConfigEntry) -> list[str]:
    """Return the ``unique_id`` of every subentry: core keeps them unique across types."""
    return all_unique_ids(entry)


def _without(values: object, gone: set[str]) -> list[str] | None:
    """Return a list of ids without the gone ones, ``None`` when nothing changes."""
    if not isinstance(values, (list, tuple)):
        return None
    kept = [str(value) for value in values if str(value) not in gone]
    return kept if len(kept) != len(values) else None


async def commit_writes(
    writer: SubentryWriter,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    what: str,
) -> None:
    """Make the writes part of the state, or take every one of them back."""
    try:
        await coordinator.async_update(entry)
    except Exception as err:
        await writer.undo(coordinator)
        msg = f"tasks: {what} in the entry {entry.title!r} failed: {err}"
        raise ServiceValidationError(msg) from err


def _forget_in_rules(
    writer: SubentryWriter, entry: ConfigEntry, gone: set[str]
) -> dict[str, list[str]]:
    """Drop the gone tasks from every rule; remove a rule left without a task."""
    updated: list[str] = []
    removed: list[str] = []
    for rule in subentries_of(entry, RULE_SUBENTRY_TYPE):
        kept = _without(rule.data.get(TASK_IDS_KEY), gone)
        if kept is None:
            continue
        privilege = str(rule.data.get(PRIVILEGE_KEY) or rule.unique_id)
        if kept:
            data = {**rule.data, TASK_IDS_KEY: kept}
            writer.write(RULE_SUBENTRY_TYPE, str(rule.unique_id), data, rule.title)
            updated.append(privilege)
        else:
            writer.remove(RULE_SUBENTRY_TYPE, str(rule.unique_id))
            removed.append(privilege)
    return {"rules_updated": updated, "rules_removed": removed}


def _forget_in_exercises(
    writer: SubentryWriter, entry: ConfigEntry, gone: set[str]
) -> list[str]:
    """
    Drop the gone tasks from every exercise; one left without a task changes its source.

    An exercise of fixed tasks that names a task which is gone could not draw
    it any more -- and the page that saves such an exercise refused the whole
    exercise, because it named a task the entry does not know. An exercise left
    without any task falls back to the filter source (the same repair the
    derive does), so it keeps its name, its quota and its reward.
    """
    updated: list[str] = []
    for exercise in subentries_of(entry, EXERCISE_SUBENTRY_TYPE):
        kept = _without(exercise.data.get(TASK_IDS_KEY), gone)
        if kept is None:
            continue
        data = {**dict(exercise.data), TASK_IDS_KEY: kept}
        if not kept and data.get("source") == "tasks":
            data["source"] = "filter"
            # An empty filter would mean every task: the sets of the child still narrow it.
            data["legacy_sets"] = True
        writer.write(EXERCISE_SUBENTRY_TYPE, str(exercise.unique_id), data, exercise.title)
        updated.append(str(exercise.unique_id))
    return updated


def _forget_elsewhere(writer: SubentryWriter, entry: ConfigEntry, gone: set[str]) -> int:
    """Drop the gone tasks from the task sets and the children's filters."""
    changed = 0
    for one in subentries_of(entry, TASK_SET_SUBENTRY_TYPE):
        kept = _without(one.data.get(TASK_IDS_KEY), gone)
        if kept is not None:
            data = {**one.data, TASK_IDS_KEY: kept}
            writer.write(TASK_SET_SUBENTRY_TYPE, str(one.unique_id), data, one.title)
            changed += 1
    for child in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        data = dict(child.data)
        for key in (ALLOWED_TASK_IDS_KEY, BLOCKED_TASK_IDS_KEY):
            kept = _without(data.get(key), gone)
            if kept is not None:
                data[key] = kept
        if data != dict(child.data):
            writer.write(CHILD_SUBENTRY_TYPE, str(child.unique_id), data, child.title)
            changed += 1
    return changed


def _without_runtime_tasks(state: State, gone: set[str]) -> State:
    """
    Return the state without the tasks it holds outside any subentry.

    Such a task -- one the generator built at runtime (``math:g3:7-3``), or a
    task of an entry that configures none as a subentry -- lives in the stored
    state only, kept alive by its open challenges and recorded results. It goes
    together with them, like the results of a deleted subentry task do.
    """
    challenges = tuple(c for c in state.challenges if c.task.task_id not in gone)
    present = {challenge.challenge_id for challenge in challenges}
    results = tuple(
        r for r in state.results if r.task_id not in gone and r.challenge_id in present
    )
    tasks = tuple(task for task in state.tasks if task.task_id not in gone)
    return replace(state, tasks=tasks, challenges=challenges, results=results)


async def delete_tasks(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    task_ids: Iterable[str],
) -> dict[str, object]:
    """Delete tasks and every reference to them; refuse an id the entry does not know."""
    wanted = list(dict.fromkeys(str(task_id) for task_id in task_ids))
    if not wanted:
        msg = "tasks: name at least one task to delete"
        raise ServiceValidationError(msg)
    configured = set(_ids(entry, TASK_SUBENTRY_TYPE))
    stored = {task.task_id for task in coordinator.state.tasks}
    unknown = [task_id for task_id in wanted if task_id not in configured | stored]
    if unknown:
        msg = f"tasks: the entry {entry.title!r} has no tasks {unknown}"
        raise ServiceValidationError(msg)
    gone = set(wanted)
    runtime = gone - configured
    if runtime:
        # First out of the stored state, so the derive below cannot keep them.
        coordinator.state = _without_runtime_tasks(coordinator.state, runtime)
        await coordinator.async_save(now=True)
    writer = SubentryWriter(hass, entry)
    for task_id in wanted:
        if task_id in configured:
            writer.remove(TASK_SUBENTRY_TYPE, task_id)
    rules = _forget_in_rules(writer, entry, gone)
    exercises = _forget_in_exercises(writer, entry, gone)
    _forget_elsewhere(writer, entry, gone)
    await commit_writes(writer, entry, coordinator, "deleting the tasks")
    return {"deleted": wanted, **rules, "exercises_updated": exercises}


#: The set a new task lands in when nobody names one.
DEFAULT_SET_NAME = "Allgemein"


def orphan_task_ids(entry: ConfigEntry) -> list[str]:
    """Return the configured tasks that are in no task set."""
    members = {
        str(task_id)
        for one in subentries_of(entry, TASK_SET_SUBENTRY_TYPE)
        for task_id in one.data.get(TASK_IDS_KEY) or []
    }
    return [task_id for task_id in _ids(entry, TASK_SUBENTRY_TYPE) if task_id not in members]


def set_by_name(entry: ConfigEntry, name: str) -> str | None:
    """Return the id of the task set with this name (case ignored), or ``None``."""
    wanted = name.strip().casefold()
    for one in subentries_of(entry, TASK_SET_SUBENTRY_TYPE):
        if str(one.data.get("name", "")).strip().casefold() == wanted:
            return str(one.unique_id)
    return None


def _set_data(entry: ConfigEntry, set_id: str) -> dict[str, object] | None:
    """Return the stored data of one task set, or ``None``."""
    for one in subentries_of(entry, TASK_SET_SUBENTRY_TYPE):
        if str(one.unique_id) == set_id:
            return dict(one.data)
    return None


def _merged(current: Mapping[str, object], fields: Mapping[str, object]) -> dict[str, object]:
    """Return the set data with the given fields applied, members added and removed."""
    keys = ("name", "enabled", "all_children", "child_ids", "match_grade", "task_ids")
    data = {key: current.get(key) for key in keys if current.get(key) is not None}
    for key in keys:
        if fields.get(key) is not None:
            data[key] = fields[key]
    members = [str(task_id) for task_id in (data.get("task_ids") or [])]
    for task_id in fields.get("add_task_ids") or []:
        if str(task_id) not in members:
            members.append(str(task_id))
    removed = {str(task_id) for task_id in fields.get("remove_task_ids") or []}
    data["task_ids"] = [task_id for task_id in members if task_id not in removed]
    return data


def _check_refs(
    entry: ConfigEntry, coordinator: LernTauschCoordinator, data: Mapping[str, object]
) -> None:
    """Refuse a set that names a task or a child the entry does not know."""
    tasks = set(_ids(entry, TASK_SUBENTRY_TYPE))
    children = {child.child_id for child in coordinator.state.children}
    unknown_tasks = [str(one) for one in data.get("task_ids") or [] if str(one) not in tasks]
    unknown_children = [str(one) for one in data.get("child_ids") or [] if str(one) not in children]
    if unknown_tasks or unknown_children:
        msg = f"task set: unknown tasks {unknown_tasks} or children {unknown_children}"
        raise ServiceValidationError(msg)


async def save_task_set(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Create a task set (no ``set_id``) or change one; answer with its record."""
    set_id = fields.get("set_id")
    current: dict[str, object] = {}
    if isinstance(set_id, str) and set_id:
        stored = _set_data(entry, set_id)
        if stored is None:
            msg = f"task set: the entry {entry.title!r} has no set {set_id!r}"
            raise ServiceValidationError(msg)
        current = stored
    elif fields.get("name") is None:
        msg = "task set: a new set needs a name"
        raise ServiceValidationError(msg)
    try:
        data = normalise_task_set_data(_merged(current, fields))
        if not current:
            set_id = set_id_for_name(data["name"], _all_ids(entry))
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err
    _check_refs(entry, coordinator, data)
    writer = SubentryWriter(hass, entry)
    writer.write(TASK_SET_SUBENTRY_TYPE, str(set_id), data, str(data["name"]))
    await commit_writes(writer, entry, coordinator, "saving the task set")
    return {"set_id": str(set_id), **data}


def add_tasks_to_set(
    writer: SubentryWriter,
    entry: ConfigEntry,
    set_id: str | None,
    name: str | None,
    task_ids: Iterable[str],
) -> str:
    """
    Write the tasks into a set -- the named one, created when it is missing.

    Without a set and a name the tasks go into "Allgemein" (v0.16.0: a new task
    always lands in a set). A set created here is ticked for every child; a new
    "Allgemein" also takes the tasks that are in no set yet, so creating it never
    takes a task away from a child.
    """
    added = list(task_ids)
    if set_id:
        current = _set_data(entry, set_id)
        if current is None:
            msg = f"task set: the entry {entry.title!r} has no set {set_id!r}"
            raise ServiceValidationError(msg)
    else:
        name = name or DEFAULT_SET_NAME
        found = set_by_name(entry, name)
        set_id = found or set_id_for_name(name, _all_ids(entry))
        current = _set_data(entry, set_id) if found else None
        if current is None:
            current = {"name": name, "enabled": True, "all_children": True}
            if name == DEFAULT_SET_NAME:
                added = [*orphan_task_ids(entry), *added]
    data = normalise_task_set_data(_merged(current, {"add_task_ids": added}))
    writer.write(TASK_SET_SUBENTRY_TYPE, set_id, data, str(data["name"]))
    return set_id


async def delete_task_set(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    set_id: str,
) -> dict[str, object]:
    """Delete one task set; its tasks stay (in no other set they reach nobody)."""
    writer = SubentryWriter(hass, entry)
    if not writer.remove(TASK_SET_SUBENTRY_TYPE, set_id):
        msg = f"task set: the entry {entry.title!r} has no set {set_id!r}"
        raise ServiceValidationError(msg)
    await commit_writes(writer, entry, coordinator, "deleting the task set")
    return {"set_id": set_id}

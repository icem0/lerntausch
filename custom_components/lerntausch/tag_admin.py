"""
The tag management of the config panel: rename, merge and delete tags.

A tag lives in the payload of every task subentry that carries it (a
``tags`` list, see :mod:`.logic.task_extras`); the filter of an exercise may
name tags too (``filter_tags``). One change therefore walks all task subentries
and all exercises and writes only the ones it changes, through the subentry
writer of the import: one update of the coordinator at the end and a rollback
of every write when that update fails.

* **rename** one tag to a new name; when the name exists already the two tags
  become one, like a merge,
* **merge** several tags into one target tag,
* **delete** tags from every task. A tag an exercise still filters by is
  **not** deleted: dropping it would widen that exercise to every task, so the
  parent changes the exercise first.

The tags the catalog gives its own tasks are not stored in any subentry and
cannot be changed here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import subentries_of
from .logic.exercises import EXERCISE_SUBENTRY_TYPE
from .logic.task_extras import TAGS_KEY, validate_tag
from .logic.tasks import PAYLOAD_KEY, TASK_SUBENTRY_TYPE, task_title
from .task_admin import commit_writes

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["ACTIONS", "manage_tags"]

ACTION_RENAME = "rename"
ACTION_MERGE = "merge"
ACTION_DELETE = "delete"
ACTIONS: tuple[str, ...] = (ACTION_RENAME, ACTION_MERGE, ACTION_DELETE)
FILTER_KEY = "filter_tags"


def _replaced(values: object, sources: set[str], target: str | None) -> list[str] | None:
    """Return the list with the sources replaced by the target; ``None`` if nothing changes."""
    if not isinstance(values, (list, tuple)) or not sources & {str(one) for one in values}:
        return None
    out: list[str] = []
    for one in values:
        tag = str(one)
        if tag in sources:
            if target is None:
                continue
            tag = target
        if tag not in out:
            out.append(tag)
    return out


def _request(
    action: object, tags: Iterable[object], target: object
) -> tuple[set[str], str | None]:
    """Return the checked source tags and the target (``None`` for a delete)."""
    if action not in ACTIONS:
        msg = f"tags: expected one of {list(ACTIONS)}, got {action!r}"
        raise ServiceValidationError(msg)
    try:
        sources = [validate_tag(tag, "tags") for tag in tags]
        new = validate_tag(target, "target") if action != ACTION_DELETE else None
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err
    if not sources or (action == ACTION_RENAME and len(sources) != 1):
        msg = "tags: name the tag to rename" if action == ACTION_RENAME else "tags: name a tag"
        raise ServiceValidationError(msg)
    return set(sources), new


async def manage_tags(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Rename, merge or delete tags in every task and exercise of the entry."""
    action = fields.get("action")
    raw = fields.get("tags")
    given = raw if isinstance(raw, (list, tuple)) else []
    sources, target = _request(action, given, fields.get("target"))
    writer = SubentryWriter(hass, entry)
    exercises: list[str] = []
    for exercise in subentries_of(entry, EXERCISE_SUBENTRY_TYPE):
        kept = _replaced(exercise.data.get(FILTER_KEY), sources, target)
        if kept is None:
            continue
        if target is None:
            msg = (
                f"tags: the exercise {exercise.title!r} filters by {sorted(sources)} -- "
                "change the exercise first"
            )
            raise ServiceValidationError(msg)
        data = {**dict(exercise.data), FILTER_KEY: kept}
        writer.write(EXERCISE_SUBENTRY_TYPE, str(exercise.unique_id), data, exercise.title)
        exercises.append(str(exercise.unique_id))
    tasks: list[str] = []
    for task in subentries_of(entry, TASK_SUBENTRY_TYPE):
        payload = dict(task.data.get(PAYLOAD_KEY) or {})
        kept = _replaced(payload.get(TAGS_KEY), sources, target)
        if kept is None:
            continue
        if kept:
            payload[TAGS_KEY] = kept
        else:
            payload.pop(TAGS_KEY)
        data = {**dict(task.data), PAYLOAD_KEY: payload}
        writer.write(TASK_SUBENTRY_TYPE, str(task.unique_id), data, task_title(data))
        tasks.append(str(task.unique_id))
    if not tasks and not exercises:
        msg = f"tags: no task of the entry {entry.title!r} has the tags {sorted(sources)}"
        raise ServiceValidationError(msg)
    await commit_writes(writer, entry, coordinator, "changing the tags")
    return {"action": action, "target": target, "tasks_updated": tasks,
            "exercises_updated": exercises}

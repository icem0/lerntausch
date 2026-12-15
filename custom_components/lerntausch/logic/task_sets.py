"""
The **task sets** (Aufgabensätze) of an entry and who is offered their tasks.

A task set is a named group of tasks with a switch and a list of children:

    {"name": "Englisch Klasse 5", "enabled": true,
     "child_ids": ["anna"], "task_ids": ["vocab-house", "vocab-tree"]}

It is stored as a config subentry of the type ``task_set`` -- the ``unique_id``
is the ``set_id`` -- exactly like a task or a rule, so the configuration stays
the source of truth and the stored ``State`` keeps only runtime data. The
coordinator copies the configured sets into ``State.task_sets`` on every
derive; they are **not** written to the store (:func:`.models.state_to_json`).

Who gets which task (:func:`set_allows`), the one rule the selector applies:

* a task that belongs to **no** set is offered to every child, as before
  task sets existed -- an entry without sets behaves exactly as it did;
* a task that belongs to sets is offered to a child only when **one** of those
  sets is **enabled** and assigned to the child -- an empty ``child_ids`` list
  means "every child".

The class of the task and the child's own filters still apply on top
(:func:`.task_filters.task_allowed`), so a set never brings a task to a child
whose class it does not fit.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from .json_helpers import _as_mapping, _require_unique
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

__all__ = [
    "MAX_SET_NAME_CHARS",
    "TASK_SET_SUBENTRY_TYPE",
    "TaskSet",
    "normalise_task_set_data",
    "reconcile_task_sets",
    "set_allows",
    "set_id_for_name",
    "sets_of_task",
    "task_set_from_subentry",
    "task_set_to_subentry",
    "task_sets_from_subentries",
]

TASK_SET_SUBENTRY_TYPE = "task_set"
NAME_KEY = "name"
ENABLED_KEY = "enabled"
CHILD_IDS_KEY = "child_ids"
TASK_IDS_KEY = "task_ids"
_KEYS = (NAME_KEY, ENABLED_KEY, CHILD_IDS_KEY, TASK_IDS_KEY)
MAX_SET_NAME_CHARS = 80


@dataclass(frozen=True)
class TaskSet:
    """One named group of tasks, switched on or off, for some or all children."""

    set_id: str
    name: str
    enabled: bool = True
    #: The children the set is assigned to; empty means every child.
    child_ids: tuple[str, ...] = ()
    task_ids: tuple[str, ...] = ()


def _names(value: object, label: str) -> tuple[str, ...]:
    """Return a list of ids as a tuple, keeping the first of a repeated id."""
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list of ids, got {type(value).__name__}"
        raise ValueError(msg)
    names: list[str] = []
    for index, item in enumerate(value):
        name = validate_text(item.strip() if isinstance(item, str) else item, f"{label}[{index}]")
        if name not in names:
            names.append(name)
    return tuple(names)


def _name(value: object) -> str:
    """Return the trimmed name of a set, refusing a blank or an overlong one."""
    name = validate_text(value.strip() if isinstance(value, str) else value, NAME_KEY)
    if len(name) > MAX_SET_NAME_CHARS:
        msg = f"{NAME_KEY}: at most {MAX_SET_NAME_CHARS} characters, got {len(name)}"
        raise ValueError(msg)
    return name


def normalise_task_set_data(value: object) -> dict[str, object]:
    """Return the complete, validated subentry data of one task set."""
    mapping = _as_mapping(value, "task set")
    unknown = sorted(key for key in mapping if key not in _KEYS)
    if unknown:
        msg = f"task set: unknown keys {unknown}"
        raise ValueError(msg)
    enabled = mapping.get(ENABLED_KEY, True)
    if not isinstance(enabled, bool):
        msg = f"{ENABLED_KEY}: expected true or false, got {enabled!r}"
        raise ValueError(msg)
    return {
        NAME_KEY: _name(mapping.get(NAME_KEY)),
        ENABLED_KEY: enabled,
        CHILD_IDS_KEY: list(_names(mapping.get(CHILD_IDS_KEY), CHILD_IDS_KEY)),
        TASK_IDS_KEY: list(_names(mapping.get(TASK_IDS_KEY), TASK_IDS_KEY)),
    }


def task_set_from_subentry(set_id: object, data: object) -> TaskSet:
    """Build a validated ``TaskSet`` from one subentry's ``unique_id`` and data."""
    identifier = validate_text(set_id, "task set unique_id")
    clean = normalise_task_set_data(data)
    return TaskSet(
        set_id=identifier,
        name=str(clean[NAME_KEY]),
        enabled=bool(clean[ENABLED_KEY]),
        child_ids=_names(clean[CHILD_IDS_KEY], CHILD_IDS_KEY),
        task_ids=_names(clean[TASK_IDS_KEY], TASK_IDS_KEY),
    )


def task_sets_from_subentries(pairs: Iterable[tuple[object, object]]) -> tuple[TaskSet, ...]:
    """Build every configured task set, refusing a set id named twice."""
    sets = tuple(task_set_from_subentry(set_id, data) for set_id, data in pairs)
    _require_unique("task set unique_id", tuple(one.set_id for one in sets))
    return sets


def task_set_to_subentry(task_set: TaskSet) -> dict[str, object]:
    """Return the subentry data of ``task_set``, the reverse of the builder."""
    return {
        NAME_KEY: task_set.name,
        ENABLED_KEY: task_set.enabled,
        CHILD_IDS_KEY: list(task_set.child_ids),
        TASK_IDS_KEY: list(task_set.task_ids),
    }


#: The prefix of a set id: core wants a subentry ``unique_id`` unique across all
#: types of an entry, so a set named "Anna" must not take the child's id.
SET_ID_PREFIX = "satz-"


def set_id_for_name(name: object, taken: Iterable[str] = ()) -> str:
    """Return a new set id from a name: ``satz-`` and its slug, numbered when taken."""
    text = _name(name)
    slug = "".join(char.lower() if char.isalnum() else "-" for char in text)
    while "--" in slug:
        slug = slug.replace("--", "-")
    base = SET_ID_PREFIX + (slug.strip("-") or "1")
    used = set(taken)
    candidate, number = base, 2
    while candidate in used:
        candidate, number = f"{base}-{number}", number + 1
    return candidate


def reconcile_task_sets(
    sets: Sequence[TaskSet],
    task_ids: Iterable[str],
    child_ids: Iterable[str],
) -> tuple[TaskSet, ...]:
    """Return the sets with the task and child ids nobody configures left out."""
    known_tasks = set(task_ids)
    known_children = set(child_ids)
    return tuple(
        replace(
            one,
            task_ids=tuple(task_id for task_id in one.task_ids if task_id in known_tasks),
            child_ids=tuple(child_id for child_id in one.child_ids if child_id in known_children),
        )
        for one in sets
    )


def sets_of_task(sets: Sequence[TaskSet], task_id: str) -> tuple[TaskSet, ...]:
    """Return the sets a task belongs to, in configuration order."""
    return tuple(one for one in sets if task_id in one.task_ids)


def set_allows(sets: Sequence[TaskSet], child_id: str, task_id: str) -> bool:
    """
    Return whether the task sets leave this task to this child.

    A task in no set is offered to everybody; a task in sets is offered when one
    of them is enabled and names the child (or names no child at all).
    """
    containing = sets_of_task(sets, task_id)
    if not containing:
        return True
    return any(
        one.enabled and (not one.child_ids or child_id in one.child_ids) for one in containing
    )

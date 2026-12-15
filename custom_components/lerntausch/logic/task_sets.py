"""
The **task sets** (Aufgabensätze) of an entry: the one way tasks reach a child.

A task set is a named group of tasks with two switches and its children:

    {"name": "Englisch Klasse 5", "enabled": true, "all_children": false,
     "child_ids": ["anna"], "match_grade": true,
     "task_ids": ["vocab-house", "vocab-tree"]}

It is stored as a config subentry of the type ``task_set`` -- the ``unique_id``
is the ``set_id`` -- exactly like a task or a rule. The coordinator copies the
configured sets into ``State.task_sets`` on every derive; they are **not**
written to the store (:func:`.models.state_to_json`).

Who gets which task (v0.16.0, :func:`set_reaches`), one rule:

* a child gets the tasks of the **enabled** sets ticked for it -- ``all_children``
  ticks a set for every child, also for a child added later;
* ``match_grade`` keeps only the tasks whose class fits the child (±1);
  switched off, the child gets every task of the set;
* the child's **exceptions** (``blocked_task_ids``) take single tasks away.

A task in no set reaches nobody. Only an entry without **any** set keeps the
old behaviour (every task for every child whose class fits), so a document of
runtime tasks without configuration still works; the migration of v0.16.0
puts the tasks of an existing entry into the set "Allgemein".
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
    "set_reaches",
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
ALL_CHILDREN_KEY = "all_children"
MATCH_GRADE_KEY = "match_grade"
_KEYS = (NAME_KEY, ENABLED_KEY, ALL_CHILDREN_KEY, CHILD_IDS_KEY, MATCH_GRADE_KEY, TASK_IDS_KEY)
MAX_SET_NAME_CHARS = 80


@dataclass(frozen=True)
class TaskSet:
    """One named group of tasks, switched on or off, for some or all children."""

    set_id: str
    name: str
    enabled: bool = True
    #: The children the set is ticked for (ignored when ``all_children``).
    child_ids: tuple[str, ...] = ()
    task_ids: tuple[str, ...] = ()
    #: Ticked for every child, also for one added later.
    all_children: bool = False
    #: Only the tasks whose class fits the child (±1).
    match_grade: bool = True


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
    child_ids = list(_names(mapping.get(CHILD_IDS_KEY), CHILD_IDS_KEY))
    # A set of v0.14/v0.15 has no ``all_children``: there an empty list meant "all".
    switches = {
        ENABLED_KEY: True,
        ALL_CHILDREN_KEY: not child_ids,
        MATCH_GRADE_KEY: True,
    }
    for key, default in switches.items():
        value = mapping.get(key, default)
        if not isinstance(value, bool):
            msg = f"{key}: expected true or false, got {value!r}"
            raise ValueError(msg)
        switches[key] = value
    return {
        NAME_KEY: _name(mapping.get(NAME_KEY)),
        **switches,
        CHILD_IDS_KEY: child_ids,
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
        all_children=bool(clean[ALL_CHILDREN_KEY]),
        match_grade=bool(clean[MATCH_GRADE_KEY]),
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
        ALL_CHILDREN_KEY: task_set.all_children,
        CHILD_IDS_KEY: list(task_set.child_ids),
        MATCH_GRADE_KEY: task_set.match_grade,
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


def set_reaches(task_set: TaskSet, child_id: str) -> bool:
    """Return whether an enabled set is ticked for this child."""
    return task_set.enabled and (task_set.all_children or child_id in task_set.child_ids)

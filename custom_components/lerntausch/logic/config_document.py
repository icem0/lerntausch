"""
The configuration document of a LernTausch entry.

**Q3** of ``docs/WORKINGPLAN.md`` §6 makes a *config subentry* the source of truth
for what an entry configures, while the stored ``State`` document keeps the
runtime data. This module owns the **document** that carries that configuration
out of an entry and back into one: its shape and its canonical JSON form. It is
Home-Assistant-free -- a subentry is handled as the ``(unique_id, data)`` pair
core's public ``ConfigSubentry`` attributes carry -- so the whole document is
unit-testable without an instance of Home Assistant (rule 1 and rule 5 of
``docs/WORKINGPLAN.md`` §5).

The JSON form is the canonical one::

    {
      "format": "lerntausch.config",
      "version": 1,
      "children": [
        {"child_id": "anna", "name": "Anna", "ha_user_id": "u-anna",
         "birth_year": 2015, "school_type": "gymnasium",
         "allowed_task_ids": ["math-7-4"], "allowed_topics": [],
         "blocked_task_ids": [], "blocked_topics": []}
      ],
      "tasks": [
        {"task_id": "math-7-4", "kind": "math",
         "payload": {"question": "7 + 4 = ?", "operands": [7, 4],
                     "operator": "+", "target": 11}}
      ],
      "rules": [
        {"rule_id": "garden", "privilege": "garden",
         "task_ids": ["math-7-4"], "max_attempts": 3,
         "expiry_minutes": 45, "lockout_minutes": 20,
         "require_approval": true}
      ]
    }

What the document carries is the **configuration** and nothing else:

* a **child** by its id, its name, its account, its birth year, its school type
  and the four task filters of **AP58** (``Q17`` of §13). Since v0.27.0 the
  **class** is in the document as well -- together with the school year it was
  set for, its anchor, so the class keeps counting up every 1 September on the
  machine that reads the document. A child that was configured by its birth
  year names no class and stays without both keys, which is what round-trips an
  older document unchanged;
* a **task** by its id, its kind and its payload -- the payload may carry the
  answer, because a task subentry is Settings-level config;
* a **rule** by its id, its privilege, the tasks it names, its three budgets and
  the ``require_approval`` switch of **AP59** (``Q18`` of §13).

What the document deliberately does **not** carry is the **runtime data**: the
open challenges, the recorded results, the unlocked privileges, the streaks, the
lockouts and the lockout counters. They are the child's progress, not the
configuration, and a fresh entry must not inherit another family's progress. The
**parent subentries**, the **reward subentries** and the **ChoreOps mappings**
are out of the first cut as well: they name accounts, entities and services of
*this* Home Assistant, so a document carrying them would point at things that do
not exist on the machine it is imported on. The **notify target** of a child is
left out for the same reason -- it names a notify service of this installation --
and the **account** of a child travels as it is: it is an id of the Home
Assistant the document was written on, so a family that moves to another machine
re-links its children there.

The document's **version** is what makes a later change recognisable: a document
whose version this module does not know is refused, never guessed.

The reading half -- what an import writes -- lives in
:mod:`custom_components.lerntausch.logic.config_document_import`, the CSV form
in :mod:`custom_components.lerntausch.logic.config_document_csv`.
"""

from __future__ import annotations

import json
from datetime import date
from typing import TYPE_CHECKING

from .children import (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BIRTH_YEAR_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    CHILD_ID_KEY,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    HA_USER_ID_KEY,
    NAME_KEY,
    SCHOOL_TYPE_KEY,
)
from .json_helpers import _as_mapping
from .rules import (
    EXPIRY_MINUTES_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    PRIVILEGE_KEY,
    REQUIRE_APPROVAL_KEY,
    RULE_ID_KEY,
    TASK_IDS_KEY,
)
from .school import school_year_start
from .task_sets import task_set_to_subentry
from .tasks import KIND_KEY, PAYLOAD_KEY, TASK_ID_KEY

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from .models import Child, Rule, Task
    from .task_sets import TaskSet

#: The name the document carries: a reader knows what it is before it reads it.
CONFIG_DOCUMENT_FORMAT = "lerntausch.config"
#: The version of the document this version of the integration reads.
CONFIG_DOCUMENT_VERSION = 1
#: The two forms a document travels in: the canonical JSON and the flat CSV.
FORMAT_JSON = "json"
FORMAT_CSV = "csv"
DOCUMENT_FORMATS: tuple[str, ...] = (FORMAT_JSON, FORMAT_CSV)

FORMAT_KEY = "format"
VERSION_KEY = "version"
CHILDREN_KEY = "children"
TASKS_KEY = "tasks"
RULES_KEY = "rules"
#: The task sets: written only when the entry has some, so older readers stay happy.
TASK_SETS_KEY = "task_sets"

#: The keys a document object may carry. Anything else is a typo, not a value.
DOCUMENT_KEYS: tuple[str, ...] = (
    FORMAT_KEY,
    VERSION_KEY,
    CHILDREN_KEY,
    TASKS_KEY,
    RULES_KEY,
    TASK_SETS_KEY,
)
#: The keys one child of the document may carry.
CHILD_ENTRY_KEYS: tuple[str, ...] = (
    CHILD_ID_KEY,
    NAME_KEY,
    HA_USER_ID_KEY,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    BIRTH_YEAR_KEY,
    SCHOOL_TYPE_KEY,
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
)
#: The keys one task of the document may carry.
TASK_ENTRY_KEYS: tuple[str, ...] = (TASK_ID_KEY, KIND_KEY, PAYLOAD_KEY)
#: The keys one rule of the document may carry.
RULE_ENTRY_KEYS: tuple[str, ...] = (
    RULE_ID_KEY,
    PRIVILEGE_KEY,
    TASK_IDS_KEY,
    MAX_ATTEMPTS_KEY,
    EXPIRY_MINUTES_KEY,
    LOCKOUT_MINUTES_KEY,
    REQUIRE_APPROVAL_KEY,
)

__all__ = [
    "CHILDREN_KEY",
    "CHILD_ENTRY_KEYS",
    "CHILD_ID_KEY",
    "CONFIG_DOCUMENT_FORMAT",
    "CONFIG_DOCUMENT_VERSION",
    "DOCUMENT_FORMATS",
    "DOCUMENT_KEYS",
    "FORMAT_CSV",
    "FORMAT_JSON",
    "FORMAT_KEY",
    "RULE_ENTRY_KEYS",
    "RULES_KEY",
    "TASKS_KEY",
    "TASK_ENTRY_KEYS",
    "VERSION_KEY",
    "document_format_of",
    "document_from_config",
    "document_from_json",
    "document_to_json",
    "document_to_json_object",
]


def _child_entry(child: Child) -> dict[str, object]:
    """Return the document entry of one child: its config, without the runtime."""
    entry: dict[str, object] = {CHILD_ID_KEY: child.child_id, NAME_KEY: child.name}
    if child.ha_user_id is not None:
        entry[HA_USER_ID_KEY] = child.ha_user_id
    # The class travels with its anchor school year -- the pair is what counts
    # the class up every 1 September. Only a child whose settings named a class
    # has both keys: the class of a child that was configured by its birth year
    # or carried by a state document is derived, so it stays out and the
    # document round-trips the old way. The anchor is re-anchored to the
    # school year that runs today, which is the year the exported class is
    # read for.
    if child.grade_school_year is not None:
        entry[GRADE_KEY] = child.grade
        entry[GRADE_SCHOOL_YEAR_KEY] = school_year_start(date.today())
    if child.birth_year is not None:
        entry[BIRTH_YEAR_KEY] = child.birth_year
    if child.school_type is not None:
        entry[SCHOOL_TYPE_KEY] = child.school_type
    # A filter list that names nothing restricts nothing, so it stays out of the
    # document -- the same rule ``logic/children.py`` follows when it writes the
    # subentry back.
    for key, names in (
        (ALLOWED_TASK_IDS_KEY, child.allowed_task_ids),
        (ALLOWED_TOPICS_KEY, child.allowed_topics),
        (BLOCKED_TASK_IDS_KEY, child.blocked_task_ids),
        (BLOCKED_TOPICS_KEY, child.blocked_topics),
    ):
        if names:
            entry[key] = list(names)
    return entry


def _task_entry(task: Task) -> dict[str, object]:
    """Return the document entry of one task: its id, its kind and its payload."""
    return {
        TASK_ID_KEY: task.task_id,
        KIND_KEY: task.kind.value,
        PAYLOAD_KEY: dict(task.payload),
    }


def _rule_entry(rule: Rule, known: set[str]) -> dict[str, object] | None:
    """
    Return the document entry of one rule, or ``None`` when it names no task.

    A rule only makes sense against the tasks it names, and an import refuses a
    rule that names a task nobody knows. A rule that names a task the document
    does not carry is therefore repaired the way the coordinator repairs it
    (``logic/rules_reconcile.py``): the unknown ids are dropped, and a rule left
    without any is left out of the document altogether.
    """
    task_ids = [task_id for task_id in rule.task_ids if task_id in known]
    if not task_ids:
        return None
    return {
        RULE_ID_KEY: rule.rule_id,
        PRIVILEGE_KEY: rule.privilege,
        TASK_IDS_KEY: task_ids,
        MAX_ATTEMPTS_KEY: rule.max_attempts,
        EXPIRY_MINUTES_KEY: rule.expiry_minutes,
        LOCKOUT_MINUTES_KEY: rule.lockout_minutes,
        REQUIRE_APPROVAL_KEY: rule.require_approval,
    }


def document_from_config(
    children: Iterable[Child],
    tasks: Iterable[Task],
    rules: Iterable[Rule],
    task_sets: Iterable[TaskSet] = (),
) -> dict[str, object]:
    """
    Return the configuration document of the given children, tasks and rules.

    The task sets join as ``task_sets`` when there are any (JSON form only).

    The three collections are the **configuration** -- the children, the tasks
    and the rules an entry configures. Everything the models carry besides that
    (the privileges the workflow unlocked, the streak, the lockout) is runtime
    data and stays out of the document. The **class** is config since v0.27.0,
    but a class that was only **derived** -- from the birth year or from a
    state document -- names no anchor and is left out, so the reader derives it
    again.
    """
    task_list = tuple(tasks)
    known = {task.task_id for task in task_list}
    entries = [_rule_entry(rule, known) for rule in rules]
    document: dict[str, object] = {
        FORMAT_KEY: CONFIG_DOCUMENT_FORMAT,
        VERSION_KEY: CONFIG_DOCUMENT_VERSION,
        CHILDREN_KEY: [_child_entry(child) for child in children],
        TASKS_KEY: [_task_entry(task) for task in task_list],
        RULES_KEY: [entry for entry in entries if entry is not None],
    }
    sets = [{"set_id": one.set_id, **task_set_to_subentry(one)} for one in task_sets]
    if sets:
        document[TASK_SETS_KEY] = sets
    return document


def document_to_json(document: Mapping[str, object]) -> str:
    """Return the canonical JSON text of a configuration document."""
    try:
        return json.dumps(document, ensure_ascii=False, indent=2)
    except (TypeError, ValueError) as err:
        msg = f"config document: the document holds data that is not plain JSON: {err}"
        raise ValueError(msg) from err


def _plain_json(value: object, label: str) -> None:
    """
    Refuse a value that plain JSON cannot carry (a tuple, a set, a timestamp).

    The check is stricter than ``json.dumps``, which would turn a tuple into an
    array and would refuse a set: the document that leaves the integration is
    the document the entry configures, so a value that is not plain JSON data
    is refused instead of quietly changed.
    """
    if value is None or isinstance(value, (bool, int, float, str)):
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _plain_json(item, f"{label}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                msg = f"{label}: expected a string key, got {type(key).__name__}"
                raise ValueError(msg)
            _plain_json(item, f"{label}[{key!r}]")
        return
    msg = f"{label}: only plain JSON data is allowed, got {type(value).__name__}"
    raise ValueError(msg)


def document_to_json_object(document: Mapping[str, object]) -> dict[str, object]:
    """
    Return the document as plain JSON data: a JSON object with plain values.

    The response of a service call is JSON (core's ``ServiceResponse`` is a
    JSON object), so a document holding a tuple, a set or a timestamp would
    break the JSON encoder of the caller. Such a document is refused here with
    a ``ValueError``.
    """
    _plain_json(document, "config document")
    return dict(document)


def document_from_json(text: str) -> dict[str, object]:
    """Return the configuration document of a JSON text, or raise ``ValueError``."""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        msg = f"config document: invalid JSON: {exc}"
        raise ValueError(msg) from exc
    return _as_mapping(parsed, "config document")


def document_format_of(text: str) -> str:
    """
    Return the form a document text is written in: ``json`` or ``csv``.

    The JSON document is an object, so it starts with a brace; everything else
    is the flat CSV form. The guess is only used when a caller names no form --
    a caller that knows may say which one it means.
    """
    return FORMAT_JSON if text.lstrip().startswith("{") else FORMAT_CSV

"""
The import plan of a configuration document.

The reading half of the document lives in
:mod:`custom_components.lerntausch.logic.config_document`; this module is the
writing half: it turns a document into the **config subentries** an import
lays down. It is pure -- it plans, it does not write -- so the whole decision
"what does this document do to the entry?" is unit-testable without Home
Assistant.

Three rules decide the plan:

* **The whole document is checked before anything is written.** Every child,
  task and rule is validated through the same validators the config flows use
  (``logic/children.py``, ``logic/tasks.py``, ``logic/rules.py``), so a
  malformed document is refused as a whole and never applied in part.
* **A rule names its tasks by id, and the ids have to resolve.** They resolve
  against the tasks the document carries and against the tasks the entry
  already configures. A rule naming an id nobody knows is refused with a
  precise error instead of being imported with a dangling reference.
* **An import merges, and the merged configuration has to stay loadable.** Two
  children may not share an account -- the rights model resolves an account to
  exactly one child -- and two rules may not unlock the same privilege, because
  the coordinator refuses such an entry. Both clashes are therefore refused
  here, before the first write.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .children import (
    CHILD_ID_KEY,
    HA_USER_ID_KEY,
    child_from_subentry,
    normalise_child_data,
)
from .config_document import (
    CHILD_ENTRY_KEYS,
    CHILDREN_KEY,
    CONFIG_DOCUMENT_FORMAT,
    CONFIG_DOCUMENT_VERSION,
    DOCUMENT_KEYS,
    FORMAT_KEY,
    PRIVILEGE_KEY,
    RULE_ENTRY_KEYS,
    RULE_ID_KEY,
    RULES_KEY,
    TASK_ENTRY_KEYS,
    TASK_ID_KEY,
    TASK_IDS_KEY,
    TASK_SETS_KEY,
    TASKS_KEY,
    VERSION_KEY,
)
from .json_helpers import _as_mapping, _require_unique
from .rules import normalise_rule_data, rule_from_subentry
from .task_sets import normalise_task_set_data
from .tasks import normalise_task_data, task_from_subentry
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["ConfigPlan", "ExistingConfig", "plan_import"]


@dataclass(frozen=True)
class ExistingConfig:
    """
    What the entry configures already: the ids, accounts and privileges in use.

    An import **merges**: a subentry the document names is updated, one it does
    not name stays as it is. The merged configuration therefore has to stay
    loadable -- two children may not share an account and two rules may not
    unlock the same privilege, because the coordinator refuses such an entry.
    These three maps are what the merge is checked against.
    """

    task_ids: frozenset[str] = frozenset()
    child_accounts: dict[str, str] = field(default_factory=dict)
    rule_privileges: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ConfigPlan:
    """
    The subentries an import writes: the ``unique_id`` and the data of each one.

    The data is the config subentry data the entry stores, already validated --
    so a plan that exists is a plan the coordinator can read back.
    """

    children: tuple[tuple[str, dict[str, object]], ...] = ()
    tasks: tuple[tuple[str, dict[str, object]], ...] = ()
    rules: tuple[tuple[str, dict[str, object]], ...] = ()
    task_sets: tuple[tuple[str, dict[str, object]], ...] = ()


def _entries(document: Mapping[str, object], key: str) -> list[object]:
    """Return the list one key of the document holds, empty when it is absent."""
    value = document.get(key, [])
    if value is None:
        return []
    if not isinstance(value, list):
        msg = f"config document: {key} must be a list, got {type(value).__name__}"
        raise ValueError(msg)
    return list(value)


def _check_document(document: Mapping[str, object]) -> None:
    """Check the frame of a document: its format, its version and its keys."""
    unknown = sorted(key for key in document if key not in DOCUMENT_KEYS)
    if unknown:
        msg = f"config document: unknown keys {unknown}"
        raise ValueError(msg)
    fmt = document.get(FORMAT_KEY)
    if fmt != CONFIG_DOCUMENT_FORMAT:
        msg = f"config document: expected the format {CONFIG_DOCUMENT_FORMAT!r}, got {fmt!r}"
        raise ValueError(msg)
    version = document.get(VERSION_KEY)
    if isinstance(version, bool) or not isinstance(version, int):
        msg = f"config document: expected a version number, got {version!r}"
        raise ValueError(msg)
    if version != CONFIG_DOCUMENT_VERSION:
        msg = (
            f"config document: unsupported version {version}; "
            f"this version reads version {CONFIG_DOCUMENT_VERSION}"
        )
        raise ValueError(msg)


def _check_keys(entry: Mapping[str, object], allowed: tuple[str, ...], label: str) -> None:
    """Refuse an entry that carries a key the document does not know."""
    unknown = sorted(key for key in entry if key not in allowed)
    if unknown:
        msg = f"{label}: unknown keys {unknown}"
        raise ValueError(msg)


def _data_of(entry: Mapping[str, object], id_key: str) -> dict[str, object]:
    """Return the entry's data without its id, which is the subentry's unique_id."""
    return {key: value for key, value in entry.items() if key != id_key}


def _plan_children(
    entries: list[object],
    existing: ExistingConfig,
) -> tuple[tuple[str, dict[str, object]], ...]:
    """
    Return the child subentries an import writes, validated and clash-free.

    Two children may not share an account: the rights model resolves an account
    to exactly one child, so a document that would give the same account to two
    children is refused -- also when the account belongs to a child the document
    does not name.
    """
    planned: list[tuple[str, dict[str, object]]] = []
    for entry in entries:
        mapping = _as_mapping(entry, "config document child")
        _check_keys(mapping, CHILD_ENTRY_KEYS, "config document child")
        child_id = validate_text(mapping.get(CHILD_ID_KEY), "config document child id")
        try:
            data = normalise_child_data(_data_of(mapping, CHILD_ID_KEY))
            child_from_subentry(child_id, data)
        except ValueError as err:
            msg = f"config document child {child_id!r}: {err}"
            raise ValueError(msg) from err
        planned.append((child_id, data))
    _require_unique("config document child id", tuple(child_id for child_id, _ in planned))
    accounts = {
        account: child_id
        for child_id, account in existing.child_accounts.items()
        if child_id not in {one for one, _ in planned}
    }
    for child_id, data in planned:
        account = data.get(HA_USER_ID_KEY)
        if not isinstance(account, str):
            continue
        holder = accounts.get(account)
        if holder is not None and holder != child_id:
            msg = (
                f"config document child {child_id!r}: the account {account!r} "
                f"belongs to the child {holder!r} already"
            )
            raise ValueError(msg)
        accounts[account] = child_id
    return tuple(planned)


def _plan_tasks(entries: list[object]) -> tuple[tuple[str, dict[str, object]], ...]:
    """Return the task subentries an import writes, validated."""
    planned: list[tuple[str, dict[str, object]]] = []
    for entry in entries:
        mapping = _as_mapping(entry, "config document task")
        _check_keys(mapping, TASK_ENTRY_KEYS, "config document task")
        task_id = validate_text(mapping.get(TASK_ID_KEY), "config document task id")
        try:
            data = normalise_task_data(_data_of(mapping, TASK_ID_KEY))
            task_from_subentry(task_id, data)
        except ValueError as err:
            msg = f"config document task {task_id!r}: {err}"
            raise ValueError(msg) from err
        planned.append((task_id, data))
    _require_unique("config document task id", tuple(task_id for task_id, _ in planned))
    return tuple(planned)


def _plan_rules(
    entries: list[object],
    existing: ExistingConfig,
    known_task_ids: set[str],
) -> tuple[tuple[str, dict[str, object]], ...]:
    """
    Return the rule subentries an import writes, validated and resolvable.

    A rule names its tasks by id, so the ids have to resolve: against the tasks
    the document carries and against the tasks the entry already configures.
    A rule naming an id nobody knows is refused with a precise error instead of
    being imported with a dangling reference. Two rules may not unlock the same
    privilege either -- the coordinator refuses such an entry.
    """
    planned: list[tuple[str, dict[str, object]]] = []
    for entry in entries:
        mapping = _as_mapping(entry, "config document rule")
        _check_keys(mapping, RULE_ENTRY_KEYS, "config document rule")
        rule_id = validate_text(mapping.get(RULE_ID_KEY), "config document rule id")
        try:
            data = normalise_rule_data(_data_of(mapping, RULE_ID_KEY))
            rule_from_subentry(rule_id, data)
        except ValueError as err:
            msg = f"config document rule {rule_id!r}: {err}"
            raise ValueError(msg) from err
        named = [task_id for task_id in data[TASK_IDS_KEY] if task_id not in known_task_ids]
        if named:
            known = ", ".join(sorted(known_task_ids)) or "none"
            msg = (
                f"config document rule {rule_id!r}: unknown task id(s) {named}; "
                f"the document and the entry know: {known}"
            )
            raise ValueError(msg)
        planned.append((rule_id, data))
    _require_unique("config document rule id", tuple(rule_id for rule_id, _ in planned))
    privileges = {
        privilege: rule_id
        for rule_id, privilege in existing.rule_privileges.items()
        if rule_id not in {one for one, _ in planned}
    }
    for rule_id, data in planned:
        privilege = str(data[PRIVILEGE_KEY])
        holder = privileges.get(privilege)
        if holder is not None and holder != rule_id:
            msg = (
                f"config document rule {rule_id!r}: the privilege {privilege!r} "
                f"belongs to the rule {holder!r} already"
            )
            raise ValueError(msg)
        privileges[privilege] = rule_id
    return tuple(planned)


def _plan_task_sets(
    entries: list[object], task_ids: set[str]
) -> tuple[tuple[str, dict[str, object]], ...]:
    """Plan the task sets; a task the merged configuration does not know is left out."""
    planned: list[tuple[str, dict[str, object]]] = []
    for index, entry in enumerate(entries):
        mapping = dict(_as_mapping(entry, f"task_sets[{index}]"))
        set_id = validate_text(mapping.pop("set_id", None), f"task_sets[{index}].set_id")
        data = normalise_task_set_data(mapping)
        members = data["task_ids"]
        kept = [one for one in members if one in task_ids] if isinstance(members, list) else []
        data["task_ids"] = kept
        planned.append((set_id, data))
    _require_unique("task_sets set_id", tuple(set_id for set_id, _ in planned))
    return tuple(planned)


def plan_import(
    document: Mapping[str, object],
    existing: ExistingConfig | None = None,
) -> ConfigPlan:
    """
    Return the subentries an import of ``document`` writes.

    The whole document is checked **before** anything is written: a malformed
    document is refused as a whole, never applied in part. ``existing`` says
    what the entry configures already -- an import merges, so the merged
    configuration has to stay loadable (no account twice, no privilege twice).
    """
    known = existing if existing is not None else ExistingConfig()
    _check_document(document)
    tasks = _plan_tasks(_entries(document, TASKS_KEY))
    task_ids = {task_id for task_id, _ in tasks} | set(known.task_ids)
    return ConfigPlan(
        children=_plan_children(_entries(document, CHILDREN_KEY), known),
        tasks=tasks,
        rules=_plan_rules(_entries(document, RULES_KEY), known, task_ids),
        task_sets=_plan_task_sets(_entries(document, TASK_SETS_KEY), task_ids),
    )

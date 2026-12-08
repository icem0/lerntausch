"""
The config-entry derivation of the LernTausch coordinator (AP42).

The coordinator owns the state of an entry, but **what the entry configures**
lives in its config subentries: the children, the tasks and the rules. These
helpers read them through core's public ``ConfigSubentry`` attributes and hand
the result to the logic layer, which knows the shapes.

They live in their own module because ``coordinator.py`` had grown past the
repository's 400-line budget.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .const import MIN_GRADE
from .logic import (
    CHILD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Child,
    Rule,
    State,
    Task,
    children_from_subentries,
    normalise_options,
    rules_from_subentries,
    tasks_from_subentries,
)
from .notify_targets import without_notify_service

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

__all__ = [
    "children_from_entry",
    "configured_children",
    "configured_rules",
    "configured_tasks",
    "options_from_entry",
]


def children_from_entry(entry: ConfigEntry) -> tuple[Child, ...]:
    """Build validated seed children from a config entry's display names."""
    data = getattr(entry, "data", None) or {}
    names = data.get("children", []) if isinstance(data, Mapping) else []
    if not isinstance(names, list):
        return ()
    seeded: list[Child] = []
    for index, name in enumerate(names):
        if isinstance(name, str) and name.strip():
            seeded.append(Child(child_id=f"c{index}", name=name.strip(), grade=MIN_GRADE))
    return tuple(seeded)


def configured_children(
    entry: ConfigEntry,
    state: State | None = None,
) -> tuple[Child, ...] | None:
    """
    Return the children an entry's ``child`` subentries declare, or ``None``.

    ``None`` means the entry has **no** child subentries at all -- the AP07/AP14
    shape, where ``entry.data`` stays authoritative -- so seeding old entries keeps
    working. Otherwise every subentry is read through core's public ``ConfigSubentry``
    attributes (``unique_id`` plus ``data``) and handed to the logic layer together
    with ``state``, which only contributes the runtime data of a still-configured
    child (its lockout, the privileges the workflow unlocked).

    The notify target of a child (``notify_service``, AP35/F8) is stripped before
    the data reaches the logic layer: the model knows the person's data only and
    refuses every other key.
    """
    subentries = entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple(
        (subentry.unique_id, without_notify_service(subentry.data))
        for subentry in subentries
    )
    return children_from_subentries(pairs, state)


def configured_tasks(entry: ConfigEntry) -> tuple[Task, ...] | None:
    """
    Return the tasks an entry's ``task`` subentries configure, or ``None``.

    ``None`` again means "this entry names no task subentries at all", which keeps
    the AP07 shape for that half of the document. A task is whole config -- the
    AP02 ``Task`` has no runtime half -- so the subentry wins outright and no
    stored task is consulted here; which *stored* tasks an open challenge or a
    recorded result still needs is a decision
    :func:`logic.rules.reconcile_tasks_and_rules` makes jointly with the rules.
    """
    subentries = entry.get_subentries_of_type(TASK_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return tasks_from_subentries(pairs)


def configured_rules(
    entry: ConfigEntry,
    state: State | None = None,
    options: object = None,
) -> tuple[Rule, ...] | None:
    """
    Return the rules an entry's ``rule`` subentries configure, or ``None``.

    ``state`` supplies the budgets of the rules that are still configured and
    ``options`` the entry knobs that fill a budget no rule names -- **Q4**'s
    fallback chain subentry → stored rule → entry options → ``const.py``, which
    :func:`logic.rules.rule_from_subentry` applies. Nothing here clamps a value.
    """
    subentries = entry.get_subentries_of_type(RULE_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return rules_from_subentries(pairs, state, options)


def options_from_entry(entry: ConfigEntry) -> dict[str, object]:
    """Return the normalised options a config entry carries, defaults filling in."""
    return normalise_options(getattr(entry, "options", None))



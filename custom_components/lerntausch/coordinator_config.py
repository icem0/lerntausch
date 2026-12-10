"""
The config-entry derivation of the LernTausch coordinator (AP42, parents AP55).

The coordinator owns the state of an entry, but **what the entry configures**
lives in its config subentries: the children, the tasks and the rules -- and,
since AP55, the **parents**. These helpers read them through core's public
``ConfigSubentry`` attributes and hand the result to the logic layer, which
knows the shapes.

They live in their own module because ``coordinator.py`` had grown past the
repository's 400-line budget.

A ``parent`` subentry is *config* only: it names the account, the notify target
and the switches. The parent **role** stays what **Q14** of
``docs/WORKINGPLAN.md`` §13 says it is -- an admin account or an account the
entry names in ``entry.options["approvers"]`` -- so nothing here feeds the
rights registry; :func:`child_accounts_of` is only there to answer which
subentry contradicts **Q6** (a child is never a parent).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .const import MIN_GRADE, STORAGE_VERSION
from .flow_approvers import child_account_ids
from .logic import (
    CHILD_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Child,
    Parent,
    Reward,
    Rule,
    State,
    Task,
    children_from_subentries,
    normalise_options,
    reconcile_children,
    reconcile_tasks_and_rules,
    rules_from_subentries,
    tasks_from_subentries,
    usable_parents_from_subentries,
    usable_rewards_from_subentries,
)
from .notify_targets import without_notify_service

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

__all__ = [
    "child_account_ids",
    "children_from_entry",
    "configured_children",
    "configured_parents",
    "configured_rewards",
    "configured_rules",
    "configured_tasks",
    "derive_children",
    "derive_subentries",
    "derive_tasks_and_rules",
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


def configured_parents(entry: ConfigEntry) -> tuple[Parent, ...] | None:
    """
    Return the parents an entry's ``parent`` subentries configure, or ``None``.

    ``None`` again means "this entry names no parent subentry at all" -- the
    shape an entry has until the user adds one, so nothing is invented here.
    Otherwise every subentry is read through core's public ``ConfigSubentry``
    attributes (``unique_id`` plus ``data``) and handed to the logic layer,
    which validates the shape and refuses a duplicate account. An unusable
    subentry is dropped here rather than raising: the entry has to load, and the
    coordinator reports how many subentries it could not read.

    The subentry is *config*: it names the account, the parent's own notify
    target and the two switches. It grants no right and reaches no stored
    ``State``, so a ``Parent`` is never a model of the document (**Q3**).
    """
    subentries = entry.get_subentries_of_type(PARENT_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return usable_parents_from_subentries(pairs)


def configured_rewards(entry: ConfigEntry) -> tuple[Reward, ...] | None:
    """
    Return the rewards an entry's ``reward`` subentries configure, or ``None``.

    ``None`` again means "this entry names no reward subentry at all" -- the
    shape an entry has until the user adds one, so nothing is invented here.
    Otherwise every subentry is read through core's public ``ConfigSubentry``
    attributes (``unique_id`` plus ``data``) and handed to the logic layer,
    which validates the shape. A subentry the entry cannot make sense of is
    dropped rather than raising: the entry has to load, and the coordinator
    reports how many subentries it could not read.

    A reward is **config**, like a parent (**Q3**): it names the entity action
    a privilege causes and never reaches the stored ``State``.
    """
    subentries = entry.get_subentries_of_type(REWARD_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return usable_rewards_from_subentries(pairs)


def options_from_entry(entry: ConfigEntry) -> dict[str, object]:
    """Return the normalised options a config entry carries, defaults filling in."""
    return normalise_options(getattr(entry, "options", None))


def derive_children(state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
    """
    Return ``state`` with its children taken from ``entry``, plus repair notes.

    With child subentries they win (**Q3**): the stored document keeps only
    runtime data and a stored child without a subentry is dropped together with
    its runtime references. Without subentries the AP07 seeding from
    ``entry.data`` still fills an empty document and an already-populated one
    is left alone.
    """
    configured = configured_children(entry, state)
    if configured is None:
        if state.children:
            return state, ()
        return State(version=STORAGE_VERSION, children=children_from_entry(entry)), ()
    return reconcile_children(state, configured)


def derive_tasks_and_rules(
    state: State,
    entry: ConfigEntry,
    options: object,
) -> tuple[State, tuple[str, ...]]:
    """
    Return ``state`` with its tasks and rules taken from ``entry``, plus notes.

    A half with no subentries of its type passes ``None`` and therefore stays
    runtime data (rule 5 of §5), so the AP07 document of an entry that only
    configures children is untouched. The repair is joint -- a ``Rule`` only
    makes sense against the tasks it names -- so
    :func:`custom_components.lerntausch.logic.rules.reconcile_tasks_and_rules`
    drops a task nobody configures, prunes the challenges and results that
    referenced it and repairs a rule naming such a task, one note per step.
    """
    return reconcile_tasks_and_rules(
        state,
        configured_tasks(entry),
        configured_rules(entry, state, options),
    )


def derive_subentries(
    state: State,
    entry: ConfigEntry,
    options: object,
) -> tuple[State, tuple[str, ...]]:
    """Return ``state`` re-derived from every config subentry type, plus all notes."""
    derived, notes = derive_children(state, entry)
    derived, task_notes = derive_tasks_and_rules(derived, entry, options)
    return derived, notes + task_notes

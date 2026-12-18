"""
The config-entry derivation of the LernTausch coordinator (AP42, parents AP55).

The coordinator owns the state of an entry, but **what the entry configures**
lives in its config subentries (children, since AP55 parents) and, since
v0.19.0, in the content stored in the entry's data (tasks, sets, rules, ...).
``content_store.subentries_of`` reads both and hands the result on.

They live in their own module because ``coordinator.py`` had grown past the
repository's 400-line budget.

A ``parent`` subentry names the account, the notify target and the switches.
Its account is the parent: :func:`apply_parents` derives the rights registry
from the usable parent accounts (admins stay parents, a child's account is
never a parent). :func:`child_account_ids` answers which subentry contradicts
**Q6** (a child is never a parent).

Since **AP75** the entry may also carry ``choreops_link`` subentries: the mapping
of a child, a privilege and a parent into ChoreOps -- *config* as well, naming
ChoreOps' users, rewards and approvers and reaching no stored ``State``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .const import MIN_GRADE, NOTIFY_SERVICE_KEY, NOTIFY_TARGET_NONE, STORAGE_VERSION
from .content_store import subentries_of
from .flow_parent_accounts import child_account_ids
from .logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Child,
    ChoreOpsLink,
    ChoreOpsReward,
    Parent,
    Reward,
    Rule,
    State,
    Task,
    children_from_subentries,
    normalise_options,
    parent_account_ids,
    parent_conflicts,
    parent_notify_targets,
    parents_without_child_accounts,
    reconcile_children,
    reconcile_tasks_and_rules,
    rules_from_subentries,
    tasks_from_subentries,
    usable_choreops_links_from_subentries,
    usable_choreops_rewards_from_subentries,
    usable_parents_from_subentries,
    usable_rewards_from_subentries,
)
from .notify_targets import without_notify_service
from .subentry_ids import subentry_key
from .task_sets_config import derive_assignments, derive_exercises, derive_task_sets
from .ws_registry import set_approvers

if TYPE_CHECKING:
    from collections.abc import Sequence

    from homeassistant.config_entries import ConfigEntry

    from .coordinator import LernTauschCoordinator

__all__ = [
    "apply_choreops_links",
    "apply_parents",
    "child_account_ids",
    "children_from_entry",
    "configured_children",
    "configured_choreops_links",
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

    ``None`` means the entry has no child subentries (AP07/AP14 shape), where
    ``entry.data`` stays authoritative. Otherwise the subentries are handed to
    the logic layer together with ``state``, which contributes the runtime data
    (lockout, unlocked privileges) of a still-configured child.

    A notify target may belong to exactly one child (AP35/F8): a service shared
    by several children would let one device read a sibling's notes. A duplicate
    target is refused before the target is stripped away.
    """
    subentries = subentries_of(entry, CHILD_SUBENTRY_TYPE)
    if not subentries:
        return None
    targets: dict[str, str] = {}
    for subentry in subentries:
        target = subentry.data.get(NOTIFY_SERVICE_KEY)
        if not isinstance(target, str) or not target.strip() or target == NOTIFY_TARGET_NONE:
            continue
        if target in targets:
            raise ValueError(
                f"child subentry: notify target {target!r} already used by "
                f"child {targets[target]!r}"
            )
        targets[target] = str(subentry.unique_id)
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
    subentries = subentries_of(entry, TASK_SUBENTRY_TYPE)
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
    subentries = subentries_of(entry, RULE_SUBENTRY_TYPE)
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

    The subentry names the account, the parent's own notify target and the two
    switches. It reaches no stored ``State``, so a ``Parent`` is never a model
    of the document; the rights registry is derived from its account.
    """
    subentries = subentries_of(entry, PARENT_SUBENTRY_TYPE)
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
    """
    subentries = subentries_of(entry, REWARD_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple(
        (subentry_key(REWARD_SUBENTRY_TYPE, subentry.unique_id), subentry.data)
        for subentry in subentries
    )
    return usable_rewards_from_subentries(pairs)


def configured_choreops_rewards(
    entry: ConfigEntry,
) -> tuple[ChoreOpsReward, ...] | None:
    """
    Return the rewards an entry's ``choreops_reward`` subentries configure.

    ``None`` means "this entry names no such subentry at all" -- nothing is
    invented. Every subentry is read through core's public ``ConfigSubentry``
    attributes and handed to the logic layer, which validates the shape. A
    subentry the entry cannot make sense of is dropped rather than raising: the
    entry has to load, and the coordinator reports how many it could not read.
    """
    subentries = subentries_of(entry, CHOREOPS_REWARD_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple(
        (subentry_key(CHOREOPS_REWARD_SUBENTRY_TYPE, subentry.unique_id), subentry.data)
        for subentry in subentries
    )
    return usable_choreops_rewards_from_subentries(pairs)


def configured_choreops_links(entry: ConfigEntry) -> tuple[ChoreOpsLink, ...] | None:
    """
    Return the mappings an entry's ``choreops_link`` subentries configure.

    ``None`` again means "this entry names no mapping subentry at all" -- the
    shape an entry has until the user adds one, so nothing is invented here.
    Otherwise every subentry is read through core's public ``ConfigSubentry``
    attributes (``unique_id`` plus ``data``) and handed to the logic layer,
    which validates the shape. A subentry the entry cannot make sense of is
    dropped rather than raising: the entry has to load, and the coordinator
    reports how many subentries it could not read.
    """
    subentries = subentries_of(entry, CHOREOPS_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple(
        (subentry_key(CHOREOPS_SUBENTRY_TYPE, subentry.unique_id), subentry.data)
        for subentry in subentries
    )
    return usable_choreops_links_from_subentries(pairs)


def apply_choreops_links(
    entry: ConfigEntry,
    children: Sequence[str],
    privileges: Sequence[str],
) -> tuple[tuple[ChoreOpsLink, ...], tuple[str, ...]]:
    """
    Return the entry's ChoreOps mappings and the notes on them.

    A mapping whose child is not configured any more, or whose privilege no
    rule unlocks, is **reported** and never fixed: the entry has to load, and
    such a mapping would simply never fire. A subentry the entry cannot read
    at all is counted here, so it decides nothing.
    """
    configured = configured_choreops_links(entry)
    if configured is None:
        return (), ()
    known_children = set(children)
    known_privileges = set(privileges)
    issues = [
        f"choreops_child_unknown: {link.child_id}"
        for link in configured
        if link.child_id not in known_children
    ]
    issues += [
        f"choreops_privilege_unknown: {link.privilege}"
        for link in configured
        if link.privilege and link.privilege not in known_privileges
    ]
    unreadable = len(subentries_of(entry, CHOREOPS_SUBENTRY_TYPE)) - len(configured)
    if unreadable:
        issues.append(f"choreops_link_unreadable: {unreadable} subentries")
    return configured, tuple(issues)


async def apply_parents(
    coordinator: LernTauschCoordinator,
    entry: ConfigEntry,
) -> tuple[str, ...]:
    """
    Take the entry's ``parent`` subentries over and return the notes on them.

    Every usable parent account is a parent: the coordinator hands the kept
    accounts to the rights registry (:data:`ws_registry`), so each configured
    parent may approve -- admins stay parents as before. The registry is set on
    every setup and reload, including the empty list when no parent subentry is
    configured.

    The subentry also says how a parent is reached: the target in
    ``parent_targets`` and the switches in ``parents``. A child's account is
    never a parent and is dropped; :func:`parent_conflicts` reports it. An
    inconsistent subentry is **reported**, never fixed and never a crash -- an
    entry has to load. A subentry the entry cannot read at all is counted here,
    so it decides nothing.

    The work lives here so that ``coordinator.py`` stays under the repository's
    400-line budget.
    """
    configured = configured_parents(entry)
    if configured is None:
        coordinator.parents = ()
        coordinator.parent_targets = {}
        set_approvers(coordinator.hass, ())
        return ()
    children = child_account_ids(entry)
    kept = parents_without_child_accounts(configured, children)
    issues = list(parent_conflicts(configured, children))
    unreadable = len(subentries_of(entry, PARENT_SUBENTRY_TYPE)) - len(configured)
    if unreadable:
        issues.append(f"parent_subentry_unreadable: {unreadable} subentries")
    coordinator.parents = kept
    coordinator.parent_targets = parent_notify_targets(kept)
    set_approvers(coordinator.hass, parent_account_ids(kept))
    return tuple(issues)

def options_from_entry(entry: ConfigEntry) -> dict[str, object]:
    """Return the normalised options a config entry carries, defaults filling in."""
    return normalise_options(getattr(entry, "options", None))


def derive_children(state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
    """
    Return ``state`` with its children taken from ``entry``, plus repair notes.

    With child subentries they win: the stored document keeps only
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
    configures children is untouched. The repair is joint, so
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
    derived, set_notes = derive_task_sets(derived, entry)
    derived, exercise_notes = derive_exercises(derived, entry)
    derived, assignment_notes = derive_assignments(derived, entry)
    return derived, notes + task_notes + set_notes + exercise_notes + assignment_notes

"""
The rewards page of the config panel: "which solved task earns what".

Until December 2026 a reward took four forms under *Configure*: a **rule**
(the privilege and its tasks), an optional **entity reward**, a **ChoreOps
mapping** per child (which also wanted a privilege and a reward) and a
**ChoreOps reward** per privilege. The panel only *showed* them. This module
is what the panel writes instead, on one page and in one step:

* :func:`save_reward` -- one reward: its name (the privilege), the tasks that
  earn it, whether a parent confirms, and optionally the **ChoreOps reward**
  it books. It writes the ``rule`` subentry and the ``choreops_reward``
  subentry of that privilege together;
* :func:`delete_reward` -- the reward with everything that hangs on it;
* :func:`save_choreops_child` -- who a child is in ChoreOps and which ChoreOps
  approver confirms for it (a ``choreops_link`` without a reward pair);
* :func:`choreops_choices` -- the real names of the ChoreOps instances, so the
  panel offers dropdowns and nothing is typed.

The subentries stay the one source of truth: the forms under *Configure*
still show and change the same objects. Every write goes through the
subentry writer of the import (one update of the coordinator, a rollback of
every write when it fails), and every ChoreOps name is checked against what
ChoreOps itself exposes -- a name ChoreOps does not know is refused, never
stored.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from homeassistant.exceptions import ServiceValidationError

from .choreops_entities import choreops_catalog, choreops_entries, choreops_installed
from .config_import import SubentryWriter
from .logic import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    PARENT_APPROVERS_KEY,
    PRIVILEGE_KEY,
    REQUIRE_APPROVAL_KEY,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_IDS_KEY,
    TASK_SUBENTRY_TYPE,
    USER_NAME_KEY,
    normalise_choreops_link_data,
    normalise_choreops_reward_data,
    normalise_rule_data,
)
from .logic.choreops_link import REWARD_NAME_KEY
from .subentry_ids import subentry_key, subentry_unique_id

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.config_entries import ConfigSubentry

    from .coordinator import LernTauschCoordinator

__all__ = [
    "choreops_choices",
    "delete_reward",
    "save_choreops_child",
    "save_reward",
]


def choreops_choices(hass: HomeAssistant) -> dict[str, object]:
    """
    Return what the panel may offer from ChoreOps: its instances and their names.

    ``installed`` says whether ChoreOps is there at all; every instance carries
    the names of its users, its rewards and its approvers, read from the
    entities ChoreOps exposes (the same reading the forms under *Configure*
    use).
    """
    entries: list[dict[str, object]] = []
    for one in choreops_entries(hass):
        catalog = choreops_catalog(hass, one.entry_id)
        entries.append(
            {
                "entry_id": one.entry_id,
                "title": one.title,
                "users": list(catalog.users),
                "rewards": list(catalog.rewards),
                "approvers": list(catalog.approvers),
            },
        )
    return {"installed": choreops_installed(hass), "entries": entries}


def _refuse(text: str) -> ServiceValidationError:
    return ServiceValidationError(f"rewards: {text}")


def _by_key(entry: ConfigEntry, subentry_type: str, key: str) -> ConfigSubentry | None:
    """Return the subentry of a type named by ``key`` (prefixed id or not)."""
    for one in entry.get_subentries_of_type(subentry_type):
        if subentry_key(subentry_type, one.unique_id) == key:
            return one
    return None


def _rule_of(entry: ConfigEntry, privilege: str) -> ConfigSubentry | None:
    """Return the rule subentry that unlocks ``privilege``."""
    for one in entry.get_subentries_of_type(RULE_SUBENTRY_TYPE):
        if str(one.data.get(PRIVILEGE_KEY) or "") == privilege:
            return one
    return None


async def _commit(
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
        msg = f"{what} in the entry {entry.title!r} failed: {err}"
        raise _refuse(msg) from err


def _catalog_names(hass: HomeAssistant, entry_id: str, kind: str) -> tuple[str, ...]:
    """Return the names of one kind (users, rewards, approvers) of a ChoreOps entry."""
    if entry_id not in {one.entry_id for one in choreops_entries(hass)}:
        msg = f"there is no ChoreOps instance {entry_id!r}"
        raise _refuse(msg)
    catalog = choreops_catalog(hass, entry_id)
    names: tuple[str, ...] = getattr(catalog, kind)
    return names


def _check_name(name: str, offered: tuple[str, ...], stored: str | None, label: str) -> None:
    """Refuse a ChoreOps name the instance does not offer (a stored one stays fine)."""
    if name in offered or (stored is not None and name == stored):
        return
    known = ", ".join(offered) or "none"
    msg = f"ChoreOps does not know the {label} {name!r} (known: {known})"
    raise _refuse(msg)


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _write_rule(
    writer: SubentryWriter,
    entry: ConfigEntry,
    privilege: str,
    fields: Mapping[str, object],
) -> str:
    """Create or change the rule of ``privilege``; return its id."""
    task_ids = [str(one) for one in fields.get("task_ids") or []]
    known = {str(one.unique_id) for one in entry.get_subentries_of_type(TASK_SUBENTRY_TYPE)}
    unknown = [task_id for task_id in task_ids if task_id not in known]
    if unknown:
        msg = f"unknown tasks {unknown}"
        raise _refuse(msg)
    if not task_ids:
        msg = "a reward needs at least one task"
        raise _refuse(msg)
    rule = _rule_of(entry, privilege)
    current: dict[str, object] = dict(rule.data) if rule is not None else {PRIVILEGE_KEY: privilege}
    current[TASK_IDS_KEY] = list(dict.fromkeys(task_ids))
    approval = fields.get("require_approval")
    if isinstance(approval, bool):
        current[REQUIRE_APPROVAL_KEY] = approval
    elif rule is None:
        current[REQUIRE_APPROVAL_KEY] = True
    try:
        data = normalise_rule_data(current)
    except ValueError as err:
        raise _refuse(str(err)) from err
    if rule is not None:
        rule_id = str(rule.unique_id)
    else:
        rule_id = privilege
        taken = {str(one.unique_id) for one in entry.subentries.values()}
        if rule_id in taken:
            msg = f"the name {privilege!r} is already used by another object; choose another one"
            raise _refuse(msg)
    stored = {**data, TASK_IDS_KEY: list(task_ids)}
    writer.write(RULE_SUBENTRY_TYPE, rule_id, stored, privilege)
    return rule_id


def _write_choreops_reward(
    hass: HomeAssistant,
    writer: SubentryWriter,
    entry: ConfigEntry,
    privilege: str,
    fields: Mapping[str, object],
) -> str | None:
    """Create, change or drop the ChoreOps reward of ``privilege``."""
    existing = _by_key(entry, CHOREOPS_REWARD_SUBENTRY_TYPE, privilege)
    name = _text(fields.get("choreops_reward"))
    if not name:
        if existing is not None:
            writer.remove(CHOREOPS_REWARD_SUBENTRY_TYPE, str(existing.unique_id))
        return None
    entry_id = _text(fields.get("choreops_entry_id"))
    if not entry_id:
        entries = choreops_entries(hass)
        if len(entries) != 1:
            msg = "choose the ChoreOps instance of the reward"
            raise _refuse(msg)
        entry_id = entries[0].entry_id
    stored = existing.data if existing is not None else {}
    same = str(stored.get(CHOREOPS_ENTRY_ID_KEY) or "") == entry_id
    _check_name(
        name,
        _catalog_names(hass, entry_id, "rewards"),
        str(stored.get(REWARD_NAME_KEY) or "") if same else None,
        "reward",
    )
    try:
        data = normalise_choreops_reward_data(
            {
                PRIVILEGE_KEY: privilege,
                CHOREOPS_ENTRY_ID_KEY: entry_id,
                REWARD_NAME_KEY: name,
                COST_OVERRIDE_KEY: fields.get("cost_override"),
            },
        )
    except ValueError as err:
        raise _refuse(str(err)) from err
    unique_id = (
        str(existing.unique_id)
        if existing is not None
        else subentry_unique_id(CHOREOPS_REWARD_SUBENTRY_TYPE, privilege)
    )
    writer.write(CHOREOPS_REWARD_SUBENTRY_TYPE, unique_id, data, privilege)
    return name


async def save_reward(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """
    Create or change one reward: its tasks, its confirmation and its ChoreOps reward.

    The reward is named by its privilege; an existing one keeps its budgets
    (attempts, window, lockout). An empty ``choreops_reward`` drops the
    ChoreOps reward of the privilege; a ChoreOps name is checked against the
    instance before anything is written.
    """
    privilege = _text(fields.get("privilege"))
    if not privilege:
        msg = "a reward needs a name"
        raise _refuse(msg)
    writer = SubentryWriter(hass, entry)
    try:
        rule_id = _write_rule(writer, entry, privilege, fields)
        choreops = _write_choreops_reward(hass, writer, entry, privilege, fields)
    except ServiceValidationError:
        await writer.undo(coordinator)
        raise
    await _commit(writer, entry, coordinator, "saving the reward")
    return {"privilege": privilege, "rule_id": rule_id, "choreops_reward": choreops}


async def delete_reward(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    privilege: str,
) -> dict[str, object]:
    """Delete one reward: its rule, its entity action and its ChoreOps reward."""
    writer = SubentryWriter(hass, entry)
    removed = 0
    rule = _rule_of(entry, privilege)
    if rule is not None:
        removed += writer.remove(RULE_SUBENTRY_TYPE, str(rule.unique_id))
    for subentry_type in (REWARD_SUBENTRY_TYPE, CHOREOPS_REWARD_SUBENTRY_TYPE):
        existing = _by_key(entry, subentry_type, privilege)
        if existing is not None:
            removed += writer.remove(subentry_type, str(existing.unique_id))
    if not removed:
        msg = f"the entry {entry.title!r} has no reward {privilege!r}"
        raise _refuse(msg)
    # A ChoreOps mapping that named this privilege keeps the child's user and
    # approver; only the pair of the bridge goes.
    for link in entry.get_subentries_of_type(CHOREOPS_SUBENTRY_TYPE):
        if str(link.data.get(PRIVILEGE_KEY) or "") == privilege:
            data = {**link.data, PRIVILEGE_KEY: None, REWARD_NAME_KEY: None}
            writer.write(CHOREOPS_SUBENTRY_TYPE, str(link.unique_id), data, link.title)
    await _commit(writer, entry, coordinator, "deleting the reward")
    return {"privilege": privilege}


async def save_choreops_child(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """
    Say who a child is in ChoreOps and which approver confirms for it.

    An empty ``user_name`` disconnects the child (its mapping is removed). A
    mapping of the same ChoreOps instance keeps what the form under
    *Configure* added (the bridge pair, the cost, the bonus, the approvers per
    parent); a move to another instance drops them, since those names belong to
    the old one.
    """
    child_id = _text(fields.get("child_id"))
    child = next((one for one in coordinator.state.children if one.child_id == child_id), None)
    if child is None:
        msg = f"unknown child {child_id!r}"
        raise _refuse(msg)
    writer = SubentryWriter(hass, entry)
    existing = _by_key(entry, CHOREOPS_SUBENTRY_TYPE, child_id)
    user_name = _text(fields.get("user_name"))
    if not user_name:
        if existing is None:
            return {"child_id": child_id, "connected": False}
        writer.remove(CHOREOPS_SUBENTRY_TYPE, str(existing.unique_id))
        await _commit(writer, entry, coordinator, "disconnecting the child")
        return {"child_id": child_id, "connected": False}
    entry_id = _text(fields.get("choreops_entry_id"))
    if not entry_id:
        entries = choreops_entries(hass)
        if len(entries) != 1:
            msg = "choose the ChoreOps instance"
            raise _refuse(msg)
        entry_id = entries[0].entry_id
    stored: Mapping[str, object] = existing.data if existing is not None else {}
    same = str(stored.get(CHOREOPS_ENTRY_ID_KEY) or "") == entry_id
    _check_name(
        user_name,
        _catalog_names(hass, entry_id, "users"),
        str(stored.get(USER_NAME_KEY) or "") if same else None,
        "user",
    )
    approver = _text(fields.get("approver_name"))
    if approver:
        _check_name(
            approver,
            _catalog_names(hass, entry_id, "approvers"),
            str(stored.get(APPROVER_NAME_KEY) or "") if same else None,
            "approver",
        )
    kept = (
        {
            key: stored.get(key)
            for key in (PRIVILEGE_KEY, REWARD_NAME_KEY, COST_OVERRIDE_KEY, BONUS_NAME_KEY)
        }
        | {PARENT_APPROVERS_KEY: stored.get(PARENT_APPROVERS_KEY) or {}}
        if same
        else {}
    )
    try:
        data = normalise_choreops_link_data(
            {
                **kept,
                CHOREOPS_ENTRY_ID_KEY: entry_id,
                USER_NAME_KEY: user_name,
                APPROVER_NAME_KEY: approver or None,
            },
        )
    except ValueError as err:
        raise _refuse(str(err)) from err
    pairs = cast("tuple[tuple[str, str], ...]", data[PARENT_APPROVERS_KEY])
    data[PARENT_APPROVERS_KEY] = dict(pairs)
    unique_id = (
        str(existing.unique_id)
        if existing is not None
        else subentry_unique_id(CHOREOPS_SUBENTRY_TYPE, child_id)
    )
    writer.write(CHOREOPS_SUBENTRY_TYPE, unique_id, data, child.name)
    await _commit(writer, entry, coordinator, "connecting the child")
    return {"child_id": child_id, "connected": True, "user_name": user_name}

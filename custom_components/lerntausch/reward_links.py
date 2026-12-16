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
stored. The **approver** is the one exception: ChoreOps names none of them, so
the family's parent accounts are accepted (and offered) as the label ChoreOps
writes into its log.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from homeassistant.exceptions import ServiceValidationError

from .choreops_entities import choreops_catalog, choreops_entries, choreops_installed
from .config_import import SubentryWriter
from .flow_approvers import parent_names
from .logic import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    PARENT_APPROVERS_KEY,
    PRIVILEGE_KEY,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    USER_NAME_KEY,
    normalise_choreops_link_data,
    normalise_choreops_reward_data,
)
from .logic.choreops_link import REWARD_NAME_KEY
from .subentry_ids import subentry_key, subentry_unique_id

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.config_entries import ConfigSubentry

    from .coordinator import LernTauschCoordinator

__all__ = [
    "REWARD_DEF_SUBENTRY_TYPE",
    "choreops_choices",
    "reward_names",
    "write_reward_def",
    "delete_reward",
    "save_choreops_child",
    "save_reward",
]


async def choreops_choices(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, object]:
    """
    Return what the panel may offer from ChoreOps: its instances and their names.

    ``installed`` says whether ChoreOps is there at all; every instance carries
    the names of its users, its rewards and its approvers, read from the
    entities ChoreOps exposes (the same reading the forms under *Configure*
    use). The approvers of the family's **parents** are added: ChoreOps creates
    no approver entity, so without them the panel's approver dropdown stayed
    empty although the family has parents.
    """
    parents = await parent_names(hass, entry)
    entries: list[dict[str, object]] = []
    for one in choreops_entries(hass):
        catalog = choreops_catalog(hass, one.entry_id, parents)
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


#: Since v0.17.0 a reward stands on its own: a name, no tasks. An exercise
#: names it; the ChoreOps reward and the device action hang on the same name.
REWARD_DEF_SUBENTRY_TYPE = "reward_def"
REWARD_DEF_PREFIX = "belohnung:"


def reward_names(entry: ConfigEntry) -> list[str]:
    """Return the names of the rewards an entry defines, in order."""
    return [
        str(one.data.get("name") or "")
        for one in entry.get_subentries_of_type(REWARD_DEF_SUBENTRY_TYPE)
    ]


def _reward_def_of(entry: ConfigEntry, name: str) -> ConfigSubentry | None:
    for one in entry.get_subentries_of_type(REWARD_DEF_SUBENTRY_TYPE):
        if str(one.data.get("name") or "") == name:
            return one
    return None


def write_reward_def(writer: SubentryWriter, entry: ConfigEntry, name: str) -> str:
    """Create the reward ``name`` unless it exists; return its id."""
    existing = _reward_def_of(entry, name)
    if existing is not None:
        return str(existing.unique_id)
    if len(name) > 80:
        msg = "a reward name has at most 80 characters"
        raise _refuse(msg)
    unique_id = REWARD_DEF_PREFIX + name
    if unique_id in {str(one.unique_id) for one in entry.subentries.values()}:
        msg = f"the name {name!r} is already used; choose another one"
        raise _refuse(msg)
    writer.write(REWARD_DEF_SUBENTRY_TYPE, unique_id, {"name": name}, name)
    return unique_id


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
    Create or change one reward: its name and its ChoreOps reward (v0.17.0: no tasks).

    An empty ``choreops_reward`` drops the ChoreOps reward of the name; a
    ChoreOps name is checked against the instance before anything is written.
    Which tasks earn the reward is said by the exercises that name it.
    """
    privilege = _text(fields.get("privilege"))
    if not privilege:
        msg = "a reward needs a name"
        raise _refuse(msg)
    writer = SubentryWriter(hass, entry)
    try:
        rule_id = write_reward_def(writer, entry, privilege)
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
    own = _reward_def_of(entry, privilege)
    if own is not None:
        removed += writer.remove(REWARD_DEF_SUBENTRY_TYPE, str(own.unique_id))
    # An exercise that gave this reward keeps running, now without one.
    for one in entry.get_subentries_of_type("exercise"):
        if one.data.get("reward") == privilege:
            writer.write("exercise", str(one.unique_id), {**one.data, "reward": ""}, one.title)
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
        # ChoreOps creates no approver entity; the names of the family's
        # parents are the list the form offers, and a name is only the label
        # ChoreOps writes into its log (the rights check runs on the account).
        offered = (*_catalog_names(hass, entry_id, "approvers"), *await parent_names(hass, entry))
        _check_name(
            approver,
            offered,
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

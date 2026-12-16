"""
The children's ChoreOps connection on the rewards page of the panel.

The rewards page writes two things: the rewards themselves
(:mod:`custom_components.lerntausch.reward_links`) and, once per child, **who
that child is in ChoreOps and who may confirm for it**. This module is the
second one: it writes the ``choreops_link`` subentry whose ``unique_id`` is the
child (AP75).

What the form says:

* ``user_name`` -- the child's ChoreOps account. An empty one **disconnects**
  the child: its mapping is removed, and nothing of this child is booked in
  ChoreOps any more.
* ``approver_name`` -- the approver the mapping uses by default. ChoreOps takes
  the name as free text (it creates no approver entity), so the panel suggests
  the parent accounts of this Home Assistant and a name can be typed.
* ``parent_approvers`` -- the approver **per parent account**, as a mapping of
  the account to the ChoreOps name that stands in its name. That is how a
  family with more than one parent works: each one confirms under their own
  ChoreOps profile, and the bridge of AP76 asks ChoreOps in that name. A
  mapping without an entry for the deciding parent uses the default above.

The table is only **replaced** when the call names the key: a call that leaves
it out (the form under *Configure*, an older panel) keeps what is stored, and an
account whose name is empty has no approver of its own again. A child's account
is refused as a parent account -- a child is never a parent.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_entities import choreops_entries
from .config_import import SubentryWriter
from .logic import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    PARENT_APPROVERS_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    USER_NAME_KEY,
    normalise_choreops_link_data,
)
from .reward_links import (
    _by_key,
    _catalog_names,
    _check_name,
    _commit,
    _refuse,
    _text,
)
from .subentry_ids import subentry_unique_id

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["MAX_APPROVER_NAME", "save_choreops_child"]

#: The longest approver name ChoreOps is asked to write into its log.
MAX_APPROVER_NAME = 80


def _approver_name(value: object) -> str:
    """Return one approver name -- ChoreOps takes it as free text, up to the limit."""
    name = _text(value)
    if len(name) > MAX_APPROVER_NAME:
        msg = f"an approver name has at most {MAX_APPROVER_NAME} characters"
        raise _refuse(msg)
    return name


def _stored_table(stored: Mapping[str, object], same: bool) -> dict[str, str]:
    """Return the stored per-parent approvers a write keeps (a move drops them)."""
    if not same:
        # The names belong to the ChoreOps instance that is being left behind.
        return {}
    table = stored.get(PARENT_APPROVERS_KEY)
    return {str(one): str(name) for one, name in table.items()} if isinstance(table, dict) else {}


def _parent_approvers(
    fields: Mapping[str, object],
    stored: Mapping[str, object],
    same: bool,
    coordinator: LernTauschCoordinator,
) -> dict[str, str]:
    """
    Return the approvers per parent account that this write stores.

    A call that names ``parent_approvers`` **replaces** the table: an account
    left empty has no approver of its own again, which is how the panel's
    remove button takes one away. A call that leaves the key out keeps the
    stored one -- the form under *Configure* knows no per-parent approver.
    """
    if PARENT_APPROVERS_KEY not in fields:
        return _stored_table(stored, same)
    value = fields[PARENT_APPROVERS_KEY]
    if not isinstance(value, dict):
        msg = "the approvers of the parents come as a mapping of account to name"
        raise _refuse(msg)
    children = {one.ha_user_id for one in coordinator.state.children if one.ha_user_id}
    table: dict[str, str] = {}
    for account, name in value.items():
        account_id, approver = _text(account), _text(name)
        if not account_id or not approver:
            continue
        if account_id in children:
            msg = f"the account {account_id!r} belongs to a child: a child has no approver"
            raise _refuse(msg)
        table[account_id] = _approver_name(approver)
    return table


async def save_choreops_child(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """
    Say who a child is in ChoreOps and which approvers confirm for it.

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
        instances = choreops_entries(hass)
        if len(instances) != 1:
            msg = "choose the ChoreOps instance"
            raise _refuse(msg)
        entry_id = instances[0].entry_id
    stored: Mapping[str, object] = existing.data if existing is not None else {}
    same = str(stored.get(CHOREOPS_ENTRY_ID_KEY) or "") == entry_id
    _check_name(
        user_name,
        _catalog_names(hass, entry_id, "users"),
        str(stored.get(USER_NAME_KEY) or "") if same else None,
        "user",
    )
    # ChoreOps takes the approver as free text (it names no approver entity),
    # so the name is not checked against a list -- only that one is given.
    approver = _approver_name(fields.get(APPROVER_NAME_KEY))
    if not approver:
        msg = "choose or type the approver (a parent's name in ChoreOps)"
        raise _refuse(msg)
    kept = (
        {
            key: stored.get(key)
            for key in (PRIVILEGE_KEY, REWARD_NAME_KEY, COST_OVERRIDE_KEY, BONUS_NAME_KEY)
        }
        if same
        else {}
    )
    try:
        data = normalise_choreops_link_data(
            {
                **kept,
                CHOREOPS_ENTRY_ID_KEY: entry_id,
                USER_NAME_KEY: user_name,
                APPROVER_NAME_KEY: approver,
                PARENT_APPROVERS_KEY: _parent_approvers(fields, stored, same, coordinator),
            },
        )
    except ValueError as err:
        raise _refuse(str(err)) from err
    unique_id = (
        str(existing.unique_id)
        if existing is not None
        else subentry_unique_id(CHOREOPS_SUBENTRY_TYPE, child_id)
    )
    writer.write(CHOREOPS_SUBENTRY_TYPE, unique_id, data, child.name)
    await _commit(writer, entry, coordinator, "connecting the child")
    return {"child_id": child_id, "connected": True, "user_name": user_name}

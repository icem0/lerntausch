"""
The children's ChoreOps connection on the rewards page of the panel.

The rewards page writes two things: the rewards themselves
(:mod:`custom_components.lerntausch.reward_links`) and, once per child, **who
that child is in ChoreOps**. This module is the second one: it writes the
``choreops_link`` subentry whose ``unique_id`` is the child (AP75).

What the form says:

* ``user_name`` -- the child's ChoreOps account. An empty one **disconnects**
  the child: its mapping is removed, and nothing of this child is booked in
  ChoreOps any more.

There is **no approver** in it any more (AP101): the family does not write
down who may confirm, because the **parents of the entry** are the ones who
may -- every one of them, and each of them in their own name (the name of the
deciding account is what ChoreOps records). A mapping that was written before
still loads: its legacy approver keys are read and dropped.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_entities import choreops_entries
from .config_import import SubentryWriter
from .logic import (
    BONUS_NAME_KEY,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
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

__all__ = ["save_choreops_child"]


async def save_choreops_child(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """
    Say who a child is in ChoreOps -- and nothing else.

    An empty ``user_name`` disconnects the child (its mapping is removed). A
    mapping of the same ChoreOps instance keeps what the form under
    *Configure* added (the bridge pair, the cost, the bonus); a move to another
    instance drops them, since those names belong to the old one.

    **No approver is asked for** (AP101): the parents of the entry are the ones
    who may confirm, and each of them confirms in their own name.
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

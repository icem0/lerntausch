"""
The suggestions of the approver field on the rewards page (v0.18.6).

ChoreOps publishes no entity for an approver, so LernTausch cannot read the
names of the ChoreOps parents. The field is free text, and this module offers
what it can: the approvers ChoreOps does name, then the parent accounts of
Home Assistant.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_entities import choreops_catalog, choreops_entries

if TYPE_CHECKING:
    from collections.abc import Iterable

    from homeassistant import HomeAssistant

__all__ = ["approver_suggestions"]


async def approver_suggestions(
    hass: HomeAssistant,
    parent_accounts: Iterable[str],
) -> list[str]:
    """
    Return the names the approver field of the rewards page suggests (v0.18.6).

    ChoreOps publishes **no** entity for an approver (its sensors name the
    assignees and their rewards only), so the dropdown of v0.15.0 stayed empty
    in a real Home Assistant. ``approve_reward`` takes the ``approver_name`` as
    free text -- it is the name shown as "approved by"; the right to approve is
    checked on the Home Assistant account of the call. So the field is a text
    with suggestions: the approvers ChoreOps does name, then the names of the
    parent accounts of Home Assistant (administrators and the entry's parents).
    """
    names: list[str] = []
    for one in choreops_entries(hass):
        names.extend(choreops_catalog(hass, one.entry_id).approvers)
    parents = set(parent_accounts)
    try:
        users = await hass.auth.async_get_users()
    except Exception:  # noqa: BLE001 -- a suggestion never breaks the page
        users = []
    for user in users:
        if getattr(user, "system_generated", False) or not getattr(user, "is_active", True):
            continue
        if not (getattr(user, "is_admin", False) or user.id in parents):
            continue
        name = str(user.name or "").strip()
        if name:
            names.append(name)
    return list(dict.fromkeys(names))

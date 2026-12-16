"""
The suggestions of the approver fields on the rewards page (v0.18.6).

ChoreOps publishes no entity for an approver, so LernTausch cannot read the
names of the ChoreOps parents. The fields are free text, and this module offers
what it can: the approvers ChoreOps does name, then the parent accounts of
Home Assistant -- and, for the per-parent approver of a family with several
parents, those accounts **with their ids**, because the approver of a parent is
addressed by its account.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_entities import choreops_catalog, choreops_entries

if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import Any

    from homeassistant import HomeAssistant

__all__ = ["approver_suggestions", "parent_account_choices"]


async def _parent_users(
    hass: HomeAssistant,
    parent_accounts: Iterable[str],
    child_accounts: Iterable[str] = (),
) -> list[Any]:
    """
    Return the accounts that may hold the parent role.

    An administrator and an account the entry names as a parent -- never an
    account that belongs to one of the entry's children and never a system
    account. The list is read from Home Assistant every time, so an account
    created afterwards shows up without a restart.
    """
    parents = set(parent_accounts)
    children = {account for account in child_accounts if account}
    try:
        users = await hass.auth.async_get_users()
    except Exception:  # noqa: BLE001 -- a suggestion never breaks the page
        users = []
    return [
        user
        for user in users
        if not getattr(user, "system_generated", False)
        and getattr(user, "is_active", True)
        and user.id not in children
        and (getattr(user, "is_admin", False) or user.id in parents)
    ]


async def approver_suggestions(
    hass: HomeAssistant,
    parent_accounts: Iterable[str],
    child_accounts: Iterable[str] = (),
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
    for user in await _parent_users(hass, parent_accounts, child_accounts):
        name = str(getattr(user, "name", "") or "").strip()
        if name:
            names.append(name)
    return list(dict.fromkeys(names))


async def parent_account_choices(
    hass: HomeAssistant,
    parent_accounts: Iterable[str],
    child_accounts: Iterable[str] = (),
) -> list[dict[str, str]]:
    """
    Return the accounts the panel may name an approver **for**.

    The per-parent approver is stored by account, so a name alone is not
    enough: the panel needs the pair ``(account id, display name)`` to draw one
    row per parent and to write the right key. A single parent needs no row at
    all -- that is why the panel only offers these accounts when there is more
    than one.
    """
    return [
        {"user_id": user.id, "name": str(getattr(user, "name", "") or user.id).strip() or user.id}
        for user in await _parent_users(hass, parent_accounts, child_accounts)
    ]

"""
The account helpers of the parent form.

A parent is a Home Assistant account linked to the entry through a ``parent``
subentry. The form offers the accounts of this Home Assistant that are **not**
linked to one of the entry's children, and refuses a child account when it
arrives by another route (an import, or an account that became a child's
afterwards).

The list comes from core's public accessor (``hass.auth.async_get_users()``)
and the account label marks admins as parent accounts
(:func:`custom_components.lerntausch.flow_accounts.account_label`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .content_store import subentries_of
from .flow_accounts import account_label
from .logic import CHILD_SUBENTRY_TYPE, HA_USER_ID_KEY

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "child_account_ids",
    "parent_account_conflict",
    "parent_account_options",
]


def child_account_ids(entry: Any) -> tuple[str, ...]:
    """
    Return the account ids the entry's child subentries are linked to.

    A child's account belongs to the child: it is the account the child logs in
    with, and a child is **never** a parent. The parent form therefore offers
    the other accounts, and refuses a child's account
    (:func:`parent_account_conflict`).
    """
    if entry is None:
        return ()
    accounts: list[str] = []
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        account = str(subentry.data.get(HA_USER_ID_KEY) or "").strip()
        if account and account not in accounts:
            accounts.append(account)
    return tuple(accounts)


async def parent_account_options(hass: Any, entry: Any) -> list[tuple[str, str]]:
    """
    Return the ``(user id, account name)`` pairs the parent form offers.

    Every Home Assistant account that is **not** linked to a child of this
    entry: the children's own accounts are the accounts they log in with, the
    other ones are the parents'. An account without a name is labelled with its
    id, so the list never has an empty entry.
    """
    child_ids = set(child_account_ids(entry))
    users = await hass.auth.async_get_users()
    return [
        (user.id, account_label(user))
        for user in users
        if user.id not in child_ids
    ]


def parent_account_conflict(
    account: object,
    child_ids: Sequence[str],
) -> str | None:
    """
    Return the account id when ``account`` belongs to one of the entry's children.

    A child is never a parent: an account that is linked to a child subentry may
    not be used as a parent. The returned id is the one the form error names, so
    the user knows which account to unlink.
    """
    value = str(account or "").strip()
    children = {child for child in child_ids if child}
    if value and value in children:
        return value
    return None

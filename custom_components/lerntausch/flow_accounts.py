"""
The account helpers of the LernTausch forms (AP42).

The child form picks the **Home Assistant account** the child logs in with, and
the options form picks the **parent accounts**. Both need the account list of
this Home Assistant, with the names the user reads -- and the parents have to be
marked, because the child's name is taken from the account: a parent account
chosen by mistake would name the child "Admin" and enrol a parent as a child
(AP45).

The list comes from core's public accessor (``auth/__init__.py``:238) and the
parent check from the account's own ``is_admin`` (``auth/models.py``:92).
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "account_label",
    "account_options",
    "is_parent_account",
]


async def account_options(hass: Any) -> list[tuple[str, str]]:
    """
    Return the ``(user id, account name)`` pairs of the Home Assistant accounts.

    Core's public accessor (``auth/__init__.py``:238) lists the accounts; the
    dropdown shows their names, so the user picks "Ben" instead of copying an
    id. An account without a name is labelled with its id, so the list never
    has an empty entry.

    A **parent** account (one with admin rights) is labelled as such (AP45):
    the child's name is taken from the account, so a parent account chosen by
    mistake would name the child "Admin" -- and a parent could end up
    enrolled as a child. The flow refuses such an account outright.
    """
    users = await hass.auth.async_get_users()
    return [
        (user.id, account_label(user)) for user in users
    ]


def account_label(user: Any) -> str:
    """Return the label of an account: its name, marked when it is a parent one."""
    name = user.name or user.id
    if getattr(user, "is_admin", False):
        return f"{name} (Elternkonto)"
    return name


async def is_parent_account(hass: Any, user_id: str) -> bool:
    """
    Report whether the account ``user_id`` is a parent account (admin rights).

    Core's ``User.is_admin`` (``auth/models.py``:92) is a cached property over the
    admin group, so the check is the account's own.
    """
    users = await hass.auth.async_get_users()
    for user in users:
        if user.id == user_id:
            return bool(getattr(user, "is_admin", False))
    return False


"""
The approver accounts of the Options dialog.

**Q6** of ``docs/WORKINGPLAN.md`` §6 promised two ways to hold the parent
(privilege-holder) role: a Home Assistant account with ``is_admin`` **or** an
explicit approver list. The list existed in the code (``ws_registry.set_approvers``)
but nothing ever filled it -- so in practice only an admin could use the card.

This module owns the **form side** of that list:

* which accounts the dialog offers (every account that is **not** a child of the
  entry -- the children's accounts belong to the children, they are the accounts
  the children log in with);
* the dropdown that selects them;
* the check that refuses a child's account as an approver.

Why a dropdown and not a text field: core knows **no** ``user`` selector
(``helpers/selector.py`` has none), so the accounts are a ``SelectSelector``
whose options carry the real accounts -- the same pattern as the child's
account dropdown. The **multiple** selection is core's
``multiple=True`` on the plain ``DROPDOWN`` mode: ``SelectSelectorMode`` knows
``LIST`` and ``DROPDOWN`` only (``helpers/selector.py``:1961-1965), and the
frontend draws the chips. The submitted value is therefore a **list**, which is
what ``logic/options.py`` validates.

The list itself is stored in the entry's **options** (``approvers``): it is a
setting of the entry, and the Options dialog is where the user picks it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers import selector

from .content_store import subentries_of
from .flow_accounts import account_label
from .logic import CHILD_SUBENTRY_TYPE, HA_USER_ID_KEY

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "approver_conflict",
    "approver_options",
    "approvers_selector",
    "child_account_ids",
    "parent_names",
]


def child_account_ids(entry: Any) -> tuple[str, ...]:
    """
    Return the account ids the entry's child subentries are linked to.

    A child's account belongs to the child: it is the account the child logs in
    with, and a child is **never** a parent. The approver dialog
    therefore offers the other accounts, and the flow refuses a child's account
    (:func:`approver_conflict`).
    """
    if entry is None:
        return ()
    accounts: list[str] = []
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        account = str(subentry.data.get(HA_USER_ID_KEY) or "").strip()
        if account and account not in accounts:
            accounts.append(account)
    return tuple(accounts)


def _approver_label(user: Any) -> str:
    """
    Return the label of an account in the approver list.

    The same label the child's account dropdown uses: a parent account (an
    admin) is marked as such, so the user sees at once which accounts are
    parents anyway.
    """
    return account_label(user)


async def approver_options(hass: Any, entry: Any) -> list[tuple[str, str]]:
    """
    Return the ``(user id, account name)`` pairs the approver dialog offers.

    Every Home Assistant account that is **not** linked to a child of this
    entry: the children's own accounts are the accounts they log in with, the
    other ones are the parents'. An account without a name is labelled with its
    id, so the list never has an empty entry.

    The list is read from Home Assistant (``hass.auth.async_get_users()``, core's
    public accessor) every time the dialog is opened, so an account created
    afterwards shows up without a restart.
    """
    child_ids = set(child_account_ids(entry))
    users = await hass.auth.async_get_users()
    return [
        (user.id, _approver_label(user))
        for user in users
        if user.id not in child_ids
    ]


async def parent_names(hass: Any, entry: Any) -> tuple[str, ...]:
    """
    Return the display names of the accounts that may hold the parent role.

    It is the same list :func:`approver_options` offers, but as the bare name
    the ChoreOps services write into their log and notifications -- no
    "(Elternkonto)" suffix, because the value is stored verbatim.

    The ChoreOps mapping needs this list: ChoreOps creates **no entity for an
    approver**, so its public surface cannot enumerate the approvers. The
    parents of this Home Assistant are the accounts that may confirm anyway
    (ChoreOps checks the deciding Home Assistant account, not the name), and
    their names are the best list the form can offer. Without them the
    approver dropdown of the panel stayed empty although the family has
    parents.
    """
    child_ids = set(child_account_ids(entry))
    users = await hass.auth.async_get_users()
    names: list[str] = []
    for user in users:
        if user.id in child_ids:
            continue
        name = str(getattr(user, "name", "") or user.id).strip()
        if name and name not in names:
            names.append(name)
    return tuple(names)


def _options(
    values: Sequence[tuple[str, str]],
    current: Sequence[str] = (),
) -> list[selector.SelectOptionDict]:
    """
    Return the dropdown options of a **multiple** selection.

    A stored account that is not on the list any more (it was deleted) stays
    selectable, so re-saving the form does not silently drop it -- the same
    promise the child's account dropdown makes.
    """
    options: list[selector.SelectOptionDict] = [
        {"value": value, "label": label} for value, label in values
    ]
    known = {option["value"] for option in options}
    for value in current:
        if value and value not in known:
            options.append({"value": value, "label": value})
            known.add(value)
    return options


def approvers_selector(
    accounts: Sequence[tuple[str, str]] = (),
    current: Sequence[str] = (),
) -> selector.SelectSelector:
    """
    Return the dropdown of the accounts that hold the parent role.

    The mode is the plain ``DROPDOWN`` and the selection is **multiple** --
    core's own way to draw a chip selection (``helpers/selector.py``:1961-1965
    knows ``LIST`` and ``DROPDOWN`` only). The submitted value is a list of
    account ids, which ``logic/options.py`` validates.

    ``custom_value`` is **not** set: the accounts are known to Home Assistant,
    so the user picks them from the list instead of typing an id.
    """
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=_options(accounts, current),
            multiple=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def approver_conflict(
    approvers: object,
    child_ids: Sequence[str],
) -> str | None:
    """
    Return the account id that is both an approver and a child, if there is one.

    A child is never a parent: an account that is linked to a child
    subentry may not be named as an approver. The returned id is the one the
    form error names, so the user knows which account to remove.
    """
    if not isinstance(approvers, (list, tuple)):
        return None
    children = {account for account in child_ids if account}
    for approver in approvers:
        account = str(approver).strip()
        if account and account in children:
            return account
    return None

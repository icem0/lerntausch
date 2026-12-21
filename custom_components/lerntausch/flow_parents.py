"""
The parent form of LernTausch.

A ``parent`` **config subentry** names a parent's **account** and one
**switch** (does the parent get their own view). The subentry is also the
rights source: every configured parent account may approve -- there is no
separate approver list any more.

v1.1.0: the parent's **notify target** left the subentry. The new delivery
layer (:mod:`custom_components.lerntausch.notify`) holds its own table of
notify targets -- one per child, one per parent, none forced -- and the
parent subentry is now strictly the parent's **role** and their view
switch. A stored ``notify_service`` value from an older version is dropped
on the next save, and the new module starts from a clean slate.

What the form offers, and why:

* **the account** -- a dropdown of the accounts this Home Assistant knows,
  **minus** the accounts that belong to one of the entry's children: a child is
  never a parent. ``custom_value`` is **not** set, so an account is picked
  from the list instead of typed; a stored account stays selectable when it
  vanished.
* **the switches** -- a ``BooleanSelector``, the selector type core registers
  (``docs/config_ui.md`` §2.3, type ``boolean``). They decide *what* a parent
  is reached by, never *whether* one is a parent.

The account of a subentry that slipped through (an import, an account that
became a child's afterwards) is still refused:
:func:`custom_components.lerntausch.flow_parent_accounts.parent_account_conflict`
answers it with a stable form-error key (``flow_errors.py``), never a raw
Python message.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.config_entries import ConfigSubentryFlow
from homeassistant.helpers import selector

from .content_store import subentries_of
from .flow_errors import PARENT_SCOPE, FormError, form_errors
from .flow_parent_accounts import (
    child_account_ids,
    parent_account_conflict,
    parent_account_options,
)
from .flow_values import optional_text
from .logic import (
    HA_USER_ID_KEY,
    OWN_VIEW_KEY,
    PARENT_SUBENTRY_TYPE,
    normalise_parent_data,
    parent_from_subentry,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from homeassistant.config_entries import SubentryFlowResult

__all__ = [
    "LernTauschParentSubentryFlow",
    "parent_data_from_form",
    "parent_form_values",
    "parent_schema",
    "parent_target_conflict",
]

#: The switch labels the parent form offers. Their keys are the subentry's data
#: keys, so the labels of the logic layer's rejections map onto them
#: (``flow_errors.py``).
_SWITCHES: tuple[str, ...] = (OWN_VIEW_KEY,)


def _flag(value: object, label: str) -> bool:
    """Return a submitted switch as a ``bool``, refusing anything else."""
    if isinstance(value, bool):
        return value
    if value is None or value == "":
        return True
    msg = f"{label}: expected the switch on or off, got {value!r}"
    raise ValueError(msg)


def _options(
    values: Sequence[tuple[str, str]],
    current: str | None = None,
) -> list[selector.SelectOptionDict]:
    """Return the dropdown options for ``values``, keeping ``current`` selectable."""
    options: list[selector.SelectOptionDict] = [
        {"value": value, "label": label} for value, label in values
    ]
    known = {option["value"] for option in options}
    if current and current not in known:
        options.append({"value": current, "label": current})
    return options


def parent_schema(
    accounts: Sequence[tuple[str, str]] = (),
    current_account: str | None = None,
) -> probatio.Schema:
    """
    Return the form of one parent: account and the two switches.

    ``accounts`` are the accounts the parent may be -- every account of this
    Home Assistant that is **not** linked to one of the entry's children. A
    child's account is not offered, and a parent account is labelled as such.

    ``current_account`` is what a subentry carries today; it stays selectable,
    so re-saving a form does not silently drop an account that vanished.

    ``custom_value`` is not set on the account dropdown: the accounts are
    known to Home Assistant, so the user picks one.
    """
    return probatio.Schema(
        {
            probatio.Required(HA_USER_ID_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_options(accounts, current_account),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            probatio.Required(OWN_VIEW_KEY, default=True): selector.BooleanSelector(
                selector.BooleanSelectorConfig()
            ),
        }
    )


def parent_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """
    Convert one submitted parent form (or subentry mapping) to logic data.

    The account is trimmed and every switch becomes a real ``bool`` -- so what
    the logic layer validates is the same shape from the browser, from a
    reconfigure and from an imported document. A reconfigure form carries
    only what the user changed, so a key the form leaves out is left out here
    as well: :func:`normalise_parent_data` answers for the complete data, the
    subentry's own values included.
    """
    data: dict[str, object] = {}
    for key, value in user_input.items():
        if key == HA_USER_ID_KEY:
            data[key] = optional_text(value)
        elif key in _SWITCHES:
            data[key] = _flag(value, str(key))
        elif key == "notify_service":
            # v1.1.0: a leftover notify key is dropped silently -- the parent
            # subentry no longer carries one, and the new delivery layer reads
            # its own table.
            continue
        else:
            data[key] = value
    return data


def parent_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored parent subentry."""
    values: dict[str, object] = {HA_USER_ID_KEY: str(data.get(HA_USER_ID_KEY) or "")}
    for key in _SWITCHES:
        values[key] = bool(data.get(key, True))
    return values


def parent_target_conflict(
    account: str,
    entry: Any,
) -> str | None:
    """
    Return the account a parent subentry may not name, or ``None``.

    A child's account never holds the parent role:
    :func:`custom_components.lerntausch.flow_parent_accounts.parent_account_conflict`
    answers the conflict with the account, so the user knows which account to
    unlink.

    An account that is simply not on the dropdown any more is **not** a
    conflict: the flow keeps a stored account selectable, and Home Assistant
    reads the account list again whenever the form opens.
    """
    return parent_account_conflict(account, child_account_ids(entry))


class LernTauschParentSubentryFlow(ConfigSubentryFlow):
    """
    One parent as an editable subentry of the entry: add it, change it, remove it.

    The subentry is the configuration of a parent: its account holds the parent
    role, and the coordinator hands the accounts of all usable parent
    subentries to the rights registry. The subentry also carries the
    **switch** (whether the parent gets their own view). There is no separate
    switch for notifications: no target, no notification.

    The account is picked from the dropdown of the entry's **non-child**
    accounts, so a child's account is not offered -- and still refused when it
    arrives by another route (an import, an account that became a child's
    afterwards). The ``unique_id`` of the subentry **is** the account id, so a
    parent is addressable without ever typing an id and one account
    gets one subentry.
    """

    async def _account_name(self, user_id: str) -> str:
        """Return the name of the account ``user_id``, or the id when it has none."""
        users = await self.hass.auth.async_get_users()
        for user in users:
            if user.id == user_id:
                return user.name or user_id
        return user_id

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one parent and add it as a ``parent`` subentry of the entry."""
        entry = self._get_entry()
        schema = parent_schema(await parent_account_options(self.hass, entry))
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        try:
            submitted = parent_data_from_form(user_input)
            account = str(submitted.get(HA_USER_ID_KEY) or "")
            if not account:
                raise FormError(
                    "parent_account_required",
                    "parent: no account was chosen -- the parent is named by it",
                )
            if (child := parent_target_conflict(account, entry)) is not None:
                raise FormError(
                    "parent_is_child",
                    f"ha_user_id: the account {child} belongs to a child of this entry",
                )
            data = normalise_parent_data(submitted)
            parent_from_subentry(account, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(PARENT_SCOPE, err),
            )

        configured = {
            subentry.unique_id
            for subentry in subentries_of(entry, PARENT_SUBENTRY_TYPE)
        }
        if account in configured:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors={"base": "already_configured"},
            )
        return self.async_create_entry(
            title=await self._account_name(account),
            data=data,
            unique_id=account,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one parent subentry, keeping its ``unique_id`` (its account)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        schema = parent_schema(
            await parent_account_options(self.hass, entry),
            current_account=str(subentry.data.get(HA_USER_ID_KEY) or "") or None,
        )
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    parent_form_values(subentry.data),
                ),
            )

        merged = dict(subentry.data)
        try:
            merged.update(parent_data_from_form(user_input))
            account = str(merged.get(HA_USER_ID_KEY) or "")
            if not account:
                raise FormError(
                    "parent_account_required",
                    "parent: no account was chosen -- the parent is named by it",
                )
            if (child := parent_target_conflict(account, entry)) is not None:
                raise FormError(
                    "parent_is_child",
                    f"ha_user_id: the account {child} belongs to a child of this entry",
                )
            data = normalise_parent_data(merged)
            if account != str(subentry.unique_id or "") and account in {
                other.unique_id for other in subentries_of(entry, PARENT_SUBENTRY_TYPE)
            }:
                raise FormError(
                    "already_configured",
                    f"parent subentry unique_id: the account {account} has one already",
                )
            parent_from_subentry(subentry.unique_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    parent_form_values(subentry.data),
                ),
                errors=form_errors(PARENT_SCOPE, err),
            )
        return self.async_update_reload_and_abort(
            entry,
            subentry,
            data=data,
        )

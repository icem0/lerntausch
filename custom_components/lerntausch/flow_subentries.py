"""
The three config subentry flows of LernTausch.

The entry's children, tasks and rules are **config subentries** (core 2025.3+):
each one has its own flow, its own ``unique_id`` and its own translations. The
flows were in ``config_flow.py`` together with the entry flow, which grew past the
repository's 400-line budget; they live here now, and ``config_flow.py`` keeps
the entry flow (the class core loads by domain) and re-exports the three, so
``LernTauschConfigFlow.async_get_supported_subentry_types`` still finds them.

The three flows share the same shape: ``async_step_user`` adds a subentry,
``async_step_reconfigure`` edits one (keeping its ``unique_id``), and a rejection
is a **form error** with a stable key (``flow_errors.py``), never a raw Python
message.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigSubentryFlow

from .const import NOTIFY_SERVICE_KEY
from .content_store import subentries_of
from .flow_accounts import account_options, is_parent_account
from .flow_errors import (
    CHILD_SCOPE,
    FormError,
    form_errors,
)
from .flow_schemas import (
    child_data_from_form,
    child_form_values,
    split_notify_target,
)
from .flow_selectors import (
    child_schema,
)
from .logic import (
    BIRTH_YEAR_KEY,
    CHILD_SUBENTRY_TYPE,
    GRADE_KEY,
    HA_USER_ID_KEY,
    NAME_KEY,
    child_from_subentry,
    child_id_for,
    normalise_child_data,
)
from .notify.flow import notify_service_options
from .notify.targets import (
    notify_service_name,
    notify_target_error,
    notify_target_owner,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import SubentryFlowResult

def _without_key(submitted: dict[str, object], key: str) -> dict[str, object]:
    """Drop one form key: its value becomes the subentry's ``unique_id`` instead."""
    return {key_name: value for key_name, value in submitted.items() if key_name != key}


__all__ = ["LernTauschChildSubentryFlow"]


class LernTauschChildSubentryFlow(ConfigSubentryFlow):
    """
    One enrolled child as an editable subentry of the entry: add, change, remove.

    The form carries the **person's** data only: the Home Assistant
    **account** (a dropdown of the accounts this Home Assistant knows, labelled
    with their names), the **class** and its **birth year** and the **school
    type**. The class a parent types is the class of the current school year;
    the integration counts it up every 1 September (``logic/school.py``), so a
    child who changes school or started school unusually early gets the class
    the parent says and not one that was calculated. The **name** comes with
    the account and the **child id** is derived from that name -- so no id and
    no name are ever typed.

    An account that is not on the list may still be typed in (``custom_value``),
    so a newly created account can be linked right away; such an account has no
    name to take, so the child is named after the id.
    """

    async def _account_name(self, user_id: str) -> str:
        """
        Return the name of the account ``user_id``, or the id when it has none.

        The account is what names a child, so an empty one is refused:
        without an account there is no name and therefore no child id.
        """
        if not user_id:
            msg = "child: an account is required -- the name comes with it"
            raise ValueError(msg)
        users = await self.hass.auth.async_get_users()
        for user in users:
            if user.id == user_id:
                return user.name or user_id
        return user_id

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one child and add it as a ``child`` subentry of the entry."""
        schema = child_schema(
            await account_options(self.hass),
            notify_services=await notify_service_options(self.hass),
        )
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        entry = self._get_entry()
        try:
            submitted = child_data_from_form(user_input)
            if submitted.get(GRADE_KEY) is None and submitted.get(BIRTH_YEAR_KEY) is None:
                # Enrolling a child needs to say what class they are in: either
                # directly, or by the birth year the class is derived from.
                raise ValueError("class: a class or a birth year is required")
            account_id = str(submitted.get(HA_USER_ID_KEY) or "")
            if not account_id:
                raise ValueError("ha_user_id: an account is required")
            # A parent account may not become a child: the child's name
            # comes from the account, so a parent would be enrolled under their
            # own name and see the rotation as a child.
            if await is_parent_account(self.hass, account_id):
                raise ValueError("ha_user_id: the account is a parent account")
            name = await self._account_name(account_id)
            # The notify target of the child is a runtime key of the subentry:
            # the logic layer validates the shape of the data and knows the
            # person's data only, so it is taken out before the validation and
            # stored beside it (AP35/F8).
            person, target = split_notify_target(submitted)
            if (problem := notify_target_error(target)) is not None:
                raise ValueError(problem)
            # A target belongs to one child only (AP35/F8). Refuse a duplicate
            # as a form error instead of letting the reload crash on it.
            if (owner := notify_target_owner(entry, target)) is not None:
                raise FormError(
                    "notify_target_taken",
                    f"notify_service: {target!r} is already used by child {owner!r}",
                )
            data = normalise_child_data({**person, NAME_KEY: name})
            child_id = child_id_for(None, name)
            # The class is read the way the coordinator reads it, so a class
            # outside 1..12 or a birth year that would name no class is refused
            # here with a message the user can act on -- and never reaches a
            # subentry the coordinator could not class.
            child_from_subentry(child_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(CHILD_SCOPE, err),
            )

        configured = {
            subentry.unique_id
            for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE)
        }
        if child_id in configured:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors={"base": "already_enrolled"},
            )
        return self.async_create_entry(
            title=name,
            data={**data, NAME_KEY: name, NOTIFY_SERVICE_KEY: target},
            unique_id=child_id,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one child subentry, keeping its ``unique_id`` (its child id)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        schema = child_schema(
            await account_options(self.hass),
            current_account=subentry.data.get(HA_USER_ID_KEY),
            notify_services=await notify_service_options(self.hass),
            current_notify=subentry.data.get(NOTIFY_SERVICE_KEY),
        )
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    child_form_values(subentry.data),
                ),
            )

        merged = dict(subentry.data)
        try:
            merged.update(child_data_from_form(user_input))
            name = await self._account_name(str(merged.get(HA_USER_ID_KEY) or ""))
            # The stored data may carry the notify target of the child; the
            # logic layer refuses an unknown key, so it is taken out here and
            # stored beside the data (AP35/F8).
            person, target = split_notify_target(merged)
            if (problem := notify_target_error(target)) is not None:
                raise ValueError(problem)
            # A conflict with another child is refused only when the target
            # actually changes: an existing duplicate stays editable, so one
            # can clear the second child without touching anything else.
            current = split_notify_target(subentry.data)[1]
            if notify_service_name(target) != notify_service_name(current):
                if (
                    owner := notify_target_owner(
                        entry,
                        target,
                        excluding=subentry.unique_id,
                    )
                ) is not None:
                    raise FormError(
                        "notify_target_taken",
                        f"notify_service: {target!r} is already used by child {owner!r}",
                    )
            data = normalise_child_data({**person, NAME_KEY: name})
            child_from_subentry(subentry.unique_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    child_form_values(subentry.data),
                ),
                errors=form_errors(CHILD_SCOPE, err),
            )
        return self.async_update_reload_and_abort(
            entry,
            subentry,
            data={**data, NOTIFY_SERVICE_KEY: target},
        )



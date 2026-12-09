"""
The three config subentry flows of LernTausch (AP42).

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

from homeassistant.config_entries import ConfigEntry, ConfigSubentryFlow

from .const import NOTIFY_SERVICE_KEY
from .flow_accounts import account_options, is_parent_account
from .flow_errors import (
    CHILD_SCOPE,
    form_errors,
)
from .flow_notify import notify_service_options
from .flow_schemas import (
    child_data_from_form,
    child_form_values,
    split_notify_target,
)
from .flow_selectors import (
    child_schema,
)
from .logic import (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    NAME_KEY,
    QUESTION_KEY,
    TASK_SUBENTRY_TYPE,
    child_from_subentry,
    child_id_for,
    normalise_child_data,
)
from .notify_targets import notify_target_error

if TYPE_CHECKING:
    from homeassistant.config_entries import SubentryFlowResult

def _without_key(submitted: dict[str, object], key: str) -> dict[str, object]:
    """Drop one form key: its value becomes the subentry's ``unique_id`` instead."""
    return {key_name: value for key_name, value in submitted.items() if key_name != key}


def _task_options(entry: ConfigEntry) -> list[tuple[str, str]]:
    """
    Return the ``(task id, question)`` pairs of the entry's task subentries.

    **AP58**: these are what the whitelist and the blacklist of a child offer --
    a parent points at a task they can **read**, the question on its card, and
    never types an id (**Q12**).
    """
    pairs: list[tuple[str, str]] = []
    for subentry in entry.get_subentries_of_type(TASK_SUBENTRY_TYPE):
        task_id = str(subentry.unique_id)
        pairs.append((task_id, str(subentry.data.get(QUESTION_KEY) or task_id)))
    return pairs


def _stored_list(data: dict[str, object], key: str) -> tuple[str, ...]:
    """Return one stored filter list of a subentry, ``()`` when it has none."""
    value = data.get(key)
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value)
    return ()


__all__ = ["LernTauschChildSubentryFlow"]


class LernTauschChildSubentryFlow(ConfigSubentryFlow):
    """
    One enrolled child as an editable subentry of the entry: add, change, remove.

    The form carries the **person's** data only (**Q13**): the Home Assistant
    **account** (a dropdown of the accounts this Home Assistant knows, labelled
    with their names), the **birth year** and the **school type**. The **class**
    is derived from the birth year, the **name** comes with the account and the
    **child id** is derived from that name -- so no id and no name are ever
    typed.

    An account that is not on the list may still be typed in (``custom_value``),
    so a newly created account can be linked right away; such an account has no
    name to take, so the child is named after the id.
    """

    async def _account_name(self, user_id: str) -> str:
        """
        Return the name of the account ``user_id``, or the id when it has none.

        The account is what names a child (**Q13**), so an empty one is refused:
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
            tasks=_task_options(self._get_entry()),
        )
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        try:
            submitted = child_data_from_form(user_input)
            account_id = str(submitted.get(HA_USER_ID_KEY) or "")
            if not account_id:
                raise ValueError("ha_user_id: an account is required")
            # A parent account may not become a child (AP45): the child's name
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
            data = normalise_child_data({**person, NAME_KEY: name})
            child_id = child_id_for(None, name)
            # The class follows from the birth year, so a birth year that would
            # place the child outside the classes is refused here -- with a
            # message the user can act on -- and never reaches a subentry the
            # coordinator could not derive a class from.
            child_from_subentry(child_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(CHILD_SCOPE, err),
            )

        configured = {
            subentry.unique_id
            for subentry in self._get_entry().get_subentries_of_type(CHILD_SUBENTRY_TYPE)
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
            tasks=_task_options(entry),
            current_allowed_ids=_stored_list(subentry.data, ALLOWED_TASK_IDS_KEY),
            current_allowed_topics=_stored_list(subentry.data, ALLOWED_TOPICS_KEY),
            current_blocked_ids=_stored_list(subentry.data, BLOCKED_TASK_IDS_KEY),
            current_blocked_topics=_stored_list(subentry.data, BLOCKED_TOPICS_KEY),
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



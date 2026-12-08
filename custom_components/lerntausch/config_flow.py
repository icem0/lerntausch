"""
Config flow for the LernTausch integration (AP07, real 2026.x glue AP12, AP14, AP15, AP16).

UI-only, single ``device`` entry (see ``manifest.json``). The user step asks for
a display title plus optional child names, validates the input and creates the
entry data consumed by ``async_setup_entry``. A blank title or a malformed child
list is surfaced as a form **error** (``async_show_form(errors=...)``) so the user
can correct the input; raising ``ConfigEntryAuthFailed`` inside a config-flow step
escapes to core's flow manager and crashes the dialog, which is why the setup and
reconfigure steps use form errors (see ``docs/config_ui.md`` §1-2).

AP14 adds the two editable halves of the entry:

* ``async_step_reconfigure`` reads the entry being edited through
  ``_get_reconfigure_entry()`` and writes the new title/children through
  ``async_update_reload_and_abort``, so a change reloads the entry instead of
  deleting it (``docs/config_ui.md`` §2, core 2024.2+).
* ``async_get_options_flow`` hands core an :class:`LernTauschOptionsFlow` built
  on ``OptionsFlowWithReload``: its result lands in ``entry.options`` and the
  entry is reloaded automatically -- which is why **no** update listener is
  registered anywhere, the two mechanisms being mutually exclusive (core raises
  ``ValueError`` for that combination).

AP15/AP16 add the **config subentries** (``docs/config_ui.md`` §2.2, core 2025.3+),
which **Q3** of ``docs/WORKINGPLAN.md`` §6 makes the source of truth for everything
a parent entry configures. ``async_get_supported_subentry_types`` offers three
entry types, each backed by its own flow:

=========================  ==========================================
``subentry_type``          ``unique_id``
=========================  ==========================================
``child`` (:class:`LernTauschChildSubentryFlow`)   child id
``task``  (:class:`LernTauschTaskSubentryFlow`)    task id
``rule``  (:class:`LernTauschRuleSubentryFlow`)    rule id
=========================  ==========================================

Every flow has the two documented steps -- ``async_step_user`` adds a subentry
through ``async_create_entry(title=..., data=..., unique_id=...)`` and
``async_step_reconfigure`` edits one through
``async_update_reload_and_abort(entry, subentry, data=...)`` -- and there is
**no** remove step: core drives removal of a subentry itself
(``hass.config_entries.async_remove_subentry``, ``docs/config_ui.md`` §2.2).
A malformed form is surfaced as a form **error** (``async_show_form(errors=...)``),
the same way the options flow of AP14 does it, so the user can fix the typo
instead of losing the entry.

The keys, the defaults, the validation and the conversion into the ``Child``/
``Task``/``Rule`` models all live in ``logic/children.py``, ``logic/tasks.py``
and ``logic/rules.py`` (rule 1 in ``docs/WORKINGPLAN.md`` §5); this file only
moves values between the form and the entry/subentry. Budgets of a ``rule`` stay
*defaults* the other way round (**Q4**): a subentry value wins over the stored
rule, which wins over the entry knobs -- nothing here clamps.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigSubentryFlow,
    OptionsFlowWithReload,
)

from .const import DOMAIN, NOTIFY_SERVICE_KEY
from .flow_errors import (
    CHILD_SCOPE,
    OPTIONS_SCOPE,
    RULE_SCOPE,
    TASK_SCOPE,
    form_errors,
)
from .flow_schemas import (
    ENTRY_SCHEMA,
    OPTIONS_SCHEMA,
    child_data_from_form,
    child_form_values,
    options_data_from_form,
    options_form_values,
    rule_data_from_form,
    rule_form_values,
    split_notify_target,
    task_data_from_form,
    task_form_values,
)
from .flow_selectors import (
    account_options,
    child_schema,
    is_parent_account,
    rule_schema,
    task_schema,
)
from .logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    KIND_KEY,
    NAME_KEY,
    PAYLOAD_KEY,
    PRIVILEGE_KEY,
    QUESTION_KEY,
    RULE_ID_KEY,
    RULE_SUBENTRY_TYPE,
    TASK_ID_KEY,
    TASK_SUBENTRY_TYPE,
    child_from_subentry,
    child_id_for,
    normalise_child_data,
    normalise_options,
    normalise_rule_data,
    normalise_task_data,
    rule_id_for,
    task_from_subentry,
    task_id_for,
    task_title,
    validate_options,
)
from .notify_targets import notify_target_error

if TYPE_CHECKING:
    from homeassistant import ConfigEntry
    from homeassistant.config_entries import ConfigFlowResult, SubentryFlowResult

__all__ = [
    "LernTauschChildSubentryFlow",
    "LernTauschConfigFlow",
    "LernTauschOptionsFlow",
    "LernTauschRuleSubentryFlow",
    "LernTauschTaskSubentryFlow",
]


def _clean_title(title: object) -> str | None:
    """Return a usable display title, trimmed, or ``None`` when there is none."""
    if not isinstance(title, str) or not title.strip():
        return None
    return title.strip()


def _without_key(submitted: dict[str, object], key: str) -> dict[str, object]:
    """Drop one form key: its value becomes the subentry's ``unique_id`` instead."""
    return {key_name: value for key_name, value in submitted.items() if key_name != key}


class LernTauschConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single user-driven config step plus the reconfigure step of the device."""

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> LernTauschOptionsFlow:
        """Offer core the options flow whose result is stored in ``entry.options``."""
        return LernTauschOptionsFlow()

    @classmethod
    def async_get_supported_subentry_types(
        cls,
        config_entry: ConfigEntry,
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Offer core the child, task and rule subentry types of the entry."""
        return {
            CHILD_SUBENTRY_TYPE: LernTauschChildSubentryFlow,
            TASK_SUBENTRY_TYPE: LernTauschTaskSubentryFlow,
            RULE_SUBENTRY_TYPE: LernTauschRuleSubentryFlow,
        }

    def _entry_form(
        self,
        step_id: str,
        values: Mapping[str, object],
        errors: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """Show the title/children form with the submitted values and optional errors."""
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(ENTRY_SCHEMA, values),
            errors=errors,
        )

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult | None:
        """
        Ask for the display title, then create the entry.

        Children are no longer entered here as a comma-separated list.
        Each child is added afterwards as a dedicated ``child`` config subentry
        (with its own ``ha_user_id`` link to a Home Assistant account), so every
        child is a real HA user.
        """
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=ENTRY_SCHEMA)

        title = _clean_title(user_input.get("title"))
        if title is None:
            return self._entry_form("user", user_input, {"base": "title_required"})

        return self.async_create_entry(title=title, data={"title": title})

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """
        Change only the display title of an existing entry.

        Children are managed as ``child`` config subentries, not as a
        comma-separated list in ``entry.data``.
        """
        entry = self._get_reconfigure_entry()
        current = entry.data if isinstance(entry.data, Mapping) else {}
        if user_input is None:
            return self._entry_form(
                "reconfigure",
                {
                    "title": str(current.get("title", "")),
                },
            )

        title = _clean_title(user_input.get("title"))
        if title is None:
            return self._entry_form("reconfigure", user_input, {"base": "title_required"})

        return self.async_update_reload_and_abort(
            entry, data={"title": title}, title=title
        )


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
        schema = child_schema(await account_options(self.hass))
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


class LernTauschTaskSubentryFlow(ConfigSubentryFlow):
    """One learning task as an editable subentry: ``unique_id`` = the task id."""

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one task (kind + payload) and add it as a ``task`` subentry."""
        schema = task_schema()
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        try:
            data = normalise_task_data(
                task_data_from_form(_without_key(user_input, TASK_ID_KEY))
            )
            task_id = task_id_for(
                user_input.get(TASK_ID_KEY) or None,
                data[KIND_KEY],
                data[PAYLOAD_KEY],
            )
            task_from_subentry(task_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(TASK_SCOPE, err),
            )

        configured = {
            subentry.unique_id
            for subentry in self._get_entry().get_subentries_of_type(TASK_SUBENTRY_TYPE)
        }
        if task_id in configured:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                # The form has no ``task_id`` field any more (the id is the
                # subentry's ``unique_id``), so an error keyed by it would
                # never be shown -- the error belongs to the form as a whole.
                errors={"base": "already_configured"},
            )
        return self.async_create_entry(
            title=task_title(data),
            data=data,
            unique_id=task_id,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one task subentry, keeping its ``unique_id`` (its task id)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        schema = task_schema()
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    task_form_values(subentry.data),
                ),
            )

        merged = dict(subentry.data)
        merged.update(task_data_from_form(_without_key(user_input, TASK_ID_KEY)))
        try:
            data = normalise_task_data(merged)
            task_from_subentry(subentry.unique_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    task_form_values(subentry.data),
                ),
                errors=form_errors(TASK_SCOPE, err),
            )
        return self.async_update_reload_and_abort(entry, subentry, data=data)


class LernTauschRuleSubentryFlow(ConfigSubentryFlow):
    """
    One privilege rule as an editable subentry: ``unique_id`` = the rule id.

    The form offers the entry's **existing** data as dropdowns: the privileges
    its rules already unlock, and the tasks its task subentries declare (the
    question is the label, because that is what the user recognises a task by).
    A value outside the list may still be typed in, so a new privilege or task
    can be named right away.
    """

    def _privilege_options(self, entry: ConfigEntry) -> list[tuple[str, str]]:
        """Return the ``(privilege, label)`` pairs the entry's rules already use."""
        seen: list[tuple[str, str]] = []
        for subentry in entry.get_subentries_of_type(RULE_SUBENTRY_TYPE):
            privilege = str(subentry.data.get(PRIVILEGE_KEY, ""))
            if privilege and privilege not in {value for value, _ in seen}:
                seen.append((privilege, privilege))
        return seen

    def _task_options(self, entry: ConfigEntry) -> list[tuple[str, str]]:
        """Return the ``(task id, question)`` pairs of the entry's task subentries."""
        seen: list[tuple[str, str]] = []
        for subentry in entry.get_subentries_of_type(TASK_SUBENTRY_TYPE):
            task_id = str(subentry.unique_id)
            question = str(subentry.data.get(QUESTION_KEY, "") or task_id)
            seen.append((task_id, question))
        return seen

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one rule (privilege + task ids + budgets) and add it as a subentry."""
        entry = self._get_entry()
        schema = rule_schema(
            privileges=self._privilege_options(entry),
            tasks=self._task_options(entry),
        )
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        try:
            data = normalise_rule_data(
                rule_data_from_form(_without_key(user_input, RULE_ID_KEY))
            )
            rule_id = rule_id_for(user_input.get(RULE_ID_KEY) or None, data[PRIVILEGE_KEY])
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(RULE_SCOPE, err),
            )

        configured = {
            subentry.unique_id for subentry in entry.get_subentries_of_type(RULE_SUBENTRY_TYPE)
        }
        if rule_id in configured:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                # The form has no ``rule_id`` field any more (the id is the
                # subentry's ``unique_id``), so an error keyed by it would
                # never be shown -- the error belongs to the form as a whole.
                errors={"base": f"Rule id {rule_id} is already configured"},
            )
        privileges = {
            str(subentry.data.get(PRIVILEGE_KEY, ""))
            for subentry in entry.get_subentries_of_type(RULE_SUBENTRY_TYPE)
        }
        if str(data[PRIVILEGE_KEY]) in privileges:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors={"base": "privilege_taken"},
            )
        return self.async_create_entry(
            title=str(data[PRIVILEGE_KEY]),
            data=data,
            unique_id=rule_id,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one rule subentry, keeping its ``unique_id`` (its rule id)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        schema = rule_schema(
            privileges=self._privilege_options(entry),
            tasks=self._task_options(entry),
            current_privilege=subentry.data.get(PRIVILEGE_KEY),
        )
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    rule_form_values(subentry.data),
                ),
            )

        merged = dict(subentry.data)
        merged.update(rule_data_from_form(_without_key(user_input, RULE_ID_KEY)))
        try:
            data = normalise_rule_data(merged)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    rule_form_values(subentry.data),
                ),
                errors=form_errors(RULE_SCOPE, err),
            )
        return self.async_update_reload_and_abort(entry, subentry, data=data)


class LernTauschOptionsFlow(OptionsFlowWithReload):
    """Global knobs of an already-configured entry: reload, never a listener."""

    def _form(self, errors: dict[str, str] | None = None) -> ConfigFlowResult:
        """Build the options form, suggested by the entry's current options."""
        entry = self.config_entry
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA,
                options_form_values(entry.options if entry is not None else None),
            ),
            errors=errors,
        )

    async def async_step_init(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Show the knobs with the entry's current values, then store them."""
        if user_input is None:
            return self._form()

        try:
            data = normalise_options(options_data_from_form(user_input))
        except ValueError as err:
            return self._form(errors=form_errors(OPTIONS_SCOPE, err))
        return self.async_create_entry(data=validate_options(data))

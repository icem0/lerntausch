"""
The task and rule config subentry flows of LernTausch.

The child flow lives in ``flow_subentries.py``; the task and the rule flow are
here, so every module stays under the repository's 400-line budget. All three
follow the same shape: ``async_step_user`` adds a subentry, ``async_step_reconfigure``
edits one (keeping its ``unique_id``), and a rejection is a **form error** with a
stable key (``flow_errors.py``), never a raw Python message.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigSubentryFlow

from .content_store import subentries_of
from .flow_errors import RULE_SCOPE, TASK_SCOPE, form_errors
from .flow_rule_schema import rule_schema
from .flow_schemas import (
    rule_data_from_form,
    rule_form_values,
    task_data_from_form,
    task_form_values,
)
from .flow_selectors import task_schema
from .logic import (
    KIND_KEY,
    PAYLOAD_KEY,
    PRIVILEGE_KEY,
    QUESTION_KEY,
    RULE_ID_KEY,
    RULE_SUBENTRY_TYPE,
    TASK_ID_KEY,
    TASK_SUBENTRY_TYPE,
    normalise_rule_data,
    normalise_task_data,
    rule_id_for,
    task_from_subentry,
    task_id_for,
    task_title,
)
from .logic.task_extras import keep_extras

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry, SubentryFlowResult

__all__ = [
    "LernTauschRuleSubentryFlow",
    "LernTauschTaskSubentryFlow",
]


def _without_key(submitted: dict[str, object], key: str) -> dict[str, object]:
    """Drop one form key: its value becomes the subentry's ``unique_id`` instead."""
    return {key_name: value for key_name, value in submitted.items() if key_name != key}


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
            for subentry in subentries_of(self._get_entry(), TASK_SUBENTRY_TYPE)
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
        # v0.16.0: a new task always lands in a set -- here "Allgemein".
        from .config_import import SubentryWriter
        from .task_admin import add_tasks_to_set

        entry = self._get_entry()
        add_tasks_to_set(SubentryWriter(self.hass, entry), entry, None, None, [task_id])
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
        merged[PAYLOAD_KEY] = keep_extras(subentry.data.get(PAYLOAD_KEY), merged.get(PAYLOAD_KEY))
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
        for subentry in subentries_of(entry, RULE_SUBENTRY_TYPE):
            privilege = str(subentry.data.get(PRIVILEGE_KEY, ""))
            if privilege and privilege not in {value for value, _ in seen}:
                seen.append((privilege, privilege))
        return seen

    def _task_options(self, entry: ConfigEntry) -> list[tuple[str, str]]:
        """Return the ``(task id, question)`` pairs of the entry's task subentries."""
        seen: list[tuple[str, str]] = []
        for subentry in subentries_of(entry, TASK_SUBENTRY_TYPE):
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
            subentry.unique_id for subentry in subentries_of(entry, RULE_SUBENTRY_TYPE)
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
            for subentry in subentries_of(entry, RULE_SUBENTRY_TYPE)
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

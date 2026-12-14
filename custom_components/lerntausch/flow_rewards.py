"""
The **reward** config subentry flow of LernTausch (**AP60**, **Q19** of §13).

A reward says what a **privilege** does: which entity is addressed, which
action runs and -- optionally -- which value it gets and which action undoes
it. The flow is a **config subentry** like the task, the rule and the parent,
and its ``unique_id`` **is** the privilege (**Q12**): the reward is addressed by
the same name a rule unlocks, so nothing is typed twice.

What the form offers:

* **the privilege** -- a dropdown of the privileges the entry's **rule**
  subentries already unlock. A reward without a rule would never run, so the
  list is what the entry really has; a stored privilege stays selectable when
  its rule was deleted, so re-saving the form does not silently drop a reward.
* **the entity** -- an ``EntitySelector`` whose **domain filter** is exactly
  the allowlist of §13.4: a reward may only address the domains its actions
  can carry (``switch``, ``light``, ``input_boolean``, ``fan``, ``input_number``,
  ``number``, ``input_select``, ``select``, ``scene``, ``script``). No free
  text, so no typo can name an entity that does not exist.
* **the action** -- a dropdown of the six allowlisted actions; the German
  labels live in the translations, the values are the technical keys the logic
  layer knows.
* **the value** -- an optional text field, needed by ``set_value`` and
  ``select_option`` and refused for the other four.
* **the revert action** -- a dropdown of the same six actions **plus** "none",
  the counter-action of a denied or expired challenge.

The flow follows the shape of the other three subentry flows: ``async_step_user``
adds a subentry, ``async_step_reconfigure`` edits one (keeping its
``unique_id``), and a rejection is a **form error** with a stable key
(``flow_errors.py``), never a raw Python message.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.config_entries import ConfigSubentryFlow
from homeassistant.helpers import selector

from .flow_errors import REWARD_SCOPE, form_errors
from .flow_selectors import text_selector
from .logic import (
    ACTION_KEY,
    ENTITY_ID_KEY,
    NO_REVERT_ACTION,
    PRIVILEGE_KEY,
    REVERT_ACTION_KEY,
    REWARD_ACTIONS,
    REWARD_ENTITY_DOMAINS,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    VALUE_KEY,
    normalise_reward_data,
    reward_from_subentry,
)
from .subentry_ids import subentry_key, subentry_keys, subentry_unique_id

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from homeassistant.config_entries import ConfigEntry, SubentryFlowResult

__all__ = [
    "LernTauschRewardSubentryFlow",
    "REWARD_ACTION_TRANSLATION_KEY",
    "REWARD_REVERT_TRANSLATION_KEY",
    "reward_data_from_form",
    "reward_form_values",
    "reward_schema",
]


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


#: The translation keys of the two action dropdowns. They point at the
#: ``selector`` block of ``translations/{en,de}.json``, where the **German**
#: labels of the six actions live -- the form itself carries no user-visible
#: string (**Q9**), and the frontend resolves the label of an option through
#: ``selector.<key>.options.<value>``.
REWARD_ACTION_TRANSLATION_KEY = "reward_action"
REWARD_REVERT_TRANSLATION_KEY = "reward_revert_action"


def _action_options(*, with_none: bool = False) -> list[str]:
    """
    Return the allowlisted actions as the **values** of a dropdown.

    The values are the technical keys the logic layer knows; the labels come
    from the translations (see :data:`REWARD_ACTION_TRANSLATION_KEY`), so the
    form carries no second set of names that could drift from them.

    ``with_none`` adds the sentinel of "no counter-action" -- only the revert
    dropdown offers it, because the reward's own action is never "none".
    """
    values = [action.value for action in REWARD_ACTIONS]
    if with_none:
        values.insert(0, NO_REVERT_ACTION)
    return values


def reward_schema(
    privileges: Sequence[tuple[str, str]] = (),
    current_privilege: str | None = None,
) -> probatio.Schema:
    """
    Return the form of one reward: privilege, entity, action, value, revert.

    ``privileges`` are the ``(privilege, label)`` pairs the entry's rules
    unlock; the privilege is a **dropdown** (**Q12**), because a reward is
    addressed by that name and a name typed twice can only disagree.
    """
    return probatio.Schema(
        {
            probatio.Required(PRIVILEGE_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_options(privileges, current_privilege),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            probatio.Required(ENTITY_ID_KEY, default=""): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=list(REWARD_ENTITY_DOMAINS))
            ),
            probatio.Required(ACTION_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_action_options(),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key=REWARD_ACTION_TRANSLATION_KEY,
                )
            ),
            probatio.Optional(VALUE_KEY, default=""): text_selector(),
            probatio.Optional(REVERT_ACTION_KEY, default=NO_REVERT_ACTION): (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=_action_options(with_none=True),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                        translation_key=REWARD_REVERT_TRANSLATION_KEY,
                    )
                )
            ),
        }
    )


def reward_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """
    Convert one submitted reward form (or subentry mapping) to logic data.

    The empty strings of untouched optional fields become ``None`` -- the value
    the logic layer reads as "not set" -- and the revert action's sentinel
    becomes ``None`` as well. Everything else is passed through unchanged, so
    :func:`normalise_reward_data` is the one place that decides what a reward
    is.
    """
    data: dict[str, object] = {}
    for key, value in user_input.items():
        if key == VALUE_KEY:
            data[key] = str(value).strip() or None
        elif key == REVERT_ACTION_KEY:
            text = str(value).strip()
            data[key] = None if text in ("", NO_REVERT_ACTION) else text
        else:
            data[key] = value
    return data


def reward_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored reward subentry."""
    revert = data.get(REVERT_ACTION_KEY)
    return {
        PRIVILEGE_KEY: str(data.get(PRIVILEGE_KEY) or ""),
        ENTITY_ID_KEY: str(data.get(ENTITY_ID_KEY) or ""),
        ACTION_KEY: str(data.get(ACTION_KEY) or ""),
        VALUE_KEY: str(data.get(VALUE_KEY) or ""),
        REVERT_ACTION_KEY: str(revert) if revert else NO_REVERT_ACTION,
    }


class LernTauschRewardSubentryFlow(ConfigSubentryFlow):
    """
    One reward as an editable subentry of the entry: add, change, remove it.

    The subentry names a **privilege** (the ``unique_id``) and the entity
    action that fulfils it. It grants no right and changes no rule: it only
    says what happens when the rule's privilege is unlocked -- and that happens
    **after** the parent's approval (**Q19**).
    """

    def _privilege_options(self, entry: ConfigEntry) -> list[tuple[str, str]]:
        """Return the ``(privilege, label)`` pairs the entry's rules already unlock."""
        seen: list[tuple[str, str]] = []
        for subentry in entry.get_subentries_of_type(RULE_SUBENTRY_TYPE):
            privilege = str(subentry.data.get(PRIVILEGE_KEY, ""))
            if privilege and privilege not in {value for value, _ in seen}:
                seen.append((privilege, privilege))
        return seen

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one reward and add it as a ``reward`` subentry of the entry."""
        entry = self._get_entry()
        schema = reward_schema(self._privilege_options(entry))
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        try:
            data = normalise_reward_data(reward_data_from_form(user_input))
            privilege = str(data[PRIVILEGE_KEY])
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(REWARD_SCOPE, err),
            )

        configured = subentry_keys(
            REWARD_SUBENTRY_TYPE,
            entry.get_subentries_of_type(REWARD_SUBENTRY_TYPE),
        )
        if privilege in configured:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors={"base": "already_configured"},
            )
        return self.async_create_entry(
            title=privilege,
            data=data,
            unique_id=subentry_unique_id(REWARD_SUBENTRY_TYPE, privilege),
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one reward subentry, keeping its ``unique_id`` (its privilege)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        schema = reward_schema(
            self._privilege_options(entry),
            current_privilege=str(subentry.data.get(PRIVILEGE_KEY) or "") or None,
        )
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    reward_form_values(subentry.data),
                ),
            )

        merged = dict(subentry.data)
        merged.update(reward_data_from_form(user_input))
        try:
            data = normalise_reward_data(merged)
            privilege = str(data[PRIVILEGE_KEY])
            reward_from_subentry(subentry_key(REWARD_SUBENTRY_TYPE, subentry.unique_id), data)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    reward_form_values(subentry.data),
                ),
                errors=form_errors(REWARD_SCOPE, err),
            )
        if privilege != subentry_key(
            REWARD_SUBENTRY_TYPE, subentry.unique_id
        ) and privilege in subentry_keys(
            REWARD_SUBENTRY_TYPE, entry.get_subentries_of_type(REWARD_SUBENTRY_TYPE)
        ):
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    schema,
                    reward_form_values(subentry.data),
                ),
                errors={"base": "already_configured"},
            )
        return self.async_update_reload_and_abort(entry, subentry, data=data)

"""
The **ChoreOps reward** config subentry flow of LernTausch (**AP79**, **Q20**).

A reward defined in ChoreOps can fulfil a LernTausch privilege: the subentry
names the privilege, the ChoreOps instance and one of the rewards that instance
offers. It is a **config subentry** like the task, the rule, the parent and the
reward, and its ``unique_id`` **is** the privilege (**Q12**): the reward is
addressed by the same name a rule unlocks, so nothing is typed twice.

The form itself is drawn by
:mod:`custom_components.lerntausch.flow_choreops_reward_schema`; this module is
the flow around it: it reads the ChoreOps entries of this Home Assistant,
offers their rewards as a dropdown (**Q12**: never free text) and refuses a
reward that the chosen entry does not know -- with a stable error key
(``flow_errors.py``), never a raw Python message.

The subentry grants no right and changes no stored state (**Q3**, **§13.4**):
it only says which ChoreOps reward a privilege stands for. The runner of AP79
redeems and approves it, using the ChoreOps user and approver of the child's
``choreops_link`` mapping.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigSubentryFlow

from .choreops_entities import ChoreOpsCatalog, choreops_catalog, choreops_entries
from .flow_choreops_guard import ABORT_NOT_INSTALLED, choreops_guarded, choreops_precheck
from .flow_choreops_reward_schema import (
    choreops_reward_data_from_form,
    choreops_reward_form_values,
    choreops_reward_schema,
)
from .flow_choreops_schema import entry_options, privilege_options
from .flow_errors import CHOREOPS_REWARD_SCOPE, FormError, form_errors
from .logic import (
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    choreops_reward_from_subentry,
    normalise_choreops_reward_data,
)
from .subentry_ids import subentry_key, subentry_keys, subentry_unique_id

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from typing import Any

    import probatio
    from homeassistant.config_entries import ConfigEntry, SubentryFlowResult

__all__ = ["LernTauschChoreOpsRewardSubentryFlow"]


class LernTauschChoreOpsRewardSubentryFlow(ConfigSubentryFlow):
    """
    One ChoreOps reward as an editable subentry of the entry.

    The subentry names a **privilege** (the ``unique_id``), the ChoreOps
    instance and one of its rewards. It grants no right and changes no rule: it
    only says which reward is redeemed and approved when the privilege is
    unlocked -- after the parent's approval, when the rule asks for one.
    """

    def _schema(
        self,
        entry: ConfigEntry,
        entries: Sequence[Any],
        catalog: ChoreOpsCatalog,
        **current: str | None,
    ) -> probatio.Schema:
        """Return the form of the reward, drawn for one ChoreOps entry."""
        return choreops_reward_schema(
            privileges=privilege_options(entry),
            entries=entry_options(entries),
            catalog=catalog,
            **current,
        )

    @staticmethod
    def _chosen_entry(entries: Sequence[Any], context: Mapping[str, Any]) -> str:
        """
        Return the ChoreOps entry the form is currently drawn for.

        It is the entry the user picked before (the flow keeps it in its
        context) or the first of the entries -- with a single instance that is
        the only one.
        """
        stored = str(context.get(CHOREOPS_ENTRY_ID_KEY) or "")
        known = {str(entry.entry_id) for entry in entries}
        if stored in known:
            return stored
        return str(entries[0].entry_id)

    def _entry_error(self, entry_id: str) -> FormError:
        """Return the rejection of a ChoreOps entry that is not installed."""
        return FormError(
            "unknown_choreops_entry",
            f"{CHOREOPS_ENTRY_ID_KEY}: the entry {entry_id!r} is not installed",
        )

    @staticmethod
    def _check_reward(
        reward_name: str,
        catalog: ChoreOpsCatalog,
        stored: str | None = None,
    ) -> None:
        """
        Refuse a reward the chosen ChoreOps entry does not offer.

        A reward of **another** ChoreOps entry would be stored and never found
        again: the ChoreOps services take the name of their own instance. The
        stored value of the *same* entry stays acceptable, so a reward ChoreOps
        dropped in the meantime can be replaced -- but not silently kept.
        """
        if not reward_name or reward_name in catalog.rewards or reward_name == stored:
            return
        msg = f"{REWARD_NAME_KEY}: the name {reward_name!r} is not one of the chosen ChoreOps entry"
        raise FormError("unknown_choreops_reward", msg)

    @choreops_guarded
    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one ChoreOps reward and add it as a subentry."""
        entry = self._get_entry()
        entries = choreops_entries(self.hass)
        if not entries:
            return self.async_abort(reason=ABORT_NOT_INSTALLED)
        known = {str(item.entry_id) for item in entries}
        chosen = self._chosen_entry(entries, self.context)
        catalog = choreops_catalog(self.hass, chosen)
        reason = choreops_precheck(
            self.hass,
            entry,
            entries,
            catalog,
            chosen,
            need_children=False,
            need_users=False,
        )
        if reason is not None:
            return self.async_abort(reason=reason)
        schema = self._schema(entry, entries, catalog)
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        picked = str(user_input.get(CHOREOPS_ENTRY_ID_KEY) or "").strip()
        if picked and picked not in known:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(CHOREOPS_REWARD_SCOPE, self._entry_error(picked)),
            )
        if picked and picked != chosen:
            # Another ChoreOps entry was chosen: the reward list follows the
            # choice, so the form is shown again with that instance's rewards.
            self.context[CHOREOPS_ENTRY_ID_KEY] = picked
            other_catalog = choreops_catalog(self.hass, picked)
            other = self._schema(entry, entries, other_catalog)
            try:
                self._check_reward(
                    str(user_input.get(REWARD_NAME_KEY) or "").strip(),
                    other_catalog,
                )
            except ValueError as err:
                return self.async_show_form(
                    step_id="user",
                    data_schema=self.add_suggested_values_to_schema(
                        other,
                        choreops_reward_form_values(user_input),
                    ),
                    errors=form_errors(CHOREOPS_REWARD_SCOPE, err),
                )
            return self.async_show_form(
                step_id="user",
                data_schema=self.add_suggested_values_to_schema(
                    other,
                    choreops_reward_form_values(user_input),
                ),
            )

        try:
            data = normalise_choreops_reward_data(
                choreops_reward_data_from_form(user_input, chosen),
            )
            privilege = str(data[PRIVILEGE_KEY])
            self._check_reward(str(data[REWARD_NAME_KEY]), catalog)
            choreops_reward_from_subentry(privilege, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(CHOREOPS_REWARD_SCOPE, err),
            )

        configured = subentry_keys(
            CHOREOPS_REWARD_SUBENTRY_TYPE,
            entry.get_subentries_of_type(CHOREOPS_REWARD_SUBENTRY_TYPE),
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
            unique_id=subentry_unique_id(CHOREOPS_REWARD_SUBENTRY_TYPE, privilege),
        )

    @choreops_guarded
    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one ChoreOps reward, keeping its ``unique_id`` (its privilege)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        entries = choreops_entries(self.hass)
        if not entries:
            return self.async_abort(reason=ABORT_NOT_INSTALLED)
        known = {str(item.entry_id) for item in entries}
        stored_entry_id = str(subentry.data.get(CHOREOPS_ENTRY_ID_KEY) or "")
        chosen = stored_entry_id if stored_entry_id in known else self._chosen_entry(
            entries,
            self.context,
        )
        catalog = choreops_catalog(self.hass, chosen)
        current_privilege = str(subentry.data.get(PRIVILEGE_KEY) or "") or None
        current_reward = str(subentry.data.get(REWARD_NAME_KEY) or "") or None
        schema = self._schema(
            entry,
            entries,
            catalog,
            current_privilege=current_privilege,
            current_reward=current_reward,
        )
        suggestions = choreops_reward_form_values(subentry.data)
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(schema, suggestions),
            )

        picked = str(user_input.get(CHOREOPS_ENTRY_ID_KEY) or "").strip()
        if picked and picked not in known:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(schema, suggestions),
                errors=form_errors(CHOREOPS_REWARD_SCOPE, self._entry_error(picked)),
            )
        if picked and picked != chosen:
            self.context[CHOREOPS_ENTRY_ID_KEY] = picked
            other_catalog = choreops_catalog(self.hass, picked)
            other = self._schema(
                entry,
                entries,
                other_catalog,
                current_privilege=current_privilege,
                current_reward=current_reward,
            )
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(
                    other,
                    choreops_reward_form_values(user_input),
                ),
            )

        merged = dict(subentry.data)
        merged.update(choreops_reward_data_from_form(user_input, chosen))
        try:
            data = normalise_choreops_reward_data(merged)
            privilege = str(data[PRIVILEGE_KEY])
            self._check_reward(
                str(data[REWARD_NAME_KEY]),
                catalog,
                current_reward,
            )
            choreops_reward_from_subentry(privilege, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(schema, suggestions),
                errors=form_errors(CHOREOPS_REWARD_SCOPE, err),
            )
        if privilege != subentry_key(
            CHOREOPS_REWARD_SUBENTRY_TYPE, subentry.unique_id
        ) and privilege in subentry_keys(
            CHOREOPS_REWARD_SUBENTRY_TYPE,
            entry.get_subentries_of_type(CHOREOPS_REWARD_SUBENTRY_TYPE),
        ):
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(schema, suggestions),
                errors={"base": "already_configured"},
            )
        return self.async_update_reload_and_abort(
            entry,
            subentry,
            data=data,
            unique_id=subentry_unique_id(CHOREOPS_REWARD_SUBENTRY_TYPE, privilege),
            title=privilege,
        )

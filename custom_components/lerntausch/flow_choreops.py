"""
The **ChoreOps link** config subentry flow of LernTausch.

The link is the **mapping** between the two worlds: a LernTausch child becomes
a ChoreOps user, a LernTausch privilege becomes a ChoreOps reward and -- if
the family wants one -- an approver label is stored for ChoreOps' log. It is a
**config subentry** like the task, the rule, the parent and the reward, and its
``unique_id`` **is** the LernTausch child -- one child has at most one mapping,
and a mapping is addressable without ever typing an id.

The form itself is drawn by :mod:`custom_components.lerntausch.flow_choreops_schema`;
this module is the flow around it: it reads the ChoreOps entries of this Home
Assistant, offers their names as dropdowns (**Q12**: never free text except the
optional approver label) and refuses a name that the chosen entry does not
know -- with a stable error key (``flow_errors.py``), never a raw Python
message.

The mapping grants no right and changes no stored state:
it says which ChoreOps user a LernTausch child is and which ChoreOps reward
a privilege stands for -- the bridge of AP76 is what acts on it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigSubentryFlow

from .choreops_entities import ChoreOpsCatalog, choreops_catalog, choreops_entries
from .choreops_pairs import choreops_bonus_names
from .content_store import subentries_of
from .flow_approvers import parent_names
from .flow_choreops_guard import ABORT_NOT_INSTALLED, choreops_guarded, choreops_precheck
from .flow_choreops_schema import (
    child_options,
    choreops_link_data_from_form,
    choreops_link_form_values,
    choreops_link_schema,
    entry_options,
    privilege_options,
)
from .flow_errors import CHOREOPS_SCOPE, FormError, form_errors
from .logic import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHILD_ID_KEY,
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_SUBENTRY_TYPE,
    NAME_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    USER_NAME_KEY,
    choreops_link_from_subentry,
    normalise_choreops_link_data,
)
from .subentry_ids import subentry_key, subentry_keys, subentry_unique_id

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from typing import Any

    import probatio
    from homeassistant.config_entries import ConfigEntry, SubentryFlowResult

__all__ = ["LernTauschChoreOpsSubentryFlow"]


class LernTauschChoreOpsSubentryFlow(ConfigSubentryFlow):
    """
    One ChoreOps mapping as an editable subentry of the entry.

    The subentry names the LernTausch child (its ``unique_id``), the privilege
    the ChoreOps reward stands for and the ChoreOps names of the user, the
    reward and the approver. It grants no right and reaches no stored
    ``State`` -- it is *config*, like a parent and a reward.
    """

    def _schema(
        self,
        entry: ConfigEntry,
        entries: Sequence[Any],
        catalog: ChoreOpsCatalog,
        bonuses: Sequence[str] = (),
        **current: str | None,
    ) -> probatio.Schema:
        """Return the form of the mapping, drawn for one ChoreOps entry."""
        return choreops_link_schema(
            children=child_options(entry),
            privileges=privilege_options(entry),
            entries=entry_options(entries),
            catalog=catalog,
            bonuses=bonuses,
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

    @staticmethod
    def _title(child_id: str, entry: ConfigEntry) -> str:
        """Return the title of a mapping: the name of the child it belongs to."""
        for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
            if str(subentry.unique_id) == child_id:
                return str(subentry.data.get(NAME_KEY) or child_id)
        return child_id

    def _check_names(
        self,
        user_input: Mapping[str, Any],
        catalog: ChoreOpsCatalog,
        bonuses: Sequence[str] = (),
        stored: Mapping[str, Any] | None = None,
    ) -> None:
        """
        Refuse a name the chosen ChoreOps entry does not offer.

        A name of **another** ChoreOps entry would be stored and never found
        again: the ChoreOps services take the name of their own instance, so
        such a name is a mapping that cannot work. The stored names of the
        *same* entry stay acceptable, so a name ChoreOps dropped in the
        meantime can be replaced -- but not silently kept.

        The **approver** is not checked: ChoreOps creates no approver entity,
        so there is no list to check against. The name is only the label
        ChoreOps writes into its log; the rights check runs on the deciding
        account, and without a name the deciding account's name is used.
        """
        same_entry = str((stored or {}).get(CHOREOPS_ENTRY_ID_KEY) or "") == str(
            user_input.get(CHOREOPS_ENTRY_ID_KEY) or "",
        )
        allowed_stored = (
            {
                str((stored or {}).get(USER_NAME_KEY) or ""),
                str((stored or {}).get(REWARD_NAME_KEY) or ""),
                str((stored or {}).get(BONUS_NAME_KEY) or ""),
            }
            if same_entry
            else set()
        )
        for key, offered, error_key in (
            (USER_NAME_KEY, catalog.users, "unknown_choreops_user"),
            (REWARD_NAME_KEY, catalog.rewards, "unknown_choreops_reward"),
            (BONUS_NAME_KEY, tuple(bonuses), "unknown_choreops_bonus"),
        ):
            value = str(user_input.get(key) or "").strip()
            if not value or value in offered or value in allowed_stored:
                continue
            msg = f"{key}: the name {value!r} is not one of the chosen ChoreOps entry"
            raise FormError(error_key, msg)

    def _check_child(self, child_id: str, entry: ConfigEntry) -> None:
        """Refuse a child this entry does not know."""
        if not child_id:
            msg = "child_id: a child is required -- the mapping is named by it"
            raise FormError("child_required", msg)
        if child_id not in {known for known, _ in child_options(entry)}:
            msg = f"child_id: the child {child_id!r} is not one of this entry"
            raise FormError("unknown_child", msg)

    def _entry_error(self, entry_id: str) -> FormError:
        """Return the rejection of a ChoreOps entry that is not installed."""
        return FormError(
            "unknown_choreops_entry",
            f"{CHOREOPS_ENTRY_ID_KEY}: the entry {entry_id!r} is not installed",
        )

    @choreops_guarded
    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one mapping and add it as a ``choreops_link`` subentry."""
        entry = self._get_entry()
        entries = choreops_entries(self.hass)
        if not entries:
            return self.async_abort(reason=ABORT_NOT_INSTALLED)
        known = {str(item.entry_id) for item in entries}
        chosen = self._chosen_entry(entries, self.context)
        parents = await parent_names(self.hass, entry)
        catalog = choreops_catalog(self.hass, chosen, parents)
        bonuses = choreops_bonus_names(self.hass, chosen)
        reason = choreops_precheck(
            self.hass,
            entry,
            entries,
            catalog,
            chosen,
            need_children=True,
            need_users=True,
        )
        if reason is not None:
            return self.async_abort(reason=reason)
        schema = self._schema(entry, entries, catalog, bonuses)
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=schema)

        picked = str(user_input.get(CHOREOPS_ENTRY_ID_KEY) or "").strip()
        if picked and picked not in known:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(CHOREOPS_SCOPE, self._entry_error(picked)),
            )
        if picked and picked != chosen:
            # The user chose another ChoreOps entry: the names of the users,
            # rewards and approvers follow the choice, so the form is shown
            # again -- with the lists of the entry that was chosen. A name of
            # the instance that was left is refused right away: it would be a
            # mapping that could never work.
            self.context[CHOREOPS_ENTRY_ID_KEY] = picked
            other_catalog = choreops_catalog(self.hass, picked, parents)
            other_bonuses = choreops_bonus_names(self.hass, picked)
            other = self._schema(entry, entries, other_catalog, other_bonuses)
            try:
                self._check_names(user_input, other_catalog, other_bonuses)
            except ValueError as err:
                return self.async_show_form(
                    step_id="user",
                    data_schema=self.add_suggested_values_to_schema(
                        other,
                        choreops_link_form_values(user_input),
                    ),
                    errors=form_errors(CHOREOPS_SCOPE, err),
                )
            return self.async_show_form(
                step_id="user",
                data_schema=self.add_suggested_values_to_schema(
                    other,
                    choreops_link_form_values(user_input),
                ),
            )

        try:
            data = normalise_choreops_link_data(
                choreops_link_data_from_form(user_input, chosen),
            )
            child_id = str(user_input.get(CHILD_ID_KEY) or "").strip()
            self._check_child(child_id, entry)
            self._check_names(user_input, catalog, bonuses)
            choreops_link_from_subentry(child_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=form_errors(CHOREOPS_SCOPE, err),
            )

        configured = subentry_keys(
            CHOREOPS_SUBENTRY_TYPE,
            subentries_of(entry, CHOREOPS_SUBENTRY_TYPE),
        )
        if child_id in configured:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors={"base": "already_configured"},
            )
        return self.async_create_entry(
            title=self._title(child_id, entry),
            data=data,
            unique_id=subentry_unique_id(CHOREOPS_SUBENTRY_TYPE, child_id),
        )

    @choreops_guarded
    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one mapping subentry, keeping its ``unique_id`` (its child)."""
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
        parents = await parent_names(self.hass, entry)
        catalog = choreops_catalog(self.hass, chosen, parents)
        bonuses = choreops_bonus_names(self.hass, chosen)
        current_child = subentry_key(CHOREOPS_SUBENTRY_TYPE, subentry.unique_id) or None
        current = {
            "current_child": current_child,
            "current_privilege": str(subentry.data.get(PRIVILEGE_KEY) or "") or None,
            "current_user": str(subentry.data.get(USER_NAME_KEY) or "") or None,
            "current_reward": str(subentry.data.get(REWARD_NAME_KEY) or "") or None,
            "current_approver": str(subentry.data.get(APPROVER_NAME_KEY) or "") or None,
            "current_bonus": str(subentry.data.get(BONUS_NAME_KEY) or "") or None,
        }
        schema = self._schema(entry, entries, catalog, bonuses, **current)
        suggestions = {
            **choreops_link_form_values(subentry.data),
            CHILD_ID_KEY: current_child or "",
        }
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
                errors=form_errors(CHOREOPS_SCOPE, self._entry_error(picked)),
            )
        if picked and picked != chosen:
            self.context[CHOREOPS_ENTRY_ID_KEY] = picked
            other_catalog = choreops_catalog(self.hass, picked, parents)
            other_bonuses = choreops_bonus_names(self.hass, picked)
            other = self._schema(
                entry,
                entries,
                other_catalog,
                other_bonuses,
                **current,
            )
            other_values = {
                **choreops_link_form_values(user_input),
                CHILD_ID_KEY: current_child or "",
            }
            try:
                self._check_names(user_input, other_catalog, other_bonuses)
            except ValueError as err:
                return self.async_show_form(
                    step_id="reconfigure",
                    data_schema=self.add_suggested_values_to_schema(other, other_values),
                    errors=form_errors(CHOREOPS_SCOPE, err),
                )
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(other, other_values),
            )

        merged = dict(subentry.data)
        merged.update(choreops_link_data_from_form(user_input, chosen))
        try:
            data = normalise_choreops_link_data(merged)
            child_id = str(user_input.get(CHILD_ID_KEY) or "").strip() or current_child or ""
            self._check_child(child_id, entry)
            self._check_names(
                {**user_input, CHOREOPS_ENTRY_ID_KEY: chosen},
                catalog,
                bonuses,
                subentry.data,
            )
            choreops_link_from_subentry(child_id, data)
        except ValueError as err:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(schema, suggestions),
                errors=form_errors(CHOREOPS_SCOPE, err),
            )

        configured = subentry_keys(
            CHOREOPS_SUBENTRY_TYPE,
            (
                other
                for other in subentries_of(entry, CHOREOPS_SUBENTRY_TYPE)
                if other.unique_id != subentry.unique_id
            ),
        )
        if child_id in configured:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=self.add_suggested_values_to_schema(schema, suggestions),
                errors={"base": "already_configured"},
            )
        return self.async_update_reload_and_abort(
            entry,
            subentry,
            data=data,
            unique_id=subentry_unique_id(CHOREOPS_SUBENTRY_TYPE, child_id),
            title=self._title(child_id, entry),
        )

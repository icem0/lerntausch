"""
The Options flow of the LernTausch entry (AP14, approvers AP36).

The Options dialog edits the **global knobs** of an entry: the challenge
expiry, the attempt budget, the lockout penalty, the history window and the
colour palette -- plus, since AP36, the **approver list**: the Home Assistant
accounts that hold the parent role without being an admin (**Q6** of
``docs/WORKINGPLAN.md`` §6).

The flow is an :class:`homeassistant.config_entries.OptionsFlowWithReload`: its
result lands in ``entry.options`` and core reloads the entry afterwards -- which
is why **no** update listener is registered anywhere (the two mechanisms are
mutually exclusive, core raises ``ValueError`` for that combination).

The flow lives in its own module because it is a self-contained half of the
configuration surface: ``config_flow.py`` keeps the setup, the reconfigure and
the three subentry flows, and imports the options flow from here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import probatio
from homeassistant.config_entries import OptionsFlowWithReload
from homeassistant.helpers import selector

from .choreops_entities import choreops_installed
from .content_store import subentries_of
from .flow_approvers import (
    approver_conflict,
    approver_options,
    child_account_ids,
)
from .flow_errors import OPTIONS_SCOPE, form_errors
from .flow_options_schema import (
    options_data_from_form,
    options_form_values,
    options_schema,
)
from .logic import (
    APPROVERS_KEY,
    CHOREOPS_ENABLED_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    approver_ids_from_options,
    choreops_enabled_from_options,
    normalise_options,
    validate_options,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigFlowResult

__all__ = ["LernTauschOptionsFlow"]


class LernTauschOptionsFlow(OptionsFlowWithReload):
    """Global knobs of an already-configured entry: reload, never a listener."""

    async def _form(self, errors: dict[str, str] | None = None) -> ConfigFlowResult:
        """
        Build the options form, suggested by the entry's current options.

        The **approver list** is dynamic: its dropdown lists the
        accounts this Home Assistant knows, minus the children's own accounts --
        a child is never a parent. The stored approvers stay
        selectable, so an account that is not on the list any more is not
        dropped by re-saving the form.
        """
        entry = self.config_entry
        options = entry.options if entry is not None else None
        schema = options_schema(
            await approver_options(self.hass, entry),
            current=approver_ids_from_options(options),
        )
        if self._offers_choreops():
            # The switch of the optional ChoreOps link (v0.8.1) -- only where
            # there is a ChoreOps to switch, so the page stays as it was for
            # everyone who does not use it.
            schema = schema.extend(
                {
                    probatio.Required(CHOREOPS_ENABLED_KEY, default=True): (
                        selector.BooleanSelector(selector.BooleanSelectorConfig())
                    ),
                }
            )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema,
                options_form_values(options),
            ),
            errors=errors,
        )

    def _offers_choreops(self) -> bool:
        """Say whether the page shows the ChoreOps switch: ChoreOps or a mapping exists."""
        entry = self.config_entry
        return choreops_installed(self.hass) or any(
            subentries_of(entry, kind)
            for kind in (CHOREOPS_SUBENTRY_TYPE, CHOREOPS_REWARD_SUBENTRY_TYPE)
        )

    async def async_step_init(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Show the knobs with the entry's current values, then store them."""
        if user_input is None:
            return await self._form()

        if CHOREOPS_ENABLED_KEY not in user_input:
            # The switch is not on the page (no ChoreOps): keep what is stored.
            user_input = {
                **user_input,
                CHOREOPS_ENABLED_KEY: choreops_enabled_from_options(self.config_entry.options),
            }
        try:
            data = normalise_options(options_data_from_form(user_input))
            # A child is never a parent: an account that is linked to a
            # child of this entry may not be named as an approver.
            conflict = approver_conflict(
                data[APPROVERS_KEY],
                child_account_ids(self.config_entry),
            )
            if conflict is not None:
                msg = f"approvers: the account {conflict!r} belongs to a child"
                raise ValueError(msg)
        except ValueError as err:
            return await self._form(errors=form_errors(OPTIONS_SCOPE, err))
        return self.async_create_entry(data=validate_options(data))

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
  ``ValueError`` for that combination). The flow itself lives in
  :mod:`custom_components.lerntausch.flow_options`, next to the approver list
  it edits since AP36.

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

AP55 adds the fourth one, the **``parent``** subentry (**Q14** of
``docs/WORKINGPLAN.md`` §13), whose ``unique_id`` is the **account id** -- and
whose flow is the only one that configures nothing the rights model reads: the
parent role stays an admin account or an account in ``entry.options["approvers"]``,
so the subentry names the parent's own notify target and its switches only.

AP75 adds the **``choreops_link``** subentry, and it is offered **only when
ChoreOps is installed**: the mapping needs a ChoreOps config entry to map
*into*, and a menu point that leads nowhere is worse than no menu point. The
check is core's own API (``hass.config_entries.async_entries("choreops")``) --
no import of ChoreOps, no reading of its storage (**§13.4**).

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

import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigSubentryFlow,
)
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .flow_options import LernTauschOptionsFlow
from .flow_parents import LernTauschParentSubentryFlow
from .flow_rewards import LernTauschRewardSubentryFlow
from .flow_schemas import ENTRY_SCHEMA
from .flow_subentries import LernTauschChildSubentryFlow
from .flow_task_rule import (
    LernTauschRuleSubentryFlow,
    LernTauschTaskSubentryFlow,
)
from .logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    choreops_enabled_from_options,
)

if TYPE_CHECKING:
    from homeassistant import ConfigEntry
    from homeassistant.config_entries import ConfigFlowResult

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "LernTauschChildSubentryFlow",
    "LernTauschConfigFlow",
    "LernTauschOptionsFlow",
    "LernTauschParentSubentryFlow",
    "LernTauschRewardSubentryFlow",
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
        """
        Offer core the child, task, rule, parent and reward subentry types.

        The **``choreops_link``** type is offered **only when ChoreOps is
        installed** (**AP75**): the mapping needs a ChoreOps config entry to
        map into, and a menu point that leads nowhere is worse than no menu
        point. The check is core's own API --
        ``hass.config_entries.async_entries("choreops")`` -- read through the
        entry's runtime data, which is the coordinator and with it the Home
        Assistant the entry lives in.

        **The ChoreOps half may never break this call.** The two ChoreOps
        flows are imported *here* and not at module level, and both the
        import and the check are guarded: a ChoreOps module that cannot be
        loaded (a renamed core API, a missing dependency) or a check that
        fails costs the two ChoreOps menu points -- nothing else. A 500 in
        the dialog would take the whole integration with it, and LernTausch
        works without ChoreOps.
        """
        flows: dict[str, type[ConfigSubentryFlow]] = {
            CHILD_SUBENTRY_TYPE: LernTauschChildSubentryFlow,
            PARENT_SUBENTRY_TYPE: LernTauschParentSubentryFlow,
            TASK_SUBENTRY_TYPE: LernTauschTaskSubentryFlow,
            RULE_SUBENTRY_TYPE: LernTauschRuleSubentryFlow,
            # **AP60** (**Q19**): the reward of a privilege -- the entity
            # action that runs once the privilege is unlocked.
            REWARD_SUBENTRY_TYPE: LernTauschRewardSubentryFlow,
        }
        # **AP75**/**AP79** (**Q20**): the mapping into ChoreOps and the
        # ChoreOps reward -- only where ChoreOps exists and the optional link
        # is switched on (v0.8.1). A type that already holds a subentry stays,
        # so an existing mapping can still be edited or deleted.
        try:
            flows.update(cls._choreops_flows(config_entry))
        except Exception as err:  # noqa: BLE001 -- the dialog must load
            _LOGGER.warning(
                "LernTausch: the ChoreOps menu points are not offered: %s",
                err,
            )
        return flows

    @staticmethod
    def _choreops_flows(config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """
        Return the two ChoreOps subentry types -- empty when they do not apply.

        Two guards, both of them about the same thing: the ChoreOps half of
        LernTausch is **optional**, so it may never keep the config dialog
        from loading. The import of the two ChoreOps flows happens here and
        not at module level, and a failing import only means that the menu
        points are missing. The check itself -- core's own API, no import of
        ChoreOps and no reading of its storage (**§13.4**) -- is guarded the
        same way.
        """
        hass = LernTauschConfigFlow._hass_of(config_entry)
        if hass is None:
            return {}
        try:
            from .choreops_entities import choreops_installed

            installed = choreops_installed(hass)
        except Exception as err:  # noqa: BLE001 -- ChoreOps is optional
            _LOGGER.warning(
                "LernTausch: the ChoreOps instances could not be read, "
                "the ChoreOps menu points are not offered: %s",
                err,
            )
            installed = False
        try:
            from .flow_choreops import LernTauschChoreOpsSubentryFlow
            from .flow_choreops_reward import LernTauschChoreOpsRewardSubentryFlow
        except ImportError as err:
            _LOGGER.warning(
                "LernTausch: the ChoreOps support could not be loaded, "
                "its menu points are not offered: %s",
                err,
            )
            return {}
        offered = installed and choreops_enabled_from_options(config_entry.options)
        flows: dict[str, type[ConfigSubentryFlow]] = {}
        for kind, flow in (
            (CHOREOPS_SUBENTRY_TYPE, LernTauschChoreOpsSubentryFlow),
            (CHOREOPS_REWARD_SUBENTRY_TYPE, LernTauschChoreOpsRewardSubentryFlow),
        ):
            # A type that already holds a subentry stays, so an existing
            # mapping can still be edited or deleted.
            if offered or config_entry.get_subentries_of_type(kind):
                flows[kind] = flow
        return flows

    @staticmethod
    def _hass_of(config_entry: ConfigEntry) -> HomeAssistant | None:
        """
        Return the Home Assistant the entry lives in, if it is set up.

        The coordinator is the entry's runtime data, and it knows its Home
        Assistant. An entry that is not set up yet has no runtime data -- and
        then there is no ChoreOps to map into either.
        """
        runtime_data = getattr(config_entry, "runtime_data", None)
        hass = getattr(runtime_data, "hass", None)
        return hass if isinstance(hass, HomeAssistant) else None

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
        # One entry, one store: all entries would share ``lerntausch.data``
        # (the manifest's ``single_config_entry`` makes core abort first).
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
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



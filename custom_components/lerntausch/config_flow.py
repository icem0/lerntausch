"""
Config flow for the LernTausch integration (AP07, real 2026.x glue AP12, AP14, AP15).

UI-only, single ``device`` entry (see ``manifest.json``). The user step asks for
a display title plus optional child names, validates the input and creates the
entry data consumed by ``async_setup_entry``. A blank title or a malformed child
list aborts setup by raising ``ConfigAuthFailed`` -- the core config-flow error
imported from ``homeassistant.config_entries`` (``homeassistant/config`` and
``InvalidAuth`` never existed in core; the real surface is ``ConfigFlow``,
``ConfigFlowResult`` and ``ConfigAuthFailed``, see ``docs/config_ui.md`` §1-2).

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

AP15 adds the child **config subentries** (``docs/config_ui.md`` §2.2, core 2025.3+):
``async_get_supported_subentry_types`` offers one ``child`` entry type backed by
:class:`LernTauschChildSubentryFlow`, whose ``async_step_user`` adds a subentry with
``unique_id`` = the child id, whose ``async_step_reconfigure`` edits it through
``async_update_reload_and_abort(entry, subentry, ...)`` and whose removal core drives
through ``hass.config_entries.async_remove_subentry`` -- there is no remove step to
implement. A malformed child form is surfaced as a form **error** (like the options
flow of AP14) so the user can fix it instead of losing the entry.

The keys, defaults, validation and the ``Child`` conversion of that data live in
``logic/children.py`` (rule 1 in ``docs/WORKINGPLAN.md`` §5); this file only moves
values between the form and the entry/subentry. The children are seeded into the
stored ``State`` by the coordinator on first setup and, once subentries exist,
derived from them again (Q3: subentry is the source of truth). Deeper configuration
(tasks, rules) is AP16's; grades/lockouts stay in the runtime ``State``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import (
    ConfigAuthFailed,
    ConfigFlow,
    ConfigSubentryFlow,
    OptionsFlowWithReload,
)

from .const import DOMAIN
from .logic import (
    CHILD_ID_KEY,
    CHILD_SUBENTRY_TYPE,
    NAME_KEY,
    child_id_for,
    normalise_child_data,
    normalise_options,
    options_defaults,
    options_suggestions,
    validate_options,
)

if TYPE_CHECKING:
    from homeassistant import ConfigEntry
    from homeassistant.config_entries import ConfigFlowResult, SubentryFlowResult

__all__ = [
    "LernTauschChildSubentryFlow",
    "LernTauschConfigFlow",
    "LernTauschOptionsFlow",
]


def _clean_title(title: object) -> str | None:
    """Return a usable display title, trimmed, or ``None`` when there is none."""
    if not isinstance(title, str) or not title.strip():
        return None
    return title.strip()


def _clean_children(children: object) -> list[str] | None:
    """Return trimmed child names, or ``None`` when the value is not a list."""
    if not isinstance(children, list):
        return None
    return [name.strip() for name in children if isinstance(name, str) and name.strip()]


def _without_child_id(submitted: dict[str, object]) -> dict[str, object]:
    """Drop the form's optional ``child_id`` key: it becomes the subentry's unique_id."""
    return {key: value for key, value in submitted.items() if key != CHILD_ID_KEY}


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
        """Offer core one child subentry type, keyed by its ``subentry_type``."""
        return {CHILD_SUBENTRY_TYPE: LernTauschChildSubentryFlow}

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult | None:
        """Ask for the display title and optional child names, then create entry."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=None)

        title = _clean_title(user_input.get("title"))
        if title is None:
            raise ConfigAuthFailed("A display title is required to set up LernTausch")

        children = _clean_children(user_input.get("children", []))
        if children is None:
            raise ConfigAuthFailed("Child names must be supplied as a list")

        data = {"title": title, "children": children}
        return self.async_create_entry(title=title, data=data)

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Change the display title and the child list of an existing entry."""
        entry = self._get_reconfigure_entry()
        if user_input is None:
            return self.async_show_form(step_id="reconfigure", data_schema=None)

        title = _clean_title(user_input.get("title"))
        if title is None:
            raise ConfigAuthFailed("A display title is required to reconfigure LernTausch")

        current = entry.data if isinstance(entry.data, dict) else {}
        children = _clean_children(user_input.get("children", current.get("children", [])))
        if children is None:
            raise ConfigAuthFailed("Child names must be supplied as a list")

        data = {"title": title, "children": children}
        return self.async_update_reload_and_abort(entry, data=data, title=title)


class LernTauschChildSubentryFlow(ConfigSubentryFlow):
    """One enrolled child as an editable subentry of the entry: add, change, remove."""

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Ask for one child and add it as a ``child`` subentry of the entry."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=None)

        try:
            data = normalise_child_data(_without_child_id(user_input))
            child_id = child_id_for(user_input.get(CHILD_ID_KEY), data[NAME_KEY])
        except ValueError as err:
            return self.async_show_form(step_id="user", errors={"child": str(err)})

        configured = {
            subentry.unique_id
            for subentry in self._get_entry().get_subentries_of_type(CHILD_SUBENTRY_TYPE)
        }
        if child_id in configured:
            return self.async_show_form(
                step_id="user",
                errors={"child_id": f"Child id {child_id} is already enrolled"},
            )
        return self.async_create_entry(title=str(data[NAME_KEY]), data=data, unique_id=child_id)

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> SubentryFlowResult:
        """Change one child subentry, keeping its ``unique_id`` (its child id)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        if user_input is None:
            return self.async_show_form(step_id="reconfigure", data_schema=None)

        merged = dict(subentry.data)
        merged.update(_without_child_id(user_input))
        try:
            data = normalise_child_data(merged)
        except ValueError as err:
            return self.async_show_form(step_id="reconfigure", errors={"child": str(err)})
        return self.async_update_reload_and_abort(entry, subentry, data=data)


class LernTauschOptionsFlow(OptionsFlowWithReload):
    """Global knobs of an already-configured entry: reload, never a listener."""

    async def async_step_init(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Show the knobs with the entry's current values, then store them."""
        if user_input is not None:
            try:
                data = normalise_options(user_input)
            except ValueError as err:
                return self.async_show_form(step_id="init", errors={"options": str(err)})
            return self.async_create_entry(data=validate_options(data))

        entry = self.config_entry
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                options_defaults(),
                options_suggestions(entry.options if entry is not None else None),
            ),
        )

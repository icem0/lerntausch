"""
Config flow for the LernTausch integration (AP07, real 2026.x glue AP12, AP14).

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

The keys, defaults and validation of those knobs live in ``logic/options.py``
(rule 1 in ``docs/config_ui.md`` §6 / ``docs/WORKINGPLAN.md`` §5); this file only
moves values between the form and the entry. The children are seeded into the
stored ``State`` by the coordinator on first setup; deeper configuration (tasks,
rules, grades) lives in the frontend and services layers, not in this flow.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigAuthFailed, ConfigFlow, OptionsFlowWithReload

from .const import DOMAIN
from .logic import (
    normalise_options,
    options_defaults,
    options_suggestions,
    validate_options,
)

if TYPE_CHECKING:
    from homeassistant import ConfigEntry
    from homeassistant.config_entries import ConfigFlowResult

__all__ = ["LernTauschConfigFlow", "LernTauschOptionsFlow"]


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


class LernTauschConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single user-driven config step plus the reconfigure step of the device."""

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> LernTauschOptionsFlow:
        """Offer core the options flow whose result is stored in ``entry.options``."""
        return LernTauschOptionsFlow()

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

"""
Config flow for the LernTausch integration (AP07, real 2026.x glue in AP12).

UI-only, single ``device`` entry (see ``manifest.json``). The user step asks for
a display title plus optional child names, validates the input and creates the
entry data consumed by ``async_setup_entry``. A blank title or a malformed child
list aborts setup by raising ``ConfigAuthFailed`` -- the core config-flow error
imported from ``homeassistant.config_entries`` (``homeassistant/config`` and
``InvalidAuth`` never existed in core; the real surface is ``ConfigFlow``,
``ConfigFlowResult`` and ``ConfigAuthFailed``, see ``docs/config_ui.md`` §1-2).
The children are seeded into the stored ``State`` by the coordinator on first
setup; deeper configuration (tasks, rules, grades) lives in the frontend and
services layers, not in this flow.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigAuthFailed, ConfigFlow

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigFlowResult

__all__ = ["LernTauschConfigFlow"]


class LernTauschConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single user-driven config step for the LernTausch device."""

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult | None:
        """Ask for the display title and optional child names, then create entry."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=None)

        title = user_input.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ConfigAuthFailed("A display title is required to set up LernTausch")

        clean_title = title.strip()
        children_raw = user_input.get("children", [])
        if not isinstance(children_raw, list):
            raise ConfigAuthFailed("Child names must be supplied as a list")

        children: list[str] = []
        for name in children_raw:
            if isinstance(name, str) and name.strip():
                children.append(name.strip())
        data = {"title": clean_title, "children": children}
        return self.async_create_entry(title=clean_title, data=data)

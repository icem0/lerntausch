"""
Config flow for the LernTausch integration (AP07).

UI-only, single ``device`` entry (see ``manifest.json``). The user step asks for
a display title plus optional child names, validates the input and creates the
entry data consumed by ``async_setup_entry``. A blank title or a malformed child
list aborts setup by raising ``InvalidAuth``. The children are seeded into the
stored ``State`` by the coordinator on first setup; deeper configuration (tasks,
rules, grades) lives in the frontend and services layers, not in this flow.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config import ConfigFlow, InvalidAuth

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.config import ConfigResult

__all__ = ["LernTauschConfigFlow"]


class LernTauschConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single user-driven config step for the LernTausch device."""

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigResult | None:
        """Ask for the display title and optional child names, then create entry."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=None)

        title = user_input.get("title")
        if not isinstance(title, str) or not title.strip():
            raise InvalidAuth("A display title is required to set up LernTausch")

        clean_title = title.strip()
        children_raw = user_input.get("children", [])
        if not isinstance(children_raw, list):
            raise InvalidAuth("Child names must be supplied as a list")

        children: list[str] = []
        for name in children_raw:
            if isinstance(name, str) and name.strip():
                children.append(name.strip())
        data = {"title": clean_title, "children": children}
        return self.async_create_entry(title=clean_title, data=data)

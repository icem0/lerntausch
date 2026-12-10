"""
Tests for the config panel of the integration (**AP21**).

The panel is the integration's own page under **Settings > Devices & services**
(``docs/dashboard_integration.md`` §4). What is under test here is the glue:
that the entry registers the panel, that the panel carries the domain of the
integration (which is what makes it open from the config entry), that it loads
the **same** module the cards load, and that the unload takes it off the
frontend again.

The panel itself is **optional**: a Home Assistant without the ``panel_custom``
integration, or an installation without the built frontend module, still sets
the entry up -- the configuration is changed in the config subentries anyway.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, DATA_PANELS

from custom_components.lerntausch import async_setup_entry, async_unload_entry
from custom_components.lerntausch.const import DOMAIN, FRONTEND_MODULE_URL_PATH
from custom_components.lerntausch.frontend_resources import FRONTEND_SNAPSHOT_KEY
from custom_components.lerntausch.panel_registration import (
    PANEL_ICON,
    PANEL_OWNER_KEY,
    PANEL_TITLE,
    PANEL_URL_PATH,
    PANEL_WEB_COMPONENT,
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def panels(hass: HomeAssistant) -> dict[str, object]:
    """Return the panels the frontend holds, by their url path."""
    return hass.data.get(DATA_PANELS, {})


def panel_of(hass: HomeAssistant) -> object:
    """Return the panel of this integration."""
    return panels(hass)[PANEL_URL_PATH]


def make_entry(entry_id: str = "eid") -> ConfigEntry:
    """Return a config entry of this integration."""
    return ConfigEntry(entry_id, {"title": "Fam", "children": ["Ada"]})


def test_the_entry_registers_the_panel() -> None:
    """A setup entry registers the panel of the integration."""
    hass = HomeAssistant()
    entry = make_entry()
    asyncio.run(async_setup_entry(hass, entry))
    expect(PANEL_URL_PATH in panels(hass), "the panel is registered")
    panel = panel_of(hass)
    expect(panel.config_panel_domain == DOMAIN, "the panel is the config panel of the domain")
    expect(panel.require_admin is True, "the panel is admin-only")
    expect(panel.sidebar_title == PANEL_TITLE, "the panel has a title in the sidebar")
    expect(panel.sidebar_icon == PANEL_ICON, "the panel has an icon in the sidebar")
    expect(
        panel.config["_panel_custom"]["name"] == PANEL_WEB_COMPONENT,
        "the panel is rendered by our own web component",
    )
    expect(
        panel.config["_panel_custom"]["handle_safe_area"] is False,
        "the panel keeps the safe-area padding of core",
    )
    expect(
        panel.config["config_entry_id"] == entry.entry_id,
        "the panel reads the document of the entry it belongs to",
    )


def test_the_panel_loads_the_module_the_frontend_serves() -> None:
    """The panel's module is the one the integration already serves."""
    hass = HomeAssistant()
    asyncio.run(async_setup_entry(hass, make_entry()))
    panel = panel_of(hass)
    module = panel.config["_panel_custom"]["module_url"]
    loaded = set(hass.data[DATA_EXTRA_MODULE_URL].urls)
    expect(module in loaded, "the panel loads the module the frontend loads")
    expect(
        module.partition("?")[0] == FRONTEND_MODULE_URL_PATH,
        "and it is the built module of the integration",
    )


def test_the_unload_removes_the_panel() -> None:
    """Unloading the entry takes the panel off the frontend."""
    hass = HomeAssistant()
    entry = make_entry()
    asyncio.run(async_setup_entry(hass, entry))
    expect(PANEL_URL_PATH in panels(hass), "the panel is registered")
    asyncio.run(async_unload_entry(hass, entry))
    expect(PANEL_URL_PATH not in panels(hass), "the panel is gone after the unload")
    expect(PANEL_OWNER_KEY not in hass.data, "the entry does not own the panel any more")


def test_a_second_entry_does_not_register_a_second_panel() -> None:
    """The url path is unique, so the second entry of a run gets no panel."""
    hass = HomeAssistant()
    asyncio.run(async_setup_entry(hass, make_entry("eid1")))
    first = panel_of(hass)
    asyncio.run(async_setup_entry(hass, make_entry("eid2")))
    expect(len(panels(hass)) == 1, "there is one panel")
    expect(panel_of(hass) is first, "and it is the one the first entry registered")
    expect(
        hass.data[PANEL_OWNER_KEY] == "eid1",
        "the first entry owns the panel",
    )


def test_a_setup_without_panel_custom_does_not_break_the_entry() -> None:
    """``panel_custom`` is optional: a Home Assistant without it still sets up."""
    hass = HomeAssistant()
    entry = make_entry()
    module = sys.modules.pop("homeassistant.components.panel_custom")
    # A ``None`` in ``sys.modules`` makes the import fail the way a missing
    # integration does (``import of ... halted; None in sys.modules``).
    sys.modules["homeassistant.components.panel_custom"] = None  # type: ignore[assignment]
    try:
        ok = asyncio.run(async_setup_entry(hass, entry))
    finally:
        sys.modules["homeassistant.components.panel_custom"] = module
    expect(ok is True, "the entry sets up without the panel")
    expect(panels(hass) == {}, "and no panel is registered")
    expect(
        entry.runtime_data is not None,
        "the rest of the entry is set up as usual",
    )


def test_a_setup_without_the_frontend_module_still_works() -> None:
    """An installation without the built module has no panel -- and no failure."""
    with TemporaryDirectory() as config_dir:
        hass = HomeAssistant(config_dir)
        entry = make_entry()
        ok = asyncio.run(async_setup_entry(hass, entry))
        expect(ok is True, "the entry sets up without a frontend module")
        expect(panels(hass) == {}, "and no panel is registered")
        expect(
            FRONTEND_SNAPSHOT_KEY not in hass.data,
            "no half-built snapshot is left on the run",
        )


def test_the_panel_is_registered_once_per_run() -> None:
    """A reload of the entry registers the panel again, not a second one."""
    hass = HomeAssistant()
    entry = make_entry()
    asyncio.run(async_setup_entry(hass, entry))
    asyncio.run(async_unload_entry(hass, entry))
    asyncio.run(async_setup_entry(hass, entry))
    expect(len(panels(hass)) == 1, "there is one panel after the reload")
    expect(
        hass.data[PANEL_OWNER_KEY] == entry.entry_id,
        "and the entry owns it again",
    )


def test_the_module_url_is_the_served_one() -> None:
    """The panel's module url is the snapshot the run serves."""
    hass = HomeAssistant()
    asyncio.run(async_setup_entry(hass, make_entry()))
    snapshot = hass.data[FRONTEND_SNAPSHOT_KEY]
    served = hass.http.static_paths[FRONTEND_MODULE_URL_PATH].path
    module = panel_of(hass).config["_panel_custom"]["module_url"]
    expect(
        module.partition("?")[0] == FRONTEND_MODULE_URL_PATH,
        "the panel loads the module of the integration",
    )
    expect(
        Path(served) == Path(snapshot.paths[FRONTEND_MODULE_URL_PATH]),
        "which is served out of the snapshot of this run",
    )

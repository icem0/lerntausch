"""
Tests for the LernTausch integration entrypoints (AP07, 2026.x glue AP12, AP14).

The fake hass from ``conftest.py`` drives ``async_setup`` (services + WebSocket
commands, ``CONFIG_SCHEMA``), ``async_setup_entry`` (``entry.runtime_data`` plus
the ``hass.data`` bucket the services/websocket handlers still resolve through,
and since AP14 the re-read ``entry.options``) and ``async_unload_entry``.
"""

from __future__ import annotations

import asyncio

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import (
    CONFIG_SCHEMA,
    DOMAIN,
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.const import (
    DEFAULT_LOCKOUT_MIN,
    FRONTEND_ASSET_URL_PATHS,
    FRONTEND_MODULE_URL_PATH,
    STORAGE_KEY,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.frontend_resources import FRONTEND_SNAPSHOT_KEY
from custom_components.lerntausch.services import SERVICE_NAMES
from custom_components.lerntausch.websocket_api import COMMANDS
from custom_components.lerntausch.ws_registry import approver_ids


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_setup_registers_coordinator() -> None:
    """A single device entry registers one coordinator under the domain."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    expect(DOMAIN in hass.data, "domain registered on hass.data")
    coordinator = hass.data[DOMAIN]["eid"]
    names = [child.name for child in coordinator.state.children]
    expect(names == ["Ada"], "coordinator seeded from the entry children")
    expect(hass._storage.get(STORAGE_KEY) is not None, "state persisted under the storage key")


def test_setup_entry_stores_runtime_data() -> None:
    """The coordinator hangs on ``entry.runtime_data`` and on the hass.data bucket."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    expect(isinstance(entry.runtime_data, LernTauschCoordinator), "coordinator on runtime_data")
    expect(hass.data[DOMAIN]["eid"] is entry.runtime_data, "the bucket still resolves it")


def test_async_setup_registers_actions_before_entry() -> None:
    """Services and WS commands exist before any config entry was created."""
    hass = HomeAssistant()
    ok = asyncio.run(async_setup(hass, {}))
    expect(ok is True, "async_setup reports success")
    expect(hass.services.names() == set(SERVICE_NAMES), "actions registered without an entry")
    expect(len(hass.websocket._commands) == len(COMMANDS), "WS commands registered too")  # type: ignore[attr-defined]
    expect(DOMAIN not in hass.data, "async_setup created no entry data")


def test_config_schema_is_entry_only() -> None:
    """
    ``async_setup`` needs a CONFIG_SCHEMA: no YAML options for the domain.

    The shim models only the acceptance shape (``docs/STATUS.md`` keeps this glue
    on the untested list), so this asserts the schema exists and is a validator.
    """
    expect(callable(CONFIG_SCHEMA), "CONFIG_SCHEMA is a schema validator")
    expect(CONFIG_SCHEMA({}) == {}, "an empty YAML config is accepted")
    expect(CONFIG_SCHEMA({DOMAIN: {}}) == {DOMAIN: {}}, "a bare domain key is accepted")
    with pytest.raises(ValueError, match="not supported"):
        CONFIG_SCHEMA({DOMAIN: {"title": "YAML is not supported"}})


def test_setup_entry_registers_frontend() -> None:
    """A setup entry loads the bundled module on the frontend (AP18 fills the hook)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    snapshot = hass.data[FRONTEND_SNAPSHOT_KEY]
    served = next(iter(hass.http.static_paths.values())).path
    expect(
        FRONTEND_MODULE_URL_PATH in {
            url.partition("?")[0] for url in hass.data[DATA_EXTRA_MODULE_URL].urls
        },
        "the built module is loaded on the frontend",
    )
    expect(
        list(hass.http.static_paths) == list(FRONTEND_ASSET_URL_PATHS),
        "one static path serves the module",
    )
    expect(
        served == snapshot.paths[FRONTEND_MODULE_URL_PATH],
        "that path is the snapshot copy of the module",
    )
    expect(
        served.startswith(snapshot.directory.name),
        "the copy, not the shipped folder, is what gets served",
    )
    expect(
        "custom_components" not in served,
        "the served file is outside the folder Marketplace replaces",
    )


def test_unload_persists_and_drops() -> None:
    """Unloading saves the state, clears runtime data and drops the entry."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    asyncio.run(async_unload_entry(hass, entry))
    expect("eid" not in hass.data[DOMAIN], "entry dropped from hass.data")
    expect(entry.runtime_data is None, "runtime_data cleared on unload")
    expect(hass._storage.get(STORAGE_KEY) is not None, "final state persisted on unload")


def test_setup_entry_applies_options() -> None:
    """The coordinator re-reads and normalises ``entry.options`` on setup."""
    hass = HomeAssistant()
    entry = ConfigEntry(
        "eid",
        {"title": "Fam", "children": ["Ada"]},
        options={"max_attempts": 4, "color_palette": ["#06d6a0"]},
    )
    asyncio.run(async_setup_entry(hass, entry))
    coordinator = hass.data[DOMAIN]["eid"]
    expect(coordinator.options["max_attempts"] == 4, "the edited knob reached the coordinator")
    expect(coordinator.options["color_palette"] == ("#06d6a0",), "the palette is normalised")
    expect(
        coordinator.options["lockout_minutes"] == DEFAULT_LOCKOUT_MIN,
        "an untouched knob keeps its const default",
    )


def test_options_flow_reloads_without_listener() -> None:
    """``OptionsFlowWithReload`` applies edits by reload: no update listener."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    expect(entry.update_listeners == [], "the integration registered no listener")
    flow = LernTauschConfigFlow.async_get_options_flow(entry)
    expect(flow.automatic_reload is True, "the options flow reloads the entry")
    expect(hass.config_entries.reloads() == [], "setup itself scheduled no reload")


def test_an_added_child_reloads_the_entry() -> None:
    """
    A child added in the UI reaches the running entry (the "only one child" bug).

    Core's subentry flow only dispatches ``SIGNAL_CONFIG_ENTRY_CHANGED``; without
    a reload the coordinator kept the children of the last setup.
    """
    from homeassistant.config_entries import ConfigSubentry

    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam"})
    asyncio.run(async_setup_entry(hass, entry))

    def child(name: str) -> ConfigSubentry:
        return ConfigSubentry(
            data={"name": name, "ha_user_id": f"u-{name}", "birth_year": 2016},
            subentry_type="child",
            title=name,
            unique_id=name.lower(),
        )

    hass.config_entries.async_add_subentry(entry, child("Ada"))
    hass.config_entries.async_add_subentry(entry, child("Ben"))
    expect(hass.config_entries.reloads() == ["eid"], "one reload for the batch")
    expect(entry.update_listeners == [], "still no update listener")


def test_a_reconfigured_subentry_does_not_reload_twice() -> None:
    """Changing a subentry keeps its id: core's own reload is not doubled."""
    from homeassistant.config_entries import ConfigSubentry

    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam"})
    subentry = ConfigSubentry(
        data={"name": "Ada", "ha_user_id": "u-ada", "birth_year": 2016},
        subentry_type="child",
        title="Ada",
        unique_id="ada",
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    asyncio.run(async_setup_entry(hass, entry))
    hass.config_entries.async_update_subentry(entry, subentry, title="Ada B.")
    expect(hass.config_entries.reloads() == [], "an edit is not a reason to reload")


def test_the_setup_registers_the_parents() -> None:
    """
    Every configured parent reaches the rights registry when the entry is set up.

    The parent accounts come from the ``parent`` subentries; the coordinator
    hands them to the registry, which is what lets a parent account without
    admin rights approve (**Q6**).
    """
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam"})
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={
                "ha_user_id": "u-cem",
                "notify_service": None,
                "notify_enabled": True,
                "own_view": True,
            },
            subentry_type="parent",
            title="Cem",
            unique_id="u-cem",
        ),
    )
    asyncio.run(async_setup_entry(hass, entry))
    expect(approver_ids(hass) == ("u-cem",), "the parent account is registered")

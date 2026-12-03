"""Tests for the LernTausch integration entrypoints (AP07)."""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant

from custom_components.lerntausch import (
    DOMAIN,
    FRONTEND_REGISTERED,
    async_setup_entry,
    async_unload_entry,
    register_frontend,
)
from custom_components.lerntausch.const import STORAGE_KEY


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_setup_registers_coordinator() -> None:
    """A single device entry registers one coordinator under the domain."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    ok = asyncio.run(async_setup_entry(hass, entry))
    expect(ok is True, "setup reports success")
    expect(DOMAIN in hass.data, "domain registered on hass.data")
    coordinator = hass.data[DOMAIN]["eid"]
    names = [child.name for child in coordinator.state.children]
    expect(names == ["Ada"], "coordinator seeded from the entry children")
    expect(hass._storage.get(STORAGE_KEY) is not None, "state persisted under the storage key")


def test_frontend_hook_reserved() -> None:
    """The card registration hook stays a no-op until AP13 fills it in."""
    expect(FRONTEND_REGISTERED is False, "frontend hook reserved")
    hass = HomeAssistant()
    expect(register_frontend(hass) is False, "hook returns False for now")


def test_unload_persists_and_drops() -> None:
    """Unloading saves the state and removes the entry from the registry."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    done = asyncio.run(async_unload_entry(hass, entry))
    expect(done is True, "unload reports success")
    expect("eid" not in hass.data[DOMAIN], "entry dropped from hass.data")
    expect(hass._storage.get(STORAGE_KEY) is not None, "final state persisted on unload")

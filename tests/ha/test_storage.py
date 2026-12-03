"""Tests for the LernTausch storage layer (AP07)."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant import HomeAssistant

from custom_components.lerntausch.const import STORAGE_KEY, STORAGE_VERSION
from custom_components.lerntausch.logic import Child, State, state_to_json, validate_state
from custom_components.lerntausch.storage import (
    async_load_state,
    async_save_state,
    migrate,
    new_store,
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_store_binds_key_and_version() -> None:
    """The store is bound to the const key and current schema version."""
    store = new_store(_hass())
    if store._key != STORAGE_KEY:
        msg = "wrong storage key"
        raise AssertionError(msg)
    if store._version != STORAGE_VERSION:
        msg = "wrong storage version"
        raise AssertionError(msg)


def _hass() -> HomeAssistant:
    """Return a fresh fake Home Assistant instance from the shim."""
    return HomeAssistant()


def test_empty_store_yields_fresh_state() -> None:
    """An uninitialised store loads as a default ``State``."""
    loaded = asyncio.run(async_load_state(_hass()))
    expect(loaded == State(), "fresh state when nothing is stored")


def test_roundtrip_is_lossless() -> None:
    """Saving then loading returns an equal, validated state."""
    hass = _hass()
    state = State(children=(Child(child_id="c1", name="Ada", grade=3),))
    asyncio.run(async_save_state(hass, state))
    loaded = asyncio.run(async_load_state(hass))
    expect(loaded == state, "roundtrip must be lossless")
    expect(validate_state(loaded) is loaded, "validate returns the instance")


def test_migrate_is_identity_for_current_version() -> None:
    """The current schema version is documented as the identity migration."""
    document = state_to_json(State(children=(Child(child_id="c1", name="Ada", grade=1),)))
    expect(migrate(document, STORAGE_VERSION) == document, "v1 migrates to itself")


def test_migrate_rejects_unknown_version() -> None:
    """A future/unknown schema version fails loudly, never silently."""
    with pytest.raises(NotImplementedError, match="not implemented"):
        migrate({"version": STORAGE_VERSION + 1}, STORAGE_VERSION + 1)


def test_load_rejects_non_mapping_document() -> None:
    """A stored non-mapping document is rejected before parsing."""
    hass = _hass()
    hass._storage = {STORAGE_KEY: 7}
    with pytest.raises(ValueError, match="not a mapping"):
        asyncio.run(async_load_state(hass))

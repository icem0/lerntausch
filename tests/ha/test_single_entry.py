"""
One LernTausch entry, one store.

All entries would share the storage key ``lerntausch.data`` -- a second entry
used to load the first one's document, drop its children and save it back. The
manifest declares ``single_config_entry``, the config flow aborts a second
setup, and an installation that already holds two entries sets up only the one
that owns the data.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ConfigEntryError

from custom_components.lerntausch import DOMAIN, async_setup_entry
from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.entry_guard import store_owner_id
from custom_components.lerntausch.logic import Child, State
from custom_components.lerntausch.storage import async_load_state, async_save_state

MANIFEST = Path(__file__).resolve().parents[2] / "custom_components" / DOMAIN / "manifest.json"


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _entry(entry_id: str, title: str, *child_ids: str) -> ConfigEntry:
    """Return an entry of the domain with one child subentry per id."""
    entry = ConfigEntry(entry_id, {"title": title})
    entry.domain = DOMAIN
    entry.title = title
    for child_id in child_ids:
        subentry = ConfigSubentry(
            data={"name": child_id.title(), "ha_user_id": None},
            subentry_type="child",
            title=child_id.title(),
            unique_id=child_id,
        )
        entry.subentries[subentry.subentry_id] = subentry
    return entry


def test_the_manifest_allows_one_entry() -> None:
    """Core aborts a second flow itself when the manifest says so."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expect(manifest.get("single_config_entry") is True, "single_config_entry is set")


def test_a_second_flow_aborts() -> None:
    """The user step aborts once an entry exists."""
    hass = HomeAssistant()
    asyncio.run(hass.config_entries.async_add(_entry("e1", "Familie")))
    flow = LernTauschConfigFlow(hass)
    result = asyncio.run(flow.async_step_user(None))
    expect(result["type"] == "abort", "the flow aborted")
    expect(result["reason"] == "single_instance_allowed", "with core's reason")


def test_the_first_flow_still_shows_the_form() -> None:
    """Without an entry the flow starts as before."""
    flow = LernTauschConfigFlow(HomeAssistant())
    result = asyncio.run(flow.async_step_user(None))
    expect(result["type"] == "form", "the form is shown")


def test_the_entry_with_the_data_owns_the_store() -> None:
    """Most subentries win, the older entry wins a tie."""
    empty = _entry("e1", "Leer")
    full = _entry("e2", "Familie", "ada", "bo")
    expect(store_owner_id([empty, full]) == "e2", "the entry with the children owns it")
    expect(store_owner_id([full, _entry("e3", "Zweit", "x", "y")]) == "e2", "tie: older")
    expect(store_owner_id([]) is None, "no entries, no owner")


def test_a_second_old_entry_does_not_overwrite_the_data() -> None:
    """Of two existing entries only the owner sets up; the stored children survive."""
    hass = HomeAssistant()
    stored = State(
        children=(
            Child(child_id="ada", name="Ada", grade=3),
            Child(child_id="bo", name="Bo", grade=5),
        ),
    )
    asyncio.run(async_save_state(hass, stored))
    owner = _entry("e1", "Familie", "ada", "bo")
    second = _entry("e2", "Neu")
    asyncio.run(hass.config_entries.async_add(owner))
    asyncio.run(hass.config_entries.async_add(second))
    asyncio.run(async_setup_entry(hass, owner))
    with pytest.raises(ConfigEntryError) as raised:
        asyncio.run(async_setup_entry(hass, second))
    expect(raised.value.translation_key == "duplicate_entry", "a translated error")
    expect("e2" not in hass.data[DOMAIN], "the second entry has no coordinator")
    children = asyncio.run(async_load_state(hass)).children
    expect([c.child_id for c in children] == ["ada", "bo"], "the stored children survived")

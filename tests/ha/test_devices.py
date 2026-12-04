"""
Tests for the child-device seam of the config subentries (AP15).

``register_child_devices`` runs in the fake ``hass`` of ``conftest.py``, whose
``homeassistant.helpers.device_registry`` stand-in keeps core's creation rules: a
device is addressed by identifiers within a config entry, a child device names its
parent by device id, and ``async_get_or_create_child_from_info`` refuses an
unregistered parent with core's ``DeviceInfoError`` (``docs/config_ui.md`` §2 cites
the same constraint, "the parent device must be created before its child devices").

What is pinned here is the shape AP15 promises -- one parent device per entry, one
child device per child subentry below it, idempotent across a reload, and nothing
below an entry that configures no subentry. Entities stay AP17's job.
"""

from __future__ import annotations

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.helpers.device_registry import (
    ChildDeviceInfo,
    DeviceInfoError,
    async_child_entries_for_config_entry,
    async_get,
)

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.devices import register_child_devices


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def with_children(**grades: int | None) -> ConfigEntry:
    """Return an entry carrying one child subentry per keyword."""
    entry = ConfigEntry("eid", {"title": "Family"})
    for index, (child_id, grade) in enumerate(grades.items()):
        entry.subentries[f"sub{index:04d}"] = ConfigSubentry(
            data={
                "name": child_id.title(),
                "grade": grade,
                "privileges": (),
                "ha_user_id": None,
                "pin": None,
            },
            subentry_type="child",
            title=child_id.title(),
            unique_id=child_id,
        )
    return entry


def test_one_parent_and_one_device_per_child() -> None:
    """Every child subentry becomes a device below the entry's own device."""
    hass = HomeAssistant()
    entry = with_children(ada=3, bo=None)
    parent_id, child_ids = register_child_devices(hass, entry)
    expect(parent_id not in child_ids, "the parent device is not one of the children")
    expect(len(child_ids) == 2, "one child device per child subentry")
    children = async_child_entries_for_config_entry(async_get(hass), entry.entry_id)
    expect(
        tuple(child.id for child in children) == child_ids,
        "the registry holds them for the entry",
    )
    expect(
        {child.parent_device_id for child in children} == {parent_id},
        "each child device hangs below the entry's device",
    )
    expect(
        tuple(child.name for child in children) == ("Ada", "Bo"),
        "a child device is named after its child",
    )
    expect(
        children[0].identifiers == {(DOMAIN, "ada")},
        "a child device is addressed by the domain and the child id",
    )


def test_registering_twice_keeps_one_device_per_child() -> None:
    """A reload re-uses the devices, since the seam is ``get_or_create``."""
    hass = HomeAssistant()
    entry = with_children(ada=3)
    first = register_child_devices(hass, entry)
    second = register_child_devices(hass, entry)
    expect(first == second, "the same device ids come back")
    expect(
        len(async_child_entries_for_config_entry(async_get(hass), entry.entry_id)) == 1,
        "the child still has exactly one device",
    )


def test_entry_without_subentries_registers_only_the_parent() -> None:
    """An entry that configures no child subentry gets no child device."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada"]})
    parent_id, child_ids = register_child_devices(hass, entry)
    expect(child_ids == (), "no child device is registered below it")
    parent_device = async_get(hass).async_get(parent_id)
    expect(parent_device.config_entry_id == entry.entry_id, "the parent device exists")


def test_parent_has_to_be_registered_first() -> None:
    """Core refuses a child device whose parent is not registered yet."""
    registry = async_get(HomeAssistant())
    with pytest.raises(DeviceInfoError, match="must be created before its child devices"):
        registry.async_get_or_create_child_from_info(
            config_entry_id="eid",
            device_info=ChildDeviceInfo(
                identifiers={(DOMAIN, "ada")},
                name="Ada",
                parent_device_id="missing",
            ),
        )
    expect(registry.async_get("missing") is None, "the unknown parent is still not registered")

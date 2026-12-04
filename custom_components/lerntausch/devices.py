"""
Child devices for the child config subentries (AP15).

Every child subentry becomes a real device in the device registry, which is what
core's child-device API since 2026.9 exposes (``docs/config_ui.md`` §2: ``ChildDeviceInfo``,
``async_get_or_create_child_from_info``, ``async_child_entries_for_config_entry``).
The seam creates one parent device per config entry -- identified by
``{DOMAIN, entry_id}`` -- and one child device below it per child, identified by
``{DOMAIN, child_id}``.

Core's ``ChildDeviceInfo`` docstring pins two rules this seam relies on: the parent
must already be registered by the same config entry (so the parent device is
created first), and a child device must belong to the same config subentry as its
parent -- neither device has a subentry here, since the entry owns the parent and
the child devices are addressed by their own identifiers.

No entities are created here: that stays AP17's job (``sensor.status``,
``number.grade``, ``button.offer_challenge`` tied to the subentry through
``config_subentry_id``), so a child device is only the addressable slot an
entity can later hang below.

Registry access is core's documented one: ``async_get(hass)`` returns the registry
core set up on ``hass.data[DATA_REGISTRY]``, and both calls below are plain
``@callback`` methods in core, so nothing is awaited.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import ChildDeviceInfo, async_get

from .const import DOMAIN
from .coordinator import configured_children

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["register_child_devices"]


def register_child_devices(hass: HomeAssistant, entry: ConfigEntry) -> tuple[str, tuple[str, ...]]:
    """
    Register the entry's parent device and one child device per child subentry.

    Returns the parent device id and the child device ids in subentry order. Both
    registry calls are ``get_or_create``, so running the seam again on a reload
    keeps one device per child instead of creating duplicates.
    """
    registry = async_get(hass)
    parent = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title or DOMAIN,
    )
    child_device_ids: list[str] = []
    for child in configured_children(entry) or ():
        child_device = registry.async_get_or_create_child_from_info(
            config_entry_id=entry.entry_id,
            device_info=ChildDeviceInfo(
                identifiers={(DOMAIN, child.child_id)},
                name=child.name,
                parent_device_id=parent.id,
            ),
        )
        child_device_ids.append(child_device.id)
    return parent.id, tuple(child_device_ids)

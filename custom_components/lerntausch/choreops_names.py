"""
The name of a ChoreOps **user** as its services take it (v0.18.6).

Checked against a real ChoreOps 1.6.0 on Home Assistant 2026.12.2: ChoreOps
names the device of an assignee ``"<name> (<entry title>)"`` -- "Anna
(ChoreOps)" -- and its shared sensors hang on a device ``"System (<entry
title>)"``. Neither text is a user name: ``approve_reward`` looks the user up
by ``"Anna"``. The name therefore comes from the sensor's state attribute
``user_name`` (ChoreOps' ``ATTR_USER_NAME``, carried by every assignee
sensor), then from the device name without the entry title; the system device
names nobody.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant import HomeAssistant
    from homeassistant.helpers.entity_registry import RegistryEntry

__all__ = ["choreops_user_name"]

#: The suffix of the identifier of ChoreOps' shared system device.
_SYSTEM_SUFFIX = "_system"


def _device(hass: HomeAssistant, entry: RegistryEntry) -> object | None:
    device_id = getattr(entry, "device_id", None)
    if not device_id:
        return None
    from homeassistant.helpers import device_registry

    return device_registry.async_get(hass).async_get(device_id)


def choreops_user_name(
    hass: HomeAssistant,
    entry: RegistryEntry,
    entry_id: str,
    label: str | None = None,
) -> str | None:
    """
    Return the user a ChoreOps sensor belongs to, ``None`` for a shared one.

    ``label`` (the entity's own name) is the last fallback, for an entity
    without a device only.
    """
    state = hass.states.get(getattr(entry, "entity_id", "") or "")
    if state is not None:
        value = state.attributes.get("user_name")
        if value is not None and str(value).strip():
            return str(value).strip()
    device = _device(hass, entry)
    if device is None:
        return label
    identifiers: set[tuple[str, ...]] = getattr(device, "identifiers", None) or set()
    if any(str(ident[-1]).endswith(_SYSTEM_SUFFIX) for ident in identifiers):
        return None
    name = str(getattr(device, "name_by_user", None) or getattr(device, "name", None) or "").strip()
    config_entry = hass.config_entries.async_get_entry(entry_id)
    title = str(getattr(config_entry, "title", "") or "")
    suffix = f" ({title})" if title else ""
    if suffix and name.endswith(suffix):
        name = name[: -len(suffix)].strip()
    return name or None

"""
LernTausch integration package: Home Assistant setup/unload glue (AP07, 2026.x glue AP12).

Registers a single ``device`` config entry (the integration type from
``manifest.json``) and hangs one ``LernTauschCoordinator`` per entry on the entry's
``runtime_data`` (the 2026.x convention) plus a ``hass.data[DOMAIN]`` bucket, which
stays the resolution path the ``services.py``/``websocket_api.py`` handlers use.

Actions/services and the WebSocket commands are registered once per run from
:func:`async_setup` -- not from ``async_setup_entry`` -- so automations can be
validated before any entry exists (quality-scale rule in ``docs/config_ui.md`` §2.4).
An integration with ``async_setup`` therefore needs a ``CONFIG_SCHEMA``: the
config-entry-only one, since YAML config is not supported. Since AP15 ``async_setup_entry``
also registers the entry's devices (one parent plus one child device per child
subentry, see ``devices.py``) -- still no entities, that stays AP17's job. Frontend card
registration is intentionally not done here: a single clean hook
(``FRONTEND_REGISTERED`` plus a ``register_frontend`` no-op) is reserved for AP18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.config_validation import config_entry_only_config_schema

from .const import DOMAIN
from .coordinator import LernTauschCoordinator
from .devices import register_child_devices
from .services import async_setup_services
from .websocket_api import register_commands

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.helpers.typing import ConfigType

__all__ = [
    "CONFIG_SCHEMA",
    "DOMAIN",
    "FRONTEND_REGISTERED",
    "async_setup",
    "async_setup_entry",
    "async_unload_entry",
    "register_frontend",
]

FRONTEND_REGISTERED = False

CONFIG_SCHEMA = config_entry_only_config_schema(DOMAIN)


def register_frontend(hass: HomeAssistant) -> bool:
    """Clean hook for frontend card registration, filled in by AP18."""
    return FRONTEND_REGISTERED


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the LernTausch services and WebSocket commands once per run."""
    await async_setup_services(hass)
    register_commands(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Create the coordinator for a config entry and register it on ``hass``."""
    coordinator = LernTauschCoordinator(hass)
    await coordinator.async_new(entry)
    register_frontend(hass)
    register_child_devices(hass, entry)
    entry.runtime_data = coordinator
    bucket = hass.data.setdefault(DOMAIN, {})
    bucket[entry.entry_id] = coordinator
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Persist the coordinator state and drop the entry from ``hass.data``."""
    bucket = hass.data.get(DOMAIN)
    coordinator = bucket.pop(entry.entry_id, None) if bucket else None
    if coordinator is not None:
        await coordinator.async_save()
    entry.runtime_data = None
    return True

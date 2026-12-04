"""
LernTausch integration package: Home Assistant setup/unload glue (AP07).

Registers a single ``device`` config entry (the integration type from
``manifest.json``) and hangs one ``LernTauschCoordinator`` per entry on
``hass.data`` under ``DOMAIN``. Frontend card registration is intentionally not
done here: a single clean hook (``FRONTEND_REGISTERED`` plus a ``register_frontend``
no-op) is reserved for AP13, which fills it in once the Lit/TS frontend exists.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import DOMAIN
from .coordinator import LernTauschCoordinator
from .services import register_services
from .websocket_api import register_commands

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

__all__ = [
    "DOMAIN",
    "FRONTEND_REGISTERED",
    "async_setup_entry",
    "async_unload_entry",
    "register_frontend",
]

FRONTEND_REGISTERED = False


def register_frontend(hass: HomeAssistant) -> bool:
    """Clean hook for frontend card registration, filled in by AP13."""
    return FRONTEND_REGISTERED


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Create the coordinator for a config entry and register it on ``hass``."""
    coordinator = LernTauschCoordinator(hass)
    await coordinator.async_new(entry)
    register_frontend(hass)
    bucket = hass.data.setdefault(DOMAIN, {})
    bucket[entry.entry_id] = coordinator
    register_services(hass)
    register_commands(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Persist the coordinator state and drop the entry from ``hass.data``."""
    bucket = hass.data.get(DOMAIN)
    coordinator = bucket.pop(entry.entry_id, None) if bucket else None
    if coordinator is not None:
        await coordinator.async_save()
    return True

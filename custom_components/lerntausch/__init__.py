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
subentry, see ``devices.py``), and since AP17 it forwards the entry to the entity
platforms of :data:`custom_components.lerntausch.const.PLATFORMS` -- one status
sensor, one grade knob and one offer button per **child config subentry** -- while
keeping the child-facing notifications and the coordinator's notification push
listener next to it. Frontend card registration is intentionally not done here: a
single clean hook (``FRONTEND_REGISTERED`` plus a ``register_frontend`` no-op) is
reserved for AP18.

Forwarding is what makes the entity ids and the subentry linkage exist at all
(``docs/entities_notifications.md`` §1), and the unload uses core's raising variant
:func:`hass.config_entries.async_unload_platforms_or_raise`, so a platform that
refuses to unload fails the unload instead of leaving a half-unloaded entry -- core
raises a translated ``ConfigEntryError`` there, which is the shape the config-entry
manager reports to the UI.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.config_validation import config_entry_only_config_schema

from .const import DOMAIN, PLATFORMS
from .coordinator import LernTauschCoordinator
from .devices import register_child_devices
from .notify_helper import LernTauschNotifier, dismiss_entry_notifications, push_child_notifications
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
    """
    Create one entry's coordinator, devices, notifications and entities.

    The order is core's own requirement (``docs/entities_notifications.md`` §1): the
    coordinator and the child devices have to exist before the platforms are
    forwarded, since an entity resolves its coordinator from ``entry.runtime_data``
    and hangs below the device AP15 created for the same child subentry. The
    notification listener is registered before the first push so a later
    transition is seen by the sidebar, and the child-facing notifications come
    last, once the sensors exist and a child has something to act on.
    """
    coordinator = LernTauschCoordinator(hass)
    await coordinator.async_new(entry)
    register_frontend(hass)
    register_child_devices(hass, entry)
    entry.runtime_data = coordinator
    bucket = hass.data.setdefault(DOMAIN, {})
    bucket[entry.entry_id] = coordinator
    notifier = LernTauschNotifier(hass, entry.entry_id, coordinator)
    coordinator.add_state_listener(notifier.sync)
    notifier.sync()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await push_child_notifications(
        hass,
        entry.entry_id,
        coordinator.state,
        coordinator.clock(),
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Persist the coordinator state and drop the entry from ``hass.data``.

    The platforms are unloaded first, so the entities -- and their listener
    clean-up -- are gone before the coordinator they hold is saved and dropped, and
    the entry's notification listener is cleared with them
    (:meth:`LernTauschCoordinator.clear_state_listeners`); core's raising variant
    means an unload that did not work out never returns ``True``. The entry's
    notifications are dismissed by tag prefix, which is the entry id's contribution
    to every tag (:func:`notify_helper.dismiss_entry_notifications`), so one unload
    leaves no notification of this entry on the approver's sidebar.
    """
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
    dismiss_entry_notifications(hass, entry.entry_id)
    bucket = hass.data.get(DOMAIN)
    coordinator = bucket.pop(entry.entry_id, None) if bucket else None
    if coordinator is not None:
        coordinator.clear_state_listeners()
        await coordinator.async_save()
    entry.runtime_data = None
    return True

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
listener next to it. Since AP18 a setup entry also registers the frontend
resources: the built module is copied into a per-process snapshot, served
under the dedicated ``/lerntausch/frontend/`` prefix and loaded as an extra
module URL with a ``?v=`` cache-bust, and unload takes it off the frontend while
the files it was served from stay until the run stops
(:mod:`custom_components.lerntausch.frontend_resources`,
``docs/dashboard_integration.md`` §9 items 1-2).

Forwarding is what makes the entity ids and the subentry linkage exist at all
(``docs/entities_notifications.md`` §1), and the unload uses core's raising variant
:func:`hass.config_entries.async_unload_platforms_or_raise`, so a platform that
refuses to unload fails the unload instead of leaving a half-unloaded entry -- core
raises a translated ``ConfigEntryError`` there, which is the shape the config-entry
manager reports to the UI.

Since **AP76** the entry also owns the **ChoreOps bridge**
(:mod:`custom_components.lerntausch.choreops_bridge`): it watches the
reward-status sensors of the mapped pairs and reports the parents' decisions
back to ChoreOps. The bridge is set up with the entry and unloaded with it
(``entry.async_on_unload(...)``), so an unloaded entry keeps neither a listener
nor the coordinator.

Since **AP21** the entry also owns the **config panel**
(:mod:`custom_components.lerntausch.panel_registration`): the integration's own
page under **Settings > Devices & services**, registered with
``config_panel_domain`` and removed again on the unload. It is a read-only
overview of the configuration -- the config subentries stay the way it is
changed -- and it is optional: a Home Assistant without ``panel_custom`` still
sets the entry up.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.helpers.config_validation import config_entry_only_config_schema

from .const import DOMAIN, PLATFORMS, RELOADING_KEY

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.helpers.typing import ConfigType

    from .coordinator import LernTauschCoordinator

__all__ = [
    "CONFIG_SCHEMA",
    "DOMAIN",
    "async_setup",
    "async_setup_entry",
    "async_unload_entry",
]

CONFIG_SCHEMA = config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """
    Register the LernTausch services and WebSocket commands once per run.

    The two registrars are imported here, not at module scope: core imports
    this package on its way to ``config_flow.py``, and a failure in the
    service or WebSocket glue must not turn into "Invalid handler specified"
    for the config dialog. The dialog then loads even while the rest of the
    integration is being fixed.
    """
    from .services import async_setup_services
    from .websocket_api import register_commands

    await async_setup_services(hass)
    register_commands(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """
    Create one entry's coordinator, devices, notifications and entities.

    The order is core's own requirement (``docs/entities_notifications.md`` §1): the
    coordinator and the child devices have to exist before the platforms are
    forwarded, since an entity resolves its coordinator from ``entry.runtime_data``
    and hangs below the device AP15 created for the same child subentry. The
    child-facing notifications come last, once the sensors exist and a child has
    something to act on. The
    frontend module of AP18 is registered next to the entry -- serving its
    snapshot and loading it on the frontend -- and it is idempotent, so a
    second entry of one run adds neither a second static path nor a second
    module URL.

    The imports are local for the same reason as in :func:`async_setup`: an
    entry may only be set up once this code actually runs, while the config
    flow has to import at any time.

    **Nothing is returned** -- core 2026.11 reads the outcome of a config
    entry setup from the exceptions it raises, not from a boolean
    (``contributors.home-assistant.io`` 2026-10-23). A failure is a raised
    ``ConfigEntryError``; the optional ChoreOps bridge never is one.
    """
    from .content_store import content_signature, content_snapshot, migrate_content
    from .coordinator import LernTauschCoordinator
    from .devices import register_child_devices
    from .entry_guard import ensure_store_owner
    from .frontend_resources import async_register_frontend
    from .notify.cleanup import dismiss_legacy_notifications
    from .notify.delivery import push_child_notifications
    from .panel_registration import async_register_config_panel
    from .subentry_reload import async_reload_on_subentry_change, catch_up
    from .task_images import async_register_media
    from .texts import async_load_texts
    from .wakeup_timer import WakeupTimer

    # Versions up to v0.30 left their sidebar notes in the store Home Assistant
    # loads at every start. They are removed here, before anything is delivered.
    dismiss_legacy_notifications(hass)
    # A second entry from before 0.8.3 must not rebuild -- and overwrite --
    # the shared store from its own subentries.
    ensure_store_owner(hass, entry)
    # v0.19.0: tasks, sets, exercises and rewards leave the subentries, so
    # the integration page lists only children and parents.
    migrate_content(hass, entry)
    # v0.16.0: every assignment goes through task sets -- migrated once.
    from .assignment_migration import migrate_assignment

    migrate_assignment(hass, entry)
    # v0.17.0: rules become rewards of their own and exercises.
    from .reward_migration import migrate_rewards

    migrate_rewards(hass, entry)
    coordinator = LernTauschCoordinator(hass)
    before = content_snapshot(entry)
    await coordinator.async_new(entry)
    # v1.3.0: the assignment alone says who practises, not the ticks on the sets.
    from .exercise_sets_migration import migrate_exercise_sets

    if migrate_exercise_sets(hass, entry, coordinator.state):
        await coordinator.async_update(entry)
    await async_register_frontend(hass)
    # The task pictures: served from the first upload on, without a restart.
    await async_register_media(hass)
    # The config panel of AP21: the integration's own page under Settings >
    # Devices & services. It is optional, so a failure to register it is
    # reported and the entry still sets up.
    await async_register_config_panel(hass, entry)
    # A write during the setup went to the coordinator in the stash. No ``await``
    # between this and the bucket below, or the next one would be lost again.
    await catch_up(entry, coordinator, before)
    known = content_signature(entry)
    register_child_devices(hass, entry)
    entry.runtime_data = coordinator
    bucket = hass.data.setdefault(DOMAIN, {})
    bucket[entry.entry_id] = coordinator
    # The entry is back: the stash of the reload (the coordinator of the entry
    # that was reloading) is empty again.
    hass.data.get(RELOADING_KEY, {}).pop(entry.entry_id, None)
    # The texts of the notifications, in the language Home Assistant is set to.
    await async_load_texts(hass)
    # v0.17.2: the runs of the exercises on the bus.
    from .exercise_events import ExerciseWatcher

    coordinator.add_state_listener(ExerciseWatcher(hass, coordinator, entry.entry_id).sync)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Deadlines and lockout ends reach the sensors without a transition.
    timer = WakeupTimer(hass, coordinator)
    timer.start()
    coordinator.wakeup_timer = timer
    entry.async_on_unload(timer.stop)
    await push_child_notifications(
        hass,
        entry.entry_id,
        coordinator.state,
        coordinator.clock(),
    )
    await _async_setup_bridge(hass, entry, coordinator)
    # A subentry added or removed in the UI reloads the entry: core only calls
    # update listeners for that, and this integration has none.
    async_reload_on_subentry_change(hass, entry, known)


async def _async_setup_bridge(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
) -> None:
    """
    Set up the **ChoreOps bridge** of the entry and unload it with it.

    The bridge watches the reward-status sensors of the mapped pairs and
    reports the parents' decisions back to ChoreOps. Its listener is
    registered with ``entry.async_on_unload(...)``: an unloaded entry must
    not keep a listener (and with it the coordinator) alive.
    """
    from .choreops_bridge import ChoreOpsBridge

    if not coordinator.choreops_links:
        # The link is optional (v0.8.1): no mapping -- or the link switched
        # off -- means no bridge, no listener and nothing about ChoreOps.
        return
    bridge = ChoreOpsBridge(hass, entry.entry_id, coordinator)
    try:
        await bridge.async_setup()
    except Exception:  # noqa: BLE001 - an optional neighbour never stops the entry
        _LOGGER.warning(
            "ChoreOps link could not be set up; LernTausch runs without it",
            exc_info=True,
        )
        await bridge.async_unload()
        return
    coordinator.choreops_bridge = bridge
    entry.async_on_unload(bridge.async_unload)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """
    Persist the coordinator state and drop the entry from ``hass.data``.

    The platforms are unloaded first, so the entities -- and their listener
    clean-up -- are gone before the coordinator they hold is saved and dropped, and
    core's raising variant means an unload that did not work out raises. The entry's
    notifications are sent only through the targets its subentries name, so nothing
    is left on any sidebar when the entry unloads. The
    frontend module of AP18 is unloaded with the entry: its module URL comes
    off the frontend, so no dashboard keeps a LernTausch card, while the asset
    snapshot it was served from stays for the rest of the run -- core has no
    static-path removal, and keeping the files is what makes re-adding the entry
    without a restart still serve them (:func:`frontend_resources.remove_frontend`,
    ``docs/dashboard_integration.md`` §9 item 2).

    **Nothing is returned** -- core 2026.11 reads the outcome of an unload
    from the exceptions it raises, not from a boolean.
    """
    from .frontend_resources import remove_frontend
    from .panel_registration import remove_config_panel

    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
    remove_frontend(hass)
    # The config panel of AP21 leaves the frontend with the entry.
    remove_config_panel(hass, entry)
    bucket = hass.data.get(DOMAIN)
    coordinator = bucket.pop(entry.entry_id, None) if bucket else None
    if coordinator is not None:
        coordinator.clear_state_listeners()
        await coordinator.async_save(now=True)
    entry.runtime_data = None

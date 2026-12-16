"""
Reload the entry when a config subentry is **added or removed**.

Core's subentry flow adds a subentry through
``ConfigEntries.async_add_subentry`` and a removal goes through
``async_remove_subentry``. Neither reloads the entry: both only call the
entry's *update listeners* and dispatch ``SIGNAL_CONFIG_ENTRY_CHANGED``
(``homeassistant/config_entries.py``, ``_async_save_and_notify``). LernTausch
has no update listener -- core forbids one next to ``OptionsFlowWithReload``
and next to ``async_update_reload_and_abort`` -- so until this module a child,
a task or a rule added in the UI stayed invisible to the running coordinator:
the config panel and the cards showed only the children that existed when the
entry was last set up (the "only one child" report of December 2026).

The fix listens to the documented dispatcher signal instead of registering an
update listener: when the **set of subentry ids** of this entry changes -- or, since v0.19.0,
the set of stored tasks, task sets, exercises and rewards (``content_store.py``), the
entry is reloaded once. A *reconfigured* subentry keeps its id, so the reload
core's ``async_update_reload_and_abort`` already schedules is not doubled.

**The reloading entry stays answerable.** The reload takes the coordinator out of
the ``hass.data[DOMAIN]`` bucket for a moment (the unload drops it), and the
panel reads the document right after a write -- that read landed in the gap and
was refused with "no LernTausch entry is set up on this Home Assistant". The
coordinator of the entry therefore waits in the **stash**
(:data:`custom_components.lerntausch.const.RELOADING_KEY`) while the entry
reloads; the resolution finds it there
(:func:`custom_components.lerntausch.services_target.resolve_entry`), and the
setup of the reloaded entry empties the stash again.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntryChange
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, RELOADING_KEY
from .content_store import content_signature

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["async_reload_on_subentry_change"]


def async_reload_on_subentry_change(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload ``entry`` once the set of its subentries changes (add or remove)."""
    known = content_signature(entry)
    listening = True

    def stop() -> None:
        nonlocal listening
        if listening:
            listening = False
            unsubscribe()

    @callback
    def changed(change: ConfigEntryChange, changed_entry: ConfigEntry) -> None:
        if not listening or change is not ConfigEntryChange.UPDATED:
            return
        if changed_entry.entry_id != entry.entry_id:
            return
        if content_signature(changed_entry) == known:
            return
        # One reload is enough: the reloaded entry listens again with the new
        # set, so a batch of additions (the catalog import) reloads once.
        stop()
        _stash_coordinator(hass, entry.entry_id)
        hass.config_entries.async_schedule_reload(entry.entry_id)

    unsubscribe = async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, changed)
    entry.async_on_unload(stop)


def _stash_coordinator(hass: HomeAssistant, entry_id: str) -> None:
    """Keep the coordinator of the reloading entry where the resolution finds it."""
    bucket = hass.data.get(DOMAIN)
    coordinator = bucket.get(entry_id) if isinstance(bucket, dict) else None
    if coordinator is None:
        return
    stash = hass.data.setdefault(RELOADING_KEY, {})
    stash[entry_id] = coordinator

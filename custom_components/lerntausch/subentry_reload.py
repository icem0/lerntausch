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

**A write of the content store is not torn in half.** The panel writes the
content in several steps (a task goes, then the sets, then the exercises), and
core starts the reload **eagerly** -- the entry would be set up again while the
write is still running, and the new coordinator would read a half-written
content store. The reload of a content write therefore waits one turn of the
loop: the write is finished when the entry is set up again.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntryChange
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, RELOADING_KEY
from .content_store import content_records, content_signature, content_snapshot

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["async_reload_on_subentry_change", "catch_up", "reload_entry_soon"]


async def catch_up(
    entry: ConfigEntry, coordinator: LernTauschCoordinator, before: tuple[object, object]
) -> None:
    """
    Give a new coordinator every write that came in since ``before``, its first read.

    While the entry is set up again a write of the panel goes to the coordinator
    in the stash, and the new one had read the entry before it: the page showed
    the state from before the write (v1.4.1). The entry is therefore read again
    until it did not change; the caller publishes the coordinator without another
    ``await``.
    """
    while (now := content_snapshot(entry)) != before:
        before = now
        await coordinator.async_update(entry)


def async_reload_on_subentry_change(
    hass: HomeAssistant, entry: ConfigEntry, known: frozenset[str] | None = None
) -> None:
    """
    Reload ``entry`` once the set of its subentries changes (add or remove).

    ``known`` is the set the entities were created from: a change since then
    reloads the entry right away.
    """
    known = content_signature(entry) if known is None else known
    if content_signature(entry) != known:
        reload_entry_soon(hass, entry.entry_id)
        return
    known_records = content_records(entry)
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
        if content_records(changed_entry) != known_records:
            # A write of the content store: it changes in several steps, and
            # the entry must not be set up again while it is half written.
            _schedule_reload(hass, entry.entry_id)
            return
        hass.config_entries.async_schedule_reload(entry.entry_id)

    unsubscribe = async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, changed)
    entry.async_on_unload(stop)


def reload_entry_soon(hass: HomeAssistant, entry_id: str) -> None:
    """Reload the entry after a write that kept its ids; it stays answerable meanwhile."""
    _stash_coordinator(hass, entry_id)
    _schedule_reload(hass, entry_id)


def _schedule_reload(hass: HomeAssistant, entry_id: str) -> None:
    """
    Reload the entry in the next turn of the loop -- not in the middle of a write.

    A write of the panel changes the content store in **several steps**: a task
    goes, then the task sets, then the exercises. Core reloads the entry as
    soon as the content changes, and it starts that reload **eagerly**: the
    entry is unloaded and set up again while the write is still running. The
    new coordinator then reads a *half-written* content store -- an exercise
    that names a task that is already gone -- and the page shows that stale
    exercise. Saving it was refused with "unknown tasks", and the child got no
    task at all, because an entry with an exercise hands out only the tasks of
    its runs.

    Waiting one turn lets the write finish first: the content store is whole
    when the entry is set up again.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        # No loop to wait for (a synchronous call): reload right away.
        hass.config_entries.async_schedule_reload(entry_id)
        return

    async def reload() -> None:
        """Wait for the running write, then let core reload the entry."""
        await asyncio.sleep(0)
        hass.config_entries.async_schedule_reload(entry_id)

    hass.async_create_task(reload())


def _stash_coordinator(hass: HomeAssistant, entry_id: str) -> None:
    """Keep the coordinator of the reloading entry where the resolution finds it."""
    bucket = hass.data.get(DOMAIN)
    coordinator = bucket.get(entry_id) if isinstance(bucket, dict) else None
    if coordinator is None:
        return
    stash = hass.data.setdefault(RELOADING_KEY, {})
    stash[entry_id] = coordinator

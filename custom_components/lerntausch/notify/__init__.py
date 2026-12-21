"""The notification subsystem of LernTausch (v1.1.0).

The 1.0.x subsystem leaked notifications to the shared
``persistent_notification`` store after every restart. v1.1.0 rebuilds
it from scratch with three design commitments the user made explicit:

* **No target, no notification.** The layer is silent when the entry
  has no notify target configured for any recipient -- not a switch,
  not a knob, a hard rule.
* **The blocklist is hard-coded.** ``persistent_notification`` is the
  store every Home Assistant account reads, so the delivery helper
  refuses it as the **last** line of defence. No code path can bypass
  it.
* **One entry point.** :func:`deliver` is the **only** function in the
  codebase that may call ``hass.services.async_call(NOTIFY_DOMAIN, ...)``.
  Every other module goes through it.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from .delivery import (
    CHILD_FACING_KINDS,
    PARENT_FACING_KINDS,
    deliver,
    is_active,
)
from .options import (
    NotifyOptions,
    enabled_from_options,
    normalise_notify_options,
    panic_from_options,
)
from .table import (
    NotifyTarget,
    NotifyTargets,
    child_collision,
    child_target_of,
    child_targets_of,
    empty_notify_targets,
    notify_targets_of_entry,
    parent_collision,
    parent_target_of,
    parent_targets_of,
    refused_targets,
    targets_for_role,
)
from .targets import BLOCKED_NOTIFY_SERVICES, notify_tag_for
from .watcher import NotifyWatcher, dismiss_legacy_persistent_notifications

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from ..coordinator import LernTauschCoordinator

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "BLOCKED_NOTIFY_SERVICES",
    "CHILD_FACING_KINDS",
    "NotifyOptions",
    "NotifyTarget",
    "NotifyTargets",
    "NotifyWatcher",
    "PARENT_FACING_KINDS",
    "child_collision",
    "child_target_of",
    "child_targets_of",
    "deliver",
    "dismiss_legacy_persistent_notifications",
    "empty_notify_targets",
    "enabled_from_options",
    "is_active",
    "lookup_parent_notify_service",
    "normalise_notify_options",
    "notify_tag_for",
    "notify_targets_of_entry",
    "panic_from_options",
    "parent_collision",
    "parent_notify_service_of",
    "parent_target_of",
    "parent_targets_of",
    "refused_targets",
    "setup_notify_layer",
    "targets_for_role",
]

_TABLES: dict[str, NotifyTargets] = {}
_WATCHERS: dict[str, NotifyWatcher] = {}
_OPTIONS: dict[str, NotifyOptions] = {}


def _table_for(entry_id: str) -> NotifyTargets:
    return _TABLES.get(entry_id, empty_notify_targets())


def _options_for(entry_id: str) -> NotifyOptions:
    return _OPTIONS.get(entry_id, normalise_notify_options(None))


def _watcher_for(entry_id: str) -> NotifyWatcher | None:
    return _WATCHERS.get(entry_id)


def _refresh_watcher(
    entry_id: str,
    targets: NotifyTargets,
    options: NotifyOptions,
) -> None:
    watcher = _WATCHERS.get(entry_id)
    if watcher is not None:
        watcher.update(targets, options)


def child_notify_service_of(entry_id: str, child_id: str) -> str | None:
    return _table_for(entry_id).children.get(child_id)


def lookup_parent_notify_service(parent_id: str) -> str | None:
    """Return the service the parent ``parent_id`` is configured to, ``None`` for none.

    v1.1.0: the WS document does not know which entry the parent belongs
    to (the test fixture builds a coordinator without going through the
    integration setup), so this helper searches every table that has
    been registered. The fallback is the right shape: a single parent
    id maps to at most one entry, and the WS view is the only caller
    that does not know the entry id up front.
    """
    for _entry_id, table in _TABLES.items():
        target = table.parents.get(parent_id)
        if target is not None:
            return target
    return None


def parent_notify_service_of(entry_id: str, parent_id: str) -> str | None:
    return _table_for(entry_id).parents.get(parent_id)


def set_entry_notify_targets(
    entry_id: str,
    children: "Mapping[str, str] | None",
    parents: "Mapping[str, str] | None",
) -> NotifyTargets:
    """Replace the table of an entry with a fresh one built from the mappings."""
    table = NotifyTargets(
        children or {},
        parents or {},
    )
    _TABLES[entry_id] = table
    _refresh_watcher(entry_id, table, _options_for(entry_id))
    return table


def set_entry_notify_options(entry_id: str, options: NotifyOptions) -> None:
    _OPTIONS[entry_id] = options
    _refresh_watcher(entry_id, _table_for(entry_id), options)


async def setup_notify_layer(
    hass: "HomeAssistant",
    coordinator: "LernTauschCoordinator",
    entry_id: str,
) -> None:
    """Hook the watcher on the coordinator and clean up the sidebar.

    What this function does, in order:

    1. dismiss every persistent notification whose id starts with the
       LernTausch tag prefix (cleanup of v1.0.x leftovers);
    2. read the entry's notify options (or the defaults) and store them
       in the module cache;
    3. build the entry's notify table from the subentries the
       coordinator already knows and store it in the cache;
    4. attach the :class:`NotifyWatcher` to the coordinator's state
       listener -- it is the **only** path that may trigger a notify
       call from now on.
    """
    dismissed = await dismiss_legacy_persistent_notifications(hass)
    if dismissed:
        _LOGGER.info(
            "lerntausch: dismissed %d legacy persistent notifications on startup",
            dismissed,
        )

    entry = hass.config_entries.async_get_entry(entry_id)
    options = normalise_notify_options(
        getattr(entry, "options", None) if entry is not None else None
    )
    _OPTIONS[entry_id] = options

    if entry is None:
        children: list[dict[str, object]] = []
        parents_list: list[dict[str, object]] = []
    else:
        try:
            real_subentries = (
                list(entry.get_subentries_of_type("child"))
                if entry is not None
                else []
            )
        except Exception:  # noqa: BLE001 -- the test fixture may not implement it
            real_subentries = list(getattr(entry, "subentries", {}).values())
        children = [
            dict(getattr(subentry, "data", {}) or {})
            for subentry in real_subentries
        ]
        try:
            real_parent_subentries = list(entry.get_subentries_of_type("parent"))
        except Exception:  # noqa: BLE001
            real_parent_subentries = [
                one
                for one in getattr(entry, "subentries", {}).values()
                if getattr(one, "subentry_type", None) == "parent"
            ]
        parents_list = [
            dict(getattr(subentry, "data", {}) or {})
            for subentry in real_parent_subentries
        ]
    table = notify_targets_of_entry(children, parents_list)
    _TABLES[entry_id] = table

    watcher = NotifyWatcher(
        hass=hass,
        coordinator=coordinator,
        entry_id=entry_id,
        targets=table,
        options=options,
    )
    _WATCHERS[entry_id] = watcher
    coordinator.add_state_listener(watcher.sync)

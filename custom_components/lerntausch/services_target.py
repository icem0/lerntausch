"""
What a LernTausch service call addresses.

Every LernTausch action works on **one child of one config entry**, and the
call says which: ``config_entry_id`` picks the entry, ``child_id`` picks the
child (either the plain id an automation passes or the entity id the action
menu's dropdown offers -- the status sensor per child).

The resolution lives here so that the handler layer, the rights gate and the
WebSocket path all address a call the same way. A call that cannot be
addressed is refused with :exc:`homeassistant.exceptions.ServiceValidationError`
-- the error the actions UI shows -- and never with a silent no-op.

Since AP32 the **ambiguous** case names the entries to choose from (the title
of the entry plus its id) instead of only saying that several entries are set
up: a caller that is told "several entries" but not which ones cannot act.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .const import DOMAIN, RELOADING_KEY
from .coordinator import LernTauschCoordinator
from .entities_lookup import child_id_of_entity

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant

__all__ = [
    "entry_label",
    "resolve_child_id",
    "resolve_coordinator",
    "resolve_entry",
]


def entry_label(hass: HomeAssistant, entry_id: str) -> str:
    """
    Return a readable label for one LernTausch entry (its title, or its id).

    The **title** is what the user knows the entry by ("Familie Muster"); the
    **id** is what a ``config_entry_id`` target has to carry. The label carries
    both, so a message that names the entries to choose from lets the user
    find the id they have to send.
    """
    entries = getattr(hass, "config_entries", None)
    entry = entries.async_get_entry(entry_id) if entries is not None else None
    title = str(getattr(entry, "title", "") or "")
    return f"{title} ({entry_id})" if title else entry_id


def _target_choices(hass: HomeAssistant, bucket: Mapping[str, object]) -> str:
    """Return the entries a caller may target, ready for a message."""
    return ", ".join(entry_label(hass, str(entry_id)) for entry_id in sorted(bucket))


def _known_entries(hass: HomeAssistant) -> dict[str, object]:
    """
    Return the entries a call may address: the loaded ones and the reloading.

    An entry that **reloads** is not in the bucket for a moment (the unload
    drops its coordinator, the setup puts the new one there): the coordinator
    of such an entry waits in the stash
    (:data:`custom_components.lerntausch.const.RELOADING_KEY`), so a read in
    that window -- the panel reads the document right after a write -- still
    finds the entry. The loaded entry wins: it is the newer one.
    """
    known: dict[str, object] = {}
    stash = hass.data.get(RELOADING_KEY)
    if isinstance(stash, dict):
        known.update(stash)
    bucket = hass.data.get(DOMAIN)
    if isinstance(bucket, dict):
        known.update(bucket)
    return known


def resolve_entry(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
    *,
    source: str = "services",
) -> tuple[str, LernTauschCoordinator]:
    """
    Return the entry id and the coordinator a LernTausch service call targets.

    A missing entry, an ambiguous singleton, an unknown ``config_entry_id`` or an
    entry without a coordinator raises :exc:`ServiceValidationError`, the
    user-facing core error the actions UI reports. An entry that **reloads** is
    answerable all the same (see :func:`_known_entries`).

    ``source`` names the surface the call came from (``"services"`` or
    ``"websocket"``); it is only the prefix of the message, so a WebSocket
    client is told what *it* has to do. The ambiguous case **names the entries**
    to choose from: a message that only says "several entries are set
    up" leaves the caller without a way to pick one.
    """
    known = _known_entries(hass)
    if not known:
        msg = f"{source}: no LernTausch entry is set up on this Home Assistant"
        raise ServiceValidationError(msg)
    entry_id_raw = call_data.get("config_entry_id")
    if isinstance(entry_id_raw, str) and entry_id_raw.strip():
        entry_id = entry_id_raw.strip()
    elif len(known) == 1:
        entry_id = next(iter(known))
    else:
        msg = (
            f"{source}: multiple LernTausch entries are set up; "
            "a config_entry_id target is required "
            f"(choose one of: {_target_choices(hass, known)})"
        )
        raise ServiceValidationError(msg)
    coordinator = known.get(entry_id)
    if coordinator is None:
        msg = f"{source}: unknown config_entry_id {entry_id!r}"
        raise ServiceValidationError(msg)
    if not isinstance(coordinator, LernTauschCoordinator):
        msg = f"{source}: the targeted entry has no LernTausch coordinator"
        raise ServiceValidationError(msg)
    return entry_id, coordinator


def resolve_coordinator(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
    *,
    source: str = "services",
) -> LernTauschCoordinator:
    """Return the coordinator a LernTausch service call targets."""
    return resolve_entry(hass, call_data, source=source)[1]


def resolve_child_id(hass: HomeAssistant, value: str) -> str:
    """
    Return the ``child_id`` the action menu's child dropdown points at.

    The menu offers the children as an **entity dropdown** (the status sensor
    per child), so the value arriving here is usually an entity id like
    ``sensor.anna_status``; an automation may still pass the plain
    ``child_id``. The entity id is resolved through the entity registry, whose
    unique id is ``{entry_id}-{child_id}-status``
    (:mod:`custom_components.lerntausch.sensor`).

    A value that is neither a known LernTausch entity nor a plain child id is
    a user error and raises :exc:`ServiceValidationError`, naming the value --
    an action that silently did nothing would be worse.
    """
    if "." not in value:
        return value
    child_id = child_id_of_entity(hass, value)
    if child_id is None:
        msg = (
            f"services: {value!r} is not a LernTausch child entity; "
            "pick one of the children in the dropdown"
        )
        raise ServiceValidationError(msg)
    return child_id

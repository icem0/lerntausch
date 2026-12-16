"""
The per-child entity seam.

The three platform modules (``sensor.py``, ``number.py``, ``button.py``) all walk
the same two things, so the walk lives here once (ChoreOps keeps the same kind
of helper in ``helpers/entity_helpers.py``, see ``docs/choreops_api.md`` §4):

* which child config subentries an entry declares, together with the
  ``config_subentry_id`` core has to see for an entity to be *tied to that
  subentry* (``docs/entities_notifications.md`` §1, step 6: the
  ``AddConfigEntryEntitiesCallback`` keyword lands on
  ``entity_registry.async_get_or_create`` as ``config_subentry_id``), and
* which ``Child`` of the current ``State`` a runtime view is about, which is
  ``None`` once a transition dropped it -- a view then reports the entity as
  having no value instead of inventing one.

The child *device* AP15 created is looked up through core's non-deprecated
identifier API (:meth:`DeviceRegistry.async_get_child_device_by_identifier`,
``docs/entities_notifications.md`` §1 step 7): an entity below an existing
device must not pass a ``device_info``, because that would re-create -- and
silently move -- the device.

No entity class lives here: core resolves a platform by **module file name**
(``loader.py``: ``Integration.async_get_platforms`` imports
``f"{pkg_path}.{platform_name}"``), so the entity classes have to sit in the
files named after the platform domains.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import async_get

from .const import DOMAIN
from .content_store import subentries_of
from .logic import (
    CHILD_SUBENTRY_TYPE,
    NAME_KEY,
    Child,
    State,
    child_id_for,
)

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.helpers.device_registry import AnyDeviceEntry

__all__ = [
    "child_device_entry",
    "child_for",
    "child_subentries",
]


def child_subentries(entry: ConfigEntry) -> tuple[tuple[str, str], ...]:
    """
    Return ``(child_id, subentry_id)`` for every child subentry of ``entry``.

    The second half is what a platform hands to ``async_add_entities`` as
    ``config_subentry_id``, so an entity is registered against the subentry that
    declares its child -- not merely against the config entry. An entry without
    child subentries (the AP07 seeding shape AP15 kept for compatibility) gets
    no entities at all.
    """
    return tuple(
        (
            child_id_for(subentry.unique_id, subentry.data.get(NAME_KEY)),
            subentry.subentry_id,
        )
        for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE)
    )


def child_device_entry(
    hass: HomeAssistant,
    entry_id: str,
    child_id: str,
) -> AnyDeviceEntry | None:
    """
    Return the child device ``child_id`` names inside ``entry_id``, if registered.

    Scoped to the owning config entry, as core's own docstring states:
    "identifiers are unique within a config entry, so the lookup cannot be
    ambiguous" -- the unscoped :func:`async_get_device_id_by_identifier` is the
    deprecated counterpart and is not used here.
    """
    return async_get(hass).async_get_child_device_by_identifier((DOMAIN, child_id), entry_id)


def child_for(state: State, child_id: str) -> Child | None:
    """Return the ``Child`` a view is about, or ``None`` once it was dropped."""
    return next((child for child in state.children if child.child_id == child_id), None)

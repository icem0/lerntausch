"""
Status sensor per child; since v0.17.2 also a progress sensor per exercise.

The progress sensors live in ``exercise_sensors.py``.

One ``sensor.status`` per **child config subentry**: the sensor is registered with
that subentry's ``config_subentry_id``, hangs below the child *device* AP15
created, and shows the child's lifecycle phase plus its due-window facts
(``docs/entities_notifications.md`` §1 -- the platform module's file name *is*
the platform key, and the ``AddConfigEntryEntitiesCallback`` keyword is what
ties the entity to the subentry).

The snapshot itself is the whitelist of :func:`ws_payload_filter.entity_status_view`
(:data:`ENTITY_STATUS_FIELDS`), which is the same serialiser the WebSocket views
use (WORKINGPLAN §5 rule 2): an entity attribute is visible to *every* browser
user, so neither the ids of a challenge nor a task payload may appear here --
``logic/challenge_ids.new_challenge_id`` hashes the task into the challenge id,
and an AP02 math task id is a slug of its operands (``math-7-3``).

Since AP35 (F9) the snapshot also leaves out the data **about the person**: the
name, the class and the school type of the child are facts a sibling has no
business reading, and an entity attribute is visible to every account. They live
in the rights-filtered view instead (:func:`ws_payload_filter.child_status_view`),
which shows a child their own class and nobody else's.

The entity pushes instead of being polled (``manifest.json`` has
``iot_class: local_push``): core's :class:`helpers.entity.Entity` only writes
state on demand, so the sensor hangs a refresh on the coordinator's listener
seam (``coordinator.py``, AP17) and takes the first snapshot in
:meth:`async_added_to_hass`, core's hook for integrations.

``SensorEntity`` keeps its value in ``_attr_native_value``
(``components/sensor/entity.py``:130 warns subclasses not to set ``_attr_state``,
which is ``None`` there), so the phase is written as the sensor's native value.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.exceptions import ConfigEntryError

from .coordinator import LernTauschCoordinator
from .entities import child_device_entry, child_for, child_subentries
from .exercise_sensors import exercise_entities
from .ws_payload_filter import ENTITY_STATUS_FIELDS, entity_status_view

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

__all__ = ["LerntauschStatusEntity", "async_setup_entry", "async_unload_entry"]


class LerntauschStatusEntity(SensorEntity):
    """One child's safe status snapshot, below that child's device."""

    _attr_has_entity_name = True
    _attr_translation_key = "status"
    # local_push: nothing polls this entity, the coordinator pushes (see module
    # docstring); core's Entity.should_poll then only drives the platform's
    # scan listener for entities that poll.
    _attr_should_poll = False
    # The attributes this entity pushes are exactly the whitelist, which is also
    # what hassfest's unrecorded-attribute check wants declared
    # (helpers/entity.py:647 _unrecorded_attributes).
    _unrecorded_attributes = frozenset(ENTITY_STATUS_FIELDS)

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: LernTauschCoordinator,
        entry_id: str,
        child_id: str,
    ) -> None:
        """Bind the entity to one child of one config entry."""
        self._coordinator = coordinator
        self._child_id = child_id
        self._attr_unique_id = f"{entry_id}-{child_id}-status"
        # The child device already exists (AP15's seam); an entity that passed a
        # device_info instead would re-create and silently move it, which core
        # reports as deprecated (docs/entities_notifications.md §1 step 7).
        self.device_entry = child_device_entry(hass, entry_id, child_id)

    def refresh(self) -> None:
        """
        Write the safe snapshot of the child this entity is about.

        A child the state no longer has -- dropped by a config change -- gets no
        value rather than an invented one: core's
        :class:`components.sensor.SensorEntity` then reports the entity as
        unknown (``STATE_UNKNOWN``, ``homeassistant/const.py``).
        """
        state = self._coordinator.state
        child = child_for(state, self._child_id)
        view = (
            entity_status_view(state, child, self._coordinator.clock())
            if child is not None
            else {}
        )
        self._attr_native_value = view.get("phase")
        self._attr_extra_state_attributes = view
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """
        Take the first snapshot and hang every later one on the coordinator.

        core's own hook here: :meth:`helpers.entity.Entity.async_added_to_hass` is
        the empty base method "to be extended by integrations", and the platform
        writes an initial state right after it (``add_to_platform_finish``,
        ``helpers/entity.py``:1471).
        """
        self._coordinator.add_state_listener(self.refresh)
        self.refresh()

    async def async_will_remove_from_hass(self) -> None:
        """Drop the listener, so a removed entity stops being written."""
        self._coordinator.remove_state_listener(self.refresh)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one status sensor per child config subentry of this entry."""
    coordinator = entry.runtime_data
    if not isinstance(coordinator, LernTauschCoordinator):
        msg = f"{entry.entry_id}: no LernTausch coordinator to observe"
        raise ConfigEntryError(msg)
    for child_id, subentry_id in child_subentries(entry):
        async_add_entities(
            [
                LerntauschStatusEntity(hass, coordinator, entry.entry_id, child_id),
                *exercise_entities(hass, coordinator, entry.entry_id, child_id),
            ],
            config_subentry_id=subentry_id,
        )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Let core remove the entities; there is nothing per platform to clean up."""
    return True

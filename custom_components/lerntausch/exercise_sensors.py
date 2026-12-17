"""
The progress sensor of one child at one exercise (v0.17.2).

``sensor.<kind>_<uebung>_fortschritt``: its state is where the child stands in
its newest run of the exercise (``not_started``, ``open``, ``passed``,
``failed``, ``expired``), its attributes the counts of
:func:`.logic.exercise_progress.exercise_progress` -- right, wrong, done, left,
the grade, the pass grade, the reward and the moments. No task id and no
answer: an entity attribute is visible to every account.

The sensor hangs below the child's device and its config subentry; an exercise
added or removed reloads the entry (``subentry_reload.py``), and the setup
drops the sensors of exercises that are gone (:func:`prune_exercise_entities`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers import entity_registry

from .const import DOMAIN
from .entities import child_device_entry
from .logic.exercise_progress import PROGRESS_FIELDS, exercise_progress

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator
    from .logic.exercises import Exercise
    from .logic.models import State

__all__ = ["LerntauschExerciseEntity", "exercise_entities", "prune_exercise_entities"]

_MARK = "-exercise-"


def _meant_for(state: State, exercise: Exercise, child_id: str) -> bool:
    # An assignment names the child; a paused assignment keeps its sensor.
    return any(
        one.exercise_id == exercise.exercise_id and one.child_id == child_id
        for one in state.assignments
    )


class LerntauschExerciseEntity(SensorEntity):
    """Where one child stands at one exercise, below that child's device."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_icon = "mdi:school"
    _unrecorded_attributes = frozenset(PROGRESS_FIELDS)

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: LernTauschCoordinator,
        entry_id: str,
        child_id: str,
        exercise: Exercise,
    ) -> None:
        """Bind the sensor to one child and one exercise of one entry."""
        self._coordinator = coordinator
        self._child_id = child_id
        self._exercise_id = exercise.exercise_id
        self._attr_unique_id = f"{entry_id}-{child_id}{_MARK}{exercise.exercise_id}"
        language = str(getattr(hass.config, "language", "") or "")
        suffix = "Fortschritt" if language.startswith("de") else "progress"
        self._attr_name = f"{exercise.name} {suffix}"
        self.device_entry = child_device_entry(hass, entry_id, child_id)

    def refresh(self) -> None:
        """Write the newest run of the child at the exercise."""
        state = self._coordinator.state
        exercise = next(
            (one for one in state.exercises if one.exercise_id == self._exercise_id), None
        )
        record = (
            exercise_progress(state, exercise, self._child_id, self._coordinator.clock())
            if exercise is not None
            else {}
        )
        self._attr_native_value = record.get("status")
        self._attr_extra_state_attributes = {key: record.get(key) for key in PROGRESS_FIELDS}
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Take the first snapshot and hang every later one on the coordinator."""
        self._coordinator.add_state_listener(self.refresh)
        self.refresh()

    async def async_will_remove_from_hass(self) -> None:
        """Drop the listener, so a removed sensor stops being written."""
        self._coordinator.remove_state_listener(self.refresh)


def exercise_entities(
    hass: HomeAssistant,
    coordinator: LernTauschCoordinator,
    entry_id: str,
    child_id: str,
) -> list[LerntauschExerciseEntity]:
    """Return one progress sensor per exercise meant for the child."""
    entities = [
        LerntauschExerciseEntity(hass, coordinator, entry_id, child_id, exercise)
        for exercise in coordinator.state.exercises
        if _meant_for(coordinator.state, exercise, child_id)
    ]
    prune_exercise_entities(hass, entry_id, child_id, {one.unique_id or "" for one in entities})
    return entities


def prune_exercise_entities(
    hass: HomeAssistant, entry_id: str, child_id: str, kept: set[str]
) -> None:
    """Remove the registered progress sensors of the child whose exercise is gone."""
    registry = entity_registry.async_get(hass)
    prefix = f"{entry_id}-{child_id}{_MARK}"
    for entry in list(entity_registry.async_entries_for_config_entry(registry, entry_id)):
        unique_id = str(entry.unique_id)
        if entry.platform == DOMAIN and unique_id.startswith(prefix) and unique_id not in kept:
            registry.async_remove(entry.entity_id)

"""
Grade knob per child (AP17).

One ``number.grade`` per **child config subentry**, registered with that
subentry's ``config_subentry_id`` below the child device AP15 created -- the
child's grade is config, so the entity is an :class:`homeassistant.const.EntityCategory`
of ``CONFIG``, which keeps it out of the reach of cloud/Alexa/Google integration
and of indirect service calls to a device or area
(``homeassistant/const.py``:1026, whose ``EntityCategory`` has only ``CONFIG``
and ``DIAGNOSTIC``; the naming note is ``docs/config_ui.md`` §3).

Writing the knob goes through the ``lerntausch_set_child_grade`` service AP12
registered (:data:`custom_components.lerntausch.const.SERVICE_SET_CHILD_GRADE`),
not through a second grade rule here: the service validates the grade against
``logic/`` and persists the state, so the entity and the actions UI cannot drift
apart. The bounds shown to the user are ``const.py``'s ``MIN_GRADE``/``MAX_GRADE``,
the same ones ``services.yaml`` declares for that action's ``grade`` field.

``NumberEntity`` names its native unit/value with ``_attr_native_*``
(``components/number/entity.py``:99-103) and marks ``set_value``/``async_set_value``
``@final``, so this entity overrides ``async_set_native_value`` -- the hook a
press of the knob ends up in.

Since AP24 the class is **derived** from the child's birth year
(``logic/school.py``), so the knob is a correction for the current school year
(a change of school, a skipped year): it changes the class until the child's
subentry is saved again, and saving the subentry derives the class from the
birth year once more.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.number import NumberEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ConfigEntryError, ServiceValidationError

from .const import (
    DOMAIN,
    MAX_GRADE,
    MIN_GRADE,
    SERVICE_SET_CHILD_GRADE,
)
from .coordinator import LernTauschCoordinator
from .entities import child_device_entry, child_for, child_subentries
from .logic import validate_grade
from .notify_helper import push_child_notifications

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

__all__ = [
    "CHILD_KEY",
    "CONFIG_ENTRY_KEY",
    "GRADE_KEY",
    "LerntauschGradeEntity",
    "async_setup_entry",
    "async_unload_entry",
]

# The keys the handler of ``lerntausch_set_child_grade`` addresses a call by;
# ``services.py`` ACTION_FIELDS has the same set, and a test checks that the two
# cannot drift apart.
CHILD_KEY = "child_id"
CONFIG_ENTRY_KEY = "config_entry_id"
GRADE_KEY = "grade"


def _whole_number(value: float) -> int:
    """Return a knob value as an int, refusing a fractional one."""
    if not float(value).is_integer():
        msg = f"grade: expected a whole number, got {value!r}"
        raise ValueError(msg)
    return int(value)


class LerntauschGradeEntity(NumberEntity):
    """One child's grade, below that child's device."""

    _attr_has_entity_name = True
    _attr_translation_key = "grade"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False
    _attr_native_min_value = MIN_GRADE
    _attr_native_max_value = MAX_GRADE
    _attr_native_step = 1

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
        self._entry_id = entry_id
        self._attr_unique_id = f"{entry_id}-{child_id}-grade"
        # The child device already exists (AP15's seam); an entity that passed a
        # device_info instead would re-create -- and silently move -- it, which
        # core reports as deprecated (§1 step 7 of the research notes).
        self.device_entry = child_device_entry(hass, entry_id, child_id)

    def refresh(self) -> None:
        """Write the grade the state currently holds for this child."""
        child = child_for(self._coordinator.state, self._child_id)
        self._attr_native_value = child.grade if child is not None else None
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Start from the state's grade and keep it in step with every change."""
        self._coordinator.add_state_listener(self.refresh)
        self.refresh()

    async def async_will_remove_from_hass(self) -> None:
        """Drop the listener, so a removed entity stops being written."""
        self._coordinator.remove_state_listener(self.refresh)

    async def async_set_native_value(self, value: float) -> None:
        """
        Write this child's grade through the ``lerntausch_set_child_grade`` service.

        A knob hands core an ``int``/``float`` even at a step of 1, so a fractional
        value is refused here -- a grade is a whole school grade -- and
        :func:`custom_components.lerntausch.logic.validation.validate_grade` is what
        refuses one out of the ``MIN_GRADE``/``MAX_GRADE`` range; both come back as a
        :exc:`ServiceValidationError`, the user-facing error core reports from an
        action. The entity then re-reads the state instead of trusting the call's
        return value, which is what makes the number show what was stored.

        The write runs in the **system context**: core does not hand the knob the
        context of the browser session that turned it, so the service sees no
        account and the parent-only rule of AP31 does not fire here. That is a
        known gap of the *entity* surface (AP35/AP36 own it), and it is why the
        card offers this knob to a parent only.
        """
        try:
            grade = validate_grade(_whole_number(value), GRADE_KEY)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err
        await self.hass.services.async_call(
            DOMAIN,
            SERVICE_SET_CHILD_GRADE,
            {CHILD_KEY: self._child_id, GRADE_KEY: grade, CONFIG_ENTRY_KEY: self._entry_id},
            blocking=True,
        )
        self.refresh()
        await push_child_notifications(
            self.hass,
            self._entry_id,
            self._coordinator.state,
            self._coordinator.clock(),
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one grade knob per child config subentry of this entry."""
    coordinator = entry.runtime_data
    if not isinstance(coordinator, LernTauschCoordinator):
        msg = f"{entry.entry_id}: no LernTausch coordinator to write through"
        raise ConfigEntryError(msg)
    for child_id, subentry_id in child_subentries(entry):
        async_add_entities(
            [LerntauschGradeEntity(hass, coordinator, entry.entry_id, child_id)],
            config_subentry_id=subentry_id,
        )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Let core remove the entities; there is nothing per platform to clean up."""
    return True

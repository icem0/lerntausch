"""
Transitions bundle their writes, the unload writes at once (AP71).

Every transition used to write the whole document immediately. The coordinator
now hands it to core's ``Store.async_delay_save``: a burst of transitions is one
write, which spares SD cards. Core writes a pending document at the final write
of a stop; the unload of the entry writes it immediately.
"""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import (
    DOMAIN,
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.lerntausch.logic import Child, Rule, State, generate_math_task
from custom_components.lerntausch.storage import (
    SAVE_DELAY,
    async_load_state,
    async_save_state,
    new_store,
)

TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
STATE = State(children=(Child(child_id="ada", name="Ada", grade=3),), tasks=(TASK,), rules=(RULE,))


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup() -> tuple[HomeAssistant, ConfigEntry]:
    """Set up one entry with the child Ada."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    entry.domain = DOMAIN
    subentry = ConfigSubentry(
        data={"name": "Ada", "ha_user_id": None, "birth_year": None, "school_type": None},
        subentry_type="child",
        title="Ada",
        unique_id="ada",
    )
    entry.subentries[subentry.subentry_id] = subentry
    asyncio.run(async_save_state(hass, STATE))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    return hass, entry


def test_one_store_per_run() -> None:
    """Core answers a pending document only on the same store instance."""
    hass = HomeAssistant()
    expect(new_store(hass) is new_store(hass), "the store is shared")


def test_a_transition_bundles_its_write() -> None:
    """An offer through the service is written with the delay."""
    hass, _ = _setup()
    asyncio.run(
        hass.services.async_call(
            DOMAIN, "lerntausch_offer_challenge", {"child_id": "ada"}, blocking=True
        )
    )
    expect(new_store(hass).saves[-1] == SAVE_DELAY, "the transition waited")
    expect(len(asyncio.run(async_load_state(hass)).challenges) == 1, "the offer is readable")


def test_the_unload_writes_at_once() -> None:
    """Nothing waits for a delay once the entry is gone."""
    hass, entry = _setup()
    asyncio.run(
        hass.services.async_call(
            DOMAIN, "lerntausch_offer_challenge", {"child_id": "ada"}, blocking=True
        )
    )
    asyncio.run(async_unload_entry(hass, entry))
    expect(new_store(hass).saves[-1] == 0, "the unload wrote immediately")

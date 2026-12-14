"""
Deadlines and lockout ends reach the sensor without a transition (AP66, AP67).

The entry plans a timer for the next deadline or lockout end; when it fires,
the status sensor re-renders and an automation on ``expired``/``phase`` sees
the change. The clock is Home Assistant's, in its zone.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from conftest import (
    dt_set_default_time_zone,
    fire_timers,
    freeze_now,
    planned_timers,
)
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import (
    DOMAIN,
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.lerntausch.logic import (
    Challenge,
    Child,
    Rule,
    State,
    generate_math_task,
)
from custom_components.lerntausch.logic.timestamps import set_default_timezone
from custom_components.lerntausch.storage import async_save_state

BERLIN = ZoneInfo("Europe/Berlin")
ISSUED = datetime(2026, 12, 3, 16, 0, tzinfo=BERLIN)
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


@pytest.fixture(autouse=True)
def _clock() -> object:
    """Run in the Berlin zone with a frozen clock; restore UTC and the real clock."""
    dt_set_default_time_zone(BERLIN)
    freeze_now(ISSUED + timedelta(minutes=5))
    yield
    freeze_now(None)
    dt_set_default_time_zone(UTC)
    set_default_timezone(UTC)


def _setup(state: State) -> tuple[HomeAssistant, ConfigEntry, object]:
    """Set up one entry with the child Ada; return hass, the entry and her sensor."""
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
    asyncio.run(async_save_state(hass, state))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    sensor = hass.entity_components()["sensor"].entities_for_entry(entry.entry_id)[0]
    return hass, entry, sensor


def _with_challenge(issued_at: str) -> State:
    return State(
        children=(Child(child_id="ada", name="Ada", grade=3),),
        tasks=(TASK,),
        rules=(RULE,),
        challenges=(
            Challenge(
                challenge_id="ch1",
                child_id="ada",
                task=TASK,
                max_attempts=2,
                expiry_minutes=30,
                issued_at=issued_at,
            ),
        ),
    )


def test_the_clock_is_home_assistants_with_offset() -> None:
    """``clock()`` carries the offset of the Home Assistant zone."""
    hass, _, _ = _setup(State(children=(Child(child_id="ada", name="Ada", grade=3),)))
    expect(hass.data[DOMAIN]["eid"].clock().endswith("+01:00"), "Berlin winter offset")


def test_an_expiry_is_pushed_at_the_deadline() -> None:
    """The sensor shows ``expired`` once the planned timer fires."""
    _, _, sensor = _setup(_with_challenge(ISSUED.isoformat()))
    hass = sensor.hass
    deadline = ISSUED + timedelta(minutes=30)
    expect(planned_timers(hass) == [deadline + timedelta(seconds=1)], "one timer, at the deadline")
    expect(sensor.extra_state_attributes["expired"] is False, "open before the deadline")
    freeze_now(deadline + timedelta(seconds=1))
    expect(fire_timers(hass, deadline + timedelta(seconds=1)) == 1, "the timer fired")
    expect(sensor.extra_state_attributes["expired"] is True, "expired after it")
    expect(planned_timers(hass) == [], "nothing else to wait for")


def test_an_old_naive_challenge_still_plans_its_timer() -> None:
    """A challenge stored before 0.9.0 (naive, local time) gets the same timer."""
    _, _, sensor = _setup(_with_challenge("2026-12-03T16:00:00"))
    deadline = ISSUED + timedelta(minutes=30)
    expect(planned_timers(sensor.hass) == [deadline + timedelta(seconds=1)], "same moment")


def test_a_lockout_end_is_pushed() -> None:
    """A lockout that ends re-renders the sensor as unlocked."""
    until = ISSUED + timedelta(minutes=20)
    state = State(
        children=(
            Child(child_id="ada", name="Ada", grade=3, locked_until=until.isoformat()),
        ),
        tasks=(TASK,),
        rules=(RULE,),
    )
    _, _, sensor = _setup(state)
    hass = sensor.hass
    expect(sensor.extra_state_attributes["locked"] is True, "locked at first")
    freeze_now(until + timedelta(seconds=1))
    fire_timers(hass, until + timedelta(seconds=1))
    expect(sensor.extra_state_attributes["locked"] is False, "unlocked after the timer")


def test_the_unload_cancels_the_timer() -> None:
    """An unloaded entry leaves no timer behind."""
    hass, entry, _ = _setup(_with_challenge(ISSUED.isoformat()))
    expect(len(planned_timers(hass)) == 1, "a timer is planned")
    asyncio.run(async_unload_entry(hass, entry))
    asyncio.run(entry._async_process_on_unload())  # noqa: SLF001 - core runs it after unload
    expect(planned_timers(hass) == [], "the timer is gone")

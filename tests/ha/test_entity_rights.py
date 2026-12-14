"""
The entity surface checks the rights of the person behind it.

Core hands an entity the context of the ``number.set_value``/``button.press``
call (``entity.async_set_context``) before it runs the method. The grade knob
and the offer button pass that context on to their action, so the parent-only
rule of the service path sees the account: a child cannot lower their own grade
or offer themselves a task through an entity.
"""

from __future__ import annotations

import asyncio

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch import DOMAIN, async_setup, async_setup_entry
from custom_components.lerntausch.const import SERVICE_OFFER_CHALLENGE
from custom_components.lerntausch.logic import Child, Rule, State, generate_math_task
from custom_components.lerntausch.storage import async_save_state

TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
STATE = State(
    children=(Child(child_id="ada", name="Ada", grade=3, ha_user_id="u-ada"),),
    tasks=(TASK,),
    rules=(RULE,),
)
PARENT = User("u-parent", name="Parent", is_admin=True)
ADA = User("u-ada", name="Ada")


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup() -> tuple[HomeAssistant, object, object]:
    """Set up one entry with the child Ada; return hass, the knob and the button."""
    hass = HomeAssistant()
    for user in (PARENT, ADA):
        hass.auth.async_add_user(user)
    entry = ConfigEntry("eid", {"title": "Family"})
    entry.domain = DOMAIN
    subentry = ConfigSubentry(
        data={"name": "Ada", "ha_user_id": "u-ada", "birth_year": None, "school_type": None},
        subentry_type="child",
        title="Ada",
        unique_id="ada",
    )
    entry.subentries[subentry.subentry_id] = subentry
    asyncio.run(async_save_state(hass, STATE))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    components = hass.entity_components()
    knob = components["number"].entities_for_entry(entry.entry_id)[0]
    button = components["button"].entities_for_entry(entry.entry_id)[0]
    return hass, knob, button


def _coordinator(hass: HomeAssistant) -> object:
    """Return the entry's coordinator."""
    return hass.data[DOMAIN]["eid"]


def test_a_child_cannot_change_the_own_grade_through_the_knob() -> None:
    """``number.set_value`` from a child account is refused by the service."""
    hass, knob, _ = _setup()
    knob.async_set_context(Context(user_id=ADA.id))
    with pytest.raises(ServiceValidationError, match="parent"):
        asyncio.run(knob.async_set_native_value(1.0))
    expect(_coordinator(hass).state.children[0].grade == 3, "the grade stayed")


def test_a_parent_changes_the_grade_through_the_knob() -> None:
    """The same knob in a parent's hands writes the grade."""
    hass, knob, _ = _setup()
    knob.async_set_context(Context(user_id=PARENT.id))
    asyncio.run(knob.async_set_native_value(5.0))
    expect(_coordinator(hass).state.children[0].grade == 5, "the parent wrote the grade")


def test_a_child_cannot_offer_itself_a_task_through_the_button() -> None:
    """``button.press`` from a child account offers nothing."""
    hass, _, button = _setup()
    button.async_set_context(Context(user_id=ADA.id))
    with pytest.raises(ServiceValidationError, match="parent"):
        asyncio.run(button.async_press())
    expect(_coordinator(hass).state.challenges == (), "no challenge was offered")


def test_a_parent_offers_through_the_button() -> None:
    """A parent's press offers the task."""
    hass, _, button = _setup()
    button.async_set_context(Context(user_id=PARENT.id))
    asyncio.run(button.async_press())
    calls = [c for c in hass.services.calls() if c[1] == SERVICE_OFFER_CHALLENGE]
    expect(len(calls) == 1, "the parent's press reached the offer service")
    expect(len(_coordinator(hass).state.challenges) == 1, "a challenge is open")

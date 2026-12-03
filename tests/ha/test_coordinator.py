"""Tests for the LernTausch coordinator (AP07)."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant import ConfigEntry, HomeAssistant

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import Child, Rule, State, generate_math_task
from custom_components.lerntausch.storage import async_load_state, async_save_state

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
    lockout_minutes=DEFAULT_LOCKOUT_MIN,
)
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3),),
    tasks=(TASK,),
    rules=(RULE,),
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_new_seeds_children_from_entry() -> None:
    """First setup with an empty store seeds the entry's child names."""
    hass = HomeAssistant()
    coordinator = LernTauschCoordinator(hass)
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada", "Bo"]})
    asyncio.run(coordinator.async_new(entry))
    names = [child.name for child in coordinator.state.children]
    expect(names == ["Ada", "Bo"], "children seeded from entry names")


def test_update_reloads_stored_state() -> None:
    """``async_update`` pulls the authoritative state back from storage."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    expect(coordinator.state == STATE, "async_update reloads the stored state")


def test_request_challenge_unlocks() -> None:
    """A correct request offers a task, grades it and persists the unlock."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    challenge_id = asyncio.run(
        coordinator.async_request_challenge("c1", TASK.payload["target"], T0, seed=17)
    )
    expect(isinstance(challenge_id, str), "a challenge id is returned")
    expect(len(coordinator.state.results) == 1, "one result recorded")
    expect(coordinator.state.results[0].correct is True, "the recorded result is correct")
    child = coordinator.state.children[0]
    expect(child.privileges == (RULE.privilege,), "the rule privilege was unlocked")
    reloaded = asyncio.run(async_load_state(hass))
    expect(reloaded == coordinator.state, "the request persisted through storage")


def test_request_then_submit_across_calls() -> None:
    """A wrong request keeps the challenge open; a later submit answers it."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    wrong = TASK.payload["target"] + 1
    challenge_id = asyncio.run(
        coordinator.async_request_challenge("c1", wrong, T0, seed=17)
    )
    expect(coordinator.state.results == (), "no result after a still-open wrong attempt")
    open_here = [c for c in coordinator.state.challenges if c.challenge_id == challenge_id]
    expect(len(open_here) == 1, "the challenge is still open")
    expect(open_here[0].attempts_used == 1, "one attempt burned")
    asyncio.run(coordinator.async_submit_answer(challenge_id, TASK.payload["target"], T1))
    child = coordinator.state.children[0]
    expect(child.privileges == (RULE.privilege,), "the correct submit unlocked the privilege")
    expect(len(coordinator.state.results) == 1, "the result recorded on submit")


def test_request_rejects_unknown_child() -> None:
    """Requesting for an unknown child surfaces the workflow error."""
    hass = HomeAssistant()
    coordinator = LernTauschCoordinator(hass)
    coordinator.state = STATE
    with pytest.raises(ValueError, match="unknown child_id"):
        asyncio.run(coordinator.async_request_challenge("missing", 0, T0, seed=17))

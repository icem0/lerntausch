"""
The scoring events of AP87 and their place in the workflow.

``lerntausch_points_earned`` and ``lerntausch_level_up`` report the
gamification on the Home Assistant bus, so an automation can react to it
without reading the state.

The tests drive the real surfaces: a service call that grades an answer, and
the events the bus carries afterwards. The payload carries handles and numbers
only -- never an answer and never a task payload.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from homeassistant import HomeAssistant
from homeassistant.components.websocket_api import Connection, User

from custom_components.lerntausch.const import DOMAIN, EVENT_LEVEL_UP, EVENT_POINTS_EARNED
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    Workflow,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_APPROVE_ANSWER,
    CMD_SUBMIT_ANSWER,
    register_commands,
)

# The websocket path grades with the coordinator's real clock, so the task is
# offered a minute ago -- a fixed moment would close its window as the day goes on.
_START = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=1)
T0 = _START.isoformat()
T1 = (_START + timedelta(seconds=30)).isoformat()

TASK = Task(
    task_id="math-1",
    kind=TaskKind.MATH,
    payload={"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4},
)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=("math-1",),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
    require_approval=False,
)

ADMIN = User("u-admin", name="Parent", is_admin=True)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _setup(hass: HomeAssistant, require_approval: bool = False) -> LernTauschCoordinator:
    """Store a state with one child and one task, and register the entry."""
    rule = Rule(**{**RULE.__dict__, "require_approval": require_approval})
    child = Child(child_id="ada", name="Ada", grade=3)
    state = State(children=(child,), tasks=(TASK,), rules=(rule,))
    asyncio.run(async_save_state(hass, state))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    register_commands(hass)
    return coordinator


def _events(hass: HomeAssistant, name: str) -> list[dict[str, object]]:
    """
    Return the events of the bus with this name.

    The shim hands the listener the data mapping itself (plus the name of the
    event), the way core's ``EventBus`` hands it an ``Event``.
    """
    caught: list[dict[str, object]] = []
    hass.bus.async_listen(name, lambda data: caught.append(dict(data)))
    return caught


def _ws(hass: HomeAssistant, command: str, **fields: object) -> object:
    """Dispatch a websocket message as the admin."""
    msg: dict[str, object] = {"id": 1, "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(ADMIN)))


def test_a_correct_answer_fires_the_points_event() -> None:
    """The points of a right answer are reported on the bus."""
    hass = HomeAssistant()
    _setup(hass)
    earned = _events(hass, EVENT_POINTS_EARNED)
    levels = _events(hass, EVENT_LEVEL_UP)
    # The task is offered and answered.
    state = hass.data[DOMAIN]["eid"].state
    offered = Workflow().start_challenge(state, "ada", T0, task=TASK)
    challenge_id = offered.challenges[-1].challenge_id
    hass.data[DOMAIN]["eid"].state = offered
    _ws(hass, CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=4)
    expect(earned, "the points event was fired")
    data = earned[0]
    expect(data["child_id"] == "ada", "the child is named")
    expect(isinstance(data["points"], int) and data["points"] > 0, "the points are named")
    expect(isinstance(data["total"], int), "the total is named")
    expect("level" in data, "the level is named")
    # The payload carries no answer and no task payload.
    expect("answer" not in data, "no answer travels")
    expect("given_answer" not in data, "and no given answer either")
    expect(not levels, "no level-up yet")


def test_the_points_come_only_after_the_approval() -> None:
    """A waiting answer is worth nothing until the parent grants it (Q24)."""
    hass = HomeAssistant()
    _setup(hass, require_approval=True)
    earned = _events(hass, EVENT_POINTS_EARNED)
    state = hass.data[DOMAIN]["eid"].state
    offered = Workflow().start_challenge(state, "ada", T0, task=TASK)
    challenge_id = offered.challenges[-1].challenge_id
    hass.data[DOMAIN]["eid"].state = offered
    _ws(hass, CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=4)
    expect(not earned, "no points while the answer waits")
    _ws(hass, CMD_APPROVE_ANSWER, challenge_id=challenge_id)
    expect(earned, "the points come with the confirmation")
    expect(earned[0]["child_id"] == "ada", "the child is named")


def test_the_level_up_is_reported_when_the_level_grows() -> None:
    """A child that reaches the next level gets its own event."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    # The child stands one step before the second level.
    from dataclasses import replace

    child = replace(coordinator.state.children[0], points=40)
    coordinator.state = replace(coordinator.state, children=(child,))
    levels = _events(hass, EVENT_LEVEL_UP)
    state = coordinator.state
    offered = Workflow().start_challenge(state, "ada", T0, task=TASK)
    challenge_id = offered.challenges[-1].challenge_id
    coordinator.state = offered
    _ws(hass, CMD_SUBMIT_ANSWER, challenge_id=challenge_id, answer=4)
    expect(levels, "the level-up was fired")
    expect(levels[0]["child_id"] == "ada", "the child is named")
    expect(levels[0]["level"] == 2, "the level is named")

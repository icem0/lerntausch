"""
Tests for the AP60 reward execution (**Q19** of §13).

A reward is an **entity action**: it names the privilege it belongs to, the
entity it addresses and one of the six allowlisted actions. These tests drive
the real coordinator and the real service handlers and pin what **§13.4** asks
for:

* the action runs **after** the parent's approval -- never before it, and never
  twice;
* a denial runs the reward's optional ``revert_action`` and nothing else;
* a missing target is a **repair note**, not a silent error and not a crash;
* the action is only ever one of the allowlisted ones, addressed at the entity
  the reward names.
"""

from __future__ import annotations

import asyncio

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    Challenge,
    Child,
    Reward,
    RewardAction,
    Rule,
    State,
    TaskResult,
    generate_math_task,
)
from custom_components.lerntausch.reward_runner import run_reward_actions
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
PRIVILEGE = "garden"
ENTITY = "switch.greenhouse"
RULE = Rule(
    rule_id="r1",
    privilege=PRIVILEGE,
    task_ids=(TASK_ID,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
    require_approval=True,
)
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),),
    tasks=(TASK,),
    rules=(RULE,),
)
ADMIN = User("u-admin", name="Parent", is_admin=True)
ADA = User("u-c1", name="Ada")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(
    hass: HomeAssistant,
    *,
    action: str = "turn_on",
    revert_action: str | None = None,
    entity: str = ENTITY,
    value: str | None = None,
    exists: bool = True,
) -> LernTauschCoordinator:
    """Return a coordinator whose entry configures one reward for the privilege."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA):
        hass.auth.async_add_user(user)
    register_services(hass)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"name": "Ada", HA_USER_ID_KEY: ADA.id},
            CHILD_SUBENTRY_TYPE,
            "Ada",
            unique_id="c1",
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"privilege": PRIVILEGE, "task_ids": [TASK_ID]},
            RULE_SUBENTRY_TYPE,
            PRIVILEGE,
            unique_id="r1",
        ),
    )
    data: dict[str, object] = {
        "privilege": PRIVILEGE,
        "entity_id": entity,
        "action": action,
        "value": value,
        "revert_action": revert_action,
    }
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data,
            REWARD_SUBENTRY_TYPE,
            PRIVILEGE,
            unique_id=PRIVILEGE,
        ),
    )
    asyncio.run(coordinator.async_update(entry))
    # The two generic services of the ``homeassistant`` domain -- the ones the
    # ``turn_on``/``turn_off`` actions of **Q19** become.
    for name in ("turn_on", "turn_off"):
        hass.services.async_register("homeassistant", name, lambda call: None, None)
    if exists:
        hass.states.async_set(entity, "off")
    return coordinator


def _call(hass: HomeAssistant, name: str, payload: dict[str, object]) -> object:
    """Invoke a service as the admin account."""
    return asyncio.run(
        hass.services.async_call(DOMAIN, name, payload, context=Context(user_id=ADMIN.id))
    )


def _offer_and_answer(hass: HomeAssistant, coordinator: LernTauschCoordinator) -> str:
    """Offer a challenge, answer it correctly and return the challenge id."""
    challenge_id = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1"})
    expect(isinstance(challenge_id, str), "the offer returns the challenge id")
    _call(
        hass,
        "lerntausch_submit_answer",
        {"challenge_id": challenge_id, "answer": TASK.payload["target"]},
    )
    return str(challenge_id)


def _calls(hass: HomeAssistant) -> list[tuple[str, str, dict[str, object]]]:
    """Return the calls the fake service registry recorded."""
    return hass.services.calls()  # type: ignore[attr-defined]


def test_the_reward_is_read_from_the_subentry() -> None:
    """The coordinator takes the entry's reward over (**Q19**)."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    expect(len(coordinator.rewards) == 1, "the reward is read")
    expect(coordinator.rewards[0].privilege == PRIVILEGE, "it belongs to the privilege")
    expect(coordinator.rewards[0].entity_id == ENTITY, "it names the entity")


def test_the_action_runs_only_after_the_approval() -> None:
    """The entity action happens after the parent's word -- never before."""
    hass = HomeAssistant()
    _setup(hass)
    challenge_id = _offer_and_answer(hass, hass.data[DOMAIN]["eid"])  # type: ignore[index]
    calls = _calls(hass)
    expect(
        not any(call[0] == "homeassistant" for call in calls),
        "the answer alone runs no reward",
    )
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    calls = _calls(hass)
    rewards = [call for call in calls if call[0] == "homeassistant"]
    expect(len(rewards) == 1, "the approval runs the reward")
    expect(rewards[0][1] == "turn_on", "with the configured action")
    expect(rewards[0][2] == {"entity_id": ENTITY}, "at the configured entity")


def test_the_action_runs_only_once() -> None:
    """A second approval is refused, so the action cannot run twice."""
    hass = HomeAssistant()
    _setup(hass)
    challenge_id = _offer_and_answer(hass, hass.data[DOMAIN]["eid"])  # type: ignore[index]
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    with pytest.raises(ValueError, match="already decided"):
        _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    rewards = [call for call in _calls(hass) if call[0] == "homeassistant"]
    expect(len(rewards) == 1, "the reward ran exactly once")


def test_a_rule_without_approval_runs_its_reward_with_the_answer() -> None:
    """A rule that asks for no approval grants the privilege -- and the reward."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    rule = coordinator.state.rules[0]
    coordinator.state = coordinator.state.__class__(
        version=coordinator.state.version,
        children=coordinator.state.children,
        tasks=coordinator.state.tasks,
        rules=(
            rule.__class__(
                rule_id=rule.rule_id,
                privilege=rule.privilege,
                task_ids=rule.task_ids,
                max_attempts=rule.max_attempts,
                expiry_minutes=rule.expiry_minutes,
                lockout_minutes=rule.lockout_minutes,
                require_approval=False,
            ),
        ),
        challenges=coordinator.state.challenges,
        results=coordinator.state.results,
    )
    challenge_id = _offer_and_answer(hass, coordinator)
    rewards = [call for call in _calls(hass) if call[0] == "homeassistant"]
    expect(len(rewards) == 1, "the reward ran with the answer")
    expect(rewards[0][1] == "turn_on", "with the configured action")
    expect(challenge_id, "the challenge was answered")


def test_a_denial_runs_the_counter_action_and_no_reward() -> None:
    """A refusal undoes what it can and grants nothing (**Q19**)."""
    hass = HomeAssistant()
    _setup(hass, revert_action="turn_off")
    challenge_id = _offer_and_answer(hass, hass.data[DOMAIN]["eid"])  # type: ignore[index]
    _call(hass, "lerntausch_deny_answer", {"challenge_id": challenge_id})
    rewards = [call for call in _calls(hass) if call[0] == "homeassistant"]
    expect(len(rewards) == 1, "one action ran")
    expect(rewards[0][1] == "turn_off", "and it is the counter-action")
    expect(
        not any(call[1] == "turn_on" for call in rewards),
        "a refusal grants no reward",
    )


def test_a_denial_without_a_counter_action_runs_nothing() -> None:
    """A reward without a ``revert_action`` has nothing to undo."""
    hass = HomeAssistant()
    _setup(hass)
    challenge_id = _offer_and_answer(hass, hass.data[DOMAIN]["eid"])  # type: ignore[index]
    _call(hass, "lerntausch_deny_answer", {"challenge_id": challenge_id})
    expect(
        not any(call[0] == "homeassistant" for call in _calls(hass)),
        "no action ran",
    )


def test_a_missing_entity_is_a_repair_note_and_not_a_crash() -> None:
    """A vanished switch is reported, not silently ignored (**§13.4**)."""
    hass = HomeAssistant()
    coordinator = _setup(hass, entity="switch.gone", exists=False)
    challenge_id = _offer_and_answer(hass, coordinator)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(
        any("reward_entity_missing" in note for note in coordinator.repair_issues),
        "the missing entity is reported",
    )
    expect(
        not any(call[0] == "homeassistant" for call in _calls(hass)),
        "and no action is run",
    )


def test_a_reward_of_an_unknown_privilege_is_reported() -> None:
    """A reward no rule unlocks is a note -- the entry still loads."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    entry = hass.config_entries.async_get_known_entry("eid")
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {
                "privilege": "unknown",
                "entity_id": ENTITY,
                "action": "turn_on",
                "value": None,
                "revert_action": None,
            },
            REWARD_SUBENTRY_TYPE,
            "unknown",
            unique_id="unknown",
        ),
    )
    asyncio.run(coordinator.async_update(entry))
    expect(
        any("reward_privilege_unknown" in note for note in coordinator.repair_issues),
        "the unknown privilege is reported",
    )
    expect(len(coordinator.rewards) == 2, "and the entry still loads its rewards")


def test_the_value_action_sends_its_value() -> None:
    """``set_value`` sends the value the reward carries."""
    hass = HomeAssistant()
    coordinator = _setup(
        hass,
        action="set_value",
        entity="input_number.screen_time",
        value="30",
    )
    hass.services.async_register("input_number", "set_value", lambda call: None, None)
    challenge_id = _offer_and_answer(hass, coordinator)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    rewards = [call for call in _calls(hass) if call[0] == "input_number"]
    expect(len(rewards) == 1, "the action ran")
    expect(rewards[0][1] == "set_value", "with the configured service")
    expect(rewards[0][2] == {"entity_id": "input_number.screen_time", "value": "30"}, "and value")


def test_the_counter_action_does_not_undo_the_reward_of_the_same_transition() -> None:
    """A reward the transition earns keeps it -- the counter-action waits."""
    hass = HomeAssistant()
    for name in ("turn_on", "turn_off"):
        hass.services.async_register("homeassistant", name, lambda call: None, None)
    hass.states.async_set(ENTITY, "off")
    rule = Rule(
        rule_id="r1",
        privilege=PRIVILEGE,
        task_ids=(TASK_ID,),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    child = Child(child_id="c1", name="Ada", grade=3)
    challenge = Challenge(
        challenge_id="ch1",
        child_id="c1",
        task=TASK,
        max_attempts=2,
        expiry_minutes=30,
        issued_at=T0,
    )
    before = State(children=(child,), tasks=(TASK,), rules=(rule,))
    # The transition solves the task of the rule -- so the reward runs -- and
    # the window of an older challenge of the same task closes in it.
    after = State(
        children=(child,),
        tasks=(TASK,),
        rules=(rule,),
        challenges=(challenge,),
        results=(
            TaskResult(
                challenge_id="ch2",
                child_id="c1",
                task_id=TASK_ID,
                correct=True,
                attempts=1,
                resolved_at=T1,
            ),
            TaskResult(
                challenge_id="ch1",
                child_id="c1",
                task_id=TASK_ID,
                correct=False,
                attempts=2,
                resolved_at="2026-12-03T18:00:00",
            ),
        ),
    )
    reward = Reward(
        privilege=PRIVILEGE,
        entity_id=ENTITY,
        action=RewardAction.TURN_ON,
        revert_action=RewardAction.TURN_OFF,
    )
    asyncio.run(run_reward_actions(hass, (reward,), before, after))
    actions = [call[1] for call in _calls(hass) if call[0] == "homeassistant"]
    expect(actions == ["turn_on"], "the reward runs and the counter-action does not")

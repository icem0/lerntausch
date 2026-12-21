"""
Tests for the AP60 reward model and its entity action (**Q19** of §13).

A reward is an **entity action**: it names the privilege it belongs to, the
entity it addresses and one of the six allowlisted actions. These tests pin the
model, the allowlist, the subentry roundtrip and the "which reward does this
transition concern" question the runner asks.
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.logic import (
    REWARD_ACTIONS,
    REWARD_DATA_KEYS,
    REWARD_ENTITY_DOMAINS,
    REWARD_REQUIRED_KEYS,
    REWARD_SUBENTRY_TYPE,
    Approval,
    Challenge,
    Child,
    Reward,
    RewardAction,
    Rule,
    State,
    TaskResult,
    Workflow,
    denied_privileges,
    entity_domain,
    expired_privileges,
    generate_math_task,
    normalise_reward_data,
    reverted_privileges,
    reward_from_subentry,
    reward_payload,
    reward_service,
    reward_to_subentry,
    rewards_from_subentries,
    solved_privileges,
    state_to_json,
    unlocked_privileges,
    usable_rewards_from_subentries,
    validate_reward,
)

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
OTHER_TASK = generate_math_task(3, seed=18)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK_ID,),
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
    lockout_minutes=DEFAULT_LOCKOUT_MIN,
    require_approval=True,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _reward(**kwargs: object) -> Reward:
    """Return a valid reward, with the given fields replaced."""
    values: dict[str, object] = {
        "privilege": "garden",
        "entity_id": "switch.greenhouse",
        "action": RewardAction.TURN_ON,
    }
    values.update(kwargs)
    return Reward(**values)  # type: ignore[arg-type]


def test_the_allowlist_has_exactly_six_actions() -> None:
    """**Q19**'s allowlist is pinned: six actions, no more."""
    expect(
        [action.value for action in REWARD_ACTIONS]
        == [
            "turn_on",
            "turn_off",
            "set_value",
            "select_option",
            "scene_turn_on",
            "script_turn_on",
        ],
        "the six actions of Q19",
    )


def test_the_entity_domains_are_the_allowlisted_ones() -> None:
    """The entity dropdown offers exactly the domains an action can address."""
    expect(
        REWARD_ENTITY_DOMAINS
        == (
            "fan",
            "input_boolean",
            "input_number",
            "input_select",
            "light",
            "number",
            "scene",
            "script",
            "select",
            "switch",
        ),
        "the domains of the allowlist",
    )


def test_the_service_of_every_action() -> None:
    """Every action becomes the service core documents for it."""
    expect(reward_service("switch.x", RewardAction.TURN_ON) == ("homeassistant", "turn_on"), "on")
    expect(
        reward_service("switch.x", RewardAction.TURN_OFF) == ("homeassistant", "turn_off"),
        "off",
    )
    expect(
        reward_service("input_number.x", RewardAction.SET_VALUE) == ("input_number", "set_value"),
        "a number",
    )
    expect(
        reward_service("input_select.x", RewardAction.SELECT_OPTION)
        == ("input_select", "select_option"),
        "a select",
    )
    expect(reward_service("scene.x", RewardAction.SCENE_TURN_ON) == ("scene", "turn_on"), "a scene")
    expect(
        reward_service("script.x", RewardAction.SCRIPT_TURN_ON) == ("script", "turn_on"),
        "a script",
    )


def test_an_action_the_domain_cannot_carry_is_refused() -> None:
    """A ``set_value`` on a switch is a precise error, never a wrong call."""
    with pytest.raises(ValueError, match="cannot address the domain"):
        reward_service("switch.x", RewardAction.SET_VALUE)
    with pytest.raises(ValueError, match="cannot address the domain"):
        reward_service("light.x", RewardAction.SCENE_TURN_ON)


def test_the_entity_domain_of_a_malformed_id() -> None:
    """An entity id must look like ``domain.object_id``."""
    expect(entity_domain("switch.greenhouse") == "switch", "the domain is read")
    with pytest.raises(ValueError, match="expected an entity id"):
        entity_domain("switch")
    with pytest.raises(ValueError, match="expected an entity id"):
        entity_domain("switch.a.b")


def test_the_payload_carries_the_value_only_where_it_belongs() -> None:
    """``set_value`` sends a value, ``select_option`` an option, the rest nothing."""
    expect(
        reward_payload(_reward(action=RewardAction.SET_VALUE, value="30"))
        == {"entity_id": "switch.greenhouse", "value": "30"},
        "set_value sends the value",
    )
    expect(
        reward_payload(_reward(action=RewardAction.SELECT_OPTION, value="on"))
        == {"entity_id": "switch.greenhouse", "option": "on"},
        "select_option sends the option",
    )
    expect(
        reward_payload(_reward()) == {"entity_id": "switch.greenhouse"},
        "turn_on sends the entity only",
    )


def test_validate_reward_refuses_an_impossible_reward() -> None:
    """The model refuses what it cannot carry."""
    with pytest.raises(ValueError, match="takes no value"):
        validate_reward(_reward(value="30"))
    with pytest.raises(ValueError, match="needs a value"):
        validate_reward(_reward(action=RewardAction.SET_VALUE))
    with pytest.raises(ValueError, match="expected a number"):
        validate_reward(_reward(action=RewardAction.SET_VALUE, value="soon"))
    with pytest.raises(ValueError, match="cannot address the domain"):
        validate_reward(_reward(action=RewardAction.SET_VALUE, value="30"))


def test_the_subentry_data_keys_are_pinned() -> None:
    """The keys of a reward subentry are the ones of Q19."""
    expect(REWARD_SUBENTRY_TYPE == "reward", "the subentry type is reward")
    expect(
        REWARD_DATA_KEYS == ("privilege", "entity_id", "action", "value", "revert_action"),
        "the keys of a reward",
    )
    expect(
        REWARD_REQUIRED_KEYS == ("privilege", "entity_id", "action"),
        "privilege, entity and action are required",
    )


def test_the_subentry_roundtrip() -> None:
    """What a subentry stores reads back as the same reward."""
    reward = _reward(revert_action=RewardAction.TURN_OFF)
    data = reward_to_subentry(reward)
    expect(data["action"] == "turn_on", "the action is stored as its string")
    expect(data["revert_action"] == "turn_off", "so is the revert action")
    rebuilt = reward_from_subentry("garden", data)
    expect(rebuilt == reward, "the roundtrip is stable")
    expect(rewards_from_subentries((("garden", data),)) == (reward,), "and the pair roundtrips")


def test_the_normalised_data_is_complete() -> None:
    """The normalised data carries every key, the optional ones as ``None``."""
    data = normalise_reward_data(
        {
            "privilege": "garden",
            "entity_id": "switch.greenhouse",
            "action": "turn_on",
        }
    )
    expect(set(data) == set(REWARD_DATA_KEYS), "every key is present")
    expect(data["value"] is None, "no value")
    expect(data["revert_action"] is None, "no revert action")


def test_a_subentry_whose_id_is_not_its_privilege_is_refused() -> None:
    """The ``unique_id`` **is** the privilege -- two names would hide the reward."""
    with pytest.raises(ValueError, match="does not match the privilege"):
        reward_from_subentry(
            "other",
            {
                "privilege": "garden",
                "entity_id": "switch.greenhouse",
                "action": "turn_on",
            },
        )


def test_two_rewards_for_one_privilege_are_refused() -> None:
    """One privilege is one reward."""
    data = {
        "privilege": "garden",
        "entity_id": "switch.greenhouse",
        "action": "turn_on",
    }
    with pytest.raises(ValueError, match="reward subentry privilege"):
        rewards_from_subentries((("garden", data), ("garden", data)))
    usable = usable_rewards_from_subentries((("garden", data), ("garden", data)))
    expect(len(usable) == 1, "the coordinator keeps the first one")


def test_an_unreadable_subentry_is_dropped_by_the_coordinator() -> None:
    """The entry has to load: a broken subentry is dropped, not fatal."""
    usable = usable_rewards_from_subentries(
        (
            ("garden", {"privilege": "garden", "entity_id": "switch.x", "action": "turn_on"}),
            ("broken", {"privilege": "broken"}),
        )
    )
    expect(len(usable) == 1, "only the usable reward survives")
    expect(usable[0].privilege == "garden", "the usable one is kept")


def _pending_state() -> tuple[State, str]:
    """Return a state whose correct answer waits for a parent, and its id."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge_id = offered.challenges[0].challenge_id
    state = Workflow().submit_answer(
        offered,
        challenge_id,
        TASK.payload["target"],
        T1,
    )
    return state, challenge_id


def test_an_approval_is_the_moment_the_privilege_arrives() -> None:
    """Only the approval adds the privilege -- the answer alone does not."""
    state, challenge_id = _pending_state()
    expect(state.children[0].privileges == (), "the answer grants nothing")
    expect(unlocked_privileges(state, state) == (), "nothing is unlocked yet")
    approved = Workflow().approve(state, challenge_id, T1)
    expect(unlocked_privileges(state, approved) == ("garden",), "the approval unlocks it")
    expect(approved.children[0].privileges == ("garden",), "and the child holds it")


def test_a_denial_is_reported_as_the_privilege_it_refuses() -> None:
    """A refusal names the privilege of the rule the answer belonged to."""
    state, challenge_id = _pending_state()
    denied = Workflow().deny(state, challenge_id, T1)
    expect(denied_privileges(state, denied) == ("garden",), "the refusal names it")
    expect(denied_privileges(denied, denied) == (), "and only once")
    expect(unlocked_privileges(state, denied) == (), "a refusal unlocks nothing")


def test_an_expiry_is_reported_as_the_privilege_it_loses() -> None:
    """The auto-miss of an expired window names the privilege of its task."""
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    )
    start = State(children=children, rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    # Two hours later the 30-minute window of Ada's task is closed: the next
    # transition records the auto-miss.
    later = "2026-12-03T18:00:00"
    expired = Workflow().start_challenge(offered, "c2", later, seed=17)
    expect(expired_privileges(offered, expired) == ("garden",), "the expiry names it")
    expect(expired_privileges(expired, expired) == (), "and only once")


def test_the_approval_marker_is_untouched_by_a_reward() -> None:
    """A reward changes nothing about the approval itself (**AP59** stays)."""
    state, challenge_id = _pending_state()
    approved = Workflow().approve(state, challenge_id, T1)
    expect(approved.results[0].approval is Approval.GRANTED, "the marker is granted")
    expect(json.dumps(state_to_json(approved)).count("granted") == 1, "and it is stored once")


def test_the_state_json_carries_no_reward() -> None:
    """A reward is **config**, never part of the stored document (**Q3**)."""
    state, _challenge_id = _pending_state()
    document = json.dumps(state_to_json(state))
    expect("greenhouse" not in document, "the entity is not in the state")
    expect("garden" in document, "the privilege is")


def _two_task_rule(require_approval: bool = False) -> Rule:
    """Return a rule whose privilege needs two tasks."""
    return Rule(
        rule_id="r2",
        privilege="garden",
        task_ids=(TASK_ID, OTHER_TASK.task_id),
        max_attempts=DEFAULT_MAX_ATTEMPTS,
        expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
        lockout_minutes=DEFAULT_LOCKOUT_MIN,
        require_approval=require_approval,
    )


def test_the_counter_action_names_the_privilege_it_takes_back() -> None:
    """A refusal takes the reward of its privilege back -- that is its job."""
    state, challenge_id = _pending_state()
    denied = Workflow().deny(state, challenge_id, T1)
    expect(reverted_privileges(state, denied) == ("garden",), "the refusal names it")
    expect(reverted_privileges(denied, denied) == (), "and only once")


def test_an_expired_task_takes_the_reward_of_its_privilege_back() -> None:
    """The auto-miss of an expired window takes the reward back as well."""
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    )
    start = State(children=children, rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    later = "2026-12-03T18:00:00"
    expired = Workflow().start_challenge(offered, "c2", later, seed=17)
    expect(reverted_privileges(offered, expired) == ("garden",), "the expiry names it")
    expect(reverted_privileges(expired, expired) == (), "and only once")


def test_a_privilege_that_is_refused_and_expires_is_named_once() -> None:
    """Two tasks that bring one reward back run the counter-action once."""
    rule = _two_task_rule(require_approval=True)
    child = Child(child_id="c1", name="Ada", grade=3)
    waiting = TaskResult(
        challenge_id="ch1",
        child_id="c1",
        task_id=TASK_ID,
        correct=True,
        attempts=1,
        given_answer=TASK.payload["target"],
        resolved_at=T1,
        approval=Approval.PENDING,
    )
    open_challenge = Challenge(
        challenge_id="ch2",
        child_id="c1",
        task=OTHER_TASK,
        max_attempts=DEFAULT_MAX_ATTEMPTS,
        expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
        issued_at=T0,
    )
    before = State(
        children=(child,),
        tasks=(TASK, OTHER_TASK),
        rules=(rule,),
        challenges=(open_challenge,),
        results=(waiting,),
    )
    after = replace(
        before,
        results=(
            replace(waiting, approval=Approval.DENIED),
            TaskResult(
                challenge_id="ch2",
                child_id="c1",
                task_id=OTHER_TASK.task_id,
                correct=False,
                attempts=DEFAULT_MAX_ATTEMPTS,
                resolved_at="2026-12-03T18:00:00",
            ),
        ),
    )
    expect(denied_privileges(before, after) == ("garden",), "the refusal names it")
    expect(expired_privileges(before, after) == ("garden",), "the expiry names it too")
    expect(reverted_privileges(before, after) == ("garden",), "but the reward comes back once")


def test_a_privilege_the_transition_granted_is_not_taken_back() -> None:
    """A reward the transition earns is not switched off by the same transition."""
    rule = _two_task_rule()
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    )
    start = State(children=children, tasks=(TASK, OTHER_TASK), rules=(rule,))
    workflow = Workflow()
    # Ada gets the first task of the rule and leaves it unanswered.
    offered = workflow.start_challenge(start, "c1", T0, task=TASK)
    # Bo solves the first task of the rule ...
    bo = workflow.start_challenge(offered, "c2", T0, task=TASK)
    bo = workflow.submit_answer(
        bo,
        bo.challenges[-1].challenge_id,
        TASK.payload["target"],
        T1,
    )
    # ... and is offered the second one.
    bo = workflow.start_challenge(bo, "c2", "2026-12-03T16:05:00", task=OTHER_TASK)
    # Half an hour later Ada's task has expired while Bo solves the second
    # one: the rule is complete, so the privilege is granted -- and the very
    # same transition brings the reward of Ada's expired task back.
    before = bo
    after = workflow.submit_answer(
        bo,
        bo.challenges[-1].challenge_id,
        OTHER_TASK.payload["target"],
        "2026-12-03T16:32:00",
    )
    expect(solved_privileges(before, after) == ("garden",), "the transition grants it")
    expect(expired_privileges(before, after) == ("garden",), "and Ada's task expires in it")
    expect(reverted_privileges(before, after) == (), "so the reward is not taken back")


def test_a_reward_the_transition_ran_is_not_taken_back() -> None:
    """The reward of a solved task stays -- even without the privilege."""
    rule = _two_task_rule()
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    )
    start = State(children=children, tasks=(TASK, OTHER_TASK), rules=(rule,))
    workflow = Workflow()
    # Ada gets the first task of the rule and leaves it unanswered, Bo solves
    # the second one -- the rule is not complete, so the privilege stays locked.
    offered = workflow.start_challenge(start, "c1", T0, task=TASK)
    bo = workflow.start_challenge(offered, "c2", "2026-12-03T16:05:00", task=OTHER_TASK)
    before = bo
    after = workflow.submit_answer(
        bo,
        bo.challenges[-1].challenge_id,
        OTHER_TASK.payload["target"],
        "2026-12-03T16:32:00",
    )
    expect(solved_privileges(before, after) == ("garden",), "the reward ran in the transition")
    expect(after.children[1].privileges == (), "the privilege is still locked")
    expect(expired_privileges(before, after) == ("garden",), "and Ada's task expires in it")
    expect(reverted_privileges(before, after) == (), "so the reward is not taken back")

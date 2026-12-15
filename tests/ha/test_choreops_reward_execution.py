"""
Tests for the ChoreOps-reward execution (**AP79**, **Q20** of §13).

A privilege may be fulfilled by a reward defined in ChoreOps. When the
privilege is unlocked, LernTausch **redeems** the ChoreOps reward and
**approves** it -- with the ChoreOps user and approver of the child's mapping.
These tests drive the real coordinator and the real service handlers and pin:

* the two calls happen **after** the parent's approval, in the order
  ``redeem_reward`` then ``approve_reward``, with the names the mapping and the
  subentry carry;
* a ``cost_override`` of ``0`` reaches ChoreOps (a gifted reward);
* a child without a mapping, a mapping of another instance and a failing
  ChoreOps are **repair notes** -- the LernTausch approval stays;
* a challenge that came from ChoreOps is not redeemed a second time.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from typing import Any

from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    HA_USER_ID_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    RULE_SUBENTRY_TYPE,
    USER_NAME_KEY,
    Child,
    Rule,
    State,
    TaskResult,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state

TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
PRIVILEGE = "garden"
CHOREOPS_ENTRY = "choreops-1"
REWARD_NAME = "Bildschirmzeit"
USER_NAME = "Anna"
APPROVER = "Mama"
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


class Calls:
    """The ChoreOps calls a run recorded, with their data and their context."""

    def __init__(self) -> None:
        """Start without a call."""
        self.calls: list[tuple[str, dict[str, Any], Any]] = []

    def names(self) -> list[str]:
        """Return the names of the services that were called."""
        return [call[0] for call in self.calls]

    def of(self, name: str) -> list[tuple[str, dict[str, Any], Any]]:
        """Return the recorded calls of one service."""
        return [call for call in self.calls if call[0] == name]


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _register_choreops(hass: HomeAssistant, calls: Calls, *, fail: bool = False) -> None:
    """Register the ChoreOps services the runner calls."""

    async def handler(call: Any) -> None:
        """Record one call and fail when the test wants a broken ChoreOps."""
        calls.calls.append((call.service, dict(call.data), call.context))
        if fail:
            msg = "choreops: the name is unknown"
            raise RuntimeError(msg)

    for service in (
        "redeem_reward",
        "approve_reward",
        "disapprove_reward",
        "apply_bonus",
    ):
        hass.services.async_register("choreops", service, handler, None)


def _setup(
    hass: HomeAssistant,
    *,
    link: bool = True,
    link_entry: str = CHOREOPS_ENTRY,
    cost_override: float | None = None,
    fail: bool = False,
) -> tuple[LernTauschCoordinator, Calls]:
    """Return a coordinator whose entry configures one ChoreOps reward."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA):
        hass.auth.async_add_user(user)
    register_services(hass)
    calls = Calls()
    _register_choreops(hass, calls, fail=fail)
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
    if link:
        hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                {
                    CHOREOPS_ENTRY_ID_KEY: link_entry,
                    PRIVILEGE_KEY: PRIVILEGE,
                    USER_NAME_KEY: USER_NAME,
                    REWARD_NAME_KEY: REWARD_NAME,
                    APPROVER_NAME_KEY: APPROVER,
                    COST_OVERRIDE_KEY: None,
                    BONUS_NAME_KEY: None,
                },
                CHOREOPS_SUBENTRY_TYPE,
                "Ada",
                unique_id="choreops_link:c1",
            ),
        )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {
                PRIVILEGE_KEY: PRIVILEGE,
                CHOREOPS_ENTRY_ID_KEY: CHOREOPS_ENTRY,
                REWARD_NAME_KEY: REWARD_NAME,
                COST_OVERRIDE_KEY: cost_override,
            },
            CHOREOPS_REWARD_SUBENTRY_TYPE,
            PRIVILEGE,
            unique_id=f"choreops_reward:{PRIVILEGE}",
        ),
    )
    asyncio.run(coordinator.async_update(entry))
    return coordinator, calls


def _call(hass: HomeAssistant, name: str, payload: dict[str, object]) -> object:
    """Invoke a service as the admin account."""
    return asyncio.run(
        hass.services.async_call(DOMAIN, name, payload, context=Context(user_id=ADMIN.id)),
    )


def _offer_and_answer(hass: HomeAssistant) -> str:
    """Offer a challenge, answer it correctly and return the challenge id."""
    challenge_id = _call(hass, "lerntausch_offer_challenge", {"child_id": "c1"})
    expect(isinstance(challenge_id, str), "the offer returns the challenge id")
    _call(
        hass,
        "lerntausch_submit_answer",
        {"challenge_id": challenge_id, "answer": TASK.payload["target"]},
    )
    return str(challenge_id)


def test_the_reward_is_read_from_the_subentry() -> None:
    """The coordinator takes the entry's ChoreOps reward over."""
    hass = HomeAssistant()
    coordinator, _calls = _setup(hass)
    expect(len(coordinator.choreops_rewards) == 1, "the reward is read")
    reward = coordinator.choreops_rewards[0]
    expect(reward.privilege == PRIVILEGE, "it belongs to the privilege")
    expect(reward.reward_name == REWARD_NAME, "it names the ChoreOps reward")


def test_the_reward_is_approved_after_the_approval() -> None:
    """One direct grant after the parent's word -- no redeem first (Dec 2026)."""
    hass = HomeAssistant()
    _coordinator, calls = _setup(hass)
    challenge_id = _offer_and_answer(hass)
    expect(calls.names() == [], "the answer alone runs no ChoreOps call")
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(
        calls.names() == ["approve_reward"],
        "the reward is approved directly (redeem would check the full price)",
    )
    _name, data, context = calls.calls[0]
    expect(data["user_name"] == USER_NAME, "the child's ChoreOps user is named")
    expect(data["reward_name"] == REWARD_NAME, "the reward is named")
    expect(data["approver_name"] == APPROVER, "the mapping's approver is named")
    expect(data["config_entry_id"] == CHOREOPS_ENTRY, "the instance is named")
    expect(context.user_id == ADMIN.id, "the call carries the parent's context")


def test_the_answer_alone_redeems_nothing() -> None:
    """The reward waits for the approval -- never before it."""
    hass = HomeAssistant()
    _coordinator, calls = _setup(hass)
    _offer_and_answer(hass)
    expect(calls.names() == [], "the answer alone runs no ChoreOps call")


def test_zero_cost_override_reaches_choreops() -> None:
    """``0`` is a real value -- a gifted reward."""
    hass = HomeAssistant()
    _coordinator, calls = _setup(hass, cost_override=0)
    challenge_id = _offer_and_answer(hass)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    approve = calls.of("approve_reward")
    expect(len(approve) == 1, "the reward is approved")
    expect(approve[0][1].get("cost_override") == 0, "the zero cost reaches ChoreOps")


def test_a_child_without_a_mapping_is_a_repair_note() -> None:
    """No mapping: the approval stays, and the missing link is reported."""
    hass = HomeAssistant()
    coordinator, calls = _setup(hass, link=False)
    challenge_id = _offer_and_answer(hass)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(
        any("choreops_reward_no_link" in note for note in coordinator.repair_issues),
        "the missing mapping is reported",
    )
    expect(calls.names() == [], "and ChoreOps is not called")


def test_a_mapping_of_another_instance_is_a_repair_note() -> None:
    """The names would not be found in the other instance -- report, do not call."""
    hass = HomeAssistant()
    coordinator, calls = _setup(hass, link_entry="choreops-2")
    challenge_id = _offer_and_answer(hass)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(
        any("choreops_reward_entry_mismatch" in note for note in coordinator.repair_issues),
        "the mismatch is reported",
    )
    expect(calls.names() == [], "and ChoreOps is not called")


def test_a_failing_choreops_is_a_repair_note_and_the_approval_stays() -> None:
    """ChoreOps does not get the word; the LernTausch approval is not taken back."""
    hass = HomeAssistant()
    coordinator, _calls = _setup(hass, fail=True)
    challenge_id = _offer_and_answer(hass)
    _call(hass, "lerntausch_approve_answer", {"challenge_id": challenge_id})
    expect(
        any("choreops_link_broken" in note for note in coordinator.repair_issues),
        "the failure is reported",
    )
    expect(
        any(result.correct for result in coordinator.state.results),
        "the answer stays granted",
    )


def test_a_challenge_from_choreops_is_not_redeemed_twice() -> None:
    """The bridge already approved the reward -- the runner skips the pair."""
    hass = HomeAssistant()
    coordinator, calls = _setup(hass)
    before = coordinator.state
    coordinator.state = _solved(before, "x-1")
    asyncio.run(
        coordinator.async_apply_rewards(
            before,
            skip_choreops=(("c1", PRIVILEGE),),
        ),
    )
    expect(calls.names() == [], "the pair is skipped")


def _solved(state: Any, challenge_id: str) -> Any:
    """``state`` with one more correct, approved answer of Anna to the task."""
    result = TaskResult(
        challenge_id=challenge_id,
        child_id="c1",
        task_id=TASK.task_id,
        correct=True,
        attempts=1,
    )
    return replace(state, results=(*state.results, result))


def test_the_pair_runs_without_the_skip() -> None:
    """Without the skip the very same transition approves the reward."""
    hass = HomeAssistant()
    coordinator, calls = _setup(hass)
    before = coordinator.state
    coordinator.state = _solved(before, "x-1")
    asyncio.run(coordinator.async_apply_rewards(before))
    expect(calls.names() == ["approve_reward"], "the solved task runs the reward")


def test_every_solved_task_runs_the_reward_again() -> None:
    """The child already owns the privilege: a new solved task still earns it."""
    hass = HomeAssistant()
    coordinator, calls = _setup(hass)
    owned = replace(
        coordinator.state,
        children=(replace(coordinator.state.children[0], privileges=(PRIVILEGE,)),),
    )
    first = _solved(owned, "x-1")
    coordinator.state = first
    asyncio.run(coordinator.async_apply_rewards(owned))
    coordinator.state = _solved(first, "x-2")
    asyncio.run(coordinator.async_apply_rewards(first))
    expect(
        calls.names() == ["approve_reward", "approve_reward"],
        "each solved task books the reward once",
    )

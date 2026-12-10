"""
Tests for the AP59 approval lifecycle (**Q18** of ``docs/WORKINGPLAN.md`` §13).

A correct answer to a rule with ``require_approval`` waits in ``pending``: no
privilege is unlocked until a parent grants the answer, a refusal keeps the
answer recorded without unlocking anything, and neither may the child start a
new challenge while a decision is open.
"""

from __future__ import annotations

import json

import pytest

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.logic import (
    Approval,
    ChallengePhase,
    Child,
    Rule,
    State,
    Workflow,
    approval_of,
    approve_result,
    deny_result,
    generate_math_task,
    is_approved,
    is_pending,
    pending_approvals,
    state_from_json_text,
    state_to_json,
    state_to_json_text,
)

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
T2 = "2026-12-03T16:02:00"
TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
APPROVAL_RULE = Rule(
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


def _pending_state() -> tuple[State, str]:
    """Return a state with one correct answer waiting for a parent, and its id."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(APPROVAL_RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    state = Workflow().submit_answer(
        offered,
        challenge.challenge_id,
        TASK.payload["target"],
        T1,
    )
    return state, challenge.challenge_id


def test_approval_values_and_predicates() -> None:
    """The four markers and their meaning are pinned."""
    expect(Approval.AUTO == "auto", "AUTO string value")
    expect(Approval.PENDING == "pending", "PENDING string value")
    expect(Approval.GRANTED == "granted", "GRANTED string value")
    expect(Approval.DENIED == "denied", "DENIED string value")
    expect(is_approved(Approval.AUTO), "auto is approved")
    expect(is_approved(Approval.GRANTED), "granted is approved")
    expect(not is_approved(Approval.PENDING), "pending is not approved")
    expect(not is_approved(Approval.DENIED), "denied is not approved")
    expect(is_pending(Approval.PENDING), "pending is pending")
    expect(not is_pending(Approval.AUTO), "auto is not pending")


def test_approval_of_defaults_and_rejects() -> None:
    """An absent marker is ``auto``; an unknown one is a precise error."""
    expect(approval_of(None) is Approval.AUTO, "absent means auto")
    expect(approval_of("granted") is Approval.GRANTED, "a stored name is read back")
    expect(approval_of(Approval.DENIED) is Approval.DENIED, "a member is kept")
    with pytest.raises(ValueError, match="approval: expected one of"):
        approval_of("approved")


def test_correct_answer_waits_for_approval() -> None:
    """A rule with ``require_approval`` records ``pending`` and unlocks nothing."""
    state, _challenge_id = _pending_state()
    result = state.results[0]
    expect(result.correct, "the answer is correct")
    expect(result.approval is Approval.PENDING, "it waits for a parent")
    expect(result.approved is None, "no decision yet")
    child = state.children[0]
    expect(child.privileges == (), "no privilege before the approval")
    expect(pending_approvals(state) == (result,), "the parent's list names it")
    phase = Workflow().phase_of_child(state, "c1", T1)
    expect(phase is ChallengePhase.AWAITING_APPROVAL, "child awaits approval")
    challenge = state.challenges[0]
    expect(
        Workflow().phase_of_challenge(state, challenge, T1) is ChallengePhase.AWAITING_APPROVAL,
        "challenge awaits approval",
    )


def test_pending_answer_blocks_a_new_challenge() -> None:
    """The child cannot start another task while a parent decides."""
    state, _challenge_id = _pending_state()
    with pytest.raises(ValueError, match="waiting for an approval"):
        Workflow().start_challenge(state, "c1", T2, seed=17)


def test_approve_unlocks_the_privilege() -> None:
    """Granting the waiting answer adds the rule's privilege and ends the wait."""
    state, challenge_id = _pending_state()
    granted = Workflow().approve(state, challenge_id, T2)
    result = granted.results[0]
    expect(result.approval is Approval.GRANTED, "the answer is granted")
    expect(result.approved is True, "an approval is a decision")
    expect(granted.children[0].privileges == ("garden",), "the privilege is unlocked")
    expect(pending_approvals(granted) == (), "nothing waits any more")
    challenge = granted.challenges[0]
    expect(
        Workflow().phase_of_challenge(granted, challenge, T2) is ChallengePhase.UNLOCKED,
        "the challenge is unlocked",
    )
    expect(
        Workflow().phase_of_child(granted, "c1", T2) is ChallengePhase.IDLE,
        "the child is idle again",
    )


def test_deny_keeps_the_answer_without_a_privilege() -> None:
    """Refusing the answer records the decision but unlocks nothing."""
    state, challenge_id = _pending_state()
    denied = Workflow().deny(state, challenge_id, T2)
    result = denied.results[0]
    expect(result.approval is Approval.DENIED, "the answer is denied")
    expect(result.approved is False, "a refusal is a decision")
    expect(result.given_answer is not None, "the answer itself is kept")
    expect(denied.children[0].privileges == (), "no privilege on a refusal")
    expect(pending_approvals(denied) == (), "nothing waits any more")
    challenge = denied.challenges[0]
    expect(
        Workflow().phase_of_challenge(denied, challenge, T2) is ChallengePhase.DENIED,
        "the challenge carries the refusal",
    )


def test_a_decision_is_final() -> None:
    """A granted or denied answer cannot be decided a second time."""
    state, challenge_id = _pending_state()
    granted = Workflow().approve(state, challenge_id, T2)
    with pytest.raises(ValueError, match="already decided"):
        Workflow().approve(granted, challenge_id, T2)
    with pytest.raises(ValueError, match="already decided"):
        Workflow().deny(granted, challenge_id, T2)
    denied = Workflow().deny(state, challenge_id, T2)
    with pytest.raises(ValueError, match="already decided"):
        Workflow().approve(denied, challenge_id, T2)


def test_unknown_and_wrong_answers_are_rejected() -> None:
    """Only a correct, waiting answer can be decided."""
    state, _challenge_id = _pending_state()
    with pytest.raises(ValueError, match="has no recorded answer"):
        Workflow().approve(state, "missing", T2)
    # A wrong answer records no result at all until the lockout; a hand-made
    # one must still be refused, because a wrong answer has no privilege.
    from dataclasses import replace

    from custom_components.lerntausch.logic import TaskResult

    wrong_result = TaskResult(
        challenge_id="ch-x",
        child_id="c1",
        task_id=TASK_ID,
        correct=False,
        attempts=1,
        given_answer=TASK.payload["target"] + 1,
        resolved_at=T1,
    )
    wrong_state = replace(state, results=(wrong_result,))
    with pytest.raises(ValueError, match="answered wrongly"):
        Workflow().approve(wrong_state, "ch-x", T2)


def test_auto_rule_still_unlocks_at_once() -> None:
    """A rule without the switch behaves exactly as before AP59."""
    child = Child(child_id="c1", name="Ada", grade=3)
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=(TASK_ID,),
        max_attempts=DEFAULT_MAX_ATTEMPTS,
        expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
        lockout_minutes=DEFAULT_LOCKOUT_MIN,
    )
    start = State(children=(child,), rules=(rule,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    solved = Workflow().submit_answer(
        offered,
        offered.challenges[0].challenge_id,
        TASK.payload["target"],
        T1,
    )
    expect(solved.results[0].approval is Approval.AUTO, "auto marker")
    expect(solved.children[0].privileges == ("garden",), "unlocked right away")


def test_approvals_prune_the_history_window() -> None:
    """Approving prunes by the caller's window like every other transition."""
    state, challenge_id = _pending_state()
    later = "2027-01-03T16:00:00"
    granted = Workflow().approve(state, challenge_id, later, history_days=1)
    expect(granted.results == (), "a stale result is pruned")
    expect(granted.children[0].privileges == ("garden",), "the privilege stays")


def test_low_level_transitions_agree_with_the_workflow() -> None:
    """``approve_result``/``deny_result`` are the pure transitions behind the names."""
    state, challenge_id = _pending_state()
    granted = approve_result(state, challenge_id)
    expect(granted.results[0].approval is Approval.GRANTED, "granted marker")
    denied = deny_result(state, challenge_id)
    expect(denied.results[0].approval is Approval.DENIED, "denied marker")


def test_old_documents_load_without_the_new_keys() -> None:
    """A document from before AP59 has no approval marker and no rule switch."""
    state, _challenge_id = _pending_state()
    document = json.loads(state_to_json_text(state))
    document["results"][0].pop("approval")
    document["rules"][0].pop("require_approval")
    loaded = state_from_json_text(json.dumps(document))
    expect(loaded.results[0].approval is Approval.AUTO, "an old result is auto")
    expect(loaded.results[0].approved is True, "and therefore approved")
    expect(loaded.rules[0].require_approval is False, "an old rule never asked")


def test_json_roundtrip_keeps_the_approval_state() -> None:
    """A pending marker and the rule switch survive the JSON roundtrip."""
    state, _challenge_id = _pending_state()
    text = state_to_json_text(state)
    loaded = state_from_json_text(text)
    expect(loaded == state, "the document roundtrips unchanged")
    document = state_to_json(state)
    expect(document["results"][0]["approval"] == "pending", "pending is stored")  # type: ignore[index]
    expect(document["rules"][0]["require_approval"] is True, "the switch is stored")  # type: ignore[index]

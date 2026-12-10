"""Tests for the LernTausch challenge lifecycle state machine (AP06)."""

from __future__ import annotations

import json

import pytest

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    HISTORY_MAX_DAYS,
)
from custom_components.lerntausch.logic import (
    Challenge,
    ChallengePhase,
    Child,
    Rule,
    State,
    TaskResult,
    Workflow,
    generate_math_task,
    state_from_json_text,
    state_to_json,
    state_to_json_text,
    validate_state,
)

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
T2 = "2026-12-03T16:02:00"
T_LATER = "2026-12-03T17:00:00"
T_STALE_ISSUED = "2020-01-01T00:00:00"
T_STALE_RESOLVED = "2020-01-01T00:05:00"
TODAY = "2026-12-31T12:00:00"
TASK = generate_math_task(3, seed=17)
TASK_ID = TASK.task_id
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK_ID,),
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
    lockout_minutes=DEFAULT_LOCKOUT_MIN,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_phase_enum_complete() -> None:
    """The enum names exactly the nine lifecycle phases of a challenge."""
    expect(ChallengePhase.IDLE == "idle", "IDLE string value")
    expect(ChallengePhase.OFFERED == "offered", "OFFERED string value")
    expect(ChallengePhase.ANSWERED == "answered", "ANSWERED string value")
    expect(ChallengePhase.GRADED == "graded", "GRADED string value")
    expect(ChallengePhase.UNLOCKED == "unlocked", "UNLOCKED string value")
    expect(ChallengePhase.LOCKED_OUT == "locked_out", "LOCKED_OUT string value")
    expect(ChallengePhase.EXPIRED == "expired", "EXPIRED string value")
    # **AP59** (**Q18**): the parent's decision is a phase of its own.
    expect(
        ChallengePhase.AWAITING_APPROVAL == "awaiting_approval",
        "AWAITING_APPROVAL string value",
    )
    expect(ChallengePhase.DENIED == "denied", "DENIED string value")
    expect(len(tuple(ChallengePhase)) == 9, "nine distinct phases")
    expect(len({phase.value for phase in ChallengePhase}) == 9, "distinct values")


def test_idle_before_any_challenge() -> None:
    """A child with no challenge reports IDLE."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    expect(Workflow().phase_of_child(start, "c1", T0) is ChallengePhase.IDLE, "idle at start")


def test_lifecycle_happy_path_unlocks() -> None:
    """Idle -> offered -> graded correct -> unlocked (privilege grows)."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    expect(len(offered.challenges) == 1, "one challenge opened")
    challenge = offered.challenges[0]
    expect(challenge.task.task_id == TASK_ID, "the deterministic task was offered")
    expect(challenge.max_attempts == DEFAULT_MAX_ATTEMPTS, "rule budget honoured")
    expect(challenge.expiry_minutes == DEFAULT_CHALLENGE_EXPIRY_MIN, "rule window honoured")
    challenge_phase_now = Workflow().phase_of_challenge(offered, challenge, T0)
    expect(challenge_phase_now is ChallengePhase.OFFERED, "offered right away")
    child_phase_now = Workflow().phase_of_child(offered, "c1", T0)
    expect(child_phase_now is ChallengePhase.OFFERED, "child in offered phase")
    resolved = Workflow().submit_answer(
        offered,
        challenge.challenge_id,
        TASK.payload["target"],
        T1,
    )
    solved = next(c for c in resolved.challenges if c.challenge_id == challenge.challenge_id)
    solved_phase = Workflow().phase_of_challenge(resolved, solved, T1)
    expect(solved_phase is ChallengePhase.UNLOCKED, "unlocked")
    child_after = next(c for c in resolved.children if c.child_id == "c1")
    expect(child_after.privileges == (RULE.privilege,), "privilege added to child")
    expect(len(resolved.results) == 1, "one graded result recorded")
    result = resolved.results[0]
    expect(result.correct is True, "result is correct")
    expect(result.attempts == 1, "single attempt")
    expect(result.challenge_id == challenge.challenge_id, "result references the challenge")


def test_wrong_attempts_lock_out() -> None:
    """Two wrong attempts burn the budget and lock the child out for the rule window."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    wrong = TASK.payload["target"] + 1
    first = Workflow().submit_answer(offered, challenge.challenge_id, wrong, T1)
    updated = next(c for c in first.challenges if c.challenge_id == challenge.challenge_id)
    expect(updated.attempts_used == 1, "one attempt burned")
    expect(len(first.results) == 0, "no result after a still-open wrong attempt")
    first_phase = Workflow().phase_of_challenge(first, updated, T1)
    expect(first_phase is ChallengePhase.ANSWERED, "still attempting")
    child_phase_first = Workflow().phase_of_child(first, "c1", T1)
    expect(child_phase_first is ChallengePhase.ANSWERED, "child in answering phase")
    locked = Workflow().submit_answer(first, challenge.challenge_id, wrong, T2)
    expect(len(locked.results) == 1, "miss recorded on exhaustion")
    miss = locked.results[0]
    expect(miss.correct is False, "wrong result recorded")
    expect(miss.attempts == DEFAULT_MAX_ATTEMPTS, "all attempts burned")
    child_after = next(c for c in locked.children if c.child_id == "c1")
    expect(child_after.locked_until is not None, "lockout applied")
    expect(
        child_after.locked_until == "2026-12-03T16:17:00",
        "lockout window matches rule lockout_minutes",
    )
    solved = next(c for c in locked.challenges if c.challenge_id == challenge.challenge_id)
    solved_phase = Workflow().phase_of_challenge(locked, solved, T2)
    expect(solved_phase is ChallengePhase.LOCKED_OUT, "locked out")
    child_phase_locked = Workflow().phase_of_child(locked, "c1", T2)
    expect(child_phase_locked is ChallengePhase.LOCKED_OUT, "child locked out")
    idle_after = Workflow().phase_of_child(locked, "c1", T_LATER)
    expect(idle_after is ChallengePhase.IDLE, "idle after lockout expires")


def test_expiry_auto_miss() -> None:
    """A challenge past its window auto-misses with the attempts considered used up."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    missed = Workflow().start_challenge(offered, "c1", T_LATER, seed=18)
    resolved_for_old = tuple(r for r in missed.results if r.challenge_id == challenge.challenge_id)
    expect(len(resolved_for_old) == 1, "auto-miss recorded")
    expect(resolved_for_old[0].correct is False, "miss result")
    expect(resolved_for_old[0].attempts == challenge.max_attempts, "budget consumed by expiry")
    expect(resolved_for_old[0].given_answer is None, "no answer recorded for expiry miss")
    child_after = next(c for c in missed.children if c.child_id == "c1")
    expect(child_after.locked_until is None, "expiry miss does not lock out")
    expect(len(missed.challenges) == 2, "a fresh challenge offered alongside the resolved one")


def test_start_challenge_rejects_open_or_locked() -> None:
    """Re-offering while open or during a lockout raises ``ValueError``."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    with pytest.raises(ValueError, match="already has an open challenge"):
        Workflow().start_challenge(offered, "c1", T1, seed=18)
    wrong = TASK.payload["target"] + 1
    locked = Workflow().submit_answer(offered, offered.challenges[0].challenge_id, wrong, T1)
    locked = Workflow().submit_answer(locked, offered.challenges[0].challenge_id, wrong, T2)
    with pytest.raises(ValueError, match="still locked out"):
        Workflow().start_challenge(locked, "c1", T2, seed=19)
    with pytest.raises(ValueError, match="unknown child_id"):
        Workflow().start_challenge(start, "missing", T0, seed=17)


def test_submit_answer_rejects_unknown_or_resolved() -> None:
    """Unknown and already-resolved challenge ids are rejected."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    with pytest.raises(ValueError, match="unknown challenge_id"):
        Workflow().submit_answer(offered, "ch-nope", TASK.payload["target"], T1)
    first_resolved = Workflow().submit_answer(
        offered,
        offered.challenges[0].challenge_id,
        TASK.payload["target"],
        T1,
    )
    with pytest.raises(ValueError, match="already resolved"):
        Workflow().submit_answer(
            first_resolved,
            offered.challenges[0].challenge_id,
            TASK.payload["target"],
            T2,
        )


def test_json_roundtrip_stable() -> None:
    """A resolved state survives the JSON roundtrip unchanged."""
    child = Child(child_id="c1", name="Ada", grade=3)
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    resolved = Workflow().submit_answer(offered, challenge.challenge_id, TASK.payload["target"], T1)
    text = state_to_json_text(resolved)
    decoded = state_from_json_text(text)
    expect(decoded == resolved, "text roundtrip must be lossless")
    expect(state_to_json_text(decoded) == text, "re-encoding must be stable")
    encoded = state_to_json(resolved)
    expect(json.loads(json.dumps(encoded)) == encoded, "state_to_json is plain JSON")
    expect(validate_state(resolved) is resolved, "resulting state validates")
    for result in resolved.results:
        expect(isinstance(result.given_answer, float), "correct answer stays numeric")


def test_history_pruning_by_timestamp() -> None:
    """Results older than ``HISTORY_MAX_DAYS`` and their challenges are dropped."""
    child = Child(child_id="c1", name="Ada", grade=3)
    old_challenge = Challenge(
        challenge_id="ch-old",
        child_id="c1",
        task=TASK,
        max_attempts=1,
        expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
        attempts_used=1,
        issued_at=T_STALE_ISSUED,
    )
    old_result = TaskResult(
        challenge_id="ch-old",
        child_id="c1",
        task_id=TASK_ID,
        correct=True,
        attempts=1,
        given_answer=int(TASK.payload["target"]),
        resolved_at=T_STALE_RESOLVED,
    )
    start = State(
        children=(child,),
        tasks=(TASK,),
        rules=(RULE,),
        challenges=(old_challenge,),
        results=(old_result,),
    )
    advanced = Workflow().start_challenge(start, "c1", TODAY, seed=17)
    results_ids = {r.challenge_id for r in advanced.results}
    challenge_ids = {c.challenge_id for c in advanced.challenges}
    expect("ch-old" not in results_ids, "stale result pruned")
    expect("ch-old" not in challenge_ids, "stale challenge pruned alongside result")
    expect(len(advanced.results) == 0, "no stale results kept")
    expect(len(advanced.challenges) == 1, "only the freshly offered challenge remains")
    fresh = advanced.challenges[0]
    expect(fresh.child_id == "c1", "the new challenge belongs to the child")
    expect(fresh.challenge_id not in results_ids, "open challenge has no result yet")
    cutoff = "2025-12-31T12:00:00"
    expect(T_STALE_RESOLVED < cutoff, "stale resolved_at precedes the HISTORY_MAX_DAYS cutoff")
    expect(HISTORY_MAX_DAYS == 365, "pruning window width matches const")

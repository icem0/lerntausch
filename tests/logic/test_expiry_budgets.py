"""
The budgets of the entry really bite (AP34).

Four findings, all in ``custom_components/lerntausch/logic``:

* the **history window** was ignored -- ``prune_history`` used the
  ``HISTORY_MAX_DAYS`` constant, so the ``history_max_days`` knob of the Options
  dialog was validated, stored and then never used;
* the **auto-miss** of an expired challenge was thrown away: ``advance_expiry``
  resolved the challenge and the "already resolved" check then raised, so the
  caller never learned that the deadline had passed and the resolved state was
  discarded;
* an **expired challenge** stayed in the phase ``offered`` -- the card said
  "a task is waiting" while the task was dead;
* the phase ``UNLOCKED`` hung on the **history** instead of on the child: after
  the pruning the child still owned the privilege, but the phase fell back to
  ``graded``.

The tests are in the ``logic`` package on purpose: they need no Home Assistant.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.const import HISTORY_MAX_DAYS
from custom_components.lerntausch.logic import (
    Challenge,
    ChallengePhase,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    TaskResult,
    Workflow,
    generate_math_task,
)
from custom_components.lerntausch.logic.workflow import ChallengeExpiredError
from custom_components.lerntausch.logic.workflow_phases import (
    history_days_from_options,
    prune_history,
)

T0 = "2026-12-01T10:00:00"
T1 = "2026-12-01T10:01:00"
T2 = "2026-12-01T10:02:00"
#: An hour past the default expiry window of 30 minutes.
T_LATE = "2026-12-01T11:00:00"
#: The next day -- a day later than every result of the test.
T_PRUNE = "2026-12-02T12:00:00"
#: Thirty-seven days before T0 -- outside a 30-day window, inside a year.
T_OLD = "2026-10-25T10:00:00"


def _configured(task: Task) -> Task:
    """
    Return the task as the **entry configures** it: with its class in the payload.

    A generated task (one whose class is encoded in its id) belongs to exactly
    the class it was generated for; a task the entry configures keeps the
    tolerance of one class, so the streak of a child never locks them out of
    it (AP38/AP78).
    """
    return Task(task_id=task.task_id, kind=task.kind, payload={**task.payload, "grade": 3})


#: The tasks of the entry: they name their class in the payload, like a task a
#: parent writes by hand (AP78).
TASK = _configured(generate_math_task(3, seed=17))
OTHER_TASK = _configured(generate_math_task(3, seed=18))
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
#: A rule that names two tasks: the child owns the privilege only when it
#: solved **both** -- the case the pruning used to erase.
TWO_TASK_RULE = Rule(
    rule_id="r2",
    privilege="bike",
    task_ids=(TASK.task_id, OTHER_TASK.task_id),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def ada(privileges: tuple[str, ...] = ()) -> Child:
    """Return the child the tests work with."""
    return Child(child_id="c1", name="Ada", grade=3, privileges=privileges)


def old_result() -> TaskResult:
    """Return a result that was resolved forty days ago."""
    return TaskResult(
        challenge_id="ch-old",
        child_id="c1",
        task_id=TASK.task_id,
        correct=True,
        attempts=1,
        given_answer=int(TASK.payload["target"]),
        resolved_at=T_OLD,
    )


def old_challenge() -> Challenge:
    """Return the challenge of :func:`old_result` -- with a window that never ends."""
    return Challenge(
        challenge_id="ch-old",
        child_id="c1",
        task=TASK,
        max_attempts=2,
        # A window of forty days: the challenge is *not* expired, so the test
        # measures the pruning alone and not the auto-miss.
        expiry_minutes=60 * 24 * 40,
        attempts_used=1,
        issued_at=T_OLD,
    )


def state_with_old_history() -> State:
    """Return a state whose only result is forty days old."""
    return State(
        children=(ada(),),
        tasks=(TASK,),
        rules=(RULE,),
        challenges=(old_challenge(),),
        results=(old_result(),),
    )


# --------------------------------------------------------------- the history window


def test_the_history_window_comes_from_the_entry_options() -> None:
    """The ``history_max_days`` knob is read from the options mapping."""
    expect(history_days_from_options(None) == HISTORY_MAX_DAYS, "the default is the constant")
    expect(
        history_days_from_options({"history_max_days": 30}) == 30,
        "the entry's own window wins over the default",
    )
    expect(
        history_days_from_options({"history_max_days": 7}) == 7,
        "every window is passed through",
    )
    with pytest.raises(ValueError, match="history days"):
        history_days_from_options({"history_max_days": 0})


def test_prune_history_uses_the_given_window() -> None:
    """A window of 30 days drops a forty-day-old result; 365 days keeps it."""
    state = state_with_old_history()
    dropped = prune_history(state, T0, 30)
    expect(dropped.results == (), "the forty-day-old result is gone")
    expect(dropped.challenges == (), "and its challenge with it")
    kept = prune_history(state, T0, HISTORY_MAX_DAYS)
    expect(len(kept.results) == 1, "the default window keeps the result")
    expect(len(kept.challenges) == 1, "and its challenge")


def test_the_workflow_prunes_with_the_given_window() -> None:
    """A transition prunes with the entry's window, not with the constant."""
    state = state_with_old_history()
    pruned = Workflow().start_challenge(state, "c1", T0, seed=17, history_days=30)
    expect(pruned.results == (), "the stale result is pruned by the transition")
    expect(len(pruned.challenges) == 1, "only the fresh challenge is left")
    kept = Workflow().start_challenge(state, "c1", T0, seed=17, history_days=HISTORY_MAX_DAYS)
    expect(len(kept.results) == 1, "the wide window keeps the old result")


def test_the_entry_knob_reaches_the_pruning() -> None:
    """The options of the entry decide the window the transition prunes to."""
    state = state_with_old_history()
    options = {"history_max_days": 30}
    pruned = Workflow().start_challenge(
        state,
        "c1",
        T0,
        seed=17,
        history_days=history_days_from_options(options),
    )
    expect(pruned.results == (), "the stale result is pruned by the transition")
    wide = {"history_max_days": HISTORY_MAX_DAYS}
    kept = Workflow().start_challenge(
        state,
        "c1",
        T0,
        seed=17,
        history_days=history_days_from_options(wide),
    )
    expect(len(kept.results) == 1, "the wide window keeps the old result")


# ------------------------------------------------------------------- the auto-miss


def test_an_expired_answer_reports_the_deadline() -> None:
    """An answer after the window reports the expiry -- not "already resolved"."""
    child = ada()
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    with pytest.raises(ChallengeExpiredError) as caught:
        Workflow().submit_answer(offered, challenge.challenge_id, TASK.payload["target"], T_LATE)
    expect("expired" in str(caught.value), "the message names the expiry")
    expect("already resolved" not in str(caught.value), "and not the wrong rejection")


def test_the_expired_answer_hands_the_resolved_state_back() -> None:
    """The auto-miss is recorded and the resolved state is not thrown away."""
    child = ada()
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    with pytest.raises(ChallengeExpiredError) as caught:
        Workflow().submit_answer(offered, challenge.challenge_id, TASK.payload["target"], T_LATE)
    resolved = caught.value.state
    expect(len(resolved.results) == 1, "the auto-miss is recorded")
    miss = resolved.results[0]
    expect(miss.correct is False, "the expired challenge counts as a miss")
    expect(miss.given_answer is None, "the late answer is not graded")
    expect(miss.resolved_at == T_LATE, "the miss is resolved at the late time")
    expect(miss.challenge_id == challenge.challenge_id, "the miss belongs to the challenge")
    expect(
        resolved.children[0].locked_until is None,
        "an expired challenge locks nobody out",
    )
    expect(len(offered.results) == 0, "the input state is untouched")


def test_an_already_resolved_challenge_still_says_so() -> None:
    """A challenge resolved by an *earlier* call keeps the old rejection."""
    child = ada()
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    resolved = Workflow().submit_answer(offered, challenge.challenge_id, TASK.payload["target"], T1)
    with pytest.raises(ValueError, match="already resolved"):
        Workflow().submit_answer(resolved, challenge.challenge_id, TASK.payload["target"], T2)


def test_an_expired_challenge_auto_missed_earlier_still_reports_the_expiry() -> None:
    """A challenge an earlier call auto-missed reports the expiry, not "already resolved"."""
    child = ada()
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    # A later transition auto-misses the expired challenge and keeps that state.
    missed = Workflow().start_challenge(offered, "c1", T_LATE, seed=18)
    with pytest.raises(ChallengeExpiredError) as caught:
        Workflow().submit_answer(missed, challenge.challenge_id, TASK.payload["target"], T_LATE)
    expect("expired" in str(caught.value), "the message names the expiry")
    expect(len(caught.value.state.results) == 1, "the auto-miss is still there")


# --------------------------------------------------------------- the expired phase


def test_an_expired_challenge_has_its_own_phase() -> None:
    """A challenge past its window is ``expired`` -- not ``offered``."""
    child = ada()
    start = State(children=(child,), rules=(RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    expect(
        Workflow().phase_of_challenge(offered, challenge, T0) is ChallengePhase.OFFERED,
        "a fresh challenge is offered",
    )
    expect(
        Workflow().phase_of_challenge(offered, challenge, T_LATE) is ChallengePhase.EXPIRED,
        "a challenge past its window is expired",
    )
    expect(
        Workflow().phase_of_child(offered, "c1", T_LATE) is ChallengePhase.EXPIRED,
        "and the child is expired, too",
    )
    expect(
        Workflow().phase_of_child(offered, "c1", T0) is ChallengePhase.OFFERED,
        "before the deadline the child is offered",
    )


# --------------------------------------------------------------- the unlocked phase


def test_unlocked_follows_the_child_and_not_the_history() -> None:
    """The privilege the child owns keeps the phase ``unlocked`` after the pruning."""
    child = ada()
    start = State(children=(child,), tasks=(TASK, OTHER_TASK), rules=(TWO_TASK_RULE,))
    first = Workflow().start_challenge(start, "c1", T0, seed=17)
    answered = Workflow().submit_answer(
        first,
        first.challenges[-1].challenge_id,
        first.challenges[-1].task.payload["target"],
        T1,
    )
    second = Workflow().start_challenge(answered, "c1", T1, seed=18)
    solved = Workflow().submit_answer(
        second,
        second.challenges[-1].challenge_id,
        second.challenges[-1].task.payload["target"],
        T2,
    )
    expect(solved.children[0].privileges == ("bike",), "both tasks solved: the privilege is owned")

    # The history that *proves* the rule is gone -- the pruning dropped it.
    pruned = prune_history(solved, T_PRUNE, 1)
    expect(pruned.results == (), "the history fell out of the window")
    expect(pruned.children[0].privileges == ("bike",), "the child keeps the privilege")

    again = Workflow().start_challenge(pruned, "c1", T_PRUNE, seed=19)
    fresh = again.challenges[-1]
    resolved = Workflow().submit_answer(
        again,
        fresh.challenge_id,
        fresh.task.payload["target"],
        T_PRUNE,
    )
    expect(resolved.children[0].privileges == ("bike",), "the child still owns the privilege")
    phase = Workflow().phase_of_challenge(resolved, fresh, T_PRUNE)
    expect(
        phase is ChallengePhase.UNLOCKED,
        f"the phase is unlocked, not {phase.value}",
    )


def test_a_solved_task_without_the_privilege_stays_graded() -> None:
    """Solving one task of a two-task rule is not an unlock."""
    child = ada()
    start = State(children=(child,), tasks=(TASK, OTHER_TASK), rules=(TWO_TASK_RULE,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge = offered.challenges[0]
    resolved = Workflow().submit_answer(
        offered,
        challenge.challenge_id,
        challenge.task.payload["target"],
        T1,
    )
    expect(resolved.children[0].privileges == (), "one task is not the whole rule")
    phase = Workflow().phase_of_challenge(resolved, challenge, T1)
    expect(phase is ChallengePhase.GRADED, f"the phase is graded, not {phase.value}")


# ------------------------------------------------------------------ the math task


def test_the_math_task_of_the_tests_is_a_math_task() -> None:
    """The fixture is what the tests assume: a math task with a target."""
    expect(TASK.kind is TaskKind.MATH, "a math task")
    expect("target" in TASK.payload, "with the target in the payload")

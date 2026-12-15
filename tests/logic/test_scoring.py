"""
The scoring of the workflow (AP87).

The points are the one thing of the gamification that the **workflow** owns:
the answer decides them. Three rules are written down here, and they are the
rules of **Q24**:

* a correct answer that needs no confirmation is scored right away;
* a correct answer that waits for a parent is scored **when the parent grants
  it** -- not before;
* a wrong answer counts as an answered task but is worth no points.

The **auto-miss** of an expired task counts for nothing: the child was in
school and did not answer.
"""

from __future__ import annotations

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.logic import (
    Child,
    Rule,
    ScoringRules,
    State,
    Workflow,
    generate_math_task,
)

T0 = "2026-12-15T16:00:00"
T1 = "2026-12-15T16:01:00"
T_NEXT_DAY = "2026-12-16T09:00:00"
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
RULE_WITH_APPROVAL = Rule(
    rule_id="r2",
    privilege="tablet",
    task_ids=(TASK_ID,),
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
    lockout_minutes=DEFAULT_LOCKOUT_MIN,
    require_approval=True,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _child(state: State) -> Child:
    """Return the only child of a state."""
    return state.children[0]


def _offered(rules: tuple[Rule, ...] = (RULE,)) -> tuple[State, str]:
    """Offer the child a task and return the state and the challenge id."""
    start = State(children=(Child(child_id="c1", name="Ada", grade=3),), rules=rules)
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    return offered, offered.challenges[-1].challenge_id


def test_a_correct_answer_is_worth_points() -> None:
    """The base amount plus the bonus of the first try."""
    offered, challenge_id = _offered()
    resolved = Workflow().submit_answer(
        offered, challenge_id, TASK.payload["target"], T1
    )
    child = _child(resolved)
    rules = ScoringRules()
    expect(
        child.points == rules.points_per_correct + rules.bonus_first_try,
        f"the points of the answer: {child.points}",
    )
    expect(child.total_solved == 1, "one task answered")
    expect(child.total_correct == 1, "one task right")
    expect(child.day_streak == 1, "the first day of the streak")
    expect(child.last_active_day == "2026-12-15", "the day of the answer")


def test_a_wrong_answer_is_worth_nothing() -> None:
    """The workload counts, the points do not."""
    offered, challenge_id = _offered()
    resolved = Workflow().submit_answer(offered, challenge_id, TASK.payload["target"] + 1, T1)
    child = _child(resolved)
    expect(child.points == 0, "no points for a wrong answer")
    expect(child.total_solved == 0, "a wrong answer inside the budget is no task")
    expect(child.total_correct == 0, "and no right one")


def test_a_wrong_answer_at_the_end_counts_as_answered() -> None:
    """The last wrong attempt ends the task: the workload counts."""
    offered, challenge_id = _offered()
    wrong = TASK.payload["target"] + 1
    used = offered.challenges[-1].max_attempts
    state = offered
    for _ in range(used):
        state = Workflow().submit_answer(state, challenge_id, wrong, T1)
    child = _child(state)
    expect(child.total_solved == 1, "the task was answered")
    expect(child.total_correct == 0, "and it was wrong")
    expect(child.points == 0, "no points")


def test_a_waiting_answer_is_worth_nothing_until_the_parent_grants_it() -> None:
    """Q24: nothing is earned before it is confirmed."""
    offered, challenge_id = _offered((RULE_WITH_APPROVAL,))
    waiting = Workflow().submit_answer(
        offered, challenge_id, TASK.payload["target"], T1
    )
    child = _child(waiting)
    expect(child.points == 0, "no points while it waits")
    granted = Workflow().approve(waiting, challenge_id, T1)
    child = _child(granted)
    rules = ScoringRules()
    expect(
        child.points == rules.points_per_correct + rules.bonus_first_try,
        f"the points after the confirmation: {child.points}",
    )
    expect(child.total_solved == 1, "the task was answered")


def test_a_refused_answer_is_worth_nothing() -> None:
    """A refusal is a decision: no points, no counters."""
    offered, challenge_id = _offered((RULE_WITH_APPROVAL,))
    waiting = Workflow().submit_answer(
        offered, challenge_id, TASK.payload["target"], T1
    )
    refused = Workflow().deny(waiting, challenge_id, T1)
    child = _child(refused)
    expect(child.points == 0, "no points")
    expect(child.total_solved == 0, "the task does not count")


def test_the_day_streak_grows_over_the_days() -> None:
    """Two days in a row: the streak is two."""
    offered, challenge_id = _offered()
    resolved = Workflow().submit_answer(
        offered, challenge_id, TASK.payload["target"], T1
    )
    expect(_child(resolved).day_streak == 1, "the first day")

    # The next task of the next day: the child starts a fresh challenge.
    next_offer = Workflow().start_challenge(resolved, "c1", T_NEXT_DAY, seed=17)
    next_id = next_offer.challenges[-1].challenge_id
    next_state = Workflow().submit_answer(
        next_offer, next_id, TASK.payload["target"], T_NEXT_DAY
    )
    child = _child(next_state)
    expect(child.day_streak == 2, f"the second day: {child.day_streak}")
    expect(child.last_active_day == "2026-12-16", "the day of the second answer")


def test_the_first_badge_is_earned_with_the_first_answer() -> None:
    """The badge stays with the child."""
    offered, challenge_id = _offered()
    resolved = Workflow().submit_answer(
        offered, challenge_id, TASK.payload["target"], T1
    )
    expect(_child(resolved).badges == ("first_task",), "the first badge")


def test_the_scoring_rules_of_the_entry_are_used() -> None:
    """The rules come from the caller -- the entry's own knobs."""
    offered, challenge_id = _offered()
    rules = ScoringRules(points_per_correct=100, bonus_first_try=0)
    resolved = Workflow().submit_answer(
        offered, challenge_id, TASK.payload["target"], T1, scoring=rules
    )
    expect(_child(resolved).points == 100, "the entry's own points")

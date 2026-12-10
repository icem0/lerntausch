"""
The progress a child collects: the class streak and the lockout strikes (AP38).

Before AP38 the class was a floating +-1 offset over the last two results and
the lockout was always exactly the configured minutes:

* the **class wobbled** -- it was forgotten as soon as the result history fell
  out of the window (AP34 prunes it), so a child who had learned something
  started over;
* the **lockout never grew** -- a child who failed systematically got the same
  penalty every time, so the rotation did not teach anything;
* the **auto-miss counted as a wrong answer** -- the child was in school and
  did not answer, which is not the same as answering wrongly.

The streak now lives **on the child** (``Child.streak``) and the strikes too
(``Child.lockout_count``), and the auto-miss is neutral.

The tests are in the ``logic`` package on purpose: they need no Home Assistant.
"""

from __future__ import annotations

from dataclasses import replace

from custom_components.lerntausch.logic import (
    MAX_LOCKOUT_MINUTES,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    TaskResult,
    Workflow,
    advance_expiry,
    apply_lockout,
    counts_for_class,
    fold_answer,
    generate_math_task,
    lockout_minutes_for,
    next_grade,
    reset_lockout,
    state_from_json_text,
    state_to_json_text,
    task_grade,
)

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
T2 = "2026-12-03T16:02:00"
T3 = "2026-12-03T16:03:00"
T4 = "2026-12-03T16:20:00"
T5 = "2026-12-03T16:21:00"
#: After the expiry window of the default budget (30 minutes).
T_MISS = "2026-12-03T17:00:00"


def _configured(task: Task) -> Task:
    """
    Return the task as the **entry configures** it: with its class in the payload.

    A generated task (one whose class is encoded in its id) belongs to exactly
    the class it was generated for; a task the entry configures keeps the
    tolerance of one class, so the streak never locks a child out of it
    (AP38/AP78).
    """
    return Task(task_id=task.task_id, kind=task.kind, payload={**task.payload, "grade": 3})


#: A math task of class 3 -- it carries a class, so it steers the streak.
#: It is a task the **entry configures**: it names its class in the payload,
#: like a task a parent writes by hand. A generated task (one whose class is
#: encoded in its id) belongs to exactly its class instead (AP78).
MATH_TASK = _configured(generate_math_task(3, seed=17))
#: A multiple-choice task without a class: its difficulty is unknown (AP33).
NEUTRAL_TASK = Task(task_id="mc-1", kind=TaskKind.MC, payload={"options": ["a", "b"]})


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def anna(streak: int = 0) -> Child:
    """Build a child of class 3 with the given streak."""
    return Child(child_id="anna", name="Anna", grade=3, streak=streak)


_counter = [0]


def result(child_id: str, correct: bool, task_id: str = MATH_TASK.task_id) -> TaskResult:
    """Build one recorded result for ``child_id``."""
    _counter[0] += 1
    return TaskResult(
        challenge_id=f"ch-{child_id}-{_counter[0]}",
        child_id=child_id,
        task_id=task_id,
        correct=correct,
        attempts=1,
        given_answer="12" if correct else None,
        resolved_at=T0,
    )


def answer(
    state: State,
    correct: bool,
    child_id: str = "anna",
    task: Task = MATH_TASK,
) -> State:
    """
    Fold one answer into the child's streak **and** record it.

    The workflow does the same in two steps: the streak is folded over the
    answers recorded *before* it, then the answer itself is written down. The
    test follows that order, so the pairing sees the history the workflow
    leaves behind.
    """
    folded = fold_answer(state, child_id, task, correct)
    return replace(folded, results=folded.results + (result(child_id, correct, task.task_id),))


# --------------------------------------------------------------- the streak


def test_two_correct_answers_in_a_row_lift_the_class() -> None:
    """A **pair** of correct answers moves the class one step up."""
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    first = answer(state, True)
    expect(first.children[0].streak == 0, "a single answer moves nothing")
    second = answer(first, True)
    expect(second.children[0].streak == 1, "the second correct answer lifts the streak")
    expect(next_grade(second.children[0]) == 4, "the class follows the streak")


def test_two_wrong_answers_in_a_row_lower_the_class() -> None:
    """A **pair** of wrong answers moves the class one step down."""
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    first = answer(state, False)
    expect(first.children[0].streak == 0, "a single answer moves nothing")
    second = answer(first, False)
    expect(second.children[0].streak == -1, "the second wrong answer lowers the streak")
    expect(next_grade(second.children[0]) == 2, "the class follows the streak")


def test_a_mixed_pair_leaves_the_class_standing() -> None:
    """One correct and one wrong answer leave the class where it stands."""
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    first = answer(state, True)
    second = answer(first, False)
    expect(second.children[0].streak == 0, "a mixed pair moves nothing")
    expect(next_grade(second.children[0]) == 3, "the class stands")


def test_a_task_without_a_class_moves_nothing() -> None:
    """A task without a class says nothing about the child's level (AP33)."""
    state = State(children=(anna(),), tasks=(NEUTRAL_TASK,))
    folded = fold_answer(state, "anna", NEUTRAL_TASK, True)
    expect(folded.children[0].streak == 0, "a classless task moves no streak")


def test_the_auto_miss_is_neutral() -> None:
    """The auto-miss of an expired challenge neither counts nor breaks a pair."""
    # The child answered correctly, then the next task expired without an
    # answer. The expiry must not lower the class -- the child was in school.
    answered = answer(State(children=(anna(),), tasks=(MATH_TASK,)), True)
    expect(counts_for_class(answered, answered.results[0]), "a real answer counts")

    offered = Workflow().start_challenge(answered, "anna", T1, seed=18)
    expired = advance_expiry(offered, T_MISS)
    expect(len(expired.results) == 2, "the expiry was recorded")
    miss = expired.results[-1]
    expect(not miss.correct, "the miss is wrong in the record")
    expect(not counts_for_class(expired, miss), "the auto-miss does not count")

    # A correct answer after the expiry still pairs with the earlier one --
    # the miss is transparent.
    folded = answer(expired, True)
    expect(folded.children[0].streak == 1, "the expiry did not break the run")


def test_the_streak_survives_the_pruning_of_the_history() -> None:
    """
    The class does not forget what the child learned (AP38).

    The result history is pruned (AP34); the streak lives on the child, so the
    class stands even when the proof is gone.
    """
    state = State(children=(anna(streak=1),), tasks=(MATH_TASK,))
    expect(next_grade(state.children[0]) == 4, "the class follows the streak")
    pruned = State(children=(anna(streak=1),), tasks=(MATH_TASK,))
    expect(pruned.results == (), "the history is gone")
    expect(next_grade(pruned.children[0]) == 4, "the class survived the pruning")


def test_the_streak_is_bounded_to_one_step() -> None:
    """The class moves one step at a time, never further."""
    expect(next_grade(anna(streak=5)) == 4, "the streak is clamped to one step")
    expect(next_grade(anna(streak=-5)) == 2, "and to one step down")
    expect(next_grade(Child(child_id="top", name="Top", grade=12, streak=1)) == 12, "cap 12")
    expect(next_grade(Child(child_id="low", name="Low", grade=1, streak=-1)) == 1, "floor 1")


def test_a_configured_task_stays_within_reach() -> None:
    """
    The tasks of the entry stay reachable for the child (AP38).

    The class follows the streak, so a child who answered twice in a row is
    served one class higher. Without a tolerance the task the parent
    configured would drop out of the pool -- and with it the privilege the
    rule unlocks.
    """
    from custom_components.lerntausch.logic import generate_allocation, seeded_random

    state = State(children=(anna(streak=1),), tasks=(MATH_TASK,))
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the child got a task")
    expect(assignments[0].task.task_id == MATH_TASK.task_id, "the configured task is offered")
    expect(task_grade(MATH_TASK) == 3, "the task carries class 3")


# --------------------------------------------------------------- the strikes


def test_the_lockout_grows_with_every_strike() -> None:
    """The penalty doubles with every strike -- but stays bounded."""
    expect(lockout_minutes_for(15, 0) == 15, "the first strike is the configured one")
    expect(lockout_minutes_for(15, 1) == 30, "the second strike is twice as long")
    expect(lockout_minutes_for(15, 2) == 60, "and the third one four times as long")
    expect(lockout_minutes_for(15, 99) == MAX_LOCKOUT_MINUTES, "the penalty is capped at a day")
    expect(lockout_minutes_for(0, 3) == 0, "a disabled lockout stays disabled")


def test_the_strikes_are_counted_and_cleared() -> None:
    """A lockout counts a strike; clearing it takes the strikes with it."""
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    locked = apply_lockout(state, "anna", "2026-12-03T16:30:00")
    expect(locked.children[0].lockout_count == 1, "the strike is counted")
    expect(locked.children[0].locked_until == "2026-12-03T16:30:00", "the penalty is set")
    again = apply_lockout(locked, "anna", "2026-12-03T17:00:00")
    expect(again.children[0].lockout_count == 2, "the second strike is counted")
    cleared = reset_lockout(again, "anna")
    expect(cleared.children[0].lockout_count == 0, "the strikes are gone")
    expect(cleared.children[0].locked_until is None, "the penalty is gone")


def test_a_disabled_lockout_collects_no_strike() -> None:
    """Without a penalty there is nothing to count."""
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    untouched = apply_lockout(state, "anna", None)
    expect(untouched.children[0].lockout_count == 0, "no strike without a penalty")
    expect(untouched.children[0].locked_until is None, "and no penalty either")


def test_the_workflow_locks_the_child_out_and_grows_the_penalty() -> None:
    """A wrong answer locks the child out; the next one is longer."""
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=(MATH_TASK.task_id,),
        max_attempts=1,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    child = anna()
    start = State(children=(child,), tasks=(MATH_TASK,), rules=(rule,))
    offered = Workflow().start_challenge(start, "anna", T0, seed=17)
    wrong = str(MATH_TASK.payload["target"]) + "9"
    locked = Workflow().submit_answer(
        offered,
        offered.challenges[-1].challenge_id,
        wrong,
        T1,
    )
    expect(locked.children[0].locked_until is not None, "the child is locked out")
    expect(locked.children[0].lockout_count == 1, "the strike is counted")

    # The lockout expires, the child tries again and fails again: the penalty
    # is now longer.
    later = Workflow().start_challenge(locked, "anna", T4, seed=18)
    locked_again = Workflow().submit_answer(
        later,
        later.challenges[-1].challenge_id,
        wrong,
        T5,
    )
    expect(locked_again.children[0].lockout_count == 2, "the second strike is counted")
    first_until = locked.children[0].locked_until
    second_until = locked_again.children[0].locked_until
    expect(first_until is not None and second_until is not None, "both penalties are set")
    expect(str(second_until) > str(first_until), "the second penalty lasts longer")


def test_an_old_document_still_loads() -> None:
    """A state document written before AP38 loads unchanged (the counters default)."""
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    document = state_to_json_text(state)
    without = document.replace('"streak": 0,', "").replace('"lockout_count": 0,', "")
    loaded = state_from_json_text(without)
    expect(loaded.children[0].streak == 0, "the streak defaults to zero")
    expect(loaded.children[0].lockout_count == 0, "the strikes default to zero")

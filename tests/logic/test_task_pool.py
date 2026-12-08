"""
The task pool of the selector: the **configured** tasks come first (AP33).

Before AP33 the pool consisted of nothing but *generated* math tasks, whose ids
(``math:g3:7-3``) never match the ``task_ids`` of a rule (``math-7-3``): no
privilege was ever unlocked and every budget was the ``const.py`` default, so
the whole promise of the app was dead. These tests pin the repaired chain:

* the pool is built from ``state.tasks`` -- the tasks the entry configures;
* a configured task reaches the child whose class it fits, so the rule naming
  it matches and the privilege is unlocked;
* the budgets of that rule are the ones the challenge gets, and the entry's own
  knobs are the fallback for a task no rule names (**Q4**);
* a configured task carries its class in the payload, so it is not handed to
  every child -- and a task without a class stays grade-neutral *without*
  moving the child's own class.

The tests are in the ``logic`` package on purpose: they need no Home Assistant.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    Workflow,
    entry_budgets,
    generate_allocation,
    seeded_random,
    task_grade,
    validate_task,
)

T0 = "2026-12-08T10:00:00"
T1 = "2026-12-08T10:01:00"

#: A task the entry configures by hand: its class lives in the payload.
MATH_TASK = Task(
    task_id="math-7-3",
    kind=TaskKind.MATH,
    payload={"question": "7 - 3 = ?", "target": 4, "grade": 3},
)
#: A second configured task, for a class nobody in this file is in.
OTHER_TASK = Task(
    task_id="math-9-4",
    kind=TaskKind.MATH,
    payload={"question": "9 - 4 = ?", "target": 5, "grade": 6},
)
#: A task without a class: it is offered to everyone (backwards compatibility).
NEUTRAL_TASK = Task(
    task_id="mc-red",
    kind=TaskKind.MC,
    payload={"question": "Which one is red?", "options": ["red", "blue"], "correct": 0},
)
#: The rule that names the configured task -- the thing that never matched.
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=("math-7-3",),
    max_attempts=9,
    expiry_minutes=111,
    lockout_minutes=222,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def anna(grade: int = 3) -> Child:
    """Return the child the tests offer tasks to."""
    return Child(child_id="anna", name="Anna", grade=grade)


def test_the_configured_task_is_offered_to_the_matching_child() -> None:
    """The pool is built from the configured tasks, not only from the generator."""
    state = State(children=(anna(),), tasks=(MATH_TASK, OTHER_TASK))
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the child got exactly one task")
    expect(
        assignments[0].task.task_id == MATH_TASK.task_id,
        "the configured task of the child's class is offered",
    )


def test_the_privilege_is_unlocked_after_the_configured_task() -> None:
    """Solving the configured task unlocks the privilege of the rule naming it."""
    state = State(children=(anna(),), tasks=(MATH_TASK,), rules=(RULE,))
    offered = Workflow().start_challenge(state, "anna", T0, seed=1)
    expect(len(offered.challenges) == 1, "one challenge opened")
    challenge = offered.challenges[0]
    expect(challenge.task.task_id == MATH_TASK.task_id, "the configured task was offered")
    resolved = Workflow().submit_answer(offered, challenge.challenge_id, 4, T1)
    child = next(c for c in resolved.children if c.child_id == "anna")
    expect(child.privileges == (RULE.privilege,), "the privilege of the rule was unlocked")


def test_the_rule_budgets_reach_the_challenge() -> None:
    """A rule with own budgets produces a challenge with exactly those budgets."""
    state = State(children=(anna(),), tasks=(MATH_TASK,), rules=(RULE,))
    offered = Workflow().start_challenge(state, "anna", T0, seed=1)
    challenge = offered.challenges[0]
    expect(challenge.max_attempts == 9, "the attempts of the rule are the ones used")
    expect(challenge.expiry_minutes == 111, "the window of the rule is the one used")


def test_the_rule_lockout_reaches_the_child() -> None:
    """
    The lockout of the rule is the penalty the child gets.

    The rule allows nine attempts, so the penalty only falls when they are used
    up -- the lockout is what the rule's own ``lockout_minutes`` says.
    """
    strict = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=("math-7-3",),
        max_attempts=1,
        expiry_minutes=111,
        lockout_minutes=222,
    )
    state = State(children=(anna(),), tasks=(MATH_TASK,), rules=(strict,))
    offered = Workflow().start_challenge(state, "anna", T0, seed=1)
    challenge = offered.challenges[0]
    wrong = Workflow().submit_answer(offered, challenge.challenge_id, 99, T1)
    child = next(c for c in wrong.children if c.child_id == "anna")
    expect(child.locked_until == "2026-12-08T13:43:00", "the lockout of the rule applies")


def test_the_entry_knobs_are_the_fallback_for_a_task_without_a_rule() -> None:
    """**Q4**: a task no rule names gets the budgets of the entry's own knobs."""
    budgets = entry_budgets(
        {
            "challenge_expiry_minutes": 45,
            "max_attempts": 1,
            "lockout_minutes": 30,
        },
    )
    state = State(children=(anna(),), tasks=(MATH_TASK,))
    offered = Workflow().start_challenge(state, "anna", T0, seed=1, budgets=budgets)
    challenge = offered.challenges[0]
    expect(challenge.max_attempts == 1, "the attempts of the entry options are used")
    expect(challenge.expiry_minutes == 45, "the window of the entry options is used")
    wrong = Workflow().submit_answer(
        offered, challenge.challenge_id, 99, T1, budgets=budgets,
    )
    child = next(c for c in wrong.children if c.child_id == "anna")
    expect(child.locked_until == "2026-12-08T10:31:00", "the lockout of the options applies")


def test_a_configured_task_is_not_offered_to_another_class() -> None:
    """A task of class 6 does not reach a child in class 3."""
    state = State(children=(anna(3),), tasks=(MATH_TASK, OTHER_TASK))
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    offered = [a.task.task_id for a in assignments]
    expect(OTHER_TASK.task_id not in offered, "the task of the other class is not offered")
    expect(MATH_TASK.task_id in offered, "the task of the child's own class is offered")


def test_a_task_without_a_class_is_offered_to_every_child() -> None:
    """A task without a class stays grade-neutral (backwards compatibility)."""
    expect(task_grade(NEUTRAL_TASK) is None, "the task carries no class")
    state = State(children=(anna(1),), tasks=(NEUTRAL_TASK,))
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the neutral task was handed out")
    expect(assignments[0].task.task_id == NEUTRAL_TASK.task_id, "it is the neutral task")


def test_a_task_without_a_class_does_not_move_the_childs_class() -> None:
    """A solved task without a class does not shift the child's own class."""
    from custom_components.lerntausch.logic import TaskResult

    solved = TaskResult(
        challenge_id="ch-anna-1",
        child_id="anna",
        task_id=NEUTRAL_TASK.task_id,
        correct=True,
        attempts=1,
        given_answer="red",
        resolved_at=T0,
    )
    state = State(
        children=(anna(3),),
        tasks=(NEUTRAL_TASK,),
        results=(solved, solved),
    )
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the child still gets a task")
    expect(
        assignments[0].task.task_id != NEUTRAL_TASK.task_id,
        "the solved neutral task is not offered again",
    )
    from custom_components.lerntausch.logic import fold_answer, next_grade

    # The class follows the streak **on the child** (AP38). A task without a
    # class carries no difficulty, so it moves neither the streak nor the class.
    folded = fold_answer(state, "anna", NEUTRAL_TASK, True)
    expect(folded.children[0].streak == 0, "a classless task moves no streak")
    expect(next_grade(folded.children[0]) == 3, "the class of a classless task stands")


def test_the_generator_is_the_fallback_for_a_child_without_a_configured_task() -> None:
    """A child no configured task fits still gets a generated math task."""
    state = State(children=(anna(5),), tasks=(MATH_TASK,))
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the child got a task")
    task = assignments[0].task
    expect(task.task_id != MATH_TASK.task_id, "it is not the task of the other class")
    expect(task_grade(task) == 5, "the generated task fits the child's class")


def test_the_pool_does_not_grow_the_state() -> None:
    """Building the pool does not append anything to the state's tasks."""
    state = State(children=(anna(5),), tasks=(MATH_TASK,))
    generate_allocation(state, seeded_random(1), now=T0)
    expect(len(state.tasks) == 1, "the state's tasks are untouched by the allocation")


def test_a_solved_task_is_not_offered_again() -> None:
    """A task the child already solved does not come back -- the rule needs the rest."""
    from custom_components.lerntausch.logic import TaskResult

    solved = TaskResult(
        challenge_id="ch-anna-1",
        child_id="anna",
        task_id=MATH_TASK.task_id,
        correct=True,
        attempts=1,
        given_answer=4,
        resolved_at=T0,
    )
    second = Task(
        task_id="math-8-3",
        kind=TaskKind.MATH,
        payload={"question": "8 - 3 = ?", "target": 5, "grade": 3},
    )
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=("math-7-3", "math-8-3"),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    state = State(
        children=(anna(3),),
        tasks=(MATH_TASK, second),
        rules=(rule,),
        results=(solved,),
    )
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the child got one task")
    expect(
        assignments[0].task.task_id == second.task_id,
        "the task of the rule that is still open is offered",
    )


def test_the_class_of_a_configured_task_is_read_from_the_payload() -> None:
    """The class comes from the payload, not from the id convention."""
    expect(task_grade(MATH_TASK) == 3, "the payload names the class")
    expect(task_grade(OTHER_TASK) == 6, "the second task names its own class")


def test_a_class_outside_the_range_is_refused() -> None:
    """A task whose payload names a class of 99 is not a valid task."""
    with pytest.raises(ValueError, match="between 1 and 12"):
        validate_task(
            Task(
                task_id="math-broken",
                kind=TaskKind.MATH,
                payload={"question": "1 + 1 = ?", "target": 2, "grade": 99},
            ),
        )

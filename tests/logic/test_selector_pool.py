"""
The pool of the selector: one class batch per class, not one per child (AP78).

Before AP78 every child of a class drew a batch of questions of its own, and
two batches of the same class could hold the very same question. The selector's
"used" set then skipped the duplicate and the second child of the class got
**nothing** -- a rare flake in the workflow ("the child produced no new
challenge"), not a wrong answer.

The tests in this file pin the repaired chain:

* the questions of a class are drawn **once** and are pairwise distinct, so two
  children of one class never receive the same sum;
* a **generated** task belongs to exactly the class it was generated for, a
  **configured** task keeps the tolerance of one class (AP38) and a task
  without any class marker reaches everybody (AP33);
* the **filters** (AP58) still strike the tasks before the randomness picks
  one, and a child whose filters leave nothing is named in the error;
* the **capacity** of a class is honest: a class that runs out of distinct
  questions says so instead of repeating one;
* a fixed **seed** reproduces the identical allocation.

The tests are in the ``logic`` package on purpose: they need no Home Assistant.
"""

from __future__ import annotations

from custom_components.lerntausch.logic import (
    Assignment,
    Child,
    State,
    Task,
    TaskKind,
    generate_allocation,
    generate_math_task,
    math_capacity,
    seeded_random,
)
from custom_components.lerntausch.logic.selector_pool import (
    class_batch,
    grade_ok,
    is_generated,
    task_grade,
)

T0 = "2026-12-08T10:00:00"

#: How many seeds the regression test walks through -- the duplicate the AP
#: fixed was rare (about one in eighty), so one run would not have shown it.
SEEDS = 300


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def configured(task_id: str, question: str, target: int, grade: int) -> Task:
    """Return a task the **entry configures**: it names its class in the payload."""
    return Task(
        task_id=task_id,
        kind=TaskKind.MATH,
        payload={"question": question, "target": target, "grade": grade},
    )


def grouped(assignments: list[Assignment]) -> dict[str, list[Task]]:
    """Group the assigned tasks by child id, preserving the allocation order."""
    by_child: dict[str, list[Task]] = {}
    for assignment in assignments:
        by_child.setdefault(assignment.child_id, []).append(assignment.task)
    return by_child


def test_two_children_of_a_class_get_two_different_questions() -> None:
    """
    **AP78**: the regression of the sibling leak.

    The questions of a class are drawn once and are pairwise distinct, so two
    children of the same class never receive the same sum -- and neither of
    them is left without a task.
    """
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    )
    state = State(children=children)
    for seed in range(SEEDS):
        assignments = generate_allocation(state, seeded_random(seed), now=T0)
        by_child = grouped(assignments)
        expect(len(by_child.get("c1", [])) == 1, f"seed {seed}: the first child got a task")
        expect(len(by_child.get("c2", [])) == 1, f"seed {seed}: the second child got a task")
        questions = {
            task.payload["question"] for tasks in by_child.values() for task in tasks
        }
        expect(len(questions) == 2, f"seed {seed}: the two children got two different questions")


def test_many_children_of_a_class_share_the_batch_without_a_duplicate() -> None:
    """**AP78**: a whole class of children draws one batch, and all of it is used."""
    children = tuple(
        Child(child_id=f"c{index}", name=f"Kind {index}", grade=4) for index in range(6)
    )
    state = State(children=children)
    assignments = generate_allocation(state, seeded_random(21), now=T0)
    by_child = grouped(assignments)
    for child in children:
        expect(len(by_child.get(child.child_id, [])) == 1, "every child of the class got a task")
    ids = [assignment.task.task_id for assignment in assignments]
    expect(len(set(ids)) == len(ids), "no question of the class was handed out twice")


def test_a_generated_task_reaches_only_the_child_of_its_class() -> None:
    """**AP78**: a generated task belongs to exactly the class it was generated for."""
    generated = generate_math_task(3, seed=17)
    expect(is_generated(generated), "a task whose id names the class is a generated one")
    expect(task_grade(generated) == 3, "the id names the class of the question")
    children = (
        Child(child_id="c3", name="Ada", grade=3),
        Child(child_id="c4", name="Bo", grade=4),
    )
    state = State(children=children, tasks=(generated,))
    by_child = grouped(generate_allocation(state, seeded_random(1), now=T0))
    expect(
        [task.task_id for task in by_child.get("c3", [])] == [generated.task_id],
        "the child of the class gets the question of the class",
    )
    expect(
        generated.task_id not in [task.task_id for task in by_child.get("c4", [])],
        "the neighbouring class does not get the question of the class",
    )
    for task in by_child.get("c4", []):
        expect(task_grade(task) == 4, "the other child gets a question of their own class")


def test_a_configured_task_stays_within_reach_of_the_streak() -> None:
    """
    **AP78**/**AP38**: a configured task keeps the tolerance of one class.

    The class follows the child's streak, so a child who answered twice in a
    row is served one class higher. The task the parent configured stays within
    reach -- otherwise the privilege its rule unlocks would be out of reach too.
    """
    task = configured("math-7-3", "7 - 3 = ?", 4, 3)
    child = Child(child_id="c1", name="Ada", grade=3, streak=1)
    expect(not is_generated(task), "a task whose payload names the class is a configured one")
    expect(grade_ok(4, task), "the configured task of class 3 reaches the class-4 child")
    state = State(children=(child,), tasks=(task,))
    assignments = generate_allocation(state, seeded_random(1), now=T0)
    expect(len(assignments) == 1, "the child got a task")
    expect(assignments[0].task.task_id == task.task_id, "the configured task is offered")


def test_a_grade_neutral_task_reaches_every_child() -> None:
    """**AP33**: a task without any class marker is offered to every child."""
    neutral = Task(
        task_id="mc-red",
        kind=TaskKind.MC,
        payload={"question": "Which one is red?", "options": ["red", "blue"]},
    )
    expect(task_grade(neutral) is None, "the task carries no class")
    children = (
        Child(child_id="c1", name="Ada", grade=1),
        Child(child_id="c2", name="Bo", grade=9),
    )
    state = State(children=children, tasks=(neutral,))
    by_child = grouped(generate_allocation(state, seeded_random(1), now=T0))
    for child in children:
        expect(
            [task.task_id for task in by_child.get(child.child_id, [])] == [neutral.task_id],
            "the neutral task reaches every child",
        )


def test_a_configured_task_is_reusable_for_several_children() -> None:
    """**AP33**: several children may work on the same configured task at once."""
    task = configured("math-7-3", "7 - 3 = ?", 4, 3)
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
    )
    state = State(children=children, tasks=(task,))
    by_child = grouped(generate_allocation(state, seeded_random(1), now=T0))
    for child in children:
        expect(
            [item.task_id for item in by_child.get(child.child_id, [])] == [task.task_id],
            "the template of the entry is offered to every child that fits",
        )


def test_the_filters_strike_the_tasks_before_the_randomness() -> None:
    """**AP58** (**Q17**): the whitelist restricts, the blacklist removes."""
    first = configured("t1", "2 + 2 = ?", 4, 3)
    second = configured("t2", "3 + 3 = ?", 6, 3)
    whitelisted = Child(
        child_id="ada",
        name="Ada",
        grade=3,
        allowed_task_ids=("t1",),
    )
    by_child = grouped(
        generate_allocation(
            State(children=(whitelisted,), tasks=(first, second)),
            seeded_random(4),
            now=T0,
        ),
    )
    expect(
        [task.task_id for task in by_child.get("ada", [])] == ["t1"],
        "the whitelisted child is served the whitelisted task only",
    )
    blocked = Child(child_id="ada", name="Ada", grade=3, blocked_task_ids=("t1",))
    by_child = grouped(
        generate_allocation(
            State(children=(blocked,), tasks=(first, second)),
            seeded_random(4),
            now=T0,
        ),
    )
    expect(
        [task.task_id for task in by_child.get("ada", [])] == ["t2"],
        "the blacklisted task is out, even though it was whitelisted before",
    )


def test_a_child_without_a_task_is_named_in_the_error() -> None:
    """**AP58**: a child whose filters leave nothing is named, not left empty."""
    forbidden = Child(
        child_id="cid",
        name="Cid",
        grade=3,
        allowed_task_ids=("never-offered",),
    )
    state = State(children=(forbidden,))
    try:
        generate_allocation(state, seeded_random(4), now=T0)
    except ValueError as error:
        message = str(error)
        expect("no task left to offer" in message, "the error names the reason")
        expect("cid" in message, "the error names the child")
    else:
        raise AssertionError("the filters that leave nothing must be reported")


def test_a_class_that_runs_out_of_questions_says_so() -> None:
    """
    **AP78**: the capacity of a class is honest.

    A class that cannot produce enough distinct questions does not raise the
    generator's raw error: the batch is capped at the capacity and the child
    that gets nothing is named.
    """
    capacity = math_capacity(1)
    children = tuple(
        Child(child_id=f"c{index}", name=f"Kind {index}", grade=1) for index in range(capacity + 1)
    )
    state = State(children=children)
    try:
        generate_allocation(state, seeded_random(9), now=T0)
    except ValueError as error:
        message = str(error)
        expect("no task left to offer" in message, "the class that ran out is reported")
        expect("distinct questions" in message, "the message names the capacity of the class")
    else:
        raise AssertionError("a class that ran out of questions must be reported")


def test_the_class_batch_is_capped_at_the_capacity() -> None:
    """**AP78**: the batch never asks the generator for more than it can offer."""
    capacity = math_capacity(3)
    batch = class_batch(3, capacity + 100, seeded_random(5))
    expect(len(batch) == capacity, "the batch is capped at the capacity of the class")
    questions = {task.payload["question"] for task in batch}
    expect(len(questions) == capacity, "the questions of the batch are distinct")


def test_a_fixed_seed_reproduces_the_identical_allocation() -> None:
    """**AP78**: the same seed replays the same allocation, child by child."""
    children = (
        Child(child_id="c1", name="Ada", grade=3),
        Child(child_id="c2", name="Bo", grade=3),
        Child(child_id="c3", name="Cid", grade=5),
    )
    state = State(children=children)
    first = generate_allocation(state, seeded_random(11), now=T0, per_child=2)
    second = generate_allocation(state, seeded_random(11), now=T0, per_child=2)
    expect(
        [(item.child_id, item.task.task_id) for item in first]
        == [(item.child_id, item.task.task_id) for item in second],
        "a fixed seed replays the allocation",
    )
    other = generate_allocation(state, seeded_random(12), now=T0, per_child=2)
    expect(
        [(item.child_id, item.task.task_id) for item in first]
        != [(item.child_id, item.task.task_id) for item in other],
        "another seed draws another allocation",
    )


def test_the_class_of_a_task_is_read_in_one_place() -> None:
    """**AP78**: the selector and the pool read the class of a task the same way."""
    from custom_components.lerntausch.logic import task_grade as public_task_grade

    generated = generate_math_task(5, seed=3)
    configured_task = configured("math-7-3", "7 - 3 = ?", 4, 3)
    neutral = Task(task_id="mc-1", kind=TaskKind.MC, payload={"options": ["a"]})
    expect(public_task_grade is task_grade, "the selector re-exports the one reading")
    expect(task_grade(generated) == 5, "the id names the class of a generated task")
    expect(task_grade(configured_task) == 3, "the payload names the class of a configured task")
    expect(task_grade(neutral) is None, "a task without a marker carries no class")

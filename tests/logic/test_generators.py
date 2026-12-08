"""Tests for the LernTausch math task generators (AP04)."""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    MAX_GRADE,
    MAX_TABLE,
    MIN_GRADE,
    MIN_TABLE,
    CheckResult,
    Task,
    TaskKind,
    check_math,
    generate_math_batch,
    generate_math_task,
    math_difficulty,
    seeded_random,
    task_from_json,
    to_json,
    validate_task,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def questions(tasks: tuple[Task, ...]) -> tuple[str, ...]:
    """Collect the question texts of generated tasks."""
    return tuple(str(task.payload["question"]) for task in tasks)


def test_fixed_seed_determinism() -> None:
    """The same seed or the same Random instance yields the same task."""
    first = generate_math_task(7, seeded_random(11))
    second = generate_math_task(7, seeded_random(11))
    expect(first == second, "same seed produces the same task")
    expect(first.payload == second.payload, "payload reproduced")
    expect(first.task_id == second.task_id, "task ids are deterministic too")
    from_keyword = generate_math_task(4, seed=5)
    from_instance = generate_math_task(4, seeded_random(5))
    expect(from_keyword == from_instance, "the seed keyword matches an instance")


def test_reproducible_instance_sequence() -> None:
    """One shared instance advances its state across repeated draws."""
    rng = seeded_random(5)
    stream = tuple(generate_math_task(MIN_GRADE, rng) for _ in range(4))
    other = seeded_random(5)
    replay = tuple(generate_math_task(MIN_GRADE, other) for _ in range(4))
    expect(len(stream) == 4, "every draw returns a task")
    expect(questions(stream) == questions(replay), "the draw sequence replays")
    expect(len(set(questions(stream))) == 4, "consecutive draws differ")
    restarted = generate_math_task(MIN_GRADE, seeded_random(5))
    first_question = questions(stream)[0]
    expect(restarted.payload["question"] == first_question, "a fresh seed restarts the stream")


def test_grade_scaling() -> None:
    """Difficulty bounds grow with the grade and unlock operators step-wise."""
    low = math_difficulty(MIN_GRADE)
    mid = math_difficulty(3)
    high = math_difficulty(MAX_GRADE)
    expect(low.add_high == 6 and low.sub_high == 9, "documented grade 1 bounds")
    expect(high.add_high == 28 and high.sub_high == 42, "documented grade 12 bounds")
    expect(low.add_high < high.add_high, "addition range grows")
    expect(low.sub_high < high.sub_high, "subtraction range grows")
    expect(low.table_high == MIN_TABLE + MIN_GRADE, "times table starts tiny")
    expect(high.table_high == MAX_TABLE, "grade 12 reaches the table cap")
    expect(low.operators == ("+", "-"), "grade 1: plus and minus only")
    expect(mid.operators == ("+", "-", "*"), "grade 3 unlocks multiplication")
    expect(high.operators == ("+", "-", "*", "/"), "grade 12 unlocks division")
    graded = tuple(math_difficulty(grade) for grade in range(MIN_GRADE, MAX_GRADE + 1))
    expect(
        all(a.add_high <= b.add_high for a, b in zip(graded, graded[1:], strict=False)),
        "addition bounds never shrink with the grade",
    )
    expect(
        all(set(a.operators) <= set(b.operators) for a, b in zip(graded, graded[1:], strict=False)),
        "unlocked operators only grow",
    )
    # AP37: the German curriculum -- the times table is learned in class 3,
    # the division in class 4.
    expect(math_difficulty(3).operators == ("+", "-", "*"), "grade 3 unlocks multiplication")
    expect(math_difficulty(4).operators == ("+", "-", "*", "/"), "division starts at grade 4")


def test_early_grades_stay_small_and_positive() -> None:
    """Early grades only add, subtract and multiply, without negative results."""
    tasks = generate_math_batch(2, 20, seeded_random(2))
    difficulty = math_difficulty(2)
    limit = max(difficulty.add_high, difficulty.sub_high)
    for task in tasks:
        operator = task.payload["operator"]
        operands = task.payload["operands"]
        target = task.payload["target"]
        expect(operator in ("+", "-"), f"grade 2 avoids times and division: {operator}")
        expect(isinstance(operands, list) and len(operands) == 2, "two integer operands")
        expect(all(0 < operand <= limit for operand in operands), "early operands stay small")
        expect(target >= 0, "subtraction never goes negative")
        expect(isinstance(target, int), "target is an integer")
    expect(all(task.kind is TaskKind.MATH for task in tasks), "kind discriminator set")


def test_the_higher_grades_allow_negative_results() -> None:
    """From class 8 on the subtraction may end negative (AP37)."""
    tasks = generate_math_batch(9, 40, seeded_random(9))
    differences = tuple(
        task for task in tasks if task.payload["operator"] == "-"
    )
    expect(differences, "grade 9 batches contain subtractions")
    expect(
        any(task.payload["target"] < 0 for task in differences),
        "a subtraction may end negative",
    )


def test_exact_division_later_grades() -> None:
    """Division tasks divide exactly because the dividend is the product."""
    tasks = generate_math_batch(10, 12, seeded_random(202))
    divisions = tuple(task for task in tasks if task.payload["operator"] == "/")
    expect(divisions, "grade 10 batches contain division tasks")
    for task in divisions:
        dividend, divisor = task.payload["operands"]
        target = task.payload["target"]
        expect(divisor >= MIN_TABLE, "divisor never zero")
        expect(dividend % divisor == 0, "exact division")
        expect(target * divisor == dividend, "target is the integer quotient")


def test_batch_distinct_questions() -> None:
    """Batches carry pairwise distinct questions and task ids."""
    tasks = generate_math_batch(6, 25, seeded_random(19))
    asked = questions(tasks)
    expect(len(tasks) == 25, "batch size honoured")
    expect(len(set(asked)) == len(asked), "questions are pairwise distinct")
    task_ids = tuple(task.task_id for task in tasks)
    expect(len(set(task_ids)) == len(task_ids), "task ids are pairwise distinct")
    expect(
        all(task_id.startswith("math:g6:") for task_id in task_ids),
        "task ids embed the grade",
    )


def test_batch_reproducible_and_over_capacity() -> None:
    """A seeded batch replays; oversized batches raise with the capacity."""
    again = generate_math_batch(2, 30, seed=8)
    once = generate_math_batch(2, 30, seed=8)
    expect(questions(again) == questions(once), "same seed replays the batch")
    difficulty = math_difficulty(MIN_GRADE)
    capacity = difficulty.add_high**2 + difficulty.sub_high * (difficulty.sub_high + 1) // 2
    with pytest.raises(ValueError, match="offers only 81"):
        generate_math_batch(MIN_GRADE, capacity + 1)
    with pytest.raises(ValueError, match="expected at least one task"):
        generate_math_batch(1, 0)
    with pytest.raises(ValueError, match="expected at least one task"):
        generate_math_batch(1, -3)


def test_generated_tasks_pass_checker() -> None:
    """Every generated payload grades correct against its own target."""
    for grade in (MIN_GRADE, 4, 7, MAX_GRADE):
        for task in generate_math_batch(grade, 8, seeded_random(grade * 100)):
            target = task.payload["target"]
            result = check_math(task.payload, target)
            expect(isinstance(result, CheckResult), "checker result type")
            expect(result.correct, "checker roundtrip correct")
            near_miss = check_math(task.payload, target + 1)
            expect(not near_miss.correct, "off-by-one answer is wrong")
            inconsistent = dict(task.payload, target=target + 1)
            with pytest.raises(ValueError, match="not the target"):
                check_math(inconsistent, target + 1)


def test_generated_tasks_survive_validation_and_json() -> None:
    """AP02 validation and the JSON roundtrip accept generated tasks."""
    task = generate_math_task(9, seed=4)
    expect(validate_task(task) is not None, "AP02 validate_task accepts the task")
    expect(task_from_json(to_json(task)) == task, "JSON roundtrip reproduces the task")
    encoded = to_json(task)
    expect(isinstance(encoded["payload"], dict), "payload stays a plain dict")
    expect(isinstance(encoded["payload"]["operands"], list), "operands roundtrip as a list")
    clone = Task(task_id=task.task_id, kind=task.kind, payload=dict(task.payload))
    expect(clone == task, "hand-built clones compare equal")


def test_invalid_grade() -> None:
    """Grades outside the AP02 range 1..12 are rejected."""
    with pytest.raises(ValueError, match="between 1 and 12"):
        generate_math_task(MIN_GRADE - 1, seeded_random(1))
    with pytest.raises(ValueError, match="between 1 and 12"):
        generate_math_batch(MAX_GRADE + 1, 1)
    with pytest.raises(ValueError, match="expected an integer"):
        math_difficulty(4.5)

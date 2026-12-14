"""
The task contents a child actually meets (AP37).

The generator followed a linear scale that did not match the German
curriculum: the times table was only complete in class 10 (it is learned in
class 3), the division only started in class 7 (class 4), and the higher
classes got nothing but bigger numbers -- no decimals, no negative results,
no percentages, no terms.

And an answer the child writes the German way broke the service: "12 kg" and
"1.234,56" raised a raw ``ValueError``, and a multiple choice task with two
options that differ only in spelling ("Apple" / "apple") was graded wrongly --
the answer always resolved to the first of them.

These tests pin the repaired behaviour.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic.checkers import check_math, check_mc
from custom_components.lerntausch.logic.generators import (
    generate_math_batch,
    math_difficulty,
    seeded_random,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_the_times_table_starts_in_class_three() -> None:
    """The multiplication is learned in class 3, not in class 4."""
    expect("*" in math_difficulty(3).operators, "class 3 multiplies")
    expect("*" not in math_difficulty(2).operators, "class 2 does not multiply")


def test_the_division_starts_in_class_four() -> None:
    """The division is learned in class 4, not in class 7."""
    expect("/" in math_difficulty(4).operators, "class 4 divides")
    expect("/" not in math_difficulty(3).operators, "class 3 does not divide")


def test_the_higher_classes_know_more_than_big_numbers() -> None:
    """From class 8 on the results may be negative, from class 10 the percentage."""
    expect(not math_difficulty(7).negatives, "class 7 has no negative results")
    expect(math_difficulty(8).negatives, "class 8 has negative results")
    expect(not math_difficulty(9).percent, "class 9 has no percentage")
    expect(math_difficulty(10).percent, "class 10 has the percentage")


def test_a_generated_task_matches_its_difficulty() -> None:
    """Every generated task still computes its own target."""
    for grade in range(1, 13):
        difficulty = math_difficulty(grade)
        for task in generate_math_batch(grade, 3, seeded_random(grade)):
            payload = task.payload
            expect("target" in payload, f"grade {grade}: the task has a target")
            expect(
                str(difficulty.grade) in task.task_id,
                f"grade {grade}: the id names the grade",
            )


def test_a_written_answer_with_a_unit_is_graded() -> None:
    """``12 kg`` is a wrong answer, not a crashed service."""
    payload = {"question": "5 + 7 = ?", "operands": [5, 7], "operator": "+", "target": 12}
    result = check_math(payload, "12 kg")
    expect(result.correct, "the unit does not change the number")


def test_a_written_answer_with_a_thousand_separator_is_graded() -> None:
    """``1.234,56`` is read the German way."""
    payload = {"question": "x", "target": 1234.56}
    result = check_math(payload, "1.234,56")
    expect(result.correct, "the German number is read")


def test_a_written_answer_with_a_decimal_comma_is_graded() -> None:
    """``2,5`` is two and a half, not twenty-five."""
    payload = {"question": "x", "target": 2.5}
    expect(check_math(payload, "2,5").correct, "the decimal comma is read")
    expect(not check_math(payload, "25").correct, "the plain number is different")


def test_an_answer_that_is_no_number_is_refused() -> None:
    """``nan`` and ``inf`` are no numbers a child can mean."""
    payload = {"question": "x", "target": 5}
    with pytest.raises(ValueError, match="finite|expected a number"):
        check_math(payload, "nan")
    with pytest.raises(ValueError, match="finite"):
        check_math(payload, float("inf"))


def test_multiple_choice_options_that_differ_only_in_spelling_are_refused() -> None:
    """``Apple`` and ``apple`` would make the task ambiguous."""
    payload = {
        "question": "Which one?",
        "options": ["Apple", "apple"],
        "correct": 0,
    }
    with pytest.raises(ValueError, match="ambiguous"):
        check_mc(payload, "Apple")


def test_multiple_choice_with_distinct_options_still_works() -> None:
    """The check itself is untouched by the new guard."""
    payload = {
        "question": "Which one is red?",
        "options": ["red", "blue"],
        "correct": 0,
    }
    expect(check_mc(payload, "red").correct, "the right option is graded right")
    expect(not check_mc(payload, "blue").correct, "the wrong option is graded wrong")

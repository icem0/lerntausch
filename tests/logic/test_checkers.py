"""Grading tests for the LernTausch checkers: math, mc and vocab (AP03)."""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    MATH_TOLERANCE,
    CheckResult,
    Task,
    TaskKind,
    check,
    check_math,
    check_mc,
    check_vocab,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


MATH_PAYLOAD = {"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4}
MC_PAYLOAD = {"question": "Which one is red?", "options": ["red", "blue"], "correct": 0}
VOCAB_PAYLOAD = {"question": "Wie sagt du apple?", "word": "Äpfel", "answers": ["Äpfel", "aepfel"]}


def test_math_exact_and_tolerant() -> None:
    """Integer answers match, near-misses inside the tolerance count as correct."""
    result = check_math(MATH_PAYLOAD, 4)
    expect(result.correct, "exact integer match")
    expect(result.normalized == 4.0, "normalized answer is a float")
    near = check_math({"question": "q", "target": 4}, 4 + MATH_TOLERANCE / 2)
    expect(near.correct, "tolerant float match")
    far = check_math({"question": "q", "target": 4}, 4.1)
    expect(not far.correct, "0.1 away is wrong")


def test_math_numeric_strings() -> None:
    """Numeric strings with decimal comma or dot are accepted and echoed."""
    payload = {"question": "q", "operands": [3.5, 0], "operator": "+", "target": 3.5}
    result = check_math(payload, " 3,50 ")
    expect(result.correct, "decimal comma string matches")
    expect(result.normalized == 3.5, "parsed to float")
    expect(result.feedback == "interpreted as 3.5", "normalization echoed as feedback")
    with pytest.raises(ValueError, match="expected a number"):
        check_math(MATH_PAYLOAD, "seven")


@pytest.mark.parametrize(
    ("written", "target"),
    [
        ("1.000", 1000),
        ("12.345.678", 12345678),
        ("1.234,56", 1234.56),
        ("12kg", 12),
        ("12 kg", 12),
        ("5 €", 5),
        ("-3°C", -3),
        ("1,5m", 1.5),
        ("0.125", 0.125),
        ("2.5", 2.5),
        ("12 Äpfel", 12),
    ],
)
def test_math_reads_numbers_the_way_a_child_writes_them(written: str, target: float) -> None:
    """Thousand points and units without a space are read (AP72)."""
    result = check_math({"question": "q", "target": target}, written)
    expect(result.correct, f"{written!r} reads as {target}")


@pytest.mark.parametrize("written", ["3/4", "€5", "12 kg 5"])
def test_math_does_not_guess_other_text(written: str) -> None:
    """Text that is not one number with an optional unit is refused."""
    with pytest.raises(ValueError, match="expected a number"):
        check_math({"question": "q", "target": 12}, written)


def test_math_four_digits_after_a_point_are_decimals() -> None:
    """Only groups of exactly three digits are thousands: "1.0000" is one."""
    expect(not check_math({"question": "q", "target": 1000}, "1.0000").correct, "not 1000")
    expect(check_math({"question": "q", "target": 1}, "1.0000").correct, "but 1")


def test_math_expected_alias() -> None:
    """The AP02 example payload shape (``expected``) works as target alias."""
    task = Task(task_id="t1", kind=TaskKind.MATH, payload={"question": "7 + 3 = ?", "expected": 10})
    result = check_math(task.payload, 10)
    expect(result.correct, "expected alias grades")
    with pytest.raises(ValueError, match="numeric target"):
        check_math({"question": "q"}, 1)


def test_math_payload_consistency() -> None:
    """operands/operator must reproduce the target, division by zero is rejected."""
    inconsistent = {"question": "q", "operands": [7, 3], "operator": "-", "target": 5}
    with pytest.raises(ValueError, match="not the target"):
        check_math(inconsistent, 4)
    with pytest.raises(ValueError, match="divide by zero"):
        check_math({"question": "q", "operands": [4, 0], "operator": "/", "target": 1}, 1)
    with pytest.raises(ValueError, match="at least two numbers"):
        check_math({"question": "q", "operands": [1], "operator": "+", "target": 1}, 1)
    with pytest.raises(ValueError, match="expected one of"):
        check_math({"question": "q", "operands": [2, 2], "operator": "^", "target": 4}, 4)


def test_math_answer_types() -> None:
    """Booleans are not numbers and nested junk answers are rejected."""
    with pytest.raises(ValueError, match="expected a number"):
        check_math(MATH_PAYLOAD, True)
    with pytest.raises(ValueError, match="expected a number"):
        check_math(MATH_PAYLOAD, None)


def test_mc_index_and_text_answers() -> None:
    """Indices and normalized option texts grade the same way."""
    expect(check_mc(MC_PAYLOAD, 0).correct, "index answer matches")
    expect(check_mc(MC_PAYLOAD, " RED ").correct, "option text matches case-insensitively")
    wrong = check_mc(MC_PAYLOAD, "blue")
    expect(not wrong.correct, "wrong option")
    expect(wrong.normalized == (1,), "normalized to referenced index")
    with pytest.raises(ValueError, match="out of range"):
        check_mc(MC_PAYLOAD, 9)


def test_mc_multi_answer() -> None:
    """Multi-answer tasks compare sets of indices exactly."""
    payload = {
        "question": "Pick the fruits",
        "options": ["apple", "car", "pear"],
        "correct": [0, 2],
    }
    full = check_mc(payload, ["apple", 2])
    expect(full.correct, "both correct options referenced")
    expect(full.normalized == (0, 2), "indices normalized sorted")
    partial = check_mc(payload, [0])
    expect(not partial.correct, "subset is wrong")
    extra = check_mc(payload, [0, 1, 2])
    expect(not extra.correct, "superset is wrong")
    payload_id = {"question": "q", "options": ["a", "b"], "correct": "B"}
    expect(check_mc(payload_id, 1).correct, "payload accepts option text id")


def test_mc_unknown_option_text() -> None:
    """Unknown option texts are wrong answers, not invalid answers."""
    result = check_mc(MC_PAYLOAD, "kiwi")
    expect(not result.correct, "free text is wrong")
    expect("did not match any option" in result.feedback, "feedback explains the miss")
    expect(result.normalized == ("kiwi",), "normalized keeps the text")


def test_mc_invalid_answers_and_payloads() -> None:
    """Malformed answers, empty lists and bad payloads raise ValueError."""
    with pytest.raises(ValueError, match="option index or option text"):
        check_mc(MC_PAYLOAD, True)
    with pytest.raises(ValueError, match="option index or option text"):
        check_mc(MC_PAYLOAD, {"pick": "red"})
    with pytest.raises(ValueError, match="empty answer list"):
        check_mc(MC_PAYLOAD, [])
    with pytest.raises(ValueError, match="non-empty option list"):
        check_mc({"question": "q", "correct": 0}, 0)
    with pytest.raises(ValueError, match="not part of the options"):
        check_mc({"question": "q", "options": ["a"], "correct": "b"}, 0)
    with pytest.raises(ValueError, match="correct options must be unique"):
        check_mc({"question": "q", "options": ["a", "b"], "correct": [0, 0]}, 0)
    with pytest.raises(ValueError, match="at least one correct option"):
        check_mc({"question": "q", "options": ["a"], "correct": []}, 0)


def test_vocab_normalization() -> None:
    """Accents, case and padding are ignored on both sides."""
    result = check_vocab(VOCAB_PAYLOAD, " ÄPFEL ")
    expect(result.correct, "accented uppercase answer accepted")
    expect(result.normalized == "apfel", "normalized answer echoed")
    expect(check_vocab(VOCAB_PAYLOAD, "aepfel").correct, "spelling variant accepted")
    with pytest.raises(ValueError, match="expected a string"):
        check_vocab(VOCAB_PAYLOAD, 42)


def test_vocab_wrong_answer_feedback() -> None:
    """A wrong answer keeps the normalized answer as feedback."""
    result = check_vocab(VOCAB_PAYLOAD, "Banane")
    expect(not result.correct, "banana is wrong")
    expect(result.feedback.startswith("normalized answer"), "normalized feedback present")
    empty = check_vocab(VOCAB_PAYLOAD, "   ")
    expect(not empty.correct, "blank answer is wrong")
    expect(empty.normalized == "", "blank normalized to empty")


def test_vocab_payload_errors() -> None:
    """Vocab payloads need the AP02 keys ``word`` and non-empty ``answers``."""
    with pytest.raises(ValueError, match=r"payload\['word'\]"):
        check_vocab({"question": "q", "answers": ["a"]}, "a")
    with pytest.raises(ValueError, match="non-empty list of accepted answers"):
        check_vocab({"question": "q", "word": "Äpfel"}, "aepfel")


def test_dispatch_all_kinds() -> None:
    """The dispatcher grades each kind from its raw string or enum discriminator."""
    expect(check("math", MATH_PAYLOAD, 4).correct, "string kind math")
    expect(check("mc", MC_PAYLOAD, "red").correct, "string kind mc")
    expect(check("vocab", VOCAB_PAYLOAD, "äpfel").correct, "string kind vocab")
    task = Task(task_id="t9", kind=TaskKind.MC, payload=MC_PAYLOAD)
    result = check(task.kind, task.payload, 0)
    expect(
        result == CheckResult(correct=True, normalized=(0,), feedback=""),
        "Task discriminator works as kind with exact echo fields",
    )


def test_dispatch_unknown_kind() -> None:
    """Unknown kind discriminators raise with the allowed-values hint."""
    with pytest.raises(ValueError, match="expected one of"):
        check("history", {"question": "q"}, "whatever")

"""
Answer checkers for the LernTausch task kinds (AP03).

Every checker grades one child answer against the free-form payload of an AP02
``Task`` (kind discriminator plus payload). The kind-specific payload schemas
are settled here and documented per kind:

- math payload:
    {"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4}
  ``target`` (alias ``expected`` as used in the AP02 examples) is required and
  must be a number. ``operands`` and ``operator`` are optional; when either is
  present both are required and must reproduce the target (left-associative
  fold over ``+ - * /``), otherwise the payload itself is rejected. Answers
  may be int, float or a numeric string with decimal comma or dot; floats are
  compared with tolerance ``MATH_TOLERANCE``.

- mc payload:
    {"question": "Which one is red?", "options": ["red", "blue"], "correct": 0}
  ``options`` is a non-empty list of non-empty strings, ``correct`` is a zero
  based option index, an option text or a list thereof (multi-answer tasks).
  Payload option texts are matched case-insensitively, trimmed and
  accent-stripped; answer indices out of range or malformed answers raise
  ``ValueError``, but an unknown option text simply counts as wrong. The
  normalized result field holds the referenced indices.

- vocab payload:
    {"question": "Wie sagt du apple?", "word": "Äpfel", "answers": ["Äpfel"]}
  ``word`` is the term (key fixed by AP02's ``validate_task``), ``answers`` a
  non-empty list of accepted spellings. Answers must be strings; both sides
  are normalized case- and accent-insensitive with surrounding whitespace
  trimmed. The result echoes the normalized answer plus feedback.

Common entry point: ``check(kind, payload, answer) -> CheckResult`` dispatches
on the ``TaskKind`` discriminator (raw strings accepted). Unknown kinds,
malformed answers and invalid payloads raise ``ValueError`` in the AP02
validation style (precise message, ``payload['key']`` labels).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .task_kinds import TaskKind, task_kind_of
from .validation import validate_text

if TYPE_CHECKING:
    from typing import Any

MATH_TOLERANCE = 1e-6
MATH_OPERATORS = ("+", "-", "*", "/")


@dataclass(frozen=True)
class CheckResult:
    """Grading outcome: verdict plus echo fields for results and UI layers."""

    correct: bool
    normalized: Any = None
    feedback: str = ""


def _normalize_text(value: str) -> str:
    """Trim, casefold and strip accents from a free-text value."""
    folded = unicodedata.normalize("NFKD", value.strip().casefold())
    return "".join(char for char in folded if not unicodedata.combining(char))


def normalize_answer_text(value: str) -> str:
    """Return a text the way every text checker compares it (trim, casefold, no accents)."""
    return _normalize_text(value)


def _number(value: object, label: str) -> float:
    """Return ``value`` as a float, rejecting booleans and other types."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        msg = f"{label}: expected a number, got {type(value).__name__}"
        raise ValueError(msg)
    return float(value)


def _finite(value: float, label: str) -> float:
    """
    Return ``value`` when it is a real number.

    ``nan`` and ``inf`` pass ``float()`` but are no numbers a child can mean --
    comparing them with a tolerance would even report them as *correct* for
    every target. They are refused (AP37).
    """
    if value != value or value in (float("inf"), float("-inf")):
        msg = f"{label}: expected a finite number, got {value!r}"
        raise ValueError(msg)
    return value


def _numeric_text(text: str) -> float | None:
    """
    Return the number a written answer stands for, or ``None``.

    A child writes in German: a **decimal comma** ("2,5"), a **thousand
    separator** as a point ("1.234,56", "1.000") and sometimes a **unit**, with
    or without a space ("12 kg", "12kg"). All of those are read here, so the
    answer is graded instead of crashing the service with a raw ``ValueError``.
    A point followed by groups of exactly three digits and no comma is a
    thousand separator ("1.000" is 1000); "0.125" and "2.5" stay decimals.
    """
    match = _NUMBER_WITH_UNIT.match(text)
    if match is None:
        return None
    cleaned = match.group(1)
    if "," in cleaned:
        # German thousands: 1.234,56 -> 1234.56.
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif _THOUSANDS.match(cleaned):
        cleaned = cleaned.replace(".", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


#: A number, then optionally a unit that does not start with a digit ("12kg").
_NUMBER_WITH_UNIT = re.compile(r"^\s*([+-]?[\d.,]*\d)\s*(?:[^\d\s.,][^\d]*)?$")
#: Points as thousand separators only: "1.000", "12.345.678", never "0.125".
_THOUSANDS = re.compile(r"^[+-]?[1-9]\d{0,2}(?:\.\d{3})+$")


def check_math(payload: dict[str, Any], answer: object) -> CheckResult:
    """
    Grade a numeric answer against the target of a math payload.

    Float comparisons use ``MATH_TOLERANCE``; numeric strings with decimal
    comma or dot are accepted and echoed as feedback. When the payload
    carries ``operands``/``operator``, they must reproduce the target.
    """
    given = _math_answer(answer)
    target = _math_target(payload)
    if "operands" in payload or "operator" in payload:
        operands = _operand_tuple(payload.get("operands"))
        operator = _math_operator(payload.get("operator"))
        computed = _fold(operator, operands)
        if abs(computed - target) > MATH_TOLERANCE:
            msg = (
                f"payload: operands {operands!r} with operator {operator!r} "
                f"compute {computed!r}, not the target {target!r}"
            )
            raise ValueError(msg)
    correct = abs(given - target) <= MATH_TOLERANCE
    feedback = f"interpreted as {given:g}" if isinstance(answer, str) else ""
    return CheckResult(correct=correct, normalized=given, feedback=feedback)


def _math_answer(answer: object) -> float:
    """
    Coerce a child answer to a float, accepting numeric strings.

    A written answer may carry a **decimal comma** ("2,5"), a **thousand
    separator** ("1.234,56") or a **unit** ("12 kg") -- all of them are read
    (AP37). An answer that is no number at all is a **wrong answer**, not an
    error: the child gets "falsch" instead of a crashed service.
    """
    if isinstance(answer, str):
        number = _numeric_text(answer)
        if number is None:
            msg = f"answer: expected a number, got {answer!r}"
            raise ValueError(msg)
        return _finite(number, "answer")
    return _finite(_number(answer, "answer"), "answer")


def _math_target(payload: dict[str, Any]) -> float:
    """Read the expected result of a math payload (``target`` or ``expected``)."""
    if "target" in payload:
        return _number(payload["target"], "payload['target']")
    if "expected" in payload:
        return _number(payload["expected"], "payload['expected']")
    msg = "payload['target']: math payloads need a numeric target (alias: expected)"
    raise ValueError(msg)


def _operand_tuple(value: object) -> tuple[float, ...]:
    """Read payload operands: at least two numbers."""
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        msg = "payload['operands']: expected a list of at least two numbers"
        raise ValueError(msg)
    return tuple(_number(item, f"payload['operands'][{index}]")
                 for index, item in enumerate(value))


def _math_operator(value: object) -> str:
    """Read the operator of a math payload."""
    if not isinstance(value, str) or value not in MATH_OPERATORS:
        msg = f"payload['operator']: expected one of {MATH_OPERATORS}, got {value!r}"
        raise ValueError(msg)
    return value


def _fold(operator: str, operands: tuple[float, ...]) -> float:
    """Apply the operator left-associatively across the operands."""
    result = operands[0]
    for operand in operands[1:]:
        if operator == "+":
            result += operand
        elif operator == "-":
            result -= operand
        elif operator == "*":
            result *= operand
        else:
            if operand == 0:
                msg = "payload['operands']: the operator '/' must not divide by zero"
                raise ValueError(msg)
            result /= operand
    return result


def check_mc(payload: dict[str, Any], answer: object) -> CheckResult:
    """
    Grade an answer for a multiple choice payload (see module docstring).

    Indices are zero based option positions, option texts are matched after
    normalization; multi-answer tasks compare sets of indices exactly.
    """
    options = _mc_options(payload)
    options_norm = tuple(_normalize_text(option) for option in options)
    correct_indices = _mc_correct(payload, options_norm)
    indices, unmatched = _mc_answer(answer, options_norm)
    correct = not unmatched and indices == correct_indices
    if unmatched:
        normalized: Any = tuple(sorted(unmatched))
        feedback = "did not match any option: " + ", ".join(sorted(set(unmatched)))
    else:
        normalized = tuple(sorted(indices))
        feedback = ""
    return CheckResult(correct=correct, normalized=normalized, feedback=feedback)


def _mc_options(payload: dict[str, Any]) -> tuple[str, ...]:
    """
    Read the option list of a multiple choice payload.

    Two options that are equal **after the normalization** ("Apple" and
    "apple") would make the task ambiguous: the answer would always resolve to
    the first of them, so picking the second would be graded wrong (AP37).
    Such a task is refused here, before the child ever sees it.
    """
    options = payload.get("options")
    if not isinstance(options, (list, tuple)) or not options:
        msg = "payload['options']: multiple choice payloads need a non-empty option list"
        raise ValueError(msg)
    texts = tuple(
        validate_text(option, f"payload['options'][{index}]")
        for index, option in enumerate(options)
    )
    normalized = [_normalize_text(text) for text in texts]
    duplicates = sorted({text for text in normalized if normalized.count(text) > 1})
    if duplicates:
        msg = (
            f"payload['options']: the options {duplicates!r} differ only in "
            "spelling -- the task would be ambiguous"
        )
        raise ValueError(msg)
    return texts


def _mc_index_int(value: object, count: int, label: str) -> int:
    """Read a zero based option index within range."""
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{label}: expected an option index or option text, got {type(value).__name__}"
        raise ValueError(msg)
    if not 0 <= value < count:
        msg = f"{label}: index {value} is out of range for {count} options"
        raise ValueError(msg)
    return value


def _mc_option_index(text: str, options_norm: tuple[str, ...]) -> int | None:
    """Return the first option index matching the normalized text, else None."""
    normalized = _normalize_text(text)
    for index, option in enumerate(options_norm):
        if option == normalized:
            return index
    return None


def _mc_correct(payload: dict[str, Any], options_norm: tuple[str, ...]) -> frozenset[int]:
    """Read ``payload['correct']`` as a set of option indices."""
    raw = payload.get("correct")
    items = list(raw) if isinstance(raw, (list, tuple)) else [raw]
    if not items:
        msg = "payload['correct']: at least one correct option is required"
        raise ValueError(msg)
    indices: set[int] = set()
    for item in items:
        if isinstance(item, str):
            index = _mc_option_index(item, options_norm)
            if index is None:
                msg = f"payload['correct']: option text {item!r} is not part of the options"
                raise ValueError(msg)
        else:
            index = _mc_index_int(item, len(options_norm), "payload['correct']")
        if index in indices:
            msg = "payload['correct']: correct options must be unique"
            raise ValueError(msg)
        indices.add(index)
    return frozenset(indices)


def _mc_answer(
    answer: object,
    options_norm: tuple[str, ...],
) -> tuple[frozenset[int], tuple[str, ...]]:
    """Normalize an mc answer to referenced option indices plus unmatched texts."""
    if isinstance(answer, (list, tuple)):
        items = list(answer)
    else:
        items = [answer]
    if not items:
        msg = "answer: an empty answer list is invalid"
        raise ValueError(msg)
    indices: set[int] = set()
    unmatched: list[str] = []
    for item in items:
        if isinstance(item, str):
            index = _mc_option_index(item, options_norm)
            if index is None:
                unmatched.append(_normalize_text(item))
            else:
                indices.add(index)
        else:
            indices.add(_mc_index_int(item, len(options_norm), "answer"))
    return frozenset(indices), tuple(unmatched)


def check_vocab(payload: dict[str, Any], answer: object) -> CheckResult:
    """
    Grade a free-text answer for a vocabulary payload (see module docstring).

    The answer must be a string; the result echoes the normalized answer as
    ``normalized`` and as feedback so the UI can explain the normalization.
    """
    accepted = _vocab_payload(payload)
    if isinstance(answer, bool) or not isinstance(answer, str):
        msg = "answer: expected a string"
        raise ValueError(msg)
    normalized_answer = _normalize_text(answer)
    correct = normalized_answer in accepted
    feedback = "" if correct else (
        f"normalized answer: {normalized_answer!r}; accents and upper/lower case are ignored"
    )
    return CheckResult(correct=correct, normalized=normalized_answer, feedback=feedback)


def _vocab_payload(payload: dict[str, Any]) -> frozenset[str]:
    """Validate the ``word`` and ``answers`` of a vocab payload."""
    validate_text(payload.get("word"), "payload['word']")
    answers = payload.get("answers")
    if not isinstance(answers, (list, tuple)) or not answers:
        msg = "payload['answers']: vocabulary payloads need a non-empty list of accepted answers"
        raise ValueError(msg)
    return frozenset(
        _normalize_text(validate_text(item, f"payload['answers'][{index}]"))
        for index, item in enumerate(answers)
    )


def check(kind: str, payload: dict[str, Any], answer: object) -> CheckResult:
    """
    Grade ``answer`` for the payload of the given task kind.

    ``kind`` accepts the ``TaskKind`` discriminator or its raw string value;
    unknown kinds raise ``ValueError`` via ``task_kind_of``.
    """
    task_kind = task_kind_of(kind)
    if task_kind is TaskKind.MATH:
        return check_math(payload, answer)
    if task_kind is TaskKind.MC:
        return check_mc(payload, answer)
    return check_vocab(payload, answer)


__all__ = [
    "MATH_TOLERANCE",
    "CheckResult",
    "check",
    "check_math",
    "check_mc",
    "check_vocab",
    "normalize_answer_text",
]

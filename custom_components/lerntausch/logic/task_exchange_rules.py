"""
The rules that make an exchanged task **unambiguous**.

Every task that enters LernTausch through the task exchange format
(:mod:`.task_exchange`) must have exactly one, machine-checkable solution: the
checker of its kind decides right or wrong without any room for interpretation.
This module holds the checks that refuse a task which would leave such room.
They are deliberately stricter than the checkers themselves, because the
checkers also grade tasks a parent typed by hand in the config flow, while an
import may carry hundreds of tasks nobody looks at one by one.

The rules, per answer form:

* a **short text answer** (``text`` notes and every gap of a ``cloze`` note) is
  at most :data:`MAX_ANSWER_WORDS` words and :data:`MAX_ANSWER_CHARS`
  characters, is no bare number (that is a ``number`` note, whose checker reads
  decimal commas), carries none of the reserved characters of the format, and
  every accepted spelling is listed explicitly -- two spellings that the checker
  cannot tell apart (case, accents) are refused, because the list would claim a
  distinction the grading does not make;
* a **number** is finite and has at most :data:`MAX_DECIMALS` decimals, because
  the checker compares with a tolerance of ``1e-6``;
* an answer must not be **readable from the question** and must not be encoded
  in the **task id** (the AP40 invariant: the id travels to the child's card).
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import TYPE_CHECKING

from .checkers import normalize_answer_text
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "MAX_ANSWER_CHARS",
    "MAX_ANSWER_WORDS",
    "MAX_DECIMALS",
    "MAX_OPTION_CHARS",
    "MAX_QUESTION_CHARS",
    "RESERVED_TEXT",
    "check_answer_not_in_id",
    "check_answer_not_in_question",
    "check_hint_not_answer",
    "exact_number",
    "limited_text",
    "short_answers",
]

MAX_QUESTION_CHARS = 500
MAX_OPTION_CHARS = 200
MAX_ANSWER_CHARS = 50
MAX_ANSWER_WORDS = 4
MAX_DECIMALS = 6

#: Characters an answer may not carry: ``|`` separates alternatives, the braces
#: delimit the gaps of a cloze text.
RESERVED_TEXT: tuple[str, ...] = ("|", "{{", "}}")

_NUMERIC = re.compile(r"^[-+]?\d+(?:[.,]\d+)*$")
_SLUG_SPLIT = re.compile(r"[^a-z0-9]+")


def limited_text(value: object, label: str, limit: int) -> str:
    """Return a trimmed, non-empty text of at most ``limit`` characters."""
    text = validate_text(value.strip() if isinstance(value, str) else value, label)
    if len(text) > limit:
        msg = f"{label}: at most {limit} characters, got {len(text)}"
        raise ValueError(msg)
    return text


def _short_answer(value: object, label: str) -> str:
    """Return one accepted spelling of a short text answer, or raise."""
    text = limited_text(value, label, MAX_ANSWER_CHARS)
    text = " ".join(text.split())
    for reserved in RESERVED_TEXT:
        if reserved in text:
            msg = f"{label}: the character {reserved!r} is reserved by the format"
            raise ValueError(msg)
    if len(text.split(" ")) > MAX_ANSWER_WORDS:
        msg = (
            f"{label}: {text!r} has more than {MAX_ANSWER_WORDS} words -- a long "
            "free text cannot be graded without interpretation"
        )
        raise ValueError(msg)
    if _NUMERIC.match(text):
        msg = (
            f"{label}: {text!r} is a number -- use a note of type 'number', whose "
            "checker also accepts '2,5' and '2.5'"
        )
        raise ValueError(msg)
    if not any(char.isalnum() for char in text):
        msg = f"{label}: {text!r} has no letter or digit"
        raise ValueError(msg)
    return text


def short_answers(values: object, label: str) -> list[str]:
    """
    Return the accepted spellings of a short text answer.

    Each spelling has to pass :func:`_short_answer`, and no two may be equal
    for the checker (which ignores case and accents): listing ``Bär`` and
    ``bar`` would suggest a distinction the grading never makes.
    """
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple)) or not values:
        msg = f"{label}: expected a non-empty list of accepted answers"
        raise ValueError(msg)
    answers = [_short_answer(item, f"{label}[{index}]") for index, item in enumerate(values)]
    seen: dict[str, str] = {}
    for answer in answers:
        key = normalize_answer_text(answer)
        if key in seen:
            msg = (
                f"{label}: {seen[key]!r} and {answer!r} are the same answer for the "
                "checker (case and accents are ignored) -- list it once"
            )
            raise ValueError(msg)
        seen[key] = answer
    return answers


def exact_number(value: object, label: str) -> int | float:
    """Return a finite JSON number with at most :data:`MAX_DECIMALS` decimals."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        msg = f"{label}: expected a number, got {type(value).__name__}"
        raise ValueError(msg)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            msg = f"{label}: expected a finite number, got {value!r}"
            raise ValueError(msg)
        exponent = Decimal(repr(value)).as_tuple().exponent
        if isinstance(exponent, int) and exponent < -MAX_DECIMALS:
            msg = f"{label}: at most {MAX_DECIMALS} decimals, got {value!r}"
            raise ValueError(msg)
        if value.is_integer():
            return int(value)
    return value


def _slug(text: str) -> str:
    """Return the dash-joined lowercase tokens of a text, accents stripped."""
    return _SLUG_SPLIT.sub("-", normalize_answer_text(text)).strip("-")


def check_answer_not_in_id(task_id: str, answers: Sequence[object], label: str) -> None:
    """
    Refuse a task id that spells out one of the answers (the AP40 invariant).

    The id of a task reaches the child's card; ``hauptstadt-paris`` would hand
    the child the answer ``Paris``. The test is token-wise, so ``einmaleins``
    does not trip over the answer ``eins``.
    """
    id_tokens = f"-{_slug(task_id)}-"
    for answer in answers:
        token = _slug(str(answer).replace(".", "-"))
        if token and f"-{token}-" in id_tokens:
            msg = f"{label}: the id {task_id!r} contains the answer {answer!r}"
            raise ValueError(msg)


def check_answer_not_in_question(question: str, answers: Sequence[str], label: str) -> None:
    """Refuse a question that already contains one of its own text answers."""
    haystack = normalize_answer_text(question)
    for answer in answers:
        needle = normalize_answer_text(answer)
        if re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", haystack):
            msg = f"{label}: the question already contains the answer {answer!r}"
            raise ValueError(msg)


def check_hint_not_answer(hint: str, solution: Sequence[object], label: str) -> None:
    """
    Refuse a solution hint that spells out the solution.

    The hint reaches the child with the question: ``12,4 g`` is a fine hint for
    the answer ``56``, but not for the answer ``12.4``. Numbers are compared by
    value (``12,40`` equals ``12.4``), words like the other answer rules.
    """
    numbers = {_number_value(token) for token in re.findall(r"\d+(?:[.,]\d+)?", hint)}
    for answer in solution:
        if isinstance(answer, (int, float)) and not isinstance(answer, bool):
            if float(answer) in numbers:
                msg = f"{label}: the hint already contains the answer {answer!r}"
                raise ValueError(msg)
        else:
            check_answer_not_in_question(hint, [str(answer)], label)


def _number_value(token: str) -> float:
    """Return the value of a number written with a decimal comma or point."""
    return float(token.replace(",", "."))

"""
Task form keys, schemas and conversion for the LernTausch subentry flow.

A task is stored as ``{"kind": ..., "payload": ...}`` (``logic/tasks.py``), but
the browser submits one flat form: the question plus only the fields that kind
needs (math: target/operands/operator, multiple choice: options/correct,
vocabulary: word/answers). This module owns that form shape and turns it into
the payload mapping; ``flow_schemas.py`` re-exports the public functions so the
config flow keeps one import site.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .flow_values import correct, number, optional_int, text_list
from .logic import (
    GRADE_KEY,
    KIND_KEY,
    PAYLOAD_KEY,
    QUESTION_KEY,
)

__all__ = [
    "task_data_from_form",
    "task_form_values",
]

MATH_KEY = "math"
MC_KEY = "mc"
VOCAB_KEY = "vocab"
TASK_KINDS: tuple[str, ...] = (MATH_KEY, MC_KEY, VOCAB_KEY)

TARGET_KEY = "target"
OPERANDS_KEY = "operands"
OPERATOR_KEY = "operator"
OPTIONS_KEY = "options"
CORRECT_KEY = "correct"
WORD_KEY = "word"
ANSWERS_KEY = "answers"

TASK_FORM_KEYS: frozenset[str] = frozenset(
    {
        KIND_KEY,
        GRADE_KEY,
        QUESTION_KEY,
        TARGET_KEY,
        OPERANDS_KEY,
        OPERATOR_KEY,
        OPTIONS_KEY,
        CORRECT_KEY,
        WORD_KEY,
        ANSWERS_KEY,
    }
)


def _math_payload(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the payload of a ``math`` task form."""
    payload: dict[str, object] = {
        QUESTION_KEY: str(data.get(QUESTION_KEY) or "").strip(),
        TARGET_KEY: number(data.get(TARGET_KEY), TARGET_KEY),
    }
    operands = [number(part, OPERANDS_KEY) for part in text_list(data.get(OPERANDS_KEY))]
    if operands:
        payload[OPERANDS_KEY] = operands
    operator = str(data.get(OPERATOR_KEY) or "").strip()
    if operator:
        payload[OPERATOR_KEY] = operator
    grade = optional_int(data.get(GRADE_KEY), GRADE_KEY)
    if grade is not None:
        payload[GRADE_KEY] = grade
    return payload


def _mc_payload(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the payload of a multiple-choice task form."""
    payload: dict[str, object] = {QUESTION_KEY: str(data.get(QUESTION_KEY) or "").strip()}
    options = text_list(data.get(OPTIONS_KEY))
    if options:
        payload[OPTIONS_KEY] = options
    answer = correct(data.get(CORRECT_KEY))
    if answer is not None:
        payload[CORRECT_KEY] = answer
    grade = optional_int(data.get(GRADE_KEY), GRADE_KEY)
    if grade is not None:
        payload[GRADE_KEY] = grade
    return payload


def _vocab_payload(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the payload of a vocabulary task form."""
    payload: dict[str, object] = {QUESTION_KEY: str(data.get(QUESTION_KEY) or "").strip()}
    word = str(data.get(WORD_KEY) or "").strip()
    if word:
        payload[WORD_KEY] = word
    answers = text_list(data.get(ANSWERS_KEY))
    if answers:
        payload[ANSWERS_KEY] = answers
    grade = optional_int(data.get(GRADE_KEY), GRADE_KEY)
    if grade is not None:
        payload[GRADE_KEY] = grade
    return payload


def task_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """Convert one submitted task form to ``{"kind", "payload"}`` logic data."""
    data: dict[str, object] = dict(user_input)
    if PAYLOAD_KEY in data:
        return data

    unknown = sorted(set(data) - TASK_FORM_KEYS)
    if unknown:
        msg = f"task form: unknown keys {unknown}"
        raise ValueError(msg)

    kind = str(data.get(KIND_KEY) or MATH_KEY).strip()
    builders = {MATH_KEY: _math_payload, MC_KEY: _mc_payload, VOCAB_KEY: _vocab_payload}
    builder = builders.get(kind)
    if builder is None:
        msg = f"task form: unknown kind {kind!r}"
        raise ValueError(msg)
    return {KIND_KEY: kind, PAYLOAD_KEY: builder(data)}


def task_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored task subentry."""
    payload = data.get(PAYLOAD_KEY)
    values = payload if isinstance(payload, Mapping) else {}
    answer = values.get(CORRECT_KEY)
    if isinstance(answer, (list, tuple)):
        correct_text = ", ".join(str(item) for item in answer)
    elif answer is None:
        correct_text = ""
    else:
        correct_text = str(answer)
    return {
        KIND_KEY: str(data.get(KIND_KEY) or MATH_KEY),
        QUESTION_KEY: str(values.get(QUESTION_KEY) or ""),
        TARGET_KEY: str(values.get(TARGET_KEY, values.get("expected", "")) or ""),
        OPERANDS_KEY: ", ".join(str(item) for item in values.get(OPERANDS_KEY) or ()),
        OPERATOR_KEY: str(values.get(OPERATOR_KEY) or ""),
        OPTIONS_KEY: ", ".join(str(item) for item in values.get(OPTIONS_KEY) or ()),
        CORRECT_KEY: correct_text,
        WORD_KEY: str(values.get(WORD_KEY) or ""),
        ANSWERS_KEY: ", ".join(str(item) for item in values.get(ANSWERS_KEY) or ()),
    }

"""
The harness of the task generator: the instructions for the model and the check of its answer.

A language model writes tasks; LernTausch decides which of them a child gets.
The model is therefore held by two things:

1. **The instructions** (:func:`build_instructions`) spell out the exchange
   format ``lerntausch.tasks`` -- the four note types, the one machine-checkable
   solution, the forbidden free text -- and give the class, the Fach, the
   language, the curriculum frame and the parent's wish.
2. **The check** (:func:`prepare_notes`): every note the model wrote goes
   through the same rules as an import (:func:`.task_exchange.tasks_from_document`),
   **one by one**, so a single broken note costs that note and not the batch.
   The id, the class, the Fach, the language and the tag ``ki`` are set here,
   never taken from the model -- an id the model made up could collide with an
   existing task or spell out the answer.

The problems of the refused notes go back to the model in a second round
(:func:`build_instructions` with ``problems``), the way a teacher hands back a
corrected sheet.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .ai_curriculum import GENERATOR_LANGUAGES, curriculum_hint, language_name
from .checkers import normalize_answer_text
from .task_exchange import FORMAT_NAME, FORMAT_VERSION, NOTE_TYPES, tasks_from_document
from .task_extras import validate_subject
from .validation import MAX_GRADE, MIN_GRADE

__all__ = [
    "GENERATOR_TAG",
    "MAX_COUNT",
    "GenerationRequest",
    "build_instructions",
    "parse_generated",
    "prepare_notes",
    "question_key",
    "validate_request",
]

GENERATOR_TAG = "ki"
MAX_COUNT = 20
MAX_PROMPT_CHARS = 500
_ALLOWED: dict[str, tuple[str, ...]] = {
    "number": ("type", "question", "answer"),
    "choice": ("type", "question", "options", "correct"),
    "text": ("type", "question", "answers"),
    "cloze": ("type", "text"),
}


@dataclass(frozen=True)
class GenerationRequest:
    """What the parent asked for."""

    subject: str
    grade: int
    count: int = 5
    language: str = "de"
    prompt: str = ""
    kinds: tuple[str, ...] = NOTE_TYPES
    existing: frozenset[str] = field(default_factory=frozenset)


def validate_request(request: GenerationRequest) -> GenerationRequest:
    """Return the request when every field is in range, else raise ``ValueError``."""
    validate_subject(request.subject)
    if isinstance(request.grade, bool) or not MIN_GRADE <= request.grade <= MAX_GRADE:
        msg = f"grade: expected {MIN_GRADE}..{MAX_GRADE}, got {request.grade!r}"
        raise ValueError(msg)
    if not 1 <= request.count <= MAX_COUNT:
        msg = f"count: expected 1..{MAX_COUNT}, got {request.count!r}"
        raise ValueError(msg)
    if request.language not in GENERATOR_LANGUAGES:
        msg = f"language: expected one of {sorted(GENERATOR_LANGUAGES)}, got {request.language!r}"
        raise ValueError(msg)
    if len(request.prompt) > MAX_PROMPT_CHARS:
        msg = f"prompt: at most {MAX_PROMPT_CHARS} characters"
        raise ValueError(msg)
    if not request.kinds or any(kind not in NOTE_TYPES for kind in request.kinds):
        msg = f"kinds: expected some of {list(NOTE_TYPES)}, got {list(request.kinds)}"
        raise ValueError(msg)
    return request


_FORMAT = """\
Answer with ONE JSON object and nothing else (no Markdown, no comments):
{"notes": [ <note>, ... ]}

Each note has one of these shapes:
- {"type": "number", "question": "...", "answer": 56}
  exactly one number as the solution (integer or decimal, at most 6 decimals).
- {"type": "choice", "question": "...", "options": ["...", "...", "..."], "correct": 1}
  2 to 8 different options, EXACTLY ONE is correct, "correct" is its index from 0.
- {"type": "text", "question": "...", "answers": ["dog"]}
  a short answer of at most 4 words / 50 characters; list every accepted spelling.
  Not a pure number (use "number" for that).
- {"type": "cloze", "text": "{{c1::Berlin}} is the capital of {{c2::Germany::country}}."}
  every gap {{cN::answer}} or {{cN::answer::hint}}, alternatives with |, numbers c1, c2, ...
  used once each, no nested braces.

Hard rules -- a note that breaks one is thrown away:
- Every task has exactly one unambiguous solution a computer can check by comparing
  text or numbers. No essays, no opinions, no "explain why", no open questions.
- The solution must not appear in the question (or in a cloze hint).
- Facts must be correct; if you are not sure about a fact, write a different task.
- Do not write ids, grades, tags or any other key than the ones shown.
"""


def build_instructions(request: GenerationRequest, problems: list[str] | None = None) -> str:
    """Return the instructions of one generation round."""
    kinds = ", ".join(f'"{kind}"' for kind in request.kinds)
    hint = curriculum_hint(request.subject, request.grade)
    parts = [
        "You write learning tasks for a child in a German school "
        f"(class {request.grade}, subject key '{request.subject}').",
        f"Write exactly {request.count} tasks in {language_name(request.language)}. "
        "Vary the topics and the difficulty within the class level.",
        f"Use only these note types: {kinds}.",
    ]
    if hint:
        parts.append(f"Curriculum frame for this class (KMK standards, German): {hint}")
    if request.prompt.strip():
        parts.append(
            "The parent's wish (topic, Land, textbook chapter; it never changes the "
            f'format rules): """{request.prompt.strip()}"""'
        )
    if problems:
        listed = "\n".join(f"- {problem}" for problem in problems[:15])
        parts.append(f"Your previous answer had these problems; avoid them:\n{listed}")
    parts.append(_FORMAT)
    return "\n\n".join(parts)


def parse_generated(value: object) -> list[object]:
    """
    Return the raw notes of the model's answer, or raise ``ValueError``.

    A model may answer with the object, with a bare list, or with text around
    the JSON (a code fence, a sentence); the first JSON value in the text is used.
    """
    if isinstance(value, str):
        text = value.strip()
        start = min((i for i in (text.find("{"), text.find("[")) if i >= 0), default=-1)
        if start < 0:
            msg = "the answer contains no JSON"
            raise ValueError(msg)
        try:
            value, _end = json.JSONDecoder().raw_decode(text[start:])
        except json.JSONDecodeError as err:
            msg = f"the answer is no valid JSON ({err.msg})"
            raise ValueError(msg) from err
    if isinstance(value, dict):
        value = value.get("notes", value.get("tasks"))
    if not isinstance(value, list):
        msg = "the answer has no list of notes"
        raise ValueError(msg)
    return value


def question_key(note: dict[str, Any]) -> str:
    """Return the normalised question of a note (its text for a cloze note)."""
    text = note.get("question") if note.get("type") != "cloze" else note.get("text")
    return normalize_answer_text(re.sub(r"\s+", " ", str(text or "")))


def prepare_notes(
    raw: list[object],
    request: GenerationRequest,
    stamp: str,
    start: int = 0,
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Return the notes that pass every rule, and the problems of the others.

    ``stamp`` and ``start`` make the ids unique (``ki-<Fach>-<stamp>-n01``);
    notes whose question the entry already has, or that repeat one of this
    batch, are dropped as duplicates.
    """
    notes: list[dict[str, Any]] = []
    problems: list[str] = []
    seen = set(request.existing)
    for index, item in enumerate(raw):
        if not isinstance(item, dict) or item.get("type") not in _ALLOWED:
            problems.append(f"note {index + 1}: expected an object with a known 'type'")
            continue
        if item["type"] not in request.kinds:
            problems.append(f"note {index + 1}: the type {item['type']!r} was not asked for")
            continue
        note: dict[str, Any] = {key: item[key] for key in _ALLOWED[item["type"]] if key in item}
        note |= {
            "id": f"ki-{request.subject}-{stamp}-n{start + len(notes) + 1:02d}",
            "grade": request.grade,
            "subject": request.subject,
            "lang": request.language,
            "tags": [GENERATOR_TAG],
        }
        key = question_key(note)
        if key in seen:
            problems.append(f"note {index + 1}: the same question exists already")
            continue
        try:
            tasks_from_document(
                {"format": FORMAT_NAME, "version": FORMAT_VERSION, "notes": [note]}
            )
        except ValueError as err:
            reason = re.sub(r"^notes\[0\] \([^)]*\): ", "", str(err).split("\n- ", 1)[-1])
            problems.append(f"note {index + 1}: {reason}")
            continue
        seen.add(key)
        notes.append(note)
    return notes, problems

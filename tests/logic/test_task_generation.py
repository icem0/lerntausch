"""
The harness of the task generator: the instructions and the check of the model's answer.

The model's notes go through the import rules one by one; ids, class, Fach,
language and the tag ``ki`` are set by LernTausch, never by the model.
"""

from __future__ import annotations

import json

import pytest

from custom_components.lerntausch.logic.task_exchange import tasks_from_document
from custom_components.lerntausch.logic.task_generation import (
    GenerationRequest,
    build_instructions,
    parse_generated,
    prepare_notes,
    question_key,
    validate_request,
)

REQUEST = GenerationRequest(subject="math", grade=3, count=3, language="de", prompt="Einmaleins")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def test_the_instructions_carry_the_frame_and_the_rules() -> None:
    """Class, count, language, curriculum frame, wish and format rules are all in it."""
    text = build_instructions(REQUEST)
    for fragment in ("class 3", "exactly 3 tasks", "German", "Einmaleins",
                     "Curriculum frame", "exactly one unambiguous solution", '"notes"'):
        expect(fragment in text, f"{fragment!r} in the instructions")
    again = build_instructions(REQUEST, ["note 2: answers: too long"])
    expect("note 2: answers: too long" in again, "the problems go back to the model")


@pytest.mark.parametrize(
    "answer",
    [
        {"notes": [{"type": "number", "question": "6 · 7 = ?", "answer": 42}]},
        [{"type": "number", "question": "6 · 7 = ?", "answer": 42}],
        'Here you go:\n```json\n{"notes": [{"type": "number", "question": "6 · 7 = ?",'
        ' "answer": 42}]}\n```',
    ],
)
def test_the_answer_is_read_in_every_usual_shape(answer: object) -> None:
    """Object, bare list or JSON inside text and a code fence."""
    expect(len(parse_generated(answer)) == 1, "one note")


@pytest.mark.parametrize("answer", ["Ich kann das nicht.", "{kaputt", {"foo": 1}, None])
def test_an_answer_without_notes_is_refused(answer: object) -> None:
    """No JSON, broken JSON or no list of notes."""
    with pytest.raises(ValueError, match="answer"):
        parse_generated(answer)


def test_the_notes_are_checked_one_by_one() -> None:
    """Good notes stay, broken ones are listed, duplicates and unasked types go."""
    raw: list[object] = [
        {"type": "number", "question": "6 · 7 = ?", "answer": 42, "id": "the-model-id"},
        {"type": "text", "question": "Erkläre, warum Brüche wichtig sind.",
         "answers": ["weil man sie im Alltag oft braucht und damit rechnet"]},
        {"type": "choice", "question": "Was ist 3 · 3?", "options": ["6", "9", "9"], "correct": 1},
        {"type": "number", "question": "6 · 7 = ?", "answer": 42},
        {"type": "cloze", "text": "{{c1::4}} · 2 = 8"},
        "keine Notiz",
    ]
    request = GenerationRequest(
        subject="math", grade=3, count=5, kinds=("number", "choice", "text"),
        existing=frozenset({question_key({"question": "1 + 1 = ?"})}),
    )
    notes, problems = prepare_notes(raw, request, "261214120000")
    expect(len(notes) == 1, f"one good note: {notes}")
    note = notes[0]
    expect(note["id"] == "ki-math-261214120000-n01", f"the id is ours: {note['id']}")
    expect(note["grade"] == 3 and note["subject"] == "math" and note["lang"] == "de", f"{note}")
    expect(note["tags"] == ["ki"], "tagged")
    expect(problems[0].startswith("note 2: answers[0]"), f"no id in the problem: {problems[0]}")
    expect(len(problems) == 5, f"five problems: {problems}")
    joined = json.dumps(problems)
    fragments = ("at most 50 characters", "differ only in spelling", "same question",
                 "not asked for", "known 'type'")
    for fragment in fragments:
        expect(fragment in joined, f"{fragment!r} in {joined}")
    document = {"format": "lerntausch.tasks", "version": 1, "notes": notes}
    expect(len(tasks_from_document(document)) == 1, "the kept note imports")


def test_a_known_question_is_a_duplicate() -> None:
    """A question the entry already has is not offered again."""
    request = GenerationRequest(subject="math", grade=3,
                                existing=frozenset({question_key({"question": "6  ·  7 = ?"})}))
    notes, problems = prepare_notes(
        [{"type": "number", "question": "6 · 7 = ?", "answer": 42}], request, "1"
    )
    expect(not notes and "same question" in problems[0], f"{problems}")


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"subject": "Mathe"}, "subject"),
        ({"grade": 13}, "grade"),
        ({"count": 0}, "count"),
        ({"count": 21}, "count"),
        ({"language": "xx"}, "language"),
        ({"prompt": "x" * 501}, "prompt"),
        ({"kinds": ("essay",)}, "kinds"),
    ],
)
def test_a_request_out_of_range_is_refused(changes: dict[str, object], fragment: str) -> None:
    """Every field of the request is checked before the model is asked."""
    request = GenerationRequest(**{**REQUEST.__dict__, **changes})
    with pytest.raises(ValueError, match=fragment):
        validate_request(request)

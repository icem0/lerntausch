"""
Tests for the task exchange format ``lerntausch.tasks`` (**AP81**).

What they pin: the four note types map onto the three task kinds, a cloze note
yields one task per gap (Anki's cards), the table form reads Anki-style file
headers, export and import round-trip, and -- the hard requirement -- every
task whose solution would leave room for interpretation is refused, with all
problems of a document reported at once.
"""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.lerntausch.logic import Task, check
from custom_components.lerntausch.logic.task_exchange import (
    TaskDocumentError,
    document_from_tasks,
    tasks_from_document,
)
from custom_components.lerntausch.logic.task_exchange_csv import (
    document_from_table,
    document_to_table,
    task_document_from_text,
)
from custom_components.lerntausch.logic.task_kinds import TaskKind

NOTES: list[dict[str, Any]] = [
    {"id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56, "grade": 3},
    {"id": "bruch-viertel", "type": "number", "question": "1/4 als Dezimalzahl?",
     "answer": 0.25},
    {"id": "hauptstadt-fr", "type": "choice", "question": "Hauptstadt von Frankreich?",
     "options": ["Lyon", "Paris", "Marseille"], "correct": "paris", "tags": ["erdkunde"]},
    {"id": "englisch-hund", "type": "text", "question": "Englisch für 'Hund'?",
     "answers": ["dog"]},
    {"id": "staedte-de", "type": "cloze",
     "text": "{{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland::Land}}."},
]


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _document(*notes: dict[str, Any]) -> dict[str, Any]:
    """Return a version-1 document of the given notes."""
    return {"format": "lerntausch.tasks", "version": 1, "notes": list(notes)}


def _problems(*notes: dict[str, Any]) -> list[str]:
    """Return the problems a document of the given notes is refused with."""
    with pytest.raises(TaskDocumentError) as caught:
        tasks_from_document(_document(*notes))
    return caught.value.problems


def test_the_note_types_map_onto_the_task_kinds() -> None:
    """Number -> math, choice -> mc, text -> vocab, cloze -> one vocab task per gap."""
    tasks = {task.task_id: task for task in tasks_from_document(_document(*NOTES))}
    expect(tasks["rechnen-7x8"].kind is TaskKind.MATH, "number is a math task")
    expect(tasks["rechnen-7x8"].payload["target"] == 56, "with its target")
    expect(tasks["rechnen-7x8"].payload["grade"] == 3, "and its class")
    expect(tasks["hauptstadt-fr"].kind is TaskKind.MC, "choice is an mc task")
    expect(tasks["hauptstadt-fr"].payload["correct"] == 1, "the correct text became its index")
    expect(tasks["hauptstadt-fr"].payload["tags"] == ["erdkunde"], "tags travel along")
    expect(tasks["englisch-hund"].kind is TaskKind.VOCAB, "text is a vocab task")
    expect(set(tasks) >= {"staedte-de-c1", "staedte-de-c2"}, "one task per gap")


def test_a_cloze_gap_is_blanked_and_the_others_are_filled_in() -> None:
    """Like an Anki cloze card: the asked gap is hidden, the others show their answer."""
    tasks = {task.task_id: task for task in tasks_from_document(_document(NOTES[4]))}
    first = tasks["staedte-de-c1"].payload
    second = tasks["staedte-de-c2"].payload
    expect(first["question"] == "[…] ist die Hauptstadt von Deutschland.", "c1 is blanked")
    expect(second["question"] == "Berlin ist die Hauptstadt von [… (Land)].", "hint shown")
    expect(first["answers"] == ["Berlin"], "c1's answer")


def test_cloze_alternatives_are_all_accepted() -> None:
    """``|`` lists accepted spellings of one gap; the first fills the other tasks."""
    note = {"id": "dom", "type": "cloze",
            "text": "Der Dom steht in {{c1::Köln|Koeln}} am {{c2::Rhein}}."}
    tasks = {task.task_id: task for task in tasks_from_document(_document(note))}
    gap = tasks["dom-c1"]
    expect(check(gap.kind, gap.payload, "koeln").correct, "the folded spelling counts")
    expect(check(gap.kind, gap.payload, "Koeln").correct, "the listed alternative counts")
    expect("Köln" in tasks["dom-c2"].payload["question"], "the first fills c2's text")


def test_every_imported_task_accepts_its_own_answer() -> None:
    """The self-check: each task's checker grades its own solution as correct."""
    for task in tasks_from_document(_document(*NOTES)):
        if task.kind is TaskKind.MATH:
            answer: object = task.payload["target"]
        elif task.kind is TaskKind.MC:
            answer = task.payload["correct"]
        else:
            answer = task.payload["answers"][0]
        expect(check(task.kind, task.payload, answer).correct, f"{task.task_id} is answerable")


@pytest.mark.parametrize(
    ("note", "reason"),
    [
        ({"id": "a", "type": "text", "question": "Was ist ein Hund?",
          "answers": ["ein Tier mit vier Beinen und Fell"]}, "more than 4 words"),
        ({"id": "b", "type": "text", "question": "Zahl?", "answers": ["12"]}, "is a number"),
        ({"id": "c", "type": "text", "question": "Tier?", "answers": ["Bär", "bar"]},
         "same answer for the checker"),
        ({"id": "d", "type": "text", "question": "Die Katze ist ein Tier", "answers": ["Katze"]},
         "already contains the answer"),
        ({"id": "e", "type": "text", "question": "Plural von Haus?", "anwser": ["Häuser"]},
         "unknown keys"),
        ({"id": "f", "type": "number", "question": "Pi?", "answer": 3.14159265},
         "at most 6 decimals"),
        ({"id": "g", "type": "number", "question": "x?", "answer": "12"}, "expected a number"),
        ({"id": "h", "type": "choice", "question": "x?", "options": ["Rot", "rot"],
          "correct": 0}, "differ only in spelling"),
        ({"id": "i", "type": "choice", "question": "x?", "options": ["a", "b"],
          "correct": [0, 1]}, "exactly one option"),
        ({"id": "j", "type": "choice", "question": "x?", "options": ["a"], "correct": 0},
         "2..8 options"),
        ({"id": "k", "type": "choice", "question": "x?", "options": ["a", "b"],
          "correct": "c"}, "not one of the options"),
        ({"id": "l", "type": "cloze", "text": "{{c1::a}} und {{c1::b}}"}, "appears twice"),
        ({"id": "m", "type": "cloze", "text": "{{c1::a {{c2::b}}}}"}, "nested braces"),
        ({"id": "n", "type": "cloze", "text": "Ohne Lücke"}, "at least one gap"),
        ({"id": "o", "type": "cloze", "text": "Die {{c1::Katze::Katze}} miaut"},
         "hint: the question already contains"),
        ({"id": "hauptstadt-paris", "type": "choice", "question": "Hauptstadt?",
          "options": ["Paris", "Rom"], "correct": 0}, "contains the answer"),
        ({"id": "Gross", "type": "number", "question": "1+1?", "answer": 2}, "lowercase id"),
        ({"id": "q", "type": "essay", "question": "Erzähl mal"}, "type: expected one of"),
        ({"id": "r", "type": "number", "question": "1+1?", "answer": 2, "grade": 13},
         "grade: expected 1..12"),
    ],
)
def test_ambiguous_or_broken_notes_are_refused(note: dict[str, Any], reason: str) -> None:
    """A task without one machine-checkable solution never reaches a child."""
    problems = _problems(note)
    expect(len(problems) == 1, "one problem for the one note")
    expect(reason in problems[0], f"{reason!r} in {problems[0]!r}")


def test_all_problems_are_reported_at_once_and_nothing_is_returned() -> None:
    """One broken note refuses the whole document, with every problem listed."""
    broken = [
        {"id": "x", "type": "text", "question": "?", "answers": ["1"]},
        {"id": "y", "type": "number", "question": "?", "answer": True},
    ]
    problems = _problems(NOTES[0], *broken)
    expect(len(problems) == 2, "both broken notes are named")
    expect(problems[0].startswith("notes[1] (x)"), "with position and id")


def test_task_ids_must_be_unique_across_notes() -> None:
    """A cloze gap id that collides with another note is refused."""
    clash = {"id": "staedte-de-c1", "type": "number", "question": "1+1?", "answer": 2}
    problems = _problems(NOTES[4], clash)
    expect("already used" in problems[0], "the collision is named")


def test_unknown_format_or_version_is_refused_not_guessed() -> None:
    """A document of another format or a later version is refused."""
    for document in (
        {"format": "lerntausch.config", "version": 1, "notes": NOTES},
        {"format": "lerntausch.tasks", "version": 2, "notes": NOTES},
    ):
        with pytest.raises(TaskDocumentError):
            tasks_from_document(document)


def test_export_and_import_round_trip() -> None:
    """The exported document imports as the very same tasks (cloze gaps as text)."""
    tasks = tasks_from_document(_document(*NOTES))
    document, skipped = document_from_tasks(tasks, "Test")
    expect(skipped == [], "nothing skipped")
    expect(document["deck"] == "Test", "the deck name travels")
    expect(tasks_from_document(document) == tasks, "JSON round trip")
    table = document_to_table(document)
    expect(table.startswith("#separator:Semicolon\n#deck:Test\n"), "Anki-style headers")
    expect(tasks_from_document(task_document_from_text(table)) == tasks, "table round trip")


def test_the_export_skips_tasks_the_rules_refuse() -> None:
    """A hand-made task with a free-text answer is listed, not exported."""
    loose = Task(task_id="satz", kind=TaskKind.VOCAB, payload={
        "question": "Beschreibe einen Hund", "word": "x",
        "answers": ["ein Tier mit vier Beinen"]})
    document, skipped = document_from_tasks([loose])
    expect(document["notes"] == [], "the loose task is not in the document")
    expect(skipped[0]["task_id"] == "satz", "it is named")
    expect("more than 4 words" in skipped[0]["reason"], "with the reason")


def test_the_table_form_reads_anki_headers_and_cells() -> None:
    """``#separator``, ``#deck``, ``#columns``; ``|`` separates alternatives."""
    text = (
        "#separator:Tab\n#deck:Englisch\n#columns:id\ttype\tquestion\tanswer\toptions\ttags\n"
        "tier-hund\ttext\tEnglisch für 'Hund'?\tdog|hound\t\tenglisch tiere\n"
        "farbe\tchoice\tWelche Farbe hat Gras?\tGrün\tRot|Grün|Blau\t\n"
        "rechnen\tnumber\tDie Hälfte von 5?\t2,5\t\t\n"
    )
    document = document_from_table(text)
    expect(document["deck"] == "Englisch", "the deck header")
    tasks = {task.task_id: task for task in tasks_from_document(document)}
    expect(tasks["tier-hund"].payload["answers"] == ["dog", "hound"], "alternatives")
    expect(tasks["tier-hund"].payload["tags"] == ["englisch", "tiere"], "space-separated tags")
    expect(tasks["farbe"].payload["correct"] == 1, "the correct option by its text")
    expect(tasks["rechnen"].payload["target"] == 2.5, "decimal comma")


def test_the_table_refuses_a_number_that_could_be_read_two_ways() -> None:
    """``1.234`` could be a thousands separator: the solution must not be a guess."""
    with pytest.raises(TaskDocumentError, match="ambiguous"):
        document_from_table("id;type;question;answer\nx;number;Wie viel?;1.234\n")


def test_the_table_names_unknown_columns() -> None:
    """A misspelled column is refused instead of silently dropped."""
    with pytest.raises(TaskDocumentError, match="unknown"):
        document_from_table("id;type;question;antwort\nx;number;q;1\n")

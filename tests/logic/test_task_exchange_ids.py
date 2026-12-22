"""Notes without ``id``: the import derives one, or reuses the id of the task it repeats."""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic.task_exchange import (
    TaskDocumentError,
    tasks_from_document,
)
from custom_components.lerntausch.logic.task_exchange_csv import task_document_from_text
from custom_components.lerntausch.logic.task_exchange_ids import known_tasks


def _document(*notes: dict[str, object]) -> dict[str, object]:
    return {"format": "lerntausch.tasks", "version": 1, "notes": list(notes)}


NUMBER = {"type": "number", "question": "7 · 8 = ?", "answer": 56}
CHOICE = {
    "type": "choice", "question": "Capital of France?",
    "options": ["Lyon", "Paris"], "correct": 1,
}
CLOZE = {"type": "cloze", "text": "{{c1::Berlin}} is the capital of {{c2::Germany}}."}


def test_a_note_without_id_gets_a_new_id_from_its_content() -> None:
    """The id is derived, so the same note yields the same id on every import."""
    first = tasks_from_document(_document(NUMBER, CHOICE))
    again = tasks_from_document(_document(CHOICE, NUMBER))
    ids = {task.task_id for task in first}
    if len(ids) != 2 or not all(task_id.startswith("t-") for task_id in ids):
        raise AssertionError(ids)
    if ids != {task.task_id for task in again}:
        raise AssertionError("the derived ids depend on the order")


def test_an_empty_id_counts_as_no_id() -> None:
    """A CSV cell or JSON value that is empty or null leaves the id out."""
    with_empty = tasks_from_document(_document({**NUMBER, "id": ""}))
    with_null = tasks_from_document(_document({**NUMBER, "id": None}))
    plain = tasks_from_document(_document(NUMBER))
    if not (with_empty[0].task_id == with_null[0].task_id == plain[0].task_id):
        raise AssertionError("an empty id must behave like a missing one")


def test_a_cloze_note_without_id_yields_one_id_per_gap() -> None:
    """The gaps share the derived id and add ``-cN``."""
    tasks = tasks_from_document(_document(CLOZE))
    ids = sorted(task.task_id for task in tasks)
    if len(ids) != 2 or ids[0][:-1] + "2" != ids[1] or not ids[0].endswith("-c1"):
        raise AssertionError(ids)


def test_a_note_that_repeats_an_existing_task_takes_its_id() -> None:
    """Same kind and question: the import updates the task instead of adding one."""
    existing = tasks_from_document(_document({**NUMBER, "id": "my-own-id", "subject": "math"}))
    known = known_tasks(existing)
    imported = tasks_from_document(_document({**NUMBER, "answer": 56, "subject": "math"}), known)
    if [task.task_id for task in imported] != ["my-own-id"]:
        raise AssertionError(imported)
    without_subject = tasks_from_document(_document(NUMBER), known)
    if [task.task_id for task in without_subject] != ["my-own-id"]:
        raise AssertionError("an absent subject must not block the match")


def test_a_different_subject_is_a_different_task() -> None:
    """Fach and question decide: the same question in another subject is new."""
    existing = tasks_from_document(_document({**NUMBER, "id": "my-own-id", "subject": "math"}))
    imported = tasks_from_document(
        _document({**NUMBER, "subject": "physics"}), known_tasks(existing)
    )
    if imported[0].task_id == "my-own-id":
        raise AssertionError("another subject must not match")


def test_a_cloze_gap_matches_an_existing_gap_task() -> None:
    """Existing gap tasks are plain tasks; the gap question is the match."""
    first = tasks_from_document(_document({**CLOZE, "id": "capitals"}))
    imported = tasks_from_document(_document(CLOZE), known_tasks(first))
    if sorted(task.task_id for task in imported) != ["capitals-c1", "capitals-c2"]:
        raise AssertionError([task.task_id for task in imported])


def test_a_given_id_is_untouched() -> None:
    """A known or unknown id is used as it is, even if another task has the question."""
    existing = tasks_from_document(_document({**NUMBER, "id": "old"}))
    imported = tasks_from_document(_document({**NUMBER, "id": "new"}), known_tasks(existing))
    if [task.task_id for task in imported] != ["new"]:
        raise AssertionError(imported)


def test_the_same_content_twice_in_one_document_is_refused() -> None:
    """Two notes without id and with one content would be one task."""
    with pytest.raises(TaskDocumentError, match="already used"):
        tasks_from_document(_document(NUMBER, NUMBER))


def test_a_csv_without_id_column_imports() -> None:
    """The ``id`` column is optional in the table form, too."""
    text = "#separator:Semicolon\ntype;question;answer\nnumber;7 · 8 = ?;56\n"
    tasks = tasks_from_document(task_document_from_text(text))
    if len(tasks) != 1 or not tasks[0].task_id.startswith("t-"):
        raise AssertionError(tasks)

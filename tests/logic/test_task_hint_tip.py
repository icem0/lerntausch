"""The solution hint and the tip of a note: format, CSV round trip and the leak rule."""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.lerntausch.logic.task_exchange import (
    TaskDocumentError,
    document_from_tasks,
    tasks_from_document,
)
from custom_components.lerntausch.logic.task_exchange_csv import (
    document_from_table,
    document_to_table,
)


def _document(note: dict[str, Any]) -> dict[str, Any]:
    return {"format": "lerntausch.tasks", "version": 1, "notes": [note]}


def _number(**extra: Any) -> dict[str, Any]:
    note = {"id": "mass", "type": "number", "question": "Mass of the sample?", "answer": 12.4}
    return note | extra


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def test_hint_and_tip_reach_the_task_and_survive_export() -> None:
    """Both fields travel in the payload and in the exported document."""
    document = _document(_number(solution_hint="Number and unit, e.g. 5,5 g", tip="Weigh twice."))
    tasks = tasks_from_document(document)
    expect(tasks[0].payload["solution_hint"] == "Number and unit, e.g. 5,5 g", "hint kept")
    expect(tasks[0].payload["tip"] == "Weigh twice.", "tip kept")
    exported, skipped = document_from_tasks(tasks)
    expect(not skipped, "nothing skipped")
    expect(exported["notes"][0]["solution_hint"] == "Number and unit, e.g. 5,5 g", "exported")
    expect(exported["notes"][0]["tip"] == "Weigh twice.", "exported tip")


def test_csv_round_trip_keeps_hint_and_tip() -> None:
    """The CSV has the two columns and reads them back."""
    document = _document(_number(solution_hint="Number and unit, e.g. 5,5 g", tip="Weigh twice."))
    table = document_to_table(document)
    expect("solution_hint;tip" in table, "columns written")
    back = document_from_table(table)
    expect(back["notes"][0]["solution_hint"] == "Number and unit, e.g. 5,5 g", "hint read back")
    expect(back["notes"][0]["tip"] == "Weigh twice.", "tip read back")


@pytest.mark.parametrize("field", ["solution_hint", "tip"])
def test_a_text_that_spells_out_the_answer_is_refused(field: str) -> None:
    """The number is compared by value: ``12,40 g`` gives away 12.4."""
    with pytest.raises(TaskDocumentError, match="already contains the answer"):
        tasks_from_document(_document(_number(**{field: "Enter it like 12,40 g"})))


def test_a_cloze_text_may_not_name_the_gap_answer() -> None:
    """The tip of a cloze note is checked against every gap."""
    note = {"id": "cap", "type": "cloze", "text": "{{c1::Berlin}} ist Hauptstadt.", "tip": "Berlin"}
    with pytest.raises(TaskDocumentError, match="already contains the answer"):
        tasks_from_document(_document(note))


def test_too_long_texts_are_refused() -> None:
    """The hint has 80 characters, the tip 200."""
    with pytest.raises(TaskDocumentError, match="at most 80"):
        tasks_from_document(_document(_number(solution_hint="x" * 81)))
    with pytest.raises(TaskDocumentError, match="at most 200"):
        tasks_from_document(_document(_number(tip="x" * 201)))


def test_title_and_school_type_travel_and_are_checked() -> None:
    """Both fields reach the task, survive the export and the CSV, and are validated."""
    document = _document(_number(title="Masse bestimmen", school_type="gymnasium",
                                 tags="Bruchrechnen, einheiten_umstellen"))
    tasks = tasks_from_document(document)
    expect(tasks[0].payload["title"] == "Masse bestimmen", "title kept")
    expect(tasks[0].payload["school_type"] == "gymnasium", "school type kept")
    expect(tasks[0].payload["tags"] == ["Bruchrechnen", "einheiten_umstellen"], "comma tags")
    exported, _skipped = document_from_tasks(tasks)
    table = document_to_table(exported)
    expect("Bruchrechnen, einheiten_umstellen" in table, "tags written with commas")
    back = document_from_table(table)
    expect(back["notes"][0]["title"] == "Masse bestimmen", "title read back")
    expect(back["notes"][0]["school_type"] == "gymnasium", "school type read back")
    expect(back["notes"][0]["tags"] == ["Bruchrechnen", "einheiten_umstellen"], "tags read back")
    with pytest.raises(TaskDocumentError, match="school_type"):
        tasks_from_document(_document(_number(school_type="uni")))
    with pytest.raises(TaskDocumentError, match="at most 100"):
        tasks_from_document(_document(_number(title="x" * 101)))

"""The example files in ``docs/beispiele`` import and say the same thing (**AP81**)."""

from __future__ import annotations

from pathlib import Path

from custom_components.lerntausch.logic.task_exchange import tasks_from_document
from custom_components.lerntausch.logic.task_exchange_csv import task_document_from_text

EXAMPLES = Path(__file__).resolve().parents[2] / "docs" / "beispiele"


def test_the_example_files_import_as_the_same_tasks() -> None:
    """A broken example in the documentation would teach the wrong format."""
    from_json = tasks_from_document(
        task_document_from_text((EXAMPLES / "aufgaben.json").read_text(encoding="utf-8"))
    )
    from_csv = tasks_from_document(
        task_document_from_text((EXAMPLES / "aufgaben.csv").read_text(encoding="utf-8"))
    )
    if from_json != from_csv or len(from_json) != 6:
        msg = "the JSON and the CSV example must yield the same six tasks"
        raise AssertionError(msg)

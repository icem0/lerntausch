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


def test_the_complete_example_uses_every_note_type_and_every_optional_field() -> None:
    """``tasks-complete.json`` is the reference example of ``docs/task-format.md``."""
    tasks = tasks_from_document(
        task_document_from_text((EXAMPLES / "tasks-complete.json").read_text(encoding="utf-8"))
    )
    kinds = {task.kind.value for task in tasks}
    keys = {key for task in tasks for key in task.payload}
    extras = {"grade", "tags", "subject", "lang", "image", "solution_hint", "tip"}
    if kinds != {"math", "mc", "vocab"} or not extras <= keys:
        msg = f"the complete example misses a task kind or an optional field: {kinds} {keys}"
        raise AssertionError(msg)
    if len(tasks) != 8:
        msg = f"expected 8 tasks (6 plain notes + 2 cloze gaps), got {len(tasks)}"
        raise AssertionError(msg)


def test_the_json_schema_accepts_the_json_examples() -> None:
    """``docs/tasks.schema.json`` stays in step with the examples (needs ``jsonschema``)."""
    import json

    import pytest

    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((EXAMPLES.parent / "tasks.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    for name in ("aufgaben.json", "tasks-complete.json"):
        jsonschema.validate(json.loads((EXAMPLES / name).read_text(encoding="utf-8")), schema)

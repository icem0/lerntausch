"""
The optional fields of a note -- Fach, language and picture -- in the exchange format.

They take no part in the solution, so they travel with the question; the
picture reference may not spell out the answer, and a task form that is saved
again keeps them.
"""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.lerntausch.logic.task_exchange import (
    document_from_tasks,
    tasks_from_document,
)
from custom_components.lerntausch.logic.task_exchange_csv import (
    document_from_table,
    document_to_table,
)
from custom_components.lerntausch.logic.task_extras import (
    keep_extras,
    validate_image,
    validate_lang,
    validate_subject,
)

PNG = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4"
    "nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg=="
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _doc(*notes: dict[str, Any]) -> dict[str, Any]:
    return {"format": "lerntausch.tasks", "version": 1, "notes": list(notes)}


def test_the_extras_reach_the_task_and_come_back_on_export() -> None:
    """Fach, language and picture land in the payload and survive the round trip."""
    note = {
        "id": "tier-hund", "type": "text", "question": "Wie heißt das Tier auf Englisch?",
        "answers": ["dog"], "grade": 5, "subject": "english", "lang": "de",
        "image": "/lerntausch/media/0a1b2c3d4e5f.png",
    }
    (task,) = tasks_from_document(_doc(note))
    expect(task.payload["subject"] == "english", f"subject: {task.payload}")
    expect(task.payload["lang"] == "de", "lang")
    expect(task.payload["image"] == note["image"], "image")
    document, skipped = document_from_tasks([task])
    expect(not skipped, f"nothing skipped: {skipped}")
    expect(document["notes"][0] == note, f"the note comes back: {document['notes'][0]}")


def test_the_table_form_carries_the_extras() -> None:
    """The CSV form has the columns subject, lang and image."""
    note = {
        "id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56,
        "subject": "math", "lang": "en", "image": "https://example.org/rechnen.png",
    }
    table = document_to_table(_doc(note))
    expect("subject;lang;image" in table, f"the header: {table}")
    (task,) = tasks_from_document(document_from_table(table))
    expect(task.payload["image"] == "https://example.org/rechnen.png", f"{task.payload}")
    expect(task.payload["lang"] == "en", "lang")


def test_an_embedded_picture_is_accepted_in_a_document() -> None:
    """A ``data:`` URL is a legal reference in a document (the import stores it)."""
    note = {"id": "a1", "type": "number", "question": "1 + 1 = ?", "answer": 2, "image": PNG}
    (task,) = tasks_from_document(_doc(note))
    expect(task.payload["image"] == PNG, "kept for the import to store")


@pytest.mark.parametrize(
    ("note", "fragment"),
    [
        ({"type": "text", "question": "Hauptstadt von Frankreich?", "answers": ["Paris"],
          "image": "/local/bilder/paris.png"}, "contains the answer"),
        ({"type": "number", "question": "7 · 8 = ?", "answer": 56,
          "image": "/local/56.png"}, "contains the answer"),
        ({"type": "number", "question": "1 + 1 = ?", "answer": 2,
          "image": "/local/../secrets.yaml"}, "image"),
        ({"type": "number", "question": "1 + 1 = ?", "answer": 2,
          "image": "http://example.org/a.png"}, "image"),
        ({"type": "number", "question": "1 + 1 = ?", "answer": 2, "lang": "Deutsch"}, "lang"),
        ({"type": "number", "question": "1 + 1 = ?", "answer": 2, "subject": "Mathe"}, "subject"),
    ],
)
def test_broken_extras_are_refused(note: dict[str, Any], fragment: str) -> None:
    """A reference with the answer, a path out of www or a wrong code is refused."""
    with pytest.raises(ValueError, match=fragment):
        tasks_from_document(_doc({"id": "x1", **note}))


def test_the_validators() -> None:
    """The three validators accept the documented shapes."""
    expect(validate_subject("computer_science") == "computer_science", "subject")
    expect(validate_lang("tr") == "tr", "lang")
    expect(validate_image("/local/lerntausch/a.webp") == "/local/lerntausch/a.webp", "local")
    with pytest.raises(ValueError, match="2 MB"):
        validate_image("data:image/bmp;base64,AAAA")


def test_saving_the_task_form_keeps_the_extras() -> None:
    """The form rebuilds the payload; tags, Fach, language and picture stay."""
    old = {"question": "a", "target": 1, "tags": ["ki"], "image": "/local/x.png", "lang": "de"}
    new = {"question": "b", "target": 2, "grade": 3}
    merged = keep_extras(old, new)
    expect(merged == {"tags": ["ki"], "image": "/local/x.png", "lang": "de",
                      "question": "b", "target": 2, "grade": 3}, f"{merged}")

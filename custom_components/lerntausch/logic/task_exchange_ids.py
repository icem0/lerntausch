"""
Task ids for notes that carry none, and the match against tasks that exist.

A note of the exchange format may leave out its ``id``: whoever writes tasks
by hand or generates them with another tool should not have to invent unique
ids. The import then settles the id in two steps:

1. **Match.** A note without an id is compared with the tasks the entry
   already has. It is the *same* task when the kind and the normalised question
   are equal and the **subject** (Fach) does not contradict: equal, or absent
   on one side. The task keeps its existing id, so the import **updates** it
   instead of adding a duplicate.
2. **New id.** Otherwise the note gets a **new id derived from its content**:
   ``t-<10 hex digits>`` of the note type, the normalised question (the text
   of a cloze note) and the subject. The same content always yields the same
   id, so importing one file twice never duplicates, even before the task
   exists. A hash also cannot spell out the answer (AP40).

A note **with** an id is untouched: a known id updates that task, an unknown
id is taken over as it is.
"""

from __future__ import annotations

import hashlib
import re
from typing import TYPE_CHECKING, Any, NamedTuple

from .checkers import normalize_answer_text

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from .models import Task

__all__ = ["KnownTask", "content_id", "find_known", "known_tasks", "question_text"]

_ID_DIGITS = 10


class KnownTask(NamedTuple):
    """What the match needs of a task that exists: id, kind, question, subject."""

    task_id: str
    kind: str
    question: str
    subject: str


def question_text(value: object) -> str:
    """Return a question the way the match compares it (trimmed, case and accents ignored)."""
    return normalize_answer_text(re.sub(r"\s+", " ", str(value or "")))


def known_tasks(tasks: Iterable[Task]) -> tuple[KnownTask, ...]:
    """Return the match entries of existing tasks, in a stable order."""
    entries = [
        KnownTask(
            task.task_id,
            task.kind.value,
            question_text(task.payload.get("question")),
            str(task.payload.get("subject") or ""),
        )
        for task in tasks
    ]
    return tuple(sorted(entries))


def content_id(note_type: str, text: object, subject: object) -> str:
    """Return the id a note without id gets: derived from what it asks, not from chance."""
    basis = "\x1f".join((note_type, question_text(text), str(subject or "")))
    digest = hashlib.sha256(basis.encode()).hexdigest()
    return f"t-{digest[:_ID_DIGITS]}"


def find_known(known: Sequence[KnownTask], task: Task) -> str | None:
    """Return the id of the existing task ``task`` repeats, or ``None``."""
    question = question_text(task.payload.get("question"))
    subject = str(task.payload.get("subject") or "")
    for entry in known:
        if entry.kind != task.kind.value or entry.question != question:
            continue
        if entry.subject and subject and entry.subject != subject:
            continue
        return entry.task_id
    return None


def note_basis(note: dict[str, Any]) -> tuple[str, object, object]:
    """Return what :func:`content_id` needs of a raw note."""
    note_type = str(note.get("type"))
    text = note.get("text") if note_type == "cloze" else note.get("question")
    return note_type, text, note.get("subject")

"""
The table form of the task exchange format, after Anki's text import.

A spreadsheet is how most people write many tasks at once, and Anki's text
import is how most flashcard collections travel. The table form reads both
ideas: an optional block of **file headers** in Anki's ``#key:value`` syntax,
then one row per note::

    #separator:Semicolon
    #deck:Englisch Klasse 5
    #columns:id;type;question;answer;options;grade;tags
    tier-hund;text;Englisch für 'Hund'?;dog;;5;englisch tiere
    rechnen-7x8;number;7 · 8 = ?;56;;3;
    hauptstadt-fr;choice;Hauptstadt von Frankreich?;Paris;Lyon|Paris|Marseille;;erdkunde
    staedte-de;cloze;{{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland}}.;;;;

Without ``#columns`` the first row names the columns. The cells per type:

* ``number``: ``answer`` is the number, with a decimal comma **or** a decimal
  point. A point followed by exactly three digits (``1.234``) is refused: it
  could be a thousands separator, and the solution must not depend on a guess;
* ``choice``: ``options`` separated by ``|``, ``answer`` the text of the one
  correct option;
* ``text``: ``answer`` holds the accepted spellings, separated by ``|``;
* ``cloze``: the cloze text goes into ``question``, ``answer`` stays empty.

``tags`` are separated by commas or spaces (written with commas). The separator is one of the Anki
names (``Comma``, ``Semicolon``, ``Tab``) or the character itself; without the
header it is guessed from the first row (tab, then semicolon, then comma).
``|`` is no separator: it separates alternatives inside a cell.

The rows become the very notes of the JSON form, so every rule of
:mod:`.task_exchange` applies unchanged.
"""

from __future__ import annotations

import csv
import io
import re
from typing import TYPE_CHECKING, Any

from .task_exchange import (
    FORMAT_NAME,
    FORMAT_VERSION,
    NOTE_CHOICE,
    NOTE_CLOZE,
    NOTE_NUMBER,
    NOTE_TEXT,
    TaskDocumentError,
    parse_json_document,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "COLUMNS",
    "FORMAT_CSV",
    "FORMAT_JSON",
    "FORMATS",
    "document_from_table",
    "document_to_table",
    "task_document_from_text",
]

FORMAT_JSON = "json"
FORMAT_CSV = "csv"
FORMATS: tuple[str, ...] = (FORMAT_JSON, FORMAT_CSV)

COLUMNS: tuple[str, ...] = (
    "id", "type", "question", "answer", "options", "title", "grade", "school_type", "tags",
    "subject", "lang", "image", "solution_hint", "tip",
)
_REQUIRED_COLUMNS = ("type", "question")
_SEPARATORS = {"comma": ",", "semicolon": ";", "tab": "\t", ",": ",", ";": ";", "\t": "\t"}
_NUMBER_POINT = re.compile(r"^[-+]?\d+(?:\.\d+)?$")
_NUMBER_COMMA = re.compile(r"^[-+]?\d+(?:,\d+)?$")
_THOUSANDS = re.compile(r"^[-+]?\d{1,3}\.\d{3}$")


def _number_cell(cell: str) -> int | float:
    """Read the number of an ``answer`` cell without guessing."""
    text = cell.strip()
    if _THOUSANDS.match(text):
        msg = (
            f"answer: {text!r} is ambiguous (thousands separator or decimal point?) -- "
            f"write {text.replace('.', '')} or {text.replace('.', ',')}"
        )
        raise ValueError(msg)
    if _NUMBER_COMMA.match(text):
        text = text.replace(",", ".")
    elif not _NUMBER_POINT.match(text):
        msg = f"answer: expected a number like 12, -3 or 2,5, got {cell!r}"
        raise ValueError(msg)
    number = float(text)
    return int(number) if "." not in text else number


def _alternatives(cell: str) -> list[str]:
    """Split a cell on ``|`` into its trimmed parts, keeping empty ones visible."""
    return [part.strip() for part in cell.split("|")] if cell.strip() else []


def _note_from_row(row: Mapping[str, str]) -> dict[str, Any]:
    """Return the note of one table row (the rules are checked by the JSON path)."""
    note_id = row.get("id", "").strip()
    note: dict[str, Any] = {"type": row.get("type", "").strip()}
    note |= {"id": note_id} if note_id else {}
    question = row.get("question", "")
    answer = row.get("answer", "")
    note_type = note["type"]
    if note_type == NOTE_CLOZE:
        note["text"] = question
    else:
        note["question"] = question
    if note_type == NOTE_NUMBER:
        note["answer"] = _number_cell(answer)
    elif note_type == NOTE_CHOICE:
        note["options"] = _alternatives(row.get("options", ""))
        note["correct"] = answer.strip()
    elif note_type == NOTE_TEXT:
        note["answers"] = _alternatives(answer)
    grade = row.get("grade", "").strip()
    if grade:
        if not grade.isdigit():
            msg = f"grade: expected a whole number, got {grade!r}"
            raise ValueError(msg)
        note["grade"] = int(grade)
    tags = [tag for tag in re.split(r"[,\s]+", row.get("tags", "")) if tag]
    if tags:
        note["tags"] = tags
    for key in ("title", "school_type", "subject", "lang", "image", "solution_hint", "tip"):
        cell = row.get(key, "").strip()
        if cell:
            note[key] = cell
    return note


def _headers(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    """Split Anki's ``#key:value`` file headers off the table lines."""
    headers: dict[str, str] = {}
    while lines and lines[0].startswith("#"):
        key, _, value = lines.pop(0)[1:].partition(":")
        headers[key.strip().lower()] = value.strip()
    return headers, lines


def _separator(headers: Mapping[str, str], first: str) -> str:
    """Return the cell separator the headers name, or the one the first row uses."""
    named = headers.get("separator")
    if named is not None:
        separator = _SEPARATORS.get(named.lower(), _SEPARATORS.get(named))
        if separator is None:
            msg = f"#separator: expected Comma, Semicolon or Tab, got {named!r}"
            raise TaskDocumentError([msg])
        return separator
    for candidate in ("\t", ";", ","):
        if candidate in first:
            return candidate
    return ","


def document_from_table(text: str) -> dict[str, Any]:
    """
    Return the JSON form of a table, or raise :class:`TaskDocumentError`.

    Every row is read; a row that cannot even be turned into a note is reported
    with its line number, and the rows that can are left to
    :func:`.task_exchange.tasks_from_document`.
    """
    headers, lines = _headers(text.lstrip("﻿").splitlines())
    lines = [line for line in lines if line.strip()]
    if not lines:
        raise TaskDocumentError(["table: no rows"])
    separator = _separator(headers, headers.get("columns") or lines[0])
    rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=separator))
    if "columns" in headers:
        columns = [cell.strip().lower() for cell in headers["columns"].split(separator)]
        first_line = 1
    else:
        columns = [cell.strip().lower() for cell in rows.pop(0)]
        first_line = 2
    unknown = [column for column in columns if column not in COLUMNS]
    missing = [column for column in _REQUIRED_COLUMNS if column not in columns]
    if unknown or missing:
        msg = f"columns: unknown {unknown}, missing {missing}; allowed are {list(COLUMNS)}"
        raise TaskDocumentError([msg])
    notes: list[dict[str, Any]] = []
    problems: list[str] = []
    for offset, cells in enumerate(rows):
        if len(cells) > len(columns):
            problems.append(f"row {offset + first_line}: more cells than columns")
            continue
        try:
            notes.append(_note_from_row(dict(zip(columns, cells, strict=False))))
        except ValueError as err:
            problems.append(f"row {offset + first_line}: {err}")
    if problems:
        raise TaskDocumentError(problems)
    document: dict[str, Any] = {"format": FORMAT_NAME, "version": FORMAT_VERSION}
    if headers.get("deck"):
        document["deck"] = headers["deck"]
    document["notes"] = notes
    return document


def _cells(note: Mapping[str, Any]) -> list[str]:
    """Return the table cells of one note of a valid document."""
    note_type = note["type"]
    question = note.get("text") if note_type == NOTE_CLOZE else note.get("question")
    answer = ""
    options = ""
    if note_type == NOTE_NUMBER:
        # A decimal comma: ``1.234`` would read back as ambiguous.
        answer = str(note["answer"]).replace(".", ",")
    elif note_type == NOTE_CHOICE:
        options = "|".join(note["options"])
        answer = note["options"][note["correct"]]
    elif note_type == NOTE_TEXT:
        answer = "|".join(note["answers"])
    grade = str(note.get("grade", ""))
    return [note["id"], note_type, str(question), answer, options, note.get("title", ""),
            grade, note.get("school_type", ""), ", ".join(note.get("tags", [])),
            note.get("subject", ""), note.get("lang", ""),
            note.get("image", ""), note.get("solution_hint", ""),
            note.get("tip", "")]


def document_to_table(document: Mapping[str, Any]) -> str:
    """Return the table form of a valid document, with Anki-style file headers."""
    buffer = io.StringIO()
    buffer.write("#separator:Semicolon\n")
    if document.get("deck"):
        buffer.write(f"#deck:{document['deck']}\n")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(COLUMNS)
    for note in document["notes"]:
        writer.writerow(_cells(note))
    return buffer.getvalue()


def task_document_from_text(text: str, fmt: str | None = None) -> object:
    """Return the JSON value of a document in either form (guessed when not named)."""
    if fmt is None:
        fmt = FORMAT_JSON if text.lstrip("﻿ \t\r\n").startswith("{") else FORMAT_CSV
    if fmt == FORMAT_JSON:
        return parse_json_document(text)
    if fmt == FORMAT_CSV:
        return document_from_table(text)
    msg = f"format: expected one of {list(FORMATS)}, got {fmt!r}"
    raise TaskDocumentError([msg])

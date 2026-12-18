"""
The CSV form of the configuration document of LernTausch.

The JSON form of :mod:`custom_components.lerntausch.logic.config_document` is the
canonical one; this module is its **flat** twin -- one table a spreadsheet can
open, and the same content the JSON document carries.

**One CSV, one header row, one row per configured object.** The first column
names what the row is (``child``, ``task`` or ``rule``), the second carries the
id of that object, and the remaining columns carry the fields of the row's kind.
The columns that do not belong to a row's kind stay empty; an empty cell means
"the document says nothing about this", which is not the same as an empty list.

The header row is::

    record,id,name,ha_user_id,grade,grade_school_year,birth_year,school_type,allowed_task_ids,allowed_topics,blocked_task_ids,blocked_topics,kind,payload,privilege,task_ids,max_attempts,expiry_minutes,lockout_minutes,require_approval

One example row per kind::

    child,anna,Anna,u-anna,4,2026,2015,gymnasium,"[""math-7-4""]",[],[],[],,,,,,,,
    task,math-7-4,,,,,,,,,,,math,"{""question"": ""7 + 4 = ?"", ""target"": 11}",,,,,,
    rule,garden,,,,,,,,,,,garden,"[""math-7-4""]",3,45,20,true,,

Since v0.27.0 the **class** is config and travels with its **anchor school year**
in the two columns right after the account; the header of an older document
(:data:`CSV_LEGACY_COLUMNS`) is still read and derives the class again.

The structured cells -- the four filter lists, the task payload and the task ids
of a rule -- hold **JSON**: a list is a JSON array, the payload a JSON object.
JSON is used because it is unambiguous: a task id may hold any character a slug
may hold, and a separator would have to be excluded from the values. The
``csv`` module of the standard library quotes the cells that carry a comma or a
quote, so the file stays a valid CSV file.

The module also holds the **entry point** for a document text,
:func:`document_from_text`: it reads a document in either form, so the import
action takes the JSON document and the CSV document through the same path.
"""

from __future__ import annotations

import csv
import io
import json
from typing import TYPE_CHECKING

from .config_document import (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BIRTH_YEAR_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    CHILD_ID_KEY,
    CHILDREN_KEY,
    CONFIG_DOCUMENT_FORMAT,
    CONFIG_DOCUMENT_VERSION,
    EXPIRY_MINUTES_KEY,
    FORMAT_CSV,
    FORMAT_JSON,
    FORMAT_KEY,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    HA_USER_ID_KEY,
    KIND_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    NAME_KEY,
    PAYLOAD_KEY,
    PRIVILEGE_KEY,
    REQUIRE_APPROVAL_KEY,
    RULE_ID_KEY,
    RULES_KEY,
    SCHOOL_TYPE_KEY,
    TASK_ID_KEY,
    TASK_IDS_KEY,
    TASKS_KEY,
    VERSION_KEY,
    document_format_of,
    document_from_json,
)
from .json_helpers import _as_mapping

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "CSV_COLUMNS",
    "CSV_LEGACY_COLUMNS",
    "document_from_csv",
    "document_from_text",
    "document_to_csv",
]

#: The header row of the CSV form: the record, its id and the fields of its kind.
CSV_COLUMNS: tuple[str, ...] = (
    "record",
    "id",
    NAME_KEY,
    HA_USER_ID_KEY,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    BIRTH_YEAR_KEY,
    SCHOOL_TYPE_KEY,
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    KIND_KEY,
    PAYLOAD_KEY,
    PRIVILEGE_KEY,
    TASK_IDS_KEY,
    MAX_ATTEMPTS_KEY,
    EXPIRY_MINUTES_KEY,
    LOCKOUT_MINUTES_KEY,
    REQUIRE_APPROVAL_KEY,
)
#: The header of a document written before v0.27.0: the same columns without
#: the two class columns. Such a file is still read and derives the class.
CSV_LEGACY_COLUMNS: tuple[str, ...] = tuple(
    column for column in CSV_COLUMNS if column not in (GRADE_KEY, GRADE_SCHOOL_YEAR_KEY)
)
#: The values the ``record`` column may hold.
RECORD_KINDS: tuple[str, ...] = ("child", "task", "rule")


def _cell(value: object) -> str:
    """Return the cell of a value: the empty cell for nothing, JSON for a list."""
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return json.dumps(list(value), ensure_ascii=False)
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _row(record: str, values: Mapping[str, object]) -> list[str]:
    """Return the row of one record: its cells in the order of the header."""
    cells = {"record": record, **values}
    return [_cell(cells.get(column)) for column in CSV_COLUMNS]


def _child_row(entry: object) -> list[str]:
    """Return the CSV row of one child of the document."""
    mapping = _as_mapping(entry, "config document child")
    return _row(
        "child",
        {
            "id": mapping.get(CHILD_ID_KEY),
            NAME_KEY: mapping.get(NAME_KEY),
            HA_USER_ID_KEY: mapping.get(HA_USER_ID_KEY),
            GRADE_KEY: mapping.get(GRADE_KEY),
            GRADE_SCHOOL_YEAR_KEY: mapping.get(GRADE_SCHOOL_YEAR_KEY),
            BIRTH_YEAR_KEY: mapping.get(BIRTH_YEAR_KEY),
            SCHOOL_TYPE_KEY: mapping.get(SCHOOL_TYPE_KEY),
            ALLOWED_TASK_IDS_KEY: mapping.get(ALLOWED_TASK_IDS_KEY),
            ALLOWED_TOPICS_KEY: mapping.get(ALLOWED_TOPICS_KEY),
            BLOCKED_TASK_IDS_KEY: mapping.get(BLOCKED_TASK_IDS_KEY),
            BLOCKED_TOPICS_KEY: mapping.get(BLOCKED_TOPICS_KEY),
        },
    )


def _task_row(entry: object) -> list[str]:
    """Return the CSV row of one task of the document."""
    mapping = _as_mapping(entry, "config document task")
    return _row(
        "task",
        {
            "id": mapping.get(TASK_ID_KEY),
            KIND_KEY: mapping.get(KIND_KEY),
            PAYLOAD_KEY: _json_cell(mapping.get(PAYLOAD_KEY)),
        },
    )


def _rule_row(entry: object) -> list[str]:
    """Return the CSV row of one rule of the document."""
    mapping = _as_mapping(entry, "config document rule")
    return _row(
        "rule",
        {
            "id": mapping.get(RULE_ID_KEY),
            PRIVILEGE_KEY: mapping.get(PRIVILEGE_KEY),
            TASK_IDS_KEY: _json_cell(mapping.get(TASK_IDS_KEY)),
            MAX_ATTEMPTS_KEY: mapping.get(MAX_ATTEMPTS_KEY),
            EXPIRY_MINUTES_KEY: mapping.get(EXPIRY_MINUTES_KEY),
            LOCKOUT_MINUTES_KEY: mapping.get(LOCKOUT_MINUTES_KEY),
            REQUIRE_APPROVAL_KEY: mapping.get(REQUIRE_APPROVAL_KEY),
        },
    )


def _json_cell(value: object) -> str:
    """Return the JSON text of a structured cell, the empty cell for nothing."""
    if value is None:
        return ""
    return json.dumps(value, ensure_ascii=False)


def _entries(document: Mapping[str, object], key: str) -> list[object]:
    """Return the list one key of the document holds, empty when it is absent."""
    value = document.get(key, [])
    if not isinstance(value, list):
        msg = f"config document: {key} must be a list, got {type(value).__name__}"
        raise ValueError(msg)
    return list(value)


def document_to_csv(document: Mapping[str, object]) -> str:
    """Return the CSV text of a configuration document."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for entry in _entries(document, CHILDREN_KEY):
        writer.writerow(_child_row(entry))
    for entry in _entries(document, TASKS_KEY):
        writer.writerow(_task_row(entry))
    for entry in _entries(document, RULES_KEY):
        writer.writerow(_rule_row(entry))
    return buffer.getvalue()


def _int_cell(cell: str, label: str) -> int | None:
    """Return the number a cell holds, ``None`` for the empty cell."""
    text = cell.strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError as err:
        msg = f"config document: {label} must be a number, got {cell!r}"
        raise ValueError(msg) from err


def _bool_cell(cell: str, label: str) -> bool | None:
    """Return the flag a cell holds, ``None`` for the empty cell."""
    text = cell.strip().lower()
    if not text:
        return None
    if text in {"true", "1", "yes"}:
        return True
    if text in {"false", "0", "no"}:
        return False
    msg = f"config document: {label} must be true or false, got {cell!r}"
    raise ValueError(msg)


def _list_cell(cell: str, label: str) -> list[str]:
    """Return the list a cell holds: the JSON array of the cell."""
    text = cell.strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        msg = f"config document: {label} must be a JSON list, got {cell!r}"
        raise ValueError(msg) from exc
    if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
        msg = f"config document: {label} must be a JSON list of names, got {cell!r}"
        raise ValueError(msg)
    return list(parsed)


def _child_entry(values: Mapping[str, str]) -> dict[str, object]:
    """Return the document entry of one CSV row of a child."""
    entry: dict[str, object] = {
        CHILD_ID_KEY: values["id"].strip(),
        NAME_KEY: values[NAME_KEY].strip(),
    }
    account = values[HA_USER_ID_KEY].strip()
    if account:
        entry[HA_USER_ID_KEY] = account
    # The class columns: a legacy CSV has none, and an empty cell says nothing.
    for key in (GRADE_KEY, GRADE_SCHOOL_YEAR_KEY):
        number = _int_cell(values.get(key, ""), key)
        if number is not None:
            entry[key] = number
    birth_year = _int_cell(values[BIRTH_YEAR_KEY], "birth_year")
    if birth_year is not None:
        entry[BIRTH_YEAR_KEY] = birth_year
    school_type = values[SCHOOL_TYPE_KEY].strip()
    if school_type:
        entry[SCHOOL_TYPE_KEY] = school_type
    for key in (
        ALLOWED_TASK_IDS_KEY,
        ALLOWED_TOPICS_KEY,
        BLOCKED_TASK_IDS_KEY,
        BLOCKED_TOPICS_KEY,
    ):
        names = _list_cell(values[key], key)
        if names:
            entry[key] = names
    return entry


def _task_entry(values: Mapping[str, str]) -> dict[str, object]:
    """Return the document entry of one CSV row of a task."""
    payload = values[PAYLOAD_KEY].strip()
    try:
        parsed = json.loads(payload) if payload else {}
    except json.JSONDecodeError as exc:
        msg = f"config document: the task payload must be a JSON object, got {payload!r}"
        raise ValueError(msg) from exc
    if not isinstance(parsed, dict):
        msg = f"config document: the task payload must be a JSON object, got {payload!r}"
        raise ValueError(msg)
    return {
        TASK_ID_KEY: values["id"].strip(),
        KIND_KEY: values[KIND_KEY].strip(),
        PAYLOAD_KEY: parsed,
    }


def _rule_entry(values: Mapping[str, str]) -> dict[str, object]:
    """Return the document entry of one CSV row of a rule."""
    entry: dict[str, object] = {
        RULE_ID_KEY: values["id"].strip(),
        PRIVILEGE_KEY: values[PRIVILEGE_KEY].strip(),
        TASK_IDS_KEY: _list_cell(values[TASK_IDS_KEY], "task_ids"),
    }
    for key in (MAX_ATTEMPTS_KEY, EXPIRY_MINUTES_KEY, LOCKOUT_MINUTES_KEY):
        number = _int_cell(values[key], key)
        if number is not None:
            entry[key] = number
    approval = _bool_cell(values[REQUIRE_APPROVAL_KEY], REQUIRE_APPROVAL_KEY)
    if approval is not None:
        entry[REQUIRE_APPROVAL_KEY] = approval
    return entry


def document_from_csv(text: str) -> dict[str, object]:
    """
    Return the configuration document of a CSV text, or raise ``ValueError``.

    The header row has to be the one this module writes -- a CSV that lost a
    column would silently lose a field, so the file is refused instead. The one
    exception is the header of a document written before v0.27.0: it carries no
    class columns, so nothing is lost and the class is derived again.
    """
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    rows = list(reader)
    if not rows:
        msg = "config document: the CSV document is empty"
        raise ValueError(msg)
    header = tuple(cell.strip() for cell in rows[0])
    if header not in (CSV_COLUMNS, CSV_LEGACY_COLUMNS):
        msg = f"config document: unexpected CSV header {list(header)}; expected {list(CSV_COLUMNS)}"
        raise ValueError(msg)
    columns = header
    children: list[dict[str, object]] = []
    tasks: list[dict[str, object]] = []
    rules: list[dict[str, object]] = []
    for number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(columns):
            msg = (
                f"config document: the CSV row {number} has {len(row)} cells, "
                f"expected {len(columns)}"
            )
            raise ValueError(msg)
        values = dict(zip(columns, row, strict=True))
        record = values["record"].strip()
        if record == "child":
            children.append(_child_entry(values))
        elif record == "task":
            tasks.append(_task_entry(values))
        elif record == "rule":
            rules.append(_rule_entry(values))
        else:
            msg = (
                f"config document: the CSV row {number} names the unknown record "
                f"{record!r}; expected one of {list(RECORD_KINDS)}"
            )
            raise ValueError(msg)
    return {
        FORMAT_KEY: CONFIG_DOCUMENT_FORMAT,
        VERSION_KEY: CONFIG_DOCUMENT_VERSION,
        CHILDREN_KEY: children,
        TASKS_KEY: tasks,
        RULES_KEY: rules,
    }


def document_from_text(text: str, fmt: str | None = None) -> dict[str, object]:
    """
    Return the configuration document of a document text, in either form.

    ``fmt`` names the form (``json`` or ``csv``); without it the form is read
    from the text itself -- a JSON document is an object and starts with a
    brace, everything else is the CSV form.
    """
    chosen = fmt if fmt is not None else document_format_of(text)
    if chosen == FORMAT_JSON:
        return document_from_json(text)
    if chosen == FORMAT_CSV:
        return document_from_csv(text)
    msg = f"config document: unknown format {chosen!r}; expected one of ['json', 'csv']"
    raise ValueError(msg)

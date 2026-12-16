"""
Tests for the actions of the task exchange format (**AP81**).

``lerntausch_export_tasks`` and ``lerntausch_import_tasks`` are driven through
the fake ``hass.services`` registry of ``conftest.py``, so the schema, the
rights gate and the write into the task subentries are pinned at once.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context, SupportsResponse
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import (
    DOMAIN,
    SERVICE_EXPORT_TASKS,
    SERVICE_IMPORT_TASKS,
)
from custom_components.lerntausch.content_store import remove_item, subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import TASK_SUBENTRY_TYPE, Child, State
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state

STATE = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
DOCUMENT: dict[str, Any] = {
    "format": "lerntausch.tasks",
    "version": 1,
    "notes": [
        {"id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56},
        {"id": "staedte-de", "type": "cloze",
         "text": "{{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland}}."},
    ],
}


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


class _BrokenCoordinator(LernTauschCoordinator):
    """A coordinator whose reload fails."""

    async def async_update(self, entry: ConfigEntry | None = None) -> None:
        """Refuse the reload."""
        msg = "the reload of the entry failed"
        raise OSError(msg)


def _setup(hass: HomeAssistant) -> tuple[ConfigEntry, LernTauschCoordinator]:
    """Store the state, register the accounts, one entry and every service."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    hass.auth.async_add_user(User("u-admin", name="Parent", is_admin=True))
    hass.auth.async_add_user(User("u-c1", name="Ada"))
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    register_services(hass)
    return entry, coordinator


def _call(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, object],
    user_id: str | None = "u-admin",
) -> Any:
    """Run an action as ``user_id`` and return its response."""
    return asyncio.run(
        hass.services.async_call(
            DOMAIN,
            name,
            payload,
            blocking=True,
            context=Context(user_id=user_id),
            return_response=True,
        )
    )


def _task_ids(entry: ConfigEntry) -> set[str]:
    """Return the ids of the entry's task subentries."""
    return {str(sub.unique_id) for sub in subentries_of(entry, TASK_SUBENTRY_TYPE)}


def test_the_actions_answer_with_a_response() -> None:
    """The export is read-only (ONLY), the import answers with a summary (OPTIONAL)."""
    hass = HomeAssistant()
    _setup(hass)
    expect(
        hass.services.supports_response(DOMAIN, SERVICE_EXPORT_TASKS) is SupportsResponse.ONLY,
        "export: ONLY",
    )
    expect(
        hass.services.supports_response(DOMAIN, SERVICE_IMPORT_TASKS)
        is SupportsResponse.OPTIONAL,
        "import: OPTIONAL",
    )


def test_the_import_writes_one_subentry_per_task() -> None:
    """A cloze note becomes one task subentry per gap; the coordinator sees them."""
    hass = HomeAssistant()
    entry, coordinator = _setup(hass)
    summary = _call(hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT)})
    expected = {"rechnen-7x8", "staedte-de-c1", "staedte-de-c2"}
    expect(_task_ids(entry) == expected, "three task subentries")
    expect(summary["created"] == sorted(expected), "the summary names them")
    expect(
        {task.task_id for task in coordinator.state.tasks} >= expected,
        "the reload put them into the state",
    )


def test_a_second_import_updates_and_never_deletes() -> None:
    """Merge semantics: the same ids are updated, other tasks stay."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"kind": "math", "payload": {"question": "1 + 1 = ?", "target": 2}},
            TASK_SUBENTRY_TYPE,
            "1 + 1 = ?",
            unique_id="eigene",
        ),
    )
    _call(hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT)})
    summary = _call(hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT)})
    expect(summary["created"] == [], "nothing new the second time")
    expect(len(summary["updated"]) == 3, "the three tasks were updated")
    expect("eigene" in _task_ids(entry), "the hand-made task stays")


def test_dry_run_checks_without_writing() -> None:
    """``dry_run`` reports what would happen and writes nothing."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    summary = _call(
        hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT), "dry_run": True}
    )
    expect(summary["dry_run"] is True, "the summary says so")
    expect(len(summary["created"]) == 3, "three tasks would be created")
    expect(_task_ids(entry) == set(), "nothing was written")


def test_an_ambiguous_document_is_refused_as_a_whole() -> None:
    """One task without a unique solution: nothing is written, every problem named."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    document = dict(DOCUMENT)
    document["notes"] = [
        *DOCUMENT["notes"],
        {"id": "frei", "type": "text", "question": "Was ist Liebe?",
         "answers": ["ein starkes Gefühl der Zuneigung"]},
    ]
    with pytest.raises(ServiceValidationError, match="more than 4 words"):
        _call(hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(document)})
    expect(_task_ids(entry) == set(), "nothing was written")


def test_a_failing_reload_rolls_the_import_back() -> None:
    """The written subentries come back off when the reload fails."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.data[DOMAIN]["eid"] = _BrokenCoordinator(hass)
    with pytest.raises(ServiceValidationError, match="importing the tasks"):
        _call(hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT)})
    expect(_task_ids(entry) == set(), "rolled back")


def test_export_and_import_round_trip_through_the_table() -> None:
    """The CSV form of the export imports into a fresh entry as the same tasks."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    _call(hass, SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT)})
    exported = _call(hass, SERVICE_EXPORT_TASKS, {"format": "csv", "deck": "Test"})
    expect(exported["skipped"] == [], "nothing skipped")
    expect(len(exported["document"]["notes"]) == 3, "three notes")
    table = exported["csv"]
    expect(table.startswith("#separator:Semicolon\n#deck:Test\n"), "Anki-style headers")
    for sub in subentries_of(entry, TASK_SUBENTRY_TYPE):
        remove_item(hass, entry, TASK_SUBENTRY_TYPE, sub.unique_id)
    summary = _call(hass, SERVICE_IMPORT_TASKS, {"document": table})
    expect(len(summary["created"]) == 3, "the table re-imports")


def test_a_child_may_neither_export_nor_import_tasks() -> None:
    """The tasks carry their solutions: parents only."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    for name, payload in (
        (SERVICE_EXPORT_TASKS, {}),
        (SERVICE_IMPORT_TASKS, {"document": json.dumps(DOCUMENT)}),
    ):
        with pytest.raises(ServiceValidationError, match="requires the parent"):
            _call(hass, name, payload, "u-c1")
    expect(_task_ids(entry) == set(), "nothing was written")


def test_the_schema_refuses_a_bad_switch_and_format() -> None:
    """``dry_run`` is a boolean and ``format`` one of json/csv."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="dry_run"):
        _call(hass, SERVICE_IMPORT_TASKS, {"document": "{}", "dry_run": "ja"})
    with pytest.raises(ServiceValidationError, match="format"):
        _call(hass, SERVICE_EXPORT_TASKS, {"format": "apkg"})

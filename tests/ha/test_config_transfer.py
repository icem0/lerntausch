"""
Tests for the import and the export of the entry's configuration (**AP22**).

The two actions are the surface of the pair: ``lerntausch_export_config``
returns the configuration of an entry as a document, ``lerntausch_import_config``
writes such a document into the entry's config subentries. These tests drive
the registered services the way the actions UI does -- through the fake
``hass.services`` registry of ``conftest.py`` with a ``Context`` that names the
calling account -- so the schema of the call, the rights gate and the write are
pinned at once.

What they pin:

* a **parent** may export and import, a **child** may do neither: the
  configuration of a family is the parents' business,
* the export carries the **configuration** -- the children, the tasks and the
  rules -- and none of the runtime data,
* the import writes **real subentries** (``entry.get_subentries_of_type``) and
  the coordinator sees them after the reload,
* a document that names a task nobody knows is **refused**, and nothing is
  written,
* a failing reload rolls the writes back: the entry stays as it was,
* the **response** of the two actions is pinned in
  ``tests/ha/test_service_response.py``.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Child,
    State,
)
from custom_components.lerntausch.services import (
    SERVICE_EXPORT_CONFIG,
    SERVICE_IMPORT_CONFIG,
    register_services,
)
from custom_components.lerntausch.storage import async_save_state

STATE = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
CHILD_DATA = {
    "name": "Ada",
    "ha_user_id": "u-c1",
    "birth_year": 2015,
    "school_type": "gymnasium",
}
TASK_DATA = {"kind": "math", "payload": {"question": "7 + 4 = ?", "target": 11}}
RULE_DATA = {
    "privilege": "garden",
    "task_ids": ["math-7-4"],
    "max_attempts": 3,
    "expiry_minutes": 45,
    "lockout_minutes": 20,
    "require_approval": True,
}
DOCUMENT = {
    "format": "lerntausch.config",
    "version": 1,
    "children": [
        {
            "child_id": "c1",
            "name": "Ada",
            "ha_user_id": "u-c1",
            "birth_year": 2015,
            "school_type": "gymnasium",
        },
    ],
    "tasks": [{"task_id": "math-7-4", "kind": "math", "payload": TASK_DATA["payload"]}],
    "rules": [
        {
            "rule_id": "garden",
            "privilege": "garden",
            "task_ids": ["math-7-4"],
            "max_attempts": 3,
            "expiry_minutes": 45,
            "lockout_minutes": 20,
            "require_approval": True,
        },
    ],
}


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


class _BrokenCoordinator(LernTauschCoordinator):
    """A coordinator whose reload fails: the stand-in for a broken storage layer."""

    async def async_update(self, entry: ConfigEntry | None = None) -> None:
        """Refuse the reload (the storage layer below the entry is gone)."""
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
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(CHILD_DATA, CHILD_SUBENTRY_TYPE, "Ada", unique_id="c1"),
    )
    register_services(hass)
    return entry, coordinator


def _call(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, object],
    user_id: str | None = "u-admin",
    response: bool = False,
) -> object:
    """
    Run an action as the account ``user_id`` (the system context without one).

    ``response=True`` asks the action for its response, the way a caller does:
    core hands a response only to a caller that asks for it, and only when the
    call waits for the handler (``blocking=True``).
    """
    return asyncio.run(
        hass.services.async_call(
            DOMAIN,
            name,
            payload,
            blocking=True,
            context=Context(user_id=user_id),
            return_response=response,
        )
    )


def _export(hass: HomeAssistant, payload: dict[str, object] | None = None) -> dict[str, Any]:
    """Ask the export for its response and return the document it answers with."""
    answer = _call(hass, SERVICE_EXPORT_CONFIG, payload or {}, response=True)
    expect(isinstance(answer, dict), "the export answers with the document")
    return dict(answer)


def _document_text(document: dict[str, object]) -> str:
    """Return the JSON text of a configuration document."""
    return json.dumps(document)


def test_a_parent_may_export_the_configuration() -> None:
    """The export returns the children, the tasks and the rules of the entry."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(TASK_DATA, TASK_SUBENTRY_TYPE, "7 + 4 = ?", unique_id="math-7-4"),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(RULE_DATA, RULE_SUBENTRY_TYPE, "garden", unique_id="garden"),
    )
    exported = _export(hass)
    expect(exported["format"] == "lerntausch.config", "the document names its format")
    expect(exported["version"] == 1, "the document names its version")
    expect(len(exported["children"]) == 1, "the child is in the document")
    expect(len(exported["tasks"]) == 1, "the task is in the document")
    expect(len(exported["rules"]) == 1, "the rule is in the document")
    expect(exported["children"][0]["name"] == "Ada", "the child carries its name")
    expect(exported["rules"][0]["task_ids"] == ["math-7-4"], "the rule names its task")


def test_the_export_carries_no_runtime_data() -> None:
    """The progress of a child is not part of the configuration."""
    hass = HomeAssistant()
    _setup(hass)
    exported = _export(hass)
    expect(set(exported) == {"format", "version", "children", "tasks", "rules"}, "no runtime half")
    expect("grade" not in exported["children"][0], "the class is derived, not exported")


def test_the_export_may_be_the_flat_csv() -> None:
    """The CSV form is the same content in one table."""
    hass = HomeAssistant()
    _setup(hass)
    exported = _export(hass, {"format": "csv"})
    lines = str(exported["csv"]).splitlines()
    expect(lines[0].startswith("record,id,name"), "the CSV form starts with its header row")
    expect(lines[1].startswith("child,c1,Ada"), "the child is the first row")


def test_a_child_may_neither_export_nor_import() -> None:
    """The configuration of a family is the parents' business."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    for name, payload, response in (
        (SERVICE_EXPORT_CONFIG, {}, True),
        (SERVICE_IMPORT_CONFIG, {"document": _document_text(DOCUMENT)}, False),
    ):
        with pytest.raises(ServiceValidationError, match="requires the parent"):
            _call(hass, name, payload, "u-c1", response=response)
    expect(
        not entry.get_subentries_of_type(TASK_SUBENTRY_TYPE),
        "the refused import left the entry alone",
    )


def test_an_automation_may_export_and_import() -> None:
    """A system context is let through, like every other action."""
    hass = HomeAssistant()
    _setup(hass)
    document = _call(hass, SERVICE_EXPORT_CONFIG, {}, None, response=True)
    expect(isinstance(document, dict), "the system context may export")
    text = _document_text(DOCUMENT)
    summary = _call(hass, SERVICE_IMPORT_CONFIG, {"document": text}, None, response=True)
    expect(isinstance(summary, dict), "the system context may import")


def test_the_import_creates_real_subentries() -> None:
    """The import writes the config subentries of the entry, not a state."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    text = _document_text(DOCUMENT)
    summary = _call(hass, SERVICE_IMPORT_CONFIG, {"document": text}, response=True)
    expect(isinstance(summary, dict), "the import answers with a summary")
    tasks = entry.get_subentries_of_type(TASK_SUBENTRY_TYPE)
    rules = entry.get_subentries_of_type(RULE_SUBENTRY_TYPE)
    expect(len(tasks) == 1, "the task became a task subentry")
    expect(str(tasks[0].unique_id) == "math-7-4", "the subentry carries the task id")
    expect(len(rules) == 1, "the rule became a rule subentry")
    expect(str(rules[0].unique_id) == "garden", "the subentry carries the rule id")
    expect(dict(rules[0].data)["privilege"] == "garden", "the subentry carries the privilege")


def test_the_coordinator_sees_the_imported_configuration() -> None:
    """The reload of the import makes the configuration part of the state."""
    hass = HomeAssistant()
    _entry, coordinator = _setup(hass)
    _call(hass, SERVICE_IMPORT_CONFIG, {"document": _document_text(DOCUMENT)})
    expect(
        tuple(task.task_id for task in coordinator.state.tasks) == ("math-7-4",),
        "the coordinator sees the imported task",
    )
    expect(
        tuple(rule.rule_id for rule in coordinator.state.rules) == ("garden",),
        "the coordinator sees the imported rule",
    )
    expect(
        coordinator.state.children[0].name == "Ada",
        "the coordinator sees the imported child",
    )
    expect(
        coordinator.state.children[0].grade == 6,
        "the class of the child follows the birth year",
    )


def test_the_import_updates_a_subentry_that_is_already_there() -> None:
    """A subentry the document names is updated, not duplicated."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"kind": "math", "payload": {"question": "old", "target": 1}},
            TASK_SUBENTRY_TYPE,
            "old",
            unique_id="math-7-4",
        ),
    )
    _call(hass, SERVICE_IMPORT_CONFIG, {"document": _document_text(DOCUMENT)})
    tasks = entry.get_subentries_of_type(TASK_SUBENTRY_TYPE)
    expect(len(tasks) == 1, "the task came in once")
    expect(dict(tasks[0].data)["payload"]["question"] == "7 + 4 = ?", "the payload was updated")


def test_a_document_naming_an_unknown_task_is_refused() -> None:
    """A dangling reference is refused, and nothing is written."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    document = json.loads(_document_text(DOCUMENT))
    document["rules"][0]["task_ids"] = ["math-unknown"]
    with pytest.raises(ServiceValidationError, match="unknown task id"):
        _call(hass, SERVICE_IMPORT_CONFIG, {"document": _document_text(document)})
    expect(
        not entry.get_subentries_of_type(TASK_SUBENTRY_TYPE),
        "nothing was written before the refusal",
    )


def test_a_malformed_document_is_refused() -> None:
    """A document that does not make sense is refused as a whole."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    with pytest.raises(ServiceValidationError, match="invalid JSON"):
        _call(hass, SERVICE_IMPORT_CONFIG, {"document": "{not json"})
    expect(
        not entry.get_subentries_of_type(TASK_SUBENTRY_TYPE),
        "nothing was written before the refusal",
    )


def test_a_failing_reload_rolls_the_import_back() -> None:
    """A configuration the runtime never saw is worse than none."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.data[DOMAIN]["eid"] = _BrokenCoordinator(hass)
    with pytest.raises(ServiceValidationError, match="importing the configuration"):
        _call(hass, SERVICE_IMPORT_CONFIG, {"document": _document_text(DOCUMENT)})
    expect(
        not entry.get_subentries_of_type(TASK_SUBENTRY_TYPE),
        "the written subentries came back off",
    )
    expect(
        not entry.get_subentries_of_type(RULE_SUBENTRY_TYPE),
        "the written subentries came back off",
    )


def test_the_export_and_the_import_round_trip() -> None:
    """Export, import into a second entry, export again: the same document."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(TASK_DATA, TASK_SUBENTRY_TYPE, "7 + 4 = ?", unique_id="math-7-4"),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(RULE_DATA, RULE_SUBENTRY_TYPE, "garden", unique_id="garden"),
    )
    exported = json.dumps(_export(hass))

    other = ConfigEntry("eid2", {"title": "Familie 2"})
    asyncio.run(hass.config_entries.async_add(other))
    hass.data[DOMAIN]["eid2"] = hass.data[DOMAIN]["eid"]
    _call(hass, SERVICE_IMPORT_CONFIG, {"document": exported, "config_entry_id": "eid2"})
    again = _export(hass, {"config_entry_id": "eid2"})
    expect(again == json.loads(exported), "the second export is the same document")


def test_the_csv_form_travels_through_the_same_import() -> None:
    """The flat form is imported by the same action as the canonical one."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(TASK_DATA, TASK_SUBENTRY_TYPE, "7 + 4 = ?", unique_id="math-7-4"),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(RULE_DATA, RULE_SUBENTRY_TYPE, "garden", unique_id="garden"),
    )
    exported = str(_export(hass, {"format": "csv"})["csv"])
    expect(exported.splitlines()[0].startswith("record,id,name"), "the flat form")

    other = ConfigEntry("eid2", {"title": "Familie 2"})
    asyncio.run(hass.config_entries.async_add(other))
    hass.data[DOMAIN]["eid2"] = hass.data[DOMAIN]["eid"]
    _call(hass, SERVICE_IMPORT_CONFIG, {"document": exported, "config_entry_id": "eid2"})
    expect(len(other.get_subentries_of_type(CHILD_SUBENTRY_TYPE)) == 1, "the child came in")
    expect(len(other.get_subentries_of_type(TASK_SUBENTRY_TYPE)) == 1, "the task came in")
    expect(len(other.get_subentries_of_type(RULE_SUBENTRY_TYPE)) == 1, "the rule came in")


def test_the_notify_target_of_a_child_is_not_exported() -> None:
    """A notify service of this installation does not travel with the document."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_update_subentry(
        entry,
        entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE)[0],
        data={**CHILD_DATA, "notify_service": "mobile_app_ada_tablet"},
    )
    exported = _export(hass)
    expect("notify_service" not in exported["children"][0], "the target stays at home")

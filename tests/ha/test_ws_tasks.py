"""
The task exchange over the WebSocket API, the way the config panel uses it (AP81).

``lerntausch/export_tasks`` and ``lerntausch/import_tasks`` answer what the two
actions answer -- the same validation, the same merge -- and both are
parent-only.
"""

from __future__ import annotations

import asyncio
import json
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import TASK_SUBENTRY_TYPE, Child, State
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_EXPORT_TASKS,
    CMD_IMPORT_TASKS,
    COMMANDS,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

STATE = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
ADMIN = User("u-admin", name="Parent", is_admin=True)
ADA = User("u-c1", name="Ada")
DOCUMENT = json.dumps(
    {
        "format": "lerntausch.tasks",
        "version": 1,
        "notes": [
            {"id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56},
        ],
    }
)
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _setup() -> tuple[HomeAssistant, ConfigEntry]:
    """One entry with Ada, the accounts, the actions and the commands."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA):
        hass.auth.async_add_user(user)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    register_services(hass)
    register_commands(hass)
    return hass, entry


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> object:
    """Dispatch one message over a connection of ``user``."""
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _task_ids(entry: ConfigEntry) -> set[str]:
    return {str(s.unique_id) for s in subentries_of(entry, TASK_SUBENTRY_TYPE)}


def test_the_commands_are_registered() -> None:
    """Both commands are documented commands."""
    expect({CMD_EXPORT_TASKS, CMD_IMPORT_TASKS} <= set(COMMANDS), "documented")


def test_a_dry_run_checks_and_writes_nothing() -> None:
    """``dry_run`` answers the summary and leaves the entry alone."""
    hass, entry = _setup()
    result = _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=DOCUMENT, dry_run=True)
    expect(result["created"] == ["rechnen-7x8"], f"the summary: {result}")
    expect(result["dry_run"] is True, "it was a dry run")
    expect(_task_ids(entry) == set(), "nothing written")


def test_the_import_writes_and_the_export_returns_it() -> None:
    """A parent imports a document and exports it again, as JSON and CSV."""
    hass, entry = _setup()
    result = _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=DOCUMENT)
    expect(result["tasks"] == 1, f"one task: {result}")
    expect(_task_ids(entry) == {"rechnen-7x8"}, "the subentry exists")
    exported = _ws(hass, ADMIN, CMD_EXPORT_TASKS)
    notes = exported["document"]["notes"]
    expect([note["id"] for note in notes] == ["rechnen-7x8"], f"exported: {notes}")
    table = _ws(hass, ADMIN, CMD_EXPORT_TASKS, format="csv")
    expect("rechnen-7x8" in table["csv"], "the table form is there")


def test_a_broken_document_is_refused_with_its_problems() -> None:
    """The panel shows the problems of a refused document."""
    hass, entry = _setup()
    with pytest.raises(ServiceValidationError):
        _ws(hass, ADMIN, CMD_IMPORT_TASKS, document="{ kein json")
    expect(_task_ids(entry) == set(), "nothing written")


@pytest.mark.parametrize("command", [CMD_EXPORT_TASKS, CMD_IMPORT_TASKS])
def test_a_child_is_refused(command: str) -> None:
    """Neither command is open to a child."""
    hass, entry = _setup()
    fields = {"document": DOCUMENT} if command == CMD_IMPORT_TASKS else {}
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ADA, command, **fields)
    expect(_task_ids(entry) == set(), "nothing written")

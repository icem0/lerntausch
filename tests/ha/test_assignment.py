"""
The assignment of v0.16.0: only task sets assign, children keep exceptions.

Pinned here: the one-time migration keeps what every child got (tasks in no set
go to "Allgemein" for everybody, the child filters become exceptions), the
two switches of a set (all children, match the class) travel over the panel's
command, and the child's plan (exceptions, generated calculations) is written
by ``lerntausch/save_child_plan``.
"""

from __future__ import annotations

import asyncio
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.assignment_migration import (
    ASSIGNMENT_VERSION_KEY,
    child_exceptions,
    migrate_assignment,
)
from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    TASK_SET_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
)
from custom_components.lerntausch.websocket_api import (
    CMD_GET_CONFIG,
    CMD_SAVE_CHILD_PLAN,
    CMD_SAVE_TASK_SET,
    COMMANDS,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

ADMIN = User("u-admin", name="Parent", is_admin=True)
ANNA_USER = User("u-anna", name="Anna")
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _add(hass: HomeAssistant, entry: ConfigEntry, kind: str, uid: str, data: dict) -> None:
    hass.config_entries.async_add_subentry(entry, ConfigSubentry(data, kind, uid, unique_id=uid))


def _task(n: int) -> dict[str, object]:
    return {"kind": "math", "payload": {"question": f"{n} + {n} = ?", "target": n + n}}


def _child(name: str, user: str, **extra: object) -> dict[str, object]:
    return {"name": name, "ha_user_id": user, "birth_year": 2018, "school_type": "gymnasium",
            **extra}


def _entry(hass: HomeAssistant, **anna: object) -> ConfigEntry:
    entry = ConfigEntry("eid", {})
    entry.title = "Familie"
    asyncio.run(hass.config_entries.async_add(entry))
    _add(hass, entry, CHILD_SUBENTRY_TYPE, "anna", _child("Anna", "u-anna", **anna))
    _add(hass, entry, CHILD_SUBENTRY_TYPE, "ben", _child("Ben", "u-ben"))
    for n in (1, 2, 3):
        _add(hass, entry, TASK_SUBENTRY_TYPE, f"t{n}", _task(n))
    return entry


def _sets(entry: ConfigEntry) -> dict[str, dict[str, object]]:
    return {str(one.unique_id): dict(one.data)
            for one in subentries_of(entry, TASK_SET_SUBENTRY_TYPE)}


def _child_data(entry: ConfigEntry, child_id: str) -> dict[str, object]:
    for one in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        if one.unique_id == child_id:
            return dict(one.data)
    raise AssertionError(child_id)


def test_the_migration_puts_free_tasks_into_allgemein_for_everybody() -> None:
    """Tasks in no set go to "Allgemein"; an old set without children reaches all."""
    hass = HomeAssistant()
    entry = _entry(hass)
    _add(hass, entry, TASK_SET_SUBENTRY_TYPE, "satz-alt", {"name": "Alt", "task_ids": ["t1"]})
    expect(migrate_assignment(hass, entry), "something was written")
    sets = _sets(entry)
    expect(sets["satz-alt"]["all_children"] is True, f"the old set: {sets['satz-alt']}")
    expect(sets["satz-allgemein"]["task_ids"] == ["t2", "t3"], f"Allgemein: {sets}")
    expect(sets["satz-allgemein"]["all_children"] is True, "for every child")
    expect(entry.data[ASSIGNMENT_VERSION_KEY] == 2, "marked")
    expect(not migrate_assignment(hass, entry), "a second run does nothing")


def test_the_migration_turns_the_filters_into_exceptions() -> None:
    """A whitelist hides everything else; the whitelist itself is gone."""
    hass = HomeAssistant()
    entry = _entry(hass, allowed_task_ids=["t1"], blocked_task_ids=["t9"])
    migrate_assignment(hass, entry)
    anna = _child_data(entry, "anna")
    expect(anna["blocked_task_ids"] == ["t9", "t2", "t3"], f"exceptions: {anna}")
    expect("allowed_task_ids" not in anna, "the whitelist left")
    expect("blocked_task_ids" not in _child_data(entry, "ben"), "Ben had no filters")


def test_child_exceptions_reads_topics() -> None:
    """A blocked topic hides the catalog tasks of that topic; no filters, no change."""
    expect(child_exceptions({}, ["t1"]) is None, "nothing to migrate")
    expect(child_exceptions({"blocked_topics": ["nope"]}, ["t1"]) == [], "no task has it")


def _ready() -> tuple[HomeAssistant, ConfigEntry, LernTauschCoordinator]:
    hass = HomeAssistant()
    entry = _entry(hass)
    migrate_assignment(hass, entry)
    for user in (ADMIN, ANNA_USER):
        hass.auth.async_add_user(user)
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update(entry))
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_commands(hass)
    return hass, entry, coordinator


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> dict[str, object]:
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _offered(hass: HomeAssistant) -> dict[str, dict[str, object]]:
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    return {child["child_id"]: child for child in config["children"]}


def test_the_child_plan_hides_and_shows_tasks() -> None:
    """An exception hides a task for one child; shown again, it is back."""
    hass, entry, _coordinator = _ready()
    expect(CMD_SAVE_CHILD_PLAN in COMMANDS, "listed")
    answer = _ws(hass, ADMIN, CMD_SAVE_CHILD_PLAN, child_id="anna", hide_task_ids=["t1"],
                 generate_math=False)
    expected = {"child_id": "anna", "exceptions": ["t1"], "generate_math": False}
    expect(answer == expected, f"{answer}")
    anna = _offered(hass)["anna"]
    expect("t1" not in anna["task_ids"] and anna["exceptions"] == ["t1"], f"hidden: {anna}")
    expect(anna["generate_math"] is False, "the switch is off")
    expect("t1" in _offered(hass)["ben"]["task_ids"], "Ben still gets it")
    _ws(hass, ADMIN, CMD_SAVE_CHILD_PLAN, child_id="anna", show_task_ids=["t1"],
        generate_math=True)
    anna = _offered(hass)["anna"]
    expect("t1" in anna["task_ids"] and anna["generate_math"] is True, f"back: {anna}")
    expect("generate_math" not in _child_data(entry, "anna"), "the default is not stored")


def test_the_child_plan_refuses_unknowns_and_children() -> None:
    """An unknown child or task is refused; a child may not call it."""
    hass, _entry_, _coordinator = _ready()
    for fields in ({"child_id": "zoe"}, {"child_id": "anna", "hide_task_ids": ["nope"]}):
        with pytest.raises(ServiceValidationError):
            _ws(hass, ADMIN, CMD_SAVE_CHILD_PLAN, **fields)
    with pytest.raises(PermissionsRequired):
        _ws(hass, ANNA_USER, CMD_SAVE_CHILD_PLAN, child_id="anna", generate_math=False)


def test_the_set_switches_travel_over_the_command() -> None:
    """Untick "all children" and Ben loses the set; the class switch is stored."""
    hass, entry, _coordinator = _ready()
    _ws(hass, ADMIN, CMD_SAVE_TASK_SET, set_id="satz-allgemein", all_children=False,
        child_ids=["anna"], match_grade=False)
    data = _sets(entry)["satz-allgemein"]
    expect(data["all_children"] is False and data["match_grade"] is False, f"stored: {data}")
    offered = _offered(hass)
    expect(offered["ben"]["task_ids"] == [] and offered["ben"]["set_task_ids"] == [],
           f"Ben: {offered['ben']}")
    expect(offered["anna"]["set_task_ids"] == ["t1", "t2", "t3"], f"Anna: {offered['anna']}")
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    record = config["task_sets"][0]
    expect(record["all_children"] is False and record["match_grade"] is False, f"{record}")

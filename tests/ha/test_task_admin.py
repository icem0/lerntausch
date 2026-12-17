"""
The task management of the panel: deleting tasks and keeping task sets.

The three commands ``lerntausch/delete_tasks``, ``lerntausch/save_task_set``
and ``lerntausch/delete_task_set`` are parent-only, write through core's
subentry API and leave no reference to a deleted task behind. The import and
the export know the sets, and the panel's document says who gets what.
"""

from __future__ import annotations

import asyncio
import json
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    RULE_SUBENTRY_TYPE,
    TASK_SET_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Challenge,
    Child,
    State,
    TaskResult,
)
from custom_components.lerntausch.logic.exercises import EXERCISE_SUBENTRY_TYPE
from custom_components.lerntausch.logic.generators import generate_math_task
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_DELETE_TASK_SET,
    CMD_DELETE_TASKS,
    CMD_EXPORT_TASKS,
    CMD_GET_CONFIG,
    CMD_IMPORT_TASKS,
    CMD_SAVE_TASK_SET,
    COMMANDS,
    register_commands,
)
from custom_components.lerntausch.ws_exercises import CMD_SAVE_EXERCISE
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

STATE = State(
    children=(
        Child(child_id="anna", name="Anna", grade=3, ha_user_id="u-anna"),
        Child(child_id="ben", name="Ben", grade=3, ha_user_id="u-ben"),
    )
)
ADMIN = User("u-admin", name="Parent", is_admin=True)
ANNA = User("u-anna", name="Anna")
NOTES = [
    {"id": f"rechnen-{n}", "type": "number", "question": f"{n} · 2 = ?", "answer": n * 2}
    for n in (1, 2, 3)
]
DOCUMENT = json.dumps({"format": "lerntausch.tasks", "version": 1, "notes": NOTES})
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _setup() -> tuple[HomeAssistant, ConfigEntry, LernTauschCoordinator]:
    """One entry with Anna and Ben, three tasks, the actions and the commands."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ANNA):
        hass.auth.async_add_user(user)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    register_services(hass)
    register_commands(hass)
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=DOCUMENT)
    return hass, entry, coordinator


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> dict[str, object]:
    """Dispatch one message over a connection of ``user``."""
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _ids(entry: ConfigEntry, subentry_type: str) -> set[str]:
    return {str(s.unique_id) for s in subentries_of(entry, subentry_type)}


def _add_rule(hass: HomeAssistant, entry: ConfigEntry, rule_id: str, task_ids: list[str]) -> None:
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"privilege": rule_id, "task_ids": task_ids},
            RULE_SUBENTRY_TYPE,
            rule_id,
            unique_id=rule_id,
        ),
    )


def test_the_commands_are_registered() -> None:
    """All three are documented commands."""
    expect({CMD_DELETE_TASKS, CMD_SAVE_TASK_SET, CMD_DELETE_TASK_SET} <= set(COMMANDS), "listed")


def test_deleting_tasks_removes_every_reference() -> None:
    """Tasks, the rule that names only them, and the set membership go together."""
    hass, entry, coordinator = _setup()
    _add_rule(hass, entry, "tv", ["rechnen-1"])
    _add_rule(hass, entry, "garten", ["rechnen-1", "rechnen-3"])
    saved = _ws(hass, ADMIN, CMD_SAVE_TASK_SET, name="Mathe", task_ids=["rechnen-1", "rechnen-2"])
    result = _ws(hass, ADMIN, CMD_DELETE_TASKS, task_ids=["rechnen-1", "rechnen-2"])
    expect(result["deleted"] == ["rechnen-1", "rechnen-2"], f"answer: {result}")
    expect(result["rules_removed"] == ["tv"] and result["rules_updated"] == ["garten"], f"{result}")
    expect(_ids(entry, TASK_SUBENTRY_TYPE) == {"rechnen-3"}, "one task is left")
    expect(_ids(entry, RULE_SUBENTRY_TYPE) == {"garten"}, "the empty rule is gone")
    sets = {one.set_id: one for one in coordinator.state.task_sets}
    expect(sets[str(saved["set_id"])].task_ids == (), "the set forgot them")
    expect(sets["satz-allgemein"].task_ids == ("rechnen-3",), "so did Allgemein")
    expect({t.task_id for t in coordinator.state.tasks} == {"rechnen-3"}, "the state follows")


def test_an_unknown_task_is_refused_and_nothing_is_deleted() -> None:
    """One wrong id refuses the whole call."""
    hass, entry, _coordinator = _setup()
    with pytest.raises(ServiceValidationError, match="nope"):
        _ws(hass, ADMIN, CMD_DELETE_TASKS, task_ids=["rechnen-1", "nope"])
    expect(len(_ids(entry, TASK_SUBENTRY_TYPE)) == 3, "nothing deleted")


def test_deleting_a_task_forgets_it_in_the_exercises() -> None:
    """An exercise keeps the tasks that are there; one without any falls back."""
    hass, entry, _coordinator = _setup()
    _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="Mathe", source="tasks",
        task_ids=["rechnen-1", "rechnen-2"], count=2, required=1, all_children=True)
    result = _ws(hass, ADMIN, CMD_DELETE_TASKS, task_ids=["rechnen-1"])
    expect(result["exercises_updated"] == ["uebung-mathe"], f"answer: {result}")
    exercises = {
        one.unique_id: dict(one.data)
        for one in subentries_of(entry, EXERCISE_SUBENTRY_TYPE)
    }
    expect(exercises["uebung-mathe"]["task_ids"] == ["rechnen-2"], f"{exercises}")
    _ws(hass, ADMIN, CMD_DELETE_TASKS, task_ids=["rechnen-2"])
    exercises = {
        one.unique_id: dict(one.data)
        for one in subentries_of(entry, EXERCISE_SUBENTRY_TYPE)
    }
    expect(exercises["uebung-mathe"]["source"] == "filter", f"it falls back: {exercises}")
    expect(exercises["uebung-mathe"]["task_ids"] == [], f"{exercises}")
    expect(exercises["uebung-mathe"]["name"] == "Mathe", "the exercise stays")


@pytest.mark.parametrize(
    ("command", "fields"),
    [
        (CMD_DELETE_TASKS, {"task_ids": ["rechnen-1"]}),
        (CMD_SAVE_TASK_SET, {"name": "Mathe"}),
        (CMD_DELETE_TASK_SET, {"set_id": "mathe"}),
    ],
)
def test_a_child_is_refused(command: str, fields: dict[str, object]) -> None:
    """None of the commands is open to a child."""
    hass, entry, _coordinator = _setup()
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ANNA, command, **fields)
    expect(len(_ids(entry, TASK_SUBENTRY_TYPE)) == 3, "nothing deleted")
    expect(_ids(entry, TASK_SET_SUBENTRY_TYPE) == {"satz-allgemein"}, "nothing created")


def test_a_set_assigns_its_tasks_to_its_children() -> None:
    """Only the ticked children get a set's tasks; a task in no set reaches nobody."""
    hass, entry, coordinator = _setup()
    expect(_ids(entry, TASK_SET_SUBENTRY_TYPE) == {"satz-allgemein"}, "the import used Allgemein")
    _ws(hass, ADMIN, CMD_SAVE_TASK_SET, set_id="satz-allgemein", remove_task_ids=["rechnen-3"])
    saved = _ws(hass, ADMIN, CMD_SAVE_TASK_SET, name="Anna Mathe", child_ids=["anna"])
    set_id = str(saved["set_id"])
    _ws(hass, ADMIN, CMD_SAVE_TASK_SET, set_id=set_id, add_task_ids=["rechnen-3"])
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    offered = {child["child_id"]: child["task_ids"] for child in config["children"]}
    expect(set(offered["anna"]) == {"rechnen-1", "rechnen-2", "rechnen-3"}, f"Anna: {offered}")
    expect(set(offered["ben"]) == {"rechnen-1", "rechnen-2"}, f"Ben: Allgemein only: {offered}")
    names = {one["name"] for one in config["task_sets"]}
    expect(names == {"Allgemein", "Anna Mathe"}, f"the panel lists the sets: {names}")
    sets = {task["task_id"]: task["sets"] for task in config["tasks"]}
    expect(sets["rechnen-3"] == [set_id], f"membership: {sets}")
    _ws(hass, ADMIN, CMD_SAVE_TASK_SET, set_id=set_id, remove_task_ids=["rechnen-3"])
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    offered = {child["child_id"]: child["task_ids"] for child in config["children"]}
    expect("rechnen-3" not in offered["anna"], f"in no set: nobody gets it: {offered}")
    _ws(hass, ADMIN, CMD_SAVE_TASK_SET, set_id="satz-allgemein", enabled=False)
    sets_now = {one.set_id: one for one in coordinator.state.task_sets}
    expect(not sets_now["satz-allgemein"].enabled, "switched off")
    _ws(hass, ADMIN, CMD_DELETE_TASK_SET, set_id=set_id)
    expect(_ids(entry, TASK_SET_SUBENTRY_TYPE) == {"satz-allgemein"}, "the set is gone")
    expect(len(_ids(entry, TASK_SUBENTRY_TYPE)) == 3, "its tasks stay")


def test_a_set_may_not_name_what_the_entry_does_not_know() -> None:
    """An unknown child or task, a missing name or an unknown set id is refused."""
    hass, entry, _coordinator = _setup()
    for fields in ({"name": "X", "child_ids": ["zoe"]}, {"name": "X", "task_ids": ["nope"]}, {},
                   {"set_id": "nope", "enabled": False}):
        with pytest.raises(ServiceValidationError):
            _ws(hass, ADMIN, CMD_SAVE_TASK_SET, **fields)
    expect(_ids(entry, TASK_SET_SUBENTRY_TYPE) == {"satz-allgemein"}, "nothing written")


def test_the_import_fills_a_set_and_the_export_reads_one() -> None:
    """A deck becomes a set; a named set wins; the export of a set carries only it."""
    hass, entry, coordinator = _setup()
    deck = json.dumps({"format": "lerntausch.tasks", "version": 1, "deck": "Einmaleins",
                       "notes": NOTES[:1]})
    result = _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=deck)
    expect(result["set_id"] == "satz-einmaleins", f"the deck became a set: {result}")
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=DOCUMENT, set_name="einmaleins")
    sets = {one.set_id: one for one in coordinator.state.task_sets}
    expect(len(sets["satz-einmaleins"].task_ids) == 3, "the same set, found by its name")
    _ws(hass, ADMIN, CMD_SAVE_TASK_SET, set_id="satz-einmaleins", task_ids=["rechnen-2"])
    exported = _ws(hass, ADMIN, CMD_EXPORT_TASKS, set_id="satz-einmaleins")
    document = exported["document"]
    expect([note["id"] for note in document["notes"]] == ["rechnen-2"], f"only the set: {document}")
    expect(document["deck"] == "Einmaleins", "the set's name is the deck")
    with pytest.raises(ServiceValidationError):
        _ws(hass, ADMIN, CMD_EXPORT_TASKS, set_id="nope")
    expect(len(_ids(entry, TASK_SET_SUBENTRY_TYPE)) == 2, "still Allgemein and the deck")


def _with_generated_task(
    entry: ConfigEntry, coordinator: LernTauschCoordinator
) -> str:
    """Give the state a calculation the generator built, kept alive by a result."""
    task = generate_math_task(3, seed=1)
    challenge = Challenge(
        "ch-1", "anna", task, max_attempts=3, expiry_minutes=10,
        issued_at="2026-12-15T08:00:00+00:00",
    )
    result = TaskResult(
        "ch-1", "anna", task.task_id, correct=True, attempts=1, given_answer=task.payload["target"],
        resolved_at="2026-12-15T08:01:00+00:00",
    )
    state = coordinator.state
    coordinator.state = State(
        children=state.children,
        tasks=(*state.tasks, task),
        rules=state.rules,
        challenges=(challenge,),
        results=(result,),
        task_sets=state.task_sets,
    )
    asyncio.run(coordinator.async_save(now=True))
    asyncio.run(coordinator.async_update(entry))
    expect(task.task_id in {t.task_id for t in coordinator.state.tasks}, "the derive keeps it")
    return task.task_id


def test_a_generated_task_is_mathematik_and_can_be_deleted() -> None:
    """A runtime calculation has the Fach math and goes with its challenge and result."""
    hass, entry, coordinator = _setup()
    task_id = _with_generated_task(entry, coordinator)
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    subjects = {task["task_id"]: task["subject"] for task in config["tasks"]}
    expect(subjects[task_id] == "math", f"a calculation is Mathematik: {subjects}")
    result = _ws(hass, ADMIN, CMD_DELETE_TASKS, task_ids=[task_id])
    expect(result["deleted"] == [task_id], f"answer: {result}")
    expect(task_id not in {t.task_id for t in coordinator.state.tasks}, "gone from the state")
    expect(not coordinator.state.challenges and not coordinator.state.results, "runtime pruned")
    expect(len(_ids(entry, TASK_SUBENTRY_TYPE)) == 3, "the configured tasks stay")
    asyncio.run(coordinator.async_update(entry))
    expect(task_id not in {t.task_id for t in coordinator.state.tasks}, "it stays gone")


def test_generated_and_configured_tasks_go_in_one_call() -> None:
    """The multiple choice of the panel mixes both kinds."""
    hass, entry, coordinator = _setup()
    task_id = _with_generated_task(entry, coordinator)
    _ws(hass, ADMIN, CMD_DELETE_TASKS, task_ids=[task_id, "rechnen-1"])
    expect(_ids(entry, TASK_SUBENTRY_TYPE) == {"rechnen-2", "rechnen-3"}, "one subentry gone")
    expect(
        {t.task_id for t in coordinator.state.tasks} == {"rechnen-2", "rechnen-3"},
        "both are gone from the state",
    )

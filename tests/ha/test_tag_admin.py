"""The tag management of the panel: rename, merge and delete tags, parent-only."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from homeassistant.exceptions import ServiceValidationError
from test_task_admin import ADMIN, ANNA, _setup, _ws, expect

from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.logic import TASK_SUBENTRY_TYPE
from custom_components.lerntausch.logic.exercises import EXERCISE_SUBENTRY_TYPE
from custom_components.lerntausch.websocket_api import CMD_GET_CONFIG, CMD_IMPORT_TASKS, COMMANDS
from custom_components.lerntausch.ws_exercises import CMD_SAVE_EXERCISE
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired
from custom_components.lerntausch.ws_task_sets import CMD_MANAGE_TAGS

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

    from custom_components.lerntausch.coordinator import LernTauschCoordinator

NOTES = [
    {"id": "bruch-1", "type": "number", "question": "1/2 + 1/4 = ?", "answer": 0.75,
     "title": "Brüche addieren", "school_type": "realschule",
     "tags": ["Bruchrechnen", "einheiten_umstellen"]},
    {"id": "bruch-2", "type": "number", "question": "1/2 · 1/2 = ?", "answer": 0.25,
     "tags": "Bruchrechnen, Brueche"},
    {"id": "geo-1", "type": "number", "question": "Days in a week?", "answer": 7,
     "tags": ["Brueche"]},
]


def _tags(entry: ConfigEntry) -> dict[str, list[str]]:
    return {
        str(one.unique_id): list(one.data["payload"].get("tags", []))
        for one in subentries_of(entry, TASK_SUBENTRY_TYPE)
    }


def _setup_tags() -> tuple[HomeAssistant, ConfigEntry, LernTauschCoordinator]:
    hass, entry, coordinator = _setup()
    document = json.dumps({"format": "lerntausch.tasks", "version": 1, "notes": NOTES})
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=document)
    return hass, entry, coordinator


def test_the_command_is_listed() -> None:
    """The command is a documented one."""
    expect(CMD_MANAGE_TAGS in COMMANDS, "listed")


def test_title_school_type_and_comma_tags_are_imported() -> None:
    """The config view carries them; a comma-separated text becomes a list."""
    hass, entry, _coordinator = _setup_tags()
    expect(_tags(entry)["bruch-2"] == ["Bruchrechnen", "Brueche"], f"{_tags(entry)}")
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    tasks = {task["task_id"]: task for task in config["tasks"]}
    expect(tasks["bruch-1"]["title"] == "Brüche addieren", f"{tasks['bruch-1']}")
    expect(tasks["bruch-1"]["school_type"] == "realschule", "school type")
    expect(tasks["bruch-1"]["own_tags"] == ["Bruchrechnen", "einheiten_umstellen"], "own tags")
    titles = {str(one.unique_id): one.title for one in subentries_of(entry, TASK_SUBENTRY_TYPE)}
    expect(titles["bruch-1"] == "Brüche addieren", f"the subentry shows the title: {titles}")


def test_rename_merge_and_delete() -> None:
    """Each action rewrites exactly the tasks that carry the tag."""
    hass, entry, _coordinator = _setup_tags()
    result = _ws(hass, ADMIN, CMD_MANAGE_TAGS, action="rename", tags=["Brueche"], target="Brüche")
    expect(result["tasks_updated"] == ["bruch-2", "geo-1"], f"{result}")
    expect(_tags(entry)["geo-1"] == ["Brüche"], f"{_tags(entry)}")
    _ws(hass, ADMIN, CMD_MANAGE_TAGS, action="merge",
                 tags=["Brüche", "einheiten_umstellen"], target="Bruchrechnen")
    expect(_tags(entry)["bruch-1"] == ["Bruchrechnen"], f"merged, no duplicate: {_tags(entry)}")
    expect(_tags(entry)["bruch-2"] == ["Bruchrechnen"], f"{_tags(entry)}")
    _ws(hass, ADMIN, CMD_MANAGE_TAGS, action="delete", tags=["Bruchrechnen"])
    expect(all(not tags for tags in _tags(entry).values()), f"{_tags(entry)}")
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    expect(all(not task["own_tags"] for task in config["tasks"]), "the view follows")


def test_an_exercise_filter_follows_a_rename_and_blocks_a_delete() -> None:
    """A filter by a tag is renamed with it; deleting the tag is refused."""
    hass, entry, _coordinator = _setup_tags()
    _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="Brüche", source="filter",
        filter_tags=["Brueche"], count=1)
    with pytest.raises(ServiceValidationError, match="change the exercise first"):
        _ws(hass, ADMIN, CMD_MANAGE_TAGS, action="delete", tags=["Brueche"])
    expect("Brueche" in _tags(entry)["geo-1"], "nothing written")
    result = _ws(hass, ADMIN, CMD_MANAGE_TAGS, action="rename", tags=["Brueche"], target="Brüche")
    expect(result["exercises_updated"] == ["uebung-brüche"], f"{result}")
    data = next(iter(subentries_of(entry, EXERCISE_SUBENTRY_TYPE))).data
    expect(data["filter_tags"] == ["Brüche"], f"{dict(data)}")


@pytest.mark.parametrize(
    "fields",
    [
        {"action": "rename", "tags": ["Brueche", "Bruchrechnen"], "target": "X"},
        {"action": "rename", "tags": ["Brueche"]},
        {"action": "rename", "tags": ["Brueche"], "target": "two words"},
        {"action": "delete", "tags": []},
        {"action": "explode", "tags": ["Brueche"]},
        {"action": "delete", "tags": ["unknown-tag"]},
    ],
)
def test_wrong_requests_are_refused(fields: dict[str, object]) -> None:
    """Nothing is written for a request that makes no sense."""
    hass, entry, _coordinator = _setup_tags()
    before = _tags(entry)
    with pytest.raises(ServiceValidationError):
        _ws(hass, ADMIN, CMD_MANAGE_TAGS, **fields)
    expect(_tags(entry) == before, "nothing written")


def test_a_child_is_refused() -> None:
    """Tag management is for parents."""
    hass, entry, _coordinator = _setup_tags()
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ANNA, CMD_MANAGE_TAGS, action="delete", tags=["Bruchrechnen"])
    expect("Bruchrechnen" in _tags(entry)["bruch-1"], "nothing written")

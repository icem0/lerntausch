"""
The migration of v1.3.0: the assignment alone says who practises.

Pinned here: an update never gives a child more tasks. A filter exercise both
rules agree on moves to the new rule, any other keeps the old one until the
parent saves its choice of tasks again; the migration runs once.
"""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.exercise_admin import save_exercise
from custom_components.lerntausch.exercise_sets_migration import migrate_exercise_sets
from custom_components.lerntausch.logic.exercise_runs import exercise_candidates
from custom_components.lerntausch.ws_config_view import config_view


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _ready() -> tuple[HomeAssistant, ConfigEntry, LernTauschCoordinator]:
    """Two sets, one of them ticked for Anna only; every exercise is stored the old way."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {})
    asyncio.run(hass.config_entries.async_add(entry))

    def add(kind: str, uid: str, data: dict[str, object]) -> None:
        hass.config_entries.async_add_subentry(
            entry, ConfigSubentry(data, kind, uid, unique_id=uid)
        )

    for uid in ("anna", "ben"):
        add("child", uid, {"name": uid.title(), "ha_user_id": f"u-{uid}", "birth_year": 2018,
                           "school_type": "gymnasium"})
    for uid, subject in (("m1", "math"), ("m2", "math"), ("d1", "german")):
        add("task", uid, {"kind": "math", "payload": {
            "question": f"{uid}?", "target": 1, "subject": subject}})
    add("task_set", "satz-m", {"name": "M", "all_children": False, "child_ids": ["anna"],
                               "task_ids": ["m1", "m2"]})
    add("task_set", "satz-d", {"name": "D", "all_children": True, "task_ids": ["d1"]})
    for name, subject in (("mathe", "math"), ("deutsch", "german")):
        add("exercise", f"uebung-{name}", {
            "name": name, "source": "filter", "filter_subject": subject, "count": 1})
        for child in ("anna", "ben"):
            add("assignment", f"zuteilung-{name}-{child}",
                {"exercise_id": f"uebung-{name}", "child_id": child, "pass_grade": 3})
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update(entry))
    return hass, entry, coordinator


def _counts(coordinator: LernTauschCoordinator) -> dict[str, dict[str, int]]:
    state = coordinator.state
    return {
        one.exercise_id: {
            child.child_id: len(exercise_candidates(state, one, child)) for child in state.children
        }
        for one in state.exercises
    }


def test_an_update_gives_no_child_more_tasks() -> None:
    """German is the same for both children and moves; math reached Anna only and stays."""
    hass, entry, coordinator = _ready()
    before = _counts(coordinator)
    expect(before == {"uebung-mathe": {"anna": 2, "ben": 0},
                      "uebung-deutsch": {"anna": 1, "ben": 1}}, f"{before}")
    expect(migrate_exercise_sets(hass, entry, coordinator.state), "written")
    asyncio.run(coordinator.async_update(entry))
    expect(_counts(coordinator) == before, f"{_counts(coordinator)}")
    legacy = {one.exercise_id: one.legacy_sets for one in coordinator.state.exercises}
    expect(legacy == {"uebung-mathe": True, "uebung-deutsch": False}, f"{legacy}")
    expect(not migrate_exercise_sets(hass, entry, coordinator.state), "once")


def test_saving_the_choice_of_tasks_moves_an_exercise() -> None:
    """A new count alone keeps the old rule; the form, which sends the filters, ends it."""
    hass, entry, coordinator = _ready()
    fields: dict[str, object] = {"exercise_id": "uebung-mathe", "count": 2}
    asyncio.run(save_exercise(hass, entry, coordinator, fields))
    expect(_counts(coordinator)["uebung-mathe"] == {"anna": 2, "ben": 0}, "still the sets")
    fields["filter_subject"] = "math"
    asyncio.run(save_exercise(hass, entry, coordinator, fields))
    expect(_counts(coordinator)["uebung-mathe"] == {"anna": 2, "ben": 2}, "every match")
    stored = {str(one.unique_id): one.data for one in subentries_of(entry, "exercise")}
    expect(stored["uebung-mathe"]["legacy_sets"] is False, "stored")


def test_the_panel_counts_the_tasks_of_the_assigned_exercises() -> None:
    """With exercises, a child's tasks are those its exercises may draw."""
    _hass, _entry, coordinator = _ready()
    children = {one["child_id"]: one for one in config_view(coordinator.state)["children"]}
    expect(children["anna"]["task_ids"] == ["m1", "m2", "d1"], f"{children['anna']}")
    expect(children["ben"]["task_ids"] == ["d1"], f"{children['ben']}")

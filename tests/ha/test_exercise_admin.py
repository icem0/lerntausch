"""
The exercises of the panel (v0.17.0) and the migration of the rules.

Pinned here: a rule becomes a reward, an exercise and an assignment, the
exercise commands are parent-only and write the ``exercise`` record, the
preview counts per child, and the document carries exercises, assignments, runs
and rewards.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.assignment_migration import migrate_assignment
from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Task,
    TaskKind,
)
from custom_components.lerntausch.reward_migration import migrate_rewards
from custom_components.lerntausch.websocket_api import CMD_GET_CONFIG, register_commands
from custom_components.lerntausch.ws_assignments import (
    CMD_DELETE_ASSIGNMENT,
    CMD_SAVE_ASSIGNMENT,
)
from custom_components.lerntausch.ws_exercises import (
    CMD_DELETE_EXERCISE,
    CMD_PREVIEW_EXERCISE,
    CMD_RESET_EXERCISE_RUN,
    CMD_SAVE_EXERCISE,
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


def _entry(hass: HomeAssistant) -> ConfigEntry:
    entry = ConfigEntry("eid", {})
    entry.title = "Familie"
    asyncio.run(hass.config_entries.async_add(entry))
    _add(hass, entry, CHILD_SUBENTRY_TYPE, "anna",
         {"name": "Anna", "ha_user_id": "u-anna", "birth_year": 2018, "school_type": "gymnasium"})
    for n in (1, 2, 3):
        _add(hass, entry, TASK_SUBENTRY_TYPE, f"t{n}",
             {"kind": "math", "payload": {"question": f"{n} + {n} = ?", "target": n + n}})
    return entry


def _data(entry: ConfigEntry, kind: str) -> dict[str, dict[str, object]]:
    return {str(one.unique_id): dict(one.data) for one in subentries_of(entry, kind)}


def test_a_rule_becomes_a_reward_an_exercise_and_an_assignment() -> None:
    """Same name, its tasks as a fixed list, again and again; the rule goes."""
    hass = HomeAssistant()
    entry = _entry(hass)
    _add(hass, entry, RULE_SUBENTRY_TYPE, "tablet",
         {"privilege": "Tablet", "task_ids": ["t1", "t2", "gone"], "max_attempts": 2,
          "expiry_minutes": 30, "lockout_minutes": 5, "require_approval": True})
    expect(migrate_rewards(hass, entry), "written")
    expect(not _data(entry, RULE_SUBENTRY_TYPE), "the rule is gone")
    expect(list(_data(entry, "reward_def").values()) == [{"name": "Tablet"}], "the reward")
    (exercise,) = _data(entry, "exercise").values()
    expect(exercise["task_ids"] == ["t1", "t2"] and exercise["count"] == 2, f"{exercise}")
    expect(exercise["repeat"] == "again", "again and again")
    expect(exercise["require_approval"] is True and exercise["max_attempts"] == 2, "budgets")
    expect("required" not in exercise and "reward" not in exercise, "the legacy fields are gone")
    (assignment,) = _data(entry, "assignment").values()
    expect(assignment["exercise_id"] == "uebung-tablet", f"{assignment}")
    expect(assignment["child_id"] == "anna" and assignment["reward"] == "Tablet", f"{assignment}")
    expect(assignment["pass_grade"] == 1, "all right passes")
    expect(not migrate_rewards(hass, entry), "once")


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


def test_an_exercise_is_saved_previewed_and_shown() -> None:
    """The form writes the exercise; the document shows it with its assignments."""
    hass, entry, coordinator = _ready()
    form = {"name": "Mathe", "filter_subject": "math", "count": 2}
    preview = _ws(hass, ADMIN, CMD_PREVIEW_EXERCISE, **form)
    expect(preview["children"] == {"anna": 3}, f"three math tasks reach Anna: {preview}")
    saved = _ws(hass, ADMIN, CMD_SAVE_EXERCISE, **form)
    expect(saved["exercise_id"] == "uebung-mathe", f"{saved}")
    expect(coordinator.state.exercises[0].count == 2, "derived")
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    expect(config["exercises"][0]["available"] == {"anna": 3}, f"{config['exercises']}")
    expect(config["assignments"] == [], "no assignment yet")
    expect(config["children"][0]["runs"] == [], "no run yet")
    _ws(hass, ADMIN, CMD_SAVE_EXERCISE, exercise_id="uebung-mathe", count=3)
    expect(_data(entry, "exercise")["uebung-mathe"]["count"] == 3, "changed")
    _ws(hass, ADMIN, CMD_RESET_EXERCISE_RUN, exercise_id="uebung-mathe", child_id="anna")
    _ws(hass, ADMIN, CMD_DELETE_EXERCISE, exercise_id="uebung-mathe")
    expect(not _data(entry, "exercise"), "deleted")


def test_an_assignment_is_saved_and_shown() -> None:
    """The assignment names the exercise, the child, the reward and the pass grade."""
    hass, entry, coordinator = _ready()
    _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="Mathe", filter_subject="math", count=2)
    saved = _ws(hass, ADMIN, CMD_SAVE_ASSIGNMENT, exercise_id="uebung-mathe", child_id="anna",
                reward="Eis", pass_grade=3, start_date="2026-12-01", end_date="2026-12-24")
    expect(saved["assignment_id"].startswith("zuteilung-"), f"{saved}")
    expect(saved["reward"] == "Eis" and saved["pass_grade"] == 3, f"{saved}")
    expect(list(_data(entry, "reward_def").values()) == [{"name": "Eis"}], "the new reward")
    expect(len(coordinator.state.assignments) == 1, "derived")
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    expect(config["assignments"][0]["child_id"] == "anna", f"{config['assignments']}")
    expect(config["assignments"][0]["reward"] == "Eis", f"{config['assignments']}")
    _ws(hass, ADMIN, CMD_DELETE_ASSIGNMENT, assignment_id=saved["assignment_id"])
    expect(not _data(entry, "assignment"), "deleted")


def test_a_wrong_exercise_is_refused_and_a_child_may_not_write() -> None:
    """An unknown task, a child's call: nothing is written."""
    hass, entry, _coordinator = _ready()
    for form in ({"name": "X", "source": "tasks", "task_ids": ["nope"]},
                 {"name": "X", "count": 0}):
        with pytest.raises(ServiceValidationError):
            _ws(hass, ADMIN, CMD_SAVE_EXERCISE, **form)
    with pytest.raises(PermissionsRequired):
        _ws(hass, ANNA_USER, CMD_SAVE_EXERCISE, name="X")
    expect(not _data(entry, "exercise"), "nothing written")


def test_a_wrong_assignment_is_refused() -> None:
    """An unknown exercise or child and a child's call: nothing is written."""
    hass, entry, _coordinator = _ready()
    _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="Mathe", filter_subject="math", count=2)
    for form in ({"exercise_id": "uebung-gibtsnicht", "child_id": "anna"},
                 {"exercise_id": "uebung-mathe", "child_id": "bob"}):
        with pytest.raises(ServiceValidationError):
            _ws(hass, ADMIN, CMD_SAVE_ASSIGNMENT, **form)
    with pytest.raises(PermissionsRequired):
        _ws(hass, ANNA_USER, CMD_SAVE_ASSIGNMENT, exercise_id="uebung-mathe", child_id="anna")
    expect(not _data(entry, "assignment"), "nothing written")


def test_an_exercise_may_name_a_task_the_state_holds() -> None:
    """A task the entry keeps in its state is a task the parent may name."""
    hass, entry, coordinator = _ready()
    ghost = Task(task_id="ki-math-1-n01", kind=TaskKind.MATH,
                 payload={"question": "1 + 1 = ?", "target": 2})
    coordinator.state = replace(coordinator.state, tasks=(*coordinator.state.tasks, ghost))
    saved = _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="Mathe", source="tasks",
                task_ids=[ghost.task_id], count=1)
    expect(saved["task_ids"] == [ghost.task_id], f"{saved}")


def test_an_exercise_loses_the_tasks_the_entry_does_not_know() -> None:
    """The document shows the exercise without the task that is gone."""
    hass, entry, coordinator = _ready()
    _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="Mathe", source="tasks",
        task_ids=["t1", "t2"], count=2)
    subentry = next(one for one in entry.subentries.values() if one.unique_id == "t2")
    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    asyncio.run(coordinator.async_update(entry))
    config = _ws(hass, ADMIN, CMD_GET_CONFIG)
    expect(config["exercises"][0]["task_ids"] == ["t1"], f"{config['exercises']}")
    expect(config["exercises"][0]["source"] == "tasks", "the source stays")
    # The page saves what the document shows: that works.
    saved = _ws(hass, ADMIN, CMD_SAVE_EXERCISE, exercise_id="uebung-mathe", name="Mathe",
                source="tasks", task_ids=["t1"], count=1)
    expect(saved["task_ids"] == ["t1"], f"{saved}")


def test_an_exercise_may_name_a_task_the_entry_configures() -> None:
    """A configured task the state does not hold yet is no unknown task either."""
    hass, entry, coordinator = _ready()
    _add(hass, entry, TASK_SUBENTRY_TYPE, "ki-math-261215124011-n01",
         {"kind": "math", "payload": {"question": "7 * 7 = ?", "target": 49}})
    # The state still is the one from before the task came (no update yet).
    expect("ki-math-261215124011-n01" not in {t.task_id for t in coordinator.state.tasks},
           "the state does not hold the task yet")
    saved = _ws(hass, ADMIN, CMD_SAVE_EXERCISE, name="KI", source="tasks",
                task_ids=["t1", "ki-math-261215124011-n01"], count=2)
    expect(saved["task_ids"] == ["t1", "ki-math-261215124011-n01"], f"{saved}")


def test_an_update_never_shows_the_stored_state() -> None:
    """While the parents are applied, the state already carries the configured tasks."""
    hass, entry, coordinator = _ready()
    _add(hass, entry, TASK_SUBENTRY_TYPE, "neu",
         {"kind": "math", "payload": {"question": "8 + 8 = ?", "target": 16}})
    seen: list[set[str]] = []
    original = coordinator._apply_parents  # noqa: SLF001 -- the seam under test

    async def watching(the_entry: ConfigEntry) -> list[str]:
        seen.append({task.task_id for task in coordinator.state.tasks})
        return await original(the_entry)

    coordinator._apply_parents = watching  # type: ignore[method-assign]  # noqa: SLF001
    asyncio.run(coordinator.async_update(entry))
    expect(seen and "neu" in seen[0], f"the state during the update: {seen}")


def test_a_filter_exercise_carries_no_hidden_tasks() -> None:
    """
    The tasks a filter exercise kept from before do not block its save.

    The form kept the ticked tasks when the source changed to the filter, and
    the exercise stored them unseen. Once those tasks were deleted, every save
    of the page was refused with "unknown tasks [...]".
    """
    hass, entry, coordinator = _ready()
    gone = ["ki-math-261214205525-n01", "ki-math-261215124011-n03"]
    _add(hass, entry, "exercise", "uebung-brueche",
         {"name": "Brüche und Einheiten", "source": "filter", "filter_subject": "math",
          "task_ids": gone, "count": 5, "repeat": "again"})
    asyncio.run(coordinator.async_update(entry))
    shown = _ws(hass, ADMIN, CMD_GET_CONFIG)["exercises"][0]
    expect(shown["task_ids"] == [], f"the document shows no hidden tasks: {shown}")
    # The page of v0.19.4 still sends what the form held: that saves too.
    keys = ("name", "enabled", "source", "filter_subject", "count", "repeat")
    saved = _ws(hass, ADMIN, CMD_SAVE_EXERCISE, exercise_id="uebung-brueche",
                task_ids=gone, **{key: shown[key] for key in keys})
    expect(saved["task_ids"] == [] and saved["source"] == "filter", f"{saved}")
    expect(_data(entry, "exercise")["uebung-brueche"]["task_ids"] == [], "stored without them")

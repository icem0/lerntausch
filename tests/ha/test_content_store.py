"""
The content store of v0.19.0: tasks, sets, exercises and rewards are no subentries.

Home Assistant lists every config subentry on the integration page, so an
entry with hundreds of tasks made that page unusable. Pinned here: the setup
moves every subentry of a content type into the entry's data without losing
one, the coordinator still sees every task, the page offers children and
parents only, a reconfigured title keeps the content, and adding or removing
stored content still reloads the entry (the exercise sensors depend on it).
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import async_setup_entry
from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.config_import import SubentryWriter
from custom_components.lerntausch.const import DOMAIN, RELOADING_KEY
from custom_components.lerntausch.content_store import (
    CONTENT_KEY,
    CONTENT_TYPES,
    all_unique_ids,
    item_count,
    migrate_content,
    remove_item,
    subentries_of,
    write_item,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    TASK_SET_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
)
from custom_components.lerntausch.services_target import resolve_entry

if TYPE_CHECKING:
    import pytest


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _add(entry: ConfigEntry, kind: str, uid: str, data: dict[str, object]) -> None:
    """Put a subentry on the entry the way an entry from before v0.19.0 has it."""
    one = ConfigSubentry(data=data, subentry_type=kind, title=uid, unique_id=uid)
    entry.subentries = {**entry.subentries, one.subentry_id: one}


def _task(n: int) -> dict[str, object]:
    return {"kind": "math", "payload": {"question": f"{n} + {n} = ?", "target": n + n}}


def _old_entry() -> ConfigEntry:
    """Return an entry of v0.18: a child, two tasks and a set, all as subentries."""
    entry = ConfigEntry("eid", {"title": "Familie"})
    entry.title = "Familie"
    _add(entry, CHILD_SUBENTRY_TYPE, "anna",
         {"name": "Anna", "ha_user_id": "u-anna", "birth_year": 2017})
    _add(entry, TASK_SUBENTRY_TYPE, "t1", _task(1))
    _add(entry, TASK_SUBENTRY_TYPE, "t2", _task(2))
    _add(entry, TASK_SET_SUBENTRY_TYPE, "satz-allgemein",
         {"name": "Allgemein", "enabled": True, "all_children": True, "task_ids": ["t1", "t2"]})
    return entry


def test_the_setup_moves_the_content_out_of_the_subentries() -> None:
    """Only the child stays a subentry; the tasks and the set reach the coordinator."""
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(async_setup_entry(hass, entry))
    kinds = {one.subentry_type for one in entry.subentries.values()}
    expect(kinds == {CHILD_SUBENTRY_TYPE}, f"the page lists children only: {kinds}")
    stored = entry.data[CONTENT_KEY]
    expect(set(stored[TASK_SUBENTRY_TYPE]) == {"t1", "t2"}, f"both tasks kept: {stored}")
    expect(stored[TASK_SET_SUBENTRY_TYPE]["satz-allgemein"]["data"]["task_ids"] == ["t1", "t2"],
           "the set keeps its tasks")
    task_ids = {task.task_id for task in entry.runtime_data.state.tasks}
    expect({"t1", "t2"} <= task_ids, f"the coordinator still has the tasks: {task_ids}")
    expect(entry.data["title"] == "Familie", "the rest of the data stays")


def test_the_migration_runs_once_and_keeps_the_count() -> None:
    """A second run moves nothing; nothing is lost or doubled."""
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(hass.config_entries.async_add(entry))
    before = item_count(entry)
    expect(migrate_content(hass, entry) == 3, "two tasks and a set move")
    expect(item_count(entry) == before, "nothing lost, nothing doubled")
    expect(migrate_content(hass, entry) == 0, "a second run moves nothing")
    expect(sorted(all_unique_ids(entry)) == ["anna", "satz-allgemein", "t1", "t2"], "all ids")


def test_the_page_offers_children_and_parents_only() -> None:
    """No "Aufgabe hinzufügen" on the integration page any more."""
    entry = _old_entry()
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(set(flows) == {CHILD_SUBENTRY_TYPE, PARENT_SUBENTRY_TYPE}, f"offered: {set(flows)}")
    expect(not CONTENT_TYPES & set(flows), "no content type is offered")


def test_the_writer_stores_content_and_takes_it_back() -> None:
    """A write lands in the data; the undo restores the old record."""
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(async_setup_entry(hass, entry))
    writer = SubentryWriter(hass, entry)
    writer.write(TASK_SUBENTRY_TYPE, "t3", _task(3), "3 + 3")
    writer.write(TASK_SUBENTRY_TYPE, "t1", _task(7), "7 + 7")
    expect(not any(one.subentry_type == TASK_SUBENTRY_TYPE for one in entry.subentries.values()),
           "no task subentry is written")
    asyncio.run(writer.undo(entry.runtime_data))
    tasks = {str(one.unique_id): dict(one.data) for one in
             subentries_of(entry, TASK_SUBENTRY_TYPE)}
    expect(set(tasks) == {"t1", "t2"}, f"the new task is gone: {set(tasks)}")
    expect(tasks["t1"] == _task(1), "the changed task has its old data")


def test_adding_and_removing_content_reloads_the_entry_once() -> None:
    """A new or a removed record reloads (the exercise sensors); an edit does not."""
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(async_setup_entry(hass, entry))
    write_item(hass, entry, TASK_SUBENTRY_TYPE, "t1", _task(5), "5 + 5")
    expect(hass.config_entries.reloads() == [], "an edit is not a reason to reload")
    write_item(hass, entry, TASK_SUBENTRY_TYPE, "t9", _task(9), "9 + 9")
    expect(hass.config_entries.reloads() == ["eid"], "an added task reloads")
    expect(remove_item(hass, entry, TASK_SUBENTRY_TYPE, "t9"), "the task is removed")
    expect(not remove_item(hass, entry, TASK_SUBENTRY_TYPE, "t9"), "a second removal finds none")


def test_the_reload_of_a_write_waits_for_the_write() -> None:
    """
    The entry is set up again when the write is done -- not while it runs.

    A write of the panel changes the content store in several steps (a task
    goes, then the sets, then the exercises). Core starts the reload
    eagerly: the entry would be set up again while the write is still
    running, and the new coordinator would read a half-written content store.
    The reload therefore waits one turn of the loop.
    """
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(async_setup_entry(hass, entry))

    async def write() -> None:
        """Write a task and let the loop run the tasks that wait for their turn."""
        write_item(hass, entry, TASK_SUBENTRY_TYPE, "t9", _task(9), "9 + 9")
        for _ in range(3):
            await asyncio.sleep(0)

    asyncio.run(write())
    expect(hass.config_entries.reloads() == ["eid"], "the added task reloads")


def test_the_reloading_entry_stays_answerable() -> None:
    """A write reloads the entry; a read in that window finds it all the same."""
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(async_setup_entry(hass, entry))
    coordinator = entry.runtime_data
    write_item(hass, entry, TASK_SUBENTRY_TYPE, "t9", _task(9), "9 + 9")
    expect(hass.config_entries.reloads() == ["eid"], "the added task reloads")
    expect(hass.data[RELOADING_KEY]["eid"] is coordinator, "the coordinator waits in the stash")
    # The unload takes the entry out of the bucket: that is the gap the read of
    # the panel landed in (it was refused with "no LernTausch entry is set up").
    hass.data[DOMAIN].pop("eid")
    entry_id, found = resolve_entry(hass, {}, source="websocket")
    expect(entry_id == "eid", f"the reloading entry is found: {entry_id}")
    expect(found is coordinator, "and it is the coordinator of the entry")
    # The setup of the reloaded entry empties the stash again.
    asyncio.run(async_setup_entry(hass, entry))
    expect(
        RELOADING_KEY not in hass.data or "eid" not in hass.data[RELOADING_KEY],
        "the stash is empty",
    )


def test_a_new_title_keeps_the_content() -> None:
    """The reconfigure step of the entry writes the title only."""
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(async_setup_entry(hass, entry))
    flow = LernTauschConfigFlow(hass)
    flow._reconfigure_entry = entry  # core's reconfigure manager fills this slot
    asyncio.run(flow.async_step_reconfigure({"title": "Neu"}))
    expect(entry.data["title"] == "Neu", "the title changed")
    expect(set(entry.data[CONTENT_KEY][TASK_SUBENTRY_TYPE]) == {"t1", "t2"}, "the tasks stay")


def test_a_write_during_the_setup_is_not_lost(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A write that comes in while the entry is set up again reaches the new coordinator.

    It goes to the coordinator in the stash; the new one had read the entry
    before, and the page showed the state from before the write (v1.4.1).
    """
    hass = HomeAssistant()
    entry = _old_entry()
    asyncio.run(hass.config_entries.async_add(entry))
    new = LernTauschCoordinator.async_new

    async def write_after_the_read(self: LernTauschCoordinator, one: ConfigEntry) -> None:
        await new(self, one)
        write_item(hass, one, TASK_SUBENTRY_TYPE, "late", _task(9), "late")

    monkeypatch.setattr(LernTauschCoordinator, "async_new", write_after_the_read)
    asyncio.run(async_setup_entry(hass, entry))
    tasks = {task.task_id for task in entry.runtime_data.state.tasks}
    expect("late" in tasks, f"the late task: {tasks}")

"""
Tasks leave the integration page on a **real** Home Assistant (v0.19.0).

Run by ``test_real_ha_entry.py`` in a subprocess. An entry of v0.18 carried its
tasks and task sets as config subentries, and core lists every subentry on the
integration page. The scenario puts such subentries on a running entry the way
v0.18 wrote them and checks on real core:

* the reload core's dispatcher triggers moves them into the entry's data, and
  only the child stays a subentry (so the page lists the child only);
* the coordinator still offers the tasks, the child keeps its entities;
* the integration page offers children and parents only (no "Aufgabe hinzufügen");
* a task written afterwards lands in the data, not in a subentry, and reloads;
* the content survives an unload and a fresh setup.
"""

from __future__ import annotations

import asyncio
import sys
from types import MappingProxyType

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState, ConfigSubentry
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from scenario_entry import _hass, check

from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.config_import import SubentryWriter


def _subentry(kind: str, uid: str, data: dict[str, object]) -> ConfigSubentry:
    return ConfigSubentry(
        data=MappingProxyType(data), subentry_type=kind, title=uid, unique_id=uid
    )


def _task(n: int) -> dict[str, object]:
    return {"kind": "math", "payload": {"question": f"{n} + {n} = ?", "target": n + n}}


async def main(config_dir: str) -> None:
    """Run the scenario."""
    hass = await _hass(config_dir)
    kid = await hass.auth.async_create_user("Ada", group_ids=["system-users"])
    check(await async_setup_component(hass, "lerntausch", {}), "component set up")
    flow = await hass.config_entries.flow.async_init("lerntausch", context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"title": "Fam"})
    entry = result["result"]
    await hass.async_block_till_done()

    # What v0.18 left behind: the child, two tasks and their set as subentries.
    for one in (
        _subentry("child", "ada", {"name": "Ada", "ha_user_id": kid.id}),
        _subentry("task", "t1", _task(1)),
        _subentry("task", "t2", _task(2)),
        _subentry(
            "task_set",
            "satz-allgemein",
            {"name": "Allgemein", "enabled": True, "all_children": True, "task_ids": ["t1", "t2"]},
        ),
    ):
        hass.config_entries.async_add_subentry(entry, one)
    await hass.async_block_till_done()
    check(entry.state is ConfigEntryState.LOADED, f"reloaded: {entry.state}")
    kinds = sorted(one.subentry_type for one in entry.subentries.values())
    check(kinds == ["child"], f"the integration page lists the child only: {kinds}")
    stored = entry.data.get("content", {})
    check(set(stored.get("task", {})) == {"t1", "t2"}, f"the tasks are kept: {stored}")
    check("satz-allgemein" in stored.get("task_set", {}), f"the set is kept: {stored}")
    tasks = {task.task_id for task in entry.runtime_data.state.tasks}
    check({"t1", "t2"} <= tasks, f"the coordinator offers the tasks: {tasks}")
    registry = er.async_get(hass)
    ids = [e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)]
    check(len(ids) == 3, f"the child keeps its three entities: {ids}")

    offered = set(LernTauschConfigFlow.async_get_supported_subentry_types(entry))
    check(offered == {"child", "parent"}, f"the page offers children and parents: {offered}")

    writer = SubentryWriter(hass, entry)
    writer.write("task", "t3", _task(3), "3 + 3 = ?")
    await hass.async_block_till_done()
    check(entry.state is ConfigEntryState.LOADED, f"reloaded after the new task: {entry.state}")
    check(len(entry.subentries) == 1, "the new task is no subentry")
    tasks = {task.task_id for task in entry.runtime_data.state.tasks}
    check("t3" in tasks, f"the new task is offered: {tasks}")

    check(await hass.config_entries.async_unload(entry.entry_id), "unloaded")
    check(await hass.config_entries.async_setup(entry.entry_id), "set up again")
    await hass.async_block_till_done()
    tasks = {task.task_id for task in entry.runtime_data.state.tasks}
    check({"t1", "t2", "t3"} <= tasks, f"the tasks survive a new setup: {tasks}")
    await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))

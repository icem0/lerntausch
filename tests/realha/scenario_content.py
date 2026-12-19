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
* an exercise and an assignment saved over the websocket are answered, and the
  document the panel reads right afterwards is answered too (the reload of the
  write must not make the entry unanswerable for a moment);
* the content survives an unload and a fresh setup.
"""

from __future__ import annotations

import asyncio
import json
import sys
from itertools import count
from types import MappingProxyType
from typing import TYPE_CHECKING

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState, ConfigSubentry
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from scenario_entry import _hass, check

from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.config_import import SubentryWriter

if TYPE_CHECKING:
    from homeassistant.auth.models import User
    from homeassistant.core import HomeAssistant


def _subentry(kind: str, uid: str, data: dict[str, object]) -> ConfigSubentry:
    return ConfigSubentry(
        data=MappingProxyType(data), subentry_type=kind, title=uid, unique_id=uid
    )


def _task(n: int) -> dict[str, object]:
    return {"kind": "math", "payload": {"question": f"{n} + {n} = ?", "target": n + n}}


class _Logger:
    """The logger of a websocket connection (core logs the errors of a command)."""

    def error(self, *args: object, **kwargs: object) -> None:
        """Report an error."""

    def exception(self, *args: object, **kwargs: object) -> None:
        """Report an exception."""

    def info(self, *args: object, **kwargs: object) -> None:
        """Report an information."""

    def debug(self, *args: object, **kwargs: object) -> None:
        """Report a debug message."""

    def warning(self, *args: object, **kwargs: object) -> None:
        """Report a warning."""


class _Connection:
    """A websocket connection that keeps the answers of the commands."""

    def __init__(self, hass: HomeAssistant, user: User) -> None:
        """Open the connection for ``user``."""
        from homeassistant.components.websocket_api.connection import ActiveConnection

        self.answers: dict[int, dict[str, object]] = {}
        self._ids = count(1)
        self._follow_up: dict[str, object] | None = None
        self._connection = ActiveConnection(
            _Logger(), hass, self._send, user, None, None
        )

    def _send(self, message: object) -> None:
        """Keep one answer and send the follow-up that waits for it."""
        data = json.loads(message) if isinstance(message, (bytes, str)) else message
        answer = dict(data)  # type: ignore[arg-type]
        self.answers[int(answer["id"])] = answer
        if self._follow_up is not None and int(answer["id"]) != self._follow_up["id"]:
            follow_up, self._follow_up = self._follow_up, None
            self._connection.async_handle(follow_up)

    async def call(self, message: dict[str, object]) -> dict[str, object]:
        """Send one command and wait for its answer."""
        ident = next(self._ids)
        self._connection.async_handle({"id": ident, **message})
        for _ in range(300):
            await asyncio.sleep(0.01)
            if ident in self.answers:
                break
        return self.answers.get(ident, {})

    async def call_then(
        self,
        message: dict[str, object],
        follow_up: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        """
        Send a command and, the moment it is answered, another one.

        That is what the browser does: the panel reads the document again as
        soon as the save answered -- and that read landed in the gap the
        reload of the write leaves.
        """
        first = next(self._ids)
        second = next(self._ids)
        self._follow_up = {"id": second, **follow_up}
        self._connection.async_handle({"id": first, **message})
        for _ in range(300):
            await asyncio.sleep(0.01)
            if second in self.answers:
                break
        return self.answers.get(first, {}), self.answers.get(second, {})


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

    # The panel writes an exercise and reads the document right afterwards. The
    # write reloads the entry (the progress sensor of a new exercise needs a new
    # entity) and the reload must not make the entry unanswerable for a moment:
    # the read landed in that gap and was refused with "no LernTausch entry is
    # set up on this Home Assistant".
    parent = await hass.auth.async_create_user("Parent", group_ids=["system-admin"])
    connection = _Connection(hass, parent)
    saved, document = await connection.call_then(
        {
            "type": "lerntausch/save_exercise",
            "config_entry_id": entry.entry_id,
            "name": "Mathe-Woche",
            "enabled": True,
            "source": "filter",
            "task_ids": [],
            "filter_subject": "math",
            "filter_grade": None,
            "filter_tags": [],
            "filter_set_ids": [],
            "filter_lang": "",
            "count": 2,
            "repeat": "once",
            "retry_minutes": 0,
            "require_approval": False,
            "period_weekday": 0,
            "period_day": 1,
            "period_time": "00:00",
        },
        {"type": "lerntausch/get_config", "config_entry_id": entry.entry_id},
    )
    check(saved.get("success") is True, f"the exercise is saved: {saved}")
    check(document.get("success") is True, f"the document is answered: {document}")
    exercises = document.get("result", {}).get("exercises", [])  # type: ignore[union-attr]
    names = [one.get("name") for one in exercises]
    check("Mathe-Woche" in names, f"the document shows the exercise: {names}")

    # The assignment says who gets the exercise (v0.21.0): the child, the
    # reward and the pass grade. The document shows it right afterwards.
    assignment = await connection.call(
        {
            "type": "lerntausch/save_assignment",
            "config_entry_id": entry.entry_id,
            "exercise_id": "uebung-mathe-woche",
            "child_id": "ada",
            "reward": "Tablet",
            "pass_grade": 3,
            "start_date": "",
            "end_date": "",
            "enabled": True,
        }
    )
    check(assignment.get("success") is True, f"the assignment is saved: {assignment}")
    document = await connection.call(
        {"type": "lerntausch/get_config", "config_entry_id": entry.entry_id}
    )
    assignments = document.get("result", {}).get("assignments", [])  # type: ignore[union-attr]
    check(len(assignments) == 1, f"the document shows the assignment: {assignments}")
    check(assignments[0].get("child_id") == "ada", f"the assignment names the child: {assignments}")

    # An exercise of fixed tasks forgets a task the entry does not know any
    # more: the page saves what the document shows, and the child still gets a
    # task. Without that, the page refused the exercise with "unknown tasks"
    # and the child got nothing, because an entry with an exercise hands out
    # only the tasks of its runs.
    fixed = await connection.call(
        {
            "type": "lerntausch/save_exercise",
            "config_entry_id": entry.entry_id,
            "name": "Mathe-Fest",
            "enabled": True,
            "source": "tasks",
            "task_ids": ["t1", "t2"],
            "filter_subject": "",
            "filter_grade": None,
            "filter_tags": [],
            "filter_set_ids": [],
            "filter_lang": "",
            "count": 2,
            "repeat": "once",
            "retry_minutes": 0,
            "require_approval": False,
            "period_weekday": 0,
            "period_day": 1,
            "period_time": "00:00",
        }
    )
    check(fixed.get("success") is True, f"the exercise of fixed tasks is saved: {fixed}")
    deleted = await connection.call(
        {
            "type": "lerntausch/delete_tasks",
            "config_entry_id": entry.entry_id,
            "task_ids": ["t1"],
        }
    )
    check(deleted.get("success") is True, f"the task is deleted: {deleted}")
    await hass.async_block_till_done()
    document = await connection.call(
        {"type": "lerntausch/get_config", "config_entry_id": entry.entry_id}
    )
    shown = {
        one.get("name"): one
        for one in document.get("result", {}).get("exercises", [])  # type: ignore[union-attr]
    }
    check(shown["Mathe-Fest"].get("task_ids") == ["t2"], f"the task is gone: {shown}")
    check(shown["Mathe-Fest"].get("source") == "tasks", "the source stays")
    saved = await connection.call(
        {
            "type": "lerntausch/save_exercise",
            "config_entry_id": entry.entry_id,
            "exercise_id": shown["Mathe-Fest"].get("exercise_id"),
            "name": "Mathe-Fest",
            "enabled": True,
            "source": shown["Mathe-Fest"].get("source"),
            "task_ids": shown["Mathe-Fest"].get("task_ids"),
            "count": 1,
            "repeat": "once",
        }
    )
    check(saved.get("success") is True, f"the page saves what it shows: {saved}")
    # The second assignment: the child is due for the exercise of one task.
    assigned = await connection.call(
        {
            "type": "lerntausch/save_assignment",
            "config_entry_id": entry.entry_id,
            "exercise_id": shown["Mathe-Fest"].get("exercise_id"),
            "child_id": "ada",
            "reward": "",
            "pass_grade": 3,
            "start_date": "",
            "end_date": "",
            "enabled": True,
        }
    )
    check(assigned.get("success") is True, f"the second assignment is saved: {assigned}")
    await hass.async_block_till_done()
    # The active assignment delivers the task on its own; no offer command is
    # needed. The dashboard shows the concrete task of the child.
    dashboard = await connection.call(
        {"type": "lerntausch/get_dashboard", "config_entry_id": entry.entry_id}
    )
    shown_dashboard = dashboard.get("result", {})
    children = shown_dashboard.get("children", []) if isinstance(shown_dashboard, dict) else []
    child_view = next(
        (one for one in children if isinstance(one, dict) and one.get("child_id") == "ada"),
        {},
    )
    check(
        dashboard.get("success") is True
        and isinstance(child_view.get("challenge"), dict),
        f"the active assignment delivers a task automatically: {dashboard}",
    )

    # A refusal reaches the browser with its text: Home Assistant hides the
    # message of an unknown error, so the card would show "unknown_error".
    await hass.config_entries.async_unload(entry.entry_id)
    check(await hass.config_entries.async_setup(entry.entry_id), "set up again")
    await hass.async_block_till_done()
    refused = await connection.call(
        {
            "type": "lerntausch/offer_challenge",
            "config_entry_id": entry.entry_id,
            "child_id": "ada",
        }
    )
    check(
        refused.get("error", {}).get("code") == "home_assistant_error",
        f"the refusal names itself: {refused}",
    )
    check(
        "already has an open challenge" in refused.get("error", {}).get("message", ""),
        f"the refusal says why: {refused}",
    )

    check(await hass.config_entries.async_unload(entry.entry_id), "unloaded")
    check(await hass.config_entries.async_setup(entry.entry_id), "set up again")
    await hass.async_block_till_done()
    tasks = {task.task_id for task in entry.runtime_data.state.tasks}
    check({"t2", "t3"} <= tasks, f"the tasks survive a new setup: {tasks}")
    await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))

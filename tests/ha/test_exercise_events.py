"""
The runs of the exercises on the bus, in the notes and on the sensors (v0.17.2).

Pinned here: a started and a passed run fire ``lerntausch_exercise_started`` and
``lerntausch_exercise_passed`` with counts only, a passed run sends the child a
named note to its own target and the parents a generic one, and the progress
records the card and the sensor read.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from types import SimpleNamespace

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch.const import DOMAIN, NOTIFY_DOMAIN
from custom_components.lerntausch.exercise_events import ExerciseWatcher, child_text
from custom_components.lerntausch.logic import Child, State, Task, TaskKind, TaskSet, Workflow
from custom_components.lerntausch.logic.exercise_progress import (
    child_progress,
    exercise_progress,
    run_changes,
)
from custom_components.lerntausch.logic.exercise_runs import ensure_run
from custom_components.lerntausch.logic.exercises import exercise_from_subentry
from custom_components.lerntausch.status_views import exercise_progress_view

NOW = "2026-12-16T10:00:00+00:00"
NO_LOCK = (3, 30, 0)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _state() -> State:
    tasks = tuple(
        Task(task_id=f"t{n}", kind=TaskKind.MC,
             payload={"question": f"{n}?", "options": ["a", "b"], "correct": "a", "grade": 3})
        for n in (1, 2)
    )
    exercise = exercise_from_subentry("uebung-mathe", {
        "name": "Mathe", "source": "tasks", "task_ids": ["t1", "t2"], "count": 2,
        "required": 1, "all_children": True, "reward": "Tablet", "repeat": "once",
        "retry_minutes": 30,
    })
    return State(
        children=(Child(child_id="anna", name="Anna", grade=3),),
        tasks=tasks,
        task_sets=(TaskSet(set_id="s", name="S", all_children=True, task_ids=("t1", "t2")),),
        exercises=(exercise,),
    )


def _solve(state: State, answer: str) -> State:
    flow = Workflow()
    state = flow.start_challenge(state, "anna", NOW, seed=1, budgets=NO_LOCK)
    challenge_id = state.challenges[-1].challenge_id
    while not any(one.challenge_id == challenge_id for one in state.results):
        state = flow.submit_answer(state, challenge_id, answer, NOW, budgets=NO_LOCK)
    return state


def test_the_progress_records_carry_counts_only() -> None:
    """Not started, open, passed; the card's and the parent's records."""
    state = _state()
    exercise = state.exercises[0]
    expect(exercise_progress(state, exercise, "anna", NOW)["status"] == "not_started", "fresh")
    expect(child_progress(state, "anna", NOW) is None, "no run yet")
    started = ensure_run(state, "anna", NOW, seed=1)
    record = child_progress(started, "anna", NOW)
    expect(record is not None and record["status"] == "open" and record["left"] == 2, f"{record}")
    passed = _solve(state, "a")
    record = child_progress(passed, "anna", NOW)
    expect(record is not None and record["status"] == "passed" and record["reward"] == "Tablet",
           f"{record}")
    expect("t1" not in str(record) and "t2" not in str(record), "no task id travels")
    view = exercise_progress_view(passed, NOW)
    expect(view["exercises"] == {"uebung-mathe": "Mathe"}, f"{view}")
    changes = [what for what, _ in run_changes(state, passed)]
    expect(changes == ["started", "passed"], f"{changes}")


def test_a_failed_run_names_the_next_try() -> None:
    """The child's note says when the next try is due."""
    failed = _solve(_solve(_state(), "b"), "b")
    record = child_progress(failed, "anna", NOW)
    expect(record is not None and record["status"] == "failed", f"{record}")
    expect(record["retry_at"] is not None, "a wait was set")
    expect(child_text(record, "de").startswith("Nicht geschafft (0 von 2 richtig). Neuer Anlauf"),
           child_text(record, "de"))


def test_the_watcher_fires_and_notifies() -> None:
    """Started and passed on the bus; the child named, the parents generic."""
    hass = HomeAssistant()
    delivered: dict[str, list[dict[str, object]]] = {"kid": [], "home": []}
    for name in delivered:
        hass.services.async_register(
            NOTIFY_DOMAIN, name, lambda call, name=name: delivered[name].append(dict(call.data))
        )
    entry = ConfigEntry("eid", {"title": "Family"})
    entry.domain = DOMAIN
    child = ConfigSubentry(data={"name": "Anna", "notify_service": "kid"},
                           subentry_type="child", title="Anna", unique_id="anna")
    entry.subentries[child.subentry_id] = child
    asyncio.run(hass.config_entries.async_add(entry))
    coordinator = SimpleNamespace(state=_state(), clock=lambda: NOW, parent_targets={"p": "home"})
    hass.data[DOMAIN] = {"eid": coordinator}
    fired: dict[str, dict[str, object]] = {}
    for what in ("started", "passed"):
        hass.bus.async_listen_once(f"lerntausch_exercise_{what}",
                                   lambda data, what=what: fired.__setitem__(what, data))
    watcher = ExerciseWatcher(hass, "eid", coordinator)  # type: ignore[arg-type]

    async def run() -> None:
        coordinator.state = _solve(coordinator.state, "a")
        watcher.sync()
        await asyncio.sleep(0)
        await asyncio.sleep(0)

    asyncio.run(run())
    expect(set(fired) == {"started", "passed"}, f"{fired}")
    expect(fired["passed"]["child_id"] == "anna" and fired["passed"]["right"] == 1, f"{fired}")
    expect(len(delivered["kid"]) == 1 and "Tablet" in str(delivered["kid"][0]), f"{delivered}")
    expect(len(delivered["home"]) == 1 and "Anna" not in str(delivered["home"][0]),
           f"{delivered}")
    coordinator.state = replace(coordinator.state)
    watcher.sync()

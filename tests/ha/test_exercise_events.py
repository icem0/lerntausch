"""
The runs of the exercises on the bus and on the sensors (v0.17.2, v0.20.0).

Pinned here: a started and a passed run fire ``lerntausch_exercise_started`` and
``lerntausch_exercise_passed`` with counts only, and the progress records the
sensor reads -- with the grade and the reward of the assignment.
"""

from __future__ import annotations

from types import SimpleNamespace

from homeassistant import HomeAssistant

from custom_components.lerntausch.exercise_events import ExerciseWatcher
from custom_components.lerntausch.logic import (
    Child,
    ExerciseAssignment,
    State,
    Task,
    TaskKind,
    TaskSet,
    Workflow,
)
from custom_components.lerntausch.logic.exercise_progress import (
    child_progress,
    exercise_progress,
    run_changes,
)
from custom_components.lerntausch.logic.exercise_runs import ensure_run
from custom_components.lerntausch.logic.exercises import exercise_from_subentry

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
        "repeat": "once", "retry_minutes": 30,
    })
    assignment = ExerciseAssignment(
        assignment_id="zuteilung-anna-mathe",
        exercise_id="uebung-mathe",
        child_id="anna",
        pass_grade=3,
        reward="Tablet",
    )
    return State(
        children=(Child(child_id="anna", name="Anna", grade=3),),
        tasks=tasks,
        task_sets=(TaskSet(set_id="s", name="S", all_children=True, task_ids=("t1", "t2")),),
        exercises=(exercise,),
        assignments=(assignment,),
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
    started = ensure_run(state, "anna", NOW)
    record = child_progress(started, "anna", NOW)
    expect(record is not None and record["status"] == "open" and record["left"] == 2, f"{record}")
    passed = _solve(_solve(state, "a"), "a")
    record = child_progress(passed, "anna", NOW)
    expect(record is not None and record["status"] == "passed" and record["reward"] == "Tablet",
           f"{record}")
    expect(record["grade"] == 1 and record["pass_grade"] == 3, f"{record}")
    expect("t1" not in str(record) and "t2" not in str(record), "no task id travels")
    changes = [what for what, _ in run_changes(state, passed)]
    expect(changes == ["started", "passed"], f"{changes}")


def test_a_failed_run_names_the_next_try() -> None:
    """A failed run says when the next try is due."""
    failed = _solve(_solve(_state(), "b"), "b")
    record = child_progress(failed, "anna", NOW)
    expect(record is not None and record["status"] == "failed", f"{record}")
    expect(record["retry_at"] == "2026-12-16T10:30:00+00:00", f"{record}")


def test_the_watcher_fires_the_events() -> None:
    """Started and passed on the bus, with counts only."""
    hass = HomeAssistant()
    coordinator = SimpleNamespace(state=_state(), clock=lambda: NOW)
    fired: dict[str, dict[str, object]] = {}
    for what in ("started", "passed"):
        hass.bus.async_listen_once(f"lerntausch_exercise_{what}",
                                   lambda data, what=what: fired.__setitem__(what, data))
    watcher = ExerciseWatcher(hass, coordinator)  # type: ignore[arg-type]
    coordinator.state = _solve(_solve(coordinator.state, "a"), "a")
    watcher.sync()
    expect(set(fired) == {"started", "passed"}, f"{fired}")
    expect(fired["passed"]["child_id"] == "anna" and fired["passed"]["right"] == 2, f"{fired}")
    expect("t1" not in str(fired) and "t2" not in str(fired), "no task id travels")

"""
The periods of v0.17.1 and the date window of v0.20.0.

Pinned here: when a period begins (default Monday 00:00, local time), that a
child passes a weekly exercise once per week, that an open run expires when
its period ends (neither passed nor failed) and a new one starts, and that the
assignment's start and end dates limit who is due.
"""

from __future__ import annotations

from datetime import UTC
from zoneinfo import ZoneInfo

import pytest

from custom_components.lerntausch.logic import (
    Child,
    ExerciseAssignment,
    State,
    Task,
    TaskKind,
    TaskSet,
    Workflow,
)
from custom_components.lerntausch.logic.exercise_periods import period_start
from custom_components.lerntausch.logic.exercise_runs import (
    due_assignment,
    ensure_run,
    open_run,
    sync_runs,
)
from custom_components.lerntausch.logic.exercises import (
    exercise_from_subentry,
    normalise_exercise_data,
)
from custom_components.lerntausch.logic.timestamps import set_default_timezone


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


NO_LOCK = (3, 30, 0)
#: Wednesday, 16 December 2026.
WED = "2026-12-16T10:00:00+00:00"


@pytest.fixture(autouse=True)
def _berlin() -> object:
    set_default_timezone(ZoneInfo("Europe/Berlin"))
    yield
    set_default_timezone(UTC)


def _exercise(**data: object):  # noqa: ANN202 -- the test's builder
    base = {"name": "Mathe", "source": "tasks", "task_ids": ["t1", "t2"], "count": 2,
            "repeat": "weekly", **data}
    return exercise_from_subentry("uebung-mathe", base)


def _assignment(**data: object) -> ExerciseAssignment:
    base = {"exercise_id": "uebung-mathe", "child_id": "anna", "pass_grade": 1, "reward": "Eis"}
    return ExerciseAssignment(**{"assignment_id": "zuteilung-anna-mathe", **base, **data})


def _state(assignment: dict[str, object] | None = None, **data: object) -> State:
    tasks = tuple(
        Task(task_id=f"t{n}", kind=TaskKind.MC,
             payload={"question": f"{n}?", "options": ["a", "b"], "correct": "a", "grade": 3})
        for n in (1, 2)
    )
    return State(
        children=(Child(child_id="anna", name="Anna", grade=3),),
        tasks=tasks,
        task_sets=(TaskSet(set_id="s", name="S", all_children=True, task_ids=("t1", "t2")),),
        exercises=(_exercise(**data),),
        assignments=(_assignment(**(assignment or {})),),
    )


def _solve_all(state: State, answer: str, now: str) -> State:
    flow = Workflow()
    for _ in range(2):
        state = flow.start_challenge(state, "anna", now, seed=1, budgets=NO_LOCK)
        challenge_id = state.challenges[-1].challenge_id
        state = flow.submit_answer(state, challenge_id, answer, now, budgets=NO_LOCK)
    return state


def test_the_period_fields_are_checked() -> None:
    """Defaults Monday 00:00; a bad time or day is refused."""
    data = normalise_exercise_data({"name": "M", "repeat": "monthly", "period_time": "7:05"})
    expect(data["period_time"] == "07:05" and data["period_weekday"] == 0, f"{data}")
    for bad in ({"period_time": "25:00"}, {"period_day": 31}):
        with pytest.raises(ValueError):
            normalise_exercise_data({"name": "M", **bad})


def test_a_period_begins_at_the_named_day_and_time_local() -> None:
    """Weekly: last Monday 00:00 Berlin; daily before its time: yesterday; monthly."""
    weekly = period_start(_exercise(), WED)
    expect(weekly is not None and weekly.isoformat() == "2026-12-14T00:00:00+01:00", f"{weekly}")
    daily = period_start(_exercise(repeat="daily", period_time="18:00"), WED)
    expect(daily is not None and daily.isoformat() == "2026-12-15T18:00:00+01:00", f"{daily}")
    monthly = period_start(_exercise(repeat="monthly", period_day=20), WED)
    expect(monthly is not None and monthly.isoformat() == "2026-11-20T00:00:00+01:00", f"{monthly}")
    expect(period_start(_exercise(repeat="once"), WED) is None, "once has no period")


def test_a_weekly_exercise_is_passed_once_per_week() -> None:
    """After a pass nothing is due until next Monday; then a new run starts."""
    state = _solve_all(_state(), "a", WED)
    expect(state.exercise_runs[0].status == "passed", "passed")
    expect(due_assignment(state, "anna", "2026-12-18T10:00:00+00:00") is None, "this week done")
    monday = "2026-12-20T23:30:00+00:00"  # Monday 00:30 in Berlin
    expect(due_assignment(state, "anna", monday) is not None, "next week due")


def test_an_open_run_expires_with_its_period() -> None:
    """Neither passed nor failed; the next week starts a new run."""
    state = ensure_run(_state(), "anna", WED)
    monday = "2026-12-20T23:30:00+00:00"
    synced = sync_runs(state, monday)
    expect(synced.exercise_runs[0].status == "expired", f"{synced.exercise_runs}")
    fresh = ensure_run(synced, "anna", monday)
    run = open_run(fresh, "anna")
    expect(run is not None and run.run_id.endswith(":2"), f"{run}")


def test_the_assignment_dates_limit_the_exercise() -> None:
    """Before the start and after the end nothing is due."""
    state = _state(assignment={"start_date": "2026-12-17", "end_date": "2026-12-24"})
    expect(due_assignment(state, "anna", WED) is None, "not yet")
    inside = "2026-12-18T10:00:00+00:00"
    expect(due_assignment(state, "anna", inside) is not None, "due inside the window")
    after = "2026-12-25T10:00:00+00:00"
    expect(due_assignment(state, "anna", after) is None, "after the end")

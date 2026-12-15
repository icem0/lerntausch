"""
The periods of v0.17.1: daily, weekly and monthly exercises and the dates.

Pinned here: when a period begins (default Monday 00:00, local time), that a
child passes a weekly exercise once per week, that an open run expires when
its period ends (neither passed nor failed) and a new one starts, and that the
start and end dates limit an exercise.
"""

from __future__ import annotations

from datetime import UTC
from zoneinfo import ZoneInfo

import pytest

from custom_components.lerntausch.logic import Child, State, Task, TaskKind, TaskSet, Workflow
from custom_components.lerntausch.logic.exercise_periods import in_window, period_start
from custom_components.lerntausch.logic.exercise_runs import (
    due_exercise,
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
            "required": 1, "all_children": True, "repeat": "weekly", **data}
    return exercise_from_subentry("uebung-mathe", base)


def _state(**data: object) -> State:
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
    )


def _solve(state: State, answer: str, now: str) -> State:
    flow = Workflow()
    state = flow.start_challenge(state, "anna", now, seed=1, budgets=NO_LOCK)
    challenge_id = state.challenges[-1].challenge_id
    return flow.submit_answer(state, challenge_id, answer, now, budgets=NO_LOCK)


def test_the_period_fields_are_checked() -> None:
    """Defaults Monday 00:00; a bad time, day or date order is refused."""
    data = normalise_exercise_data({"name": "M", "repeat": "monthly", "period_time": "7:05"})
    expect(data["period_time"] == "07:05" and data["period_weekday"] == 0, f"{data}")
    for bad in ({"period_time": "25:00"}, {"period_day": 31},
                {"start_date": "2026-12-20", "end_date": "2026-12-01"}):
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
    state = _solve(_state(), "a", WED)
    expect(due_exercise(state, "anna", "2026-12-18T10:00:00+00:00") is None, "this week done")
    monday = "2026-12-20T23:30:00+00:00"  # Monday 00:30 in Berlin
    expect(due_exercise(state, "anna", monday) is not None, "next week due")


def test_an_open_run_expires_with_its_period() -> None:
    """Neither passed nor failed; the next week starts a new run."""
    state = ensure_run(_state(), "anna", WED, seed=1)
    monday = "2026-12-20T23:30:00+00:00"
    synced = sync_runs(state, monday)
    expect(synced.exercise_runs[0].status == "expired", f"{synced.exercise_runs}")
    fresh = ensure_run(synced, "anna", monday, seed=1)
    run = open_run(fresh, "anna")
    expect(run is not None and run.run_id.endswith(":2"), f"{run}")


def test_the_dates_limit_the_exercise() -> None:
    """Before the start and after the end nothing is due."""
    exercise = _exercise(start_date="2026-12-17", end_date="2026-12-24")
    expect(not in_window(exercise, WED), "before the start")
    expect(in_window(exercise, "2026-12-24T22:30:00+00:00"), "the last day counts")
    expect(not in_window(exercise, "2026-12-24T23:30:00+00:00"), "after the end (Berlin)")
    state = _state(start_date="2026-12-17")
    expect(due_exercise(state, "anna", WED) is None, "not yet")

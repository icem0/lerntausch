"""
The exercises of v0.20.0: a task definition with a pass grade on the assignment.

Pinned here: the subentry data, that a child gets only the tasks of its run
(drawn live and fresh), that only the first try counts, that a closed window is
"not tried", that a passing grade grants the reward once, and when the next run
is due.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.lerntausch.logic import (
    Child,
    ExerciseAssignment,
    State,
    Task,
    TaskKind,
    TaskSet,
    Workflow,
    solved_pairs,
)
from custom_components.lerntausch.logic.exercise_runs import due_assignment, open_run, sync_runs
from custom_components.lerntausch.logic.exercises import (
    exercise_from_subentry,
    exercise_id_for_name,
    exercise_to_subentry,
    normalise_exercise_data,
    reconcile_exercises,
)
from custom_components.lerntausch.logic.models import state_from_json, state_to_json


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


NOW = "2026-12-16T10:00:00+00:00"
LATER = "2026-12-16T12:00:00+00:00"
NO_LOCK = (3, 30, 0)


def _task(n: int) -> Task:
    return Task(task_id=f"t{n}", kind=TaskKind.MC,
                payload={"question": f"{n}?", "options": ["a", "b"], "correct": "a", "grade": 3})


def _assignment(**data: object) -> ExerciseAssignment:
    base = {
        "exercise_id": "uebung-mathe",
        "child_id": "anna",
        "reward": "Tablet",
        "pass_grade": 3,
    }
    return ExerciseAssignment(**{"assignment_id": "zuteilung-anna-mathe", **base, **data})


def _state(assignment: dict[str, object] | None = None, **exercise: object) -> State:
    data = {"name": "Mathe", "source": "tasks", "task_ids": ["t1", "t2", "t3"], "count": 3,
            **exercise}
    return State(
        children=(Child(child_id="anna", name="Anna", grade=3),),
        tasks=tuple(_task(n) for n in (1, 2, 3, 4)),
        task_sets=(TaskSet(set_id="s", name="S", all_children=True,
                           task_ids=("t1", "t2", "t3", "t4")),),
        exercises=(exercise_from_subentry("uebung-mathe", data),),
        assignments=(_assignment(**(assignment or {})),),
    )


def _answer(state: State, answer: str, now: str = NOW) -> State:
    flow = Workflow()
    done = {one.challenge_id for one in state.results}
    waiting = [one for one in state.challenges if one.challenge_id not in done]
    current = state if waiting else flow.start_challenge(
        state, "anna", now, seed=1, budgets=NO_LOCK
    )
    challenge_id = current.challenges[-1].challenge_id
    while not any(one.challenge_id == challenge_id for one in current.results):
        current = flow.submit_answer(current, challenge_id, answer, now, budgets=NO_LOCK)
    return current


def test_the_subentry_data_is_normalised_and_legacy_fields_drop() -> None:
    """Defaults filled in, X capped by the fixed list, legacy fields tolerated but gone."""
    data = normalise_exercise_data({"name": " Mathe ", "source": "tasks", "task_ids": ["a", "b"],
                                    "count": 10, "required": 2, "reward": "Eis",
                                    "all_children": True, "child_ids": ["anna"]})
    expect(data["count"] == 2, f"capped: {data}")
    expect(data["repeat"] == "once" and data["enabled"] is True, "defaults")
    expect("required" not in data and "reward" not in data, "legacy fields leave")
    expect(exercise_to_subentry(exercise_from_subentry("x", data)) == data, "roundtrip")
    expect(exercise_id_for_name("Mathe Woche") == "uebung-mathe-woche", "the id")
    for broken in ({"name": "x", "count": 0}, {"name": ""},
                   {"name": "x", "source": "tasks"}, {"name": "x", "repeat": "often"}):
        with pytest.raises(ValueError):
            normalise_exercise_data(broken)


def test_a_child_gets_only_the_tasks_of_its_run_and_passes_with_its_grade() -> None:
    """Three right first tries of three give grade 1, pass and grant the reward once."""
    state = _state()
    first = _answer(state, "a")
    run = open_run(first, "anna")
    expect(run is not None and len(run.task_ids) == 1, f"run draws live: {run}")
    expect(first.challenges[-1].task.task_id in run.task_ids, "a task of the run")
    second = _answer(first, "a")
    third = _answer(second, "a")
    run = third.exercise_runs[0]
    expect(run.status == "passed" and run.grade == 1, f"passed with 1: {run}")
    expect(solved_pairs(second, third) == (("anna", "Tablet"),), "the pass grants the reward")
    expect("Tablet" in third.children[0].privileges, "and the privilege")
    expect(due_assignment(third, "anna", LATER) is None, "once: nothing more is due")
    with pytest.raises(ValueError, match="no exercise task"):
        Workflow().start_challenge(third, "anna", LATER, seed=1)


def test_a_grade_worse_than_the_pass_grade_fails_and_does_not_grant() -> None:
    """Two of three right is grade 3; pass grade 2 fails the run."""
    state = _state(assignment={"pass_grade": 2})
    state = _answer(state, "a")
    state = _answer(state, "a")
    failed = _answer(state, "b")
    run = failed.exercise_runs[0]
    expect(run.status == "failed" and run.grade == 3, f"failed with 3: {run}")
    expect(not any("Tablet" in child.privileges for child in failed.children), "no reward")


def test_only_the_first_try_counts() -> None:
    """A wrong first answer stays wrong even if the second is right."""
    state = _state(max_attempts=2)
    flow = Workflow()
    offered = flow.start_challenge(state, "anna", NOW, seed=1)
    cid = offered.challenges[-1].challenge_id
    after = flow.submit_answer(flow.submit_answer(offered, cid, "b", NOW), cid, "a", NOW)
    expect(after.exercise_runs[0].wrong == (offered.challenges[-1].task.task_id,), "wrong")


def test_a_closed_window_is_not_tried_and_a_retry_waits() -> None:
    """The expired task comes back; after a failed run the retry waits its minutes."""
    state = _state(expiry_minutes=5, retry_minutes=60, count=2,
                   assignment={"pass_grade": 1})
    offered = Workflow().start_challenge(state, "anna", NOW, seed=1)
    expired_task = offered.challenges[-1].task.task_id
    later = Workflow().start_challenge(offered, "anna", "2026-12-16T10:10:00+00:00", seed=2)
    run = later.exercise_runs[0]
    expect(expired_task not in run.wrong and expired_task not in run.right, "not tried")
    expect(len(run.task_ids) <= 2, f"the run draws live: {run.task_ids}")
    failed = _answer(_answer(later, "b", "2026-12-16T10:10:00+00:00"), "b",
                     "2026-12-16T10:10:00+00:00")
    expect(failed.exercise_runs[0].status == "failed", "two wrong fail")
    expect(due_assignment(failed, "anna", "2026-12-16T10:30:00+00:00") is None, "still waiting")
    again = Workflow().start_challenge(failed, "anna", "2026-12-16T11:20:00+00:00", seed=3)
    expect(len(again.exercise_runs) == 2, "a new run after the wait")


def test_the_runs_are_stored_and_read_back() -> None:
    """The runs travel with the store; exercises and assignments stay out."""
    expect("exercise_runs" not in state_to_json(_state()), "no runs, no key")
    first = _answer(_state(), "a")
    stored = state_to_json(first)
    expect(len(stored["exercise_runs"]) == 1, f"{sorted(stored)}")
    expect("exercises" not in stored and "assignments" not in stored, "config stays out")
    back = state_from_json(stored)
    expect(back.exercise_runs == first.exercise_runs, "read back")


def test_again_starts_a_new_run_with_fresh_tasks_first() -> None:
    """A filter exercise of two out of four draws the other two next time."""
    state = _state(source="filter", task_ids=[], count=2, repeat="again")
    passed = _answer(_answer(state, "a"), "a")
    expect(passed.exercise_runs[0].status == "passed", "two right of two pass")
    nxt = Workflow().start_challenge(passed, "anna", LATER, seed=4)
    first, second = nxt.exercise_runs
    expect(second.status == "open", "the new run is open")
    expect(not set(first.task_ids) & set(second.task_ids), f"fresh: {first} {second}")
    expect(replace(second, task_ids=()).status == "open", "open")


def test_an_exercise_loses_the_tasks_the_entry_does_not_know() -> None:
    """A task that is gone leaves the exercise; one without any task falls back."""
    exercise = exercise_from_subentry(
        "uebung-mathe",
        {"name": "Mathe", "source": "tasks", "task_ids": ["t1", "t2", "t3"], "count": 3,
         "required": 2, "all_children": True, "reward": "Tablet"},
    )
    kept, notes = reconcile_exercises([exercise], {"t1", "t2"})
    expect(kept[0].task_ids == ("t1", "t2"), f"the tasks that are there: {kept[0]}")
    expect(kept[0].source == "tasks", "the rest stays")
    expect(notes == ["exercise_task_ids_without_task: uebung-mathe: ['t3']"], f"{notes}")
    empty, notes = reconcile_exercises([exercise], {"t9"})
    expect(empty[0].source == "filter" and empty[0].task_ids == (), f"{empty[0]}")
    expect(empty[0].name == "Mathe" and empty[0].count == 3, "the exercise stays")
    expect(len(notes) == 1, f"{notes}")
    untouched, notes = reconcile_exercises([exercise], {"t1", "t2", "t3"})
    expect(untouched == (exercise,) and not notes, "nothing to repair")


def _switched(state: State, *, on: bool) -> State:
    (exercise,) = state.exercises
    return replace(state, exercises=(replace(exercise, enabled=on),))


def test_a_paused_exercise_starts_no_run_and_its_open_run_expires() -> None:
    """The switch "Aktiv" of the exercise pauses it; switched on, a new run starts."""
    paused = _state(enabled=False)
    expect(due_assignment(paused, "anna", NOW) is None, "nothing is due")
    with pytest.raises(ValueError, match="no exercise task"):
        Workflow().start_challenge(paused, "anna", NOW)
    running = Workflow().start_challenge(_state(), "anna", NOW)
    stopped = sync_runs(_switched(running, on=False), NOW)
    expect(open_run(stopped, "anna") is None, "no open run")
    expect([run.status for run in stopped.exercise_runs] == ["expired"], "not failed")
    expect(due_assignment(stopped, "anna", LATER) is None, "still paused")
    expect(due_assignment(_switched(stopped, on=True), "anna", LATER) is not None, "due again")

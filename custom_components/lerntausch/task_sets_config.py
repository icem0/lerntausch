"""
The task sets of an entry, read from its ``task_set`` subentries.

A task set is config like a task or a rule (:mod:`.logic.task_sets`): the
subentries are the source of truth, and the derive copies them into
``State.task_sets`` -- left out of the store, because they are rebuilt from the
subentries on every derive. Task and child ids the entry no longer configures
are left out of the runtime copy, so a set never names a task that is gone.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .content_store import subentries_of
from .logic import (
    TASK_SET_SUBENTRY_TYPE,
    State,
    TaskSet,
    reconcile_task_sets,
    task_sets_from_subentries,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

__all__ = ["configured_task_sets", "derive_assignments", "derive_exercises", "derive_task_sets"]


def configured_task_sets(entry: ConfigEntry) -> tuple[TaskSet, ...]:
    """Return the task sets an entry's ``task_set`` subentries configure."""
    subentries = subentries_of(entry, TASK_SET_SUBENTRY_TYPE)
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return task_sets_from_subentries(pairs)


def derive_task_sets(state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
    """Return ``state`` with the entry's task sets, plus a note for an unreadable one."""
    try:
        sets = configured_task_sets(entry)
    except ValueError as err:
        return replace(state, task_sets=()), (f"unreadable_task_sets: {err}",)
    reconciled = reconcile_task_sets(
        sets,
        (task.task_id for task in state.tasks),
        (child.child_id for child in state.children),
    )
    return replace(state, task_sets=reconciled), ()


def derive_exercises(state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
    """
    Return ``state`` with the entry's exercises (v0.17.0), plus a note for an unreadable one.

    The exercises are **reconciled** against the tasks the entry knows, like the
    task sets: an exercise that names a task which is gone keeps the tasks that
    are there, and an exercise left without any task falls back to the filter
    source. Without that, a stale exercise would name a task no run can draw --
    and the child would get nothing at all, because an entry with an exercise
    hands out only the tasks of its runs.
    """
    from .logic.exercises import (
        EXERCISE_SUBENTRY_TYPE,
        exercises_from_subentries,
        reconcile_exercises,
    )

    subentries = subentries_of(entry, EXERCISE_SUBENTRY_TYPE)
    try:
        exercises = exercises_from_subentries((one.unique_id, one.data) for one in subentries)
    except ValueError as err:
        return replace(state, exercises=()), (f"unreadable_exercises: {err}",)
    reconciled, notes = reconcile_exercises(
        exercises, {task.task_id for task in state.tasks}
    )
    return replace(state, exercises=reconciled), tuple(notes)


def derive_assignments(state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
    """
    Return ``state`` with the entry's assignments (v0.20.0), plus a note if unreadable.

    Assignments that name an exercise or child the entry no longer configures are
    left out of the runtime copy, so an assignment never reaches a gone object.
    """
    from .logic.assignments import (
        ASSIGNMENT_SUBENTRY_TYPE,
        assignments_from_subentries,
        reconcile_assignments,
    )

    subentries = subentries_of(entry, ASSIGNMENT_SUBENTRY_TYPE)
    try:
        assignments = assignments_from_subentries(
            (one.unique_id, one.data) for one in subentries
        )
    except ValueError as err:
        return replace(state, assignments=()), (f"unreadable_assignments: {err}",)
    reconciled = reconcile_assignments(
        assignments,
        (one.exercise_id for one in state.exercises),
        (child.child_id for child in state.children),
    )
    return replace(state, assignments=reconciled), ()

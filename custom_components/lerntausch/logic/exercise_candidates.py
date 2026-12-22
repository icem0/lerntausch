"""
Which tasks a run of an exercise may draw for a child.

An exercise says *which* tasks by a fixed list or by a filter over the tasks
of the entry; *who* gets it says the assignment alone (v1.3.0). This module
turns that into the list of candidate tasks. The draw itself happens live in :mod:`.exercise_runs`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .catalog import catalog_topics_of
from .catalog_query import task_subject_of
from .selector_pool import is_generated, task_grade, task_offered

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .exercises import Exercise
    from .models import Child, State, Task

__all__ = ["candidates_for", "exercise_subject_of"]


def _matches(state: State, exercise: Exercise, task: Task) -> bool:
    """Whether a task passes the filter of a filter exercise."""
    payload = task.payload
    if exercise.filter_subject and (
        task_subject_of(task.task_id, task.kind.value, payload) != exercise.filter_subject
    ):
        return False
    if exercise.filter_grade is not None and task_grade(task) != exercise.filter_grade:
        return False
    if exercise.filter_lang and payload.get("lang") != exercise.filter_lang:
        return False
    if exercise.filter_school_type and payload.get("school_type") != exercise.filter_school_type:
        return False
    if exercise.filter_tags:
        own = payload.get("tags")
        tags = {*(own if isinstance(own, list) else ()), *catalog_topics_of(task.task_id)}
        if not tags & set(exercise.filter_tags):
            return False
    if exercise.filter_set_ids:
        members = {
            task_id
            for one in state.task_sets
            if one.set_id in exercise.filter_set_ids
            for task_id in one.task_ids
        }
        if task.task_id not in members:
            return False
    return True


def candidates_for(state: State, exercise: Exercise, child: Child) -> list[Task]:
    """
    Return the tasks a run of this exercise may draw for this child.

    A fixed list is taken as the parent chose it (only the child's exceptions
    take a task away), and so is every match of a filter: the parent sees the
    same tasks on the form. Only a filter from before v1.3.0 (``legacy_sets``)
    still works on what the child gets through its task sets, class switch
    included.
    """
    tasks = [task for task in state.tasks if not is_generated(task)]
    hidden = set(child.blocked_task_ids)
    if exercise.source == "tasks":
        by_id = {task.task_id: task for task in tasks}
        return [
            by_id[task_id]
            for task_id in exercise.task_ids
            if task_id in by_id and task_id not in hidden
        ]
    if not exercise.legacy_sets:
        return [
            task
            for task in tasks
            if task.task_id not in hidden and _matches(state, exercise, task)
        ]
    from .selector import next_grade  # noqa: PLC0415 -- the selector imports this module's peers

    grade = next_grade(child)
    return [
        task
        for task in tasks
        if task_offered(child, grade, task, state.task_sets) and _matches(state, exercise, task)
    ]


def exercise_subject_of(exercise: Exercise, candidates: Sequence[Task]) -> str:
    """Return the Fach a run counts for: the filter's subject, else the first task's."""
    if exercise.filter_subject:
        return exercise.filter_subject
    for task in candidates:
        subject = task_subject_of(task.task_id, task.kind.value, task.payload)
        if subject:
            return subject
    return ""



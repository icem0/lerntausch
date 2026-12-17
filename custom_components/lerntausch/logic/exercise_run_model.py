"""
The data of one exercise run: its fields, its stored JSON and its lookups.

A run (:class:`ExerciseRun`) belongs to the child and exercise of its
assignment; it lives in the stored state so it survives a restart. The logic
that moves a run lives in :mod:`.exercise_runs`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .json_helpers import _as_mapping

if TYPE_CHECKING:
    from .assignments import ExerciseAssignment
    from .exercises import Exercise
    from .models import State

__all__ = [
    "EXPIRED",
    "FAILED",
    "KEPT_RUNS",
    "OPEN",
    "PASSED",
    "ExerciseRun",
    "assignment_of",
    "exercise_of",
    "run_from_json",
]

OPEN, PASSED, FAILED, EXPIRED = "open", "passed", "failed", "expired"
#: The finished runs kept per child and exercise (the history).
KEPT_RUNS = 30


@dataclass(frozen=True)
class ExerciseRun:
    """One child's run at one exercise: the drawn tasks and what came of them."""

    run_id: str
    exercise_id: str
    child_id: str
    started_at: str
    task_ids: tuple[str, ...] = ()
    status: str = OPEN
    right: tuple[str, ...] = ()
    wrong: tuple[str, ...] = ()
    #: The challenges of this run, and the ones already counted.
    challenge_ids: tuple[str, ...] = ()
    counted: tuple[str, ...] = ()
    finished_at: str = ""
    #: The assignment that started the run (v0.20.0).
    assignment_id: str = ""
    #: The subject the run counts for (the grade's Fach).
    subject: str = ""
    #: The classic grade 1..6, set when the run ends.
    grade: int | None = None


_TEXT = ("run_id", "exercise_id", "child_id", "started_at", "status", "finished_at")
_OPTIONAL_TEXT = ("assignment_id", "subject")
_LISTS = ("task_ids", "right", "wrong", "challenge_ids", "counted")


def run_from_json(value: object) -> ExerciseRun:
    """Build a run from its stored JSON, refusing a broken one."""
    mapping = _as_mapping(value, "exercise run")
    fields: dict[str, object] = {}
    for key in _TEXT:
        text = mapping.get(key, "" if key == "finished_at" else None)
        if not isinstance(text, str):
            msg = f"exercise run: {key} must be text, got {text!r}"
            raise ValueError(msg)
        fields[key] = text
    for key in _OPTIONAL_TEXT:
        text = mapping.get(key, "")
        if not isinstance(text, str):
            msg = f"exercise run: {key} must be text, got {text!r}"
            raise ValueError(msg)
        fields[key] = text
    for key in _LISTS:
        items = mapping.get(key, [])
        if not isinstance(items, list) or not all(isinstance(one, str) for one in items):
            msg = f"exercise run: {key} must be a list of ids"
            raise ValueError(msg)
        fields[key] = tuple(items)
    grade = mapping.get("grade")
    if grade is not None and (isinstance(grade, bool) or not isinstance(grade, int)):
        msg = f"exercise run: grade must be an integer or null, got {grade!r}"
        raise ValueError(msg)
    fields["grade"] = grade
    if fields["status"] not in (OPEN, PASSED, FAILED, EXPIRED):
        msg = f"exercise run: unknown status {fields['status']!r}"
        raise ValueError(msg)
    return ExerciseRun(**fields)  # type: ignore[arg-type]


def exercise_of(state: State, run: ExerciseRun) -> Exercise | None:
    """Return the configured exercise of a run, ``None`` when it is gone."""
    return next((one for one in state.exercises if one.exercise_id == run.exercise_id), None)


def assignment_of(state: State, run: ExerciseRun) -> ExerciseAssignment | None:
    """Return the assignment of a run; a legacy run falls back to its exercise+child."""
    if run.assignment_id:
        return next(
            (one for one in state.assignments if one.assignment_id == run.assignment_id), None
        )
    return next(
        (
            one
            for one in state.assignments
            if one.exercise_id == run.exercise_id and one.child_id == run.child_id
        ),
        None,
    )



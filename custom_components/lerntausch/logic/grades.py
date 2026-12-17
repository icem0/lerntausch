"""
The **grades** (Noten) of a run and the subject average (v0.20.0).

A run ends with a classic school grade from 1 (everything right) to 6
(everything wrong), read off the share of right answers:

    >= 90 % -> 1, >= 70 % -> 2, >= 50 % -> 3, >= 40 % -> 4, >= 20 % -> 5, else 6

Only answered tasks count; a task whose window closed without an answer is *not
tried* and stays out of the share (as it always did).

The **subject grade** of a child is the average of its finished runs in that
subject. ``window`` limits it to the last N runs (``None`` or ``0`` = all); the
entry's option carries the default of 10 (:mod:`.options`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from .exercise_runs import ExerciseRun

__all__ = [
    "DEFAULT_GRADE_WINDOW",
    "GRADE_MAX",
    "GRADE_MIN",
    "GRADE_THRESHOLDS",
    "grade_for",
    "subject_grade",
    "subject_grades",
]

GRADE_MIN = 1
GRADE_MAX = 6
#: ``(minimum percent right, grade)`` from best to worst; below the last is 6.
GRADE_THRESHOLDS: tuple[tuple[float, int], ...] = (
    (90.0, 1),
    (70.0, 2),
    (50.0, 3),
    (40.0, 4),
    (20.0, 5),
)
DEFAULT_GRADE_WINDOW = 10
#: The statuses of a finished run that count for the grade.
_FINISHED = ("passed", "failed")


def grade_for(right: int, total: int) -> int | None:
    """Return the classic grade 1..6 for ``right`` of ``total``, or ``None``."""
    if total <= 0 or right < 0 or right > total:
        return None
    percent = right * 100.0 / total
    for threshold, grade in GRADE_THRESHOLDS:
        if percent >= threshold:
            return grade
    return GRADE_MAX


def _finished(
    runs: Iterable[ExerciseRun], child_id: str, subject: str | None = None
) -> list[ExerciseRun]:
    picked = [
        run
        for run in runs
        if run.child_id == child_id
        and run.status in _FINISHED
        and run.grade is not None
        and (subject is None or run.subject == subject)
    ]
    picked.sort(key=lambda one: one.finished_at or one.started_at)
    return picked


def subject_grade(
    runs: Iterable[ExerciseRun],
    child_id: str,
    subject: str,
    window: int | None = None,
) -> float | None:
    """Return the average grade of the last ``window`` finished runs (``None`` = all)."""
    picked = _finished(tuple(runs), child_id, subject)
    if window is not None and window > 0:
        picked = picked[-window:]
    if not picked:
        return None
    return sum(run.grade for run in picked if run.grade is not None) / len(picked)


def subject_grades(
    runs: Iterable[ExerciseRun],
    child_id: str,
    window: int | None = None,
) -> dict[str, float]:
    """Return the subject average of every subject the child has a finished run in."""
    all_runs = tuple(runs)
    subjects = sorted(
        {run.subject for run in _finished(all_runs, child_id) if run.subject}
    )
    grades: dict[str, float] = {}
    for subject in subjects:
        average = subject_grade(all_runs, child_id, subject, window)
        if average is not None:
            grades[subject] = average
    return grades

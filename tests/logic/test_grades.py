"""
The grades (Noten) of v0.20.0: 1..6 from the share of right answers.

Pinned here: the classic step table, that only answered tasks count (an expired
task is not tried), and the subject average over the last N finished runs
(0/None = all; a child without finished runs has no subject grade).
"""

from __future__ import annotations

from custom_components.lerntausch.logic.exercise_runs import ExerciseRun
from custom_components.lerntausch.logic.grades import (
    DEFAULT_GRADE_WINDOW,
    grade_for,
    subject_grade,
    subject_grades,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _run(n: int, grade: int | None, subject: str = "math", status: str = "failed") -> ExerciseRun:
    return ExerciseRun(
        run_id=f"uebung-mathe:anna:{n}",
        exercise_id="uebung-mathe",
        child_id="anna",
        started_at=f"2026-12-{n:02d}T10:00:00+00:00",
        status=status,
        finished_at=f"2026-12-{n:02d}T10:10:00+00:00",
        subject=subject,
        grade=grade,
    )


def test_the_grade_table() -> None:
    """>=90 % is 1, >=70 % 2, >=50 % 3, >=40 % 4, >=20 % 5, below 6."""
    expect(grade_for(9, 10) == 1 and grade_for(10, 10) == 1, "90 % and all right")
    expect(grade_for(7, 10) == 2 and grade_for(6, 7) == 2, "70 %")
    expect(grade_for(5, 10) == 3 and grade_for(1, 2) == 3, "50 %")
    expect(grade_for(4, 10) == 4 and grade_for(3, 7) == 4, "40 %")
    expect(grade_for(2, 10) == 5 and grade_for(1, 4) == 5, "20 %")
    expect(grade_for(1, 10) == 6 and grade_for(0, 3) == 6, "below 20 %")
    expect(grade_for(0, 0) is None and grade_for(2, 1) is None, "no total, impossible")


def test_the_subject_average_uses_the_last_n_finished_runs() -> None:
    """Average of the last N finished runs per subject; unreadable/expired runs count not."""
    runs = [
        _run(1, 4),
        _run(2, 2),
        _run(3, 1, status="passed"),
        _run(4, 5, status="expired"),
        _run(5, 3, subject="german"),
        _run(6, None, status="open"),
    ]
    expect(abs(subject_grade(runs, "anna", "math", 2) - 1.5) < 1e-9, "last two: 2 and 1")
    expect(abs(subject_grade(runs, "anna", "math", 0) - 7 / 3) < 1e-9, "all finished math")
    expect(subject_grade([], "anna", "math") is None, "no finished run, no grade")
    grades = subject_grades(runs, "anna", DEFAULT_GRADE_WINDOW)
    expect(set(grades) == {"math", "german"}, f"{grades}")
    expect(abs(grades["german"] - 3.0) < 1e-9, f"{grades}")

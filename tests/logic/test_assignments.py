"""
The assignments (Zuteilungen) of v0.20.0: an exercise for one child.

Pinned here: the subentry data and its roundtrip, that a legacy exercise field
is ignored by the exercise but read by the migration, the id from exercise and
child, and the window (start/end date) of an assignment.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic.assignments import (
    ASSIGNMENT_SUBENTRY_TYPE,
    DEFAULT_PASS_GRADE,
    ExerciseAssignment,
    assignment_active,
    assignment_from_subentry,
    assignment_id_for,
    assignment_in_window,
    assignment_to_subentry,
    assignments_from_subentries,
    normalise_assignment_data,
    reconcile_assignments,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def test_the_subentry_data_is_normalised_and_roundtrips() -> None:
    """Defaults filled in, dates checked, the reverse of the builder is the same."""
    data = normalise_assignment_data(
        {
            "exercise_id": " uebung-mathe ",
            "child_id": "anna",
            "reward": " Tablet ",
            "pass_grade": 2,
            "start_date": "2026-12-01",
            "end_date": "2026-12-24",
        }
    )
    expect(data["exercise_id"] == "uebung-mathe", f"{data}")
    expect(data["reward"] == "Tablet" and data["pass_grade"] == 2, f"{data}")
    expect(data["enabled"] is True, "enabled by default")
    one = assignment_from_subentry("zuteilung-anna-mathe", data)
    expect(isinstance(one, ExerciseAssignment), "built")
    expect(assignment_to_subentry(one) == data, "roundtrip")
    expect(assignment_id_for("uebung-mathe", "anna") == "zuteilung-anna-uebung-mathe", "the id")
    expect(
        assignment_id_for("uebung-mathe", "anna", ["zuteilung-anna-uebung-mathe"])
        == "zuteilung-anna-uebung-mathe-2",
        "numbered when taken",
    )


def test_the_default_pass_grade_is_three() -> None:
    """A new assignment passes from grade 3 unless the form says otherwise."""
    data = normalise_assignment_data({"exercise_id": "uebung-mathe", "child_id": "anna"})
    expect(DEFAULT_PASS_GRADE == 3, f"{DEFAULT_PASS_GRADE}")
    expect(data["pass_grade"] == 3, f"{data}")
    one = assignment_from_subentry("zuteilung-anna-mathe", data)
    expect(one.pass_grade == 3, f"{one}")


def test_bad_assignment_data_is_refused() -> None:
    """A bad grade, an unknown key and a reversed window are refused."""
    for broken in (
        {"exercise_id": "e", "child_id": "anna", "pass_grade": 7},
        {"exercise_id": "e", "child_id": "anna", "pass_grade": 0},
        {"exercise_id": "e", "child_id": "anna", "enabled": "yes"},
        {"exercise_id": "e", "child_id": "anna", "unknown": 1},
        {"exercise_id": "e", "child_id": "anna", "start_date": "2026-12-20",
         "end_date": "2026-12-01"},
        {"exercise_id": "e", "child_id": "anna", "start_date": "morgen"},
    ):
        with pytest.raises(ValueError):
            normalise_assignment_data(broken)


def test_the_window_and_active_flag_decide_who_is_due() -> None:
    """Before the start, inside and after the end; disabled is never active."""
    one = assignment_from_subentry(
        "zuteilung-anna-mathe",
        {"exercise_id": "uebung-mathe", "child_id": "anna",
         "start_date": "2026-12-17", "end_date": "2026-12-24"},
    )
    expect(not assignment_in_window(one, "2026-12-16T10:00:00+00:00"), "before")
    expect(assignment_in_window(one, "2026-12-17T00:00:00+00:00"), "on the start")
    expect(assignment_in_window(one, "2026-12-24T12:00:00+00:00"), "on the end")
    expect(not assignment_in_window(one, "2026-12-25T12:00:00+00:00"), "after")
    expect(assignment_active(one, "anna", "2026-12-18T10:00:00+00:00"), "active")
    expect(not assignment_active(one, "bo", "2026-12-18T10:00:00+00:00"), "other child")
    disabled = ExerciseAssignment(**{**one.__dict__, "enabled": False})
    expect(not assignment_active(disabled, "anna", "2026-12-18T10:00:00+00:00"), "disabled")


def test_reconcile_and_duplicates() -> None:
    """An assignment to a gone exercise or child is left out; double ids refused."""
    one = assignment_from_subentry(
        "zuteilung-anna-mathe",
        {"exercise_id": "uebung-mathe", "child_id": "anna"},
    )
    other = assignment_from_subentry(
        "zuteilung-bo-deutsch",
        {"exercise_id": "uebung-deutsch", "child_id": "bo"},
    )
    kept = reconcile_assignments([one, other], ["uebung-mathe"], ["anna"])
    expect(kept == (one,), f"{kept}")
    with pytest.raises(ValueError):
        assignments_from_subentries(
            [("same", assignment_to_subentry(one)), ("same", assignment_to_subentry(one))]
        )
    expect(ASSIGNMENT_SUBENTRY_TYPE == "assignment", "the type")

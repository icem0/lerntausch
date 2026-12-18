"""
The **assignments** (Zuteilungen) of an entry: who gets which exercise when.

An exercise says *which tasks* and *how many*; an assignment says *who* gets it,
*when* (a date window), *what for* (a reward) and *how good* it has to be (the
pass grade):

    {"exercise_id": "uebung-mathe", "child_id": "anna", "pass_grade": 3,
     "reward": "Tablet", "start_date": "2026-12-01", "end_date": "2026-12-24",
     "enabled": true}

It is a config subentry of the type ``assignment`` (``unique_id`` =
``zuteilung-<slug>``). The coordinator copies the assignments into
``State.assignments`` on every derive; they are not stored.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import TYPE_CHECKING

from .exercise_periods import parse_day
from .json_helpers import _as_mapping, _require_unique
from .timestamps import default_timezone, parse_timestamp
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = [
    "ASSIGNMENT_ID_PREFIX",
    "ASSIGNMENT_SUBENTRY_TYPE",
    "DEFAULT_PASS_GRADE",
    "MAX_PASS_GRADE",
    "MIN_PASS_GRADE",
    "ExerciseAssignment",
    "assignment_active",
    "assignment_from_subentry",
    "assignment_id_for",
    "assignment_in_window",
    "assignment_to_subentry",
    "assignments_from_subentries",
    "normalise_assignment_data",
    "reconcile_assignments",
]

ASSIGNMENT_SUBENTRY_TYPE = "assignment"
ASSIGNMENT_ID_PREFIX = "zuteilung-"
MAX_REWARD_CHARS = 80
MIN_PASS_GRADE = 1
MAX_PASS_GRADE = 6
DEFAULT_PASS_GRADE = 3
#: The keys of the subentry data, in a fixed order.
_KEYS = (
    "exercise_id", "child_id", "reward", "pass_grade", "start_date", "end_date", "enabled",
)


@dataclass(frozen=True)
class ExerciseAssignment:
    """One assignment: an exercise, a child, a window, a reward and a pass grade."""

    assignment_id: str
    exercise_id: str
    child_id: str
    pass_grade: int = DEFAULT_PASS_GRADE
    reward: str = ""
    start_date: str = ""
    end_date: str = ""
    enabled: bool = True


def _text(value: object, label: str) -> str:
    return validate_text(value, label).strip()


def _reward(value: object) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        msg = f"reward: expected text, got {value!r}"
        raise ValueError(msg)
    return value.strip()[:MAX_REWARD_CHARS]


def _pass_grade(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"pass_grade: expected a whole number from {MIN_PASS_GRADE} to {MAX_PASS_GRADE}"
        raise ValueError(msg)
    if not MIN_PASS_GRADE <= value <= MAX_PASS_GRADE:
        msg = f"pass_grade: expected {MIN_PASS_GRADE} to {MAX_PASS_GRADE}, got {value}"
        raise ValueError(msg)
    return value


def _dates(mapping: dict[str, object], data: dict[str, object]) -> None:
    first = parse_day(mapping.get("start_date"), "start_date")
    last = parse_day(mapping.get("end_date"), "end_date")
    if first and last and last < first:
        msg = "end_date: the end lies before the start"
        raise ValueError(msg)
    data["start_date"] = first.isoformat() if first else ""
    data["end_date"] = last.isoformat() if last else ""


def normalise_assignment_data(value: object) -> dict[str, object]:
    """Return the complete, validated subentry data of one assignment."""
    mapping = _as_mapping(value, "assignment")
    unknown = sorted(key for key in mapping if key not in _KEYS)
    if unknown:
        msg = f"assignment: unknown keys {unknown}"
        raise ValueError(msg)
    enabled = mapping.get("enabled", True)
    if not isinstance(enabled, bool):
        msg = f"enabled: expected true or false, got {enabled!r}"
        raise ValueError(msg)
    data: dict[str, object] = {
        "exercise_id": _text(mapping.get("exercise_id"), "exercise_id"),
        "child_id": _text(mapping.get("child_id"), "child_id"),
        "reward": _reward(mapping.get("reward")),
        "pass_grade": _pass_grade(mapping.get("pass_grade", DEFAULT_PASS_GRADE)),
        "enabled": enabled,
    }
    _dates(mapping, data)
    return data


def assignment_from_subentry(assignment_id: object, data: object) -> ExerciseAssignment:
    """Build a validated ``ExerciseAssignment`` from one subentry's ``unique_id`` and data."""
    identifier = validate_text(assignment_id, "assignment unique_id")
    clean = normalise_assignment_data(data)
    pass_grade = clean["pass_grade"]
    return ExerciseAssignment(
        assignment_id=identifier,
        exercise_id=str(clean["exercise_id"]),
        child_id=str(clean["child_id"]),
        pass_grade=pass_grade if isinstance(pass_grade, int) else DEFAULT_PASS_GRADE,
        reward=str(clean["reward"]),
        start_date=str(clean["start_date"]),
        end_date=str(clean["end_date"]),
        enabled=bool(clean["enabled"]),
    )


def assignments_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[ExerciseAssignment, ...]:
    """Build every configured assignment, refusing an id named twice."""
    assignments = tuple(assignment_from_subentry(key, data) for key, data in pairs)
    _require_unique("assignment unique_id", tuple(one.assignment_id for one in assignments))
    return assignments


def assignment_to_subentry(assignment: ExerciseAssignment) -> dict[str, object]:
    """Return the subentry data of ``assignment``, the reverse of the builder."""
    return {key: getattr(assignment, key) for key in _KEYS}


def reconcile_assignments(
    assignments: Iterable[ExerciseAssignment],
    exercise_ids: Iterable[str],
    child_ids: Iterable[str],
) -> tuple[ExerciseAssignment, ...]:
    """Return the assignments whose exercise and child the entry still configures."""
    exercises, children = set(exercise_ids), set(child_ids)
    return tuple(
        one for one in assignments
        if one.exercise_id in exercises and one.child_id in children
    )


def assignment_id_for(
    exercise_id: str, child_id: str, taken: Iterable[str] = ()
) -> str:
    """Return a new assignment id from the exercise and child: ``zuteilung-`` + slug."""
    raw = f"{child_id}-{exercise_id}"
    slug = "".join(char.lower() if char.isalnum() else "-" for char in raw)
    while "--" in slug:
        slug = slug.replace("--", "-")
    base = ASSIGNMENT_ID_PREFIX + (slug.strip("-") or "1")
    used = set(taken)
    candidate, number = base, 2
    while candidate in used:
        candidate, number = f"{base}-{number}", number + 1
    return candidate


def assignment_in_window(assignment: ExerciseAssignment, now: str) -> bool:
    """Whether ``now`` lies between the assignment's start and end date (inclusive)."""
    today = _today(now)
    first = parse_day(assignment.start_date, "start_date")
    last = parse_day(assignment.end_date, "end_date")
    return (first is None or today >= first) and (last is None or today <= last)


def assignment_active(assignment: ExerciseAssignment, child_id: str, now: str) -> bool:
    """Whether the assignment is enabled, meant for this child and inside its window."""
    return (
        assignment.enabled
        and assignment.child_id == child_id
        and assignment_in_window(assignment, now)
    )


def _today(now: str) -> date:
    moment = parse_timestamp("now", now)
    if not isinstance(moment, datetime):  # pragma: no cover -- parse_timestamp gives one
        msg = "now: expected a timestamp"
        raise ValueError(msg)
    return moment.astimezone(default_timezone()).date()

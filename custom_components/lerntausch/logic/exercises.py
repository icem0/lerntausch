"""
The **exercises** (Übungen) of an entry: what a child practises for a reward.

Since v0.17.0 a child no longer collects a reward per solved task. A parent
sets up an exercise instead:

    {"name": "Mathe-Woche", "enabled": true, "source": "filter",
     "filter_subject": "math", "count": 10, "required": 7,
     "all_children": false, "child_ids": ["anna"], "reward": "Tablet",
     "repeat": "once", "retry_minutes": 60}

* **which tasks** -- a filter (Fach, class, tags, task sets, language) over the
  tasks the child gets through its task sets, or a fixed list (``task_ids``);
* **how many** -- ``count`` (X) tasks per run, ``required`` (Y) of them right on
  the **first** try to pass;
* **who** -- ``all_children`` or the ticked ``child_ids``, like a task set;
* **what for** -- ``reward``, the name of a reward (a privilege); empty is fine;
* **again?** -- ``repeat`` ``once`` (one passed run is enough), ``again`` (a
  new run starts right after each one) or, since v0.17.1, ``daily``, ``weekly``
  and ``monthly`` (one pass per period, :mod:`.exercise_periods`), and
  ``retry_minutes``: after a failed run the child may start again after that
  wait (with ``once``, 0 = no new run); ``start_date``/``end_date`` limit it;
* the budgets of a task (``max_attempts``, ``expiry_minutes``; absent = the
  entry's) and whether a parent confirms each correct answer.

It is a config subentry of the type ``exercise`` (``unique_id`` = the exercise
id, ``uebung-<slug>``). The coordinator copies the exercises into
``State.exercises`` on every derive; they are not stored. The runs of a child
(:mod:`.exercise_runs`) are.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from .exercise_periods import parse_clock, parse_day
from .json_helpers import _as_mapping, _require_unique
from .task_sets import set_id_for_name
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Container, Iterable, Mapping

__all__ = [
    "EXERCISE_SUBENTRY_TYPE",
    "MAX_EXERCISE_COUNT",
    "REPEAT_MODES",
    "Exercise",
    "exercise_from_subentry",
    "exercise_id_for_name",
    "exercise_reaches",
    "exercise_to_subentry",
    "exercises_from_subentries",
    "normalise_exercise_data",
    "reconcile_exercises",
]

EXERCISE_SUBENTRY_TYPE = "exercise"
MAX_EXERCISE_COUNT = 50
MAX_RETRY_MINUTES = 7 * 24 * 60
SOURCES = ("filter", "tasks")
REPEAT_MODES = ("once", "again", "daily", "weekly", "monthly")

_LISTS = ("child_ids", "task_ids", "filter_tags", "filter_set_ids")
_TEXTS = ("reward", "filter_subject", "filter_lang")
_SWITCHES = {"enabled": True, "all_children": False, "require_approval": False}
_OPTIONAL_INTS = {"filter_grade": (1, 13), "max_attempts": (1, 20), "expiry_minutes": (1, 10080)}
_PERIOD = ("period_weekday", "period_day", "period_time", "start_date", "end_date")
_KEYS = (
    "name", "source", "count", "required", "repeat", "retry_minutes",
    *_LISTS, *_TEXTS, *_SWITCHES, *_OPTIONAL_INTS, *_PERIOD,
)


@dataclass(frozen=True)
class Exercise:
    """One exercise: which tasks, how many right, who, what for, and again or not."""

    exercise_id: str
    name: str
    count: int
    required: int
    enabled: bool = True
    source: str = "filter"
    task_ids: tuple[str, ...] = ()
    filter_subject: str = ""
    filter_grade: int | None = None
    filter_tags: tuple[str, ...] = ()
    filter_set_ids: tuple[str, ...] = ()
    filter_lang: str = ""
    all_children: bool = False
    child_ids: tuple[str, ...] = ()
    reward: str = ""
    repeat: str = "once"
    retry_minutes: int = 0
    require_approval: bool = False
    max_attempts: int | None = None
    expiry_minutes: int | None = None
    #: The period of ``daily``/``weekly``/``monthly`` and the dates (v0.17.1).
    period_weekday: int = 0
    period_day: int = 1
    period_time: str = "00:00"
    start_date: str = ""
    end_date: str = ""


def _ids(value: object, label: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list, got {type(value).__name__}"
        raise ValueError(msg)
    names: list[str] = []
    for index, item in enumerate(value):
        name = validate_text(item.strip() if isinstance(item, str) else item, f"{label}[{index}]")
        if name not in names:
            names.append(name)
    return names


def _int(value: object, label: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        msg = f"{label}: expected a whole number from {low} to {high}, got {value!r}"
        raise ValueError(msg)
    return value


def _choice(value: object, label: str, choices: tuple[str, ...]) -> str:
    if value not in choices:
        msg = f"{label}: expected one of {list(choices)}, got {value!r}"
        raise ValueError(msg)
    return str(value)


def normalise_exercise_data(value: object) -> dict[str, object]:
    """Return the complete, validated subentry data of one exercise."""
    mapping = _as_mapping(value, "exercise")
    unknown = sorted(key for key in mapping if key not in _KEYS)
    if unknown:
        msg = f"exercise: unknown keys {unknown}"
        raise ValueError(msg)
    name = validate_text(str(mapping.get("name") or "").strip(), "name")
    data: dict[str, object] = {
        "name": name[:80],
        "source": _choice(mapping.get("source", "filter"), "source", SOURCES),
    }
    for key in _LISTS:
        data[key] = _ids(mapping.get(key), key)
    for key in _TEXTS:
        text = mapping.get(key) or ""
        if not isinstance(text, str):
            msg = f"{key}: expected text, got {text!r}"
            raise ValueError(msg)
        data[key] = text.strip()
    for key, default in _SWITCHES.items():
        flag = mapping.get(key, default)
        if not isinstance(flag, bool):
            msg = f"{key}: expected true or false, got {flag!r}"
            raise ValueError(msg)
        data[key] = flag
    for key, (low, high) in _OPTIONAL_INTS.items():
        number = mapping.get(key)
        data[key] = None if number is None else _int(number, key, low, high)
    count = _int(mapping.get("count", 10), "count", 1, MAX_EXERCISE_COUNT)
    count = _source_count(data, count)
    data["count"] = count
    data["required"] = _int(mapping.get("required", count), "required", 1, count)
    data["repeat"] = _choice(mapping.get("repeat", "once"), "repeat", REPEAT_MODES)
    retry = mapping.get("retry_minutes", 0)
    data["retry_minutes"] = _int(retry, "retry_minutes", 0, MAX_RETRY_MINUTES)
    _period(mapping, data)
    return data


def _source_count(data: dict[str, object], count: int) -> int:
    """
    Settle the task list of the source; return the count it allows.

    A filter exercise has **no** task list. The form kept the ticked tasks when
    the source changed to the filter, and the exercise carried them unseen:
    once those tasks were deleted, every save was refused as "unknown tasks".
    """
    if data["source"] != "tasks":
        data["task_ids"] = []
        return count
    task_ids = data["task_ids"]
    if not isinstance(task_ids, list) or not task_ids:
        msg = "task_ids: an exercise of fixed tasks needs at least one task"
        raise ValueError(msg)
    return min(count, len(task_ids))


def _period(mapping: Mapping[str, object], data: dict[str, object]) -> None:
    """Add the validated period fields and dates (v0.17.1)."""
    data["period_weekday"] = _int(mapping.get("period_weekday", 0), "period_weekday", 0, 6)
    data["period_day"] = _int(mapping.get("period_day", 1), "period_day", 1, 28)
    hour, minute = parse_clock(mapping.get("period_time") or "00:00")
    data["period_time"] = f"{hour:02d}:{minute:02d}"
    first = parse_day(mapping.get("start_date"), "start_date")
    last = parse_day(mapping.get("end_date"), "end_date")
    if first and last and last < first:
        msg = "end_date: the end lies before the start"
        raise ValueError(msg)
    data["start_date"] = first.isoformat() if first else ""
    data["end_date"] = last.isoformat() if last else ""


def exercise_from_subentry(exercise_id: object, data: object) -> Exercise:
    """Build a validated ``Exercise`` from one subentry's ``unique_id`` and data."""
    identifier = validate_text(exercise_id, "exercise unique_id")
    clean = normalise_exercise_data(data)
    return Exercise(
        exercise_id=identifier,
        **{
            key: tuple(value) if isinstance(value, list) else value
            for key, value in clean.items()
        },  # type: ignore[arg-type]
    )


def exercises_from_subentries(pairs: Iterable[tuple[object, object]]) -> tuple[Exercise, ...]:
    """Build every configured exercise, refusing an id named twice."""
    exercises = tuple(exercise_from_subentry(key, data) for key, data in pairs)
    _require_unique("exercise unique_id", tuple(one.exercise_id for one in exercises))
    return exercises


def reconcile_exercises(
    exercises: Iterable[Exercise],
    known_task_ids: Container[str],
) -> tuple[tuple[Exercise, ...], list[str]]:
    """
    Return the exercises with the tasks the entry does not know any more left out.

    An exercise of fixed tasks names its tasks by id. A task the entry does not
    know -- it was deleted, or it was never configured -- cannot be drawn, so
    the runtime copy leaves it out, the way the task sets leave out a task that
    is gone. An exercise left without any task could not start at all, so it
    falls back to the **filter** source: it keeps its name, its quota and its
    reward and draws the tasks that reach the child.

    Every step is a named note, the shape the repair summary uses.
    """
    kept: list[Exercise] = []
    notes: list[str] = []
    for exercise in exercises:
        if exercise.source != "tasks":
            kept.append(exercise)
            continue
        unknown = [task_id for task_id in exercise.task_ids if task_id not in known_task_ids]
        if not unknown:
            kept.append(exercise)
            continue
        task_ids = tuple(task_id for task_id in exercise.task_ids if task_id in known_task_ids)
        if task_ids:
            kept.append(replace(exercise, task_ids=task_ids))
        else:
            kept.append(replace(exercise, source="filter", task_ids=()))
        notes.append(
            f"exercise_task_ids_without_task: {exercise.exercise_id}: {sorted(unknown)}"
        )
    return tuple(kept), notes


def exercise_to_subentry(exercise: Exercise) -> dict[str, object]:
    """Return the subentry data of ``exercise``, the reverse of the builder."""
    return {
        key: list(value) if isinstance(value, tuple) else value
        for key in _KEYS
        for value in (getattr(exercise, key),)
    }


#: Core wants subentry ``unique_id`` values unique across all types of an entry.
EXERCISE_ID_PREFIX = "uebung-"


def exercise_id_for_name(name: object, taken: Iterable[str] = ()) -> str:
    """Return a new exercise id from a name: ``uebung-`` and its slug, numbered when taken."""
    set_like = set_id_for_name(name, ())
    base = EXERCISE_ID_PREFIX + set_like.removeprefix("satz-")
    used = set(taken)
    candidate, number = base, 2
    while candidate in used:
        candidate, number = f"{base}-{number}", number + 1
    return candidate


def exercise_reaches(exercise: Exercise, child_id: str) -> bool:
    """Return whether an enabled exercise is meant for this child."""
    return exercise.enabled and (exercise.all_children or child_id in exercise.child_ids)

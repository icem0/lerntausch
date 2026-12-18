"""
The model of a **child** and its JSON roundtrip.

The child is the person in the rotation: its name, its class, the Home
Assistant account behind it, the privileges it has earned, the penalties it
has collected -- and, since **AP86**, the points, the level, the counters and
the badges of its game.

The model lives in a module of its own because it is the one with the most
fields and the most history: every later version added a field that had to
stay **optional**, so that a document written before it still loads. The
counters of AP38 (``lockout_count``/``streak``), the filters of AP58 and the
gamification of AP86 are all such fields -- a document without them decodes
with the defaults, and a document with a broken one is refused with a precise
message.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .json_helpers import (
    _as_int,
    _as_mapping,
    _as_optional_int,
    _as_optional_str,
    _as_optional_str_tuple,
    _as_str,
    _as_str_tuple,
    _expect_keys,
)
from .models_validation import validate_child
from .validation import (
    validate_counter,
    validate_lockout_count,
    validate_points,
    validate_streak,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["Child", "child_from_json"]


@dataclass(frozen=True)
class Child:
    """A child enrolled in the LernTausch rotation."""

    child_id: str
    name: str
    grade: int
    privileges: tuple[str, ...] = ()
    ha_user_id: str | None = None
    locked_until: str | None = None
    # The person: the class of v0.27.0 is configured and counts up every 1
    # September since its anchor school year (``logic/school.py``); the birth
    # year is the older way of naming a class, kept for an entry that configured
    # the class that way. ``grade_school_year`` is config, never stored.
    grade_school_year: int | None = None
    birth_year: int | None = None
    school_type: str | None = None
    # Strikes (the lockout grows with each) and the streak (two equal answers
    # in a row move the class one step).
    lockout_count: int = 0
    streak: int = 0
    # The gamification of AP86: the points the child collected, the level they
    # stand at, the counters behind it, the day streak and the badges it has
    # earned. All of them optional, so a document written before AP86 loads
    # unchanged -- and the points of a child that was already there start at
    # 0 (WORKINGPLAN §16.2, Q26: nothing is counted backwards).
    points: int = 0
    total_solved: int = 0
    total_correct: int = 0
    day_streak: int = 0
    last_active_day: str | None = None
    badges: tuple[str, ...] = ()
    # The per-child task filters (AP58); since v0.16.0 the blacklist of task ids
    # is the list of **exceptions**. Optional, so an older document still loads.
    allowed_task_ids: tuple[str, ...] = ()
    allowed_topics: tuple[str, ...] = ()
    blocked_task_ids: tuple[str, ...] = ()
    blocked_topics: tuple[str, ...] = ()
    #: Math questions of the class when none of the child's sets fits (config, never stored).
    generate_math: bool = True


def _as_count(mapping: Mapping[str, object], key: str) -> int:
    """
    Read a counter field, defaulting to 0 for a document written without it.

    The counters of AP38 (``lockout_count``, ``streak``) and of AP86 (the
    points, the totals, the day streak) are optional: a state document written
    before them does not carry them, and it still has to load.
    """
    value = mapping.get(key, 0)
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{key}: expected an integer, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def child_from_json(data: object) -> Child:
    """Build a validated ``Child`` from a plain dict or raise ``ValueError``."""
    mapping = _as_mapping(data, "child")
    _expect_keys(
        mapping,
        Child,
        "child",
        optional=(
            "ha_user_id",
            "birth_year",
            "school_type",
            "lockout_count",
            "streak",
            "points",
            "total_solved",
            "total_correct",
            "day_streak",
            "last_active_day",
            "badges",
            "allowed_task_ids",
            "allowed_topics",
            "blocked_task_ids",
            "blocked_topics",
            "generate_math",
            "grade_school_year",
        ),
    )
    child = Child(
        child_id=_as_str(mapping, "child_id"),
        name=_as_str(mapping, "name"),
        grade=_as_int(mapping, "grade"),
        privileges=_as_str_tuple(mapping, "privileges"),
        ha_user_id=_as_optional_str(mapping, "ha_user_id"),
        locked_until=_as_optional_str(mapping, "locked_until"),
        birth_year=_as_optional_int(mapping, "birth_year"),
        school_type=_as_optional_str(mapping, "school_type"),
        lockout_count=validate_lockout_count(_as_count(mapping, "lockout_count")),
        streak=validate_streak(_as_count(mapping, "streak")),
        points=validate_points(_as_count(mapping, "points")),
        total_solved=validate_counter(_as_count(mapping, "total_solved"), "total_solved"),
        total_correct=validate_counter(_as_count(mapping, "total_correct"), "total_correct"),
        day_streak=validate_counter(_as_count(mapping, "day_streak"), "day_streak"),
        last_active_day=_as_optional_str(mapping, "last_active_day"),
        badges=_as_optional_str_tuple(mapping, "badges"),
        allowed_task_ids=_as_optional_str_tuple(mapping, "allowed_task_ids"),
        allowed_topics=_as_optional_str_tuple(mapping, "allowed_topics"),
        blocked_task_ids=_as_optional_str_tuple(mapping, "blocked_task_ids"),
        blocked_topics=_as_optional_str_tuple(mapping, "blocked_topics"),
    )
    validate_child(child)
    return child

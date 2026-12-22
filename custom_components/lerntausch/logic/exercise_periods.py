"""
The **periods** of a recurring exercise (v0.17.1, window v0.20.0).

An exercise with ``repeat`` ``daily``, ``weekly`` or ``monthly`` is due once
per period: a child passes it at most once per period, and a run still open
when its period ends **expires** -- it counts neither as passed nor as failed,
and the next period starts a new run. A period begins at ``period_time``
(``HH:MM``, local time) on the day the exercise names: every day, on
``period_weekday`` (0 = Monday) or on ``period_day`` of the month (1..28).
The default is Monday 00:00.

The date window of a run (:func:`run_expired`) comes from its **assignment**
(:mod:`.assignments`): outside the assignment's ``start_date``/``end_date`` an
open run expires as well.

The local time is Home Assistant's zone (:func:`.timestamps.default_timezone`).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from .timestamps import default_timezone, parse_timestamp

if TYPE_CHECKING:
    from .assignments import ExerciseAssignment
    from .exercises import Exercise

__all__ = [
    "PERIODIC_MODES",
    "next_period_start",
    "parse_clock",
    "parse_day",
    "period_start",
    "run_expired",
]

PERIODIC_MODES = ("daily", "weekly", "monthly")


def parse_clock(value: object, label: str = "period_time") -> tuple[int, int]:
    """Return ``(hour, minute)`` of an ``HH:MM`` text, or raise ``ValueError``."""
    if isinstance(value, str):
        parts = value.strip().split(":")
        if len(parts) == 2 and all(part.isdigit() for part in parts):  # noqa: PLR2004
            hour, minute = int(parts[0]), int(parts[1])
            if 0 <= hour <= 23 and 0 <= minute <= 59:  # noqa: PLR2004
                return hour, minute
    msg = f"{label}: expected a time like 07:30, got {value!r}"
    raise ValueError(msg)


def parse_day(value: object, label: str) -> date | None:
    """Return the date of a ``YYYY-MM-DD`` text, ``None`` for an empty one."""
    if value in (None, ""):
        return None
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            pass
    msg = f"{label}: expected a date like 2026-12-31, got {value!r}"
    raise ValueError(msg)


def _local(now: str) -> datetime:
    return parse_timestamp("now", now).astimezone(default_timezone())


def period_start(exercise: Exercise, now: str) -> datetime | None:
    """Return when the current period began; ``None`` for a mode without periods."""
    if exercise.repeat not in PERIODIC_MODES:
        return None
    local = _local(now)
    hour, minute = parse_clock(exercise.period_time)
    start = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if exercise.repeat == "daily":
        return start if start <= local else start - timedelta(days=1)
    if exercise.repeat == "weekly":
        start -= timedelta(days=(local.weekday() - exercise.period_weekday) % 7)
        return start if start <= local else start - timedelta(days=7)
    start = start.replace(day=exercise.period_day)
    if start <= local:
        return start
    year, month = (local.year, local.month - 1) if local.month > 1 else (local.year - 1, 12)
    return start.replace(year=year, month=month)


def next_period_start(exercise: Exercise, now: str) -> datetime | None:
    """Return when the period after the current one begins; ``None`` without periods."""
    if exercise.repeat not in PERIODIC_MODES:
        return None
    local = _local(now)
    hour, minute = parse_clock(exercise.period_time)
    start = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if exercise.repeat == "daily":
        return start if start > local else start + timedelta(days=1)
    if exercise.repeat == "weekly":
        start -= timedelta(days=(local.weekday() - exercise.period_weekday) % 7)
        return start + timedelta(days=7) if start <= local else start
    start = start.replace(day=exercise.period_day)
    if start > local:
        return start
    year, month = (local.year, local.month + 1) if local.month < 12 else (local.year + 1, 1)
    return start.replace(year=year, month=month)


def run_expired(
    exercise: Exercise, assignment: ExerciseAssignment, started_at: str, now: str
) -> bool:
    """Whether a run started at ``started_at`` ran out: its period or the assignment window."""
    from .assignments import assignment_in_window  # noqa: PLC0415 -- avoids an import cycle

    if not assignment_in_window(assignment, now):
        return True
    start = period_start(exercise, now)
    return start is not None and parse_timestamp("started_at", started_at) < start

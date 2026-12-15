"""
The **periods** of a recurring exercise (v0.17.1).

An exercise with ``repeat`` ``daily``, ``weekly`` or ``monthly`` is due once
per period: a child passes it at most once per period, and a run still open
when its period ends **expires** -- it counts neither as passed nor as failed,
and the next period starts a new run. A period begins at ``period_time``
(``HH:MM``, local time) on the day the exercise names: every day, on
``period_weekday`` (0 = Monday) or on ``period_day`` of the month (1..28).
The default is Monday 00:00.

``start_date`` and ``end_date`` (``YYYY-MM-DD``, local dates, both optional and
inclusive) limit when an exercise is offered at all, whatever its repeat mode;
an open run past the end date expires as well.

The local time is Home Assistant's zone (:func:`.timestamps.default_timezone`).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from .timestamps import default_timezone, parse_timestamp

if TYPE_CHECKING:
    from .exercises import Exercise

__all__ = ["PERIODIC_MODES", "in_window", "parse_clock", "parse_day", "period_start", "run_expired"]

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


def in_window(exercise: Exercise, now: str) -> bool:
    """Whether today lies between the exercise's start and end date (both inclusive)."""
    today = _local(now).date()
    first = parse_day(exercise.start_date, "start_date")
    last = parse_day(exercise.end_date, "end_date")
    return (first is None or today >= first) and (last is None or today <= last)


def run_expired(exercise: Exercise, started_at: str, now: str) -> bool:
    """Whether a run started at ``started_at`` ran out: its period or the window ended."""
    if not in_window(exercise, now):
        return True
    start = period_start(exercise, now)
    return start is not None and parse_timestamp("started_at", started_at) < start

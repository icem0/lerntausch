"""
The ISO-8601 timestamps of the LernTausch documents.

Every timestamp of the state document is an ISO-8601 string, and the logic
layer compares them (the expiry window, the lockout, the history cutoff). The
parsing and the formatting live here so that every module reads them the same
way and names the field that is broken when one is not a timestamp.

New timestamps carry their UTC offset (the coordinator's clock is Home
Assistant's ``dt_util.now()``). Documents written before 0.9.0 hold naive
values; :func:`parse_timestamp` reads those as local time of the zone set with
:func:`set_default_timezone` -- the Home Assistant time zone -- so old and new
values compare without error and a daylight-saving switch moves nothing.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, tzinfo

__all__ = [
    "add_minutes",
    "default_timezone",
    "format_timestamp",
    "parse_timestamp",
    "set_default_timezone",
]

_DEFAULT_TZ: list[tzinfo] = [UTC]


def set_default_timezone(zone: tzinfo) -> None:
    """Set the zone a naive stored timestamp is read in (Home Assistant's zone)."""
    _DEFAULT_TZ[0] = zone


def default_timezone() -> tzinfo:
    """Return the zone a naive stored timestamp is read in."""
    return _DEFAULT_TZ[0]


def parse_timestamp(label: str, value: str) -> datetime:
    """Parse an ISO-8601 timestamp to an aware datetime, or raise ``ValueError``."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        msg = f"{label}: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_DEFAULT_TZ[0])
    return parsed


def format_timestamp(value: datetime) -> str:
    """Render a datetime as the ISO-8601 shape used by the models."""
    return value.isoformat(timespec="seconds")


def add_minutes(label: str, value: str, minutes: int) -> str:
    """
    Return ``value`` plus ``minutes`` in the same shape it came in.

    A naive value stays naive (so a document written before 0.9.0 keeps its
    shape), an aware value keeps its offset. The sum is computed on the
    absolute time, so a window that spans a daylight-saving switch is exactly
    ``minutes`` long.
    """
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        msg = f"{label}: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg) from exc
    if parsed.tzinfo is None:
        return format_timestamp(parsed + timedelta(minutes=minutes))
    shifted = parsed.astimezone(UTC) + timedelta(minutes=minutes)
    return format_timestamp(shifted.astimezone(parsed.tzinfo))

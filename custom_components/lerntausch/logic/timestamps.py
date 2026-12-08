"""
The ISO-8601 timestamps of the LernTausch documents (AP02/AP34).

Every timestamp of the state document is an ISO-8601 string, and the logic
layer compares them (the expiry window, the lockout, the history cutoff). The
parsing and the formatting live here so that every module reads them the same
way and names the field that is broken when one is not a timestamp.

The module stays free of the model classes: ``models.py`` imports these
helpers and applies them to the dataclasses.
"""

from __future__ import annotations

from datetime import datetime

__all__ = ["format_timestamp", "parse_timestamp"]


def parse_timestamp(label: str, value: str) -> datetime:
    """Parse an ISO-8601 timestamp or raise ``ValueError`` naming the field."""
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        msg = f"{label}: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg) from exc


def format_timestamp(value: datetime) -> str:
    """Render a datetime as the ISO-8601 shape used by the models."""
    return value.isoformat(timespec="seconds")

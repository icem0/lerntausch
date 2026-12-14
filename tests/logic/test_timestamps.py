"""
Timestamps with a time zone (AP67), read next to the naive ones of old documents.

The coordinator's clock carries the offset of the Home Assistant zone. Documents
written before 0.9.0 hold naive values; those are read as local time of the
same zone, so old and new values compare and a daylight-saving switch moves no
deadline.
"""

from __future__ import annotations

from datetime import UTC
from zoneinfo import ZoneInfo

import pytest

from custom_components.lerntausch.logic import Child
from custom_components.lerntausch.logic.selector import _is_locked as child_locked_out
from custom_components.lerntausch.logic.timestamps import (
    add_minutes,
    parse_timestamp,
    set_default_timezone,
)
from custom_components.lerntausch.logic.workflow_phases import child_locked

BERLIN = ZoneInfo("Europe/Berlin")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


@pytest.fixture(autouse=True)
def _berlin() -> object:
    """Run every test in the Berlin zone, then go back to UTC."""
    set_default_timezone(BERLIN)
    yield
    set_default_timezone(UTC)


def test_a_naive_value_is_read_in_the_home_assistant_zone() -> None:
    """An old naive value means local time, not UTC."""
    parsed = parse_timestamp("t", "2026-12-03T16:00:00")
    expect(parsed.utcoffset() is not None, "the value is aware")
    expect(parsed == parse_timestamp("t", "2026-12-03T15:00:00+00:00"), "16:00 Berlin = 15:00Z")


def test_an_old_naive_lockout_compares_with_an_aware_now() -> None:
    """A stored naive ``locked_until`` against the new aware clock raises nothing."""
    child = Child(child_id="a", name="A", grade=3, locked_until="2026-12-03T16:30:00")
    expect(child_locked(child, "2026-12-03T16:00:00+01:00"), "still locked at 16:00")
    expect(not child_locked(child, "2026-12-03T16:31:00+01:00"), "over at 16:31")
    expect(child_locked_out(child, "2026-12-03T15:20:00+00:00"), "16:20 Berlin, still locked")


def test_a_window_across_the_switch_to_winter_time_is_exact() -> None:
    """30 minutes before the clocks go back plus 60 minutes are 60 real minutes."""
    start = "2026-10-25T02:30:00+02:00"
    end = add_minutes("t", start, 60)
    span = parse_timestamp("end", end) - parse_timestamp("start", start)
    expect(span.total_seconds() == 3600, "exactly one hour")


def test_add_minutes_keeps_the_shape() -> None:
    """A naive value stays naive, an aware value keeps its offset."""
    expect(add_minutes("t", "2026-12-03T16:00:00", 30) == "2026-12-03T16:30:00", "naive")
    expect(
        add_minutes("t", "2026-12-03T16:00:00+01:00", 30) == "2026-12-03T16:30:00+01:00",
        "aware",
    )


def test_a_broken_value_names_the_field() -> None:
    """Garbage still raises ``ValueError`` with the label."""
    with pytest.raises(ValueError, match="due"):
        parse_timestamp("due", "morgen")
    with pytest.raises(ValueError, match="due"):
        add_minutes("due", "morgen", 5)

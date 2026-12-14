"""The next moment a state turns over on its own (AP66)."""

from __future__ import annotations

from custom_components.lerntausch.logic import Challenge, Child, State, generate_math_task
from custom_components.lerntausch.logic.timestamps import parse_timestamp
from custom_components.lerntausch.logic.wakeups import next_wakeup

TASK = generate_math_task(3, seed=17)
NOW = "2026-12-03T16:00:00+00:00"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _challenge(issued_at: str, minutes: int) -> Challenge:
    return Challenge(
        challenge_id="ch1",
        child_id="a",
        task=TASK,
        max_attempts=2,
        expiry_minutes=minutes,
        issued_at=issued_at,
    )


def test_nothing_open_means_no_wakeup() -> None:
    """An idle state needs no timer."""
    state = State(children=(Child(child_id="a", name="A", grade=3),))
    expect(next_wakeup(state, NOW) is None, "no timer")


def test_the_deadline_of_an_open_challenge() -> None:
    """An open challenge wakes the coordinator at its deadline."""
    state = State(
        children=(Child(child_id="a", name="A", grade=3),),
        challenges=(_challenge("2026-12-03T15:50:00+00:00", 30),),
    )
    expect(
        next_wakeup(state, NOW) == parse_timestamp("t", "2026-12-03T16:20:00+00:00"),
        "the deadline",
    )


def test_the_earlier_of_deadline_and_lockout_end() -> None:
    """A lockout that ends first wins; past moments are ignored."""
    state = State(
        children=(
            Child(child_id="a", name="A", grade=3, locked_until="2026-12-03T16:05:00+00:00"),
            Child(child_id="b", name="B", grade=3, locked_until="2026-12-03T15:00:00+00:00"),
        ),
        challenges=(_challenge("2026-12-03T15:50:00+00:00", 30),),
    )
    expect(
        next_wakeup(state, NOW) == parse_timestamp("t", "2026-12-03T16:05:00+00:00"),
        "the lockout end",
    )

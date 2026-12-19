"""The next moment a state turns over on its own (AP66)."""

from __future__ import annotations

from dataclasses import replace

from custom_components.lerntausch.logic import Challenge, Child, State, generate_math_task
from custom_components.lerntausch.logic.assignments import ExerciseAssignment
from custom_components.lerntausch.logic.exercise_runs import FAILED, ExerciseRun
from custom_components.lerntausch.logic.exercises import Exercise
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


def _assigned(
    *, repeat: str = "once", retry_minutes: int = 0
) -> tuple[Exercise, ExerciseAssignment]:
    exercise = Exercise(
        exercise_id="uebung-mathe",
        name="Mathe",
        count=2,
        repeat=repeat,
        retry_minutes=retry_minutes,
    )
    assignment = ExerciseAssignment(
        assignment_id="zuteilung-anna-mathe",
        exercise_id="uebung-mathe",
        child_id="a",
        start_date="2026-12-04",
        end_date="2026-12-05",
    )
    return exercise, assignment


def test_the_assignment_window_wakes_the_coordinator() -> None:
    """A future window start and its end are wakeup moments; disabled ones are not."""
    exercise, assignment = _assigned()
    state = State(
        children=(Child(child_id="a", name="A", grade=3),),
        exercises=(exercise,),
        assignments=(assignment,),
    )
    expect(
        next_wakeup(state, NOW) == parse_timestamp("t", "2026-12-04T00:00:00+00:00"),
        "window start",
    )
    inside = "2026-12-04T12:00:00+00:00"
    expect(
        next_wakeup(state, inside) == parse_timestamp("t", "2026-12-06T00:00:00+00:00"),
        "window end (inclusive end date)",
    )
    disabled = State(
        children=state.children,
        exercises=state.exercises,
        assignments=(replace(assignment, enabled=False),),
    )
    expect(next_wakeup(disabled, NOW) is None, "a disabled assignment wakes nothing")


def test_a_failed_run_wakes_at_its_retry_moment() -> None:
    """After a failed run the retry wait is the moment the next task can open."""
    exercise, assignment = _assigned(repeat="again", retry_minutes=60)
    failed = ExerciseRun(
        run_id="uebung-mathe:a:1",
        exercise_id="uebung-mathe",
        child_id="a",
        started_at="2026-12-03T15:00:00+00:00",
        status=FAILED,
        finished_at="2026-12-03T15:30:00+00:00",
        assignment_id=assignment.assignment_id,
    )
    state = State(
        children=(Child(child_id="a", name="A", grade=3),),
        exercises=(exercise,),
        assignments=(assignment,),
        exercise_runs=(failed,),
    )
    expect(
        next_wakeup(state, NOW) == parse_timestamp("t", "2026-12-03T16:30:00+00:00"),
        "retry after 60 minutes",
    )
    no_retry, assignment = _assigned(repeat="once", retry_minutes=0)
    state_once = State(
        children=state.children,
        exercises=(no_retry,),
        assignments=(assignment,),
        exercise_runs=(failed,),
    )
    expect(
        next_wakeup(state_once, NOW) == parse_timestamp("t", "2026-12-04T00:00:00+00:00"),
        "a once exercise without retry only waits for the window",
    )


def test_a_periodic_exercise_wakes_at_the_next_period() -> None:
    """A daily period boundary is a wakeup moment even when the window is open."""
    exercise, assignment = _assigned(repeat="daily")
    exercise = replace(exercise, period_time="07:30")
    assignment = replace(assignment, start_date="", end_date="")
    state = State(
        children=(Child(child_id="a", name="A", grade=3),),
        exercises=(exercise,),
        assignments=(assignment,),
    )
    expect(
        next_wakeup(state, "2026-12-03T06:00:00+00:00")
        == parse_timestamp("t", "2026-12-03T07:30:00+00:00"),
        "today's boundary is still ahead",
    )
    expect(
        next_wakeup(state, NOW) == parse_timestamp("t", "2026-12-04T07:30:00+00:00"),
        "tomorrow's boundary after today's passed",
    )

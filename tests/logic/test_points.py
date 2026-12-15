"""
The points, the levels and the day streak of a child (AP86, AP87).

The gamification is the part of LernTausch that shows the child what it has
achieved. Three rules decide it, and they are written down here so that a
change cannot quietly change what a child sees:

* a **correct** answer is worth points, a wrong one is worth nothing;
* the points add up to a **level**, and the level grows with every threshold;
* the **day streak** counts the days in a row, and it never punishes: a day
  without a task starts a new run, it takes nothing away.
"""

from __future__ import annotations

from dataclasses import replace

from custom_components.lerntausch.logic import (
    LEVEL_THRESHOLDS,
    Child,
    ScoringRules,
    State,
    day_streak_update,
    level_of,
    points_for,
    state_from_json,
    state_to_json,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def test_a_child_without_points_stands_at_level_one() -> None:
    """The level starts at 1 -- an empty counter must not read as level 0."""
    level = level_of(0)
    expect(level.level == 1, "the first level")
    expect(level.points == 0, "no points")
    expect(level.into == 0, "nothing yet")


def test_the_level_grows_with_the_points() -> None:
    """Every threshold of the table is a level."""
    for index, threshold in enumerate(LEVEL_THRESHOLDS):
        level = level_of(threshold)
        expect(level.level == index + 1, f"the level of {threshold} points")
        expect(level.into == 0, f"{threshold} points is the beginning of a level")


def test_the_progress_shows_the_way_to_the_next_level() -> None:
    """The card draws a bar: the points of the level and the points it needs."""
    floor = LEVEL_THRESHOLDS[0]
    ceiling = LEVEL_THRESHOLDS[1]
    level = level_of(floor + (ceiling - floor) // 2)
    expect(level.level == 1, "still the first level")
    expect(level.needed == ceiling - floor, "the points to the next level")
    expect(0.0 < level.progress < 1.0, "half way")
    expect(level_of(ceiling).level == 2, "the next threshold is the next level")


def test_the_highest_level_is_complete() -> None:
    """The last level has no next one: its progress is full."""
    level = level_of(LEVEL_THRESHOLDS[-1] + 5000)
    expect(level.level == len(LEVEL_THRESHOLDS), "the highest level")
    expect(level.needed == 0, "nothing left to reach")
    expect(level.progress == 1.0, "complete")


def test_a_wrong_answer_is_worth_nothing() -> None:
    """The points measure what was achieved, not what was attempted."""
    expect(points_for(False, 1, 5) == 0, "a wrong answer")
    expect(points_for(False, 3, 0) == 0, "a wrong answer after three tries")


def test_a_correct_answer_is_worth_the_base_amount() -> None:
    """The base amount, plus the bonus of the first try."""
    rules = ScoringRules()
    expect(points_for(True, 2, 0, rules) == rules.points_per_correct, "the base amount")
    expect(
        points_for(True, 1, 0, rules) == rules.points_per_correct + rules.bonus_first_try,
        "the bonus of the first try",
    )


def test_the_streak_bonus_is_capped() -> None:
    """A long streak may not run away: the bonus has a ceiling."""
    rules = ScoringRules()
    capped = rules.points_per_correct + rules.streak_bonus_max
    expect(points_for(True, 2, 40, rules) == capped, "the ceiling of the bonus")
    expect(
        points_for(True, 2, 1, rules) == rules.points_per_correct,
        "the first day of a streak is no streak yet",
    )
    expect(
        points_for(True, 2, 2, rules) == rules.points_per_correct + rules.streak_bonus,
        "the second day",
    )


def test_the_rules_read_a_mapping_and_keep_the_defaults() -> None:
    """A stored document without the keys scores the way it always did."""
    default = ScoringRules()
    expect(ScoringRules.from_mapping({}) == default, "no keys, the defaults")
    expect(ScoringRules.from_mapping(None) == default, "no mapping, the defaults")
    changed = ScoringRules.from_mapping({"points_per_correct": 20, "unknown": 5})
    expect(changed.points_per_correct == 20, "the changed value")
    expect(changed.bonus_first_try == default.bonus_first_try, "the rest keeps the defaults")
    broken = ScoringRules.from_mapping({"points_per_correct": "many"})
    expect(broken == default, "a broken value is ignored, not refused")


def test_the_day_streak_grows_over_consecutive_days() -> None:
    """Yesterday and today: the streak grows. The same day twice: it does not."""
    expect(day_streak_update(None, "2026-12-15", 0) == 1, "the first day")
    expect(day_streak_update("2026-12-14", "2026-12-15", 1) == 2, "the second day")
    expect(day_streak_update("2026-12-15", "2026-12-15", 2) == 2, "the same day again")
    expect(day_streak_update("2026-12-13", "2026-12-15", 4) == 1, "a missed day starts over")
    expect(day_streak_update("2026-12-10", "2026-12-15", 4) == 1, "a longer gap starts over")


def test_the_day_streak_survives_a_broken_day() -> None:
    """A day that is no date starts a new run instead of raising."""
    expect(day_streak_update("not a day", "2026-12-15", 3) == 1, "a broken day")
    expect(day_streak_update("2026-12-14", "not a day", 3) == 1, "a broken today")


def test_the_child_carries_the_points_through_the_document() -> None:
    """The points, the counters and the badges live on the child."""
    child = Child(
        child_id="anna",
        name="Anna",
        grade=3,
        points=120,
        total_solved=12,
        total_correct=9,
        day_streak=3,
        last_active_day="2026-12-15",
        badges=("first_task",),
    )
    state = State(children=(child,))
    document = state_to_json(state)
    restored = state_from_json(document)
    expect(restored.children[0] == child, "the child comes back unchanged")


def test_a_document_without_the_gamification_still_loads() -> None:
    """A document written before AP86 carries none of the new keys."""
    document = {
        "version": 1,
        "children": [
            {
                "child_id": "anna",
                "name": "Anna",
                "grade": 3,
                "privileges": [],
                "locked_until": None,
            }
        ],
        "tasks": [],
        "rules": [],
        "challenges": [],
        "results": [],
    }
    state = state_from_json(document)
    child = state.children[0]
    expect(child.points == 0, "no points")
    expect(child.day_streak == 0, "no streak")
    expect(child.badges == (), "no badges")


def test_a_negative_counter_is_refused() -> None:
    """A broken document is refused, not silently corrected."""
    document = {
        "version": 1,
        "children": [
            {
                "child_id": "anna",
                "name": "Anna",
                "grade": 3,
                "privileges": [],
                "locked_until": None,
                "points": -5,
            }
        ],
        "tasks": [],
        "rules": [],
        "challenges": [],
        "results": [],
    }
    try:
        state_from_json(document)
    except ValueError as error:
        expect("points" in str(error), "the message names the field")
    else:
        raise AssertionError("a negative point counter was accepted")


def test_the_replaced_child_keeps_its_gamification() -> None:
    """A child that is replaced keeps its points -- the workflow does that."""
    child = Child(child_id="anna", name="Anna", grade=3, points=50, day_streak=2)
    moved = replace(child, grade=4)
    expect(moved.points == 50, "the points stay")
    expect(moved.day_streak == 2, "the streak stays")

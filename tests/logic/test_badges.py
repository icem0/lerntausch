"""
The badges a child has earned (AP86, AP87).

A badge is a milestone. Two things decide how the badges work:

* the **catalog** lives in the code -- which badges exist, what they look like
  and when they are earned;
* the **earned** ones live on the child, so a badge never disappears again when
  the result history is pruned.
"""

from __future__ import annotations

from custom_components.lerntausch.logic import (
    BADGES,
    BadgeFacts,
    badge_catalog,
    badge_def,
    new_badges,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def test_the_catalog_names_every_badge() -> None:
    """Every badge has an id, an icon and the key of its name."""
    catalog = badge_catalog()
    expect(catalog == BADGES, "the catalog")
    expect(len(catalog) >= 8, "there are badges")
    for badge in catalog:
        expect(badge.badge_id, "the badge has an id")
        expect(badge.icon.startswith("mdi:"), f"{badge.badge_id} has an icon")
        expect(badge.name_key, f"{badge.badge_id} has a name key")


def test_a_badge_is_looked_up_by_its_id() -> None:
    """The view maps the id of an earned badge to its icon and its name."""
    badge = badge_def("first_task")
    expect(badge is not None, "the badge exists")
    expect(badge is not None and badge.icon == "mdi:rocket-launch", "its icon")
    expect(badge_def("does_not_exist") is None, "an unknown id has no badge")


def test_the_first_task_earns_the_first_badge() -> None:
    """One solved task is enough for the first badge -- and for nothing else."""
    fresh = new_badges(BadgeFacts(total_solved=1))
    expect(fresh == ("first_task",), f"only the first badge: {fresh}")


def test_the_tasks_earn_their_badges_one_by_one() -> None:
    """Ten and fifty solved tasks."""
    expect("ten_tasks" in new_badges(BadgeFacts(total_solved=10)), "ten tasks")
    expect("fifty_tasks" in new_badges(BadgeFacts(total_solved=50)), "fifty tasks")
    expect("ten_tasks" not in new_badges(BadgeFacts(total_solved=9)), "nine tasks are not ten")


def test_the_streak_earns_its_badges() -> None:
    """Three and seven days in a row."""
    expect("streak_3" in new_badges(BadgeFacts(day_streak=3)), "three days")
    expect("streak_7" in new_badges(BadgeFacts(day_streak=7)), "seven days")
    expect("streak_7" not in new_badges(BadgeFacts(day_streak=6)), "six days are not seven")


def test_the_level_earns_its_badge() -> None:
    """Level five."""
    expect("level_5" in new_badges(BadgeFacts(level=5)), "level five")
    expect("level_5" not in new_badges(BadgeFacts(level=4)), "level four is not five")


def test_the_perfect_exercise_needs_a_perfect_run() -> None:
    """A run that passed with every task right in the first try."""
    expect(
        "perfect_exercise" in new_badges(BadgeFacts(perfect_exercise=True)),
        "the perfect run",
    )
    expect(
        "perfect_exercise" not in new_badges(BadgeFacts(perfect_exercise=False)),
        "without a perfect run",
    )


def test_an_earned_badge_is_not_earned_again() -> None:
    """The child keeps the badge -- it is not handed out a second time."""
    facts = BadgeFacts(total_solved=10)
    fresh = new_badges(facts, ("first_task",))
    expect("first_task" not in fresh, "the badge is already there")
    expect("ten_tasks" in fresh, "the other one is new")


def test_an_unknown_badge_is_never_awarded() -> None:
    """An id that is not in the catalog is kept, but never awarded."""
    fresh = new_badges(BadgeFacts(total_solved=100), ("from_the_future",))
    expect("from_the_future" not in fresh, "the unknown id is not awarded")
    expect("fifty_tasks" in fresh, "the known one is")


def test_a_child_without_anything_earns_nothing() -> None:
    """An empty child has no badge."""
    expect(new_badges(BadgeFacts()) == (), "nothing earned")

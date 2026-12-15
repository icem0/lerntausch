"""
The badges a child has earned (AP86, AP87).

A badge is a milestone: "the first task", "ten tasks", "three days in a row".
The **catalog** -- which badges exist, what they look like and when they are
earned -- lives here in the code; the **earned** ones live on the child
(``Child.badges``). That split has one reason: a badge a child earned must
not disappear again when the result history is pruned. Everything a badge is
earned by is therefore a counter that lives with the child, never a fact that
is counted out of the history.

The badge carries no text: the name is translated by the frontend (the
``name_key`` names the translation), the icon is the name of a Material Design
icon. The backend stays free of words -- the languages of the family are the
languages of Home Assistant.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "BADGES",
    "Badge",
    "BadgeFacts",
    "badge_catalog",
    "badge_def",
    "badge_ids",
    "new_badges",
]


@dataclass(frozen=True)
class Badge:
    """One badge in the catalog: its id, its icon and the key of its name."""

    badge_id: str
    icon: str
    name_key: str


@dataclass(frozen=True)
class BadgeFacts:
    """
    What a child has achieved -- the facts the badges are earned by.

    The counters are the ones the child carries; ``perfect_exercise`` says
    that the child passed an exercise with every task right in the first try.
    """

    total_solved: int = 0
    total_correct: int = 0
    day_streak: int = 0
    level: int = 1
    perfect_exercise: bool = False


#: The catalog of the badges: the id, the icon and the key of the name.
BADGES: tuple[Badge, ...] = (
    Badge("first_task", "mdi:rocket-launch", "badge_first_task"),
    Badge("ten_tasks", "mdi:star-circle", "badge_ten_tasks"),
    Badge("fifty_tasks", "mdi:star-circle-outline", "badge_fifty_tasks"),
    Badge("ten_correct", "mdi:check-decagram", "badge_ten_correct"),
    Badge("streak_3", "mdi:fire", "badge_streak_3"),
    Badge("streak_7", "mdi:fire-circle", "badge_streak_7"),
    Badge("level_5", "mdi:trophy", "badge_level_5"),
    Badge("perfect_exercise", "mdi:trophy-award", "badge_perfect_exercise"),
)

#: How many tasks a child has to solve for the badge.
_SOLVED = {"first_task": 1, "ten_tasks": 10, "fifty_tasks": 50}
#: How many right answers a child needs for the badge.
_CORRECT = {"ten_correct": 10}
#: How many days in a row a child needs for the badge.
_STREAK = {"streak_3": 3, "streak_7": 7}
#: The level a child has to reach for the badge.
_LEVEL = {"level_5": 5}


def badge_catalog() -> tuple[Badge, ...]:
    """Return the badges that exist, in the order they are shown."""
    return BADGES


def badge_def(badge_id: str) -> Badge | None:
    """Return the badge with this id, ``None`` when there is none."""
    return next((one for one in BADGES if one.badge_id == badge_id), None)


def badge_ids() -> tuple[str, ...]:
    """Return the ids of every badge that exists."""
    return tuple(one.badge_id for one in BADGES)


def new_badges(facts: BadgeFacts, earned: tuple[str, ...] = ()) -> tuple[str, ...]:
    """
    Return the badges the facts earn that the child does not have yet.

    Only the badges of the **catalog** count: an id that is not in the
    catalog (a document of an older or newer version) is kept on the child
    but never awarded again and never shown.
    """
    known = set(earned)
    fresh: list[str] = []
    for badge in BADGES:
        if badge.badge_id in known:
            continue
        if _earned(badge.badge_id, facts):
            fresh.append(badge.badge_id)
    return tuple(fresh)


def _earned(badge_id: str, facts: BadgeFacts) -> bool:
    """Whether the facts earn this badge."""
    if badge_id in _SOLVED:
        return facts.total_solved >= _SOLVED[badge_id]
    if badge_id in _CORRECT:
        return facts.total_correct >= _CORRECT[badge_id]
    if badge_id in _STREAK:
        return facts.day_streak >= _STREAK[badge_id]
    if badge_id in _LEVEL:
        return facts.level >= _LEVEL[badge_id]
    if badge_id == "perfect_exercise":
        return facts.perfect_exercise
    return False

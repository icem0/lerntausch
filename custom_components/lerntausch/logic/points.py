"""
The points, the levels and the day streak of a child (AP86, AP87).

LernTausch measures two things and both of them are **positive**: how many
tasks a child has solved (and how many of them right) and how many days in a
row the child has been at it. The points are the currency the card shows, the
level is what the points add up to, and the day streak is the flame next to
the name.

**Nothing here punishes.** The class of a child still moves with its answers
(``progress.py``), but that is the workflow and not the game: the streak of
this module never shrinks on its own -- a day without a task ends the run, it
does not take points away (WORKINGPLAN §16.2, Q27).

The module is pure and free of Home Assistant imports: the caller hands it the
**day** it wants to count (the integration derives it from the Home Assistant
time zone), never a clock of its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

__all__ = [
    "LEVEL_THRESHOLDS",
    "Level",
    "ScoringRules",
    "day_streak_update",
    "level_of",
    "points_for",
]


#: The points a child needs for each level. Level 1 starts at 0 points, level 2
#: at 50, level 3 at 120 and so on -- the steps grow, so the early levels come
#: fast and the later ones are worth something.
LEVEL_THRESHOLDS: tuple[int, ...] = (
    0,
    50,
    120,
    220,
    350,
    520,
    730,
    980,
    1270,
    1610,
    2000,
)


@dataclass(frozen=True)
class Level:
    """
    Where a child stands with its points.

    ``level`` counts from 1, ``into`` are the points since the last threshold
    and ``needed`` the points to the next one. The highest level has no next
    one: its ``needed`` is 0 and its progress is complete.
    """

    level: int
    points: int
    into: int
    needed: int

    @property
    def progress(self) -> float:
        """Return how far the child is towards the next level, 0..1."""
        if self.needed <= 0:
            return 1.0
        return max(0.0, min(1.0, self.into / self.needed))


@dataclass(frozen=True)
class ScoringRules:
    """
    How many points an answer is worth.

    The values are the defaults; the Options dialog of the entry may change
    them (AP94). They are read as a mapping so that a document without them
    keeps the defaults -- an entry that was set up before AP94 scores the way
    it always did.
    """

    #: The points a correct answer is worth.
    points_per_correct: int = 10
    #: The extra points for a correct answer **in the first try**.
    bonus_first_try: int = 5
    #: The extra points per day of the day streak.
    streak_bonus: int = 5
    #: The ceiling of the streak bonus -- a long streak must not run away.
    streak_bonus_max: int = 20

    @classmethod
    def from_mapping(cls, mapping: object) -> ScoringRules:
        """
        Build the rules from a mapping, ignoring unknown or broken values.

        A stored document without the keys keeps the defaults, and a value
        that is not a number is ignored rather than refused: the scoring must
        never make an entry unusable.
        """
        if not isinstance(mapping, dict):
            return cls()
        values: dict[str, int] = {}
        for name, default in (
            ("points_per_correct", cls.points_per_correct),
            ("bonus_first_try", cls.bonus_first_try),
            ("streak_bonus", cls.streak_bonus),
            ("streak_bonus_max", cls.streak_bonus_max),
        ):
            raw = mapping.get(name, default)
            if isinstance(raw, bool) or not isinstance(raw, int) or raw < 0:
                continue
            values[name] = raw
        return cls(**values)


def level_of(points: int) -> Level:
    """
    Return where ``points`` put the child.

    A child without points stands at level 1 -- the level is what the card
    shows next to the name, and an empty counter must not read as "level 0".
    """
    if isinstance(points, bool) or not isinstance(points, int):
        msg = f"points: expected an integer, got {type(points).__name__}"
        raise ValueError(msg)
    if points < 0:
        msg = f"points: must not be negative, got {points}"
        raise ValueError(msg)
    level = 1
    for index, threshold in enumerate(LEVEL_THRESHOLDS):
        if points >= threshold:
            level = index + 1
    floor = LEVEL_THRESHOLDS[level - 1]
    ceiling = LEVEL_THRESHOLDS[level] if level < len(LEVEL_THRESHOLDS) else None
    needed = ceiling - floor if ceiling is not None else 0
    return Level(level=level, points=points, into=points - floor, needed=needed)


def points_for(
    correct: bool,
    attempts: int,
    streak_days: int = 0,
    rules: ScoringRules | None = None,
) -> int:
    """
    Return the points one answer is worth.

    A wrong answer is worth nothing -- the points measure what the child
    achieved, not what it attempted. A correct answer is worth the base
    amount, plus the bonus for the first try, plus the bonus of the day
    streak (capped, so a child that has been at it for a month is not worth
    more than a child that has been at it for a week).
    """
    active = rules if rules is not None else ScoringRules()
    if not correct:
        return 0
    points = active.points_per_correct
    if attempts <= 1:
        points += active.bonus_first_try
    # The streak bonus pays for **keeping** the streak: the first day of a run
    # is not a streak yet, the second one is.
    days = max(streak_days - 1, 0)
    bonus = min(days * active.streak_bonus, active.streak_bonus_max)
    return points + bonus


def day_streak_update(last_active_day: str | None, today: str, streak: int) -> int:
    """
    Return the day streak after an activity on ``today``.

    The streak grows when the child was active yesterday as well and starts
    over when a day was missed. The same day twice does not change it: a child
    that solves three tasks in a row still has a streak of one day.

    The days are plain ISO dates -- the caller derives them from the Home
    Assistant time zone, so the streak follows the day the family lives in.
    """
    if not last_active_day:
        return 1
    if last_active_day == today:
        return max(streak, 1)
    try:
        last = date.fromisoformat(last_active_day)
        now = date.fromisoformat(today)
    except ValueError:
        return 1
    if now - last == timedelta(days=1):
        return max(streak, 0) + 1
    return 1

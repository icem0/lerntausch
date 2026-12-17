"""
The **knobs** of the config entry's options: their keys and their validators.

The Options dialog edits one flat mapping of global settings. This module
owns the *shape* of the knobs that are not the three budgets of the workflow:
the history window, the colour palette, the approver list, the two quiet
windows and the four numbers of the gamification. The keys live here so that
the options module itself stays under the repository's 400-line budget and so
that every knob has **one** name and **one** validator.

The rules the validators follow:

* a number is a whole number within its bounds -- a knob that names 5000
  points a day would make the score unreadable;
* the palette is a list of hex colours;
* the approver list is a list of **account ids**, without a duplicate;
* the quiet windows are times, and an empty one means "no window".

The module is Home-Assistant-free: it reads the integration constants but
neither ``homeassistant`` nor voluptuous/probatio, so it runs with or without
the test shim.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .notifications import QUIET_CHILD_KEY, quiet_window, quiet_window_text
from .validation import _as_int

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "BADGES_ENABLED_KEY",
    "BONUS_FIRST_TRY_KEY",
    "DAILY_GOAL_KEY",
    "DEFAULT_GRADE_WINDOW",
    "GRADE_WINDOW_KEY",
    "MAX_DAILY_GOAL",
    "MAX_POINTS",
    "POINTS_PER_CORRECT_KEY",
    "STREAK_BONUS_KEY",
    "STREAK_BONUS_MAX_KEY",
    "scoring_keys",
    "validate_approvers",
    "validate_daily_goal",
    "validate_grade_window",
    "validate_history_days",
    "validate_palette",
    "validate_points_knob",
    "validate_quiet_hours",
]

#: The four knobs of the gamification (AP87): what a right answer is worth,
#: what the first try is worth extra and what a day of the streak is worth
#: (with its ceiling). They are the rules of **Q24** in numbers.
POINTS_PER_CORRECT_KEY = "points_per_correct"
BONUS_FIRST_TRY_KEY = "bonus_first_try"
STREAK_BONUS_KEY = "streak_bonus"
STREAK_BONUS_MAX_KEY = "streak_bonus_max"
#: The switch of the badges: off, the child sees points and level but no badges.
BADGES_ENABLED_KEY = "badges_enabled"
#: How many tasks a child should solve a day (the goal the card shows).
DAILY_GOAL_KEY = "daily_goal"
#: How many finished runs the subject grade (Fach-Note) averages; 0 = all runs.
GRADE_WINDOW_KEY = "grade_window"
DEFAULT_GRADE_WINDOW = 10

#: The largest value a points knob may have -- a knob of the entry must not
#: turn the score into a number nobody can read.
MAX_POINTS = 1000
#: The largest value the daily goal may have.
MAX_DAILY_GOAL = 50

#: The smallest history window in days.
MIN_HISTORY_DAYS = 1

_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


def scoring_keys() -> tuple[str, ...]:
    """Return the keys of the gamification knobs."""
    return (
        POINTS_PER_CORRECT_KEY,
        BONUS_FIRST_TRY_KEY,
        STREAK_BONUS_KEY,
        STREAK_BONUS_MAX_KEY,
        BADGES_ENABLED_KEY,
        DAILY_GOAL_KEY,
    )


def validate_history_days(value: object, label: str = "history_max_days") -> int:
    """Ensure the history window keeps at least one day."""
    days = _as_int(value, label)
    if days < MIN_HISTORY_DAYS:
        msg = f"{label}: history days must be at least {MIN_HISTORY_DAYS}, got {days}"
        raise ValueError(msg)
    return days


def validate_palette(value: object, label: str = "color_palette") -> tuple[str, ...]:
    """Return a non-empty palette of plain hex colours, normalised to a tuple."""
    if not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list of colours, got {type(value).__name__}"
        raise ValueError(msg)
    if not value:
        msg = f"{label}: at least one colour is required"
        raise ValueError(msg)
    palette: list[str] = []
    for index, colour in enumerate(value):
        if not isinstance(colour, str):
            msg = f"{label}[{index}]: expected a colour string, got {type(colour).__name__}"
            raise ValueError(msg)
        trimmed = colour.strip()
        if (
            len(trimmed) != 7
            or not trimmed.startswith("#")
            or any(digit not in _HEX_DIGITS for digit in trimmed[1:])
        ):
            msg = f"{label}[{index}]: expected a hex colour like #06d6a0, got {trimmed!r}"
            raise ValueError(msg)
        palette.append(trimmed)
    return tuple(palette)


def validate_approvers(value: object, label: str = "approvers") -> tuple[str, ...]:
    """
    Return the approver account ids of the entry, trimmed and without duplicates.

    An approver is a **Home Assistant account**, so its id is a text: it has to
    be a non-empty string, and the same account may not be listed twice -- the
    list is what the rights model reads, and a duplicate would only make the
    Options dialog show the same account twice.

    A **single** string is refused on purpose: it is neither a list nor an
    account id, and accepting it would hide a mistake in the caller.
    """
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list of account ids, got {type(value).__name__}"
        raise ValueError(msg)
    accounts: list[str] = []
    for index, account in enumerate(value):
        if not isinstance(account, str):
            msg = f"{label}[{index}]: expected an account id, got {type(account).__name__}"
            raise ValueError(msg)
        trimmed = account.strip()
        if not trimmed:
            msg = f"{label}[{index}]: an account id must not be empty"
            raise ValueError(msg)
        if trimmed in accounts:
            msg = f"{label}[{index}]: the account id {trimmed!r} is listed twice"
            raise ValueError(msg)
        accounts.append(trimmed)
    return tuple(accounts)


def validate_quiet_hours(value: object, label: str = QUIET_CHILD_KEY) -> str:
    """Return one Ruhefenster as the canonical ``"HH:MM-HH:MM"`` text, ``""`` for none."""
    window = quiet_window(value, label)
    if window is None:
        return ""
    return quiet_window_text(window)


def validate_points_knob(value: object, label: str) -> int:
    """Ensure a points knob is a whole number between 0 and :data:`MAX_POINTS`."""
    number = _as_int(value, label)
    if number < 0 or number > MAX_POINTS:
        msg = f"{label}: must be between 0 and {MAX_POINTS}, got {number}"
        raise ValueError(msg)
    return number


def validate_daily_goal(value: object, label: str = DAILY_GOAL_KEY) -> int:
    """Ensure the daily goal is a whole number between 1 and :data:`MAX_DAILY_GOAL`."""
    number = _as_int(value, label)
    if number < 1 or number > MAX_DAILY_GOAL:
        msg = f"{label}: must be between 1 and {MAX_DAILY_GOAL}, got {number}"
        raise ValueError(msg)
    return number


def validate_grade_window(value: object, label: str = GRADE_WINDOW_KEY) -> int:
    """Return the number of runs the subject grade averages; ``0`` means all runs."""
    if value is None or value == "":
        return 0
    number = _as_int(value, label)
    if number < 0:
        msg = f"{label}: must be 0 (all) or a positive whole number, got {number}"
        raise ValueError(msg)
    return number


def scoring_defaults() -> Mapping[str, object]:
    """Return the defaults of the gamification knobs."""
    return {
        POINTS_PER_CORRECT_KEY: 10,
        BONUS_FIRST_TRY_KEY: 5,
        STREAK_BONUS_KEY: 5,
        STREAK_BONUS_MAX_KEY: 20,
        BADGES_ENABLED_KEY: True,
        DAILY_GOAL_KEY: 3,
    }

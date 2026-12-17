"""
The **readers** of the config entry's options: what the cards show.

Some knobs are read by the frontend and the backend again and again -- the
daily goal, the window of the subject grade. They are plain reads of the
stored mapping, so they live here apart from :mod:`.options` (the shape and
its validation) and keep that module under the repository's line budget.
"""

from __future__ import annotations

from .options import normalise_options, options_defaults
from .options_knobs import DAILY_GOAL_KEY, DEFAULT_GRADE_WINDOW, GRADE_WINDOW_KEY

__all__ = ["daily_goal_from_options", "grade_window_from_options"]


def daily_goal_from_options(value: object) -> int:
    """
    Return how many tasks a child should solve a day.

    The goal is what the card shows next to the points ("2 von 3 geschafft");
    it is a goal and not a rule -- nothing is punished when it is missed.
    """
    try:
        goal = normalise_options(value)[DAILY_GOAL_KEY]
    except ValueError:
        goal = options_defaults()[DAILY_GOAL_KEY]
    return goal if isinstance(goal, int) else 3


def grade_window_from_options(value: object) -> int:
    """
    Return how many finished runs the subject grade averages (0 = all).

    The entry's option says how many of the last runs count; an empty field
    (the number 0) means that every finished run counts.
    """
    try:
        window = normalise_options(value)[GRADE_WINDOW_KEY]
    except ValueError:
        window = DEFAULT_GRADE_WINDOW
    return window if isinstance(window, int) else DEFAULT_GRADE_WINDOW

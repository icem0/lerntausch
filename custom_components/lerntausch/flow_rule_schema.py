"""
The form of one **rule** config subentry (**AP16**, approval switch **AP59**).

The rule form was a function of ``flow_selectors.py``; AP59 added the
``require_approval`` switch (**Q18** of ``docs/WORKINGPLAN.md`` §13) and the
module ran past the repository's 400-line budget. It lives here now and borrows
the shared dropdown/number helpers from :mod:`custom_components.lerntausch.flow_selectors`,
which therefore must not import this module back.

**Q18**'s default is "a parent confirms a correct answer": the switch is
suggested **on** for a new rule. A rule from before AP59 carries no switch and
keeps unlocking on its own -- :mod:`custom_components.lerntausch.logic.rules`
fills the absent value from the stored rule, never from this default.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import probatio
from homeassistant.helpers import selector

from .flow_selectors import (
    MAX_EXPIRY_MINUTES,
    MAX_LOCKOUT_MINUTES,
    MAX_MAX_ATTEMPTS,
    _options,
    number_selector,
)
from .logic import (
    EXPIRY_MINUTES_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    MIN_EXPIRY_MINUTES,
    MIN_LOCKOUT_MINUTES,
    MIN_MAX_ATTEMPTS,
    PRIVILEGE_KEY,
    REQUIRE_APPROVAL_KEY,
    TASK_IDS_KEY,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["rule_schema"]


def rule_schema(
    privileges: Sequence[tuple[str, str]] = (),
    tasks: Sequence[tuple[str, str]] = (),
    current_privilege: str | None = None,
) -> probatio.Schema:
    """
    Return the form of one rule, with the privileges and the tasks as dropdowns.

    ``privileges`` are the ``(privilege id, label)`` pairs the entry's rules
    already use, ``tasks`` the ``(task id, question)`` pairs of its task
    subentries -- the question is what the user recognises a task by, not its
    id. ``current_privilege`` keeps the stored value selectable.

    The tasks are a **multiple** selection: core's ``SelectSelector`` wants a
    *list* for that (``helpers/selector.py``:2020-2027), and the mode is the
    plain ``DROPDOWN`` -- the frontend draws the chips.
    """
    return probatio.Schema(
        {
            probatio.Required(PRIVILEGE_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_options(privileges, current_privilege),
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            probatio.Required(TASK_IDS_KEY, default=list): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": task_id, "label": label} for task_id, label in tasks
                    ],
                    custom_value=True,
                    multiple=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            probatio.Optional(MAX_ATTEMPTS_KEY): number_selector(
                MIN_MAX_ATTEMPTS, MAX_MAX_ATTEMPTS
            ),
            probatio.Optional(EXPIRY_MINUTES_KEY): number_selector(
                MIN_EXPIRY_MINUTES, MAX_EXPIRY_MINUTES
            ),
            probatio.Optional(LOCKOUT_MINUTES_KEY): number_selector(
                MIN_LOCKOUT_MINUTES, MAX_LOCKOUT_MINUTES
            ),
            # **AP59** (**Q18**): a correct answer waits for a parent by default;
            # a rule from before AP59 names no switch and keeps its own answer
            # (``logic/rules.py`` fills it from the stored rule, not from here).
            probatio.Optional(REQUIRE_APPROVAL_KEY, default=True): selector.BooleanSelector(),
        }
    )

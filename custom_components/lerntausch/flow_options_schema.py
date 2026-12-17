"""
The **options** form of the LernTausch entry: its schema and its conversion.

The Options dialog edits the global knobs of an entry. This module owns the
schema of that dialog and the conversion between what the browser submits
(plain strings, comma-separated lists) and the Home-Assistant-free ``logic``
layer that validates it.

Every field carries a **selector**, because that is what the frontend draws
as an input field (the trap of **AP24**). The twelve switches of **Q15**'s
matrix, the two quiet windows, the palette, the approver list and the six
knobs of the gamification (**AP87**) are all fields of their own -- the
frontend draws one input per schema key, so a nested mapping would be drawn
as static text.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.helpers import selector

from .const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    HISTORY_MAX_DAYS,
)
from .flow_approvers import approvers_selector
from .flow_selectors import (
    MAX_EXPIRY_MINUTES,
    MAX_HISTORY_DAYS,
    MAX_LOCKOUT_MINUTES,
    MAX_MAX_ATTEMPTS,
    number_selector,
    text_selector,
)
from .flow_values import optional_int, optional_text, text_list
from .logic import (
    APPROVERS_KEY,
    CHOREOPS_ENABLED_KEY,
    MIN_EXPIRY_MINUTES,
    MIN_HISTORY_DAYS,
    MIN_LOCKOUT_MINUTES,
    MIN_MAX_ATTEMPTS,
    OPTION_KEYS,
    normalise_options,
    options_defaults,
)
from .logic.notifications import (
    QUIET_CHILD_KEY,
    QUIET_PARENT_KEY,
    matrix_keys,
    switch_of,
    validate_switch,
)
from .logic.options import PALETTE_KEY
from .logic.options_knobs import (
    BADGES_ENABLED_KEY,
    BONUS_FIRST_TRY_KEY,
    DAILY_GOAL_KEY,
    DEFAULT_GRADE_WINDOW,
    GRADE_WINDOW_KEY,
    MAX_DAILY_GOAL,
    MAX_POINTS,
    POINTS_PER_CORRECT_KEY,
    STREAK_BONUS_KEY,
    STREAK_BONUS_MAX_KEY,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = [
    "OPTIONS_SCHEMA",
    "options_data_from_form",
    "options_form_values",
    "options_schema",
]

#: The options that are switches rather than numbers: the twelve of **Q15**'s
#: matrix, the ChoreOps switch and the badges switch of AP87.
_SWITCH_KEYS: tuple[str, ...] = (CHOREOPS_ENABLED_KEY, BADGES_ENABLED_KEY)


def _default_palette() -> str:
    """Return the default palette as the comma-separated form string."""
    palette = options_defaults()[PALETTE_KEY]
    if not isinstance(palette, (list, tuple)):
        return ""
    return ", ".join(str(colour) for colour in palette)


def _switch_fields() -> dict[probatio.Marker, selector.BooleanSelector]:
    """
    Return the twelve switches of **Q15**'s matrix as schema entries.

    The Options page is a **page of switches** -- the frontend draws one input
    per schema key, so a nested mapping would be drawn as static text (the
    trap of **AP24**, ``ha-form-constant.ts``). One key per switch is what
    **Q15**'s "die Matrix ist eine Options-Seite, keine Freitext-Regel" asks
    for, and :mod:`custom_components.lerntausch.logic.notifications` folds them
    back into events and roles (``matrix_from_switches``). The default is **on** --
    the behaviour the entry had before the matrix existed.
    """
    return {
        probatio.Required(key, default=True): selector.BooleanSelector(
            selector.BooleanSelectorConfig()
        )
        for key in matrix_keys()
    }


OPTIONS_SCHEMA = probatio.Schema(
    {
        probatio.Required(
            "challenge_expiry_minutes",
            default=DEFAULT_CHALLENGE_EXPIRY_MIN,
        ): number_selector(MIN_EXPIRY_MINUTES, MAX_EXPIRY_MINUTES),
        probatio.Required(
            "max_attempts",
            default=DEFAULT_MAX_ATTEMPTS,
        ): number_selector(MIN_MAX_ATTEMPTS, MAX_MAX_ATTEMPTS),
        probatio.Required(
            "lockout_minutes",
            default=DEFAULT_LOCKOUT_MIN,
        ): number_selector(MIN_LOCKOUT_MINUTES, MAX_LOCKOUT_MINUTES),
        probatio.Required(
            "history_max_days",
            default=HISTORY_MAX_DAYS,
        ): number_selector(MIN_HISTORY_DAYS, MAX_HISTORY_DAYS),
        # The matrix of **Q15**: which event goes to the child and to the
        # parent. Twelve switches, no typed id and no free text --
        # the **targets** stay the dropdowns of the subentry forms.
        **_switch_fields(),
        # The two Ruhefenster: the window of the child side and of the parent
        # side, as two times ("21:00-07:00"). The empty text means no window.
        probatio.Required(QUIET_CHILD_KEY, default=""): text_selector(),
        probatio.Required(QUIET_PARENT_KEY, default=""): text_selector(),
        probatio.Required(PALETTE_KEY, default=_default_palette()): text_selector(),
        # The approver list: the accounts that hold the parent role
        # without being an admin. The options here are empty on
        # purpose -- the real ones are the accounts this Home Assistant knows,
        # which only the flow can read; :func:`options_schema` fills them in.
        probatio.Required(APPROVERS_KEY, default=list): approvers_selector(),
        # The gamification (AP87, AP94): what a right answer is worth, what
        # the first try is worth extra, what a day of the streak is worth (and
        # the ceiling of that bonus), whether the badges are shown at all and
        # how many tasks a day is the goal.
        probatio.Required(
            POINTS_PER_CORRECT_KEY,
            default=10,
        ): number_selector(0, MAX_POINTS),
        probatio.Required(
            BONUS_FIRST_TRY_KEY,
            default=5,
        ): number_selector(0, MAX_POINTS),
        probatio.Required(
            STREAK_BONUS_KEY,
            default=5,
        ): number_selector(0, MAX_POINTS),
        probatio.Required(
            STREAK_BONUS_MAX_KEY,
            default=20,
        ): number_selector(0, MAX_POINTS),
        probatio.Required(BADGES_ENABLED_KEY, default=True): selector.BooleanSelector(
            selector.BooleanSelectorConfig()
        ),
        probatio.Required(
            DAILY_GOAL_KEY,
            default=3,
        ): number_selector(1, MAX_DAILY_GOAL),
        # How many finished runs the subject grade (Fach-Note) averages. It is a
        # **text** field, so it can be left empty -- and an empty field means
        # "all runs" (the number 0).
        probatio.Required(
            GRADE_WINDOW_KEY,
            default=str(DEFAULT_GRADE_WINDOW),
        ): text_selector(),
    }
)


def options_schema(
    accounts: Sequence[tuple[str, str]] = (),
    current: Sequence[str] = (),
) -> probatio.Schema:
    """
    Return the options form with the approver dropdown filled in.

    The approver list is **dynamic**: its options are the accounts this Home
    Assistant knows, minus the children's own accounts (a child is never a
    parent). The static :data:`OPTIONS_SCHEMA` carries the field with an empty
    list, so the shape of the form is known without a Home Assistant; the flow
    replaces the field with the dropdown of the real accounts.
    """
    return OPTIONS_SCHEMA.extend(
        {
            probatio.Required(APPROVERS_KEY, default=list): approvers_selector(
                accounts, current
            ),
        }
    )


def options_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """Convert one submitted options form to the ``normalise_options`` shape."""
    unknown = sorted(key for key in user_input if key not in OPTION_KEYS)
    if unknown:
        msg = f"options: unknown keys {unknown}"
        raise ValueError(msg)
    data: dict[str, object] = {}
    for key in OPTION_KEYS:
        if key not in user_input:
            continue
        if key in {PALETTE_KEY, APPROVERS_KEY}:
            # Both are **lists**: the palette arrives as a comma-separated
            # string, the approvers as the list of the selected accounts (a
            # multiple selection travels as a list, ``helpers/selector.py``:
            # 2020-2027). A comma-separated string is accepted as well, because
            # that is what an import hands in.
            data[key] = text_list(user_input[key])
        elif switch_of(key) is not None or key in _SWITCH_KEYS:
            # A switch of **Q15**'s matrix: a ``BooleanSelector`` gives a real
            # ``bool``, so anything else is refused here -- a switch that is
            # neither on nor off must not decide who is told.
            data[key] = validate_switch(user_input[key], key)
        elif key in (QUIET_CHILD_KEY, QUIET_PARENT_KEY):
            # A Ruhefenster is a **text** of two times; the empty text means
            # "no window" and ``validate_quiet_hours`` of
            # :mod:`custom_components.lerntausch.logic.options` canonicalises
            # what the user wrote.
            data[key] = optional_text(user_input[key])
        elif key == GRADE_WINDOW_KEY:
            # An empty field means "all runs" (0).
            value = optional_int(user_input[key], key)
            data[key] = 0 if value is None else value
        else:
            value = optional_int(user_input[key], key)
            if value is None:
                msg = f"{key}: a value is required"
                raise ValueError(msg)
            data[key] = value
    return data


def options_form_values(options: object) -> dict[str, object]:
    """Return the form values that suggest an entry's current options."""
    try:
        values = normalise_options(options)
    except ValueError:
        values = options_defaults()
    suggested: dict[str, object] = {}
    for key in OPTION_KEYS:
        value = values[key]
        if key == PALETTE_KEY:
            suggested[key] = _palette_text(value)
        elif key == APPROVERS_KEY:
            # A multiple selection is suggested as a **list** -- core refuses a
            # string for it ("Value should be a list").
            suggested[key] = list(value) if isinstance(value, (list, tuple)) else []
        elif key == GRADE_WINDOW_KEY:
            # A **text** field: 0 ("all runs") is shown as an empty field.
            suggested[key] = "" if value == 0 else str(value)
        elif switch_of(key) is not None or key in _SWITCH_KEYS:
            # A switch is suggested as a real ``bool``, so the browser shows the
            # switch the entry has today.
            suggested[key] = bool(value)
        else:
            suggested[key] = value
    return suggested


def _palette_text(palette: object) -> str:
    """Return the colour palette as the comma-separated string the form shows."""
    if not isinstance(palette, (list, tuple)):
        return ""
    return ", ".join(str(colour) for colour in palette)

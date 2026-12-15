"""
Shape, defaults and validation of the config entry's *options*.

The Options dialog edits one flat mapping of the global knobs that live in
``const.py``: the challenge expiry window, the attempt budget, the lockout
penalty, the history window and the colour palette. This module owns that
shape -- the key names, the defaults and plain callable validators -- so the
flow layer in ``config_flow.py`` stays a thin transport (rule 1 in
``docs/WORKINGPLAN.md`` §5) and every rejection is unit-testable here.

Two decisions from ``docs/WORKINGPLAN.md`` §6 pin the shape:

* **Q4** -- entry options are *defaults*, never caps: a ``rule`` or ``Task``
  that names its own ``max_attempts``/``expiry_minutes``/``lockout_minutes``
  still wins (``logic/workflow_phases.rule_config_for``). Nothing here clamps
  a subentry value, so the keys below are only consulted when no more
  specific value exists.
* **Q5** -- ``MIN_GRADE``/``MAX_GRADE`` (1..12) stay fixed in ``const.py`` and
  in ``logic/validation.py``: changing the bounds would invalidate already
  stored ``State`` documents, so they are deliberately **not** knobs here.

**AP36** adds the **approver list** to the same shape: the Home Assistant
accounts that hold the parent role **without** being an admin (**Q6** of
``docs/WORKINGPLAN.md`` §6). It is a knob of the *entry* -- the user picks the
accounts in the Options dialog -- and it is a **list of account ids**, validated
here like every other value: a non-empty text, no account twice. The list is
empty by default, which is the safe direction: only admins hold the parent role
until the user names somebody.

**AP56** adds the **notification matrix** and the two **Ruhezeiten** to the
same shape: which event goes to the
child and/or to the parent, and the quiet window of each side. The matrix is a
knob like every other one, so it is validated by
:mod:`custom_components.lerntausch.logic.notifications` -- the module that owns
the shape of a notification knob -- and it survives a reload the way the
approver list of AP36 survived: the Options flow writes it into
``entry.options``, the coordinator re-reads it there.

The module is Home-Assistant-free: it reads the integration constants but
neither ``homeassistant`` nor voluptuous/probatio, so it runs with or without
the test shim.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..const import (
    COLORS,
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    HISTORY_MAX_DAYS,
)
from .notifications import (
    CHILD_ROLE,
    MATRIX_PREFIX,
    PARENT_ROLE,
    QUIET_CHILD_KEY,
    QUIET_PARENT_KEY,
    deliver,
    matrix_from_switches,
    matrix_keys,
    quiet_window,
    switch_of,
    validate_switch,
)
from .options_knobs import (
    BADGES_ENABLED_KEY,
    BONUS_FIRST_TRY_KEY,
    DAILY_GOAL_KEY,
    MIN_HISTORY_DAYS,
    POINTS_PER_CORRECT_KEY,
    STREAK_BONUS_KEY,
    STREAK_BONUS_MAX_KEY,
    scoring_defaults,
    scoring_keys,
    validate_approvers,
    validate_daily_goal,
    validate_history_days,
    validate_palette,
    validate_points_knob,
    validate_quiet_hours,
)
from .points import ScoringRules
from .validation import (
    _as_int,
    validate_expiry_minutes,
    validate_lockout_minutes,
    validate_max_attempts,
)

__all__ = [
    "APPROVERS_KEY",
    "BADGES_ENABLED_KEY",
    "BONUS_FIRST_TRY_KEY",
    "CHOREOPS_ENABLED_KEY",
    "DAILY_GOAL_KEY",
    "MATRIX_PREFIX",
    "MIN_HISTORY_DAYS",
    "OPTION_KEYS",
    "POINTS_PER_CORRECT_KEY",
    "QUIET_CHILD_KEY",
    "QUIET_PARENT_KEY",
    "STREAK_BONUS_KEY",
    "STREAK_BONUS_MAX_KEY",
    "approver_ids_from_options",
    "badges_enabled_from_options",
    "choreops_enabled_from_options",
    "daily_goal_from_options",
    "entry_budgets",
    "normalise_options",
    "notify_allowed",
    "notify_matrix_from_options",
    "options_defaults",
    "options_suggestions",
    "quiet_hours_from_options",
    "scoring_rules_from_options",
    "validate_options",
    "validate_approvers",
    "validate_history_days",
    "validate_quiet_hours",
    "validate_palette",
]

EXPIRY_KEY = "challenge_expiry_minutes"
ATTEMPTS_KEY = "max_attempts"
LOCKOUT_KEY = "lockout_minutes"
HISTORY_KEY = "history_max_days"
PALETTE_KEY = "color_palette"
#: The Home Assistant accounts that hold the parent role without being an admin
#:. The list lives in the entry's **options** -- it is a setting of the
#: entry, and the Options dialog is where the user picks the accounts.
APPROVERS_KEY = "approvers"
#: The switch of the **optional** ChoreOps link (v0.8.1): off, LernTausch
#: neither offers the ChoreOps menu points nor watches or calls ChoreOps.
CHOREOPS_ENABLED_KEY = "choreops_enabled"
# The twelve switches of the notification matrix and the two Ruhefenster
# keep their key names in :mod:`custom_components.lerntausch.logic.notifications`,
# the module that owns their shape -- the switches are ``notify_<event>_<role>``
# -- and are imported here so that they join every other knob of
# ``entry.options``. A switch is a **boolean** and a window is a time, so
# neither of them carries a reference to an object.
_QUIET_KEYS: dict[str, str] = {CHILD_ROLE: QUIET_CHILD_KEY, PARENT_ROLE: QUIET_PARENT_KEY}
#: The four knobs of the scoring, by their key.
_POINTS_KEYS: tuple[str, ...] = (
    POINTS_PER_CORRECT_KEY,
    BONUS_FIRST_TRY_KEY,
    STREAK_BONUS_KEY,
    STREAK_BONUS_MAX_KEY,
)

OPTION_KEYS: tuple[str, ...] = (
    EXPIRY_KEY,
    ATTEMPTS_KEY,
    LOCKOUT_KEY,
    HISTORY_KEY,
    PALETTE_KEY,
    APPROVERS_KEY,
    *matrix_keys(),
    QUIET_CHILD_KEY,
    QUIET_PARENT_KEY,
    CHOREOPS_ENABLED_KEY,
    *scoring_keys(),
)

#: The largest value a points knob may have -- a knob of the entry must not
#: turn the score into a number nobody can read.
MAX_POINTS = 1000
#: The largest value the daily goal may have.
MAX_DAILY_GOAL = 50



def _normalise_one(key: str, value: object) -> object:
    """Validate and normalise one knob value, dispatched by its key."""
    if key == EXPIRY_KEY:
        return validate_expiry_minutes(value, EXPIRY_KEY)
    if key == ATTEMPTS_KEY:
        return validate_max_attempts(value, ATTEMPTS_KEY)
    if key == LOCKOUT_KEY:
        return validate_lockout_minutes(value, LOCKOUT_KEY)
    if key == HISTORY_KEY:
        return validate_history_days(value, HISTORY_KEY)
    if key == APPROVERS_KEY:
        return validate_approvers(value, APPROVERS_KEY)
    if key in _QUIET_KEYS.values():
        return validate_quiet_hours(value, key)
    if key in _POINTS_KEYS:
        return validate_points_knob(value, key)
    if key == DAILY_GOAL_KEY:
        return validate_daily_goal(value, DAILY_GOAL_KEY)
    if switch_of(key) is not None or key == CHOREOPS_ENABLED_KEY or key == BADGES_ENABLED_KEY:
        return validate_switch(value, key)
    return validate_palette(value, PALETTE_KEY)


def options_defaults() -> dict[str, object]:
    """Return every knob mapped to its ``const.py`` default (a fresh mapping)."""
    return {
        EXPIRY_KEY: DEFAULT_CHALLENGE_EXPIRY_MIN,
        ATTEMPTS_KEY: DEFAULT_MAX_ATTEMPTS,
        LOCKOUT_KEY: DEFAULT_LOCKOUT_MIN,
        HISTORY_KEY: HISTORY_MAX_DAYS,
        PALETTE_KEY: tuple(COLORS),
        # No approver until the user names one: admins only (the safe direction).
        APPROVERS_KEY: (),
        # **Q15**'s default: every event to both roles, no Ruhefenster -- which
        # is how the entry behaved before the matrix existed. The safety of the
        # layer comes from the targets, not from a switch here (**§13.4**:
        # without a target no note).
        **dict.fromkeys(matrix_keys(), True),
        QUIET_CHILD_KEY: "",
        QUIET_PARENT_KEY: "",
        # On: the link only does something once ChoreOps is installed and a
        # mapping exists, so "on" changes nothing for an entry without one.
        CHOREOPS_ENABLED_KEY: True,
        # The gamification of AP87: the defaults of the scoring, the badges on
        # and a goal of three tasks a day.
        **dict(scoring_defaults()),
    }


def normalise_options(value: object) -> dict[str, object]:
    """
    Return the complete, validated options mapping for ``value``.

    ``None`` or a partial mapping fills the missing knobs with the defaults
    (Q4: those knobs are *defaults*), an unknown key is rejected so a typo in
    the Options dialog cannot silently invent a new one, and every present
    value is validated and normalised.
    """
    if value is None:
        raw: Mapping[str, object] = {}
    elif isinstance(value, Mapping):
        raw = value
    else:
        msg = f"options: expected a mapping, got {type(value).__name__}"
        raise ValueError(msg)
    unknown = sorted(key for key in raw if key not in OPTION_KEYS)
    if unknown:
        msg = f"options: unknown keys {unknown}"
        raise ValueError(msg)
    defaults = options_defaults()
    return {
        key: _normalise_one(key, raw[key]) if key in raw else defaults[key]
        for key in OPTION_KEYS
    }


def options_suggestions(value: object) -> dict[str, object]:
    """Return the values the Options form should suggest for an entry."""
    return normalise_options(value)


def entry_budgets(value: object) -> tuple[int, int, int]:
    """
    Return the ``(max_attempts, expiry_minutes, lockout_minutes)`` of the entry.

    These are the **fallback** budgets of a challenge: a rule that names its own
    values wins over them, and they in turn win over the ``const.py``
    defaults. The coordinator reads them from the entry's options and passes
    them down, so the Options dialog really reaches the challenges.

    ``rules.budgets_from_options`` answers the same question as a mapping
    keyed by the rule's field names; this one is the tuple the workflow wants.
    """
    options = normalise_options(value)
    return (
        _as_int(options[ATTEMPTS_KEY], ATTEMPTS_KEY),
        _as_int(options[EXPIRY_KEY], EXPIRY_KEY),
        _as_int(options[LOCKOUT_KEY], LOCKOUT_KEY),
    )


def validate_options(value: object) -> dict[str, object]:
    """Require an already-complete options mapping and return it normalised."""
    if isinstance(value, Mapping):
        missing = sorted(key for key in OPTION_KEYS if key not in value)
        if missing:
            msg = f"options: missing knobs {missing}"
            raise ValueError(msg)
    else:
        msg = f"options: expected a complete mapping, got {type(value).__name__}"
        raise ValueError(msg)
    return normalise_options(value)


def choreops_enabled_from_options(value: object) -> bool:
    """Say whether the entry's options leave the optional ChoreOps link on."""
    try:
        return bool(normalise_options(value)[CHOREOPS_ENABLED_KEY])
    except ValueError:
        return True


def approver_ids_from_options(value: object) -> tuple[str, ...]:
    """
    Return the approver account ids the entry's options name.

    This is what the coordinator hands to the rights registry
    (:func:`custom_components.lerntausch.ws_registry.set_approvers`) when the
    entry is set up or reloaded: the accounts of the Options dialog that hold
    the parent role without being an admin.

    An options mapping that names no approver gives the empty tuple -- the safe
    direction, in which only admins hold the parent role.
    """
    return validate_approvers(normalise_options(value)[APPROVERS_KEY])


def notify_matrix_from_options(value: object) -> dict[str, dict[str, bool]]:
    """
    Return the notification matrix an entry's options carry.

    This is what the delivery layer reads: the Options dialog writes the
    switches into ``entry.options``, the coordinator re-reads them there (**AP36**'s
    reload-safe pattern), and they are folded back into **Q15**'s matrix of
    events and roles here. A switch the entry does not name is **on** -- the
    default of the decision, and the direction in which a fresh entry keeps
    behaving exactly as it did before AP56.
    """
    options = normalise_options(value)
    return matrix_from_switches({key: options[key] for key in matrix_keys()})


def quiet_hours_from_options(value: object, role: str) -> tuple[int, int] | None:
    """
    Return the Ruhefenster of one role of an entry's options, ``None`` when there is none.

    The window belongs to the **side** of the matrix, not to an event: **Q15**
    gives the child side and the parent side one quiet window each. The value is
    read the tolerant way -- a window the entry cannot parse silences nothing
    (:func:`custom_components.lerntausch.logic.notifications.deliver` does the same
    for a value that never went through the Options form).
    """
    options = normalise_options(value)
    if role not in _QUIET_KEYS:
        msg = f"role: expected one of {tuple(_QUIET_KEYS)}, got {role!r}"
        raise ValueError(msg)
    key = _QUIET_KEYS[role]
    return quiet_window(options[key], key)


def notify_allowed(value: object, event: str, role: str, now: object) -> bool:
    """
    Return whether one entry's options send a note about ``event`` to ``role`` at ``now``.

    The one question **Q15**'s two knobs answer together: is the switch of that
    event and role on, and is the moment outside the Ruhefenster of that side?
    The delivery layer asks it before it calls a service -- and nothing else in
    the entry does, because quiet hours and a switched-off event suppress the
    **note**, never the workflow (**§13.4**'s Leitplanken).
    """
    options = normalise_options(value)
    matrix = notify_matrix_from_options(options)
    if not matrix.get(event, dict.fromkeys((CHILD_ROLE, PARENT_ROLE), False))[role]:
        return False
    return deliver(event, role, now, quiet_hours_from_options(options, role))


def scoring_rules_from_options(value: object) -> ScoringRules:
    """
    Return the scoring rules an entry's options describe.

    The four knobs of the gamification are read here, so the workflow, the
    card and the panel all score the same way. An options mapping that names
    none of them keeps the defaults -- an entry that was set up before AP87
    scores the way the defaults say.
    """
    options = normalise_options(value)
    return ScoringRules.from_mapping({key: options[key] for key in _POINTS_KEYS})


def badges_enabled_from_options(value: object) -> bool:
    """
    Say whether the entry shows the badges.

    Off, the child sees its points and its level but no badges -- the knob
    exists for the families that do not want a trophy case.
    """
    try:
        return bool(normalise_options(value)[BADGES_ENABLED_KEY])
    except ValueError:
        return True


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

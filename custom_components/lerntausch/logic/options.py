"""
Shape, defaults and validation of the config entry's *options* (v1.1.0).

The Options dialog edits one flat mapping of the global knobs that live in
``const.py``: the challenge expiry window, the attempt budget, the lockout
penalty, the history window and the colour palette. The notification knobs
moved to their own module (:mod:`custom_components.lerntausch.notify.options`)
in v1.1.0 -- the rebuild started with a clean slate, and the Options dialog
is now a thinner page. The remaining knobs here cover everything *but*
notifications.

This module owns the **shape** of those non-notification knobs -- the key
names, the defaults and plain callable validators -- so the flow layer in
``config_flow.py`` stays a thin transport (rule 1 in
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

**Legacy approver option:** entries up to v0.22.3 kept an ``approvers`` list
in ``entry.options``. The field is gone (every configured parent holds the
parent role through its ``parent`` subentry), but an old entry still carries
the key: :func:`normalise_options` reads it, drops it and keeps loading. New
entries never write it.

**v1.1.0:** the notification knobs (``notify_*``) are no longer keys of
``entry.options``. They live in :mod:`custom_components.lerntausch.notify.options`
and are validated there; old entries that still carry notification keys are
read the tolerant way (the keys are dropped, the entry loads, the user sees
the new options page).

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
from .options_knobs import (
    BADGES_ENABLED_KEY,
    BONUS_FIRST_TRY_KEY,
    DAILY_GOAL_KEY,
    DEFAULT_GRADE_WINDOW,
    GRADE_WINDOW_KEY,
    MIN_HISTORY_DAYS,
    POINTS_PER_CORRECT_KEY,
    STREAK_BONUS_KEY,
    STREAK_BONUS_MAX_KEY,
    scoring_defaults,
    scoring_keys,
    validate_daily_goal,
    validate_grade_window,
    validate_history_days,
    validate_palette,
    validate_points_knob,
)

# re-export to keep the imports section tidy
_ = (
    BADGES_ENABLED_KEY,
    BONUS_FIRST_TRY_KEY,
    GRADE_WINDOW_KEY,
    MIN_HISTORY_DAYS,
    POINTS_PER_CORRECT_KEY,
    STREAK_BONUS_KEY,
    STREAK_BONUS_MAX_KEY,
    validate_history_days,
    validate_grade_window,
    validate_palette,
)
from .points import ScoringRules
from .validation import (  # noqa: E402
    _as_int,
    validate_expiry_minutes,
    validate_lockout_minutes,
    validate_max_attempts,
)

__all__ = [
    "BADGES_ENABLED_KEY",
    "BONUS_FIRST_TRY_KEY",
    "CHOREOPS_ENABLED_KEY",
    "DAILY_GOAL_KEY",
    "GRADE_WINDOW_KEY",
    "MIN_HISTORY_DAYS",
    "OPTION_KEYS",
    "POINTS_PER_CORRECT_KEY",
    "STREAK_BONUS_KEY",
    "STREAK_BONUS_MAX_KEY",
    "badges_enabled_from_options",
    "choreops_enabled_from_options",
    "entry_budgets",
    "normalise_options",
    "options_defaults",
    "options_suggestions",
    "scoring_rules_from_options",
    "validate_options",
    "validate_history_days",
    "validate_palette",
]

EXPIRY_KEY = "challenge_expiry_minutes"
ATTEMPTS_KEY = "max_attempts"
LOCKOUT_KEY = "lockout_minutes"
HISTORY_KEY = "history_max_days"
PALETTE_KEY = "color_palette"
#: The **legacy** key of the old approver list (up to v0.22.3). Read and
#: dropped: the parent role now belongs to every configured ``parent`` subentry.
LEGACY_APPROVERS_KEY = "approvers"
#: The switch of the **optional** ChoreOps link (v0.8.1): off, LernTausch
#: neither offers the ChoreOps menu points nor watches or calls ChoreOps.
CHOREOPS_ENABLED_KEY = "choreops_enabled"
# v1.1.0: the v1.0.x notification knobs (``notify_*`` and the two quiet
# windows) are dropped from ``entry.options`` here. They live in
# :mod:`custom_components.lerntausch.notify.options` now, where the new
# delivery layer validates them.

OPTION_KEYS: tuple[str, ...] = (
    EXPIRY_KEY,
    ATTEMPTS_KEY,
    LOCKOUT_KEY,
    HISTORY_KEY,
    PALETTE_KEY,
    CHOREOPS_ENABLED_KEY,
    GRADE_WINDOW_KEY,
    *scoring_keys(),
)
#: The largest value a points knob may have -- a knob of the entry must not
#: turn the score into a number nobody can read.
MAX_POINTS = 1000
#: The largest value the daily goal may have.
MAX_DAILY_GOAL = 50
#: The knobs with a validator of their own (not a scoring knob, not a switch).
_OWN_VALIDATORS = {
    DAILY_GOAL_KEY: validate_daily_goal,
    GRADE_WINDOW_KEY: validate_grade_window,
}


def _validate_switch(value: object, key: str) -> bool:
    """Return ``value`` as a strict ``bool``, refusing anything else."""
    if isinstance(value, bool):
        return value
    msg = f"{key}: expected a switch (on or off), got {type(value).__name__}"
    raise ValueError(msg)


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
    if key in _OWN_VALIDATORS:
        return _OWN_VALIDATORS[key](value, key)
    if key == CHOREOPS_ENABLED_KEY or key == BADGES_ENABLED_KEY:
        return _validate_switch(value, key)
    # The points knobs and the daily goal -- they live in
    # ``options_knobs`` and have their own validators. They share the
    # same key prefix (``points_per_correct`` etc.) so the dispatcher
    # checks ``scoring_keys()`` rather than naming them.
    if key in scoring_keys():
        if key == DAILY_GOAL_KEY:
            return validate_daily_goal(value, key)
        return validate_points_knob(value, key)
    return validate_palette(value, PALETTE_KEY)


def options_defaults() -> dict[str, object]:
    """Return every knob mapped to its ``const.py`` default (a fresh mapping)."""
    return {
        EXPIRY_KEY: DEFAULT_CHALLENGE_EXPIRY_MIN,
        ATTEMPTS_KEY: DEFAULT_MAX_ATTEMPTS,
        LOCKOUT_KEY: DEFAULT_LOCKOUT_MIN,
        HISTORY_KEY: HISTORY_MAX_DAYS,
        PALETTE_KEY: tuple(COLORS),
        # On: the link only does something once ChoreOps is installed and a
        # mapping exists, so "on" changes nothing for an entry without one.
        CHOREOPS_ENABLED_KEY: True,
        # The gamification of AP87: the defaults of the scoring, the badges on
        # and a goal of three tasks a day.
        **dict(scoring_defaults()),
        GRADE_WINDOW_KEY: DEFAULT_GRADE_WINDOW,
    }


def normalise_options(value: object) -> dict[str, object]:
    """
    Return the complete, validated options mapping for ``value``.

    ``None`` or a partial mapping fills the missing knobs with the defaults
    (Q4: those knobs are *defaults*), an unknown key is rejected so a typo in
    the Options dialog cannot silently invent a new one, and every present
    value is validated and normalised. The legacy ``approvers`` key of older
    entries is accepted and dropped.

    v1.1.0: keys starting with ``notify_`` (the matrix switches and the two
    quiet windows of v1.0.x) are dropped on read -- the new delivery layer
    (:mod:`custom_components.lerntausch.notify.options`) holds them in its
    own slot, and a leftover key here must not break the load.
    """
    if value is None:
        raw: Mapping[str, object] = {}
    elif isinstance(value, Mapping):
        raw = value
    else:
        msg = f"options: expected a mapping, got {type(value).__name__}"
        raise ValueError(msg)
    # Drop the legacy approver key and every legacy notify_* key. An entry
    # that was configured before v1.1.0 keeps loading; the new layer reads
    # the notify knobs from its own slot.
    current = {
        key: v
        for key, v in raw.items()
        if key not in (LEGACY_APPROVERS_KEY,) and not key.startswith("notify_")
    }
    current.pop("quiet_hours_child", None)
    current.pop("quiet_hours_parent", None)
    unknown = sorted(key for key in current if key not in OPTION_KEYS)
    if unknown:
        msg = f"options: unknown keys {unknown}"
        raise ValueError(msg)
    defaults = options_defaults()
    return {
        key: _normalise_one(key, current[key]) if key in current else defaults[key]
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


def scoring_rules_from_options(value: object) -> ScoringRules:
    """
    Return the scoring rules an entry's options describe.

    The four knobs of the gamification are read here, so the workflow, the
    card and the panel all score the same way. An options mapping that names
    none of them keeps the defaults -- an entry that was set up before AP87
    scores the way the defaults say.
    """
    options = normalise_options(value)
    return ScoringRules.from_mapping(
        {key: options[key] for key in scoring_keys()}
    )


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

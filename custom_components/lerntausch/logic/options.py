"""
Shape, defaults and validation of the config entry's *options* (AP14).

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
from .validation import (
    _as_int,
    validate_expiry_minutes,
    validate_lockout_minutes,
    validate_max_attempts,
)

__all__ = [
    "MIN_HISTORY_DAYS",
    "OPTION_KEYS",
    "options_defaults",
    "options_suggestions",
    "normalise_options",
    "validate_options",
    "validate_history_days",
    "validate_palette",
]

EXPIRY_KEY = "challenge_expiry_minutes"
ATTEMPTS_KEY = "max_attempts"
LOCKOUT_KEY = "lockout_minutes"
HISTORY_KEY = "history_max_days"
PALETTE_KEY = "color_palette"

OPTION_KEYS: tuple[str, ...] = (EXPIRY_KEY, ATTEMPTS_KEY, LOCKOUT_KEY, HISTORY_KEY, PALETTE_KEY)

MIN_HISTORY_DAYS = 1
HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


def validate_history_days(value: object, label: str = HISTORY_KEY) -> int:
    """Ensure the history window keeps at least one day."""
    days = _as_int(value, label)
    if days < MIN_HISTORY_DAYS:
        msg = f"{label}: history days must be at least {MIN_HISTORY_DAYS}, got {days}"
        raise ValueError(msg)
    return days


def validate_palette(value: object, label: str = PALETTE_KEY) -> tuple[str, ...]:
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
            or any(digit not in HEX_DIGITS for digit in trimmed[1:])
        ):
            msg = f"{label}[{index}]: expected a hex colour like #06d6a0, got {trimmed!r}"
            raise ValueError(msg)
        palette.append(trimmed)
    return tuple(palette)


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
    return validate_palette(value, PALETTE_KEY)


def options_defaults() -> dict[str, object]:
    """Return every knob mapped to its ``const.py`` default (a fresh mapping)."""
    return {
        EXPIRY_KEY: DEFAULT_CHALLENGE_EXPIRY_MIN,
        ATTEMPTS_KEY: DEFAULT_MAX_ATTEMPTS,
        LOCKOUT_KEY: DEFAULT_LOCKOUT_MIN,
        HISTORY_KEY: HISTORY_MAX_DAYS,
        PALETTE_KEY: tuple(COLORS),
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
    values wins over them (**Q4**), and they in turn win over the ``const.py``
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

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

**AP36** adds the **approver list** to the same shape: the Home Assistant
accounts that hold the parent role **without** being an admin (**Q6** of
``docs/WORKINGPLAN.md`` §6). It is a knob of the *entry* -- the user picks the
accounts in the Options dialog -- and it is a **list of account ids**, validated
here like every other value: a non-empty text, no account twice. The list is
empty by default, which is the safe direction: only admins hold the parent role
until the user names somebody.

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
    "APPROVERS_KEY",
    "MIN_HISTORY_DAYS",
    "OPTION_KEYS",
    "approver_ids_from_options",
    "options_defaults",
    "options_suggestions",
    "normalise_options",
    "validate_options",
    "validate_approvers",
    "validate_history_days",
    "validate_palette",
]

EXPIRY_KEY = "challenge_expiry_minutes"
ATTEMPTS_KEY = "max_attempts"
LOCKOUT_KEY = "lockout_minutes"
HISTORY_KEY = "history_max_days"
PALETTE_KEY = "color_palette"
#: The Home Assistant accounts that hold the parent role without being an admin
#: (**Q6**). The list lives in the entry's **options** -- it is a setting of the
#: entry, and the Options dialog is where the user picks the accounts.
APPROVERS_KEY = "approvers"

OPTION_KEYS: tuple[str, ...] = (
    EXPIRY_KEY,
    ATTEMPTS_KEY,
    LOCKOUT_KEY,
    HISTORY_KEY,
    PALETTE_KEY,
    APPROVERS_KEY,
)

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


def validate_approvers(value: object, label: str = APPROVERS_KEY) -> tuple[str, ...]:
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


def approver_ids_from_options(value: object) -> tuple[str, ...]:
    """
    Return the approver account ids the entry's options name (AP36).

    This is what the coordinator hands to the rights registry
    (:func:`custom_components.lerntausch.ws_registry.set_approvers`) when the
    entry is set up or reloaded: the accounts of the Options dialog that hold
    the parent role without being an admin (**Q6**).

    An options mapping that names no approver gives the empty tuple -- the safe
    direction, in which only admins hold the parent role.
    """
    return validate_approvers(normalise_options(value)[APPROVERS_KEY])

"""
Tests for the config-entry options shape (AP14).

The Options dialog's flat mapping of the ``const.py`` knobs is normalised and
validated here so ``config_flow.py`` stays a thin transport (rule 1 in
``docs/WORKINGPLAN.md`` §5). Two decisions from §6 are pinned by these tests:
**Q4** -- the knobs are *defaults*, never caps, so a rule or task naming its own
budget still wins; **Q5** -- the grade bounds stay fixed, so they are not a knob
and a form trying to set them is rejected as an unknown key.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.const import (
    COLORS,
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    HISTORY_MAX_DAYS,
)
from custom_components.lerntausch.logic import (
    DEFAULT_GRADE_WINDOW,
    MIN_HISTORY_DAYS,
    OPTION_KEYS,
    Rule,
    approver_ids_from_options,
    grade_window_from_options,
    normalise_options,
    options_defaults,
    options_suggestions,
    validate_approvers,
    validate_history_days,
    validate_options,
    validate_palette,
    validate_rule,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_shape_is_exactly_the_knob_set() -> None:
    """The defaults map every knob of ``OPTION_KEYS`` to its ``const.py`` value."""
    defaults = options_defaults()
    expect(set(defaults) == set(OPTION_KEYS), "the shape is exactly the knob set")
    expect(defaults["challenge_expiry_minutes"] == DEFAULT_CHALLENGE_EXPIRY_MIN, "expiry default")
    expect(defaults["max_attempts"] == DEFAULT_MAX_ATTEMPTS, "attempts default")
    expect(defaults["lockout_minutes"] == DEFAULT_LOCKOUT_MIN, "lockout default")
    expect(defaults["history_max_days"] == HISTORY_MAX_DAYS, "history default")
    expect(defaults["color_palette"] == tuple(COLORS), "palette default is const's")
    expect(options_defaults() is not defaults, "each call returns a fresh mapping")


def test_missing_knobs_take_the_defaults() -> None:
    """A partial submission keeps its own values and fills the rest (Q4)."""
    partial = normalise_options({"max_attempts": 4, "history_max_days": 30})
    expect(partial["max_attempts"] == 4, "the submitted knob wins")
    expect(partial["history_max_days"] == 30, "the submitted window wins")
    expect(
        partial["challenge_expiry_minutes"] == DEFAULT_CHALLENGE_EXPIRY_MIN,
        "the rest is default",
    )
    expect(partial["lockout_minutes"] == DEFAULT_LOCKOUT_MIN, "the rest is default")


def test_no_options_gives_the_defaults() -> None:
    """An entry created before the options flow still has a complete mapping."""
    expect(normalise_options(None) == options_defaults(), "None gives the defaults")
    expect(normalise_options({}) == options_defaults(), "an empty mapping gives them")


def test_normalisation_is_idempotent() -> None:
    """Re-normalising a stored mapping changes nothing, so reloads are stable."""
    once = normalise_options({"max_attempts": 3, "color_palette": ["#06d6a0"]})
    expect(normalise_options(once) == once, "normalising twice is normalising once")
    expect(once["color_palette"] == ("#06d6a0",), "the palette is normalised to a tuple")


def test_suggestions_use_the_entry_options() -> None:
    """The Options form suggests the entry's current values or the defaults."""
    expected = normalise_options({"max_attempts": 5})
    expect(options_suggestions({"max_attempts": 5}) == expected, "entry wins")
    expect(options_suggestions(None) == options_defaults(), "no options suggests the defaults")


def test_grade_bounds_are_not_a_knob() -> None:
    """Q5: the grade bounds stay fixed, so the form cannot offer them."""
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_options({"min_grade": 2})
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_options({"min_grade": 2, "max_grade": 10})


def test_unknown_keys_are_rejected() -> None:
    """A typo in the Options dialog cannot invent a new knob."""
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_options({"expiry_minutes": 30})
    with pytest.raises(ValueError, match="expected a mapping"):
        normalise_options("thirty")
    with pytest.raises(ValueError, match="expected a mapping"):
        normalise_options(30)


def test_knob_bounds_are_enforced() -> None:
    """Every knob is validated with the logic layer's own bounds."""
    with pytest.raises(ValueError, match="expiry minutes must be greater than 0"):
        normalise_options({"challenge_expiry_minutes": 0})
    with pytest.raises(ValueError, match="max attempts must be at least"):
        normalise_options({"max_attempts": 0})
    with pytest.raises(ValueError, match="lockout minutes must be at least"):
        normalise_options({"lockout_minutes": -5})
    with pytest.raises(ValueError, match="history days must be at least"):
        normalise_options({"history_max_days": 0})
    expect(validate_history_days(MIN_HISTORY_DAYS) == MIN_HISTORY_DAYS, "one day is the boundary")
    with pytest.raises(ValueError, match="expected an integer"):
        normalise_options({"max_attempts": "4"})
    with pytest.raises(ValueError, match="expected an integer"):
        normalise_options({"max_attempts": True})


def test_the_grade_window_is_a_knob_of_the_entry() -> None:
    """The Fach-Note averages the last N runs; 0 (an empty field) means all."""
    expect("grade_window" in OPTION_KEYS, "the knob is part of the shape")
    expect(options_defaults()["grade_window"] == DEFAULT_GRADE_WINDOW, "ten runs by default")
    expect(normalise_options({"grade_window": 5})["grade_window"] == 5, "a window of five")
    expect(normalise_options({"grade_window": 0})["grade_window"] == 0, "zero means all")
    expect(grade_window_from_options({"grade_window": 3}) == 3, "the window is read back")
    expect(grade_window_from_options({}) == DEFAULT_GRADE_WINDOW, "the default without a knob")
    with pytest.raises(ValueError):
        normalise_options({"grade_window": -1})


def test_palette_shape_is_validated() -> None:
    """A palette is a non-empty list of plain hex colours, kept in order."""
    trimmed = validate_palette(["#FFFFFF", " #06d6a0 "])
    expect(trimmed == ("#FFFFFF", "#06d6a0"), "trimmed, in order")
    expect(validate_palette(tuple(COLORS)) == tuple(COLORS), "the default palette survives")
    with pytest.raises(ValueError, match="at least one colour"):
        validate_palette([])
    with pytest.raises(ValueError, match="expected a list of colours"):
        validate_palette("#06d6a0")
    with pytest.raises(ValueError, match="expected a hex colour"):
        validate_palette(["red"])
    with pytest.raises(ValueError, match="expected a hex colour"):
        validate_palette(["#06d6"])
    with pytest.raises(ValueError, match="expected a colour string"):
        validate_palette([3])


def test_options_are_defaults_not_caps() -> None:
    """Q4: nothing here clamps a knob, so a rule or task value still wins."""
    expect(normalise_options({"max_attempts": 40})["max_attempts"] == 40, "no cap applied")
    rule = Rule(
        rule_id="r1",
        privilege="garden",
        task_ids=("t1",),
        max_attempts=40,
        expiry_minutes=90,
        lockout_minutes=0,
    )
    expect(validate_rule(rule) is rule, "the rule's own budget is untouched")


def test_validate_options_requires_completeness() -> None:
    """Consumers get a complete mapping or a precise rejection."""
    complete = options_defaults()
    expect(validate_options(complete) == complete, "a complete mapping passes")
    with pytest.raises(ValueError, match="missing knobs"):
        validate_options({"max_attempts": 4})
    with pytest.raises(ValueError, match="expected a complete mapping"):
        validate_options(None)


# --- AP36: the approver list of the entry ------------------------------------


def test_the_approvers_are_a_list_of_account_ids() -> None:
    """The approver list holds account ids -- trimmed, and never twice."""
    expect(options_defaults()["approvers"] == (), "no approver by default")
    expect(
        normalise_options({"approvers": [" u-ada ", "u-cem"]})["approvers"]
        == ("u-ada", "u-cem"),
        "the ids are trimmed",
    )
    expect(validate_approvers(["u-ada"]) == ("u-ada",), "the validator returns a tuple")
    expect(validate_approvers([]) == (), "an empty list is no approver")


def test_the_approver_list_is_validated() -> None:
    """A malformed approver list is refused instead of being stored."""
    with pytest.raises(ValueError, match="expected a list of account ids"):
        normalise_options({"approvers": "u-ada"})
    with pytest.raises(ValueError, match="expected a list of account ids"):
        normalise_options({"approvers": 7})
    with pytest.raises(ValueError, match="must not be empty"):
        normalise_options({"approvers": ["  "]})
    with pytest.raises(ValueError, match="is listed twice"):
        normalise_options({"approvers": ["u-ada", "u-ada"]})
    with pytest.raises(ValueError, match="expected an account id"):
        normalise_options({"approvers": [7]})


def test_the_approver_ids_are_read_from_the_options() -> None:
    """The coordinator reads the approvers out of the entry's options (AP36)."""
    expect(
        approver_ids_from_options({"approvers": ["u-ada"]}) == ("u-ada",),
        "the ids are read from the options",
    )
    expect(approver_ids_from_options(None) == (), "no options, no approver")
    expect(approver_ids_from_options({}) == (), "an entry without the key has none")
    expect(
        approver_ids_from_options({"max_attempts": 3}) == (),
        "an entry without approvers keeps the admins-only rule",
    )


def test_the_approvers_are_part_of_the_knob_set() -> None:
    """The approver list is a knob of the entry, like every other setting."""
    expect("approvers" in OPTION_KEYS, "the knob is part of the shape")
    expect(
        set(options_defaults()) == set(OPTION_KEYS),
        "the defaults map every knob, the approvers included",
    )

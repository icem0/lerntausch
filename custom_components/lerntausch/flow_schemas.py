"""
Probatio form schemas and form/data conversion for the LernTausch flows.

The AP07-AP16 flows passed ``data_schema=None`` and handed a plain options
mapping to ``add_suggested_values_to_schema``. Real Home Assistant renders no
inputs for ``None`` and requires a ``probatio.Schema`` for the suggestion helper, so
the setup dialog came up empty and the options dialog raised as soon as a user
clicked *Configure*. This module owns the real schemas and the conversion
between what the browser submits (plain strings, comma-separated lists) and
what the Home-Assistant-free ``logic`` layer validates.

Two shapes are accepted on purpose:

* the **form shape** -- every list is one comma-separated string, every
  optional number is either an integer or ``""`` (an untouched form field);
* the **subentry shape** -- the JSON mapping core stores (lists stay lists,
  ``None`` stays ``None``), which is what tests and JSON imports hand in.

``config_flow.py`` stays the transport: it only chooses a schema, converts the
submitted mapping and passes the result to ``logic``. Task forms are the one
exception split out to ``flow_tasks.py`` (kind-specific payload shape).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio

from .const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    HISTORY_MAX_DAYS,
)
from .flow_tasks import (
    ANSWERS_KEY,
    CORRECT_KEY,
    MATH_KEY,
    OPERANDS_KEY,
    OPERATOR_KEY,
    OPTIONS_KEY,
    TARGET_KEY,
    TASK_KINDS,
    WORD_KEY,
    task_data_from_form,
    task_form_values,
)
from .flow_values import optional_int, optional_text, text_list
from .logic import (
    CHILD_ID_KEY,
    EXPIRY_MINUTES_KEY,
    GRADE_KEY,
    HA_USER_ID_KEY,
    KIND_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    MIN_EXPIRY_MINUTES,
    MIN_HISTORY_DAYS,
    MIN_LOCKOUT_MINUTES,
    MIN_MAX_ATTEMPTS,
    NAME_KEY,
    OPTION_KEYS,
    PIN_KEY,
    PRIVILEGE_KEY,
    PRIVILEGES_KEY,
    QUESTION_KEY,
    TASK_IDS_KEY,
    normalise_options,
    options_defaults,
)
from .logic.options import PALETTE_KEY

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "CHILD_SCHEMA",
    "ENTRY_SCHEMA",
    "OPTIONS_SCHEMA",
    "RULE_SCHEMA",
    "TASK_SCHEMA",
    "child_data_from_form",
    "child_form_values",
    "entry_children",
    "options_data_from_form",
    "options_form_values",
    "rule_data_from_form",
    "rule_form_values",
    "task_data_from_form",
    "task_form_values",
    "text_list",
]

TITLE_KEY = "title"
CHILDREN_KEY = "children"

_GRADE_FIELD = probatio.Any("", probatio.Coerce(int))
_OPTIONAL_INT_FIELD = probatio.Any("", probatio.Coerce(int))


def _default_palette() -> str:
    """Return the default palette as the comma-separated form string."""
    return ", ".join(str(colour) for colour in options_defaults()[PALETTE_KEY])


ENTRY_SCHEMA = probatio.Schema(
    {
        probatio.Required(TITLE_KEY, default="LernTausch"): str,
    }
)

OPTIONS_SCHEMA = probatio.Schema(
    {
        probatio.Required(
            "challenge_expiry_minutes",
            default=DEFAULT_CHALLENGE_EXPIRY_MIN,
        ): probatio.All(probatio.Coerce(int), probatio.Range(min=MIN_EXPIRY_MINUTES)),
        probatio.Required(
            "max_attempts",
            default=DEFAULT_MAX_ATTEMPTS,
        ): probatio.All(probatio.Coerce(int), probatio.Range(min=MIN_MAX_ATTEMPTS)),
        probatio.Required(
            "lockout_minutes",
            default=DEFAULT_LOCKOUT_MIN,
        ): probatio.All(probatio.Coerce(int), probatio.Range(min=MIN_LOCKOUT_MINUTES)),
        probatio.Required(
            "history_max_days",
            default=HISTORY_MAX_DAYS,
        ): probatio.All(probatio.Coerce(int), probatio.Range(min=MIN_HISTORY_DAYS)),
        probatio.Required(PALETTE_KEY, default=_default_palette()): str,
    }
)

CHILD_SCHEMA = probatio.Schema(
    {
        probatio.Optional(CHILD_ID_KEY, default=""): str,
        probatio.Required(NAME_KEY, default=""): str,
        probatio.Optional(GRADE_KEY, default=""): _GRADE_FIELD,
        probatio.Optional(PRIVILEGES_KEY, default=""): str,
        probatio.Optional(
            HA_USER_ID_KEY,
            default="",
            description={
                "label": "Home Assistant account (optional)",
                "description": (
                    "The HA user id of the child's own account. "
                    "Find it under Users > [name] > ID in Home Assistant."
                ),
            },
        ): str,
        probatio.Optional(PIN_KEY, default=""): str,
    }
)

TASK_SCHEMA = probatio.Schema(
    {
        probatio.Required(KIND_KEY, default=MATH_KEY): probatio.In(TASK_KINDS),
        probatio.Required(QUESTION_KEY, default=""): str,
        probatio.Optional(TARGET_KEY, default=""): str,
        probatio.Optional(OPERANDS_KEY, default=""): str,
        probatio.Optional(OPERATOR_KEY, default=""): str,
        probatio.Optional(OPTIONS_KEY, default=""): str,
        probatio.Optional(CORRECT_KEY, default=""): str,
        probatio.Optional(WORD_KEY, default=""): str,
        probatio.Optional(ANSWERS_KEY, default=""): str,
    }
)

RULE_SCHEMA = probatio.Schema(
    {
        probatio.Required(PRIVILEGE_KEY, default=""): str,
        probatio.Required(TASK_IDS_KEY, default=""): str,
        probatio.Optional(MAX_ATTEMPTS_KEY, default=""): _OPTIONAL_INT_FIELD,
        probatio.Optional(EXPIRY_MINUTES_KEY, default=""): _OPTIONAL_INT_FIELD,
        probatio.Optional(LOCKOUT_MINUTES_KEY, default=""): _OPTIONAL_INT_FIELD,
    }
)


def entry_children(value: object) -> list[str] | None:
    """Return the child names of the entry form, ``None`` for an unusable value."""
    if isinstance(value, (list, tuple, str)):
        return text_list(value)
    return None


def child_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """Convert one submitted child form (or subentry mapping) to logic data."""
    data: dict[str, object] = dict(user_input)
    if GRADE_KEY in data:
        data[GRADE_KEY] = optional_int(data[GRADE_KEY], GRADE_KEY)
    if PRIVILEGES_KEY in data:
        data[PRIVILEGES_KEY] = text_list(data[PRIVILEGES_KEY])
    if HA_USER_ID_KEY in data:
        data[HA_USER_ID_KEY] = optional_text(data[HA_USER_ID_KEY])
    if PIN_KEY in data:
        data[PIN_KEY] = optional_text(data[PIN_KEY])
    return data


def child_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored child subentry."""
    privileges = data.get(PRIVILEGES_KEY) or ()
    grade = data.get(GRADE_KEY)
    return {
        CHILD_ID_KEY: "",
        NAME_KEY: str(data.get(NAME_KEY) or ""),
        GRADE_KEY: "" if grade is None else str(grade),
        PRIVILEGES_KEY: ", ".join(str(item) for item in privileges),
        HA_USER_ID_KEY: str(data.get(HA_USER_ID_KEY) or ""),
        PIN_KEY: str(data.get(PIN_KEY) or ""),
    }


def rule_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """Convert one submitted rule form (or subentry mapping) to logic data."""
    data: dict[str, object] = dict(user_input)
    if TASK_IDS_KEY in data:
        data[TASK_IDS_KEY] = text_list(data[TASK_IDS_KEY])
    for key in (MAX_ATTEMPTS_KEY, EXPIRY_MINUTES_KEY, LOCKOUT_MINUTES_KEY):
        if key in data:
            data[key] = optional_int(data[key], key)
    return data


def rule_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored rule subentry."""
    task_ids = data.get(TASK_IDS_KEY) or ()
    values: dict[str, object] = {
        PRIVILEGE_KEY: str(data.get(PRIVILEGE_KEY) or ""),
        TASK_IDS_KEY: ", ".join(str(item) for item in task_ids),
    }
    for key in (MAX_ATTEMPTS_KEY, EXPIRY_MINUTES_KEY, LOCKOUT_MINUTES_KEY):
        value = data.get(key)
        values[key] = "" if value is None else str(value)
    return values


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
        if key == PALETTE_KEY:
            data[key] = text_list(user_input[key])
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
    return {
        key: ", ".join(str(item) for item in values[key]) if key == PALETTE_KEY else values[key]
        for key in OPTION_KEYS
    }

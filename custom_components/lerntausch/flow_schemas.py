"""
Probatio form schemas and form/data conversion for the LernTausch flows.

The AP07-AP16 flows passed ``data_schema=None`` and handed a plain options
mapping to ``add_suggested_values_to_schema``. Real Home Assistant renders no
inputs for ``None`` and requires a ``probatio.Schema`` for the suggestion helper, so
the setup dialog came up empty and the options dialog raised as soon as a user
clicked *Configure*. This module owns the real schemas and the conversion
between what the browser submits (plain strings, comma-separated lists) and
what the Home-Assistant-free ``logic`` layer validates.

Every field of every form carries a **selector**, because that is
what the frontend draws as an input field -- a plain ``str`` or
``probatio.Any("", probatio.Coerce(int))`` is drawn as a string input or (in
the case of the ``Any``) as *static text* without any input field at all. The
selectors themselves live in :mod:`flow_selectors`; this module owns the
entry-level schemas and the conversion between the form and the logic layer.

Two shapes are accepted on purpose:

* the **form shape** -- every list is one comma-separated string or a list of
  strings, every optional number is either a number or ``""`` (an untouched
  form field);
* the **subentry shape** -- the JSON mapping core stores (lists stay lists,
  ``None`` stays ``None``), which is what tests and JSON imports hand in.

``config_flow.py`` stays the transport: it only chooses a schema, converts the
submitted mapping and passes the result to ``logic``. Task forms are the one
exception split out to ``flow_tasks.py`` (kind-specific payload shape).
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

import probatio

from .const import NOTIFY_SERVICE_KEY
from .flow_selectors import text_selector
from .flow_tasks import (
    task_data_from_form,
    task_form_values,
)
from .flow_values import optional_int, optional_text, text_list
from .logic import (
    BIRTH_YEAR_KEY,
    EXPIRY_MINUTES_KEY,
    FILTER_KEYS,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    HA_USER_ID_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    PRIVILEGE_KEY,
    REQUIRE_APPROVAL_KEY,
    SCHOOL_TYPE_KEY,
    TASK_IDS_KEY,
    class_after_school_year_change,
    class_for_birth_year,
    school_year_start,
)
from .notify.flow import NO_TARGET
from .notify.targets import usable_notify_service

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "ENTRY_SCHEMA",
    "child_class",
    "child_class_value",
    "child_data_from_form",
    "child_form_values",
    "rule_data_from_form",
    "rule_form_values",
    "split_notify_target",
    "task_data_from_form",
    "task_form_values",
    "text_list",
]

TITLE_KEY = "title"

ENTRY_SCHEMA = probatio.Schema(
    {
        probatio.Required(TITLE_KEY, default=""): text_selector(),
    }
)


def child_class(user_input: Mapping[str, Any]) -> int | None:
    """
    Return the class the child form names, ``None`` when it derives one.

    Since v0.27.0 the class is a field of the form: the parent says which class
    the child is in now, and the integration counts it up every 1 September. An
    empty class field means "derive it from the birth year", which is how an
    entry configured before v0.27.0 reads; a form that names neither is up to
    the flow -- only the **add** step refuses it, a reconfigure keeps the class
    the subentry already has.
    """
    return optional_int(user_input.get(GRADE_KEY), GRADE_KEY)


def child_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """
    Convert one submitted child form (or subentry mapping) to logic data.

    The form carries the **person's** data: the account, the **class**, the
    birth year and the school type. The privileges and the PIN are no fields
    of the form.

    The **class** is what the parent typed, and it is anchored to the school
    year that runs today: the class the form names is the class of the child
    *now*, and :func:`custom_components.lerntausch.logic.school.class_after_school_year_change`
    counts it up from that anchor every 1 September. A form that names **no**
    class says nothing about it -- the field stays out of the data, which is
    both the birth-year rule of an entry configured before v0.27.0 and what
    keeps the class of a reconfigured subentry.

    The **notify target** of the child (AP35/F8) is a runtime key of the
    subentry: the logic layer knows the person's data only and refuses every
    other key, so the flow takes it out of the way before it validates the
    data (:func:`split_notify_target`) and stores it beside it.

    **AP58** adds the four **task filters** -- whitelist and blacklist,
    each of task ids and catalog topics. They are no person data, but the form
    fills them from multiple dropdowns, so they are converted to
    **lists**, never to one typed comma-separated string.
    """
    data: dict[str, object] = dict(user_input)
    grade = child_class(user_input)
    if grade is None:
        # The form says nothing about the class: both keys stay out, so a
        # reconfigure keeps what the subentry has and an add falls back to the
        # birth year.
        data.pop(GRADE_KEY, None)
        data.pop(GRADE_SCHOOL_YEAR_KEY, None)
    else:
        data[GRADE_KEY] = grade
        data[GRADE_SCHOOL_YEAR_KEY] = school_year_start(date.today())
    if BIRTH_YEAR_KEY in data:
        data[BIRTH_YEAR_KEY] = optional_int(data[BIRTH_YEAR_KEY], BIRTH_YEAR_KEY)
    if HA_USER_ID_KEY in data:
        data[HA_USER_ID_KEY] = optional_text(data[HA_USER_ID_KEY])
    if SCHOOL_TYPE_KEY in data:
        data[SCHOOL_TYPE_KEY] = optional_text(data[SCHOOL_TYPE_KEY])
    if NOTIFY_SERVICE_KEY in data:
        data[NOTIFY_SERVICE_KEY] = optional_text(data[NOTIFY_SERVICE_KEY])
    # A multiple selection arrives as a **list** (core's own
    # requirement, ``helpers/selector.py``:2020-2027) and is stored as one, so
    # an empty selection is an empty list -- "this filter restricts nothing",
    # which is not the same answer as leaving the field out.
    for key in FILTER_KEYS:
        if key in data:
            data[key] = text_list(data[key])
    return data


def split_notify_target(data: Mapping[str, Any]) -> tuple[dict[str, Any], str | None]:
    """
    Return the subentry data without the notify target, and the target itself.

    The **notify target** of a child (AP35/F8) is a runtime key of the child
    subentry: the logic layer knows the person's data only and refuses every
    other key, so the flow takes it out before it validates the data and stores
    it beside it.

    The sentinel of the dropdown (``notify.flow.NO_TARGET``) means *no target*:
    it becomes the empty string, and a child without a target gets no note
    (the safe default).
    """
    rest = {key: value for key, value in data.items() if key != NOTIFY_SERVICE_KEY}
    target = data.get(NOTIFY_SERVICE_KEY)
    if not isinstance(target, str) or not target.strip() or target == NO_TARGET:
        return rest, None
    return rest, target


def child_class_value(data: Mapping[str, Any]) -> int | None:
    """
    Return the class one stored child is in now, ``None`` when nothing names one.

    This is what the class field of a reconfigure form suggests: the stored
    class counted up since its anchor school year, or the class the birth year
    gives. A birth year that names no class at all has no suggestion -- and
    naming none must not raise out of a flow that only shows a form.
    """
    grade = optional_int(data.get(GRADE_KEY), GRADE_KEY)
    if grade is not None:
        return class_after_school_year_change(
            grade,
            optional_int(data.get(GRADE_SCHOOL_YEAR_KEY), GRADE_SCHOOL_YEAR_KEY),
            date.today(),
        )
    birth_year = optional_int(data.get(BIRTH_YEAR_KEY), BIRTH_YEAR_KEY)
    if birth_year is None:
        return None
    try:
        return class_for_birth_year(birth_year, date.today())
    except ValueError:
        return None


def child_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored child subentry."""
    values: dict[str, object] = {
        HA_USER_ID_KEY: str(data.get(HA_USER_ID_KEY) or ""),
        SCHOOL_TYPE_KEY: str(data.get(SCHOOL_TYPE_KEY) or ""),
        NOTIFY_SERVICE_KEY: usable_notify_service(data.get(NOTIFY_SERVICE_KEY)) or NO_TARGET,
    }
    # The class is suggested as the one the child is in **now**: the stored
    # class counted up since its anchor, or the one the birth year gives.
    # Suggesting the stored base instead would move a child back to school the
    # moment the form is re-saved in a later school year.
    if suggested := child_class_value(data):
        values[GRADE_KEY] = suggested
    birth_year = data.get(BIRTH_YEAR_KEY)
    # The birth year is a **number** field, so the suggestion is a number --
    # and a child without one suggests nothing at all.
    if birth_year is not None:
        values[BIRTH_YEAR_KEY] = int(birth_year)
    # A multiple selection is suggested as a **list** -- core
    # refuses a string for one -- and a child without filters suggests empty
    # lists, which is what re-saving them means: nothing restricted.
    values.update({key: list(data.get(key) or ()) for key in FILTER_KEYS})
    return values


def rule_data_from_form(user_input: Mapping[str, Any]) -> dict[str, object]:
    """Convert one submitted rule form (or subentry mapping) to logic data."""
    data: dict[str, object] = dict(user_input)
    if TASK_IDS_KEY in data:
        # Core validates a multiple selection against a **list**
        # (``helpers/selector.py``:2020-2027); a comma-separated string is
        # accepted as well, because that is what an import hands in.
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
        # A multiple selection is suggested as a **list** -- core refuses a
        # string for it ("Value should be a list").
        TASK_IDS_KEY: [str(item) for item in task_ids],
        # An existing rule keeps the switch it was saved with -- an
        # old rule without the key suggests off, never Q18's new-rule default.
        REQUIRE_APPROVAL_KEY: bool(data.get(REQUIRE_APPROVAL_KEY, False)),
    }
    for key in (MAX_ATTEMPTS_KEY, EXPIRY_MINUTES_KEY, LOCKOUT_MINUTES_KEY):
        value = data.get(key)
        if value is not None:
            values[key] = int(value)
    return values

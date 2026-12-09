"""
The form schemas of the LernTausch config subentry flows (AP24).

**Q12** of ``docs/WORKINGPLAN.md`` §6: no reference to an existing object is
typed by hand any more -- every field that names one becomes a dropdown whose
options carry the **real** data, so the user picks "Anna" or "Ben" instead of
guessing an id.

**AP24** goes one step further: *every* field of *every* form carries a
**selector**, because that is what the frontend draws as an input field. The
pattern that made the forms unusable was ``probatio.Any("", probatio.Coerce(int))``:
it serialises to ``{"type": "constant", "value": ""}`` and the frontend renders
a constant as **static text** (``ha-form-constant.ts``) -- a label without an
input field. A number therefore gets a :class:`selector.NumberSelector` (with
its bounds and the box mode), a text a :class:`selector.TextSelector` and a
choice a :class:`selector.SelectSelector`.

The dropdown modes are core's own: ``SelectSelectorMode`` knows ``LIST`` and
``DROPDOWN`` **only** (``helpers/selector.py``:1961-1965) -- a *multiple*
selection is ``DROPDOWN`` plus ``multiple=True``, which the frontend draws as
a chip selection. The ``DROPDOWN_MULTIPLE`` of an earlier draft does not exist
in core: it raised an ``AttributeError`` and killed the whole rule flow, while
the test shim -- which had invented the value -- kept the tests green (shim
honesty, rule 3 of §5).

What each dropdown offers:

* **the account** (``ha_user_id``) -- every Home Assistant account, labelled
  with the account's name, from ``hass.auth.async_get_users()``. A value that
  is not on the list is still accepted (``custom_value``), so an account that
  was created later can be typed in;
* **the task kind** (``kind``) -- the three kinds the workflow knows, labelled
  in German ("Mathematik", "Multiple Choice", "Vokabeln");
* **the privilege** (``privilege``) -- the privileges the entry's rules already
  unlock, plus free text for a new one;
* **the tasks** (``task_ids``) -- the tasks the entry's task subentries declare,
  selectable several at once;
* **the notify target** (``notify_service``) -- the notify services this Home
  Assistant has registered, labelled with their call name. Shared services
  (``persistent_notification``) and the entity service ``send_message`` are not
  offered: a child note cannot go there (``flow_notify.py``).
* **the task filters** (**AP58**) -- the child's whitelist and blacklist of
  **task ids** (the entry's tasks, labelled with their question) and of **tags**
  (the catalog's, labelled in German), each selectable several at once. The
  fields themselves live in :mod:`custom_components.lerntausch.flow_filters`.

The functions take plain data (the option lists), not a ``HomeAssistant``: the
logic layer stays Home-Assistant-free and the flow decides what to pass.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import probatio
from homeassistant import data_entry_flow as flow
from homeassistant.helpers import selector

from .const import NOTIFY_SERVICE_KEY
from .flow_filters import child_filter_fields
from .flow_notify import notify_service_selector
from .flow_tasks import (
    ANSWERS_KEY,
    CORRECT_KEY,
    MATH_KEY,
    MC_KEY,
    OPERANDS_KEY,
    OPERATOR_KEY,
    OPTIONS_KEY,
    TARGET_KEY,
    VOCAB_KEY,
    WORD_KEY,
)
from .logic import (
    BIRTH_YEAR_KEY,
    EXPIRY_MINUTES_KEY,
    GRADE_KEY,
    HA_USER_ID_KEY,
    KIND_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    MAX_GRADE,
    MIN_BIRTH_YEAR,
    MIN_EXPIRY_MINUTES,
    MIN_GRADE,
    MIN_LOCKOUT_MINUTES,
    MIN_MAX_ATTEMPTS,
    PRIVILEGE_KEY,
    QUESTION_KEY,
    SCHOOL_TYPE_KEY,
    SCHOOL_TYPES,
    TASK_IDS_KEY,
    school_year_start,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "KIND_LABELS",
    "MAX_EXPIRY_MINUTES",
    "MAX_HISTORY_DAYS",
    "MAX_LOCKOUT_MINUTES",
    "MAX_MAX_ATTEMPTS",
    "birth_year_bounds",
    "child_schema",
    "number_selector",
    "rule_schema",
    "task_schema",
    "text_selector",
]

#: The upper bounds the numeric fields offer. The logic layer names only the
#: lower ones (a budget may not be negative), so the form needs a sane upper
#: one: more than 100 attempts is not a challenge any more, and a window
#: longer than a day is not a homework deadline. The bounds are a *form*
#: guard, not a cap on the stored value (**Q4**).
MAX_MAX_ATTEMPTS = 100
MAX_EXPIRY_MINUTES = 24 * 60
MAX_LOCKOUT_MINUTES = 24 * 60
MAX_HISTORY_DAYS = 3650


# The German labels of the three task kinds. The values stay the technical
# keys the logic layer knows ("math", "mc", "vocab"); only the label the user
# reads is translated.
KIND_LABELS: dict[str, str] = {
    MATH_KEY: "Mathematik",
    "mc": "Multiple Choice",
    "vocab": "Vokabeln",
}


def text_selector(multiline: bool = False) -> selector.TextSelector:
    """
    Return a text selector for a free-text field.

    A plain ``str`` validator is drawn as a string input by the frontend, but
    a **selector** is what the core flows use (``components/anglian_water/
    config_flow.py``:37) -- and what carries the field's type (single line,
    multiline) to the browser.
    """
    return selector.TextSelector(selector.TextSelectorConfig(multiline=multiline))


def number_selector(
    minimum: float,
    maximum: float,
    step: float = 1,
) -> selector.NumberSelector:
    """
    Return a number selector for a numeric field, with its bounds.

    Core draws a **slider** when it knows both bounds and a **box** otherwise
    (``helpers/selector.py``:1496-1506); the box is chosen explicitly, because
    a budget is a number a parent types, not one they drag. Both bounds are
    always given: without a ``max`` the frontend shows no limit at all, and
    without a ``min`` it accepts values the logic layer refuses afterwards.
    """
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def birth_year_bounds(today: date | None = None) -> tuple[int, int]:
    """
    Return the ``(oldest, youngest)`` birth year the child form offers.

    The oldest year is the one the logic layer accepts (``MIN_BIRTH_YEAR``).
    The youngest one is **dynamic**: a child enters school in the year they
    turn six, so the youngest child that can be in class 1 of the running
    school year was born in ``school_year - 6`` (``logic/school.py``). A
    fixed bound would offer years that lie in the future -- the stale
    ``MAX_BIRTH_YEAR = 2024`` of ``logic/validation.py`` did exactly that.
    """
    moment = today if today is not None else date.today()
    return MIN_BIRTH_YEAR, school_year_start(moment) - 6


def _options(
    values: Sequence[tuple[str, str]],
    current: str | None = None,
) -> list[selector.SelectOptionDict]:
    """
    Return the dropdown options for ``values``, keeping ``current`` selectable.

    A stored value that is not among the options (an account that was deleted,
    a task that was renamed) stays selectable, so re-saving the form does not
    silently drop it.
    """
    options: list[selector.SelectOptionDict] = [
        {"value": value, "label": label} for value, label in values
    ]
    if current and current not in {option["value"] for option in options}:
        options.append({"value": current, "label": current})
    return options


def child_schema(
    accounts: Sequence[tuple[str, str]] = (),
    current_account: str | None = None,
    notify_services: Sequence[tuple[str, str]] = (),
    current_notify: str | None = None,
    tasks: Sequence[tuple[str, str]] = (),
    current_allowed_ids: Sequence[str] = (),
    current_allowed_topics: Sequence[str] = (),
    current_blocked_ids: Sequence[str] = (),
    current_blocked_topics: Sequence[str] = (),
) -> probatio.Schema:
    """
    Return the form of one child: the **person's** data plus their task filters.

    Three inputs are the person (**Q13** of §6): the Home Assistant **account**
    (a dropdown of the accounts this Home Assistant knows, labelled with their
    names), the **birth year** (a number field with the bounds the school years
    allow -- the class follows from it, so it is not asked for) and the **school
    type** (a dropdown of Mittelschule, Realschule and Gymnasium). The name comes
    with the account and the child id is derived from it -- neither is typed.

    The fourth input is the **notify target** (AP35/F8): a dropdown of the
    notify services this Home Assistant has registered (``flow_notify.py``), not
    a typed name. It stays optional: a child without a target gets no note, and
    a shared service would show a sibling's note. ``current_account`` and
    ``current_notify`` are the stored values, which stay selectable -- re-saving
    a form must not drop them.

    **AP58** adds the four **task filters** -- two **whitelists** (task ids, tags)
    and two **blacklists** -- as a block of their own after the person's data,
    all four **multiple dropdowns** (**Q12**: the parent picks a task by its
    question and a tag by its German label). ``tasks`` are the entry's ``(task id,
    question)`` pairs and the four ``current_*`` lists the filters stored today,
    which stay selectable. The fields live in :mod:`.flow_filters`, in the order
    the selector applies them: whitelist first, blacklist removes afterwards.
    """
    oldest, youngest = birth_year_bounds()
    return probatio.Schema(
        {
            probatio.Required(HA_USER_ID_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_options(accounts, current_account),
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            # The birth year is **optional** in the schema on purpose: a
            # required field with an empty default blocks the submit in the
            # frontend (``checkAllRequiredFields``) without letting the user
            # fill it in. The flow asks for the number instead and reports a
            # form error when it is missing.
            probatio.Optional(BIRTH_YEAR_KEY): number_selector(oldest, youngest),
            probatio.Required(SCHOOL_TYPE_KEY, default="mittelschule"): (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            {"value": school_type.key, "label": school_type.label}
                            for school_type in SCHOOL_TYPES
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            ),
            probatio.Optional(NOTIFY_SERVICE_KEY, default=""): (
                notify_service_selector(notify_services, current_notify)
            ),
            # **AP58**: the task filters of the child, whitelist first.
            **child_filter_fields(
                tasks,
                None,
                current_allowed_ids,
                current_allowed_topics,
                current_blocked_ids,
                current_blocked_topics,
            ),
        }
    )


def task_schema() -> probatio.Schema:
    """
    Return the form of one task, with the kinds as a labelled dropdown.

    The **class** is an optional number field (1..12): a task that names it is
    only offered to the children of that class (AP33). A task without it stays
    grade-neutral and is offered to every child.

    The fields of the other kinds are **hidden** unless they belong to the
    chosen kind (AP46): a parent who picks "Mathematik" should not see
    "Antwortmöglichkeiten" or "Wort (Vokabel)". Core's
    ``homeassistant.data_entry_flow.Required``/``Optional`` carry the
    ``visible`` condition the frontend evaluates
    (``data_entry_flow.py``:64-99, ``helpers/field_visibility.py``).
    """
    return probatio.Schema(
        {
            flow.Required(KIND_KEY, default=MATH_KEY): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": kind, "label": label}
                        for kind, label in KIND_LABELS.items()
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            flow.Required(QUESTION_KEY, default=""): text_selector(),
            flow.Optional(GRADE_KEY, default=""): number_selector(
                MIN_GRADE, MAX_GRADE
            ),
            flow.Optional(
                TARGET_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": MATH_KEY},
            ): text_selector(),
            flow.Optional(
                OPERANDS_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": MATH_KEY},
            ): text_selector(),
            flow.Optional(
                OPERATOR_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": MATH_KEY},
            ): text_selector(),
            flow.Optional(
                OPTIONS_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": MC_KEY},
            ): text_selector(),
            flow.Optional(
                CORRECT_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": MC_KEY},
            ): text_selector(),
            flow.Optional(
                WORD_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": VOCAB_KEY},
            ): text_selector(),
            flow.Optional(
                ANSWERS_KEY,
                default="",
                visible={"field": "kind", "operator": "eq", "value": VOCAB_KEY},
            ): text_selector(),
        }
    )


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
        }
    )

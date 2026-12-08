"""
The dropdown schemas of the LernTausch config subentry flows (AP24).

**Q12** of ``docs/WORKINGPLAN.md`` §6: no reference to an existing object is
typed by hand any more -- every field that names one becomes a dropdown whose
options carry the **real** data, so the user picks "Anna" or "Ben" instead of
guessing an id.

Home Assistant renders a **selector** for that: the flow hands core a
``probatio.Schema`` whose values may be selector objects, and the frontend
draws the matching input (core's own flows do exactly this, e.g.
``components/anglian_water/config_flow.py``:37 puts a ``TextSelector`` into a
schema, ``components/lastfm/config_flow.py``:114 a ``SelectSelector`` whose
options carry the known accounts). The options have to be built **at runtime**,
because the accounts, the children, the tasks and the rules of an entry are
what the dropdown lists -- so the schemas here are functions, not constants.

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
  selectable several at once.

The functions take plain data (the option lists), not a ``HomeAssistant``, so
the logic layer stays Home-Assistant-free and the flow decides what to pass.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.helpers import selector

from .flow_tasks import (
    ANSWERS_KEY,
    CORRECT_KEY,
    MATH_KEY,
    OPERANDS_KEY,
    OPERATOR_KEY,
    OPTIONS_KEY,
    TARGET_KEY,
    WORD_KEY,
)
from .logic import (
    BIRTH_YEAR_KEY,
    EXPIRY_MINUTES_KEY,
    HA_USER_ID_KEY,
    KIND_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    PRIVILEGE_KEY,
    QUESTION_KEY,
    SCHOOL_TYPE_KEY,
    SCHOOL_TYPES,
    TASK_IDS_KEY,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "KIND_LABELS",
    "account_options",
    "child_schema",
    "rule_schema",
    "task_schema",
]


async def account_options(hass: Any) -> list[tuple[str, str]]:
    """
    Return the ``(user id, account name)`` pairs of the Home Assistant accounts.

    Core's public accessor (``auth/__init__.py``:238) lists the accounts; the
    dropdown shows their names, so the user picks "Ben" instead of copying an
    id. An account without a name is labelled with its id, so the list never
    has an empty entry.
    """
    users = await hass.auth.async_get_users()
    return [(user.id, user.name or user.id) for user in users]

# The German labels of the three task kinds. The values stay the technical
# keys the logic layer knows ("math", "mc", "vocab"); only the label the user
# reads is translated.
KIND_LABELS: dict[str, str] = {
    MATH_KEY: "Mathematik",
    "mc": "Multiple Choice",
    "vocab": "Vokabeln",
}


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
) -> probatio.Schema:
    """
    Return the form of one child: the **person's** data only (**Q13**).

    Three inputs: the Home Assistant **account** (a dropdown of the accounts
    this Home Assistant knows, labelled with their names), the **birth year**
    (the class follows from it, so it is not asked for) and the **school type**
    (a dropdown of Mittelschule, Realschule and Gymnasium). The name comes with
    the account, the child id is derived from it -- so neither is typed.

    ``current_account`` is the account the child is linked to today; it stays
    selectable even when it is not on the list any more.
    """
    return probatio.Schema(
        {
            probatio.Required(HA_USER_ID_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_options(accounts, current_account),
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            probatio.Required(BIRTH_YEAR_KEY, default=""): probatio.Any(
                "", probatio.Coerce(int)
            ),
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
        }
    )


def task_schema() -> probatio.Schema:
    """Return the form of one task, with the kinds as a labelled dropdown."""
    return probatio.Schema(
        {
            probatio.Required(KIND_KEY, default=MATH_KEY): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": kind, "label": label}
                        for kind, label in KIND_LABELS.items()
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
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
            probatio.Required(TASK_IDS_KEY, default=""): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": task_id, "label": label} for task_id, label in tasks
                    ],
                    custom_value=True,
                    multiple=True,
                    mode=selector.SelectSelectorMode.DROPDOWN_MULTIPLE,
                )
            ),
            probatio.Optional(MAX_ATTEMPTS_KEY, default=""): probatio.Any(
                "", probatio.Coerce(int)
            ),
            probatio.Optional(EXPIRY_MINUTES_KEY, default=""): probatio.Any(
                "", probatio.Coerce(int)
            ),
            probatio.Optional(LOCKOUT_MINUTES_KEY, default=""): probatio.Any(
                "", probatio.Coerce(int)
            ),
        }
    )

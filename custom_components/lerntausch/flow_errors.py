"""
Stable error keys for the LernTausch config forms (AP43).

Until AP43 the forms showed the **raw text of a Python exception** ("child: an
account is required -- the name comes with it", "school: a child born in 2019
would be in class 7, which is above the highest class (12)"). Those are English
internals without an action for the user, and they leak the internals of the
model into the UI.

Every rejection now carries a **stable key** (``account_required``), which the
browser resolves through the translations:

* ``config_subentries.child.error.<key>`` -- the child flow,
* ``config_subentries.task.error.<key>`` -- the task flow,
* ``config_subentries.rule.error.<key>`` -- the rule flow.

The detailed message stays where it belongs: in the log, next to the key that
was shown (:func:`form_errors` logs it).

Where the key comes from
------------------------

The **flow layer** knows the exact reason for its own rejections and raises a
:class:`FormError` with the key it means. Everything else is a ``ValueError`` of
the logic layer, whose message starts with the **label** of the value it
rejects (``"<label>: <reason>"``): the label names the field and is stable,
while the reason behind it is prose that may change. The tables below map those
labels to keys; a label nobody anticipated falls back to the generic key of the
scope, so a new rejection never leaks an internal message into the UI.
"""

from __future__ import annotations

import logging
from typing import Final

from .logic import CHILD_SUBENTRY_TYPE, RULE_SUBENTRY_TYPE, TASK_SUBENTRY_TYPE

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "CHILD_SCOPE",
    "RULE_SCOPE",
    "TASK_SCOPE",
    "FormError",
    "error_key",
    "form_errors",
]

#: The scopes of the forms; each one has its own set of keys.
CHILD_SCOPE: Final = CHILD_SUBENTRY_TYPE
TASK_SCOPE: Final = TASK_SUBENTRY_TYPE
RULE_SCOPE: Final = RULE_SUBENTRY_TYPE

#: The label of the rejected value -> the stable key. The empty label is the
#: fallback of the scope: it is shown when no label is known.
_KEYS: Final[dict[str, dict[str, str]]] = {
    CHILD_SCOPE: {
        "birth_year": "birth_year_invalid",
        "school_type": "school_type_invalid",
        "school": "class_out_of_range",
        "name": "name_invalid",
        "child_id": "name_invalid",
        "ha_user_id": "invalid_child",
        "child subentry": "invalid_child",
        "": "invalid_child",
    },
    TASK_SCOPE: {
        "kind": "unknown_kind",
        "target": "invalid_answer",
        "operands": "invalid_operands",
        "grade": "invalid_grade",
        "payload[question]": "question_required",
        "task.payload['question']": "question_required",
        "task.payload['options']": "options_required",
        "task.payload['correct']": "correct_invalid",
        "task.payload['word']": "word_required",
        "task.payload['answers']": "answers_required",
        "task subentry": "invalid_task",
        "task.task_id": "invalid_task",
        "": "invalid_task",
    },
    RULE_SCOPE: {
        "privilege": "privilege_required",
        "task_ids": "task_ids_required",
        "max_attempts": "invalid_budget",
        "expiry_minutes": "invalid_budget",
        "lockout_minutes": "invalid_budget",
        "rule subentry": "invalid_rule",
        "rule": "invalid_rule",
        "": "invalid_rule",
    },
}


class FormError(ValueError):
    """
    A form rejection with a stable translation key.

    The key is what the user sees (the translations resolve it); the detail is
    what the log gets. It is a ``ValueError`` because it replaces the
    ``ValueError`` of the logic layer at the same places.
    """

    def __init__(self, key: str, detail: str = "") -> None:
        """Bind the stable key and the detailed message of the rejection."""
        super().__init__(detail or key)
        self.key = key
        self.detail = detail


def _label_of(exc: Exception) -> str:
    """
    Return the label the message of a rejection starts with.

    ``"birth_year: birth year must be between 1900 and 2026"`` becomes
    ``"birth_year"``; a message without a label yields the empty string.
    """
    label, separator, _ = str(exc).partition(":")
    return label if separator else ""


def _without_index(label: str) -> str:
    """Return the label without a trailing index (``"task_ids[0]"``)."""
    head, separator, tail = label.rpartition("[")
    if separator and tail.endswith("]") and tail[:-1].isdigit():
        return head
    return label


def error_key(scope: str, exc: Exception) -> str:
    """
    Return the stable key of a rejected form.

    A :class:`FormError` knows its key; every other rejection is classified by
    the label of the logic layer's message -- first the whole label, then the
    part behind its last dot (``"child.birth_year"`` -> ``"birth_year"``).
    """
    if isinstance(exc, FormError):
        return exc.key
    table = _KEYS.get(scope, {})
    label = _without_index(_label_of(exc))
    if label in table:
        return table[label]
    _, separator, tail = label.rpartition(".")
    if separator and tail in table:
        return table[tail]
    return table.get("", "invalid_input")


def form_errors(scope: str, exc: Exception) -> dict[str, str]:
    """
    Return the error mapping of a rejected form.

    The error is reported on ``base``: the frontend renders it in an alert above
    the form, while an error keyed by a field is only rendered when that field
    is part of the schema -- and the schema changes with every release, so a
    field keyed error can silently disappear. The detailed message goes to the
    log, where it still explains the rejection.
    """
    key = error_key(scope, exc)
    _LOGGER.warning(
        "LernTausch: the %s form was rejected (%s): %s",
        scope,
        key,
        exc,
    )
    return {"base": key}

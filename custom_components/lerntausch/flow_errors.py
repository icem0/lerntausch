"""
Stable error keys for the LernTausch config forms (AP43).

Until AP43 the forms showed the **raw text of a Python exception** ("child: an
account is required -- the name comes with it", "school: a child born in 2019
would be in class 7, which is above the highest class (12)"). Those are English
internals without an action for the user, and they leak the internals of the
model into the UI.

Every rejection now carries a **stable key** (``account_required``), which the
browser resolves through the translations. The scope of the rejection decides
the namespace the key is looked up in:

============================  ==========================================
scope                         translation namespace
============================  ==========================================
``config``                    ``config.error.<key>``
``child``                     ``config_subentries.child.error.<key>``
``parent``                    ``config_subentries.parent.error.<key>``
``task``                      ``config_subentries.task.error.<key>``
``rule``                      ``config_subentries.rule.error.<key>``
``reward``                    ``config_subentries.reward.error.<key>``
``choreops_link``             ``config_subentries.choreops_link.error.<key>``
``options``                   ``options.error.<key>``
============================  ==========================================

Every error is reported on **``base``**: the frontend renders it in an alert
above the form, while an error keyed by a field is only rendered when that
field is part of the schema -- and the schema changes with every release, so a
field keyed error can silently disappear (the fields ``task_id`` and ``rule_id``
are gone since Q13, and an error on them was never shown).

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

from .logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
)
from .logic.notifications import (
    QUIET_CHILD_KEY,
    QUIET_PARENT_KEY,
    matrix_keys,
)

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "CHILD_SCOPE",
    "CHOREOPS_REWARD_SCOPE",
    "CHOREOPS_SCOPE",
    "CONFIG_SCOPE",
    "OPTIONS_SCOPE",
    "PARENT_SCOPE",
    "REWARD_SCOPE",
    "RULE_SCOPE",
    "TASK_SCOPE",
    "FormError",
    "error_key",
    "form_errors",
]

#: The scopes of the forms; each one has its own set of keys and its own
#: translation namespace (see the module docstring).
CONFIG_SCOPE: Final = "config"
CHILD_SCOPE: Final = CHILD_SUBENTRY_TYPE
PARENT_SCOPE: Final = PARENT_SUBENTRY_TYPE
TASK_SCOPE: Final = TASK_SUBENTRY_TYPE
RULE_SCOPE: Final = RULE_SUBENTRY_TYPE
REWARD_SCOPE: Final = REWARD_SUBENTRY_TYPE
#: **AP75**: the scope of the ChoreOps mapping form. Its namespace is
#: ``config_subentries.choreops_link.error.<key>``, like every other
#: subentry type.
CHOREOPS_SCOPE: Final = CHOREOPS_SUBENTRY_TYPE
#: **AP79**: the scope of the ChoreOps-reward form. Its namespace is
#: ``config_subentries.choreops_reward.error.<key>``, like every other subentry.
CHOREOPS_REWARD_SCOPE: Final = CHOREOPS_REWARD_SUBENTRY_TYPE
OPTIONS_SCOPE: Final = "options"

#: The label of the rejected value -> the stable key. The empty label is the
#: fallback of the scope: it is shown when no label is known.
_KEYS: Final[dict[str, dict[str, str]]] = {
    CONFIG_SCOPE: {
        "": "invalid_config",
    },
    CHILD_SCOPE: {
        "": "invalid_child",
        "birth_year": "invalid_birth_year",
        "child subentry": "invalid_child",
        "child subentry unique_id": "invalid_child",
        "ha_user_id": "invalid_account",
        "name": "invalid_name",
        "notify_service": "invalid_notify_target",
        "school": "class_out_of_range",
        "school_type": "invalid_school_type",
        # **AP58** (**Q17**): the four filter lists share two messages -- a task
        # id that is no longer offered, and a tag the catalog does not use.
        "allowed_task_ids": "invalid_task_filter",
        "blocked_task_ids": "invalid_task_filter",
        "allowed_topics": "invalid_topic_filter",
        "blocked_topics": "invalid_topic_filter",
    },
    PARENT_SCOPE: {
        "": "invalid_parent",
        "ha_user_id": "invalid_account",
        "notify_enabled": "invalid_switch",
        "notify_service": "invalid_notify_target",
        "own_view": "invalid_switch",
        "parent subentry": "invalid_parent",
        "parent subentry unique_id": "invalid_parent",
    },
    TASK_SCOPE: {
        "": "invalid_task",
        "grade": "invalid_grade",
        "kind": "unknown_kind",
        "operands": "invalid_operands",
        "payload[question]": "question_required",
        "target": "invalid_target",
        "task subentry": "invalid_task",
        "task subentry unique_id": "invalid_task",
        "task.payload['answers']": "answers_required",
        "task.payload['correct']": "invalid_correct",
        "task.payload['grade']": "invalid_grade",
        "task.payload['options']": "options_required",
        "task.payload['question']": "question_required",
        "task.payload['word']": "word_required",
    },
    RULE_SCOPE: {
        "": "invalid_rule",
        "expiry_minutes": "invalid_budget",
        "lockout_minutes": "invalid_budget",
        "max_attempts": "invalid_budget",
        "privilege": "privilege_required",
        # **AP59**: a switch that is not a boolean is a bad rule, not a budget.
        "require_approval": "invalid_rule",
        "rule subentry": "invalid_rule",
        "rule subentry unique_id": "invalid_rule",
        "task_ids": "task_ids_required",
        "task_ids[0]": "invalid_task_id",
    },
    REWARD_SCOPE: {
        "": "invalid_reward",
        "action": "invalid_action",
        "entity_id": "invalid_entity",
        "privilege": "privilege_required",
        "revert_action": "invalid_action",
        "reward subentry": "invalid_reward",
        "reward subentry unique_id": "invalid_reward",
        "value": "invalid_value",
    },
    CHOREOPS_SCOPE: {
        "": "invalid_choreops_link",
        "approver_name": "unknown_choreops_approver",
        "child_id": "unknown_child",
        "choreops_entry_id": "unknown_choreops_entry",
        "choreops_link subentry": "invalid_choreops_link",
        "choreops_link subentry unique_id": "invalid_choreops_link",
        "cost_override": "invalid_cost_override",
        "privilege": "privilege_required",
        "reward_name": "unknown_choreops_reward",
        "user_name": "unknown_choreops_user",
    },
    CHOREOPS_REWARD_SCOPE: {
        "": "invalid_choreops_reward",
        "choreops_entry_id": "unknown_choreops_entry",
        "choreops_reward subentry": "invalid_choreops_reward",
        "choreops_reward subentry unique_id": "invalid_choreops_reward",
        "cost_override": "invalid_cost_override",
        "privilege": "privilege_required",
        "reward_name": "unknown_choreops_reward",
    },
    OPTIONS_SCOPE: {
        "": "invalid_options",
        "approvers": "child_is_approver",
        # **Q15**'s matrix is a page of switches, so the label of a rejection is
        # the key of one switch (``notify_offer_child``) and all twelve share one
        # translation key; the two Ruhefenster share another.
        **dict.fromkeys(matrix_keys(), "invalid_notify_switch"),
        QUIET_CHILD_KEY: "invalid_quiet_hours",
        QUIET_PARENT_KEY: "invalid_quiet_hours",
        "challenge_expiry_minutes": "invalid_budget",
        "color_palette": "invalid_palette",
        "color_palette[0]": "invalid_palette",
        "history_max_days": "invalid_history_days",
        "lockout_minutes": "invalid_budget",
        "max_attempts": "invalid_budget",
        "options": "invalid_options",
    },
}

#: The key of a scope that is shown when the label of the rejection is unknown.
_FALLBACK: Final[dict[str, str]] = {
    CONFIG_SCOPE: "invalid_config",
    CHILD_SCOPE: "invalid_child",
    PARENT_SCOPE: "invalid_parent",
    TASK_SCOPE: "invalid_task",
    RULE_SCOPE: "invalid_rule",
    REWARD_SCOPE: "invalid_reward",
    CHOREOPS_SCOPE: "invalid_choreops_link",
    CHOREOPS_REWARD_SCOPE: "invalid_choreops_reward",
    OPTIONS_SCOPE: "invalid_options",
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
    """Return the label without a trailing index (``"color_palette[0]"``)."""
    head, separator, tail = label.rpartition("[")
    if separator and tail.endswith("]") and tail[:-1].isdigit():
        return head
    return label


def error_key(scope: str, exc: Exception) -> str:
    """
    Return the stable key of a rejected form.

    A :class:`FormError` knows its key; every other rejection is classified by
    the label of the logic layer's message -- first the whole label, then the
    label without its index (``"color_palette[0]"`` -> ``"color_palette"``).
    """
    if isinstance(exc, FormError):
        return exc.key
    table = _KEYS.get(scope, {})
    label = _label_of(exc)
    if label in table:
        return table[label]
    base = _without_index(label)
    if base in table:
        return table[base]
    return _FALLBACK.get(scope, "invalid_input")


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

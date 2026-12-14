"""
The call-data contract of the LernTausch services (AP10, menu AP16, AP31).

Every service is declared twice: as a **handler** in
:mod:`custom_components.lerntausch.services` and as a **menu** in
``services.yaml`` (the actions UI: which fields one may fill in, which selector
offers them, collapsible sections and a ``target:`` with entity filters). The
names and descriptions of that menu live in ``translations/*.json``, its icons in
``icons.json``.

:data:`ACTION_FIELDS` is the one map both halves are checked against -- a test
parses ``services.yaml`` and asserts its field names are exactly these (see
``tests/ha/test_services_yaml.py``) -- so the YAML menu and the validators here
cannot drift apart. :data:`TARGET_KEYS` are the keys core merges into the call
data of a service that declares ``target:``, which the validators tolerate and
ignore.

The validators are *plain callable validators*: the environment ships neither
Home Assistant nor ``volupta``, so the ``schema=...`` argument of a
registration is a function that takes the raw call-data mapping, raises a
precise message on bad input and returns a normalised mapping the handler then
consumes. A user-facing rejection is a
:exc:`homeassistant.exceptions.ServiceValidationError`, the type the actions UI
shows; the pure ``logic`` validators underneath still raise ``ValueError`` and
are converted here.

Since AP31 the ``now`` of a call is **not** defaulted here: the schema reports
``None`` when the field is absent, and the handler decides which clock the call
runs with (a call from a user context never carries its own ``now`` -- see
:mod:`custom_components.lerntausch.services_rights`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .const import (
    SERVICE_APPROVE_ANSWER,
    SERVICE_DENY_ANSWER,
    SERVICE_EXPORT_CONFIG,
    SERVICE_EXPORT_TASKS,
    SERVICE_IMPORT_CATALOG_TASKS,
    SERVICE_IMPORT_CONFIG,
    SERVICE_IMPORT_TASKS,
    SERVICE_LINK_CHILD,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_REPAIR_STATE,
    SERVICE_REQUEST_REWARD,
    SERVICE_RESET_LOCKOUT,
    SERVICE_SET_CHILD_GRADE,
    SERVICE_SUBMIT_ANSWER,
)
from .logic import validate_grade, validate_text

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "ACTION_FIELDS",
    "TARGET_KEYS",
    "copy_target",
    "grade_value",
    "now_value",
    "optional_int",
    "require_field",
    "schema_link_child",
    "schema_offer_challenge",
    "schema_repair_state",
    "schema_request_reward",
    "schema_reset_lockout",
    "schema_set_child_grade",
    "schema_submit_answer",
    "schema_approve_answer",
    "schema_deny_answer",
    "schema_import_catalog_tasks",
    "limit_value",
    "text_value",
]

# Since AP16 the same surface is declared a second time, for the *actions UI*, in
# ``services.yaml`` -- which fields one may fill in and which selector offers them.
# This map is the one place both sides are checked against: a test parses
# ``services.yaml`` and asserts its field names are exactly these (see
# ``tests/ha/test_services_yaml.py``), so the YAML menu and the validators below
# cannot drift apart.
ACTION_FIELDS: dict[str, tuple[str, ...]] = {
    SERVICE_OFFER_CHALLENGE: ("child_id", "config_entry_id", "now", "seed"),
    SERVICE_SUBMIT_ANSWER: (
        "answer",
        "challenge_id",
        "config_entry_id",
        "now",
    ),
    SERVICE_SET_CHILD_GRADE: ("child_id", "config_entry_id", "grade"),
    SERVICE_RESET_LOCKOUT: ("child_id", "config_entry_id"),
    SERVICE_REPAIR_STATE: ("config_entry_id",),
    SERVICE_LINK_CHILD: ("child_id", "ha_user_id", "config_entry_id"),
    # **AP57**: the filters are *categories*, never a task id -- the parent picks
    # a Fach, a tag, a class or a Schulart in a dropdown, so the menu's options
    # and the catalog of ``logic/catalog.py`` have to agree (a test pins both).
    SERVICE_IMPORT_CATALOG_TASKS: (
        "config_entry_id",
        "grade",
        "limit",
        "school_type",
        "subject",
        "topic",
    ),
    # **AP59** (**Q18**): the parent decides about one recorded answer, addressed
    # by the challenge id their card shows -- no clock is involved, so neither
    # action offers ``now``.
    SERVICE_APPROVE_ANSWER: ("challenge_id", "config_entry_id"),
    SERVICE_DENY_ANSWER: ("challenge_id", "config_entry_id"),
    # **AP61** (**Q20**): the request names the child, the privilege and -- as
    # the only free text of the contract -- the reason. The *source* is no
    # field: it is a fixed selection the handler decides (**Q12**), and the
    # task follows from the privilege.
    SERVICE_REQUEST_REWARD: ("child_id", "config_entry_id", "privilege", "reason"),
    # **AP22**: the export names the form of the document it returns, the
    # import names the document itself and the form it is written in. The
    # document is free text on purpose -- it is the document, not a reference
    # to an object of the entry (**Q12**).
    SERVICE_EXPORT_CONFIG: ("config_entry_id", "format"),
    SERVICE_IMPORT_CONFIG: ("config_entry_id", "document", "format"),
    # **AP81**: tasks only; ``dry_run`` checks a document without writing.
    SERVICE_EXPORT_TASKS: ("config_entry_id", "deck", "format"),
    SERVICE_IMPORT_TASKS: ("config_entry_id", "document", "dry_run", "format"),
}

# The keys core merges into the call data of a service that declares ``target:`` in
# ``services.yaml``: :meth:`ServiceRegistry.async_call` does ``service_data.update(target)``
# (core ``core.py``) and that mapping is validated by ``cv._TARGET_SERVICE_FIELDS_TEMPLATED``,
# i.e. it holds the keys of :class:`homeassistant.const.TargetKey` (``entity_id``,
# ``device_id``, ``area_id``, ``floor_id``, ``label_id``) and ``exclude`` next to the
# fields the user filled in -- and :data:`homeassistant.const.ATTR_CONFIG_ENTRY_ID`,
# the value of the ``config_entry`` selector, which is what selects an entry here.
# (Note the asymmetry: a *device filter* is rejected inside ``target:`` by hassfest,
# yet a ``device_id`` can still arrive as a call-data key.) LernTausch addresses an
# entry by ``config_entry_id`` alone, so these keys are tolerated and ignored:
# resolving an ``entity_id`` back to an entry needs the per-child entities of AP17
# and :func:`homeassistant.helpers.service.async_get_config_entry`.
TARGET_KEYS: frozenset[str] = frozenset(
    {"entity_id", "device_id", "area_id", "floor_id", "label_id", "exclude"}
)


# --- schema helpers (plain callable validators) ------------------------------


def text_value(value: object, label: str) -> str:
    """Validate non-blank text and surface a rejection as a service error."""
    try:
        return validate_text(value, label)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err


def grade_value(value: object, label: str) -> int:
    """Validate a grade and surface a rejection as a service error."""
    try:
        return validate_grade(value, label)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err


def limit_value(value: object, label: str) -> int:
    """Validate a task limit: a positive integer, or a service error."""
    number = optional_int(value, label)
    if number is None or number < 1:
        msg = f"{label}: the limit must be at least 1, got {number}"
        raise ServiceValidationError(msg)
    return number


def now_value(value: object) -> str | None:
    """
    Return the validated ISO-8601 ``now`` of a call, or ``None`` when absent.

    The field is **not** defaulted here: which clock a call runs with is a
    rights question, not a validation question (AP31) -- a call from a user
    context never keeps its own ``now``, and the handler fills in the
    coordinator's clock instead.
    """
    if value is None:
        return None
    return text_value(value, "now")


def optional_int(value: object, label: str) -> int | None:
    """Return ``value`` as an ``int`` when present, else ``None``."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{label}: expected an integer, got {type(value).__name__}"
        raise ServiceValidationError(msg)
    return value


def copy_target(out: dict[str, object], call_data: Mapping[str, object]) -> None:
    """
    Copy an optional, non-blank ``config_entry_id`` targeting field.

    Since AP16 the same services are declared in ``services.yaml`` with a ``target:``,
    so core may merge its resolved target (the keys of :data:`TARGET_KEYS`) into the
    call data on top of what the user filled in. Only ``config_entry_id`` selects an
    entry here; the entity-side keys are ignored, and a test covers that they neither
    break a schema nor change what an entry gets (``tests/ha/test_services_yaml.py``).
    """
    entry_id = call_data.get("config_entry_id")
    if isinstance(entry_id, str) and entry_id.strip():
        out["config_entry_id"] = entry_id.strip()


def require_field(call_data: Mapping[str, object], label: str) -> object:
    """Return the value for ``label`` or raise when the key is absent."""
    if label not in call_data:
        msg = f"{label}: this field is required"
        raise ServiceValidationError(msg)
    return call_data[label]


# --- the schemas -------------------------------------------------------------


def schema_offer_challenge(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate an ``offer_challenge`` call: ``child_id`` (+ optional now/seed)."""
    out: dict[str, object] = {
        "child_id": text_value(require_field(call_data, "child_id"), "child_id"),
        "now": now_value(call_data.get("now")),
        "seed": optional_int(call_data.get("seed"), "seed"),
    }
    copy_target(out, call_data)
    return out


def schema_submit_answer(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``submit_answer`` call: ``challenge_id`` plus an ``answer``."""
    out: dict[str, object] = {
        "challenge_id": text_value(require_field(call_data, "challenge_id"), "challenge_id"),
        "answer": require_field(call_data, "answer"),
        "now": now_value(call_data.get("now")),
    }
    copy_target(out, call_data)
    return out


def schema_set_child_grade(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``set_child_grade`` call: ``child_id`` plus a graded ``grade``."""
    out: dict[str, object] = {
        "child_id": text_value(require_field(call_data, "child_id"), "child_id"),
        "grade": grade_value(require_field(call_data, "grade"), "grade"),
    }
    copy_target(out, call_data)
    return out


def schema_reset_lockout(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``reset_lockout`` call: ``child_id`` to clear the penalty for."""
    out: dict[str, object] = {
        "child_id": text_value(require_field(call_data, "child_id"), "child_id"),
    }
    copy_target(out, call_data)
    return out


def schema_repair_state(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``repair_state`` call: only an optional ``config_entry_id``."""
    out: dict[str, object] = {}
    copy_target(out, call_data)
    return out


def schema_link_child(call_data: Mapping[str, object]) -> dict[str, object]:
    """
    Validate a ``link_child`` call: ``child_id`` plus a ``ha_user_id`` to bind.

    ``child_id`` may arrive as the child's status **entity id** -- the action
    menu offers the children as an entity dropdown, so the user picks "Anna"
    instead of typing her id -- or as the plain ``child_id`` an automation
    passes. :func:`custom_components.lerntausch.services_target.resolve_child_id` turns
    the entity id into the child id; this validator only rejects an unusable
    value. ``ha_user_id`` may arrive as a plain string or as a
    ``{"user_id": "..."}`` mapping.
    """
    out: dict[str, object] = {
        "child_id": text_value(require_field(call_data, "child_id"), "child_id"),
    }
    ha_user_id = require_field(call_data, "ha_user_id")
    if isinstance(ha_user_id, dict):
        ha_user_id = ha_user_id.get("user_id")
    out["ha_user_id"] = text_value(ha_user_id, "ha_user_id")
    copy_target(out, call_data)
    return out


def schema_import_catalog_tasks(call_data: Mapping[str, object]) -> dict[str, object]:
    """
    Validate an ``import_catalog_tasks`` call: category filters, none required.

    Every filter is optional -- an import without one is the whole catalog -- and
    each one is a *category* of :func:`custom_components.lerntausch.logic.catalog_for`:
    a Fach, a tag, a class or a Schulart. A task id is no field here on purpose
    (**Q12** of §13.4: no free text for references), so a call cannot smuggle in
    a task the catalog does not have; :func:`catalog_for` refuses an unknown Fach,
    tag or Schulart, and the handler turns that into a :exc:`ServiceValidationError`.
    """
    out: dict[str, object] = {}
    grade = call_data.get("grade")
    if grade is not None:
        out["grade"] = grade_value(grade, "grade")
    limit = call_data.get("limit")
    if limit is not None:
        out["limit"] = limit_value(limit, "limit")
    school_type = call_data.get("school_type")
    if school_type is not None:
        out["school_type"] = text_value(school_type, "school_type")
    subject = call_data.get("subject")
    if subject is not None:
        out["subject"] = text_value(subject, "subject")
    topic = call_data.get("topic")
    if topic is not None:
        out["topic"] = text_value(topic, "topic")
    copy_target(out, call_data)
    return out


def _decision_call(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate one ``approve``/``deny`` call: the challenge it decides about."""
    out: dict[str, object] = {
        "challenge_id": text_value(require_field(call_data, "challenge_id"), "challenge_id"),
    }
    copy_target(out, call_data)
    return out


def schema_approve_answer(call_data: Mapping[str, object]) -> dict[str, object]:
    """
    Validate an ``approve_answer`` call (**AP59**): the challenge to grant.

    The id comes from the parent's card (or an automation) -- it is no
    configuration value, so **Q12**'s "nothing typed" is untouched; what a
    parent *configures* is still a dropdown.
    """
    return _decision_call(call_data)


def schema_deny_answer(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``deny_answer`` call (**AP59**): the challenge to refuse."""
    return _decision_call(call_data)


def schema_request_reward(call_data: Mapping[str, object]) -> dict[str, object]:
    """
    Validate a ``request_reward`` call (**AP61**): child, privilege, reason.

    The child is the child's own **entity** -- the action menu offers the
    status sensors of the entry, so the user picks "Anna" instead of typing
    her id; an automation may pass the plain ``child_id`` as well, and
    :func:`custom_components.lerntausch.services_target.resolve_child_id` reads
    both. The privilege is checked against the entry's own rules by the
    handler, because a static menu cannot know which rules an entry has.

    The reason is the only free text of the contract (**Q12**): it is the
    parent's own words and it is optional -- a request without one is a
    request, and the event then carries no reason at all.
    """
    out: dict[str, object] = {
        "child_id": text_value(require_field(call_data, "child_id"), "child_id"),
        "privilege": text_value(require_field(call_data, "privilege"), "privilege"),
    }
    reason = call_data.get("reason")
    if reason is not None:
        out["reason"] = text_value(reason, "reason")
    copy_target(out, call_data)
    return out

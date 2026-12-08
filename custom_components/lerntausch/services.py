"""
Home Assistant *services* surface for LernTausch (AP10, 2026.x glue AP12).

LernTausch reuses the ChoreOps service pattern documented in
``docs/choreops_api.md`` (section 4: ``hass.services.async_register(DOMAIN, name, handler, ...)``)
but exposes only the surface the ``coordinator`` public API can drive: offering
a challenge, grading an answer, changing a child's grade, clearing a lockout and
running the invariant repair. Handlers resolve the coordinator for a call from
``hass.data[DOMAIN]`` -- either an explicit ``config_entry_id`` target or, when a
single entry is set up, the implicit singleton.

The environment ships neither Home Assistant nor ``volupta``, so the
``schema=...`` arguments are *plain callable validators*: each takes the raw
call-data mapping, raises a precise message on bad input and returns a
normalised mapping the handler then consumes (see the fake-hass conftest).
Since AP12 the user-facing errors -- bad call data, an unresolvable entry or an
unknown ``child_id`` a handler looks up -- are raised as :exc:`ServiceValidationError`
from ``homeassistant.exceptions``, the type the actions UI shows a user can act
on. The pure ``logic`` validators underneath still raise ``ValueError`` and are
converted by the wrappers; a workflow rejection (an offer for an unknown child,
an offer that produced no new challenge) keeps that ``ValueError``, so the layer
boundary stays visible.

Since AP16 the same surface is declared a second time, declaratively, in
``services.yaml`` (the actions UI: which fields one may fill in, which selector
offers them, collapsible sections and a ``target:`` with entity filters), and the
names/descriptions of that menu live in ``translations/*.json`` while its icons
live in ``icons.json``. :data:`ACTION_FIELDS` is the one map both halves are
checked against, so the YAML menu and the validators here cannot drift apart.

Handlers are ``async`` functions of ``(hass, call_data)`` bound to a specific
``hass`` with :func:`functools.partial` at registration time, mirroring how a
component closes over ``hass`` for its per-entry services. ``register_services``
performs the registrations; :func:`async_setup_services` is the core hook that
wraps it and is called from the integration's :func:`async_setup` (AP12), not
from ``async_setup_entry``.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from functools import partial
from typing import TYPE_CHECKING, cast

from homeassistant.exceptions import ServiceValidationError

from .choreops_adapter import repair_state
from .const import (
    DOMAIN,
    SERVICE_LINK_CHILD,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_REPAIR_STATE,
    SERVICE_RESET_LOCKOUT,
    SERVICE_SET_CHILD_GRADE,
    SERVICE_SUBMIT_ANSWER,
)
from .coordinator import LernTauschCoordinator
from .entities_lookup import child_id_of_entity, user_id_is_known
from .logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    Child,
    Workflow,
    validate_grade,
    validate_text,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from typing import Any

    from homeassistant import HomeAssistant

__all__ = [
    "ACTION_FIELDS",
    "SERVICE_LINK_CHILD",
    "SERVICE_NAMES",
    "TARGET_KEYS",
    "async_setup_services",
    "register_services",
    "schema_link_child",
    "schema_offer_challenge",
    "schema_repair_state",
    "schema_reset_lockout",
    "schema_set_child_grade",
    "schema_submit_answer",
    "svc_link_child",
    "svc_offer_challenge",
    "svc_repair_state",
    "svc_reset_lockout",
    "svc_set_child_grade",
    "svc_submit_answer",
]

# The service names are the constants of :mod:`custom_components.lerntausch.const`;
# this tuple is the order AP12 registered them in, which the tests of the
# ``services.yaml`` menu read back (:data:`custom_components.lerntausch.services.SERVICE_NAMES`).
SERVICE_NAMES = (
    SERVICE_OFFER_CHALLENGE,
    SERVICE_SUBMIT_ANSWER,
    SERVICE_SET_CHILD_GRADE,
    SERVICE_RESET_LOCKOUT,
    SERVICE_REPAIR_STATE,
    SERVICE_LINK_CHILD,
)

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


def _text(value: object, label: str) -> str:
    """Validate non-blank text and surface a rejection as a service error."""
    try:
        return validate_text(value, label)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err


def _grade(value: object, label: str) -> int:
    """Validate a grade and surface a rejection as a service error."""
    try:
        return validate_grade(value, label)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err


def _now_or_default(value: object) -> str:
    """Return a validated ISO-8601 ``now`` or fall back to the wall clock."""
    if value is None:
        return datetime.now().isoformat(timespec="seconds")
    return _text(value, "now")


def _optional_int(value: object, label: str) -> int | None:
    """Return ``value`` as an ``int`` when present, else ``None``."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{label}: expected an integer, got {type(value).__name__}"
        raise ServiceValidationError(msg)
    return value


def _copy_target(out: dict[str, object], call_data: Mapping[str, object]) -> None:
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


def _require(call_data: Mapping[str, object], label: str) -> object:
    """Return the value for ``label`` or raise when the key is absent."""
    if label not in call_data:
        msg = f"{label}: this field is required"
        raise ServiceValidationError(msg)
    return call_data[label]


def schema_offer_challenge(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate an ``offer_challenge`` call: ``child_id`` (+ optional now/seed)."""
    out: dict[str, object] = {
        "child_id": _text(_require(call_data, "child_id"), "child_id"),
        "now": _now_or_default(call_data.get("now")),
        "seed": _optional_int(call_data.get("seed"), "seed"),
    }
    _copy_target(out, call_data)
    return out


def schema_submit_answer(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``submit_answer`` call: ``challenge_id`` plus an ``answer``."""
    out: dict[str, object] = {
        "challenge_id": _text(_require(call_data, "challenge_id"), "challenge_id"),
        "answer": _require(call_data, "answer"),
        "now": _now_or_default(call_data.get("now")),
    }
    _copy_target(out, call_data)
    return out


def schema_set_child_grade(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``set_child_grade`` call: ``child_id`` plus a graded ``grade``."""
    return {
        "child_id": _text(_require(call_data, "child_id"), "child_id"),
        "grade": _grade(_require(call_data, "grade"), "grade"),
        "config_entry_id": call_data.get("config_entry_id"),
    }


def schema_reset_lockout(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``reset_lockout`` call: ``child_id`` to clear the penalty for."""
    out: dict[str, object] = {
        "child_id": _text(_require(call_data, "child_id"), "child_id"),
    }
    _copy_target(out, call_data)
    return out


def schema_repair_state(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate a ``repair_state`` call: only an optional ``config_entry_id``."""
    out: dict[str, object] = {}
    _copy_target(out, call_data)
    return out


def schema_link_child(call_data: Mapping[str, object]) -> dict[str, object]:
    """
    Validate a ``link_child`` call: ``child_id`` plus a ``ha_user_id`` to bind.

    ``child_id`` may arrive as the child's status **entity id** -- the action
    menu offers the children as an entity dropdown, so the user picks "Anna"
    instead of typing her id -- or as the plain ``child_id`` an automation
    passes. :func:`custom_components.lerntausch.services._resolve_child_id` turns
    the entity id into the child id; this validator only rejects an unusable
    value. ``ha_user_id`` may arrive as a plain string or as a
    ``{"user_id": "..."}`` mapping.
    """
    out: dict[str, object] = {
        "child_id": _text(_require(call_data, "child_id"), "child_id"),
    }
    ha_user_id = _require(call_data, "ha_user_id")
    if isinstance(ha_user_id, dict):
        ha_user_id = ha_user_id.get("user_id")
    out["ha_user_id"] = _text(ha_user_id, "ha_user_id")
    _copy_target(out, call_data)
    return out


# --- coordinator resolution --------------------------------------------------


def _resolve_child_id(hass: HomeAssistant, value: str) -> str:
    """
    Return the ``child_id`` the action menu's child dropdown points at.

    The menu offers the children as an **entity dropdown** (the status sensor
    per child), so the value arriving here is usually an entity id like
    ``sensor.anna_status``; an automation may still pass the plain
    ``child_id``. The entity id is resolved through the entity registry, whose
    unique id is ``{entry_id}-{child_id}-status``
    (:mod:`custom_components.lerntausch.sensor`).

    A value that is neither a known LernTausch entity nor a plain child id is
    a user error and raises :exc:`ServiceValidationError`, naming the value --
    an action that silently did nothing would be worse.
    """
    if "." not in value:
        return value
    child_id = child_id_of_entity(hass, value)
    if child_id is None:
        msg = (
            f"services: {value!r} is not a LernTausch child entity; "
            "pick one of the children in the dropdown"
        )
        raise ServiceValidationError(msg)
    return child_id


def _resolve_coordinator(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> LernTauschCoordinator:
    """
    Return the coordinator a LernTausch service call targets.

    A missing entry, an ambiguous singleton, an unknown ``config_entry_id`` or an
    entry without a coordinator raises :exc:`ServiceValidationError` (AP12), the
    user-facing core error the actions UI reports.
    """
    bucket = hass.data.get(DOMAIN)
    if not isinstance(bucket, dict) or not bucket:
        msg = "services: no LernTausch entry is set up on this Home Assistant"
        raise ServiceValidationError(msg)
    entry_id = call_data.get("config_entry_id")
    if isinstance(entry_id, str) and entry_id.strip():
        coordinator = bucket.get(entry_id.strip())
    elif len(bucket) == 1:
        coordinator = next(iter(bucket.values()))
    else:
        msg = (
            "services: multiple LernTausch entries are set up; "
            "a config_entry_id target is required"
        )
        raise ServiceValidationError(msg)
    if coordinator is None:
        msg = f"services: unknown config_entry_id {entry_id!r}"
        raise ServiceValidationError(msg)
    if not isinstance(coordinator, LernTauschCoordinator):
        msg = "services: the targeted entry has no LernTausch coordinator"
        raise ServiceValidationError(msg)
    return coordinator


# --- handlers -----------------------------------------------------------------


async def svc_offer_challenge(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> str:
    """
    Offer ``child_id`` a fresh challenge (idle -> offered) and return its id.

    A bare offer only *opens* the challenge; grading happens later through
    ``submit_answer``. This intentionally does **not** reuse
    ``coordinator.async_request_challenge`` because that couples the offer with
    a first graded attempt (see the module docstring's deviation note).
    """
    coordinator = _resolve_coordinator(hass, call_data)
    now = str(call_data["now"])
    child_id = _resolve_child_id(hass, str(call_data["child_id"]))
    before_ids = {challenge.challenge_id for challenge in coordinator.state.challenges}
    offered = Workflow().start_challenge(
        coordinator.state,
        child_id,
        now,
        seed=cast("int | None", call_data["seed"] if call_data["seed"] is not None else None),
    )
    fresh = [c for c in offered.challenges if c.challenge_id not in before_ids]
    if not fresh:
        msg = f"offer_challenge: child {child_id!r} produced no new challenge"
        raise ValueError(msg)
    coordinator.state = offered
    await coordinator.async_save()
    return fresh[-1].challenge_id


async def svc_submit_answer(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> None:
    """Grade ``answer`` against an already-open challenge and persist."""
    coordinator = _resolve_coordinator(hass, call_data)
    await coordinator.async_submit_answer(
        str(call_data["challenge_id"]),
        call_data["answer"],
        str(call_data["now"]),
    )


async def svc_set_child_grade(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> int:
    """Set one child's grade in place, persist it and return the new grade."""
    coordinator = _resolve_coordinator(hass, call_data)
    grade = _grade(call_data["grade"], "grade")
    child_id = _resolve_child_id(hass, str(call_data["child_id"]))
    found = False
    children: list[Child] = []
    for child in coordinator.state.children:
        if child.child_id == child_id:
            found = True
            child = replace(child, grade=grade)
        children.append(child)
    if not found:
        msg = f"services: unknown child_id {child_id!r}"
        raise ServiceValidationError(msg)
    coordinator.state = replace(coordinator.state, children=tuple(children))
    await coordinator.async_save()
    return grade


async def svc_reset_lockout(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> str | None:
    """Clear one child's lockout, persist it and return the previous penalty."""
    coordinator = _resolve_coordinator(hass, call_data)
    child_id = _resolve_child_id(hass, str(call_data["child_id"]))
    previous: str | None = None
    found = False
    children: list[Child] = []
    for child in coordinator.state.children:
        if child.child_id == child_id:
            found = True
            previous = child.locked_until
            if previous is not None:
                child = replace(child, locked_until=None)
        children.append(child)
    if not found:
        msg = f"services: unknown child_id {child_id!r}"
        raise ServiceValidationError(msg)
    coordinator.state = replace(coordinator.state, children=tuple(children))
    await coordinator.async_save()
    return previous


async def svc_repair_state(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> list[str]:
    """Run the invariant repair on the coordinator's state, persist it and report fixes."""
    coordinator = _resolve_coordinator(hass, call_data)
    repaired, fixes = repair_state(coordinator.state)
    coordinator.state = repaired
    await coordinator.async_save()
    return list(fixes)


async def svc_link_child(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> None:
    """
    Bind one child to a Home Assistant user id (parent role enforced by the caller).

    The child is looked up by its ``child_id`` among the entry's ``child`` config
    subentries and its ``ha_user_id`` is replaced, so the rights model of
    ``ws_payload_filter`` can resolve the authenticated WS user to that child.
    After the subentry is updated the coordinator reloads so the change is live
    immediately (state re-derived, listeners fired).
    """
    bucket = hass.data.get(DOMAIN)
    if not isinstance(bucket, dict) or not bucket:
        msg = "services: no LernTausch entry is set up on this Home Assistant"
        raise ServiceValidationError(msg)
    entry_id_raw = call_data.get("config_entry_id")
    if isinstance(entry_id_raw, str) and entry_id_raw.strip():
        target_entry_id = entry_id_raw.strip()
    elif len(bucket) == 1:
        target_entry_id = next(iter(bucket))
    else:
        msg = (
            "services: multiple LernTausch entries are set up; "
            "a config_entry_id target is required"
        )
        raise ServiceValidationError(msg)
    coordinator = bucket.get(target_entry_id)
    if coordinator is None:
        msg = f"services: unknown config_entry_id {target_entry_id!r}"
        raise ServiceValidationError(msg)
    if not isinstance(coordinator, LernTauschCoordinator):
        msg = "services: the targeted entry has no LernTausch coordinator"
        raise ServiceValidationError(msg)

    entry = hass.config_entries.async_get_entry(target_entry_id)
    if entry is None:
        msg = f"services: entry {target_entry_id!r} not found"
        raise ServiceValidationError(msg)

    child_id = _resolve_child_id(hass, str(call_data["child_id"]))
    ha_user_id = str(call_data["ha_user_id"])

    if not await user_id_is_known(hass, ha_user_id):
        msg = (
            f"services: {ha_user_id!r} is not a Home Assistant account; "
            "copy the user id from Settings > People > [name] > ID"
        )
        raise ServiceValidationError(msg)

    subentries = entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE)
    target = next((s for s in subentries if s.unique_id == child_id), None)
    if target is None:
        msg = f"services: unknown child_id {child_id!r}"
        raise ServiceValidationError(msg)

    new_data = dict(target.data)
    new_data[HA_USER_ID_KEY] = ha_user_id
    hass.config_entries.async_update_subentry(entry, target, data=new_data)

    await coordinator.async_update(entry)


# --- registration -------------------------------------------------------------


def register_services(hass: HomeAssistant) -> None:
    """Register every LernTausch service on ``hass`` with its schema."""
    registrations: tuple[tuple[str, Callable[..., Any], Callable[..., Any]], ...] = (
        (SERVICE_OFFER_CHALLENGE, svc_offer_challenge, schema_offer_challenge),
        (SERVICE_SUBMIT_ANSWER, svc_submit_answer, schema_submit_answer),
        (SERVICE_SET_CHILD_GRADE, svc_set_child_grade, schema_set_child_grade),
        (SERVICE_RESET_LOCKOUT, svc_reset_lockout, schema_reset_lockout),
        (SERVICE_REPAIR_STATE, svc_repair_state, schema_repair_state),
        (SERVICE_LINK_CHILD, svc_link_child, schema_link_child),
    )
    for name, handler, schema in registrations:
        hass.services.async_register(DOMAIN, name, partial(handler, hass), schema=schema)


async def async_setup_services(hass: HomeAssistant) -> None:
    """Core hook called by the integration's ``async_setup``: register the actions."""
    register_services(hass)

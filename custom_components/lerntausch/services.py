"""
Home Assistant *services* surface for LernTausch (AP10, glue AP12, rights AP31).

LernTausch reuses the ChoreOps service pattern documented in
``docs/choreops_api.md`` (section 4: ``hass.services.async_register(DOMAIN, name, handler, ...)``)
but exposes only the surface the ``coordinator`` public API can drive: offering
a challenge, grading an answer, changing a child's grade, clearing a lockout,
running the invariant repair and linking a child to a Home Assistant account.
Handlers resolve the coordinator for a call from ``hass.data[DOMAIN]`` -- either
an explicit ``config_entry_id`` target or, when a single entry is set up, the
implicit singleton.

The environment ships neither Home Assistant nor ``volupta``, so the
``schema=...`` arguments are *plain callable validators*: each takes the raw
call-data mapping, raises a precise message on bad input and returns a
normalised mapping the handler then consumes (see the fake-hass conftest).
Since AP12 the user-facing errors -- bad call data, an unresolvable entry or an
unknown ``child_id`` a handler looks up -- are raised as
:exc:`ServiceValidationError` from ``homeassistant.exceptions``, the type the
actions UI shows a user can act on. The pure ``logic`` validators underneath
still raise ``ValueError`` and are converted by the wrappers; a workflow
rejection (an offer for an unknown child, an offer that produced no new
challenge) keeps that ``ValueError``, so the layer boundary stays visible.

Since AP16 the same surface is declared a second time, declaratively, in
``services.yaml`` (the actions UI: which fields one may fill in, which selector
offers them, collapsible sections and a ``target:`` with entity filters), and the
names/descriptions of that menu live in ``translations/*.json`` while its icons
live in ``icons.json``. :data:`custom_components.lerntausch.services_schemas.ACTION_FIELDS`
is the one map both halves are checked against, so the YAML menu and the
validators here cannot drift apart.

**Since AP31 the service path checks rights.** Core checks none: the REST view
and the WebSocket command ``call_service`` run the handler without asking who
the caller is, so a child could clear their own lockout, set their own class
or answer another child's challenge. Every registered service therefore runs
behind :func:`custom_components.lerntausch.services_rights.guard_service_call`, which
resolves the caller from the call's ``context``
(the account the call was made for), derives the role with the same
:func:`custom_components.lerntausch.ws_payload_filter.resolve_viewer` the
WebSocket path uses and refuses what the role does not allow -- as a
:exc:`ServiceValidationError`, the error the actions UI shows. The rules, the
system-context exception and the treatment of ``now``/``seed`` are documented
in :mod:`custom_components.lerntausch.services_rights`.

Handlers are ``async`` functions of ``(hass, call_data)`` bound to a specific
``hass`` with :func:`functools.partial` at registration time, mirroring how a
component closes over ``hass`` for its per-entry services. The WebSocket path
calls the very same handlers with the data its own schema produced (it has its
own gate, on the connection's user); the actions path wraps them in the guard.
``register_services`` performs the registrations; :func:`async_setup_services`
is the core hook that wraps it and is called from the integration's
:func:`async_setup` (AP12), not from ``async_setup_entry``.

**The module was split for the line budget** (AP31): the call-data contract
(:mod:`custom_components.lerntausch.services_schemas`), the rights model
(:mod:`custom_components.lerntausch.services_rights`), what a call addresses
(:mod:`custom_components.lerntausch.services_target`) and the atomic account
link (:mod:`custom_components.lerntausch.services_link`) are modules of their
own; this file holds the handlers and the registration.
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .choreops_adapter import repair_state
from .const import (
    DOMAIN,
    SERVICE_APPROVE_ANSWER,
    SERVICE_DENY_ANSWER,
    SERVICE_IMPORT_CATALOG_TASKS,
    SERVICE_LINK_CHILD,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_REPAIR_STATE,
    SERVICE_RESET_LOCKOUT,
    SERVICE_SET_CHILD_GRADE,
    SERVICE_SUBMIT_ANSWER,
)
from .flow_catalog import import_catalog_tasks
from .logic import Child, Workflow, reset_lockout
from .services_answers import svc_approve_answer, svc_deny_answer
from .services_link import link_child_account
from .services_rights import guard_service_call
from .services_schemas import (
    ACTION_FIELDS,
    TARGET_KEYS,
    grade_value,
    schema_approve_answer,
    schema_deny_answer,
    schema_import_catalog_tasks,
    schema_link_child,
    schema_offer_challenge,
    schema_repair_state,
    schema_reset_lockout,
    schema_set_child_grade,
    schema_submit_answer,
)
from .services_target import resolve_child_id, resolve_coordinator, resolve_entry

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from typing import Any

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = [
    "ACTION_FIELDS",
    "SERVICE_APPROVE_ANSWER",
    "SERVICE_DENY_ANSWER",
    "SERVICE_IMPORT_CATALOG_TASKS",
    "SERVICE_LINK_CHILD",
    "SERVICE_NAMES",
    "TARGET_KEYS",
    "async_setup_services",
    "register_services",
    "schema_import_catalog_tasks",
    "schema_link_child",
    "schema_offer_challenge",
    "schema_repair_state",
    "schema_reset_lockout",
    "schema_set_child_grade",
    "schema_submit_answer",
    "svc_import_catalog_tasks",
    "svc_link_child",
    "svc_offer_challenge",
    "svc_repair_state",
    "svc_reset_lockout",
    "svc_set_child_grade",
    "svc_submit_answer",
]

# The constants of :mod:`custom_components.lerntausch.const`, in the order AP12
# registered them; the ``services.yaml`` menu tests read this tuple back.
SERVICE_NAMES = (
    SERVICE_OFFER_CHALLENGE,
    SERVICE_SUBMIT_ANSWER,
    SERVICE_SET_CHILD_GRADE,
    SERVICE_RESET_LOCKOUT,
    SERVICE_REPAIR_STATE,
    SERVICE_LINK_CHILD,
    SERVICE_IMPORT_CATALOG_TASKS,
    SERVICE_APPROVE_ANSWER,
    SERVICE_DENY_ANSWER,
)


# --- handlers -----------------------------------------------------------------


def _now_of(call_data: Mapping[str, object], coordinator: LernTauschCoordinator) -> str:
    """Return the timestamp a call runs with (the coordinator's clock by default)."""
    now = call_data.get("now")
    return str(now) if now else coordinator.clock()


def _seed_of(call_data: Mapping[str, object]) -> int | None:
    """Return the seed a call picks its task with, if it names one."""
    seed = call_data.get("seed")
    if isinstance(seed, int) and not isinstance(seed, bool):
        return seed
    return None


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

    The action is **parent-only** (AP31): offering a challenge is the parent's
    decision -- a child may not hand themselves a task, least of all a chosen
    one. The rights gate is in front of this handler; the WebSocket path has
    its own gate on the connection's user.
    """
    coordinator = resolve_coordinator(hass, call_data)
    now = _now_of(call_data, coordinator)
    child_id = resolve_child_id(hass, str(call_data["child_id"]))
    before_ids = {challenge.challenge_id for challenge in coordinator.state.challenges}
    offered = Workflow().start_challenge(
        coordinator.state,
        child_id,
        now,
        seed=_seed_of(call_data),
        # The entry's own budgets and its history window (AP34): without them
        # the action ignored both the rule's values and the Options dialog.
        budgets=coordinator.budgets(),
        history_days=coordinator.history_days(),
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
    """
    Grade ``answer`` against an already-open challenge and persist.

    This is the one action a **child** may call -- for their own open
    challenge; the owner check is in front of this handler (AP31), the
    WebSocket path has the same one on the connection's user.
    """
    coordinator = resolve_coordinator(hass, call_data)
    now = _now_of(call_data, coordinator)
    await coordinator.async_submit_answer(
        str(call_data["challenge_id"]),
        call_data["answer"],
        now,
    )


async def svc_set_child_grade(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> int:
    """
    Set one child's grade in place, persist it and return the new grade.

    The action is **parent-only** (AP31): the class decides how hard the tasks
    are, so it is not the child's to set.
    """
    coordinator = resolve_coordinator(hass, call_data)
    grade = grade_value(call_data["grade"], "grade")
    child_id = resolve_child_id(hass, str(call_data["child_id"]))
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
    """
    Clear one child's lockout, persist it and return the previous penalty.

    The action is **parent-only** (AP31): the penalty is the point of the
    rotation, so it is not the child's to clear.

    Clearing the penalty also clears the **strikes** (AP38): the escalation is
    the parent's to undo, so the child starts over with the configured lockout
    and not with the escalated one.
    """
    coordinator = resolve_coordinator(hass, call_data)
    child_id = resolve_child_id(hass, str(call_data["child_id"]))
    previous: str | None = None
    found = False
    for child in coordinator.state.children:
        if child.child_id == child_id:
            found = True
            previous = child.locked_until
    if not found:
        msg = f"services: unknown child_id {child_id!r}"
        raise ServiceValidationError(msg)
    # ``reset_lockout`` knows the strike semantics (AP38): it clears the penalty
    # **and** the strikes, so the child starts over with the configured lockout.
    coordinator.state = reset_lockout(coordinator.state, child_id)
    await coordinator.async_save()
    return previous


async def svc_repair_state(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> list[str]:
    """
    Run the invariant repair on the coordinator's state, persist it and report fixes.

    The action is **parent-only** (AP31): the repair drops runtime data that
    does not belong to the configuration any more, which is not a child's
    decision.
    """
    coordinator = resolve_coordinator(hass, call_data)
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
    ``ws_payload_filter`` can resolve the authenticated caller to that child.
    The write and the reload that follows it are one step: a failing reload
    rolls the configuration back (see
    :mod:`custom_components.lerntausch.services_link`).

    The action is **parent-only** (AP31): it changes who a child *is* in the
    rights model.
    """
    entry_id, coordinator = resolve_entry(hass, call_data)
    entry: ConfigEntry | None = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        msg = f"services: entry {entry_id!r} not found"
        raise ServiceValidationError(msg)
    child_id = resolve_child_id(hass, str(call_data["child_id"]))
    await link_child_account(
        hass,
        entry,
        coordinator,
        child_id,
        str(call_data["ha_user_id"]),
    )


async def svc_import_catalog_tasks(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> list[str]:
    """
    Seed the entry with the catalog tasks the filters allow (**AP57**).

    The write itself lives in :mod:`custom_components.lerntausch.flow_catalog`, the
    entry and its coordinator are resolved here exactly as ``link_child`` does: the
    tasks become ``task`` config subentries, the source of truth (**Q3** of §6), so
    the reload the import runs makes them part of ``State.tasks`` right away.

    The action is **parent-only** like every other action that changes the
    configuration: a child must not seed their own tasks, and the filters name
    content (Fach, tag, class, Schulart) and never a task id (**Q16** of §13). An
    unknown filter value -- a Fach the catalog does not have -- comes out of
    :func:`catalog_for` as a ``ValueError`` and is surfaced as a
    :exc:`ServiceValidationError`, the error the actions UI shows.
    """
    entry_id, coordinator = resolve_entry(hass, call_data)
    entry: ConfigEntry | None = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        msg = f"services: entry {entry_id!r} not found"
        raise ServiceValidationError(msg)
    try:
        imported = await import_catalog_tasks(hass, entry, coordinator, call_data)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err
    return list(imported)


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
        (SERVICE_IMPORT_CATALOG_TASKS, svc_import_catalog_tasks, schema_import_catalog_tasks),
        # **AP59** (**Q18**): the parent's decision about a waiting answer.
        (SERVICE_APPROVE_ANSWER, svc_approve_answer, schema_approve_answer),
        (SERVICE_DENY_ANSWER, svc_deny_answer, schema_deny_answer),
    )
    for name, handler, schema in registrations:
        hass.services.async_register(
            DOMAIN,
            name,
            partial(guard_service_call, hass, handler, name),
            schema=schema,
        )


async def async_setup_services(hass: HomeAssistant) -> None:
    """Core hook called by the integration's ``async_setup``: register the actions."""
    register_services(hass)

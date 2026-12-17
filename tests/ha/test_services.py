"""
Tests for the LernTausch HA *services* surface (AP10, 2026.x glue AP12).

These exercise the fake ``hass.services`` registry from the conftest: registration
through ``async_setup_services`` (the core hook) or ``register_services`` must
register every service, and calling a handler through ``hass.services.async_call``
must drive the coordinator's state and persist it through the storage layer.
User-facing validation/resolution failures are ``ServiceValidationError`` (AP12);
only a workflow rejection keeps the logic layer's ``ValueError``.
"""

from __future__ import annotations

import asyncio

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    Rule,
    State,
    TaskResult,
    generate_math_task,
    validate_state,
)
from custom_components.lerntausch.services import (
    SERVICE_NAMES,
    async_setup_services,
    register_services,
)
from custom_components.lerntausch.storage import async_load_state, async_save_state

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
FUTURE = "2027-01-01T00:00:00"
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3),),
    tasks=(TASK,),
    rules=(RULE,),
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(hass: HomeAssistant) -> LernTauschCoordinator:
    """Store ``STATE``, register one coordinator entry and every service."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    return coordinator


def _call(hass: HomeAssistant, name: str, payload: dict[str, object]) -> object:
    """Invoke a registered LernTausch service through the fake registry."""
    return asyncio.run(hass.services.async_call(DOMAIN, name, payload))


def test_register_services() -> None:
    """Every documented service is registered under the domain."""
    hass = HomeAssistant()
    _setup(hass)
    expect(hass.services.names() == set(SERVICE_NAMES), "all services registered")


def test_async_setup_services_registers_without_an_entry() -> None:
    """The core hook registers the actions before any coordinator entry exists."""
    hass = HomeAssistant()
    asyncio.run(async_setup_services(hass))
    expect(hass.services.names() == set(SERVICE_NAMES), "actions registered without an entry")
    with pytest.raises(ServiceValidationError, match="no LernTausch entry"):
        _call(hass, "lerntausch_repair_state", {})


def test_offer_then_submit_unlocks() -> None:
    """An offer opens a challenge; a correct submit grades it and unlocks."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    challenge_id = _call(
        hass,
        "lerntausch_offer_challenge",
        {"child_id": "c1", "now": T0, "seed": 17},
    )
    expect(isinstance(challenge_id, str), "a challenge id is returned")
    open_here = [c for c in coordinator.state.challenges if c.challenge_id == challenge_id]
    expect(len(open_here) == 1, "one open challenge")
    expect(open_here[0].attempts_used == 0, "the offer burned no attempt")
    _call(
        hass,
        "lerntausch_submit_answer",
        {"challenge_id": challenge_id, "answer": TASK.payload["target"], "now": T1},
    )
    expect(coordinator.state.children[0].privileges == (RULE.privilege,), "privilege unlocked")
    expect(len(coordinator.state.results) == 1, "result recorded")
    expect(asyncio.run(async_load_state(hass)) == coordinator.state, "persisted through storage")


def test_set_child_grade_persists() -> None:
    """Setting a grade updates the coordinator and is persisted."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    grade = _call(hass, "lerntausch_set_child_grade", {"child_id": "c1", "grade": 7})
    expect(grade == 7, "new grade returned")
    expect(coordinator.state.children[0].grade == 7, "grade updated in memory")
    expect(asyncio.run(async_load_state(hass)).children[0].grade == 7, "persisted grade")


def test_reset_lockout_clears_penalty() -> None:
    """Clearing a lockout drops the penalty and persists it."""
    hass = HomeAssistant()
    locked = Child(child_id="c1", name="Ada", grade=3, locked_until=FUTURE)
    locked_state = State(children=(locked,), tasks=(TASK,), rules=(RULE,))
    asyncio.run(async_save_state(hass, locked_state))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    previous = _call(hass, "lerntausch_reset_lockout", {"child_id": "c1", "now": T0})
    expect(previous == FUTURE, "the previous penalty is reported")
    expect(coordinator.state.children[0].locked_until is None, "lockout cleared")
    persisted = asyncio.run(async_load_state(hass))
    expect(persisted.children[0].locked_until is None, "cleared lockout persisted")


def test_repair_state_fixes_and_persists() -> None:
    """A dangling result is repaired, kept valid and persisted."""
    hass = HomeAssistant()
    broken = State(
        children=(Child(child_id="c1", name="Ada", grade=3),),
        results=(
            TaskResult(
                challenge_id="ghost",
                child_id="c1",
                task_id="x",
                correct=True,
                attempts=1,
                given_answer=1.0,
                resolved_at=T0,
            ),
        ),
    )
    coordinator = LernTauschCoordinator(hass)
    coordinator.state = broken
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    fixes = _call(hass, "lerntausch_repair_state", {})
    expect(len(fixes) >= 1, "at least one repair applied")
    expect(coordinator.state.results == (), "the dangling result was dropped")
    validate_state(coordinator.state)
    expect(asyncio.run(async_load_state(hass)).results == (), "repaired state persisted")


def test_schema_rejects_missing_and_bad_input() -> None:
    """Schema validators raise ``ServiceValidationError`` before any handler runs."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="child_id"):
        _call(hass, "lerntausch_offer_challenge", {"now": T0})
    with pytest.raises(ServiceValidationError, match="grade must be between"):
        _call(hass, "lerntausch_set_child_grade", {"child_id": "c1", "grade": 99})
    with pytest.raises(ServiceValidationError, match="answer"):
        _call(hass, "lerntausch_submit_answer", {"challenge_id": "ch", "now": T0})


def test_multiple_entries_require_a_target() -> None:
    """With two entries set up, calls must name a config_entry_id target."""
    hass = HomeAssistant()
    for entry_id in ("a", "b"):
        asyncio.run(async_save_state(hass, STATE))
        coordinator = LernTauschCoordinator(hass)
        asyncio.run(coordinator.async_update())
        hass.data.setdefault(DOMAIN, {})[entry_id] = coordinator
    register_services(hass)
    with pytest.raises(ServiceValidationError, match="multiple LernTausch entries"):
        _call(hass, "lerntausch_repair_state", {})
    with pytest.raises(ServiceValidationError, match="unknown config_entry_id"):
        _call(
            hass,
            "lerntausch_repair_state",
            {"config_entry_id": "missing"},
        )
    # An unknown child is rejected by the workflow; the refusal becomes a
    # service error, so that its text reaches the parent (Home Assistant
    # hides the message of an unknown error).
    with pytest.raises(ServiceValidationError, match="unknown child"):
        _call(
            hass,
            "lerntausch_offer_challenge",
            {"child_id": "missing", "config_entry_id": "a", "now": T0},
        )


def _child_entity(hass: HomeAssistant, entry_id: str, child_id: str) -> str:
    """Register the status sensor of a child, the way the platform does."""
    from homeassistant.helpers import entity_registry

    registry = entity_registry.async_get(hass)
    entry = registry.async_get_or_create(
        "sensor",
        "lerntausch",
        f"{entry_id}-{child_id}-status",
        config_entry=ConfigEntry(entry_id),
        suggested_object_id=f"{child_id}_status",
    )
    return entry.entity_id


def test_child_dropdown_value_resolves_to_the_child() -> None:
    """
    The action menu offers the children as entities; the handler resolves them.

    The menu cannot list the children of an entry in a static file, so it offers
    the status sensor per child as an entity dropdown instead. The handler then
    maps that entity id back to the child id it works with -- the unique id of
    the sensor is ``{entry_id}-{child_id}-status``.
    """
    hass = HomeAssistant()
    coordinator = _setup(hass)
    entity_id = _child_entity(hass, "eid", "c1")
    grade = _call(
        hass,
        "lerntausch_set_child_grade",
        {"child_id": entity_id, "grade": 5},
    )
    expect(grade == 5, "the entity id reached the child")
    expect(coordinator.state.children[0].grade == 5, "the child was updated")


def test_unknown_entity_in_the_child_dropdown_is_refused() -> None:
    """An entity that belongs to no child is a user error, not a silent no-op."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="not a LernTausch child entity"):
        _call(
            hass,
            "lerntausch_offer_challenge",
            {"child_id": "sensor.somebody_else", "now": T0},
        )


def test_link_child_refuses_an_unknown_account() -> None:
    """
    A typed account id is checked against the real Home Assistant account list.

    Home Assistant registers no ``user`` selector, so the action menu takes the
    account as free text -- and a typo must not link the child to nothing.
    """
    hass = HomeAssistant()
    _setup(hass)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.auth.async_add_user(User("user-ada", name="Ada"))
    with pytest.raises(ServiceValidationError, match="not a Home Assistant account"):
        _call(
            hass,
            "lerntausch_link_child",
            {"child_id": "c1", "ha_user_id": "user-nobody"},
        )

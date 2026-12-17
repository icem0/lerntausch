"""
Tests for the per-child entity surface of a config entry (AP17).

The fake ``hass`` of ``conftest.py`` now carries core's entity chain, so these
tests drive the real one: :func:`custom_components.lerntausch.async_setup_entry`
forwards the entry to the platform modules of :data:`custom_components.lerntausch.const.PLATFORMS`,
each module walks the entry's **child config subentries** and hands its entities to
``AddConfigEntryEntitiesCallback`` with that subentry's ``config_subentry_id``, and
the fake :class:`EntityPlatform` refuses an unknown one (``helpers/entity_platform.py``:752).
What that pins is the linkage a UI or a card reads: the entity id, the owning
config entry, the child subentry and the child *device* AP15 created -- which the
entity carries as ``device_entry``, so an entity never re-creates it.

A press and a knob turn are driven through core's own final paths, so the tests
also pin that both land in the service handler of AP12 -- one transition path for
the actions UI, a WebSocket command and an entity (WORKINGPLAN §5 rule 4).

The simplifications the shim therefore relies on are listed in ``conftest.py``
and ``docs/STATUS.md``: the object-id base of an entity is its translation key
rather than the translated name, entities are added synchronously instead of as
tasks, and an unloaded config entry's entities are forgotten outright instead of
being kept as core's orphaned entities.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import async_get as get_device_registry
from homeassistant.helpers.entity_registry import (
    async_entries_for_config_entry,
)
from homeassistant.helpers.entity_registry import (
    async_get as get_entity_registry,
)

from custom_components.lerntausch import (
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.lerntausch.button import CHILD_KEY, CONFIG_ENTRY_KEY
from custom_components.lerntausch.const import (
    DOMAIN,
    MAX_GRADE,
    MIN_GRADE,
    PLATFORMS,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_SET_CHILD_GRADE,
)
from custom_components.lerntausch.entities import child_subentries
from custom_components.lerntausch.logic import Child, Rule, State, generate_math_task
from custom_components.lerntausch.number import GRADE_KEY
from custom_components.lerntausch.services import ACTION_FIELDS
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.ws_payload_filter import ENTITY_STATUS_FIELDS

if TYPE_CHECKING:
    # Only ever an annotation: every test reads the entry's coordinator through
    # ``hass.data``, which :func:`setup` hands back.
    from custom_components.lerntausch.coordinator import LernTauschCoordinator

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
CHILDREN = (Child(child_id="ada", name="Ada", grade=3), Child(child_id="bo", name="Bo", grade=5))
STATE = State(children=CHILDREN, tasks=(TASK,), rules=(RULE,))
# The state of an entry that declares one child subentry only: AP16 drops a stored
# child that has no subentry and records the drop as a repair note, and a test of a
# one-child entry must not be run against a state that half-describes itself.
ONE_CHILD_STATE = State(children=CHILDREN[:1], tasks=(TASK,), rules=(RULE,))

# One entity of each platform domain per child subentry: the domain and the
# translation key its entity is named by, in the order of
# :data:`custom_components.lerntausch.const.PLATFORMS`.
ENTITY_PARTS: tuple[tuple[str, str], ...] = (
    ("sensor", "status"),
    ("number", "grade"),
    ("button", "offer_challenge"),
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def with_children(*child_ids: str) -> ConfigEntry:
    """Return an entry of this integration declaring one child subentry per id."""
    entry = ConfigEntry("eid", {"title": "Family"})
    # A real entry gets its domain from the config flow; the forward resolves a
    # platform through it, so a hand-built entry names the integration.
    entry.domain = DOMAIN
    for child_id in child_ids:
        subentry = ConfigSubentry(
            data={
                "name": child_id.title(),
                "ha_user_id": None,
                "birth_year": None,
                "school_type": None,
            },
            subentry_type="child",
            title=child_id.title(),
            unique_id=child_id,
        )
        entry.subentries[subentry.subentry_id] = subentry
    return entry


def setup(hass: HomeAssistant, entry: ConfigEntry, stored: State = STATE) -> LernTauschCoordinator:
    """Store ``stored``, run the entrypoints and return the entry's coordinator."""
    asyncio.run(async_save_state(hass, stored))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    return hass.data[DOMAIN][entry.entry_id]


def entity_part(translation_key: str) -> str:
    """
    Return the tail of an entity id for one translation key.

    Core builds an entity id as ``{domain}.{slug(suggested object id)}`` and the
    suggested object id is the full name, i.e. the device name plus the translated
    part (``helpers/entity.py``:171 ``suggested_object_id``); the shim's stand-in
    for a translated name is the translation key itself, which the fake
    ``_slugify`` lower-cases and turns an underscore of into a hyphen.
    """
    return translation_key.replace("_", "-")


def entity_ids(hass: HomeAssistant, entry_id: str) -> frozenset[str]:
    """Return every entity id registered for one config entry."""
    registry = get_entity_registry(hass)
    return frozenset(
        record.entity_id for record in async_entries_for_config_entry(registry, entry_id)
    )


def platform_entities(hass: HomeAssistant, domain: str, entry_id: str) -> tuple[object, ...]:
    """Return the entities the component of one platform set up for an entry."""
    return hass.entity_components()[domain].entities_for_entry(entry_id)


def _calls(hass: HomeAssistant, name: str) -> list[dict[str, object]]:
    """Return the call data of every recorded call of one LernTausch service."""
    return [
        data for domain, known, data in hass.services.calls() if (domain, known) == (DOMAIN, name)
    ]


def _ids(state: State) -> frozenset[str]:
    """Return every challenge and task id a state names -- what must never leak."""
    open_ones = {challenge.challenge_id for challenge in state.challenges}
    return frozenset({task.task_id for task in state.tasks} | open_ones)


def _names_no_id(text: str, ids: frozenset[str]) -> bool:
    """Say whether one string avoids every challenge/task id."""
    return all(identifier not in text for identifier in ids)


def answer_of(coordinator: LernTauschCoordinator, challenge_id: str) -> object:
    """
    Return the answer the task of ``challenge_id`` expects, read back from the state.

    A test may ask the state for an answer -- what must never work is the other
    direction: an entity attribute naming one (``_names_no_id`` above).
    """
    for challenge in coordinator.state.challenges:
        if challenge.challenge_id == challenge_id:
            return challenge.task.payload["target"]
    msg = f"no challenge {challenge_id!r} is open"
    raise KeyError(msg)


def test_one_entity_per_platform_per_child_subentry() -> None:
    """Three platforms times two child subentries come up as six entities."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup(hass, entry)
    expected = frozenset(
        f"{domain}.{child_id}_{entity_part(part)}"
        for domain, part in ENTITY_PARTS
        for child_id in ("ada", "bo")
    )
    expect(entity_ids(hass, entry.entry_id) == expected, "one entity of each kind per child")
    for domain in PLATFORMS:
        count = len(platform_entities(hass, domain, entry.entry_id))
        expect(count == 2, "one entity per child inside each platform")


def test_no_entity_without_a_child_subentry() -> None:
    """The AP07 seeding shape, which declares no subentry, gets no entity at all."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    entry.domain = DOMAIN
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    expect(entity_ids(hass, entry.entry_id) == frozenset(), "no entity without a child subentry")
    expect(hass.states.entity_ids() == [], "and nothing was written")


def test_an_entity_is_tied_to_its_subentry_and_device() -> None:
    """The registry records the child subentry and that child's device."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup(hass, entry)
    registry = get_entity_registry(hass)
    for child_id, subentry_id in child_subentries(entry):
        device = get_device_registry(hass).async_get_child_device_by_identifier(
            (DOMAIN, child_id),
            entry.entry_id,
        )
        expect(device is not None, "AP15's child device exists")
        for domain, part in ENTITY_PARTS:
            unique_id = f"{entry.entry_id}-{child_id}-{part}"
            entity_id = registry.async_get_entity_id(domain, DOMAIN, unique_id)
            expect(entity_id is not None, "the entity is registered")
            record = registry.async_get(entity_id)
            expect(record is not None, "and readable from the registry")
            expect(record.config_entry_id == entry.entry_id, "it belongs to the config entry")
            expect(
                record.config_subentry_id == subentry_id,
                "it is tied to that child's subentry",
            )
            expect(record.device_id == device.id, "it hangs below that child's device")
            expect(record.translation_key == part, "it is named by its translation key")


def test_only_the_grade_knob_is_config() -> None:
    """The knob is config, the sensor and the press are not."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup(hass, entry, ONE_CHILD_STATE)
    registry = get_entity_registry(hass)
    knob = registry.async_get(f"number.ada_{entity_part('grade')}")
    expect(knob is not None, "the knob is registered")
    expect(knob.entity_category is EntityCategory.CONFIG, "the knob is config")
    for domain, part in ENTITY_PARTS:
        if part == "grade":
            continue
        record = registry.async_get(f"{domain}.ada_{entity_part(part)}")
        expect(record is not None, "and so is the other kind")
        expect(record.entity_category is None, "a sensor and a press are no config")


def test_status_snapshot_stays_inside_the_whitelist() -> None:
    """The sensor writes the whitelist only, before and after a challenge opened."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup(hass, entry, ONE_CHILD_STATE)
    written = hass.states.get("sensor.ada_status")
    expect(written is not None, "the sensor wrote a state")
    expect(set(written.attributes) <= set(ENTITY_STATUS_FIELDS), "the whitelist only")
    phases = {"idle", "offered", "answered", "unlocked", "locked_out", "expired"}
    expect(written.state in phases, "a workflow phase")
    button = platform_entities(hass, "button", entry.entry_id)[0]
    asyncio.run(button._async_press_action())  # noqa: SLF001  # core's final press path
    after = hass.states.get("sensor.ada_status")
    expect(after.attributes["challenge_issued_at"] is not None, "the due-window facts appeared")
    expect(set(after.attributes) <= set(ENTITY_STATUS_FIELDS), "still only the whitelist")
    ids = _ids(hass.data[DOMAIN][entry.entry_id].state)
    expect(_names_no_id(str(after.attributes), ids), "no challenge/task id in the attributes")


def test_press_offers_through_the_service() -> None:
    """A press reaches the offer service with exactly the action's keys."""
    hass = HomeAssistant()
    entry = with_children("ada")
    coordinator = setup(hass, entry, ONE_CHILD_STATE)
    expect(coordinator.state.challenges == (), "no challenge open yet")
    button = platform_entities(hass, "button", entry.entry_id)[0]
    asyncio.run(button._async_press_action())  # noqa: SLF001  # core's final press path
    calls = _calls(hass, SERVICE_OFFER_CHALLENGE)
    expect(len(calls) == 1, "the press called the offer service")
    expect(
        set(calls[-1]) == {CHILD_KEY, CONFIG_ENTRY_KEY},
        "the child and the entry address it",
    )
    expect(
        {CHILD_KEY, CONFIG_ENTRY_KEY} <= set(ACTION_FIELDS[SERVICE_OFFER_CHALLENGE]),
        "and the keys the platform uses are action fields",
    )
    expect(button.last_pressed is not None, "core's final path recorded the press")
    offered = [c for c in coordinator.state.challenges if c.child_id == "ada"]
    expect(len(offered) == 1, "the state holds the new challenge")


def test_knob_writes_through_the_service() -> None:
    """Turning the knob goes to the grade service; bad values are refused."""
    hass = HomeAssistant()
    entry = with_children("ada")
    coordinator = setup(hass, entry, ONE_CHILD_STATE)
    knob = platform_entities(hass, "number", entry.entry_id)[0]
    expect(knob.native_value == 3, "the knob started at the state's grade")
    asyncio.run(knob.async_set_native_value(float(MAX_GRADE - 3)))
    calls = _calls(hass, SERVICE_SET_CHILD_GRADE)
    expect(len(calls) == 1, "the turn called the grade service")
    expect(
        set(calls[-1]) == {CHILD_KEY, GRADE_KEY, CONFIG_ENTRY_KEY},
        "with the keys of that action",
    )
    expect(coordinator.state.children[0].grade == MAX_GRADE - 3, "the state was written")
    expect(knob.native_value == MAX_GRADE - 3, "the knob re-read the state")
    for bad in (float(MIN_GRADE - 1), float(MAX_GRADE + 1), 4.5):
        with pytest.raises(ServiceValidationError):
            asyncio.run(knob.async_set_native_value(bad))
    expect(len(_calls(hass, SERVICE_SET_CHILD_GRADE)) == 1, "a refused value calls nothing")


def test_entities_survive_a_reload() -> None:
    """A reload lands on the same entity ids, and no platform holds a double."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup(hass, entry, ONE_CHILD_STATE)
    first = entity_ids(hass, entry.entry_id)
    asyncio.run(async_unload_entry(hass, entry))
    expect(entity_ids(hass, entry.entry_id) == frozenset(), "unload forgot them for the entry")
    setup(hass, entry, ONE_CHILD_STATE)
    expect(entity_ids(hass, entry.entry_id) == first, "the reload re-uses the same ids")
    for domain in PLATFORMS:
        count = len(platform_entities(hass, domain, entry.entry_id))
        expect(count == 1, "and no platform kept two")


def test_unload_forgets_the_entities() -> None:
    """Unloading removes every entity, its written state and its platform slot."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup(hass, entry, ONE_CHILD_STATE)
    asyncio.run(async_unload_entry(hass, entry))
    expect(entity_ids(hass, entry.entry_id) == frozenset(), "the registry forgot the entities")
    expect(hass.states.entity_ids() == [], "and their states")
    for domain in PLATFORMS:
        count = len(platform_entities(hass, domain, entry.entry_id))
        expect(count == 0, "and no platform still owns one")


def test_an_exercise_gets_a_progress_sensor_per_child() -> None:
    """v0.17.2: one progress sensor per child and assignment; counts only."""
    hass = HomeAssistant()
    entry = with_children("ada")
    exercise = ConfigSubentry(
        data={"name": "Mathe", "source": "filter", "count": 1},
        subentry_type="exercise", title="Mathe", unique_id="uebung-mathe",
    )
    entry.subentries[exercise.subentry_id] = exercise
    assignment = ConfigSubentry(
        data={"exercise_id": "uebung-mathe", "child_id": "ada", "reward": "Eis",
              "pass_grade": 3},
        subentry_type="assignment", title="ada – uebung-mathe",
        unique_id="zuteilung-ada-uebung-mathe",
    )
    entry.subentries[assignment.subentry_id] = assignment
    setup(hass, entry)
    progress = [one for one in entity_ids(hass, entry.entry_id) if "mathe" in one]
    expect(len(progress) == 1 and progress[0].startswith("sensor.ada_"), f"{progress}")
    written = hass.states.get(progress[0])
    expect(written is not None and written.state == "not_started", f"{written}")
    expect(written.attributes.get("pass_grade") == 3, f"{written.attributes}")
    expect(written.attributes.get("reward") == "Eis", f"{written.attributes}")

"""
Tests for the catalog import of LernTausch (**AP57**).

The action menu offers one action that *seeds* an entry: a parent names the
categories of the catalog -- a Fach, a tag, a Klassenstufe, a Schulart -- and the
tasks the filter selects are laid down as ordinary ``task`` config subentries
(**Q3** of ``docs/WORKINGPLAN.md`` §6: the subentries stay the source of truth).
These tests drive the registered service the way the actions UI does, through the
fake ``hass.services`` registry of ``conftest.py`` with a ``Context`` that names
the calling account, so both halves of the surface are pinned at once: the
schema of the call, the rights gate and the write in
:mod:`custom_components.lerntausch.flow_catalog`.

What they pin:

* the filters are *category* filters -- the action has no field that names a task
  id (**Q12**: no free text for a reference), so a call cannot smuggle in a task
  the catalog does not have,
* an import writes one ``task`` subentry per catalog entry and one only: an id
  that is already configured is skipped and keeps its own payload, so a second
  import of the same Fach changes nothing and a hand-configured task is never
  replaced,
* the ids that were really written are what the action returns -- the caller
  learns what changed and not what was requested,
* the reload the import runs makes the new tasks part of ``State.tasks`` right
  away, and a reload that fails rolls the written subentries back,
* the dropdowns of the menu offer exactly the Faches, tags and Schularten the
  catalog groups by, in its own order, and both languages label every option --
  the menu and the catalog cannot drift apart (Q12: never a task id),
* an unknown Fach, tag or Schulart is refused with the user-facing
  :exc:`ServiceValidationError`, and so is a child calling the action: seeding
  the entry is the parent's decision.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
import yaml
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch import const
from custom_components.lerntausch.const import DOMAIN, MAX_GRADE, MIN_GRADE
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CATALOG_SUBJECTS,
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    SCHOOL_TYPES,
    TASK_SUBENTRY_TYPE,
    Child,
    State,
    catalog_for,
    catalog_id,
    catalog_subjects,
    catalog_topics,
    task_from_catalog,
    task_from_subentry,
)
from custom_components.lerntausch.services import (
    ACTION_FIELDS,
    SERVICE_IMPORT_CATALOG_TASKS,
    register_services,
)
from custom_components.lerntausch.storage import async_save_state

STATE = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
# The catalog ids of one Fach, in the catalog's own order (the filter's order is
# deterministic, so an import is reproducible).
MATH_IDS = ("math-7-4", "math-9-8", "math-6-7")
# One task of the catalog a parent configures by hand before importing: the
# import has to skip it and must not touch its payload.
OWN_DATA = {"kind": "math", "payload": {"question": "yours: 2 + 2 = ?", "target": 4}}


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


class _BrokenCoordinator(LernTauschCoordinator):
    """A coordinator whose reload fails: the stand-in for a broken storage layer."""

    async def async_update(self, entry: ConfigEntry | None = None) -> None:
        """Refuse the reload (the storage layer below the entry is gone)."""
        msg = "the reload of the entry failed"
        raise OSError(msg)


def _task_subentries(entry: ConfigEntry) -> list[ConfigSubentry]:
    """Return the ``task`` subentries of an entry (core's own view)."""
    return subentries_of(entry, TASK_SUBENTRY_TYPE)


def _setup(hass: HomeAssistant) -> tuple[ConfigEntry, LernTauschCoordinator]:
    """Store the state, register the accounts, one entry and every service."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    hass.auth.async_add_user(User("u-admin", name="Parent", is_admin=True))
    hass.auth.async_add_user(User("u-c1", name="Ada"))
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"name": "Ada", HA_USER_ID_KEY: "u-c1"},
            CHILD_SUBENTRY_TYPE,
            "Ada",
            unique_id="c1",
        ),
    )
    register_services(hass)
    return entry, coordinator


def _task_ids(entry: ConfigEntry) -> tuple[str, ...]:
    """Return the ``unique_id`` of every ``task`` subentry of an entry."""
    return tuple(
        str(subentry.unique_id) for subentry in subentries_of(entry, TASK_SUBENTRY_TYPE)
    )


def _call(hass: HomeAssistant, filters: dict[str, object]) -> list[str]:
    """Run the import action as the parent account and return what it wrote."""
    return asyncio.run(
        hass.services.async_call(
            DOMAIN,
            SERVICE_IMPORT_CATALOG_TASKS,
            filters,
            context=Context(user_id="u-admin"),
        )
    )


def test_the_action_offers_only_category_filters() -> None:
    """No field of the action names a task: the import stays a choice of content."""
    fields = ACTION_FIELDS[SERVICE_IMPORT_CATALOG_TASKS]
    expect(
        set(fields) == {"config_entry_id", "grade", "limit", "school_type", "subject", "topic"},
        "the filters are the categories of the catalog",
    )
    expect("task_id" not in fields, "a task id is no field of the action")
    expect("subject" in fields and "topic" in fields, "a Fach and a tag are offered")


def test_the_filter_selected_tasks_come_down_as_subentries() -> None:
    """One Fach with a cap lays exactly those tasks down, in the catalog's order."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    written = _call(hass, {"subject": "math", "limit": 3})
    expect(tuple(written) == MATH_IDS, "the filtered ids are the ones written")
    expect(_task_ids(entry) == MATH_IDS, "they became task subentries of the entry")
    for record in catalog_for(subject="math", limit=3):
        task = task_from_catalog(record)
        stored = [s for s in _task_subentries(entry) if s.unique_id == catalog_id(record)]
        expect(len(stored) == 1, "one subentry per catalog entry")
        expect(stored[0].title == task.payload["question"], "a task is titled by its question")


def test_an_imported_task_rereads_as_the_task_it_was_meant_to_be() -> None:
    """The subentry a catalog entry produces round-trips back to that entry."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    _call(hass, {"subject": "vocabulary"})
    for record in catalog_for(subject="vocabulary"):
        task = task_from_catalog(record)
        stored = [s for s in _task_subentries(entry) if s.unique_id == task.task_id]
        expect(len(stored) == 1, "the task is configured once")
        expect(
            task_from_subentry(stored[0].unique_id, stored[0].data) == task,
            "re-reading the subentry yields the catalog task again",
        )


def test_the_reload_makes_the_imported_tasks_visible() -> None:
    """The import's reload puts the tasks into ``State.tasks`` right away."""
    hass = HomeAssistant()
    entry, coordinator = _setup(hass)
    written = _call(hass, {"topic": "meer"})
    expect(tuple(written) == ("vocab-meer-1", "mc-meer-1"), "the tag selected two tasks")
    expect(
        tuple(task.task_id for task in coordinator.state.tasks) == tuple(written),
        "the coordinator sees the imported tasks",
    )
    expect(
        all(task.payload["question"] for task in coordinator.state.tasks),
        "the tasks carry their question",
    )


def test_an_already_configured_task_stays_untouched() -> None:
    """A task of the catalog configured by hand is skipped, payload and all."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(OWN_DATA, TASK_SUBENTRY_TYPE, "yours: 2 + 2 = ?", unique_id=MATH_IDS[0]),
    )
    written = _call(hass, {"subject": "math", "limit": 3})
    expect(written == ["math-9-8", "math-6-7"], "the configured id was skipped")
    expect(
        _task_ids(entry) == MATH_IDS,
        "the entry ends up with the same three tasks, no duplicate",
    )
    own = [s for s in _task_subentries(entry) if s.unique_id == MATH_IDS[0]]
    expect(dict(own[0].data) == OWN_DATA, "the hand-configured payload stayed")


def test_a_second_import_adds_nothing() -> None:
    """Importing the same Fach twice is a no-op, not a duplicate (core refuses one)."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    _call(hass, {"subject": "geography"})
    again = _call(hass, {"subject": "geography"})
    expect(again == [], "the second import wrote nothing")
    expect(
        len(_task_subentries(entry)) == len(catalog_for(subject="geography")),
        "no task came in twice",
    )


def test_an_unknown_filter_value_is_refused() -> None:
    """A Fach, tag or Schulart the catalog does not have is a user error (AP12)."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    for filters, note in (
        ({"subject": "algebra"}, "unknown subject"),
        ({"topic": "nostrat"}, "unknown topic"),
        ({"school_type": "montessori"}, "unknown school type"),
    ):
        with pytest.raises(ServiceValidationError, match=note):
            _call(hass, filters)
    expect(_task_ids(entry) == (), "nothing was written before the refusal")


def test_a_child_cannot_seed_the_entry() -> None:
    """Seeding the entry changes the configuration, so it is parent-only (AP31)."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    with pytest.raises(ServiceValidationError, match="requires the parent"):
        asyncio.run(
            hass.services.async_call(
                DOMAIN,
                SERVICE_IMPORT_CATALOG_TASKS,
                {"subject": "math"},
                context=Context(user_id="u-c1"),
            )
        )
    expect(_task_ids(entry) == (), "the refused import left the entry alone")


def test_a_failing_reload_rolls_the_import_back() -> None:
    """A task whose configuration the runtime never saw is worse than none."""
    hass = HomeAssistant()
    entry, _coordinator = _setup(hass)
    hass.data[DOMAIN]["eid"] = _BrokenCoordinator(hass)
    before = _task_ids(entry)
    with pytest.raises(ServiceValidationError, match="importing the catalog"):
        _call(hass, {"subject": "geography", "limit": 2})
    expect(_task_ids(entry) == before, "the written subentries came back off")


MENU = yaml.safe_load((Path(const.__file__).parent / "services.yaml").read_text())


def test_the_dropdowns_offer_exactly_the_catalogs_categories() -> None:
    """The menu's options and the catalog the filter reads are one and the same."""
    fields = MENU[SERVICE_IMPORT_CATALOG_TASKS]["fields"]
    wanted: dict[str, tuple[str, ...]] = {
        "subject": catalog_subjects(),
        "topic": catalog_topics(),
        "school_type": tuple(school_type.key for school_type in SCHOOL_TYPES),
    }
    for key, options_wanted in wanted.items():
        dropdown = fields[key]["selector"]["select"]
        options = dropdown["options"]
        expect(tuple(options) == options_wanted, f"{key} offers the catalog's own order")
        expect(isinstance(dropdown.get("translation_key"), str), f"{key} labels its options")
    for key in ("grade", "limit"):
        number = fields[key]["selector"]["number"]
        expect((number["min"], number["max"]) == (MIN_GRADE, MAX_GRADE), f"{key} spans the classes")
    expect(
        all("task_id" not in body for body in fields.values()),
        "no dropdown names a task id (Q12)",
    )
    for name in ("en", "de"):
        selector = json.loads(
            (Path(const.__file__).parent / "translations" / f"{name}.json").read_text()
        )["selector"]
        for key, translation_key in (
            ("subject", "catalog_subject"),
            ("topic", "catalog_topic"),
            ("school_type", "catalog_school_type"),
        ):
            options = fields[key]["selector"]["select"]["options"]
            labels = selector[translation_key]["options"]
            expect(set(labels) == set(options), f"every option of {key} is labelled in {name}")
        if name == "de":
            expect(
                selector["catalog_subject"]["options"]
                == {subject.key: subject.label for subject in CATALOG_SUBJECTS},
                "the German Fach labels are the catalog's own",
            )
            expect(
                selector["catalog_school_type"]["options"]
                == {school.key: school.label for school in SCHOOL_TYPES},
                "the Schulart labels are school.py's own",
            )

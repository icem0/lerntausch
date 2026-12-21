"""Tests for the LernTausch coordinator (AP07, options AP14, subentry AP15)."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime

import pytest
from conftest import freeze_now
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    MIN_GRADE,
    RULE_SUBENTRY_TYPE,
    Challenge,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    class_for_birth_year,
    generate_math_task,
)
from custom_components.lerntausch.storage import async_load_state, async_save_state
from custom_components.lerntausch.ws_registry import approver_ids

T0 = "2026-12-03T16:00:00"
T1 = "2026-12-03T16:01:00"
#: A birth year the class derivation accepts, and the class it gives today.
BIRTH_YEAR = 2016
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
    lockout_minutes=DEFAULT_LOCKOUT_MIN,
)
ORPHAN = Task(task_id="t-old", kind=TaskKind.VOCAB, payload={"question": "Old?", "word": "old"})
CONFIGURED = {"kind": "math", "payload": {"question": "7 - 3 = ?", "target": 4}}
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3),),
    tasks=(TASK,),
    rules=(RULE,),
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_new_seeds_children_from_entry() -> None:
    """First setup with an empty store seeds the entry's child names."""
    hass = HomeAssistant()
    coordinator = LernTauschCoordinator(hass)
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada", "Bo"]})
    asyncio.run(coordinator.async_new(entry))
    names = [child.name for child in coordinator.state.children]
    expect(names == ["Ada", "Bo"], "children seeded from entry names")


def test_update_reloads_stored_state() -> None:
    """``async_update`` pulls the authoritative state back from storage."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    expect(coordinator.state == STATE, "async_update reloads the stored state")


def test_the_notes_of_a_reload_are_there_when_the_state_is_reported() -> None:
    """A listener of the push seam sees the notes of the same transition."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    entry = ConfigEntry("eid", {"title": "Fam"})
    asyncio.run(hass.config_entries.async_add(entry))
    # A rule that names a task nobody configures is dropped -- and reported.
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"privilege": "garden", "task_ids": ["unknown-task"]},
            RULE_SUBENTRY_TYPE,
            "garden",
            unique_id="r1",
        ),
    )
    seen: list[tuple[str, ...]] = []
    coordinator.add_state_listener(lambda: seen.append(coordinator.repair_issues))
    asyncio.run(coordinator.async_update(entry))
    expect(seen, "the state was reported")
    expect(
        all(
            any("dropped_rule_without_known_tasks" in note for note in notes)
            for notes in seen
        ),
        f"the notes of the transition are there: {seen}",
    )


def test_request_challenge_unlocks() -> None:
    """A correct request offers a task, grades it and persists the unlock."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    challenge_id = asyncio.run(
        coordinator.async_request_challenge("c1", TASK.payload["target"], T0, seed=17)
    )
    expect(isinstance(challenge_id, str), "a challenge id is returned")
    expect(len(coordinator.state.results) == 1, "one result recorded")
    expect(coordinator.state.results[0].correct is True, "the recorded result is correct")
    child = coordinator.state.children[0]
    expect(child.privileges == (RULE.privilege,), "the rule privilege was unlocked")
    reloaded = asyncio.run(async_load_state(hass))
    expect(reloaded == coordinator.state, "the request persisted through storage")


def test_request_then_submit_across_calls() -> None:
    """A wrong request keeps the challenge open; a later submit answers it."""
    freeze_now(datetime(2026, 12, 3, 16, 1, tzinfo=UTC))
    try:
        hass = HomeAssistant()
        asyncio.run(async_save_state(hass, STATE))
        coordinator = LernTauschCoordinator(hass)
        asyncio.run(coordinator.async_update())
        wrong = TASK.payload["target"] + 1
        challenge_id = asyncio.run(
            coordinator.async_request_challenge("c1", wrong, T0, seed=17)
        )
        expect(coordinator.state.results == (), "no result after a still-open wrong attempt")
        open_here = [c for c in coordinator.state.challenges if c.challenge_id == challenge_id]
        expect(len(open_here) == 1, "the challenge is still open")
        expect(open_here[0].attempts_used == 1, "one attempt burned")
        asyncio.run(coordinator.async_submit_answer(challenge_id, TASK.payload["target"], T1))
        child = coordinator.state.children[0]
        expect(child.privileges == (RULE.privilege,), "the correct submit unlocked the privilege")
        expect(len(coordinator.state.results) == 1, "the result recorded on submit")
    finally:
        freeze_now(None)


def test_request_rejects_unknown_child() -> None:
    """Requesting for an unknown child surfaces the workflow error."""
    hass = HomeAssistant()
    coordinator = LernTauschCoordinator(hass)
    coordinator.state = STATE
    with pytest.raises(ValueError, match="unknown child_id"):
        asyncio.run(coordinator.async_request_challenge("missing", 0, T0, seed=17))


# --- AP15: the children come from the entry's config subentries ---------------


def enroll(
    hass: HomeAssistant,
    entry: ConfigEntry,
    child_id: str,
    name: str,
    *,
    birth_year: int | None = None,
    ha_user_id: str | None = None,
) -> ConfigSubentry:
    """Add one child subentry to an entry the way core's manager does."""
    subentry = ConfigSubentry(
        data={
            "name": name,
            "ha_user_id": ha_user_id,
            "birth_year": birth_year,
            "school_type": None,
        },
        subentry_type="child",
        title=name,
        unique_id=child_id,
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return subentry


def test_subentries_are_the_source_of_truth() -> None:
    """With child subentries the entry, not ``entry.data``, names the children (Q3)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ignored"]})
    enroll(hass, entry, "ada", "Ada", birth_year=BIRTH_YEAR)
    enroll(hass, entry, "bo", "Bo")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        tuple(child.child_id for child in coordinator.state.children) == ("ada", "bo"),
        "the subentry child ids are used",
    )
    expect(
        tuple(child.name for child in coordinator.state.children) == ("Ada", "Bo"),
        "the names come from the subentries, not from entry.data",
    )
    expect(coordinator.repair_issues == (), "nothing had to be repaired")


def test_the_class_follows_the_birth_year() -> None:
    """A configured birth year gives the class; the stored grade no longer wins."""
    hass = HomeAssistant()
    asyncio.run(
        async_save_state(
            hass,
            State(children=(Child(child_id="ada", name="Ada", grade=7),)),
        )
    )
    entry = ConfigEntry("eid")
    enroll(hass, entry, "ada", "Ada", birth_year=BIRTH_YEAR)
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        coordinator.state.children[0].grade == class_for_birth_year(BIRTH_YEAR, date.today()),
        "the class is the one the birth year gives",
    )
    second = HomeAssistant()
    unnamed = ConfigEntry("eid2")
    enroll(second, unnamed, "ada", "Ada")
    asyncio.run(
        async_save_state(
            second,
            State(children=(Child(child_id="ada", name="Ada", grade=7),)),
        )
    )
    other = LernTauschCoordinator(second)
    asyncio.run(other.async_new(unnamed))
    expect(other.state.children[0].grade == 7, "without a birth year the stored grade stays")


def test_a_child_without_a_birth_year_gets_the_default_class() -> None:
    """A new child whose subentry names no birth year starts in the lowest class."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid")
    enroll(hass, entry, "bo", "Bo")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        coordinator.state.children[0].grade == MIN_GRADE,
        "without a birth year the class falls back to the default",
    )
    expect(coordinator.state.children[0].birth_year is None, "no birth year is stored")
    expect(coordinator.state.children[0].school_type is None, "no school type is stored")


def test_runtime_data_survives_a_reconfigure() -> None:
    """A lockout and an unlocked privilege are kept for a still-configured child."""
    hass = HomeAssistant()
    asyncio.run(
        async_save_state(
            hass,
            State(
                children=(
                    Child(
                        child_id="ada",
                        name="Ada",
                        grade=5,
                        privileges=("garden",),
                        ha_user_id="user-1",
                        locked_until=T1,
                    ),
                )
            ),
        )
    )
    entry = ConfigEntry("eid")
    enroll(hass, entry, "ada", "Ada")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    child = coordinator.state.children[0]
    expect(child.locked_until == T1, "the lockout is runtime data, kept")
    expect(child.privileges == ("garden",), "the workflow's unlock survives the subentry")
    expect(child.ha_user_id == "user-1", "an account link stays when the form leaves it out")


def test_state_child_without_subentry_is_dropped() -> None:
    """A stored child nobody configures is dropped with its runtime data (rule 5)."""
    hass = HomeAssistant()
    asyncio.run(
        async_save_state(
            hass,
            State(
                children=(
                    Child(child_id="ada", name="Ada", grade=3),
                    Child(child_id="gone", name="Gone", grade=3),
                ),
                tasks=(TASK,),
                challenges=(
                    Challenge(
                        challenge_id="ch1",
                        child_id="gone",
                        task=TASK,
                        max_attempts=DEFAULT_MAX_ATTEMPTS,
                        expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
                        issued_at=T0,
                    ),
                ),
            )
        )
    )
    entry = ConfigEntry("eid")
    enroll(hass, entry, "ada", "Ada")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        tuple(child.child_id for child in coordinator.state.children) == ("ada",),
        "the orphan is dropped",
    )
    expect(coordinator.state.challenges == (), "its open challenge is pruned, too")
    dropped = list(coordinator.repair_issues)
    expect(
        any(issue.startswith("state_children_without_subentry") for issue in dropped),
        "the drop is reported",
    )
    reloaded = asyncio.run(async_load_state(hass))
    expect(reloaded == coordinator.state, "the pruned document is what is stored back")


def test_entry_without_subentries_keeps_the_stored_children() -> None:
    """An entry that configures no subentry leaves the document alone."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["NotSeeded"]})
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(coordinator.state == STATE, "the stored children stay authoritative")
    expect(coordinator.repair_issues == (), "nothing was reported")


def test_new_entry_seeds_from_subentries_only() -> None:
    """First setup with an empty store and subentries takes the subentry names."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada", "Bo"]})
    enroll(hass, entry, "ada", "Ada")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        tuple(child.child_id for child in coordinator.state.children) == ("ada",),
        "one seeded child",
    )
    reloaded = asyncio.run(async_load_state(hass))
    expect(reloaded == coordinator.state, "the seeded document was persisted")


# --- configured parents reach the rights registry ----------------------------


def parent_subentry(account: str) -> ConfigSubentry:
    """Return a ``parent`` subentry for ``account``."""
    return ConfigSubentry(
        data={
            "ha_user_id": account,
            "notify_service": None,
            "own_view": True,
        },
        subentry_type="parent",
        title=account,
        unique_id=account,
    )


def test_the_parent_subentries_name_the_parents() -> None:
    """The coordinator hands every configured parent account to the registry."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid")
    hass.config_entries.async_add_subentry(entry, parent_subentry("u-cem"))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(approver_ids(hass) == ("u-cem",), "the parent account is registered on setup")


def test_a_reload_replaces_the_parent_accounts() -> None:
    """A reload reads the parent subentries again -- an edited set takes effect."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid")
    hass.config_entries.async_add_subentry(entry, parent_subentry("u-cem"))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    edited = ConfigEntry("eid")
    hass.config_entries.async_add_subentry(edited, parent_subentry("u-ada"))
    asyncio.run(coordinator.async_update(edited))
    expect(approver_ids(hass) == ("u-ada",), "the edited parent set is registered")


def test_an_entry_without_parents_leaves_the_admins_in_charge() -> None:
    """No parent subentry means "admins only" -- the safe direction."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(approver_ids(hass) == (), "no non-admin parent account is registered")


def test_a_legacy_approver_option_grants_nothing() -> None:
    """Old ``options["approvers"]`` load safely but configure no parent."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", options={"approvers": ["u-cem"]})
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(approver_ids(hass) == (), "the removed option grants no parent role")
    expect("approvers" not in coordinator.options, "the legacy key is dropped")

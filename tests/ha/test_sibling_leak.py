"""
Tests for the sibling leak of AP35 (the findings F7, F8, F9 and F14).

**Between siblings data flows, and the card bypasses the rights check because
of it.** The four findings of this file are the four ways that happened:

* **F9** -- an entity attribute is visible to **every** browser user, so the
  shared snapshot of a child may not carry the person's data (name, class,
  school type) or the lockout time of another child;
* **F14** -- the child view of the WebSocket API was too narrow (id, kind,
  question), so the card fell back to the visible entity attributes, and a
  multiple-choice task was not answerable at all: the options were nowhere;
* **F7** -- the approver notes travelled through ``persistent_notification``,
  which **every** account may read. There is no such fallback any more: an
  entry notifies only the targets its subentries name, and never creates a
  persistent notification that every account could read;
* **F8** -- the child notes went to *every* ``notify.*`` service, so the
  children's tablet got the sibling's note.

Every test drives the real surfaces: the entity platform of the fake ``hass``
for the attributes, the fake websocket registry for the views and the real
service registry for the notifications.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime
from itertools import count
from typing import TYPE_CHECKING

from conftest import freeze_now
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import (
    async_setup,
    async_setup_entry,
)
from custom_components.lerntausch.const import (
    DOMAIN,
    NOTIFY_DOMAIN,
    NOTIFY_TAG_PREFIX,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_SUBMIT_ANSWER,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    State,
    Task,
    TaskKind,
    generate_math_task,
)
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_GET_STATE,
    CMD_OFFER_CHALLENGE,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import ENTITY_STATUS_FIELDS

if TYPE_CHECKING:  # pragma: no cover - the annotations only
    from collections.abc import Mapping

T0 = "2026-12-03T16:00:00"
FUTURE = "2027-01-01T00:00:00"

MATH_TASK = generate_math_task(3, seed=17)
MC_TASK = Task(
    task_id="mc-sky",
    kind=TaskKind.MC,
    payload={
        "question": "Which color is the sky?",
        "options": ["blue", "green"],
        # The right option is the *second* one: a child view that named the
        # index would be visible in the order of the options.
        "correct": 1,
    },
)
VOCAB_TASK = Task(
    task_id="vocab-apple",
    kind=TaskKind.VOCAB,
    payload={"question": "Wie sagt du apple?", "word": "Apfel", "answers": ["Apfel"]},
)

# Two siblings with a different class and a different school: the data of one
# must never show up in the view of the other.
ADA = Child(
    child_id="ada",
    name="Ada",
    grade=3,
    ha_user_id="u-ada",
    school_type="mittelschule",
)
BO = Child(
    child_id="bo",
    name="Bo",
    grade=5,
    ha_user_id="u-bo",
    school_type="gymnasium",
)
LOCKED_BO = Child(
    child_id="bo",
    name="Bo",
    grade=5,
    ha_user_id="u-bo",
    school_type="gymnasium",
    locked_until=FUTURE,
)

ADMIN = User("u-admin", name="Admin User", is_admin=True)
ADA_USER = User("u-ada", name="Ada")
BO_USER = User("u-bo", name="Bo")

#: The keys a task payload may carry that name or identify the answer.
ANSWER_KEYS = ("target", "expected", "operands", "operator", "correct", "answers", "word")

_MESSAGE_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def with_children(
    *child_ids: str,
    notify: Mapping[str, str] | None = None,
    parents: Mapping[str, str] | None = None,
) -> ConfigEntry:
    """Return an entry declaring one child subentry per id, with notify targets."""
    entry = ConfigEntry("eid", {"title": "Family"})
    # A real entry gets its domain from the config flow; the forward resolves a
    # platform through it, so a hand-built entry names the integration.
    entry.domain = DOMAIN
    for child_id in child_ids:
        data: dict[str, object] = {
            "name": child_id.title(),
            "ha_user_id": None,
            "birth_year": None,
            "school_type": None,
        }
        target = (notify or {}).get(child_id)
        if target is not None:
            data["notify_service"] = target
        subentry = ConfigSubentry(
            data=data,
            subentry_type="child",
            title=child_id.title(),
            unique_id=child_id,
        )
        entry.subentries[subentry.subentry_id] = subentry
    for parent_id, parent_target in (parents or {}).items():
        subentry = ConfigSubentry(
            data={
                "ha_user_id": f"user-{parent_id}",
                "notify_service": parent_target,
                "own_view": True,
            },
            subentry_type="parent",
            title=parent_id.title(),
            unique_id=parent_id,
        )
        entry.subentries[subentry.subentry_id] = subentry
    return entry


def setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    stored: State | None = None,
) -> LernTauschCoordinator:
    """Register the entry, store ``stored`` and run the entrypoints."""
    asyncio.run(hass.config_entries.async_add(entry))
    if stored is not None:
        asyncio.run(async_save_state(hass, stored))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    return hass.data[DOMAIN][entry.entry_id]


def setup_ws(hass: HomeAssistant, entry: ConfigEntry, state: State) -> LernTauschCoordinator:
    """Store ``state``, register the entry, the services and the WS commands."""
    asyncio.run(hass.config_entries.async_add(entry))
    asyncio.run(async_save_state(hass, state))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    register_commands(hass)
    return coordinator


def _ws(hass: HomeAssistant, user: User | None, command: str, **fields: object) -> object:
    """Dispatch a websocket message over a connection authenticated as ``user``."""
    msg: dict[str, object] = {"id": next(_MESSAGE_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _sidebar(hass: HomeAssistant, entry_id: str) -> dict[str, str]:
    """Return one entry's persistent notifications, id to message."""
    prefix = f"{NOTIFY_TAG_PREFIX}_"
    return {
        notification_id: notification["message"]
        for notification_id, notification in hass.data.get("persistent_notification", {}).items()
        if notification_id.startswith(f"{prefix}{entry_id}_")
    }


def _notify_calls(hass: HomeAssistant) -> list[tuple[str, dict[str, object]]]:
    """Return every recorded call of the notify domain as ``(service, data)``."""
    return [
        (name, data)
        for domain, name, data in hass.services.calls()
        if domain == NOTIFY_DOMAIN
    ]


# --------------------------------------------------------------------------- F9


def test_the_entity_attribute_carries_no_person_data() -> None:
    """The shared snapshot names no child, no class, no school and no lockout time."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup_entry(hass, entry)
    for entity_id in ("sensor.ada_status", "sensor.bo_status"):
        written = hass.states.get(entity_id)
        expect(written is not None, "the sensor wrote a state")
        for forbidden in ("child_id", "child_name", "grade", "school_type", "locked_until"):
            expect(
                forbidden not in written.attributes,
                f"{entity_id} carries no {forbidden}",
            )
        expect(
            set(written.attributes) == set(ENTITY_STATUS_FIELDS),
            f"{entity_id} carries the workflow facts only",
        )


def test_the_entity_attribute_still_shows_the_workflow() -> None:
    """What a child may see about the rotation stays in the snapshot."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup_entry(hass, entry)
    written = hass.states.get("sensor.ada_status")
    expect(written is not None, "the sensor wrote a state")
    expect(written.state == "idle", "the phase is the state of the sensor")
    expect(written.attributes["phase"] == "idle", "and an attribute as well")
    expect(written.attributes["locked"] is False, "the lockout state is there")
    expect(written.attributes["attempts_used"] is None, "no attempt is running")


def test_the_person_data_is_in_the_rights_filtered_view() -> None:
    """The child's own class and school type come from the WebSocket view."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup_ws(hass, entry, State(children=(ADA, BO), tasks=(MATH_TASK,)))
    payload = _ws(hass, ADA_USER, CMD_GET_STATE)
    status = payload["status"]  # type: ignore[index]
    expect(status["child_name"] == "Ada", "the child sees their own name")
    expect(status["grade"] == 3, "and their own class")
    expect(status["school_type"] == "mittelschule", "and their own school type")
    text = json.dumps(payload)
    expect("Bo" not in text, "the sibling's name is nowhere")
    expect("gymnasium" not in text, "nor the sibling's school type")
    expect('"grade": 5' not in text, "nor the sibling's class")


# -------------------------------------------------------------------------- F14


def test_the_child_view_carries_the_own_status() -> None:
    """The child view knows phase, attempts, budget, due date and lockout."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup_ws(hass, entry, State(children=(ADA,), tasks=(MATH_TASK,)))
    _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="ada")
    payload = _ws(hass, ADA_USER, CMD_GET_STATE)
    status = payload["status"]  # type: ignore[index]
    expect(status["phase"] == "offered", "the phase is there")
    expect(status["attempts_used"] == 0, "the attempts are there")
    expect(status["max_attempts"] == 2, "the attempt budget is there")
    expect(status["challenge_due_at"] is not None, "the due date is there")
    expect(status["locked"] is False, "the lockout state is there")


def test_the_child_view_carries_the_mc_options_without_the_answer() -> None:
    """A multiple-choice task is answerable: the options are in the child view."""
    hass = HomeAssistant()
    entry = with_children("ada")
    setup_ws(hass, entry, State(children=(ADA,), tasks=(MC_TASK,)))
    _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="ada")
    payload = _ws(hass, ADA_USER, CMD_GET_STATE)
    challenges = payload["open_challenges"]  # type: ignore[index]
    expect(len(challenges) == 1, "one open challenge")
    expect(challenges[0]["options"] == ["blue", "green"], "the options are there")
    text = json.dumps(payload)
    expect('"correct"' not in text, "the right option is not named")
    expect('"correct":' not in text, "nor its index")


def test_the_child_view_carries_no_answer_field() -> None:
    """No answer-carrying key of any task kind reaches the child view."""
    for task in (MATH_TASK, MC_TASK, VOCAB_TASK):
        hass = HomeAssistant()
        entry = with_children("ada")
        setup_ws(hass, entry, State(children=(ADA,), tasks=(task,)))
        _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="ada")
        payload = _ws(hass, ADA_USER, CMD_GET_STATE)
        text = json.dumps(payload)
        for key in ANSWER_KEYS:
            expect(f'"{key}"' not in text, f"no {key} field leaks to a child")
        expect('"task_id"' not in text, "the task id (encodes the answer) never leaks")


# -------------------------------------------------------------------------- F7


def test_no_persistent_notification_for_results() -> None:
    """No account gets a sidebar note for a result -- the entry notifies only its own targets."""
    freeze_now(datetime(2026, 12, 3, 16, 0, tzinfo=UTC))
    try:
        hass = HomeAssistant()
        entry = with_children("ada", "bo")
        coordinator = setup_entry(hass, entry)
        challenge_id = asyncio.run(
            hass.services.async_call(
                DOMAIN,
                SERVICE_OFFER_CHALLENGE,
                {"child_id": "ada", "now": T0, "config_entry_id": entry.entry_id},
                blocking=True,
            )
        )
        # Two wrong answers exhaust the attempt budget: the second one is graded.
        for _ in range(2):
            asyncio.run(
                hass.services.async_call(
                    DOMAIN,
                    SERVICE_SUBMIT_ANSWER,
                    {
                        "challenge_id": challenge_id,
                        "answer": 999999,
                        "now": T0,
                        "config_entry_id": entry.entry_id,
                    },
                    blocking=True,
                )
            )
        expect(coordinator.state.results, "the outcome is in the state")
        sidebar = _sidebar(hass, entry.entry_id)
        expect(
            sidebar == {},
            "no persistent notification was created for any account",
        )
    finally:
        freeze_now(None)


def test_no_persistent_notification_for_lockout() -> None:
    """A running lockout creates no sidebar note for anyone."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup_entry(hass, entry)
    coordinator = hass.data[DOMAIN][entry.entry_id]
    coordinator.state = replace(coordinator.state, children=(ADA, LOCKED_BO))
    sidebar = _sidebar(hass, entry.entry_id)
    expect(
        sidebar == {},
        "no persistent notification was created for any account",
    )


def test_the_approver_details_are_in_the_rights_filtered_parent_view() -> None:
    """The parent sees the outcome and the lockout in the WebSocket view."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup_ws(hass, entry, State(children=(ADA, LOCKED_BO), tasks=(MATH_TASK,)))
    payload = _ws(hass, ADMIN, CMD_GET_STATE)
    text = json.dumps(payload)
    expect("locked_until" in text, "the lockout is in the parent's view")
    expect("2027-01-01" in text, "with its end time")
    expect("repair_issues" in payload, "the repair notes are in the parent's view")


# -------------------------------------------------------------------------- F8


def test_a_child_note_reaches_only_its_own_target() -> None:
    """A child's note goes to the target of that child -- and to nobody else."""
    hass = HomeAssistant()
    delivered: list[tuple[str, dict[str, object]]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    for name in ("mobile_app_ada", "notify_tablet"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    entry = with_children(
        "ada",
        "bo",
        notify={"ada": "notify.mobile_app_ada", "bo": "notify_tablet"},
    )
    setup_entry(hass, entry)
    calls = _notify_calls(hass)
    expect(len(calls) == 2, "one note per child")
    targets = {name for name, _ in calls}
    expect(targets == {"mobile_app_ada", "notify_tablet"}, "each note went to its own target")
    for _, data in calls:
        message = str(data["message"])
        expect("Ada" in message or "Bo" in message, "the note names its own child")
        expect(not ("Ada" in message and "Bo" in message), "and never the sibling")


def test_without_a_configured_target_no_child_note_is_sent() -> None:
    """Without a target of its own, a child's note reaches no notify service."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    for name in ("notify_home", "notify_browser"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    entry = with_children("ada", "bo")
    setup_entry(hass, entry)
    expect(delivered == [], "no note reaches the shared notify services")
    expect(_notify_calls(hass) == [], "and no service was called at all")


def test_the_note_of_a_child_carries_no_data_of_the_sibling() -> None:
    """The payload of a child's note holds that child's facts only."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    hass.services.async_register(NOTIFY_DOMAIN, "notify_tablet", deliver)
    entry = with_children("ada", "bo", notify={"ada": "notify_tablet"})
    setup_entry(hass, entry)
    expect(len(delivered) == 1, "only the child with a target gets a note")
    note = delivered[0]
    expect("Bo" not in str(note["message"]), "the note names no sibling")
    expect("Bo" not in str(note["title"]), "nor in the title")
    expect("Bo" not in json.dumps(note["data"]), "nor in the payload")


def test_the_shared_notification_store_is_no_child_target() -> None:
    """``notify.persistent_notification`` is read by every account (AP35/F7)."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", deliver)
    entry = with_children("ada", notify={"ada": "notify.persistent_notification"})
    setup_entry(hass, entry)
    expect(delivered == [], "the shared store is no target of a child")
    expect(_notify_calls(hass) == [], "and no service was called")


def _shared_store_receives_nothing(target: str) -> None:
    """Set an entry up whose parent's target is the shared store and report it."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", deliver)
    entry = with_children("bo", parents={"mum": target})
    # The locked child is the news the parents hear about: the note would go
    # out at the setup -- into the store of every account.
    setup_entry(hass, entry, State(children=(LOCKED_BO,)))
    expect(delivered == [], f"the shared store is no target of a parent ({target})")
    expect(_notify_calls(hass) == [], f"and no service was called ({target})")


def test_the_shared_notification_store_is_no_parent_target() -> None:
    """The parent's target is checked **normalised** -- the prefix changes nothing."""
    _shared_store_receives_nothing("persistent_notification")
    _shared_store_receives_nothing("notify.persistent_notification")


def test_a_shared_target_is_reported_as_a_repair_note() -> None:
    """The parent sees why the note stays out."""
    hass = HomeAssistant()
    entry = with_children("bo", parents={"mum": "notify.persistent_notification"})
    coordinator = setup_entry(hass, entry, State(children=(LOCKED_BO,)))
    expect(
        any("notify_target_shared_service" in one for one in coordinator.repair_issues),
        f"the shared target is reported: {coordinator.repair_issues}",
    )

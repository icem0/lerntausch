"""
Tests for the actionable notifications of one entry (AP17, AP35).

Two delivery shapes, and this file drives both of them through the fake ``hass``:
the **approver-facing** note is a core persistent notification, pushed by the
notifier that hangs on the coordinator's push seam -- so *every* state
assignment, the ones of the AP12 services and the AP13 WebSocket handlers
included, re-places it by tag and dismisses it when there is nothing to report.
Since AP35 (F7) that note carries a **generic** text only: core registers
``persistent_notification/subscribe`` without an admin gate, so every account --
a child included -- may read it. The approver information is on the
rights-filtered WebSocket view instead.

The **child-facing** kinds go through the notify service the **child's own**
config subentry names (``notify_service``, AP35/F8): the services of the notify
domain are shared by every device of the house, so a note that went to all of
them would put the sibling's note on the children's tablet.

What both halves must never do is name a task, a challenge or an answer: an AP02
``task_id`` is a slug of its operands, so it *is* the answer, and a notify target
reaches a child's browser (``docs/entities_notifications.md`` §5).
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import probatio
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import (
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.lerntausch.const import (
    DOMAIN,
    NOTIFICATION_KINDS,
    NOTIFICATION_KINDS_APPROVER,
    NOTIFY_DOMAIN,
    NOTIFY_TAG_PREFIX,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_RESET_LOCKOUT,
    SERVICE_SUBMIT_ANSWER,
)
from custom_components.lerntausch.logic import Child, Rule, State, generate_math_task
from custom_components.lerntausch.notify_helper import (
    CHILD_FACING_KINDS,
    PN_DOMAIN,
    TAG_SEPARATOR,
    approver_note,
    child_facing_notes,
    dismiss_entry_notifications,
    notification_tag,
    push_child_notifications,
)
from custom_components.lerntausch.storage import async_load_state, async_save_state
from custom_components.lerntausch.ws_payload_filter import ENTITY_STATUS_FIELDS

if TYPE_CHECKING:
    from custom_components.lerntausch.coordinator import LernTauschCoordinator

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
CHILDREN = (Child(child_id="ada", name="Ada", grade=3), Child(child_id="bo", name="Bo", grade=5))
LOCKED = (CHILDREN[0], Child(child_id="bo", name="Bo", grade=5, locked_until=FUTURE))
STATE = State(children=CHILDREN, tasks=(TASK,), rules=(RULE,))
LOCKED_STATE = State(children=LOCKED, tasks=(TASK,), rules=(RULE,))
# The state of an entry that declares one child subentry only: AP16 drops a stored
# child that has no subentry and records that as a repair note, which would otherwise
# add a notification to the tests of a one-child entry.
ONE_CHILD_STATE = State(children=CHILDREN[:1], tasks=(TASK,), rules=(RULE,))

# What a notification may add on top of the whitelist of ``entity_status_view``:
# the handles a target needs to replace its own notification -- ``notification_id``
# is the one core's ``notify.persistent_notification`` handler reads back and re-
# uses (``components/notify/services.py``:42), which is what keeps one note per kind
# and child instead of one per push.
NOTE_FIELDS: frozenset[str] = frozenset(ENTITY_STATUS_FIELDS) | {
    "notification_id",
    "tag",
    "kind",
    "status",
}


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def with_children(*child_ids: str, notify: dict[str, str] | None = None) -> ConfigEntry:
    """Return an entry of this integration declaring one child subentry per id."""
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
    return entry


def setup(hass: HomeAssistant, entry: ConfigEntry, stored: State = STATE) -> LernTauschCoordinator:
    """Store ``stored``, run the entrypoints and return the entry's coordinator."""
    asyncio.run(hass.config_entries.async_add(entry))
    asyncio.run(async_save_state(hass, stored))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    return hass.data[DOMAIN][entry.entry_id]


def _calls(hass: HomeAssistant, name: str) -> list[dict[str, object]]:
    """Return the call data of every recorded call of one LernTausch service."""
    return [
        data for domain, known, data in hass.services.calls() if (domain, known) == (DOMAIN, name)
    ]


def _sidebar(hass: HomeAssistant, entry_id: str) -> dict[str, str]:
    """Return one entry's notifications on the approver's sidebar, id to message."""
    prefix = f"{NOTIFY_TAG_PREFIX}{TAG_SEPARATOR}{entry_id}{TAG_SEPARATOR}"
    return {
        notification_id: notification["message"]
        for notification_id, notification in hass.data.get(PN_DOMAIN, {}).items()
        if notification_id.startswith(prefix)
    }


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
    direction: a notification naming one (``_names_no_id`` above).
    """
    for challenge in coordinator.state.challenges:
        if challenge.challenge_id == challenge_id:
            return challenge.task.payload["target"]
    msg = f"no challenge {challenge_id!r} is open"
    raise KeyError(msg)


def test_the_two_halves_of_the_kinds_are_disjoint() -> None:
    """Every kind is rendered by exactly one of the two delivery shapes."""
    approver = set(NOTIFICATION_KINDS_APPROVER)
    child_facing = set(CHILD_FACING_KINDS)
    expect(approver | child_facing == set(NOTIFICATION_KINDS), "every kind is rendered")
    expect(not approver & child_facing, "and none of them both")


def test_approver_notifications_are_pushed_on_the_seam() -> None:
    """A lockout shows up on the sidebar and the reset dismisses it."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup(hass, entry, LOCKED_STATE)
    tag = notification_tag(entry.entry_id, "approver")
    expect(tag in _sidebar(hass, entry.entry_id), "the approver is pointed at the card")
    asyncio.run(
        hass.services.async_call(
            DOMAIN,
            SERVICE_RESET_LOCKOUT,
            {"child_id": "bo", "now": T0},
            blocking=True,
        )
    )
    expect(tag not in _sidebar(hass, entry.entry_id), "the transition dismissed it")


def test_the_approver_note_is_generic() -> None:
    """The note of the sidebar names no child, no outcome and no attempt count."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    coordinator = setup(hass, entry, LOCKED_STATE)
    note = approver_note(coordinator.state, entry.entry_id, coordinator.clock(), ())
    expect(note is not None, "there is something to report")
    expect("Bo" not in note["message"], "the note names no child")
    expect("Bo" not in note["title"], "nor in the title")
    expect(note["data"] == {}, "and it carries no data at all")
    expect("bo" not in note["tag"], "the tag names no child either")


def test_a_sidebar_never_grows() -> None:
    """Two graded challenges of one child leave one note on the sidebar."""
    hass = HomeAssistant()
    entry = with_children("ada")
    coordinator = setup(hass, entry, ONE_CHILD_STATE)
    for _ in range(2):
        challenge_id = asyncio.run(
            hass.services.async_call(
                DOMAIN,
                SERVICE_OFFER_CHALLENGE,
                {"child_id": "ada", "now": T0, "config_entry_id": entry.entry_id},
                blocking=True,
            )
        )
        asyncio.run(
            hass.services.async_call(
                DOMAIN,
                SERVICE_SUBMIT_ANSWER,
                {
                    "challenge_id": challenge_id,
                    "answer": answer_of(coordinator, challenge_id),
                    "now": T1,
                    "config_entry_id": entry.entry_id,
                },
                blocking=True,
            )
        )
    sidebar = _sidebar(hass, entry.entry_id)
    expect(len(sidebar) == 1, "one note, re-placed")
    expect(len(coordinator.state.results) == 2, "while both outcomes are in the state")


def test_notification_payloads_carry_no_answer() -> None:
    """Neither half of the notes names a task, a challenge or an answer."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    coordinator = setup(hass, entry, LOCKED_STATE)
    challenge_id = asyncio.run(
        hass.services.async_call(
            DOMAIN,
            SERVICE_OFFER_CHALLENGE,
            {"child_id": "ada", "now": T0, "config_entry_id": entry.entry_id},
            blocking=True,
        )
    )
    asyncio.run(
        hass.services.async_call(
            DOMAIN,
            SERVICE_SUBMIT_ANSWER,
            {
                "challenge_id": challenge_id,
                "answer": answer_of(coordinator, challenge_id),
                "now": T1,
                "config_entry_id": entry.entry_id,
            },
            blocking=True,
        )
    )
    now = coordinator.clock()
    note = approver_note(coordinator.state, entry.entry_id, now, coordinator.repair_issues)
    notes = (note,) if note is not None else ()
    child_notes = child_facing_notes(coordinator.state, entry.entry_id, now)
    expect(
        {one["kind"] for one in notes} <= set(NOTIFICATION_KINDS_APPROVER),
        "the approver half renders approver kinds only",
    )
    kinds = {one["kind"] for one in child_notes}
    expect(not kinds & set(NOTIFICATION_KINDS_APPROVER), "a child-facing note never does")
    ids = _ids(coordinator.state)
    for one in (*notes, *child_notes):
        expect(set(one["data"]) <= NOTE_FIELDS, "only the whitelisted keys")
        expect(_names_no_id(one["message"], ids), "the message names no id")
        expect(_names_no_id(one["title"], ids), "nor does the title")
        tagged = {notification_tag(entry.entry_id, one["kind"])}
        tagged |= {notification_tag(entry.entry_id, one["kind"], child.child_id)
                  for child in coordinator.state.children}
        expect(one["tag"] in tagged, "tagged by entry, kind and that child")


def test_child_facing_notes_reach_their_own_target() -> None:
    """The child half goes to the notify target the child configures."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    for name in ("notify_home", "notify_tablet"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    entry = with_children(
        "ada",
        "bo",
        notify={"ada": "notify_home", "bo": "notify_tablet"},
    )
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    notes = child_facing_notes(coordinator.state, entry.entry_id, now)
    expect(
        [one["kind"] for one in notes] == ["offer"],
        "the unlocked child can act, the locked one gets no note",
    )
    pushed_by_setup = len(delivered)
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, now))
    expect(tags == tuple(one["tag"] for one in notes), "one tag per note")
    expect(len(delivered) - pushed_by_setup == len(tags), "every note reached a target")
    expect(
        {service for _, service in _notify_calls(hass)} == {"notify_home"},
        "and the only target called is the one of the child that has a note",
    )
    payload = delivered[-1]
    expect(payload["data"]["tag"] == tags[-1], "the handle travels with the note")
    expect(set(payload["data"]) <= NOTE_FIELDS, "and it stays whitelisted")
    expect(
        payload["data"]["notification_id"] == tags[-1],
        "and core's own dedup key is the tag, so the note is re-placed",
    )


def _notify_calls(hass: HomeAssistant) -> list[tuple[str, str]]:
    """Return every recorded call of the notify domain as ``(domain, name)``."""
    return [(domain, name) for domain, name, _ in hass.services.calls() if domain == NOTIFY_DOMAIN]


def test_a_notify_service_that_rejects_the_note_is_not_called() -> None:
    """Core's entity-service half of the notify domain is skipped, not crashed."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    def needs_target(call_data: dict[str, object]) -> dict[str, object]:
        """Stand in for core's entity-service schema (``notify.send_message``)."""
        if "data" in call_data or "entity_id" not in call_data:
            msg = "not a valid option at 'data'"
            raise probatio.Invalid(msg)
        return call_data

    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", deliver)
    hass.services.async_register(NOTIFY_DOMAIN, "send_message", deliver, needs_target)
    entry = with_children("ada", "bo", notify={"ada": "send_message"})
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, now))
    expect(tags == (), "the service that rejects the note takes nothing")
    expect(_notify_calls(hass) == [], "and no service was called at all")
    expect(delivered == [], "so no target received anything")


def test_a_note_no_notify_service_can_show_is_not_reported() -> None:
    """A domain of rejecting services alone pushes nothing, so nothing is claimed."""
    hass = HomeAssistant()

    def reject(call_data: dict[str, object]) -> dict[str, object]:
        """Stand in for a service that takes neither the note nor a bare message."""
        msg = "not a valid option"
        raise probatio.Invalid(msg)

    hass.services.async_register(NOTIFY_DOMAIN, "send_message", reject, reject)
    entry = with_children("ada", notify={"ada": "send_message"})
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, now))
    expect(tags == (), "no service took the note, so no tag is claimed")
    expect(_notify_calls(hass) == [], "and none was called, not even by the entry's setup")


def test_unload_leaves_no_notifications_behind() -> None:
    """Unloading dismisses this entry's notes and drops its listener."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    coordinator = setup(hass, entry, LOCKED_STATE)
    tag = notification_tag(entry.entry_id, "approver")
    expect(tag in _sidebar(hass, entry.entry_id), "the approver is pointed at the card")
    asyncio.run(async_unload_entry(hass, entry))
    expect(_sidebar(hass, entry.entry_id) == {}, "unload dismissed this entry's notes")
    expect(dismiss_entry_notifications(hass, entry.entry_id) == (), "nothing was left to dismiss")
    expect(asyncio.run(async_load_state(hass)) == coordinator.state, "the state was saved")
    coordinator.state = LOCKED_STATE
    expect(_sidebar(hass, entry.entry_id) == {}, "and a listener no longer re-creates one")

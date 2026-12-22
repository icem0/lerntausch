"""
Tests for the actionable notifications of one entry (AP17, AP35).

The **child-facing** kinds go through the notify service the **child's own**
config subentry names (``notify_service``, AP35/F8): the services of the notify
domain are shared by every device of the house, so a note that went to all of
them would put the sibling's note on the children's tablet.

Since AP56 (**Q15**'s matrix) the **parent-facing** kinds
(``answered``, ``approval``, ``expired``, ``lockout``) go to the notify target of
the entry's ``parent`` subentries (AP55), with **generic** texts, and both halves
are gated by the matrix switches and the two Ruhefenster of the entry's options --
which suppress the **delivery** only, never a step of the workflow.

There is **no persistent-notification fallback**: an entry whose parents have no
target gets no note at all -- better no message than one to the whole household.
An account that no subentry configures is never notified.

What both halves must never do is name a task, a challenge or an answer: an AP02
``task_id`` is a slug of its operands, so it *is* the answer, and a notify target
reaches a child's browser (``docs/entities_notifications.md`` §5).
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from string import Formatter
from typing import TYPE_CHECKING

import probatio
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.persistent_notification import async_create
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import (
    async_setup,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.lerntausch.const import (
    DOMAIN,
    NOTIFICATION_KINDS,
    NOTIFICATION_KINDS_CHILD,
    NOTIFICATION_KINDS_EXERCISE,
    NOTIFICATION_KINDS_PARENT,
    NOTIFY_DOMAIN,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_SUBMIT_ANSWER,
)
from custom_components.lerntausch.logic import (
    Approval,
    Child,
    Rule,
    State,
    TaskResult,
    generate_math_task,
)
from custom_components.lerntausch.logic.options import notify_allowed
from custom_components.lerntausch.notify.delivery import (
    CHILD_FACING_KINDS,
    child_facing_notes,
    notification_tag,
    parent_facing_notes,
    push_approval_notifications,
    push_child_notifications,
    push_parent_notifications,
)
from custom_components.lerntausch.notify.exercises import push_exercise_notifications
from custom_components.lerntausch.storage import async_load_state, async_save_state
from custom_components.lerntausch.texts import clock_time, texts_for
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


def with_children(
    *child_ids: str,
    notify: dict[str, str] | None = None,
    options: dict[str, object] | None = None,
    parents: dict[str, str] | None = None,
) -> ConfigEntry:
    """
    Return an entry of this integration declaring one child subentry per id.

    ``options`` are the entry's options -- since AP56 the tests name the matrix
    switches and a Ruhefenster there, the place **Q15**'s knobs live in, exactly
    as the Options flow writes them. ``parents`` gives one ``parent`` subentry
    per key (AP55), whose value is that parent's own notify target -- the second
    recipient half of **Q15**'s " Eltern (eigenes Ziel, ...)".
    """
    entry = ConfigEntry("eid", {"title": "Family"}, options or {})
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


def test_the_three_groups_of_the_kinds_are_disjoint() -> None:
    """Every kind is rendered by exactly one of the delivery shapes."""
    exercise = set(NOTIFICATION_KINDS_EXERCISE)
    child_facing = set(CHILD_FACING_KINDS)
    parent_facing = set(NOTIFICATION_KINDS_PARENT)
    expect(
        child_facing == set(NOTIFICATION_KINDS_CHILD),
        "the child half is the child group of the const",
    )
    expect(
        child_facing | parent_facing | exercise == set(NOTIFICATION_KINDS),
        "every kind is rendered",
    )
    expect(not child_facing & parent_facing, "the child half and the parent half")
    expect(not exercise & (child_facing | parent_facing), "the exercise notes")


def test_a_parent_is_told_about_the_rotation() -> None:
    """The parent half goes to the notify target of the parent subentry."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    for name in ("notify_home", "parent_home"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    entry = with_children(
        "ada",
        "bo",
        notify={"ada": "notify_home"},
        parents={"pap": "parent_home"},
    )
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    notes = parent_facing_notes(coordinator.state, entry.entry_id, now, (), texts_for(hass))
    expect(
        [one["kind"] for one in notes] == ["lockout"],
        "a locked child is worth the lockout note; nothing waits for approval",
    )
    for one in notes:
        expect("Bo" not in one["message"], "and neither names the child")
        expect(one["child_id"] is None, "nor is it attached to one")
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, now))
    called = {service for _, service in _notify_calls(hass)}
    expect(
        called == {"notify_home", "parent_home"},
        "the child target and the parent target, never another one",
    )
    child_notes = child_facing_notes(coordinator.state, entry.entry_id, now, texts_for(hass))
    expect(
        {one["tag"] for one in child_notes} <= set(tags),
        "the seam still returns the child tags",
    )
    expect(
        {one["tag"] for one in notes} <= set(tags),
        "and now the parent tags as well",
    )
    for one in notes:
        expect(
            any(call["data"]["tag"] == one["tag"] for call in delivered),
            "the parent note went out under its own tag",
        )


def test_every_parent_is_told_about_a_new_pending_answer() -> None:
    """AP101: every parent gets the approval note, and only for a new request."""
    hass = HomeAssistant()
    delivered: list[tuple[str, dict[str, object]]] = []

    def deliver(name: str) -> object:
        """Record what one parent target received."""
        def handler(call_data: dict[str, object]) -> None:
            delivered.append((name, call_data))
        return handler

    for name in ("parent_mom", "parent_dad"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver(name))
    entry = with_children("ada", parents={"mom": "parent_mom", "dad": "parent_dad"})
    setup(hass, entry, ONE_CHILD_STATE)
    delivered.clear()
    before = ONE_CHILD_STATE
    pending = TaskResult(
        challenge_id="ch-1",
        child_id="ada",
        task_id=TASK.task_id,
        correct=True,
        attempts=1,
        approval=Approval.PENDING,
    )
    after = State(
        children=before.children,
        tasks=before.tasks,
        rules=before.rules,
        results=(pending,),
    )
    tags = asyncio.run(push_approval_notifications(hass, entry.entry_id, before, after, T0))
    tag = notification_tag(entry.entry_id, "approval")
    expect(tags == (tag,), "the approval note was pushed once per target group")
    expect(
        {name for name, _ in delivered} == {"parent_mom", "parent_dad"},
        "every parent target got the request",
    )
    expect(all(call["data"]["tag"] == tag for _, call in delivered), "under the approval tag")
    expect(all("Kind" not in str(call) for _, call in delivered), "the note names no child")
    delivered.clear()
    tags = asyncio.run(push_approval_notifications(hass, entry.entry_id, after, after, T0))
    expect(tags == () and delivered == [], "no new request, no second ping")


def test_a_parent_with_a_target_leaves_the_household_alone() -> None:
    """
    A parent that has a target is told there -- no note for anyone else.

    The parent's note goes only to the target the parent's subentry names,
    never on a shared service and never to an account no subentry configures.
    """
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    hass.services.async_register(NOTIFY_DOMAIN, "parent_home", deliver)
    entry = with_children("ada", "bo", parents={"pap": "parent_home"})
    setup(hass, entry, LOCKED_STATE)
    expect(
        {service for _, service in _notify_calls(hass)} == {"parent_home"},
        "the parent with a target is told on their own device -- and nobody else",
    )


def test_an_entry_without_a_parent_target_gets_no_note_at_all() -> None:
    """No parent target means no note anywhere -- better no message than one to all."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    setup(hass, entry, LOCKED_STATE)
    expect(
        _notify_calls(hass) == [],
        "no parent target was called, so no parent note went out",
    )
    notes = parent_facing_notes(LOCKED_STATE, entry.entry_id, T0, (), texts_for(hass))
    expect(
        {one["kind"] for one in notes} <= set(NOTIFICATION_KINDS_PARENT),
        "the parent half renders parent kinds only",
    )


def test_a_switched_off_event_silences_the_note_only() -> None:
    """A matrix switch off delivers nothing -- and decides nothing else."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    entry = with_children(
        "ada",
        "bo",
        notify={"ada": "notify_home"},
        parents={"pap": "parent_home"},
        options={
            "notify_offer_child": False,
            "notify_lockout_parent": False,
            "notify_approval_parent": False,
        },
    )
    for name in ("notify_home", "parent_home"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, now))
    expect(tags == (), "neither the offer nor the lockout went out")
    expect(delivered == [], "and no target received anything")
    expect(
        any(child.locked_until is not None for child in coordinator.state.children),
        "the lockout is still in the state, so the workflow still holds it",
    )


def test_a_child_switch_silences_the_child_note_only() -> None:
    """A switched-off child switch silences the child note; the parent half is independent."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    for name in ("notify_home", "parent_home"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    entry = with_children(
        "ada",
        "bo",
        notify={"ada": "notify_home"},
        parents={"pap": "parent_home"},
        options={"notify_offer_child": False, "notify_pending_child": False},
    )
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, now))
    expect(
        all("child" not in tag for tag in tags),
        "no child note went out",
    )
    expect(
        {service for _, service in _notify_calls(hass)} == {"parent_home"},
        "only the parent target was called -- the lockout note still goes out",
    )


def test_a_quiet_window_silences_the_delivery_only() -> None:
    """A Ruhefenster over the moment delivers nothing and decides nothing else."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification a fake notify target received."""
        delivered.append(call_data)

    for name in ("notify_home", "parent_home"):
        hass.services.async_register(NOTIFY_DOMAIN, name, deliver)
    entry = with_children(
        "ada",
        "bo",
        notify={"ada": "notify_home"},
        parents={"pap": "parent_home"},
        options={"quiet_hours_child": "15:00-17:00", "quiet_hours_parent": "15:00-17:00"},
    )
    expect(
        notify_allowed(entry.options, "offer", "child", T0) is False,
        "the moment of the entry is inside its child window",
    )
    coordinator = setup(hass, entry, LOCKED_STATE)
    # The setup's own push ran at the wall clock and is not what this test is
    # about; clear it so the assertions below see only the quiet-window test.
    delivered.clear()
    calls_before = _notify_calls(hass)
    # The test pins the moment of the quiet window (15:00-17:00) so the
    # suppression is deterministic -- ``coordinator.clock()`` would make the
    # test pass only when the CI runs between 15:00 and 17:00 UTC.
    tags = asyncio.run(push_child_notifications(hass, entry.entry_id, coordinator.state, T0))
    expect(tags == (), "the child half and the parent half both stayed quiet")
    expect(delivered == [], "so no target received anything")
    expect(
        _notify_calls(hass) == calls_before,
        "and no notify service was called at all",
    )
    stored = asyncio.run(async_load_state(hass))
    expect(
        stored is not None and any(child.locked_until for child in stored.children),
        "while the stored state still holds the lockout",
    )
    challenge_id = asyncio.run(
        hass.services.async_call(
            DOMAIN,
            SERVICE_OFFER_CHALLENGE,
            {"child_id": "ada", "now": T0, "config_entry_id": entry.entry_id},
            blocking=True,
        )
    )
    expect(bool(challenge_id), "the offer itself still happened")
    expect(
        len(coordinator.state.challenges) == 1,
        "and the quiet window changed no step of the workflow",
    )
    expect(delivered == [], "while the notification stayed out")


def test_no_persistent_notification_is_ever_created() -> None:
    """No account gets a sidebar note -- the entry notifies only its own targets."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo", parents={"pap": "parent_home"})
    setup(hass, entry, LOCKED_STATE)
    # The persistent-notification store of core stays empty for this entry.
    expect(
        hass.data.get("persistent_notification", {}) == {},
        "no persistent notification was created for any account",
    )
    # And no notify call reached a target the entry did not configure.
    expect(
        _notify_calls(hass) == [],
        "setup pushed nothing to a target no subentry named",
    )


_ROOT = Path(__file__).resolve().parents[2] / "custom_components" / "lerntausch"

#: A call of a service of the notify domain, also when it is split over lines.
_NOTIFY_CALL = re.compile(r"\.async_call\(\s*(?:NOTIFY_DOMAIN|[\"']notify[\"'])\s*,", re.S)


def _production_sources() -> dict[str, str]:
    """Return every production module's source, by path relative to the integration."""
    return {
        str(path.relative_to(_ROOT)): path.read_text(encoding="utf-8")
        for path in sorted(_ROOT.rglob("*.py"))
        if "__pycache__" not in path.parts
    }


def test_only_the_delivery_module_calls_a_notify_service() -> None:
    """A guard: notify/delivery.py is the one module that may call a notify service."""
    # The pattern sees a call that is split over lines and ignores another domain,
    # so the guard below cannot pass just because it sees nothing at all.
    expect(
        _NOTIFY_CALL.search("services.async_call(\n    NOTIFY_DOMAIN,\n    name,\n)") is not None,
        "the guard sees a call of the notify domain",
    )
    expect(
        _NOTIFY_CALL.search("services.async_call(DOMAIN, name, payload)") is None,
        "the guard does not mistake another domain for the notify domain",
    )
    callers = sorted(
        path for path, text in _production_sources().items() if _NOTIFY_CALL.search(text)
    )
    expect(callers == ["notify/delivery.py"], f"the notify domain is called in: {callers}")


def test_no_module_writes_into_the_sidebar_store_itself() -> None:
    """A guard: nobody writes a sidebar note directly, not even into its store."""
    offenders: list[str] = []
    for path, text in _production_sources().items():
        for number, line in enumerate(text.splitlines(), start=1):
            code = line.strip()
            if code.startswith("#") or "persistent_notification" not in code:
                continue
            direct = "homeassistant.components.persistent_notification" in code
            if direct and path == "notify/cleanup.py" and "async_create" not in code:
                continue  # the one allowed use: dismissing an old note
            if direct or "hass.data" in code or "hass.components" in code:
                offenders.append(f"{path}:{number}")
    expect(offenders == [], f"the sidebar store is written in: {offenders}")


def test_the_delivery_refuses_the_shared_store_whatever_the_mapping_says() -> None:
    """The last line of defence: a shared service is never called."""
    hass = HomeAssistant()
    delivered: list = []
    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", delivered.append)
    entry = with_children("ada", "bo", parents={"pap": "parent_home"})
    coordinator = setup(hass, entry, LOCKED_STATE)
    delivered.clear()
    # The mapping of the coordinator holds the shared name -- a hand-written
    # document, an older version, a bug: the delivery refuses it anyway.
    coordinator.parent_targets = {"pap": "persistent_notification"}
    asyncio.run(
        push_parent_notifications(
            hass, entry.entry_id, coordinator.state, coordinator.clock()
        )
    )
    expect(not delivered, "the shared store is no target")
    expect(_notify_calls(hass) == [], "and no service was called")


def test_the_generic_broadcast_service_is_never_called() -> None:
    """A stored target ``notify``/``notify.notify`` broadcast; the delivery refuses it."""
    for target in ("notify", "notify.notify"):
        hass = HomeAssistant()
        delivered: list = []
        hass.services.async_register(NOTIFY_DOMAIN, "notify", delivered.append)
        entry = with_children(
            "ada",
            "bo",
            notify={"ada": target},
            parents={"pap": target},
        )
        coordinator = setup(hass, entry, LOCKED_STATE)
        expect(delivered == [], f"the generic broadcast service got no note ({target!r})")
        expect(_notify_calls(hass) == [], f"and no notify service was called ({target!r})")
        expect(
            any(
                issue == "notify_target_shared_service: notify"
                for issue in coordinator.repair_issues
            ),
            f"the broadcast target is reported ({target!r}): {coordinator.repair_issues}",
        )


def test_a_legacy_parent_switch_reaches_nobody_new() -> None:
    """Old parent data with notify_enabled keeps working -- only real targets hear notes."""
    hass = HomeAssistant()
    got: dict[str, list[dict[str, object]]] = {"mom_app": [], "dad_app": []}
    for name, bucket in got.items():
        hass.services.async_register(NOTIFY_DOMAIN, name, bucket.append)
    entry = with_children(
        "ada", "bo",
        parents={"mom": "mom_app", "dad": "none"},
    )
    for subentry_id, subentry in list(entry.subentries.items()):
        if subentry.subentry_type == "parent":
            entry.subentries[subentry_id] = ConfigSubentry(
                data={**subentry.data, "notify_enabled": True},
                subentry_type=subentry.subentry_type,
                title=subentry.title,
                unique_id=subentry.unique_id,
                subentry_id=subentry_id,
            )
    coordinator = setup(hass, entry, LOCKED_STATE)
    expect(
        coordinator.parent_targets == {"mom": "mom_app"},
        "the sentinel stays no target and the real target is taken over",
    )
    expect(
        {service for _, service in _notify_calls(hass)} == {"mom_app"},
        "only the parent with a target received the lockout note",
    )
    expect(got["mom_app"], "and that parent was really notified")
    expect(got["dad_app"] == [], "the parent without a target received nothing")
    expect(
        hass.data.get("persistent_notification", {}) == {},
        "and the store every account reads stayed empty",
    )


def test_the_startup_notifies_nobody_but_the_configured_targets() -> None:
    """The report of a user: at the startup nobody else hears anything."""
    hass = HomeAssistant()
    own: list = []
    shared: list = []
    hass.services.async_register(NOTIFY_DOMAIN, "notify_xylophon", own.append)
    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", shared.append)
    entry = with_children(
        "xylophon",
        notify={"xylophon": "notify_xylophon"},
        parents={"mum": "notify.persistent_notification"},
    )
    setup(hass, entry, ONE_CHILD_STATE)
    # The child hears its own note ...
    expect(own, "the child's own target got the note")
    # ... and nobody else hears anything at all.
    expect(not shared, "the shared store of every account stayed empty")
    expect(
        hass.data.get("persistent_notification", {}) == {},
        "and core's store of the sidebar notes stayed empty",
    )
    expect(
        not [call for call in hass.services.calls() if call[1] == "persistent_notification"],
        "and the shared service was never called",
    )


def test_only_the_configured_targets_are_called() -> None:
    """No notify service is ever called but the ones the subentries name."""
    hass = HomeAssistant()
    hass.services.async_register(NOTIFY_DOMAIN, "notify_ada", lambda call: None)
    hass.services.async_register(NOTIFY_DOMAIN, "notify_mum", lambda call: None)
    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", lambda call: None)
    entry = with_children(
        "ada", notify={"ada": "notify_ada"}, parents={"mum": "notify_mum"}
    )
    setup(hass, entry, LOCKED_STATE)
    called = {call[1] for call in hass.services.calls() if call[0] == NOTIFY_DOMAIN}
    expect(
        called <= {"notify_ada", "notify_mum"},
        f"only the configured targets were called: {called}",
    )
    expect(
        "persistent_notification" not in called,
        "the shared store of every account was never called",
    )


def test_no_target_no_notification_at_all() -> None:
    """The rule of the report: no notify target anywhere means nothing is sent."""
    hass = HomeAssistant()
    # The services exist, so a call would be possible -- nothing stops it but
    # the missing target.
    hass.services.async_register(NOTIFY_DOMAIN, "mobile_app_ada", lambda call: None)
    hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", lambda call: None)
    entry = with_children("ada", "bo", parents={"pap": ""})
    setup(hass, entry, LOCKED_STATE)
    expect(_notify_calls(hass) == [], "no notify service was called")
    expect(
        hass.data.get("persistent_notification", {}) == {},
        "and the store every account reads stayed empty",
    )


def test_the_start_removes_the_notes_old_versions_left_behind() -> None:
    """
    The report: without any target a note shows after every start.

    Versions up to v0.30 wrote their notes into the store Home Assistant loads at
    every start. Nothing removed them since, so they reappear at every start
    until they are dismissed. The start of the entry now removes them -- and
    only them: a note of another integration stays.
    """
    hass = HomeAssistant()
    ours = async_create(hass, "old note", "LernTausch", "lerntausch_eid_approval")
    gone_entry = async_create(hass, "older note", "LernTausch", "lerntausch_gone_offer_ada")
    foreign = async_create(hass, "another integration", "Not LernTausch")
    entry = with_children("ada", "bo", parents={"pap": ""})
    setup(hass, entry, LOCKED_STATE)
    store = hass.data.get("persistent_notification", {})
    expect(ours not in store, "the note of this entry was removed")
    expect(gone_entry not in store, "the note of an entry that is gone was removed too")
    expect(foreign in store, "the note of another integration was left alone")


def test_the_approver_note_is_gone() -> None:
    """The generic sidebar pointer no longer exists: no approver-facing note is built."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    coordinator = setup(hass, entry, LOCKED_STATE)
    now = coordinator.clock()
    notes = parent_facing_notes(
        coordinator.state, entry.entry_id, now, (), texts_for(hass)
    )
    expect(
        all(one["kind"] != "approver" for one in notes),
        "no approver-facing kind is among the parent-facing notes",
    )


def test_no_sidebar_note_grows_on_outcomes() -> None:
    """Two graded challenges of one child leave no persistent note anywhere."""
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
    expect(
        hass.data.get("persistent_notification", {}) == {},
        "no persistent notification was created for any account",
    )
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
    child_notes = child_facing_notes(coordinator.state, entry.entry_id, now, texts_for(hass))
    expect(
        all(one["kind"] in set(NOTIFICATION_KINDS_CHILD) for one in child_notes),
        "a child-facing note uses child-facing kinds only",
    )
    ids = _ids(coordinator.state)
    for one in child_notes:
        expect(set(one["data"]) <= NOTE_FIELDS, "only the whitelisted keys")
        expect(_names_no_id(one["message"], ids), "the message names no id")
        expect(_names_no_id(one["title"], ids), "nor does the title")
        expect(
            one["tag"] == notification_tag(entry.entry_id, one["kind"], one["child_id"]),
            "tagged by entry, kind and that child",
        )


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
    notes = child_facing_notes(coordinator.state, entry.entry_id, now, texts_for(hass))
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
    """Unloading drops the entry's listener and leaves no notify calls behind."""
    hass = HomeAssistant()
    entry = with_children("ada", "bo")
    coordinator = setup(hass, entry, LOCKED_STATE)
    asyncio.run(async_unload_entry(hass, entry))
    expect(
        _notify_calls(hass) == [],
        "no notify call was made by the unloaded entry",
    )
    expect(asyncio.run(async_load_state(hass)) == coordinator.state, "the state was saved")
    coordinator.state = LOCKED_STATE


# --- The language of the notes (v0.18.1): de and en, fallback en. -------------

TRANSLATIONS = Path(__file__).resolve().parents[2] / "custom_components/lerntausch/translations"


def _pushed_in(language: str) -> list[dict[str, object]]:
    """Set an entry up in ``language`` and return what the child's target received."""
    hass = HomeAssistant()
    hass.config.language = language
    delivered: list[dict[str, object]] = []
    hass.services.async_register(NOTIFY_DOMAIN, "notify_home", delivered.append)
    entry = with_children("ada", notify={"ada": "notify_home"})
    setup(hass, entry, ONE_CHILD_STATE)
    expect(delivered, "the setup pushed the child's note")
    return delivered


def test_the_child_note_follows_the_german_setting() -> None:
    """With Home Assistant set to German the child reads German."""
    payload = _pushed_in("de")[-1]
    expect(payload["title"] == "Ada: keine Aufgabe offen", f"German title: {payload['title']}")
    expect("Nächste Aufgabe starten" in str(payload["message"]), "names the German button")
    expect("press" not in str(payload["message"]), "and no English is left")


def test_the_child_note_stays_english_for_english() -> None:
    """English stays as it was."""
    payload = _pushed_in("en")[-1]
    expect(payload["title"] == "Ada: no challenge open", f"English title: {payload['title']}")
    expect("press “Start next task”" in str(payload["message"]), "the English text")


def test_a_regional_code_uses_its_language_and_an_unknown_one_english() -> None:
    """``de-CH`` reads German, a language without a file reads English."""
    expect(_pushed_in("de-CH")[-1]["title"] == "Ada: keine Aufgabe offen", "de-CH is German")
    expect(_pushed_in("fr")[-1]["title"] == "Ada: no challenge open", "fr falls back to en")


def test_parent_notes_are_german() -> None:
    """The generic parent notes follow the language too."""
    hass = HomeAssistant()
    hass.config.language = "de"
    entry = with_children("ada", "bo")
    setup(hass, entry, LOCKED_STATE)
    notes = parent_facing_notes(LOCKED_STATE, entry.entry_id, T0, (), texts_for(hass))
    lockout = next(one for one in notes if one["kind"] == "lockout")
    expect(lockout["title"] == "LernTausch: Kind gesperrt", f"German title: {lockout['title']}")


def test_the_pending_note_shows_the_local_clock_time() -> None:
    """The due time is ``HH:MM``, not an ISO timestamp."""
    expect(clock_time("2026-12-03T16:30:00") == "16:30", "a naive time is shown as it is")
    expect(clock_time("not a time") == "not a time", "a foreign value stays readable")


def test_every_note_text_exists_in_german_and_english_with_the_same_placeholders() -> None:
    """No key is missing in one language and no placeholder differs."""
    tables = {
        language: {
            key: value["message"]
            for key, value in json.loads(
                (TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8")
            )["exceptions"].items()
            if key.startswith("notify_")
        }
        for language in ("de", "en")
    }
    expect(tables["de"].keys() == tables["en"].keys(), "the same keys in de and en")
    kinds = {"approver", "offer", "pending", "answered", "approval", "expired", "lockout"}
    exercise = {
        f"exercise_{what}"
        for what in ("started", "passed", "passed_reward", "failed", "failed_retry", "expired",
                     "parent_passed", "parent_failed", "parent_expired")
    }
    expected = {
        f"notify_{kind}_{part}" for kind in kinds | exercise for part in ("title", "message")
    }
    expect(set(tables["en"]) == expected, "a title and a message for every kind")
    for key, english in tables["en"].items():
        names = {name for _, name, _, _ in Formatter().parse(english) if name}
        german = {name for _, name, _, _ in Formatter().parse(tables["de"][key]) if name}
        expect(names == german, f"{key}: same placeholders")


# --- The notes of the exercise runs (v0.18.3). ---------------------------------

RECORD = {
    "exercise_id": "uebung-mathe", "exercise": "Mathe-Woche", "status": "passed",
    "right": 7, "wrong": 3, "done": 10, "left": 0, "count": 10, "required": 7,
    "needed": 0, "reward": "Tablet", "retry_at": None, "run_id": "r1",
}


def _exercise_push(language: str, what: str, record: dict[str, object]) -> dict[str, list]:
    """Push one run change and return what the child's and the parent's targets got."""
    hass = HomeAssistant()
    hass.config.language = language
    got: dict[str, list] = {"child": [], "parent": []}
    hass.services.async_register(NOTIFY_DOMAIN, "notify_home", got["child"].append)
    hass.services.async_register(NOTIFY_DOMAIN, "notify_mama", got["parent"].append)
    entry = with_children("ada", notify={"ada": "notify_home"}, parents={"mama": "notify_mama"})
    coordinator = setup(hass, entry, ONE_CHILD_STATE)
    got["child"].clear()
    got["parent"].clear()
    changes = [(what, "ada", "Ada", {**record, "status": what})]
    asyncio.run(
        push_exercise_notifications(hass, entry.entry_id, changes, coordinator.clock())
    )
    return got


def test_a_passed_exercise_is_told_in_german() -> None:
    """The child reads its name, the exercise and the reward; the parent a generic note."""
    got = _exercise_push("de", "passed", RECORD)
    child = got["child"][-1]
    expect(child["title"] == "Ada: Mathe-Woche geschafft!", f"German title: {child['title']}")
    expect("7 von 10 richtig" in child["message"], "the counts")
    expect("Belohnung: Tablet" in child["message"], "and the reward")
    expect(set(child["data"]) <= NOTE_FIELDS | {"exercise_id", "status", "right", "wrong",
                                                "done", "left", "count", "required"},
           "counts only, no task id")
    parent = got["parent"][-1]
    expect(parent["title"] == "LernTausch: Übung geschafft", f"parent title: {parent['title']}")
    expect("Ada" not in parent["message"], "the parent note names no child")


def test_a_failed_exercise_is_told_in_english_with_the_retry() -> None:
    """English, and the next try is named as a clock time."""
    got = _exercise_push("en", "failed", {**RECORD, "right": 4, "retry_at": "2026-12-16T15:30:00"})
    child = got["child"][-1]
    expect(child["title"] == "Ada: Mathe-Woche not passed", f"English title: {child['title']}")
    expect("Next try from 15:30" in child["message"], f"the retry: {child['message']}")


def test_a_started_exercise_reaches_the_child_only() -> None:
    """The parents hear of the outcome, not of every start."""
    got = _exercise_push("de", "started", {**RECORD, "right": 0})
    expect(got["child"] and "hat begonnen" in got["child"][-1]["title"], "the child is told")
    expect(not got["parent"], "the parents are not")


def test_the_exercise_switch_silences_the_child_note() -> None:
    """The matrix row ``exercise`` decides like every other row."""
    hass = HomeAssistant()
    got: list = []
    hass.services.async_register(NOTIFY_DOMAIN, "notify_home", got.append)
    entry = with_children(
        "ada", notify={"ada": "notify_home"}, options={"notify_exercise_child": False}
    )
    coordinator = setup(hass, entry, ONE_CHILD_STATE)
    got.clear()
    tags = asyncio.run(push_exercise_notifications(
        hass, entry.entry_id, [("passed", "ada", "Ada", RECORD)], coordinator.clock()
    ))
    expect(not got and not tags, "switched off, no note")


def test_the_shared_store_reaches_no_exercise_note() -> None:
    """The store every account reads is no target -- for the child and the parent."""
    for target in ("persistent_notification", "notify.persistent_notification"):
        hass = HomeAssistant()
        got: list = []
        hass.services.async_register(NOTIFY_DOMAIN, "persistent_notification", got.append)
        entry = with_children(
            "ada",
            notify={"ada": target},
            parents={"mama": target},
        )
        coordinator = setup(hass, entry, ONE_CHILD_STATE)
        got.clear()
        asyncio.run(push_exercise_notifications(
            hass, entry.entry_id, [("passed", "ada", "Ada", RECORD)], coordinator.clock()
        ))
        expect(not got, f"no note reaches the shared store ({target})")


def test_the_broadcast_service_reaches_no_exercise_note() -> None:
    """The generic ``notify`` service is refused for exercise notes too."""
    for target in ("notify", "notify.notify"):
        hass = HomeAssistant()
        got: list = []
        hass.services.async_register(NOTIFY_DOMAIN, "notify", got.append)
        entry = with_children(
            "ada",
            notify={"ada": target},
            parents={"mama": target},
        )
        coordinator = setup(hass, entry, ONE_CHILD_STATE)
        got.clear()
        asyncio.run(push_exercise_notifications(
            hass, entry.entry_id, [("passed", "ada", "Ada", RECORD)], coordinator.clock()
        ))
        expect(not got, f"no note reaches the broadcast service ({target})")

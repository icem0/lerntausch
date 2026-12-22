"""
An active assignment delivers its task without a parent button (v0.33.0).

Pinned here: the child's dashboard shows the concrete task of an active
assignment right after setup or saving the assignment, out-of-window and
disabled assignments deliver nothing, a sibling gets nothing, and the next
task follows an answer, an approval and the timer at the assignment window.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from itertools import count

import pytest
from conftest import (
    dt_set_default_time_zone,
    fire_timers,
    freeze_now,
    planned_timers,
)
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import CHILD_SUBENTRY_TYPE, TASK_SUBENTRY_TYPE
from custom_components.lerntausch.logic.timestamps import set_default_timezone
from custom_components.lerntausch.wakeup_timer import WakeupTimer
from custom_components.lerntausch.websocket_answers import CMD_APPROVE_ANSWER
from custom_components.lerntausch.websocket_api import (
    CMD_OFFER_CHALLENGE,
    register_commands,
)
from custom_components.lerntausch.ws_dashboard import CMD_GET_DASHBOARD

ADMIN = User("u-admin", name="Parent", is_admin=True)
ANNA_USER = User("u-anna", name="Anna")
BEN_USER = User("u-ben", name="Ben")
_IDS = count(1)
NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


@pytest.fixture(autouse=True)
def _clock() -> object:
    """Run at a fixed moment in UTC; restore the real clock afterwards."""
    dt_set_default_time_zone(UTC)
    freeze_now(NOW)
    yield
    freeze_now(None)
    dt_set_default_time_zone(UTC)
    set_default_timezone(UTC)


def _add(hass: HomeAssistant, entry: ConfigEntry, kind: str, uid: str, data: dict) -> None:
    hass.config_entries.async_add_subentry(entry, ConfigSubentry(data, kind, uid, unique_id=uid))


def _entry(
    hass: HomeAssistant,
    *,
    assignment: dict | None = None,
    exercise: dict | None = None,
    children: tuple[tuple[str, str, str], ...] = (("anna", "Anna", "u-anna"),),
) -> ConfigEntry:
    entry = ConfigEntry("eid", {})
    entry.title = "Familie"
    asyncio.run(hass.config_entries.async_add(entry))
    for child_id, name, user_id in children:
        _add(hass, entry, CHILD_SUBENTRY_TYPE, child_id,
             {"name": name, "ha_user_id": user_id, "birth_year": 2018,
              "school_type": "gymnasium"})
    for n in (1, 2, 3):
        _add(hass, entry, TASK_SUBENTRY_TYPE, f"t{n}",
             {"kind": "math", "payload": {"question": f"{n} + {n} = ?", "target": n + n}})
    _add(hass, entry, "exercise", "uebung-mathe",
         {"name": "Mathe", "source": "filter", "filter_subject": "math", "count": 2,
          **(exercise or {})})
    if assignment is not None:
        _add(hass, entry, "assignment", "zuteilung-anna-uebung-mathe",
             {"exercise_id": "uebung-mathe", "child_id": "anna", "pass_grade": 3,
              "enabled": True, "start_date": "2026-12-01", "end_date": "2026-12-31",
              **assignment})
    return entry


def _ready(entry: ConfigEntry, hass: HomeAssistant) -> LernTauschCoordinator:
    for user in (ADMIN, ANNA_USER, BEN_USER):
        hass.auth.async_add_user(user)
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_commands(hass)
    return coordinator


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> dict[str, object]:
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _open_challenges(coordinator: LernTauschCoordinator, child_id: str) -> list[object]:
    resolved = {result.challenge_id for result in coordinator.state.results}
    return [
        challenge for challenge in coordinator.state.challenges
        if challenge.child_id == child_id and challenge.challenge_id not in resolved
    ]


def test_an_active_assignment_opens_a_task_without_any_button() -> None:
    """Setup derives the assignment and opens its concrete task on the child card."""
    hass = HomeAssistant()
    entry = _entry(hass, assignment={})
    coordinator = _ready(entry, hass)
    open_challenges = _open_challenges(coordinator, "anna")
    expect(len(open_challenges) == 1, f"one open challenge after setup: {open_challenges}")
    expect(len(coordinator.state.exercise_runs) == 1, "the run was started")
    document = _ws(hass, ANNA_USER, CMD_GET_DASHBOARD)
    challenge = document["challenge"]
    expect(isinstance(challenge, dict), f"the child sees the task: {document}")
    expect(challenge["question"].endswith("= ?"), f"the concrete question: {challenge}")
    expect(document["phase"] == "offered", f"the phase: {document['phase']}")
    exercise = document["exercise"]
    expect(isinstance(exercise, dict) and exercise["status"] == "open",
           f"the run is open: {exercise}")


def test_an_out_of_window_or_disabled_assignment_opens_nothing() -> None:
    """Before the start, after the end or with ``enabled=False`` the card stays empty."""
    for assignment in (
        {"start_date": "2026-12-20", "end_date": "2026-12-31"},
        {"start_date": "2026-12-01", "end_date": "2026-12-18"},
        {"enabled": False},
    ):
        hass = HomeAssistant()
        coordinator = _ready(_entry(hass, assignment=assignment), hass)
        expect(not coordinator.state.challenges, f"no challenge for {assignment}")
        expect(not coordinator.state.exercise_runs, f"no run for {assignment}")
        document = _ws(hass, ANNA_USER, CMD_GET_DASHBOARD)
        expect(document["challenge"] is None, f"empty card for {assignment}: {document}")


def test_only_the_assigned_child_gets_a_task() -> None:
    """The sibling has no assignment and sees no foreign task."""
    hass = HomeAssistant()
    entry = _entry(hass, assignment={},
                   children=(("anna", "Anna", "u-anna"), ("ben", "Ben", "u-ben")))
    coordinator = _ready(entry, hass)
    expect(len(_open_challenges(coordinator, "anna")) == 1, "Anna's task")
    expect(not _open_challenges(coordinator, "ben"), "Ben gets nothing")
    document = _ws(hass, BEN_USER, CMD_GET_DASHBOARD)
    expect(document["role"] == "child" and document["challenge"] is None,
           f"Ben's empty card: {document}")


def test_no_assignment_creates_no_free_task() -> None:
    """An exercise without an assignment stays a configuration only."""
    hass = HomeAssistant()
    coordinator = _ready(_entry(hass, assignment=None), hass)
    expect(not coordinator.state.challenges, "no free challenge")
    expect(not coordinator.state.exercise_runs, "no free run")


def test_expired_challenge_without_assignments_is_recorded() -> None:
    """Without assignments the timer still records an expired challenge as a miss."""
    hass = HomeAssistant()
    coordinator = _ready(_entry(hass, assignment=None), hass)
    offer = _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="anna")
    challenge_id = str(offer["challenge_id"])
    later = NOW + timedelta(minutes=31)
    freeze_now(later)
    document = _ws(hass, ANNA_USER, CMD_GET_DASHBOARD)
    expect(document["challenge"] is None, f"the expired task is gone: {document}")
    results = [r for r in coordinator.state.results if r.challenge_id == challenge_id]
    expect(len(results) == 1, f"the expired challenge is resolved: {results}")
    expect(results[0].correct is False, "the expiry is a miss")
    expect(not _open_challenges(coordinator, "anna"), "no challenge stays open")


def test_saving_an_assignment_opens_the_task_immediately() -> None:
    """The config write triggers the offer, without a separate offer action."""
    hass = HomeAssistant()
    coordinator = _ready(_entry(hass, assignment=None), hass)
    expect(not coordinator.state.challenges, "empty before the assignment")
    _ws(hass, ADMIN, "lerntausch/save_assignment", exercise_id="uebung-mathe",
        child_id="anna", reward="Eis", pass_grade=3,
        start_date="2026-12-01", end_date="2026-12-31")
    expect(len(_open_challenges(coordinator, "anna")) == 1, "task after the save")
    document = _ws(hass, ANNA_USER, CMD_GET_DASHBOARD)
    expect(isinstance(document["challenge"], dict), f"shown on the card: {document}")


def test_the_next_task_follows_the_answer_automatically() -> None:
    """After a solved task the next task of the open run is on the card."""
    hass = HomeAssistant()
    coordinator = _ready(_entry(hass, assignment={}), hass)
    first = _open_challenges(coordinator, "anna")[0]
    target = first.task.payload["target"]  # type: ignore[attr-defined]
    _ws(hass, ANNA_USER, "lerntausch/submit_answer",
        challenge_id=first.challenge_id, answer=target)  # type: ignore[attr-defined]
    open_challenges = _open_challenges(coordinator, "anna")
    expect(len(open_challenges) == 1, f"one new open challenge: {open_challenges}")
    expect(open_challenges[0].challenge_id != first.challenge_id,  # type: ignore[attr-defined]
           "a fresh challenge id")
    expect(len(coordinator.state.results) == 1, "the first answer is graded")


def test_the_next_task_waits_for_approval_and_arrives_after_it() -> None:
    """A pending answer blocks the next task until the parent grants it."""
    hass = HomeAssistant()
    entry = _entry(hass, assignment={}, exercise={"require_approval": True})
    coordinator = _ready(entry, hass)
    first = _open_challenges(coordinator, "anna")[0]
    target = first.task.payload["target"]  # type: ignore[attr-defined]
    _ws(hass, ANNA_USER, "lerntausch/submit_answer",
        challenge_id=first.challenge_id, answer=target)  # type: ignore[attr-defined]
    expect(not _open_challenges(coordinator, "anna"), "no task while waiting")
    _ws(hass, ADMIN, CMD_APPROVE_ANSWER, challenge_id=first.challenge_id)  # type: ignore[attr-defined]
    open_challenges = _open_challenges(coordinator, "anna")
    expect(len(open_challenges) == 1, f"next task after approval: {open_challenges}")
    expect(open_challenges[0].challenge_id != first.challenge_id,  # type: ignore[attr-defined]
           "a fresh challenge")


def test_the_timer_opens_the_task_when_the_window_starts() -> None:
    """A future assignment wakes the coordinator at its start and offers the task."""
    hass = HomeAssistant()
    freeze_now(datetime(2026, 12, 18, 12, 0, tzinfo=UTC))
    entry = _entry(hass, assignment={"start_date": "2026-12-19", "end_date": "2026-12-31"})
    coordinator = _ready(entry, hass)
    timer = WakeupTimer(hass, coordinator)
    timer.start()
    try:
        expect(not coordinator.state.challenges, "nothing before the window")
        start = datetime(2026, 12, 19, 0, 0, tzinfo=UTC)
        expect(planned_timers(hass) == [start + timedelta(seconds=1)],
               f"timer at the window start: {planned_timers(hass)}")
        freeze_now(start + timedelta(seconds=1))
        expect(fire_timers(hass, start + timedelta(seconds=1)) == 1, "the timer fired")
        expect(len(_open_challenges(coordinator, "anna")) == 1,
               "the task arrived at the window start")
    finally:
        timer.stop()

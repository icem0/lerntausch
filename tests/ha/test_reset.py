"""
The reset page of the panel (v0.23.0): a subject's grade, a whole child, one run.

Pinned here: resetting a subject removes the runs of that subject (and their
challenges) and nothing else, resetting a child clears everything it collected
but keeps the configuration and the other children, a child's call or an
unknown child or scope is refused, and nothing is written then.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    Challenge,
    Task,
    TaskKind,
    TaskResult,
)
from custom_components.lerntausch.logic.exercise_run_model import ExerciseRun
from custom_components.lerntausch.websocket_api import register_commands
from custom_components.lerntausch.ws_exercises import CMD_RESET_EXERCISE_RUN
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired
from custom_components.lerntausch.ws_reset import CMD_RESET_VALUES

ADMIN = User("u-admin", name="Parent", is_admin=True)
ANNA_USER = User("u-anna", name="Anna")
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _run(child: str, subject: str, status: str, n: int, challenge: str = "") -> ExerciseRun:
    return ExerciseRun(
        run_id=f"uebung:{child}:{n}",
        exercise_id=f"uebung-{subject}",
        child_id=child,
        started_at=f"2026-12-{n:02d}T10:00:00+00:00",
        status=status,
        subject=subject,
        grade=2 if status in ("passed", "failed") else None,
        challenge_ids=(challenge,) if challenge else (),
    )


TASK = Task(task_id="t1", kind=TaskKind.MATH, payload={"question": "1 + 1 = ?", "target": 2})


def _challenge(child: str, challenge_id: str) -> Challenge:
    task = TASK
    return Challenge(challenge_id, child, task, 1, 10, issued_at="2026-12-01T10:00:00+00:00")


def _ready() -> tuple[HomeAssistant, ConfigEntry, LernTauschCoordinator]:
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {})
    entry.title = "Familie"
    asyncio.run(hass.config_entries.async_add(entry))
    for uid, user in (("anna", "u-anna"), ("ben", "")):
        data = {"name": uid.title(), "birth_year": 2018, "school_type": "gymnasium"}
        if user:
            data["ha_user_id"] = user
        hass.config_entries.async_add_subentry(
            entry, ConfigSubentry(data, CHILD_SUBENTRY_TYPE, uid, unique_id=uid)
        )
    for user in (ADMIN, ANNA_USER):
        hass.auth.async_add_user(user)
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update(entry))
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_commands(hass)
    children = tuple(
        replace(child, points=40, total_solved=9, total_correct=7, streak=2, day_streak=3,
                badges=("first",), privileges=("tablet",), lockout_count=1)
        for child in coordinator.state.children
    )
    result = TaskResult(
        "c0", "anna", "t1", True, 1, given_answer=2, resolved_at="2026-12-01T10:05:00+00:00"
    )
    coordinator.state = replace(
        coordinator.state,
        children=children,
        tasks=(TASK,),
        challenges=(_challenge("anna", "c1"), _challenge("anna", "c2"), _challenge("ben", "c3")),
        results=(
            replace(result, challenge_id="c1"),
            replace(result, challenge_id="c2"),
            replace(result, challenge_id="c3", child_id="ben"),
        ),
        exercise_runs=(
            _run("anna", "math", "passed", 1),
            _run("anna", "math", "open", 2, "c1"),
            _run("anna", "german", "passed", 3),
            _run("ben", "math", "passed", 4),
        ),
    )
    return hass, entry, coordinator


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> dict[str, object]:
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _anna(coordinator: LernTauschCoordinator):  # noqa: ANN202 -- a test helper
    return next(c for c in coordinator.state.children if c.child_id == "anna")


def test_a_subject_loses_its_runs_and_nothing_else() -> None:
    """Anna's maths runs go with their open challenge; German, Ben and her points stay."""
    hass, _entry, coordinator = _ready()
    answer = _ws(hass, ADMIN, CMD_RESET_VALUES, scope="subject", child_id="anna", subject="math")
    expect(answer["removed"] == 2, f"{answer}")
    runs = {(run.child_id, run.subject) for run in coordinator.state.exercise_runs}
    expect(runs == {("anna", "german"), ("ben", "math")}, f"{runs}")
    expect([c.challenge_id for c in coordinator.state.challenges] == ["c2", "c3"], "c1 went")
    expect(_anna(coordinator).points == 40, "the points stay")
    expect([r.challenge_id for r in coordinator.state.results] == ["c2", "c3"], "c1's result went")


def test_a_child_starts_over() -> None:
    """Everything Anna collected goes; her name, her account and Ben stay."""
    hass, _entry, coordinator = _ready()
    answer = _ws(hass, ADMIN, CMD_RESET_VALUES, scope="child", child_id="anna")
    expect(answer["removed"] == 3, f"{answer}")
    anna = _anna(coordinator)
    expect(anna.name == "Anna" and anna.ha_user_id == "u-anna", "the configuration stays")
    expect(
        (anna.points, anna.total_solved, anna.total_correct, anna.streak, anna.day_streak,
         anna.lockout_count, anna.badges, anna.privileges)
        == (0, 0, 0, 0, 0, 0, (), ()),
        f"{anna}",
    )
    expect(not [r for r in coordinator.state.exercise_runs if r.child_id == "anna"], "no runs")
    expect([c.challenge_id for c in coordinator.state.challenges] == ["c3"], "Ben's challenge")
    expect([r.child_id for r in coordinator.state.results] == ["ben"], "Ben's result")
    ben = next(c for c in coordinator.state.children if c.child_id == "ben")
    expect(ben.points == 40, "Ben keeps his points")
    expect(len(coordinator.state.exercise_runs) == 1, "Ben's run")


def test_a_run_is_restarted() -> None:
    """The open run of an exercise goes (with its challenge), a passed one stays."""
    hass, _entry, coordinator = _ready()
    answer = _ws(hass, ADMIN, CMD_RESET_EXERCISE_RUN, exercise_id="uebung-math", child_id="anna")
    expect(answer["removed"] == 1, f"{answer}")
    expect(len(coordinator.state.exercise_runs) == 3, "the passed run stays")
    expect([c.challenge_id for c in coordinator.state.challenges] == ["c2", "c3"], "c1 went")


def test_a_wrong_call_changes_nothing() -> None:
    """A child, an unknown child, a missing subject or an unknown scope: refused."""
    hass, _entry, coordinator = _ready()
    before = coordinator.state
    with pytest.raises(PermissionsRequired):
        _ws(hass, ANNA_USER, CMD_RESET_VALUES, scope="child", child_id="anna")
    for form in (
        {"scope": "child", "child_id": "nobody"},
        {"scope": "subject", "child_id": "anna"},
    ):
        with pytest.raises(ServiceValidationError):
            _ws(hass, ADMIN, CMD_RESET_VALUES, **form)
    expect(coordinator.state == before, "nothing was written")

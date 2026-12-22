"""
The **dashboard document** of AP88: what the two cards of the dashboard read.

The card of the child and the card of the parent read one command --
``lerntausch/get_dashboard`` -- and get a document that fits their role. The
tests pin the three rules that make it safe:

* a child learns **nothing** about a sibling;
* **no answer travels**: the key that names the right option stays behind;
* the **points** travel in the document -- and not in an entity attribute,
  which every browser user can read (AP35).
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from itertools import count

import pytest
from conftest import dt_set_default_time_zone, freeze_now
from homeassistant import HomeAssistant
from homeassistant.components.websocket_api import Connection, User

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    Workflow,
)
from custom_components.lerntausch.logic.exercise_runs import ExerciseRun
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import register_commands
from custom_components.lerntausch.ws_dashboard import CMD_GET_DASHBOARD
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

T1 = "2026-12-15T16:01:00"
T2 = "2026-12-16T09:00:00"

MATH = Task(
    task_id="math-1",
    kind=TaskKind.MATH,
    payload={"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4},
)
MC = Task(
    task_id="mc-1",
    kind=TaskKind.MC,
    payload={
        "question": "Which color is the sky?",
        "options": ["blue", "green"],
        "correct": 1,
    },
)

ADA = Child(
    child_id="ada",
    name="Ada",
    grade=3,
    ha_user_id="u-ada",
    points=120,
    total_solved=12,
    total_correct=9,
    day_streak=3,
    last_active_day="2026-12-15",
    badges=("first_task",),
)
BO = Child(child_id="bo", name="Bo", grade=3, ha_user_id="u-bo")

ADMIN = User("u-admin", name="Admin User", is_admin=True)
ADA_USER = User("u-ada", name="Ada")

_MESSAGE_IDS = count(1)


@pytest.fixture(autouse=True)
def _clock() -> object:
    """Run at the fixed moment the fixtures were written for."""
    dt_set_default_time_zone(UTC)
    freeze_now(datetime(2026, 12, 15, 16, 1, tzinfo=UTC))
    yield
    freeze_now(None)
    dt_set_default_time_zone(UTC)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _rule(privilege: str, task: Task, approval: bool) -> Rule:
    """Return the rule of a task."""
    return Rule(
        rule_id=f"r-{privilege}",
        privilege=privilege,
        task_ids=(task.task_id,),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
        require_approval=approval,
    )


def _answered(child: Child, task: Task, privilege: str, approval: bool) -> State:
    """Return a state in which the child answered the task."""
    state = State(
        children=(child,),
        tasks=(task,),
        rules=(_rule(privilege, task, approval),),
    )
    offered = Workflow().start_challenge(state, child.child_id, T1, task=task)
    challenge_id = offered.challenges[-1].challenge_id
    answer = task.payload["correct"] if task.kind is TaskKind.MC else task.payload["target"]
    return Workflow().submit_answer(offered, challenge_id, answer, T1)


def _setup(hass: HomeAssistant, state: State) -> LernTauschCoordinator:
    """Store ``state`` and register the entry, the services and the commands."""
    asyncio.run(async_save_state(hass, state))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    register_commands(hass)
    return coordinator


def _ws(hass: HomeAssistant, user: User | None, command: str) -> dict[str, object]:
    """Dispatch a websocket message over a connection authenticated as ``user``."""
    msg: dict[str, object] = {"id": next(_MESSAGE_IDS), "type": command}
    payload = asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))
    expect(isinstance(payload, dict), "a document comes back")
    return payload  # type: ignore[return-value]


def test_the_child_gets_its_own_document() -> None:
    """The child's card gets the child's own facts."""
    hass = HomeAssistant()
    _setup(hass, State(children=(ADA, BO)))
    document = _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    expect(document["role"] == "child", "the child role")
    expect(document["child_id"] == "ada", "its own id")
    expect(document["name"] == "Ada", "its own name")
    expect(document["points"] == 120, "its own points")
    expect(document["level"] >= 2, "its level")
    expect(document["day_streak"] == 3, "its day streak")
    expect(document["badges"] == [{"id": "first_task", "icon": "mdi:rocket-launch"}], "its badges")
    expect("bo" not in json.dumps(document), "nothing about the sibling")


def test_the_child_never_sees_a_sibling() -> None:
    """The document of a child names one child only."""
    hass = HomeAssistant()
    _setup(hass, State(children=(ADA, BO)))
    document = _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    text = json.dumps(document)
    expect("Bo" not in text, "the sibling's name is not in it")
    expect('"bo"' not in text, "the sibling's id is not in it")


def test_the_parent_gets_every_child() -> None:
    """The parent card gets all the children and the waiting answers."""
    hass = HomeAssistant()
    state = _answered(ADA, MATH, "garden", True)
    state = State(
        children=(*state.children, BO),
        tasks=state.tasks,
        rules=state.rules,
        challenges=state.challenges,
        results=state.results,
    )
    _setup(hass, state)
    document = _ws(hass, ADMIN, CMD_GET_DASHBOARD)
    expect(document["role"] == "parent", "the parent role")
    children = document["children"]
    expect(isinstance(children, list), "the children are there")
    expect(len(children) == 2, "both children")
    names = sorted(str(one["name"]) for one in children)  # type: ignore[index]
    expect(names == ["Ada", "Bo"], "the names of the children")
    approvals = document["pending_approvals"]
    expect(isinstance(approvals, list), "the waiting answers are there")
    expect(len(approvals) == 1, "exactly one answer waits")
    record = approvals[0]  # type: ignore[index]
    expect(record["child_name"] == "Ada", "the child of the answer")
    expect(record["reward"] == "garden", "what the confirmation would unlock")


def test_no_answer_travels_with_the_document() -> None:
    """The answer-carrying keys stay behind -- for the child and for the parent."""
    hass = HomeAssistant()
    state = _answered(ADA, MC, "sky", False)
    _setup(hass, state)
    for user in (ADA_USER, ADMIN):
        document = _ws(hass, user, CMD_GET_DASHBOARD)
        text = json.dumps(document)
        expect('"correct"' not in text, "the right option does not travel")
        expect('"target"' not in text, "the target does not travel")


def test_the_child_document_carries_the_open_task() -> None:
    """The open task travels with its options -- and without the right one."""
    hass = HomeAssistant()
    task = MC
    state = State(children=(ADA,), tasks=(task,), rules=(_rule("sky", task, False),))
    offered = Workflow().start_challenge(state, "ada", T1, task=task)
    _setup(hass, offered)
    document = _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    challenge = document["challenge"]
    expect(isinstance(challenge, dict), "the task is there")
    expect(challenge["question"] == "Which color is the sky?", "the question")  # type: ignore[index]
    expect(challenge["options"] == ["blue", "green"], "the options")  # type: ignore[index]
    expect("correct" not in challenge, "the right one is not")  # type: ignore[operator]


def test_the_child_sees_the_phase_of_its_own_rotation() -> None:
    """The phase is the one of the workflow -- ``awaiting_approval`` included."""
    hass = HomeAssistant()
    state = _answered(ADA, MATH, "garden", True)
    _setup(hass, state)
    document = _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    expect(document["phase"] == "awaiting_approval", f"the phase: {document['phase']}")


def test_the_child_sees_its_subject_grades_and_the_improvement() -> None:
    """v0.20.0: the Fach-Note and the run that improved it travel with the document."""
    hass = HomeAssistant()
    _setup(hass, State(children=(ADA,), tasks=(MATH,), exercise_runs=_runs()))
    document = _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    subjects = document["subjects"]
    expect(isinstance(subjects, dict), "the grades travel as a mapping")
    math = subjects["math"]  # type: ignore[index]
    expect(math["grade"] == 1.5, f"the average of 2 and 1: {math}")
    expect(math["last_grade"] == 1 and math["previous_grade"] == 2, f"{math}")
    expect(math["improved"] is True, "the last run was better than the one before")
    expect(math["run_id"] == "uebung-mathe:ada:2", f"{math}")


def _runs() -> tuple[ExerciseRun, ...]:
    """Two finished runs of Ada: 2 and then 1 (better)."""
    return (
        ExerciseRun(
            run_id="uebung-mathe:ada:1",
            exercise_id="uebung-mathe",
            child_id="ada",
            started_at=T1,
            finished_at=T1,
            status="failed",
            subject="math",
            grade=2,
        ),
        ExerciseRun(
            run_id="uebung-mathe:ada:2",
            exercise_id="uebung-mathe",
            child_id="ada",
            started_at=T2,
            finished_at=T2,
            status="passed",
            subject="math",
            grade=1,
        ),
    )


def test_an_account_that_is_no_child_is_refused() -> None:
    """An account that is not enrolled gets nothing -- not even an empty document."""
    hass = HomeAssistant()
    _setup(hass, State(children=(BO,)))
    try:
        _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    except PermissionsRequired:
        return
    raise AssertionError("an account that is no child got a document")


def _tip_state() -> State:
    """Return a state in which Ada has an open task with a hint and a tip."""
    task = Task(
        task_id="mass-1",
        kind=TaskKind.MATH,
        payload={
            "question": "Mass?",
            "target": 12.4,
            "solution_hint": "Number and unit, e.g. 5,5 g",
            "tip": "Weigh twice.",
        },
    )
    state = State(children=(ADA, BO), tasks=(task,), rules=(_rule("lab", task, False),))
    return Workflow().start_challenge(state, "ada", T1, task=task)


def test_the_child_gets_the_hint_but_the_tip_only_on_request() -> None:
    """The hint travels with the task; the tip stays behind until the child asks."""
    from custom_components.lerntausch.ws_tip import CMD_GET_TIP

    hass = HomeAssistant()
    state = _tip_state()
    _setup(hass, state)
    document = _ws(hass, ADA_USER, CMD_GET_DASHBOARD)
    challenge = document["challenge"]
    expect(challenge["solution_hint"] == "Number and unit, e.g. 5,5 g", "the hint")  # type: ignore[index]
    expect(challenge["has_tip"] is True, "the card learns that a tip exists")  # type: ignore[index]
    expect("Weigh twice." not in json.dumps(document), "the tip does not travel")
    challenge_id = state.challenges[-1].challenge_id
    message: dict[str, object] = {
        "id": next(_MESSAGE_IDS),
        "type": CMD_GET_TIP,
        "challenge_id": challenge_id,
    }
    reply = asyncio.run(hass.websocket.async_handle_message(hass, message, Connection(ADA_USER)))
    expect(isinstance(reply, dict) and reply["tip"] == "Weigh twice.", f"the tip: {reply}")
    bo_message = {**message, "id": next(_MESSAGE_IDS)}
    bo = Connection(User("u-bo", name="Bo"))
    with pytest.raises(PermissionsRequired):
        asyncio.run(hass.websocket.async_handle_message(hass, bo_message, bo))

"""
Tests for the parent's list of the answers that wait for a confirmation (AP62).

AP59 gave the answer a lifecycle (``answered -> awaiting_approval ->
granted|denied``) and the two commands that decide about one ``challenge_id``.
What was missing was the parent's **view** of it: the parent's document carried
the whole state, so the frontend had to dig through it to find the answers
that wait. AP62 adds that list -- per child, per task -- and the child's
document stays exactly as it was: a child may never see another child's waiting
answer, and not their own either.

These tests drive the real surfaces: the fake websocket registry for the
documents and the real ``lerntausch/approve_answer`` command for the decision
the listed challenge id is meant for.
"""

from __future__ import annotations

import asyncio
import json
from itertools import count

from homeassistant import HomeAssistant
from homeassistant.components.websocket_api import Connection, User

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Approval,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    Workflow,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_APPROVE_ANSWER,
    CMD_GET_STATE,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import ANSWER_FIELDS

T1 = "2026-12-03T16:01:00"
T2 = "2026-12-03T16:02:00"

#: The keys a record of the parent's list carries. ``options`` belongs to a
#: multiple-choice task alone -- the other kinds have no such key at all.
RECORD_KEYS = frozenset(
    {
        "attempts",
        "challenge_id",
        "child_id",
        "child_name",
        "given_answer",
        "kind",
        "question",
        "resolved_at",
    }
)

MATH_PENDING = Task(
    task_id="math-pending",
    kind=TaskKind.MATH,
    payload={"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4},
)
MATH_GRANTED = Task(
    task_id="math-granted",
    kind=TaskKind.MATH,
    payload={"question": "8 - 2 = ?", "operands": [8, 2], "operator": "-", "target": 6},
)
MATH_DENIED = Task(
    task_id="math-denied",
    kind=TaskKind.MATH,
    payload={"question": "9 - 4 = ?", "operands": [9, 4], "operator": "-", "target": 5},
)
MATH_AUTO = Task(
    task_id="math-auto",
    kind=TaskKind.MATH,
    payload={"question": "6 - 1 = ?", "operands": [6, 1], "operator": "-", "target": 5},
)
MC_TASK = Task(
    task_id="mc-sky",
    kind=TaskKind.MC,
    payload={
        "question": "Which color is the sky?",
        "options": ["blue", "green"],
        # The right option is the *second* one: the record must not name it.
        "correct": 1,
    },
)

ADA = Child(child_id="ada", name="Ada", grade=3, ha_user_id="u-ada")
BO = Child(child_id="bo", name="Bo", grade=3, ha_user_id="u-bo")
CEM = Child(child_id="cem", name="Cem", grade=3, ha_user_id="u-cem")
DAV = Child(child_id="dav", name="Dav", grade=3, ha_user_id="u-dav")

ADMIN = User("u-admin", name="Admin User", is_admin=True)
ADA_USER = User("u-ada", name="Ada")

_MESSAGE_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _answer(task: Task) -> object:
    """Return the answer a child gives for ``task`` so that it grades correct."""
    if task.kind is TaskKind.MC:
        return task.payload["correct"]
    if task.kind is TaskKind.VOCAB:
        return task.payload["answers"][0]
    return task.payload["target"]


def _scenario(
    *,
    child: Child,
    task: Task,
    privilege: str,
    require_approval: bool,
    approval: Approval,
    resolved_at: str = T1,
) -> tuple[State, str]:
    """
    Return a state with one answered task, plus the id of its challenge.

    The state is built by the real workflow, so the result carries the markers
    the lifecycle defines: ``pending`` while nobody decided, ``granted`` or
    ``denied`` after a decision and ``auto`` for a rule that never asked.
    """
    rule = Rule(
        rule_id=f"r-{privilege}",
        privilege=privilege,
        task_ids=(task.task_id,),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
        require_approval=require_approval,
    )
    start = State(children=(child,), tasks=(task,), rules=(rule,))
    return _answer_in(start, child, task, resolved_at, approval)


def _answer_in(
    state: State,
    child: Child,
    task: Task,
    resolved_at: str,
    approval: Approval,
) -> tuple[State, str]:
    """
    Offer ``task`` to ``child`` in ``state``, answer it, and decide about it.

    The state grows the way a real rotation grows: the challenge joins the
    open ones and the result joins the history -- so the results of a state
    are ordered by the moment they came in.
    """
    offered = Workflow().start_challenge(state, child.child_id, resolved_at, task=task)
    challenge_id = offered.challenges[-1].challenge_id
    answered = Workflow().submit_answer(offered, challenge_id, _answer(task), resolved_at)
    if approval is Approval.GRANTED:
        answered = Workflow().approve(answered, challenge_id, resolved_at)
    elif approval is Approval.DENIED:
        answered = Workflow().deny(answered, challenge_id, resolved_at)
    return answered, challenge_id


def _merge(*states: State) -> State:
    """Return one state holding the children, tasks, rules and results of all."""
    return State(
        version=states[0].version,
        children=tuple(child for state in states for child in state.children),
        tasks=tuple(task for state in states for task in state.tasks),
        rules=tuple(rule for state in states for rule in state.rules),
        challenges=tuple(challenge for state in states for challenge in state.challenges),
        results=tuple(result for state in states for result in state.results),
    )


def _setup(hass: HomeAssistant, state: State) -> LernTauschCoordinator:
    """Store ``state``, register one entry plus the services and the commands."""
    asyncio.run(async_save_state(hass, state))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    register_commands(hass)
    return coordinator


def _ws(hass: HomeAssistant, user: User | None, command: str, **fields: object) -> object:
    """Dispatch a websocket message over a connection authenticated as ``user``."""
    msg: dict[str, object] = {"id": next(_MESSAGE_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _parent_document(hass: HomeAssistant) -> dict[str, object]:
    """Return the document the parent gets from ``lerntausch/get_state``."""
    payload = _ws(hass, ADMIN, CMD_GET_STATE)
    expect(isinstance(payload, dict), "the parent gets a document")
    return payload  # type: ignore[return-value]


def _child_document(hass: HomeAssistant) -> dict[str, object]:
    """Return the document the child gets from ``lerntausch/get_state``."""
    payload = _ws(hass, ADA_USER, CMD_GET_STATE)
    expect(isinstance(payload, dict), "the child gets a document")
    return payload  # type: ignore[return-value]


def test_the_parent_sees_the_waiting_answer() -> None:
    """The waiting answer is listed with the facts a parent decides about."""
    hass = HomeAssistant()
    state, challenge_id = _scenario(
        child=ADA,
        task=MATH_PENDING,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    _setup(hass, state)
    document = _parent_document(hass)
    records = document["pending_approvals"]
    expect(isinstance(records, list), "the list of the waiting answers is there")
    expect(len(records) == 1, "exactly one answer waits")
    record = records[0]
    expect(record["challenge_id"] == challenge_id, "the challenge id is the one to decide about")
    expect(record["child_id"] == "ada", "the child is named by its id")
    expect(record["child_name"] == "Ada", "and by its name")
    expect(record["kind"] == "math", "the kind of the task is there")
    expect(record["question"] == "7 - 3 = ?", "the question is there")
    expect(record["given_answer"] == 4, "the answer the child gave is there")
    expect(record["attempts"] == 1, "the attempts the child used are there")
    expect(record["resolved_at"] == T1, "and the moment the answer came in")


def test_the_record_carries_nothing_but_its_fields() -> None:
    """The record is a whitelist: no field of the task payload travels with it."""
    hass = HomeAssistant()
    state, _challenge_id = _scenario(
        child=ADA,
        task=MATH_PENDING,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    _setup(hass, state)
    record = _parent_document(hass)["pending_approvals"][0]
    expect(set(record.keys()) == RECORD_KEYS, "the record carries exactly its fields")
    for key in ANSWER_FIELDS:
        expect(key not in record, f"no {key} of the task payload travels with the record")


def test_a_multiple_choice_record_carries_the_options_without_the_right_one() -> None:
    """The options travel, the key that names the right option does not."""
    hass = HomeAssistant()
    state, _challenge_id = _scenario(
        child=ADA,
        task=MC_TASK,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    _setup(hass, state)
    record = _parent_document(hass)["pending_approvals"][0]
    expect(record["kind"] == "mc", "it is a multiple-choice task")
    expect(record["options"] == ["blue", "green"], "the options travel")
    expect("correct" not in record, "the key that names the right option does not")
    expect(set(record.keys()) == RECORD_KEYS | {"options"}, "and nothing else")
    for key in ANSWER_FIELDS:
        expect(key not in record, f"no {key} of the task payload travels with the record")


def test_a_task_of_another_kind_has_no_options() -> None:
    """A task that is not multiple choice carries no options key at all."""
    hass = HomeAssistant()
    state, _challenge_id = _scenario(
        child=ADA,
        task=MATH_PENDING,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    _setup(hass, state)
    record = _parent_document(hass)["pending_approvals"][0]
    expect("options" not in record, "a math task has no options key")
    expect(set(record.keys()) == RECORD_KEYS, "the record carries exactly its fields")


def test_only_a_waiting_answer_is_listed() -> None:
    """A granted, a denied and an auto answer are decisions already made."""
    hass = HomeAssistant()
    pending, _pending_id = _scenario(
        child=ADA,
        task=MATH_PENDING,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    granted, _granted_id = _scenario(
        child=BO,
        task=MATH_GRANTED,
        privilege="bike",
        require_approval=True,
        approval=Approval.GRANTED,
    )
    denied, _denied_id = _scenario(
        child=CEM,
        task=MATH_DENIED,
        privilege="sweets",
        require_approval=True,
        approval=Approval.DENIED,
    )
    auto, _auto_id = _scenario(
        child=DAV,
        task=MATH_AUTO,
        privilege="tv",
        require_approval=False,
        approval=Approval.AUTO,
    )
    _setup(hass, _merge(pending, granted, denied, auto))
    records = _parent_document(hass)["pending_approvals"]
    expect(len(records) == 1, "only the waiting answer is listed")
    expect(records[0]["child_id"] == "ada", "and it is the waiting one")


def test_the_records_are_ordered_oldest_first() -> None:
    """The list reads in the order the answers came in."""
    hass = HomeAssistant()
    rule = Rule(
        rule_id="r-garden",
        privilege="garden",
        task_ids=(MATH_PENDING.task_id,),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
        require_approval=True,
    )
    state = State(children=(ADA, BO), tasks=(MATH_PENDING,), rules=(rule,))
    # Two children answer one after the other -- the second answer joins the
    # history later, so the list has to read the first one first.
    state, _first_id = _answer_in(state, ADA, MATH_PENDING, T1, Approval.PENDING)
    state, _second_id = _answer_in(state, BO, MATH_PENDING, T2, Approval.PENDING)
    _setup(hass, state)
    records = _parent_document(hass)["pending_approvals"]
    expect(len(records) == 2, "both answers wait")
    expect(records[0]["child_id"] == "ada", "the older answer comes first")
    expect(records[1]["child_id"] == "bo", "the newer one comes second")
    expect(records[0]["resolved_at"] == T1, "the order follows the moment of the answer")
    expect(records[1]["resolved_at"] == T2, "for both records")


def test_the_child_document_carries_no_pending_approvals() -> None:
    """The list is the parent's alone -- not even the child's own answer is in it."""
    hass = HomeAssistant()
    state, _challenge_id = _scenario(
        child=ADA,
        task=MATH_PENDING,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    _setup(hass, state)
    document = _child_document(hass)
    expect("pending_approvals" not in document, "the child document has no such key")
    expect(
        "pending_approvals" not in json.dumps(document),
        "the string does not appear anywhere in the child's document",
    )


def test_the_listed_challenge_id_is_the_one_the_approve_command_accepts() -> None:
    """The listed id is the one ``lerntausch/approve_answer`` decides about."""
    hass = HomeAssistant()
    state, challenge_id = _scenario(
        child=ADA,
        task=MATH_PENDING,
        privilege="garden",
        require_approval=True,
        approval=Approval.PENDING,
    )
    _setup(hass, state)
    record = _parent_document(hass)["pending_approvals"][0]
    ack = _ws(hass, ADMIN, CMD_APPROVE_ANSWER, challenge_id=record["challenge_id"])
    expect(isinstance(ack, dict), "the command acknowledges")
    expect(ack["ack"] == "approved", "the answer is granted")  # type: ignore[index]
    expect(ack["challenge_id"] == challenge_id, "about the listed challenge")  # type: ignore[index]
    expect(ack["approval"] == "granted", "and the marker says so")  # type: ignore[index]
    records = _parent_document(hass)["pending_approvals"]
    expect(records == [], "the answer waits no longer")


def test_a_parent_without_a_waiting_answer_gets_an_empty_list() -> None:
    """The key is always there -- an empty list when nothing waits."""
    hass = HomeAssistant()
    state, _challenge_id = _scenario(
        child=ADA,
        task=MATH_AUTO,
        privilege="tv",
        require_approval=False,
        approval=Approval.AUTO,
    )
    _setup(hass, state)
    document = _parent_document(hass)
    expect("pending_approvals" in document, "the key is there")
    expect(document["pending_approvals"] == [], "and the list is empty")

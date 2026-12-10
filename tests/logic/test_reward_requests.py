"""
Tests for the AP61 reward request (**Q20** of §13).

A *reward request* names a privilege, the source it came from and -- as the
only free text of the contract -- the reason. These tests pin the three pure
questions of the module:

* which rule unlocks a privilege (:func:`rule_for_privilege`),
* which task a request offers (:func:`request_task`) -- deterministically, and
  only one the child may still solve,
* what an event carries (:func:`reward_event_data`) -- handles only, and the
  reason only when there is one.

The registry (:class:`RewardRequests`) is the memory of the coordinator: a
request is remembered under its challenge id and taken away by the decision
that answers it, so the reason of one request can never reach the event of
another one.
"""

from __future__ import annotations

from custom_components.lerntausch.logic import (
    REWARD_SOURCE_CHOREOPS,
    REWARD_SOURCE_SERVICE,
    REWARD_SOURCES,
    Approval,
    Child,
    RewardRequest,
    RewardRequests,
    Rule,
    State,
    Task,
    TaskResult,
    request_task,
    reward_event_data,
    rule_for_privilege,
)

T0 = "2026-12-03T16:00:00"
PRIVILEGE = "garden"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _task(task_id: str, grade: int = 3) -> Task:
    """Return a task of the given id and class."""
    return Task(task_id=task_id, kind="math", payload={"grade": grade, "target": 4})


def _rule(privilege: str = PRIVILEGE, task_ids: tuple[str, ...] = ("t1",)) -> Rule:
    """Return a rule that unlocks ``privilege`` with the given tasks."""
    return Rule(
        rule_id="r1",
        privilege=privilege,
        task_ids=task_ids,
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
        require_approval=True,
    )


def _state(*tasks: Task, child: Child | None = None, results: tuple[TaskResult, ...] = ()) -> State:
    """Return a state with one child, the given tasks, rules and results."""
    return State(
        children=(child or Child(child_id="c1", name="Ada", grade=3),),
        tasks=tasks,
        rules=(_rule(task_ids=tuple(task.task_id for task in tasks)),),
        results=results,
    )


def test_the_privilege_names_its_rule() -> None:
    """A privilege that a rule unlocks names that rule -- and only that one."""
    state = _state(_task("t1"))
    rule = rule_for_privilege(state, PRIVILEGE)
    expect(rule is not None, "the rule is found")
    expect(rule.privilege == PRIVILEGE, "it unlocks the privilege")
    expect(rule_for_privilege(state, "unknown") is None, "an unknown privilege has no rule")


def test_the_request_offers_the_first_task_of_the_rule() -> None:
    """The choice is deterministic: the rule's own order decides."""
    state = _state(_task("t1"), _task("t2"))
    task = request_task(state, "c1", _rule(task_ids=("t1", "t2")))
    expect(task is not None, "a task is offered")
    expect(task.task_id == "t1", "the first task of the rule wins")
    other = request_task(state, "c1", _rule(task_ids=("t2", "t1")))
    expect(other is not None and other.task_id == "t2", "the rule's order is the rule's")


def test_a_solved_task_is_not_offered_again() -> None:
    """A task the child already solved does not unlock the privilege any more."""
    solved = TaskResult(
        challenge_id="ch1",
        child_id="c1",
        task_id="t1",
        correct=True,
        attempts=1,
        resolved_at=T0,
        approval=Approval.AUTO,
    )
    state = _state(_task("t1"), _task("t2"), results=(solved,))
    task = request_task(state, "c1", _rule(task_ids=("t1", "t2")))
    expect(task is not None, "a task is offered")
    expect(task.task_id == "t2", "the open task of the rule wins")


def test_a_refused_task_is_offered_again() -> None:
    """A refused answer leaves the privilege locked -- so its task is open."""
    refused = TaskResult(
        challenge_id="ch1",
        child_id="c1",
        task_id="t1",
        correct=True,
        attempts=1,
        resolved_at=T0,
        approval=Approval.DENIED,
    )
    state = _state(_task("t1"), results=(refused,))
    task = request_task(state, "c1", _rule(task_ids=("t1",)))
    expect(task is not None, "a task is offered")
    expect(task.task_id == "t1", "the refused task is offered again")


def test_a_filtered_task_is_not_offered() -> None:
    """A task the child's own filter forbids is not the child's task (**AP58**)."""
    child = Child(child_id="c1", name="Ada", grade=3, blocked_task_ids=("t1",))
    state = _state(_task("t1"), _task("t2"), child=child)
    task = request_task(state, "c1", _rule(task_ids=("t1", "t2")))
    expect(task is not None, "a task is offered")
    expect(task.task_id == "t2", "the forbidden task is skipped")


def test_a_task_of_another_class_is_not_offered() -> None:
    """A task whose class does not fit the child is not offered either."""
    state = _state(_task("t1", grade=9))
    expect(
        request_task(state, "c1", _rule(task_ids=("t1",))) is None,
        "no task is offered",
    )


def test_an_unknown_child_has_no_task() -> None:
    """A request for a child the entry does not know offers nothing."""
    state = _state(_task("t1"))
    expect(
        request_task(state, "c9", _rule(task_ids=("t1",))) is None,
        "no task is offered",
    )


def test_the_registry_remembers_and_takes_a_request() -> None:
    """A request lives under its challenge id until the decision takes it."""
    registry = RewardRequests()
    request = RewardRequest(
        privilege=PRIVILEGE,
        source=REWARD_SOURCE_SERVICE,
        reason="weil die Blumen erblühen",
        child_id="c1",
    )
    registry.register("ch1", request)
    expect("ch1" in registry, "the request is open")
    expect(len(registry) == 1, "one request is open")
    expect(registry.get("ch1") is request, "the request is the one that was registered")
    taken = registry.take("ch1")
    expect(taken is request, "the decision takes the request")
    expect(len(registry) == 0, "and the registry is empty again")
    expect(registry.take("ch1") is None, "a second decision finds nothing")


def test_the_registry_forgets_everything_on_clear() -> None:
    """An entry that reloads starts without an open request."""
    registry = RewardRequests()
    registry.register("ch1", RewardRequest(privilege=PRIVILEGE, source=REWARD_SOURCE_SERVICE))
    registry.clear()
    expect(len(registry) == 0, "the registry is empty")
    expect("ch1" not in registry, "the request is gone")


def test_the_sources_are_a_fixed_selection() -> None:
    """The source is one of the two the contract knows (**Q12**)."""
    expect(
        REWARD_SOURCES == (REWARD_SOURCE_SERVICE, REWARD_SOURCE_CHOREOPS),
        "the two sources of the contract",
    )
    expect(REWARD_SOURCE_SERVICE == "service", "the public action")
    expect(REWARD_SOURCE_CHOREOPS == "choreops", "the bridge of AP76")


def test_the_event_carries_handles_only() -> None:
    """The payload names the handles -- never an answer and never a task."""
    data = reward_event_data("ch1", "c1", PRIVILEGE, REWARD_SOURCE_SERVICE, "weil")
    expect(data["challenge_id"] == "ch1", "the challenge")
    expect(data["child_id"] == "c1", "the child")
    expect(data["privilege"] == PRIVILEGE, "the privilege")
    expect(data["source"] == REWARD_SOURCE_SERVICE, "the source")
    expect(data["reason"] == "weil", "the reason")
    expect(
        not ({"target", "expected", "operands", "answer", "task_id"} & set(data)),
        "no answer and no task payload",
    )


def test_the_event_without_a_reason_carries_none() -> None:
    """A request without a reason reports no reason at all."""
    data = reward_event_data("ch1", "c1", PRIVILEGE, REWARD_SOURCE_CHOREOPS)
    expect("reason" not in data, "no reason key")
    expect(data["source"] == REWARD_SOURCE_CHOREOPS, "the source of the bridge")

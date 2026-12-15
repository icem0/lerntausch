"""
The helpers of the challenge lifecycle (AP87 split of ``workflow.py``).

The state machine of :mod:`custom_components.lerntausch.logic.workflow` is
short; the **questions** it asks of the document are not. They live here:

* may this child get a task at all (:func:`require_open_child`)?
* which challenge is this, and does it still wait (:func:`find_challenge`,
  :func:`recorded_result`)?
* which task does the selector offer (:func:`pick_assignment`)?
* does the rule of this task ask for a confirmation (:func:`task_needs_approval`)?
* how many strikes does the child have (:func:`strikes_of`)?

They are pure functions of the state -- they read it and never change it --
so they can be tested without a workflow around them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .approval import is_pending
from .history import prune_history
from .selector import Assignment, generate_allocation
from .workflow_phases import (
    child_locked,
    deadline_of,
    resolved_challenge_ids,
)

if TYPE_CHECKING:
    from random import Random

    from .models import Challenge, Child, State, Task, TaskResult

__all__ = [
    "expired_error",
    "find_challenge",
    "find_child",
    "pick_assignment",
    "recorded_result",
    "require_open_child",
    "strikes_of",
    "task_needs_approval",
]


class ChallengeExpiredError(ValueError):
    """
    The answer arrived after the challenge's window closed.

    The error carries the **resolved state**: the auto-miss that the expiry
    recorded is in it, so the caller can persist the miss and report the
    expiry to the child instead of losing the result. The message names the
    expiry -- the old "already resolved" said nothing about the deadline.
    """

    def __init__(self, message: str, *, state: State, challenge_id: str) -> None:
        super().__init__(message)
        self.state = state
        self.challenge_id = challenge_id


def require_open_child(state: State, child_id: str, now: str) -> None:
    """Reject ``start_challenge`` when the child is locked or already has an open one."""
    child = find_child(state, child_id)
    if child is None:
        msg = f"start_challenge: unknown child_id {child_id!r}"
        raise ValueError(msg)
    if child_locked(child, now):
        msg = f"start_challenge: child {child_id!r} is still locked out at {now}"
        raise ValueError(msg)
    resolved = resolved_challenge_ids(state)
    open_here = any(
        challenge.child_id == child_id and challenge.challenge_id not in resolved
        for challenge in state.challenges
    )
    if open_here:
        msg = f"start_challenge: child {child_id!r} already has an open challenge"
        raise ValueError(msg)
    # While a parent has not decided about the last answer, the child
    # gets no new task -- otherwise the same rule could be farmed for a second
    # pending privilege before the first one is answered.
    if any(
        result.child_id == child_id
        and result.correct
        and is_pending(result.approval)
        for result in state.results
    ):
        msg = f"start_challenge: child {child_id!r} is waiting for an approval"
        raise ValueError(msg)


def find_child(state: State, child_id: str) -> Child | None:
    """Return the child with ``child_id`` or ``None`` if unknown."""
    for child in state.children:
        if child.child_id == child_id:
            return child
    return None


def find_challenge(state: State, challenge_id: str) -> Challenge | None:
    """Return the challenge with ``challenge_id`` or ``None`` if unknown."""
    for challenge in state.challenges:
        if challenge.challenge_id == challenge_id:
            return challenge
    return None


def recorded_result(state: State, challenge_id: str) -> TaskResult | None:
    """Return the result recorded for ``challenge_id`` or ``None`` if there is none."""
    for result in state.results:
        if result.challenge_id == challenge_id:
            return result
    return None


def expired_error(
    challenge: Challenge,
    state: State,
    now: str,
    history_days: int | None,
) -> ChallengeExpiredError:
    """
    Build the error of an answer that arrived after the window closed.

    The error carries the **resolved state**: the auto-miss of the expiry is
    in it, so the caller can persist the miss instead of losing it.
    """
    deadline = deadline_of(challenge)
    msg = (
        f"submit_answer: challenge {challenge.challenge_id!r} expired at {deadline} "
        "-- the answer arrived after the window closed"
    )
    return ChallengeExpiredError(
        msg,
        state=prune_history(state, now, history_days),
        challenge_id=challenge.challenge_id,
    )


def pick_assignment(
    state: State,
    child_id: str,
    now: str,
    rng: Random | None,
    seed: int | None,
    task: Task | None = None,
) -> Assignment:
    """
    Ask the selector for the child's next task; raise if none is available.

    A named ``task`` is the reward request's own choice -- the task
    of the privilege the request named -- and it is used as it is: the selector
    would have picked a random one, which is exactly what a request must not
    do.
    """
    if task is not None:
        return Assignment(child_id=child_id, task=task)
    assignments = generate_allocation(state, rng, seed=seed, now=now, per_child=1)
    for assignment in assignments:
        if assignment.child_id == child_id:
            return assignment
    msg = f"start_challenge: child {child_id!r} got no task (locked out or no candidates)"
    raise ValueError(msg)


def task_needs_approval(state: State, task: Task) -> bool:
    """
    Return whether the rule of ``task`` asks for a parent's confirmation.

    A task inherits the configuration of the **first** rule that names it, the
    same rule :func:`workflow_phases.rule_config_for` reads its budgets from --
    so budgets and the approval switch can never come from different rules. A
    task **no** rule names unlocks no privilege at all, so there is nothing to
    confirm: it needs no approval (and asking for one would block a child on a
    reward that cannot exist).
    """
    for rule in state.rules:
        if task.task_id in rule.task_ids:
            return rule.require_approval
    return False


def strikes_of(state: State, child_id: str) -> int:
    """Return how many lockouts the child has collected so far."""
    for child in state.children:
        if child.child_id == child_id:
            return child.lockout_count
    return 0

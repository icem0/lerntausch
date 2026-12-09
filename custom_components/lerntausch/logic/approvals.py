"""
The parent's **decision** about a waiting answer (**AP59**, **Q18** of §13).

A correct answer to a rule with ``require_approval`` is recorded as
``pending``: the child has solved the task, but the privilege is not unlocked
yet. This module owns the two transitions out of that state, and they are pure
like every other state transition:

* :func:`approve_result` marks the answer ``granted`` and then unlocks the
  privileges the rule names -- **after** the parent's word, which is the whole
  point of **Q19**: the reward of an entity action runs only then;
* :func:`deny_result` marks it ``denied``. The answer stays in the history (a
  refusal is a decision, not a lost answer), the privilege is not unlocked and
  nothing is reverted -- the entity action of AP60 never ran.

Both refuse to touch a result that is not waiting: a decided answer is final,
and an ``auto`` one was never the parent's to decide. That keeps the lifecycle
one-way -- ``answered -> awaiting_approval -> granted|denied`` -- and a second
call a precise error instead of a silent second unlock.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .approval import Approval, is_pending
from .workflow_phases import apply_unlocks

if TYPE_CHECKING:
    from .models import State, TaskResult

__all__ = ["approve_result", "deny_result", "pending_approvals"]


def pending_approvals(state: State) -> tuple[TaskResult, ...]:
    """
    Return the correct answers that wait for a parent, oldest first.

    This is what a parent's view lists and what ``approve``/``deny`` address by
    their challenge id; a child sees the same fact as the lifecycle phase
    ``awaiting_approval``.
    """
    return tuple(
        result
        for result in state.results
        if result.correct and is_pending(result.approval)
    )


def approve_result(state: State, challenge_id: str) -> State:
    """
    Grant the waiting answer of ``challenge_id`` and unlock its privileges.

    The privilege is added the same way a plain correct answer added it before
    AP59 -- :func:`apply_unlocks` reads the child's now-approved results -- so a
    rule spanning several tasks unlocks exactly when its last task is approved.
    """
    return _decide(state, challenge_id, Approval.GRANTED, approve=True)


def deny_result(state: State, challenge_id: str) -> State:
    """
    Refuse the waiting answer of ``challenge_id``: no privilege, no revert.

    **Q19**: nothing runs on a refusal -- the optional ``revert_action`` of
    AP60 is for an expiry or a later revocation, not for an answer that never
    earned its reward in the first place.
    """
    return _decide(state, challenge_id, Approval.DENIED, approve=False)


def _decide(state: State, challenge_id: str, approval: Approval, *, approve: bool) -> State:
    """Return the state with the waiting result decided (shared by grant and deny)."""
    result = _waiting_result(state, challenge_id)
    decided = replace(result, approval=approval)
    results = tuple(decided if item is result else item for item in state.results)
    updated = replace(state, results=results)
    return apply_unlocks(updated, result.child_id) if approve else updated


def _waiting_result(state: State, challenge_id: str) -> TaskResult:
    """Return the pending result of ``challenge_id`` or raise a precise error."""
    result = next(
        (item for item in state.results if item.challenge_id == challenge_id),
        None,
    )
    if result is None:
        msg = f"approval: challenge {challenge_id!r} has no recorded answer"
        raise ValueError(msg)
    if not result.correct:
        msg = f"approval: challenge {challenge_id!r} was answered wrongly -- nothing to approve"
        raise ValueError(msg)
    if not is_pending(result.approval):
        msg = (
            f"approval: challenge {challenge_id!r} was already decided "
            f"({result.approval.value})"
        )
        raise ValueError(msg)
    return result

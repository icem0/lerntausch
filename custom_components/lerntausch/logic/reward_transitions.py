"""
Which reward a transition concerns.

A reward belongs to a **privilege**, and a privilege changes hands in three
ways. This module names the privileges of each of them, purely and without
Home Assistant:

* **granted** -- the child's privilege list grew: an approval or a
  correct answer of a rule that asks for no approval unlocked it. The reward's
  ``action`` runs then (:func:`unlocked_privileges`);
* **denied** -- the parent refused the answer, so the privilege of the rule it
  belonged to stays locked. The reward's optional ``revert_action`` runs then
  (:func:`denied_privileges`);
* **expired** -- the window closed, the task is dead, and the same holds: the
  optional ``revert_action`` runs (:func:`expired_privileges`).

Every helper compares the state **before** a transition with the state
**after** it, so a transition that changes nothing runs nothing -- a reward is
never fired twice.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .approval import Approval, is_approved
from .workflow_phases import is_expiry_miss

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .models import State

__all__ = [
    "denied_privileges",
    "expired_privileges",
    "granted_pairs",
    "privileges_for_task",
    "solved_pairs",
    "solved_privileges",
    "unlocked_privileges",
]


def privileges_for_task(state: State, task_id: str) -> tuple[str, ...]:
    """Return the privileges of the rules that name ``task_id``, in state order."""
    return tuple(rule.privilege for rule in state.rules if task_id in rule.task_ids)


def _privileges(state: State, task_ids: Sequence[str]) -> tuple[str, ...]:
    """Return the privileges of the rules naming any of ``task_ids``, in order."""
    privileges: list[str] = []
    for task_id in task_ids:
        for privilege in privileges_for_task(state, task_id):
            if privilege not in privileges:
                privileges.append(privilege)
    return tuple(privileges)


def unlocked_privileges(before_state: State, after_state: State) -> tuple[str, ...]:
    """
    Return the privileges any child gained between two states, in new order.

    An approval adds a privilege through :func:`workflow_phases.apply_unlocks`;
    comparing the children's own lists before and after is what tells the
    reward runner which privilege the parent's word actually granted.
    A privilege a child already held is not new, so the reward does not run a
    second time.
    """
    before = {child.child_id: set(child.privileges) for child in before_state.children}
    gained: list[str] = []
    for child in after_state.children:
        known = before.get(child.child_id, set())
        for privilege in child.privileges:
            if privilege not in known and privilege not in gained:
                gained.append(privilege)
    return tuple(gained)


def granted_pairs(before_state: State, after_state: State) -> tuple[tuple[str, str], ...]:
    """
    Return the ``(child id, privilege)`` pairs the transition granted.

    :func:`unlocked_privileges` names the privileges without the child they
    belong to; the bridge of **AP76** needs the child as well -- the bonus of
    a granted task goes to the ChoreOps user **of that child**.
    """
    before = {child.child_id: set(child.privileges) for child in before_state.children}
    gained: list[tuple[str, str]] = []
    for child in after_state.children:
        known = before.get(child.child_id, set())
        for privilege in child.privileges:
            if privilege not in known:
                gained.append((child.child_id, privilege))
    return tuple(gained)


def solved_pairs(before_state: State, after_state: State) -> tuple[tuple[str, str], ...]:
    """
    Return one ``(child id, privilege)`` pair per task **solved** in the transition.

    A task counts as solved when its result is correct and approved -- by the
    parent, or at once for a rule that asks for no confirmation -- and was not
    both before. Unlike :func:`granted_pairs` this does not depend on the
    child's privilege list, which only ever grows: a reward fires **every
    time** the child solves one of its tasks, not only the first time
    (December 2026, "eine gelöste Aufgabe löst die Belohnung aus").
    """
    before = {result.challenge_id: result for result in before_state.results}
    pairs: list[tuple[str, str]] = []
    for result in after_state.results:
        if not result.correct or not is_approved(result.approval):
            continue
        previous = before.get(result.challenge_id)
        if previous is not None and previous.correct and is_approved(previous.approval):
            continue
        pairs.extend(
            (result.child_id, privilege)
            for privilege in privileges_for_task(after_state, result.task_id)
        )
    # Since v0.17.0 a reward follows a passed exercise run, once per run.
    from .exercise_runs import passed_pairs  # noqa: PLC0415 -- it imports this module's peers

    return (*pairs, *passed_pairs(before_state, after_state))


def solved_privileges(before_state: State, after_state: State) -> tuple[str, ...]:
    """Return the privileges of the tasks solved in the transition, each once, in order."""
    privileges: list[str] = []
    for _child, privilege in solved_pairs(before_state, after_state):
        if privilege not in privileges:
            privileges.append(privilege)
    return tuple(privileges)


def denied_privileges(before_state: State, after_state: State) -> tuple[str, ...]:
    """
    Return the privileges of the rules whose answer the parent refused.

    A denial changes the **approval** of an existing result, not the result
    itself, so the results are compared by their challenge id: only a result
    that was waiting (``pending``) and became ``denied`` counts.
    """
    before = {result.challenge_id: result.approval for result in before_state.results}
    task_ids: list[str] = []
    for result in after_state.results:
        if result.approval is not Approval.DENIED:
            continue
        previous = before.get(result.challenge_id)
        if previous is None or previous is Approval.DENIED:
            # A result that was not there before or was already refused: this
            # transition did not refuse it.
            continue
        if result.task_id not in task_ids:
            task_ids.append(result.task_id)
    return _privileges(after_state, task_ids)


def expired_privileges(before_state: State, after_state: State) -> tuple[str, ...]:
    """
    Return the privileges of the tasks that expired between two states.

    ``advance_expiry`` records an auto-miss without a lockout; the challenge is
    still in the document, so :func:`workflow_phases.is_expiry_miss` can tell
    the closed window from an exhausted attempt budget.
    """
    known = {result.challenge_id for result in before_state.results}
    challenges = {challenge.challenge_id: challenge for challenge in after_state.challenges}
    task_ids: list[str] = []
    for result in after_state.results:
        if result.challenge_id in known or result.correct:
            continue
        challenge = challenges.get(result.challenge_id)
        if challenge is None or not is_expiry_miss(challenge, result):
            continue
        if result.task_id not in task_ids:
            task_ids.append(result.task_id)
    return _privileges(after_state, task_ids)


def reverted_privileges(before_state: State, after_state: State) -> tuple[str, ...]:
    """
    Return the privileges whose reward the transition takes back, each once.

    A **refusal** is a denied answer and an **expiry** a window that closed
    without an answer: both undo the reward of the privilege -- the
    counter-action of a reward that did not happen.

    Two rules keep the counter-action from firing wrongly:

    * a privilege whose **reward ran** in this transition keeps it -- the
      reward *did* happen, so its counter-action must not run. Without this a
      rule of several tasks would switch its reward off again in the very
      transition that switched it on, because a *sibling* task of the same
      rule expired or was refused at the same time;
    * every privilege is named **once**, so a privilege that is both denied
      and expired in one transition reverts only once.
    """
    rewarded = set(solved_privileges(before_state, after_state))
    reverted: list[str] = []
    for privilege in (
        *denied_privileges(before_state, after_state),
        *expired_privileges(before_state, after_state),
    ):
        if privilege in rewarded or privilege in reverted:
            continue
        reverted.append(privilege)
    return tuple(reverted)

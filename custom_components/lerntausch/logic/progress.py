"""
The progress a child collects: the class streak and the lockout strikes (AP38).

Two things are kept **on the child** instead of being recomputed from the result
history, because that history is pruned (AP34) and a window over it is a
fleeting thing:

* the **class streak** (``Child.streak``): the class level the child stands at,
  relative to their school-year class.  A **pair** of equal answers moves the
  level one step -- two correct answers in a row lift it, two wrong answers in a
  row lower it -- and **everything else leaves it standing**: a mixed pair does
  not throw the progress away any more, and the level survives the pruning of
  the results.  The class itself follows the school year (the base class of the
  child); the streak is the offset to it.
* the **lockout strikes** (``Child.lockout_count``): how often the child has
  been locked out.  The lockout **grows** with every strike (the configured
  minutes doubled, capped at
  :data:`~custom_components.lerntausch.logic.validation.MAX_LOCKOUT_MINUTES`), so
  a child who fails systematically does not get the same penalty every time.
  :func:`reset_lockout` sets the strikes back -- clearing the penalty by hand is
  the parent's act, so the child starts over with the configured lockout.

The **auto-miss** of an expired challenge is *neutral* (AP38): the child was in
school, it did not answer, and it did not answer wrongly.  The miss is recorded
(so the task counts as unsolved and the privilege is not unlocked), but it moves
neither the class nor the strikes -- not even the run of answers it interrupts.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .selector import task_grade
from .validation import (
    MAX_LOCKOUT_MINUTES,
    clamp_streak,
    validate_lockout_count,
    validate_lockout_minutes,
)
from .workflow_phases import is_expiry_miss

if TYPE_CHECKING:
    from .models import Challenge, State, Task, TaskResult

__all__ = [
    "MAX_LOCKOUT_MINUTES",
    "apply_lockout",
    "counts_for_class",
    "fold_answer",
    "lockout_minutes_for",
    "reset_lockout",
]


def _challenge_of(state: State, challenge_id: str) -> Challenge | None:
    """Return the challenge with ``challenge_id`` or ``None`` if it is gone."""
    for challenge in state.challenges:
        if challenge.challenge_id == challenge_id:
            return challenge
    return None


def _task_of(state: State, task_id: str) -> Task | None:
    """Return the task with ``task_id`` or ``None`` if it is gone."""
    for task in state.tasks:
        if task.task_id == task_id:
            return task
    return None


def counts_for_class(state: State, result: TaskResult) -> bool:
    """
    Report whether a recorded result steers the class of its child.

    Two kinds of results do not:

    * the **auto-miss** of an expired challenge -- the child was in school, it
      did not answer, it did not answer *wrongly* (AP38).  The miss still counts
      as "not solved" for the privilege, but it must not move the class.
    * a result of a task **without a class** -- its difficulty is unknown, so it
      says nothing about the child's level (AP33).
    """
    challenge = _challenge_of(state, result.challenge_id)
    if challenge is not None and is_expiry_miss(challenge, result):
        return False
    task = challenge.task if challenge is not None else _task_of(state, result.task_id)
    return task is None or task_grade(task) is not None


def fold_answer(state: State, child_id: str, task: Task, correct: bool) -> State:
    """
    Return the state with one graded answer folded into the child's streak.

    The streak moves when the new answer **pairs** with the previous one of the
    same kind -- the second of two correct answers lifts the class, the second
    of two wrong answers lowers it -- and every other answer leaves it standing.
    A task without a class never moves it (AP33), and the auto-miss of an
    expired challenge is never folded in at all (AP38).

    ``state`` must not contain the answer yet: the pair is looked for over the
    results recorded before it.
    """
    child = next((child for child in state.children if child.child_id == child_id), None)
    if child is None or task_grade(task) is None:
        return state
    if not _pairs_with_previous(state, child_id, correct):
        return state
    children = [
        replace(child, streak=clamp_streak(child.streak + (1 if correct else -1)))
        if child.child_id == child_id
        else child
        for child in state.children
    ]
    return replace(state, children=tuple(children))


def _pairs_with_previous(state: State, child_id: str, correct: bool) -> bool:
    """
    Report whether the answer pairs with the previous counted answer of the child.

    The results that do not count for the class are transparent (see
    :func:`counts_for_class`): the auto-miss of an expired challenge and a task
    without a class neither extend nor break a pair.
    """
    for result in reversed(state.results):
        if result.child_id != child_id:
            continue
        if not counts_for_class(state, result):
            continue
        return result.correct is correct
    return False


def lockout_minutes_for(minutes: int, count: int) -> int:
    """
    Return the lockout length of the count-th strike: the base doubled.

    The penalty grows with every strike -- a child who fails systematically does
    not get the same lockout every time -- but it stays **bounded**: it never
    exceeds :data:`MAX_LOCKOUT_MINUTES` (a day), and it never falls below the
    configured base, so the escalation only ever *adds* to what the parent
    configured.
    """
    base = validate_lockout_minutes(minutes, "lockout_minutes")
    strikes = validate_lockout_count(count, "lockout_count")
    if base <= 0:
        return 0
    cap = max(base, MAX_LOCKOUT_MINUTES)
    escalated = base
    for _ in range(min(strikes, 32)):
        if escalated >= cap:
            break
        escalated *= 2
    return min(escalated, cap)


def apply_lockout(state: State, child_id: str, locked_until: str | None) -> State:
    """
    Return the state with one child locked out -- the strike counted.

    A child without a lockout (``locked_until`` is ``None``) collects no strike:
    the penalty is disabled, so there is nothing to count.
    """
    if locked_until is None:
        return state
    children = [
        replace(child, locked_until=locked_until, lockout_count=child.lockout_count + 1)
        if child.child_id == child_id
        else child
        for child in state.children
    ]
    return replace(state, children=tuple(children))


def reset_lockout(state: State, child_id: str) -> State:
    """
    Return the state with one child's lockout cleared -- and their strikes with it.

    Clearing the penalty by hand is the parent's act: the child starts over, so
    the next lockout is the configured one again and not the escalated one.
    """
    children = [
        replace(child, locked_until=None, lockout_count=0) if child.child_id == child_id else child
        for child in state.children
    ]
    return replace(state, children=tuple(children))

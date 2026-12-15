"""
The scoring of a child: the points, the counters and the badges (AP87).

One rule decides when a child earns something, and it is the same rule the
workflow already follows (**Q24**): *nothing is earned before it is
confirmed*.

* a correct answer of a task that needs no confirmation is scored right away;
* a correct answer that waits for a parent is scored **when the parent
  grants it** -- the card shows "waiting" in the meantime;
* a wrong answer counts as an answered task (the workload) but is worth no
  points;
* the **auto-miss** of an expired task counts for nothing: the child was in
  school and did not answer.

The points are added to the child, the counters with them, and the badges are
checked afterwards -- a badge a child earns stays with the child, even when the
result history it was earned from is pruned.

The module is pure: it takes a state and returns a new one. The **day** comes
out of the timestamp the caller passes (``now``) -- the timestamps of the
document carry the offset of the Home Assistant time zone, so the first ten
characters of a timestamp are the local day of the family.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from .badges import BadgeFacts, new_badges
from .points import ScoringRules, day_streak_update, level_of, points_for

if TYPE_CHECKING:
    from .models import Child, State

__all__ = ["ScoreOutcome", "day_of", "score_answer", "score_approval"]


@dataclass(frozen=True)
class ScoreOutcome:
    """
    What one scoring brought.

    ``points`` are the points this answer was worth, ``total`` the points the
    child stands at now, ``level`` its level and ``leveled_up`` says that this
    answer was the one that reached the next level. ``new_badges`` names the
    badges the answer earned.
    """

    points: int = 0
    total: int = 0
    level: int = 1
    leveled_up: bool = False
    new_badges: tuple[str, ...] = ()


def day_of(now: str) -> str:
    """
    Return the local day of an ISO-8601 timestamp (``YYYY-MM-DD``).

    The timestamps of the document carry the offset of the Home Assistant time
    zone, so the day of the timestamp is the day the family lives in -- and a
    child that solves a task at 23:30 and one at 00:30 the next morning are
    two days, as they should be.
    """
    text = str(now).strip()
    if len(text) < 10:
        return ""
    return text[:10]


def score_answer(
    state: State,
    child_id: str,
    *,
    correct: bool,
    attempts: int,
    now: str,
    rules: ScoringRules | None = None,
) -> tuple[State, ScoreOutcome]:
    """
    Score one answered task of a child.

    A wrong answer counts as an answered task and is worth no points. A
    correct answer that needs **no** confirmation is scored at once; a correct
    answer that waits for a parent is not scored here -- :func:`score_approval`
    does that when the parent grants it.
    """
    child = _child(state, child_id)
    if child is None:
        return state, ScoreOutcome()
    worked = replace(
        child,
        total_solved=child.total_solved + 1,
        total_correct=child.total_correct + (1 if correct else 0),
    )
    if not correct:
        updated = _replace_child(state, worked)
        return updated, ScoreOutcome(total=worked.points, level=level_of(worked.points).level)
    return _award(state, worked, attempts, now, rules)


def score_approval(
    state: State,
    child_id: str,
    *,
    attempts: int,
    now: str,
    rules: ScoringRules | None = None,
) -> tuple[State, ScoreOutcome]:
    """
    Score a correct answer whose confirmation the parent has just granted.

    The counters were **not** raised when the answer came in -- a waiting
    answer is not a solved task until somebody says so -- so they are raised
    here together with the points.
    """
    child = _child(state, child_id)
    if child is None:
        return state, ScoreOutcome()
    worked = replace(
        child,
        total_solved=child.total_solved + 1,
        total_correct=child.total_correct + 1,
    )
    return _award(state, worked, attempts, now, rules)


def _award(
    state: State,
    child: Child,
    attempts: int,
    now: str,
    rules: ScoringRules | None,
) -> tuple[State, ScoreOutcome]:
    """
    Add the points of one correct answer and check the badges.

    The day streak grows with the day of the answer: the child that solves a
    task today and one tomorrow has a streak of two days.
    """
    active = rules if rules is not None else ScoringRules()
    today = day_of(now)
    streak = day_streak_update(child.last_active_day, today, child.day_streak)
    earned = points_for(True, attempts, streak, active)
    before = level_of(child.points)
    worked = replace(
        child,
        points=child.points + earned,
        day_streak=streak,
        last_active_day=today or child.last_active_day,
    )
    after = level_of(worked.points)
    facts = BadgeFacts(
        total_solved=worked.total_solved,
        total_correct=worked.total_correct,
        day_streak=worked.day_streak,
        level=after.level,
        perfect_exercise=_perfect_exercise(state, child.child_id),
    )
    fresh = new_badges(facts, worked.badges)
    if fresh:
        worked = replace(worked, badges=(*worked.badges, *fresh))
    return _replace_child(state, worked), ScoreOutcome(
        points=earned,
        total=worked.points,
        level=after.level,
        leveled_up=after.level > before.level,
        new_badges=fresh,
    )


def _perfect_exercise(state: State, child_id: str) -> bool:
    """Whether the child passed an exercise with every task right in the first try."""
    for run in state.exercise_runs:
        if run.child_id != child_id or run.status != "passed":
            continue
        if run.right and not run.wrong and len(run.right) == len(run.task_ids):
            return True
    return False


def _child(state: State, child_id: str) -> Child | None:
    """Return the child with this id, ``None`` when there is none."""
    return next((one for one in state.children if one.child_id == child_id), None)


def _replace_child(state: State, child: Child) -> State:
    """Return the state with this child in it."""
    children = tuple(
        child if one.child_id == child.child_id else one for one in state.children
    )
    return replace(state, children=children)

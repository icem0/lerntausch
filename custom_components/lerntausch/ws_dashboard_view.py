"""
The **dashboard views** of AP88: what the two cards of the dashboard see.

The dashboard is the surface the family looks at every day: the card of the
child and the card of the parent. Until AP88 both read
``lerntausch/get_state`` -- and the parent therefore pulled the **whole**
state over the wire: every task with its payload, every result of the history
window, every rule. The card used a fraction of it.

This module builds the two documents the cards actually need, and they are
**whitelists** like every other frontend-visible path
(``ws_payload_filter.py``):

* :func:`child_dashboard_view` -- what **one child** may see: its own status,
  its own open task, its points, its level, its day streak, its badges, what
  it has done today and what its exercise brings;
* :func:`parent_dashboard_view` -- what a **parent** may see: the same for
  every child, plus the answers that wait for a confirmation.

Three rules shape both:

* **no answer travels.** The payload of a task is filtered by
  :func:`custom_components.lerntausch.ws_payload_filter.sanitize_task_payload`,
  so the key that names the right option stays behind;
* **no data of a sibling travels** to a child -- the child view is built for
  one child and names nobody else;
* **the points travel in the view, not in the entity.** An entity attribute is
  visible to every browser user (AP35), so the score of a child stays in the
  rights-filtered document (WORKINGPLAN §16.2, Q25).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from .logic.badges import badge_def
from .logic.exercise_runs import assignment_of, exercise_of, open_run
from .logic.grades import subject_grades
from .logic.points import level_of
from .logic.workflow_phases import child_locked, child_phase, deadline_of, is_expired

if TYPE_CHECKING:
    from .logic import Child, State

__all__ = [
    "child_dashboard_view",
    "parent_dashboard_view",
    "pending_approvals_dashboard_view",
]


def child_dashboard_view(
    state: State,
    child: Child,
    now: str,
    *,
    goal: int = 3,
    badges_enabled: bool = True,
    grade_window: int | None = None,
) -> dict[str, Any]:
    """
    Return the document of **one child**: what its own card may show.

    The document names nobody but the child itself: its status, its open
    task, its score and what it is working on.
    """
    phase = child_phase(state, child.child_id, now)
    challenge = _open_challenge(state, child.child_id)
    level = level_of(child.points)
    return {
        "role": "child",
        "child_id": child.child_id,
        "name": child.name,
        "grade": child.grade,
        "school_type": child.school_type,
        "phase": phase.value,
        "locked": child_locked(child, now),
        "locked_until": child.locked_until,
        "attempts_used": challenge.attempts_used if challenge else None,
        "max_attempts": challenge.max_attempts if challenge else None,
        "due_at": deadline_of(challenge) if challenge else None,
        "expired": bool(challenge and is_expired(challenge, now)),
        "challenge": _challenge_view(challenge),
        "points": child.points,
        "level": level.level,
        "level_into": level.into,
        "level_needed": level.needed,
        "level_progress": level.progress,
        "day_streak": child.day_streak,
        "badges": _badges(child, badges_enabled),
        "today": _today(state, child.child_id, now),
        "goal": goal,
        "privileges": list(child.privileges),
        "exercise": _exercise_view(state, child.child_id),
        "subjects": _subject_view(state, child.child_id, grade_window),
    }


def parent_dashboard_view(
    state: State,
    now: str,
    *,
    goal: int = 3,
    badges_enabled: bool = True,
    grade_window: int | None = None,
) -> dict[str, Any]:
    """
    Return the document of the **parent card**: every child and the waiting answers.

    The parent is the one who decides, so the document carries the answers
    that wait -- grouped by child by the frontend, with the reward they would
    unlock.
    """
    return {
        "role": "parent",
        "children": [
            child_dashboard_view(
                state, child, now, goal=goal, badges_enabled=badges_enabled,
                grade_window=grade_window,
            )
            for child in state.children
        ],
        "pending_approvals": pending_approvals_dashboard_view(state),
        "week": _week(state, now),
    }


def pending_approvals_dashboard_view(state: State) -> list[dict[str, Any]]:
    """
    Return the answers that wait for a confirmation, with what they would unlock.

    The record is a whitelist: the challenge, the child, the question, the
    answer the child gave, the attempts, the moment -- and the **reward** the
    confirmation would bring, so the parent sees what their word is worth
    before they give it.
    """
    from .logic.approvals import pending_approvals  # noqa: PLC0415 -- it imports this module's peers

    children = {child.child_id: child for child in state.children}
    challenges = {challenge.challenge_id: challenge for challenge in state.challenges}
    records: list[dict[str, Any]] = []
    for result in pending_approvals(state):
        challenge = challenges.get(result.challenge_id)
        task = challenge.task if challenge is not None else None
        options = _options(task)
        record: dict[str, Any] = {
            "challenge_id": result.challenge_id,
            "child_id": result.child_id,
            "child_name": children[result.child_id].name
            if result.child_id in children
            else "",
            "kind": task.kind.value if task is not None else "",
            "question": str(task.payload.get("question", "")) if task is not None else "",
            "given_answer": result.given_answer,
            "attempts": result.attempts,
            "resolved_at": result.resolved_at,
            "reward": _reward_hint(state, result.task_id),
        }
        if options is not None:
            record["options"] = options
        records.append(record)
    return records


def _badges(child: Child, enabled: bool) -> list[dict[str, str]]:
    """Return the badges the child has earned, with their icon."""
    if not enabled:
        return []
    earned: list[dict[str, str]] = []
    for badge_id in child.badges:
        badge = badge_def(badge_id)
        if badge is None:
            continue
        earned.append({"id": badge.badge_id, "icon": badge.icon})
    return earned


def _open_challenge(state: State, child_id: str) -> Any | None:
    """Return the open challenge of a child, the newest one, if there is one."""
    resolved = {result.challenge_id for result in state.results}
    open_here = [
        challenge
        for challenge in state.challenges
        if challenge.child_id == child_id and challenge.challenge_id not in resolved
    ]
    return open_here[-1] if open_here else None


def _challenge_view(challenge: Any | None) -> dict[str, Any] | None:
    """Return the open challenge of a child without the answer-carrying keys."""
    if challenge is None:
        return None
    payload = challenge.task.payload
    view: dict[str, Any] = {
        "id": challenge.challenge_id,
        "kind": challenge.task.kind.value,
        "question": str(payload.get("question", "")),
    }
    options = payload.get("options")
    if isinstance(options, (list, tuple)):
        view["options"] = [str(option) for option in options]
    image = payload.get("image")
    if isinstance(image, str) and image:
        view["image"] = image
    hint = payload.get("solution_hint")
    if isinstance(hint, str) and hint:
        view["solution_hint"] = hint
    if payload.get("tip"):
        view["has_tip"] = True
    return view


def _options(task: Any | None) -> list[str] | None:
    """Return the options of a multiple-choice task, without the right one."""
    if task is None or task.kind.value != "mc":
        return None
    options = task.payload.get("options")
    if not isinstance(options, (list, tuple)):
        return None
    return [str(option) for option in options]


def _today(state: State, child_id: str, now: str) -> int:
    """Return how many tasks the child solved today."""
    today = now[:10]
    return sum(
        1
        for result in state.results
        if result.child_id == child_id
        and result.correct
        and result.resolved_at[:10] == today
    )


def _week(state: State, now: str) -> dict[str, list[int]]:
    """Return the solved tasks of the last seven days, per child."""
    try:
        today = date.fromisoformat(now[:10])
    except ValueError:
        today = date.today()
    days = [(today - timedelta(days=offset)).isoformat() for offset in range(6, -1, -1)]
    week: dict[str, list[int]] = {}
    for child in state.children:
        week[child.child_id] = [
            sum(
                1
                for result in state.results
                if result.child_id == child.child_id
                and result.correct
                and result.resolved_at[:10] == day
            )
            for day in days
        ]
    return week


def _subject_view(
    state: State, child_id: str, window: int | None
) -> dict[str, dict[str, Any]]:
    """Return the subject grades with the last two run grades for the effect."""
    averages = subject_grades(state.exercise_runs, child_id, window)
    result: dict[str, dict[str, Any]] = {}
    for subject, average in averages.items():
        runs = sorted(
            (
                run for run in state.exercise_runs
                if run.child_id == child_id and run.subject == subject
                and run.status in ("passed", "failed") and run.grade is not None
            ),
            key=lambda one: one.finished_at or one.started_at,
        )
        last = runs[-1] if runs else None
        previous = runs[-2] if len(runs) >= 2 else None
        result[subject] = {
            "grade": round(average, 2),
            "last_grade": last.grade if last else None,
            "previous_grade": previous.grade if previous else None,
            "improved": bool(
                last is not None and previous is not None
                and last.grade is not None and previous.grade is not None
                and last.grade < previous.grade
            ),
            "run_id": last.run_id if last else "",
        }
    return result


def _exercise_view(state: State, child_id: str) -> dict[str, Any] | None:
    """Return the exercise the child is working on and how far it is."""
    run = open_run(state, child_id)
    if run is None:
        return None
    exercise = exercise_of(state, run)
    if exercise is None:
        return None
    assignment = assignment_of(state, run)
    return {
        "exercise_id": exercise.exercise_id,
        "assignment_id": run.assignment_id,
        "name": exercise.name,
        "count": exercise.count,
        "grade": run.grade,
        "pass_grade": assignment.pass_grade if assignment is not None else None,
        "right": len(run.right),
        "wrong": len(run.wrong),
        "reward": assignment.reward if assignment is not None else "",
        "status": run.status,
    }


def _reward_hint(state: State, task_id: str) -> str:
    """Return what a confirmation about this task would unlock."""
    for rule in state.rules:
        if task_id in rule.task_ids:
            return rule.privilege
    for run in state.exercise_runs:
        if task_id in run.task_ids:
            assignment = assignment_of(state, run)
            if assignment is not None and assignment.reward:
                return assignment.reward
    return ""

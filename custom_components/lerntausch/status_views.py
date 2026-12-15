"""
The status snapshots of a child.

Two views of the same facts, and the difference between them is a **rights**
difference:

* :func:`entity_status_view` is what a status **entity** writes down. An
  entity attribute is visible to *every* browser user -- a sibling included --
  so it carries the workflow of the rotation only: the phase, the lockout state
  and the due window of the challenge that is open (AP35/F9). No name, no
  class, no school type, no lockout time: those are facts about a *person*.
* :func:`child_status_view` is what the rights-filtered **WebSocket** view
  shows: the workflow facts plus the data of the child themselves (their name,
  their class, their school type and the end of their own lockout). A child may
  know their own class -- it is the sibling's data that may not travel.

Both are whitelists: they build a fresh mapping from a fixed set of scalar
fields and never read a challenge id, a task id or a task payload (an AP02 math
``task_id`` is a slug of its operands, so it *is* the answer).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .logic.exercise_progress import child_progress
from .logic.workflow_phases import child_locked, child_phase, deadline_of, is_expired

if TYPE_CHECKING:
    from .logic import Child, State

__all__ = [
    "CHILD_STATUS_FIELDS",
    "ENTITY_STATUS_FIELDS",
    "child_status_view",
    "entity_status_view",
    "exercise_progress_view",
]

# The keys of the shared entity attribute: the workflow of the rotation.
ENTITY_STATUS_FIELDS: tuple[str, ...] = (
    "phase",
    "locked",
    "challenge_issued_at",
    "challenge_due_at",
    "challenge_expiry_minutes",
    "attempts_used",
    "max_attempts",
    "expired",
)

# The child's own view on top of the workflow facts: the person behind the
# rotation and the end of their lockout.
CHILD_STATUS_FIELDS: tuple[str, ...] = (
    *ENTITY_STATUS_FIELDS,
    "locked_until",
    "child_name",
    "grade",
    "school_type",
    "exercise",
)


def entity_status_view(state: State, child: Child, now: str) -> dict[str, Any]:
    """
    Return the safe status snapshot of one child -- the only view an entity holds.

    Whitelist view over the lifecycle scalars of the child's rotation, evaluated
    at ``now``: the whole-child phase (``logic/workflow_phases.child_phase``), the
    lockout state and the due-window facts of the child's newest *open* challenge
    (``issued_at`` plus ``expiry_minutes``, from which ``challenge_due_at`` is
    derived as the ISO shape the models use). Nothing else is read -- no
    challenge/task id, no task payload, no result history and **no data about
    the person** (AP35/F9): the name, the class, the school type and the
    lockout time live in the rights-filtered view (:func:`child_status_view`).
    """
    resolved = {result.challenge_id for result in state.results}
    pending = [
        challenge
        for challenge in state.challenges
        if challenge.child_id == child.child_id and challenge.challenge_id not in resolved
    ]
    view: dict[str, Any] = {
        "phase": child_phase(state, child.child_id, now).value,
        "locked": child_locked(child, now),
        "challenge_issued_at": None,
        "challenge_due_at": None,
        "challenge_expiry_minutes": None,
        "attempts_used": None,
        "max_attempts": None,
        "expired": None,
    }
    if pending:
        challenge = pending[-1]
        view.update(
            {
                "challenge_issued_at": challenge.issued_at,
                "challenge_due_at": deadline_of(challenge),
                "challenge_expiry_minutes": challenge.expiry_minutes,
                "attempts_used": challenge.attempts_used,
                "max_attempts": challenge.max_attempts,
                "expired": is_expired(challenge, now),
            }
        )
    return view


def child_status_view(state: State, child: Child, now: str) -> dict[str, Any]:
    """
    Return the status of one child for a rights-filtered view.

    The workflow facts of :func:`entity_status_view` plus the data **about the
    person** the child is: their name, their class and their school type -- a
    child may know their own class -- and the end of their own lockout. The
    view is built for one child only, so nothing of a sibling can end up in it.

    The keys are the whitelist :data:`CHILD_STATUS_FIELDS`, so the view cannot
    grow a field the whitelist does not name.
    """
    facts = {
        **entity_status_view(state, child, now),
        "locked_until": child.locked_until,
        "child_name": child.name,
        "grade": child.grade,
        "school_type": child.school_type,
        # v0.17.2: where the child stands in its current exercise (counts only).
        "exercise": child_progress(state, child.child_id, now),
    }
    return {key: facts[key] for key in CHILD_STATUS_FIELDS}


def exercise_progress_view(state: State, now: str) -> dict[str, Any]:
    """Return every child's current exercise and the exercise names (parent card, v0.17.2)."""
    return {
        "children": {
            child.child_id: child_progress(state, child.child_id, now) for child in state.children
        },
        "exercises": {exercise.exercise_id: exercise.name for exercise in state.exercises},
    }

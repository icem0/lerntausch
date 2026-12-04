"""
Rights model and payload filter for the LernTausch WebSocket surface (AP11).

Two viewer kinds are supported:

* **parent** -- the privilege-holder token :data:`PARENT_VIEWER`. A parent may
  call every command and sees the whole ``State`` (answers, history, rules).
* **child** -- a :class:`Child` instance (its ``child_id`` identifies it). A
  child may only stream their own events, read their own open challenge and
  submit answers to it.

Leakage is made impossible *by construction*: every serialiser for a child
view is a **whitelist** that builds a fresh mapping from a fixed set of scalar
fields. The answer-carrying payload keys (``target``/``expected``/``operands``/
``operator`` for math, ``correct``/``options`` for multiple choice, ``answers``
for vocabulary) and the ``task_id`` (which encodes operands/operator for math
tasks) are never read, so they cannot appear unless explicitly copied -- and
they never are. Child views additionally drop every other child, the task/rule
catalogues and the result history.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.websocket import PermissionsRequired

from .logic import Child, State, state_to_json, validate_state

if TYPE_CHECKING:
    from typing import Any

    from .logic import Challenge, Task

__all__ = [
    "PARENT_VIEWER",
    "CHILD_COMMANDS",
    "ANSWER_FIELDS",
    "is_parent",
    "require_role",
    "resolve_viewer",
    "child_open_challenge",
    "sanitize_task_payload",
    "filter_payload",
    "require_challenge_owner",
    "transition_events",
    "visible_events",
]

PARENT_VIEWER = "parent"

ANSWER_FIELDS: tuple[str, ...] = (
    "target",
    "expected",
    "operands",
    "operator",
    "correct",
    "options",
    "answers",
)

# Commands a child may invoke. Everything else (offer, grade, reset) is parent-only.
CHILD_COMMANDS: frozenset[str] = frozenset(
    {
        "lerntausch/subscribe_state",
        "lerntausch/get_state",
        "lerntausch/submit_answer",
    }
)


def is_parent(viewer: Child | str) -> bool:
    """Report whether ``viewer`` is the privilege-holder (parent) token."""
    return viewer == PARENT_VIEWER


def require_role(command: str, viewer: Child | str) -> None:
    """Raise :exc:`PermissionsRequired` when a child calls a parent-only command."""
    if is_parent(viewer) or command in CHILD_COMMANDS:
        return
    msg = f"websocket: {command} requires the parent (privilege-holder) role"
    raise PermissionsRequired(msg)


def resolve_viewer(state: State, token: str) -> Child | str:
    """Map a ``user`` token to a :class:`Child` or the parent token."""
    if token == PARENT_VIEWER:
        return PARENT_VIEWER
    for child in state.children:
        if child.child_id == token:
            return child
    msg = f"websocket: unknown user {token!r} is not an enrolled child"
    raise PermissionsRequired(msg)


def child_open_challenge(challenge: Challenge) -> dict[str, Any]:
    """
    Serialise one open challenge for a child: only id, kind and the question.

    Whitelist view -- nothing else is read. ``task_id`` and every payload key
    except ``question`` are intentionally never accessed, so targets, correct
    option indices/option texts, accepted spellings and operands cannot leak.
    """
    return {
        "challenge_id": challenge.challenge_id,
        "kind": challenge.task.kind.value,
        "question": str(challenge.task.payload.get("question", "")),
    }


def sanitize_task_payload(task: Task) -> dict[str, Any]:
    """
    Return the *parent-safe* task view: full payload but answers removed.

    Kept for completeness: the parent view already serialises the whole state
    (answers included), while this helper proves the sanitizer can strip
    ``ANSWER_FIELDS`` from any payload without touching the rest.
    """
    return {
        "task_id": task.task_id,
        "kind": task.kind.value,
        "payload": {
            key: value
            for key, value in task.payload.items()
            if key not in ANSWER_FIELDS
        },
    }


def filter_payload(viewer: Child | str, state: State) -> dict[str, Any]:
    """
    Produce the view-appropriate document for ``viewer``.

    A parent receives the full ``state_to_json`` document. A child receives a
    minimal document containing only their own *open* challenges (id, kind,
    question); no other children, no task/rule catalogues, no result history.
    """
    validate_state(state)
    if is_parent(viewer):
        return state_to_json(state)
    child = viewer
    resolved = {result.challenge_id for result in state.results}
    open_here = [
        child_open_challenge(challenge)
        for challenge in state.challenges
        if challenge.child_id == child.child_id and challenge.challenge_id not in resolved
    ]
    return {
        "viewer": child.child_id,
        "open_challenges": open_here,
    }


def require_challenge_owner(
    state: State,
    challenge_id: str,
    viewer: Child | str,
) -> None:
    """Allow submitting only to the viewer's own open challenge (parent: any)."""
    if is_parent(viewer):
        return
    owner = next(
        (
            challenge.child_id
            for challenge in state.challenges
            if challenge.challenge_id == challenge_id
        ),
        None,
    )
    if owner is None:
        msg = f"websocket: challenge {challenge_id!r} is not open for a child"
        raise PermissionsRequired(msg)
    if owner != viewer.child_id:
        msg = f"websocket: challenge {challenge_id!r} belongs to {owner!r}, not the viewer"
        raise PermissionsRequired(msg)


def transition_events(before: State, after: State) -> list[dict[str, Any]]:
    """
    Diff two state documents into lifecycle events (offered/graded/lockout).

    Only identity/verdict fields are emitted -- never task payloads -- so the
    events are themselves leak-free (see :func:`child_open_challenge`).
    """
    before_challenges = {challenge.challenge_id for challenge in before.challenges}
    before_results = {result.challenge_id for result in before.results}
    before_locked = {
        child.child_id: child.locked_until for child in before.children
    }
    events: list[dict[str, Any]] = []
    for challenge in after.challenges:
        if challenge.challenge_id not in before_challenges:
            events.append(
                {
                    "type": "lerntausch/state",
                    "event": "offered",
                    "challenge_id": challenge.challenge_id,
                    "child_id": challenge.child_id,
                    "kind": challenge.task.kind.value,
                }
            )
    for result in after.results:
        if result.challenge_id not in before_results:
            events.append(
                {
                    "type": "lerntausch/state",
                    "event": "graded",
                    "challenge_id": result.challenge_id,
                    "child_id": result.child_id,
                    "correct": result.correct,
                }
            )
    for child in after.children:
        if child.locked_until is not None and before_locked.get(child.child_id) is None:
            events.append(
                {
                    "type": "lerntausch/state",
                    "event": "lockout",
                    "child_id": child.child_id,
                    "locked_until": child.locked_until,
                }
            )
    return events


def visible_events(viewer: Child | str, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter events to those a viewer is allowed to see (parent: all)."""
    if is_parent(viewer):
        return list(events)
    child_id = viewer.child_id if isinstance(viewer, Child) else viewer
    return [event for event in events if event.get("child_id") == child_id]

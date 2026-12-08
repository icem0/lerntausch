"""
Rights model and payload filter for the LernTausch WebSocket surface.

AP11 built the filter and the rights gate; AP13 migrated the rights to core's
model: the authenticated user comes from the **connection**, never from a field
inside ``msg``. Core hands a command handler an ``ActiveConnection`` whose
``user`` slot is a core ``User`` record (``id``, ``name``, ``is_admin``,
``is_owner``, plus the active state -- see ``docs/config_ui.md`` §2.6), and the
viewer is derived from that record together with the optional child config
``Child.ha_user_id``:

* **parent** (privilege holder) -- ``user.is_admin`` or ``user.id`` in the entry's
  explicit approver ids; may call every command and sees the whole ``State``
  (answers, history, rules).
* **child** -- ``user.id`` equals a child's ``Child.ha_user_id`` when that account
  link is set, else the child's ``child_id`` (the token a set-up entry without
  account links produces); may only stream their own events, read their own open
  challenge and submit answers to it.
* missing / inactive / unknown connection user -- :exc:`PermissionsRequired`.

Core's own gates are the decorators ``require_admin`` (refuses a command when
``not user.is_admin``) and ``ws_require_user`` (refuses until the user is active
/owner/system user); neither expresses "admin **or** an explicit approver list",
so the rights check is ours and runs on the resolved viewer.

Leakage is made impossible *by construction*: every serialiser for a child view
is a **whitelist** that builds a fresh mapping from a fixed set of scalar fields.
The answer-carrying payload keys (``target``/``expected``/``operands``/``operator``
for math, ``correct``/``options`` for multiple choice, ``answers`` for vocabulary)
and the ``task_id`` (which encodes operands/operator for math tasks) are never
read, so they cannot appear unless explicitly copied -- and they never are. Child
views additionally drop every other child, the task/rule catalogues and the
result history.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from homeassistant.exceptions import Unauthorized

from .logic import Child, State, state_to_json, validate_state
from .logic.workflow_phases import child_locked, child_phase, is_expired


class PermissionsRequired(Unauthorized):
    """
    Raised when the caller lacks the rights for a command.

    Core reports every ``Unauthorized`` as ``code: unauthorized`` and keeps the
    message generic, so the detailed text is carried on the exception for logs
    and tests; it never leaks through the wire.
    """

    def __init__(self, message: str) -> None:
        """Remember the detailed reason for the server log and the test."""
        super().__init__()
        self.message = message

    def __str__(self) -> str:
        """Return the detailed reason (core still reports ``Unauthorized``)."""
        return self.message


if TYPE_CHECKING:
    from typing import Any, Protocol

    from .logic import Challenge, Task

    class ConnectionUser(Protocol):
        """
        The core ``User`` record, as far as the rights model reads it.

        Core's ``User`` (``homeassistant/auth/models.py``) carries ``is_active`` --
        not ``active`` -- and derives ``is_admin`` from the admin group, so the
        protocol names the same fields the core record has.
        """

        id: str
        name: str
        is_admin: bool
        is_owner: bool
        is_active: bool

__all__ = [
    "ANSWER_FIELDS",
    "CHILD_COMMANDS",
    "ENTITY_STATUS_FIELDS",
    "ROLE_CHILD",
    "ROLE_PARENT",
    "Viewer",
    "child_open_challenge",
    "entity_status_view",
    "filter_payload",
    "is_parent",
    "require_challenge_owner",
    "require_role",
    "resolve_viewer",
    "sanitize_task_payload",
    "transition_events",
    "viewer_for_connection",
    "visible_events",
]

ANSWER_FIELDS: tuple[str, ...] = (
    "target",
    "expected",
    "operands",
    "operator",
    "correct",
    "options",
    "answers",
)

# Commands a child may invoke. Everything else (offer, grade, reset) needs the
# parent (privilege-holder) role.
CHILD_COMMANDS: frozenset[str] = frozenset(
    {
        "lerntausch/subscribe_state",
        "lerntausch/get_state",
        "lerntausch/submit_answer",
    }
)

ROLE_PARENT = "parent"
ROLE_CHILD = "child"


@dataclass(frozen=True)
class Viewer:
    """A resolved rights viewer: role, the core user id and the child link."""

    role: str
    user_id: str
    child_id: str | None = None


def is_parent(viewer: Viewer) -> bool:
    """Report whether ``viewer`` holds the parent (privilege-holder) role."""
    return viewer.role == ROLE_PARENT


def require_role(command: str, viewer: Viewer) -> None:
    """Raise :exc:`PermissionsRequired` when a child calls a parent-only command."""
    if is_parent(viewer) or command in CHILD_COMMANDS:
        return
    msg = f"websocket: {command} requires the parent (privilege-holder) role"
    raise PermissionsRequired(msg)


def resolve_viewer(
    state: State,
    user: ConnectionUser | None,
    approver_ids: tuple[str, ...] = (),
) -> Viewer:
    """
    Derive the rights viewer from a core ``User`` record.

    ``user`` is ``ActiveConnection.user`` -- it is never a field inside ``msg``.
    An admin or an explicitly approved user id gets the parent role; otherwise the
    user must equal a child's ``ha_user_id``, falling back to the child's ``child_id``
    while no account link exists. A missing or inactive user, and an unknown one,
    has no rights at all.
    """
    if user is None:
        msg = "websocket: the connection carries no authenticated user"
        raise PermissionsRequired(msg)
    if not user.is_active:
        msg = f"websocket: user {user.id!r} is not active"
        raise PermissionsRequired(msg)
    if user.is_admin or user.id in approver_ids:
        return Viewer(ROLE_PARENT, user.id)
    for child in state.children:
        linked = child.ha_user_id if child.ha_user_id is not None else child.child_id
        if linked == user.id:
            return Viewer(ROLE_CHILD, user.id, child.child_id)
    msg = f"websocket: user {user.id!r} ({user.name!r}) is not an enrolled child"
    raise PermissionsRequired(msg)


def viewer_for_connection(
    connection: object,
    state: State,
    approver_ids: tuple[str, ...] = (),
) -> Viewer:
    """Resolve the viewer behind a websocket ``connection`` (``connection.user``)."""
    return resolve_viewer(state, getattr(connection, "user", None), approver_ids)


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


def filter_payload(viewer: Viewer, state: State) -> dict[str, Any]:
    """
    Produce the view-appropriate document for ``viewer``.

    A parent receives the full ``state_to_json`` document. A child receives a
    minimal document containing only their own *open* challenges (id, kind,
    question); no other children, no task/rule catalogues, no result history.
    """
    validate_state(state)
    if is_parent(viewer):
        return state_to_json(state)
    child_id = viewer.child_id or ""
    resolved = {result.challenge_id for result in state.results}
    open_here = [
        child_open_challenge(challenge)
        for challenge in state.challenges
        if challenge.child_id == child_id and challenge.challenge_id not in resolved
    ]
    return {
        "viewer": child_id,
        "open_challenges": open_here,
    }


def require_challenge_owner(
    state: State,
    challenge_id: str,
    viewer: Viewer,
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
    before_locked = {child.child_id: child.locked_until for child in before.children}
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


def visible_events(viewer: Viewer, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter events to those a viewer is allowed to see (parent: all)."""
    if is_parent(viewer):
        return list(events)
    child_id = viewer.child_id or ""
    return [event for event in events if event.get("child_id") == child_id]


# An entity attribute is visible to *every* browser user, so the per-child
# snapshot an entity writes down and the payload a notification carries go
# through the same whitelist as the WebSocket views (``docs/entities_notifications.md``
# §5: WORKINGPLAN §5 rule 2, one serialiser). ``challenge_id`` and ``task_id``
# are deliberately absent: ``logic/workflow_phases.new_challenge_id`` builds
# ``ch-<child_id>-<task_id>-<index>`` and an AP02 math ``task_id`` is a slug of
# its operands (``math-7-3``), so either id would hand the answer to a child.
#
# ``grade`` and ``school_type`` are facts about the *person* (AP24): the class
# (Jahrgangsstufe) the child is in and the school they attend. The card shows
# them, so they belong here -- they carry no answer and no id.
ENTITY_STATUS_FIELDS: tuple[str, ...] = (
    "phase",
    "child_id",
    "child_name",
    "grade",
    "school_type",
    "locked",
    "locked_until",
    "challenge_issued_at",
    "challenge_due_at",
    "challenge_expiry_minutes",
    "attempts_used",
    "max_attempts",
    "expired",
)


def entity_status_view(state: State, child: Child, now: str) -> dict[str, Any]:
    """
    Return the safe status snapshot of one child -- the only view an entity holds.

    Whitelist view over the child's identity and lifecycle scalars, evaluated at
    ``now``: the whole-child phase (``logic/workflow_phases.child_phase``), the
    lockout and the due-window facts of the child's newest *open* challenge
    (``issued_at`` plus ``expiry_minutes``, from which ``challenge_due_at`` is
    derived as the ISO shape the models use). The **person's** school data comes
    along: the class (``grade``) and the school type (``school_type``), both
    facts about the child rather than about the rotation. Nothing else is read
    -- no challenge/task id, no task payload, no result history.
    """
    resolved = {result.challenge_id for result in state.results}
    pending = [
        challenge
        for challenge in state.challenges
        if challenge.child_id == child.child_id and challenge.challenge_id not in resolved
    ]
    view: dict[str, Any] = {
        "phase": child_phase(state, child.child_id, now).value,
        "child_id": child.child_id,
        "child_name": child.name,
        "grade": child.grade,
        "school_type": child.school_type,
        "locked": child_locked(child, now),
        "locked_until": child.locked_until,
        "challenge_issued_at": None,
        "challenge_due_at": None,
        "challenge_expiry_minutes": None,
        "attempts_used": None,
        "max_attempts": None,
        "expired": None,
    }
    if pending:
        challenge = pending[-1]
        issued = datetime.fromisoformat(challenge.issued_at)
        view.update(
            {
                "challenge_issued_at": challenge.issued_at,
                "challenge_due_at": (
                    issued + timedelta(minutes=challenge.expiry_minutes)
                ).isoformat(timespec="seconds"),
                "challenge_expiry_minutes": challenge.expiry_minutes,
                "attempts_used": challenge.attempts_used,
                "max_attempts": challenge.max_attempts,
                "expired": is_expired(challenge, now),
            }
        )
    return view

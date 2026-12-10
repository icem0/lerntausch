"""
Rights model and payload filter for the LernTausch WebSocket surface.

AP11 built the filter and the rights gate; AP13 migrated the rights to core's
model: the authenticated user comes from the **connection**, never from a field
inside ``msg``. Core hands a command handler an ``ActiveConnection`` whose
``user`` slot is a core ``User`` record (``id``, ``name``, ``is_admin``,
``is_owner``, plus the active state -- see ``docs/config_ui.md`` §2.6), and the
viewer follows from that record and the optional ``Child.ha_user_id``:

* **parent** (privilege holder) -- ``user.is_admin`` or ``user.id`` in the entry's
  explicit approver ids; may call every command and sees the whole ``State``
  (answers, history, rules).
* **child** -- ``user.id`` equals a child's ``Child.ha_user_id`` when that account
  link is set, else the child's ``child_id`` (the token a set-up entry without
  account links produces); may only stream their own events, read their own open
  challenge and submit answers to it.
* missing / inactive / unknown connection user -- :exc:`PermissionsRequired`.

The order of the three is the safe one (AP36): an admin is a parent even when
the account is linked to a child, and a **child's** account stays a child even
when the account id is (wrongly) named as an approver -- a child is never a parent.

Core's own gates are the decorators ``require_admin`` (a command needs
``user.is_admin``) and ``ws_require_user`` (an active owner/system user);
neither expresses "admin **or** an explicit approver list", so the check is ours.

Leakage is made impossible *by construction*: every serialiser for a child view
is a **whitelist** that builds a fresh mapping from a fixed set of scalar fields.
The answer-carrying payload keys (``target``/``expected``/``operands``/``operator``
for math, ``correct`` for multiple choice, ``word``/``answers`` for vocabulary)
and the ``task_id`` (which encodes the operands of a math task) never reach a
child view -- they are filtered out by :data:`ANSWER_FIELDS` and never copied
besides. Child views drop every other child, the catalogues and the history.

**AP35 (F9/F14)** split the two views that used to be one: the **entity
attribute** is visible to *every* browser user -- a sibling included -- so it
carries the workflow facts only (:data:`ENTITY_STATUS_FIELDS`) and neither the
**person's** data (name, class, school type) nor the lockout *time*; the
**child view** of the WebSocket API is rights-filtered, so it may carry the
child's **own** person data (:func:`child_status_view`) and the options of a
multiple-choice task (without the key that names the right one). **AP62** gave
the **parent** view a list of its own -- the answers that wait for a
confirmation (:func:`pending_approvals_view`) -- which the child view lacks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from homeassistant.exceptions import Unauthorized

from .logic import State, state_to_json, validate_state
from .status_views import (
    CHILD_STATUS_FIELDS,
    ENTITY_STATUS_FIELDS,
    child_status_view,
    entity_status_view,
)
from .ws_parent_view import pending_approvals_view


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
    "CHILD_STATUS_FIELDS",
    "ENTITY_STATUS_FIELDS",
    "ROLE_CHILD",
    "ROLE_PARENT",
    "Viewer",
    "child_open_challenge",
    "child_status_view",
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

# The payload keys that carry or identify **the answer** -- never in a child
# view, never in a shared entity attribute. ``options`` is deliberately *not*
# one of them: the option texts are the alternatives of the question, and only
# ``correct`` (the index or the text of the right one) turns them into the
# answer. A multiple-choice task is not answerable without its options
# (AP35/F14), so the options travel with the question and the answer stays
# behind.
ANSWER_FIELDS: tuple[str, ...] = (
    "target",
    "expected",
    "operands",
    "operator",
    "correct",
    "answers",
    "word",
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
    An admin is a parent, an account that is linked to a child is that child,
    and an explicitly approved account id is a parent as well (**Q6**).

    The order is the safe one: an **admin** stays a parent even when the
    account is linked to a child (an admin has to be able to administer), and a
    **child's** account stays a child even when the account id is (wrongly)
    named as an approver -- a child is never a parent, and the Options dialog
    refuses such an account anyway (AP36). An account that is neither has no
    rights at all.
    """
    if user is None:
        msg = "websocket: the connection carries no authenticated user"
        raise PermissionsRequired(msg)
    if not user.is_active:
        msg = f"websocket: user {user.id!r} is not active"
        raise PermissionsRequired(msg)
    if user.is_admin:
        return Viewer(ROLE_PARENT, user.id)
    for child in state.children:
        linked = child.ha_user_id if child.ha_user_id is not None else child.child_id
        if linked == user.id:
            return Viewer(ROLE_CHILD, user.id, child.child_id)
    if user.id in approver_ids:
        return Viewer(ROLE_PARENT, user.id)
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
    Serialise one open challenge for a child: id, kind, question and options.

    Whitelist view -- nothing else is read. The payload goes through
    :func:`sanitize_task_payload` first, so only ``question`` and ``options``
    can reach the view: targets, the correct option index/option text, accepted
    spellings and operands cannot leak.

    The **options** of a multiple-choice task belong here (AP35/F14): without
    them a multiple-choice task cannot be answered at all, since
    ``logic/checkers.check_mc`` wants an option index or an option text. They
    travel without ``correct`` -- the key that names the right one -- so the
    child still has to choose.
    """
    payload = sanitize_task_payload(challenge.task)
    view: dict[str, Any] = {
        "challenge_id": challenge.challenge_id,
        "kind": challenge.task.kind.value,
        "question": str(payload.get("question", "")),
    }
    options = payload.get("options")
    if isinstance(options, (list, tuple)):
        view["options"] = [str(option) for option in options]
    return view


def sanitize_task_payload(task: Task) -> dict[str, Any]:
    """
    Return the payload of a task without the fields that carry the answer.

    The whitelist of the answer-carrying keys is :data:`ANSWER_FIELDS`: the
    expected result of a math task, the right option of a multiple-choice task
    and the term of a vocabulary task. Everything else -- the question, the
    options of a multiple-choice task -- stays, because it is what the child
    needs to answer at all.
    """
    return {
        key: value
        for key, value in task.payload.items()
        if key not in ANSWER_FIELDS
    }


def filter_payload(
    viewer: Viewer,
    state: State,
    now: str,
    repair_issues: tuple[str, ...] = (),
) -> dict[str, Any]:
    """
    Produce the view-appropriate document for ``viewer``.

    A parent receives the full ``state_to_json`` document plus the repair notes
    of the entry -- the approver information lives on this rights-filtered
    surface, not in a ``persistent_notification`` every account may read
    (AP35/F7) -- and the list of the answers that wait for a confirmation
    (AP62, :func:`pending_approvals_view`). A child receives a minimal document
    containing their own status (:func:`child_status_view`) and their own *open*
    challenges (id, kind, question and the options of a multiple-choice task);
    no other children, no task/rule catalogues, no result history.
    """
    validate_state(state)
    if is_parent(viewer):
        return {
            **state_to_json(state),
            "repair_issues": list(repair_issues),
            "pending_approvals": pending_approvals_view(state),
        }
    child_id = viewer.child_id or ""
    resolved = {result.challenge_id for result in state.results}
    open_here = [
        child_open_challenge(challenge)
        for challenge in state.challenges
        if challenge.child_id == child_id and challenge.challenge_id not in resolved
    ]
    child = next((one for one in state.children if one.child_id == child_id), None)
    return {
        "viewer": child_id,
        "status": child_status_view(state, child, now) if child is not None else {},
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
    Diff two state documents into lifecycle events.

    ``offered``/``graded``/``lockout`` and -- since **AP59** (**Q18**) --
    ``approval``: a decision changes an existing result instead of adding one,
    so comparing ids alone would leave the child's card waiting forever. Only
    identity/verdict fields are emitted, never task payloads.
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
    before_approval = {result.challenge_id: result.approval for result in before.results}
    for result in after.results:
        if result.challenge_id not in before_results:
            events.append(
                {
                    "type": "lerntausch/state",
                    "event": "graded",
                    "challenge_id": result.challenge_id,
                    "child_id": result.child_id,
                    "correct": result.correct,
                    "approval": result.approval.value,
                }
            )
            continue
        # **AP59**: the decision changed the result, not its id.
        if before_approval.get(result.challenge_id) is not result.approval:
            events.append(
                {
                    "type": "lerntausch/state",
                    "event": "approval",
                    "challenge_id": result.challenge_id,
                    "child_id": result.child_id,
                    "correct": result.correct,
                    "approval": result.approval.value,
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

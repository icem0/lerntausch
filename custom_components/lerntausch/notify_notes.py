"""
The notes of the notification layer.

A **note** is the model of one notification: its kind, its tag (the handle that
makes it replaceable), its title, its message and the safe data it carries.
This module owns the notes and their builders; the delivery -- a notify service
of the child's own target, a persistent notification for the approver -- lives
in :mod:`custom_components.lerntausch.notify_helper`.

Two families:

* the **child-facing** kinds (``offer``, ``pending``) are built per child and
  carry the workflow facts of **that** child (the whitelist of
  :func:`custom_components.lerntausch.status_views.entity_status_view`, which
  holds no data about a person);
* the **parent-facing** kinds (``answered``, ``approval``, ``expired``,
  ``lockout`` -- **Q15**'s events with a parent-side meaning, AP56) are
  entry-wide and **generic**: a parent's notify target is a notify service of
  the house, so the outcome, the attempts and the child's name stay on the
  rights-filtered WebSocket view (AP35/F7).

The third group, the **approver-facing** note, is that fallback of **Q15**'s
" Eltern (eigenes Ziel, sonst generische persistent_notification)".

Neither family ever names a task, a challenge or an answer: an AP02 ``task_id``
is a slug of its operands, so it *is* the answer
(``docs/entities_notifications.md`` §5).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

from .const import (
    NOTIFICATION_KINDS_APPROVER,
    NOTIFICATION_KINDS_CHILD,
    NOTIFICATION_KINDS_PARENT,
    NOTIFY_TAG_PREFIX,
)
from .logic.approvals import pending_approvals
from .logic.workflow_phases import child_locked, is_expired, is_expiry_miss
from .status_views import entity_status_view
from .texts import clock_time

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .logic import State
    from .texts import Texts

__all__ = [
    "CHILD_FACING_KINDS",
    "PARENT_FACING_KINDS",
    "TAG_SEPARATOR",
    "NotificationNote",
    "approver_note",
    "child_facing_notes",
    "notification_tag",
]

TAG_SEPARATOR = "_"

# The three groups of :data:`custom_components.lerntausch.const.NOTIFICATION_KINDS`:
# the approver-facing one is the generic sidebar pointer, the child-facing and
# the parent-facing ones name which events a note is *built* for -- and the
# matrix of **Q15** decides per entry which of those notes go out.
CHILD_FACING_KINDS: frozenset[str] = NOTIFICATION_KINDS_CHILD
PARENT_FACING_KINDS: frozenset[str] = NOTIFICATION_KINDS_PARENT

# Every text of a note comes from the translation files (``exceptions`` section,
# keys ``notify_<kind>_title``/``notify_<kind>_message``) in the language Home
# Assistant is set to, see :mod:`custom_components.lerntausch.texts`. The generic
# approver note (AP35/F7) is a constant text: it names no child, no outcome, no
# attempt count and no time.


class NotificationNote(TypedDict):
    """One notification record: its kind, tag, title, message and safe data."""

    kind: str
    tag: str
    title: str
    message: str
    data: dict[str, object]
    child_id: str | None


def notification_tag(
    entry_id: str,
    kind: str,
    child_id: str | None = None,
) -> str:
    """
    Return the tag of one notification: prefix, entry, kind and optional child.

    ChoreOps prefixes its tags so that a notification of one kind replaces the one
    of the same kind instead of accumulating (``docs/choreops_api.md`` §2, risk F);
    the entry id is in there too, because two LernTausch entries may run the same
    child id. ``repair`` has no child and therefore gets no child part.

    The tag is the ``notification_id`` of a persistent notification, which every
    account may read -- so the approver note carries no child in its tag
    (AP35/F7).
    """
    parts = [NOTIFY_TAG_PREFIX, entry_id, kind]
    if child_id is not None:
        parts.append(child_id)
    return TAG_SEPARATOR.join(parts)


def _note(
    entry_id: str,
    kind: str,
    child_id: str | None,
    title: str,
    message: str,
    data: Mapping[str, object],
    *,
    family: str = "child",
) -> NotificationNote:
    """Return one notification record: its tag, title, message and safe data."""
    groups = {
        "child": CHILD_FACING_KINDS,
        "parent": PARENT_FACING_KINDS,
        "approver": NOTIFICATION_KINDS_APPROVER,
    }
    allowed = groups.get(family)
    if allowed is None or kind not in allowed:
        msg = f"notify_notes: kind {kind!r} is not {family}-facing"
        raise ValueError(msg)
    return {
        "kind": kind,
        "tag": notification_tag(entry_id, kind, child_id),
        "title": title,
        "message": message,
        "data": dict(data),
        "child_id": child_id,
    }


def child_facing_notes(
    state: State,
    entry_id: str,
    now: str,
    texts: Texts,
) -> tuple[NotificationNote, ...]:
    """
    Return one child-facing note per child that can act now.

    A locked child gets none -- the offer would be refused by the workflow, and what
    a child cannot do, the approver sees on the rights-filtered WebSocket view.
    Otherwise there is exactly one thing a child can act on: an open challenge
    still inside its due window is ``pending`` and says when that window closes,
    while no open challenge -- or one already past its window, which the workflow
    auto-misses -- is an ``offer``, the notification form of "press the button".

    A note names **its own** child and carries the workflow facts of that child
    (the whitelist of :func:`custom_components.lerntausch.status_views.entity_status_view`,
    which holds no data about a person). What the note does *not* carry is the
    data of a sibling -- and it may not reach a sibling's device either: the
    note goes to the notify target of that child alone (AP35/F8).
    """
    notes: list[NotificationNote] = []
    for child in state.children:
        view = entity_status_view(state, child, now)
        if view["locked"]:
            continue
        issued = view["challenge_issued_at"] is not None
        if issued and view["expired"] is False:
            kind = "pending"
        elif not issued or view["expired"] is True:
            kind = "offer"
        else:
            continue
        values = {
            "name": child.name,
            "due": clock_time(view["challenge_due_at"]),
            "used": view["attempts_used"],
            "max": view["max_attempts"],
        }
        title = texts(f"notify_{kind}_title", **values)
        message = texts(f"notify_{kind}_message", **values)
        notes.append(
            _note(
                entry_id,
                kind,
                child.child_id,
                title,
                message,
                {"status": view},
                family="child",
            )
        )
    return tuple(notes)


def approver_note(
    state: State,
    entry_id: str,
    now: str,
    repair_issues: tuple[str, ...],
    texts: Texts,
) -> NotificationNote | None:
    """
    Return the generic approver note the state implies -- or ``None``.

    Core's persistent notifications are readable by **every** account: the
    ``persistent_notification/subscribe`` command has no admin gate, so a child
    reads the notes of its parent as well. The approver information -- the
    outcome, the attempts, the lockout time, the child's name -- may therefore
    not travel that way (AP35/F7).

    What remains is a pointer: one note per entry, with a **constant** text that
    names no child, no outcome and no time. The details are on the
    rights-filtered WebSocket surface instead: the parent sees the whole state
    (the children with their lockouts, the results with their attempts) and the
    lifecycle events of the rotation.

    The note exists while there is something to look at -- a running lockout, a
    recorded outcome or a repair note -- and is dismissed when there is not.
    """
    if not _approver_has_news(state, now, repair_issues):
        return None
    return _note(
        entry_id,
        "approver",
        None,
        texts("notify_approver_title"),
        texts("notify_approver_message"),
        {},
        family="approver",
    )


def _approver_has_news(
    state: State,
    now: str,
    repair_issues: tuple[str, ...],
) -> bool:
    """Say whether the approver has something to look at on the card."""
    if repair_issues:
        return True
    if any(child_locked(child, now) for child in state.children):
        return True
    return bool(state.results)


def _window_closed(state: State, now: str) -> bool:
    """
    Say whether a due window closed -- an open challenge past it or an auto-miss.

    The workflow records the auto-miss **at** the moment the window closed
    (:func:`custom_components.lerntausch.logic.workflow_phases.is_expiry_miss`), so a
    result of one is the fact "a window closed" the parent is told about, and an
    open challenge already past its window is the same fact before that auto-miss
    got written down.
    """
    resolved = {result.challenge_id for result in state.results}
    open_ones = [
        challenge
        for challenge in state.challenges
        if challenge.challenge_id not in resolved
    ]
    if any(is_expired(challenge, now) for challenge in open_ones):
        return True
    return any(
        is_expiry_miss(challenge, result)
        for result in state.results
        for challenge in state.challenges
        if challenge.challenge_id == result.challenge_id
    )


# The parent-facing texts are **generic** like the approver pointer, because a
# parent's notify target is a notify service of the house -- the details stay on
# the rights-filtered WebSocket view (AP35/F7).

# The order the notes are reported in, so one state always gives one tuple.
_PARENT_EVENT_ORDER: tuple[str, ...] = ("answered", "approval", "expired", "lockout")


def parent_facing_notes(
    state: State,
    entry_id: str,
    now: str,
    repair_issues: tuple[str, ...],
    texts: Texts,
) -> tuple[NotificationNote, ...]:
    """
    Return the entry-wide notes a **parent** may be told about.

    These are the events that have a parent-side meaning: an outcome was
    recorded, a parent has to confirm, a window closed, a child is locked. A
    parent is not linked to one child (**Q3**'s subentries stay the source of
    truth, a ``parent`` subentry grants no right), so a note never names a
    child, an outcome or an attempt count -- the same whitelist reason the
    approver pointer has (AP35/F7).

    The notes are **facts of the state**, not decisions of the matrix: whether
    one of them goes out is answered in the delivery layer by
    ``notify_allowed`` of :mod:`custom_components.lerntausch.logic.options`, and
    neither a switch nor a Ruhefenster may hide a fact from the workflow itself
    (**§13.4**'s Leitplanken).

    The **approval** note is the one of the four that names a **task of the
    parents**: it exists while an answer waits for a confirmation
    (:func:`custom_components.lerntausch.logic.approvals.pending_approvals`) --
    the request every parent of the entry may answer (AP101). A repair note
    counts as news too: it is something a parent has to look at.
    """
    closed = _window_closed(state, now)
    news = {
        "answered": bool(state.results),
        "approval": bool(pending_approvals(state)) or bool(repair_issues),
        "expired": closed,
        "lockout": any(child_locked(child, now) for child in state.children),
    }
    return tuple(
        _note(
            entry_id,
            kind,
            None,
            texts(f"notify_{kind}_title"),
            texts(f"notify_{kind}_message"),
            {},
            family="parent",
        )
        for kind in _PARENT_EVENT_ORDER
        if news[kind]
    )

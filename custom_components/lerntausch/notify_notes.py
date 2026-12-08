"""
The notes of the notification layer (AP17, AP35).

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
* the **approver-facing** note is **generic**: core registers
  ``persistent_notification/subscribe`` without an admin gate, so every
  account -- a child included -- may read it. The approver information (the
  outcome, the attempts, the lockout time, the repair notes) is on the
  rights-filtered WebSocket view instead (AP35/F7).

Neither half ever names a task, a challenge or an answer: an AP02 ``task_id``
is a slug of its operands, so it *is* the answer
(``docs/entities_notifications.md`` §5).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

from .const import (
    NOTIFICATION_KINDS,
    NOTIFICATION_KINDS_APPROVER,
    NOTIFY_TAG_PREFIX,
)
from .logic.workflow_phases import child_locked
from .status_views import entity_status_view

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .logic import State

__all__ = [
    "APPROVER_MESSAGE",
    "APPROVER_TITLE",
    "CHILD_FACING_KINDS",
    "TAG_SEPARATOR",
    "NotificationNote",
    "approver_note",
    "child_facing_notes",
    "notification_tag",
]

TAG_SEPARATOR = "_"

# The two halves of :data:`custom_components.lerntausch.const.NOTIFICATION_KINDS`:
# the approver-facing ones are listed there, the rest are child-facing, and a note
# may only carry a kind of the group that renders it.
CHILD_FACING_KINDS: frozenset[str] = frozenset(NOTIFICATION_KINDS) - NOTIFICATION_KINDS_APPROVER

# The generic approver note (AP35/F7): a constant text, so it names no child, no
# outcome, no attempt count and no time -- everything a persistent notification
# can be read by would show it to every account of the house.
APPROVER_TITLE = "LernTausch"
APPROVER_MESSAGE = (
    "LernTausch: the learning rotation changed. "
    "The LernTausch card shows the details."
)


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
    approver: bool,
) -> NotificationNote:
    """Return one notification record: its tag, title, message and safe data."""
    allowed = NOTIFICATION_KINDS_APPROVER if approver else CHILD_FACING_KINDS
    if kind not in allowed:
        group = "approver-facing" if approver else "child-facing"
        msg = f"notify_helper: kind {kind!r} is not {group}"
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
            title = f"{child.name}: challenge still open"
            message = (
                f"{child.name} has a challenge still open, due before "
                f"{view['challenge_due_at']} ({view['attempts_used']} of "
                f"{view['max_attempts']} attempts used)."
            )
        elif not issued or view["expired"] is True:
            kind = "offer"
            title = f"{child.name}: no challenge open"
            message = f"{child.name} has no open challenge; press the offer button."
        else:
            continue
        notes.append(
            _note(
                entry_id,
                kind,
                child.child_id,
                title,
                message,
                {"status": view},
                approver=False,
            )
        )
    return tuple(notes)


def approver_note(
    state: State,
    entry_id: str,
    now: str,
    repair_issues: tuple[str, ...],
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
        APPROVER_TITLE,
        APPROVER_MESSAGE,
        {},
        approver=True,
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

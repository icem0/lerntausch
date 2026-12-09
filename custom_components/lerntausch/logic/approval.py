"""
The **approval** of a graded answer (**AP59**, **Q18** of §13).

A correct answer to a task of a rule that wants a parent's confirmation is not
a reward yet: it waits in ``pending`` until a parent grants or denies it. The
marker lives on the ``TaskResult`` and has four values:

* ``auto`` -- nobody was asked for an approval. Every result written before
  AP59 says this, and so does a rule without ``require_approval``, which keeps
  such a result behaving exactly as before;
* ``pending`` -- the answer is correct, the rule asks for approval and nobody
  has decided yet (the lifecycle phase ``awaiting_approval``);
* ``granted`` -- a parent confirmed the answer; the privilege of its rule is
  unlocked now;
* ``denied`` -- a parent refused the answer. The answer stays recorded, the
  privilege is not unlocked -- a refusal is a decision, not a lost answer.

``auto`` and ``granted`` are the **approved** ones (:func:`is_approved`) and
unlock the privilege of their rule; ``pending`` and ``denied`` do not. That is
the whole rule, and it is why the marker is one field instead of a boolean: a
boolean cannot tell "not asked" from "asked, not answered yet".
"""

from __future__ import annotations

from enum import StrEnum

__all__ = ["APPROVAL_VALUES", "Approval", "approval_of", "is_approved", "is_pending"]


class Approval(StrEnum):
    """How far the approval of one correct answer got (**AP59**)."""

    AUTO = "auto"
    PENDING = "pending"
    GRANTED = "granted"
    DENIED = "denied"


APPROVAL_VALUES: tuple[str, ...] = tuple(member.value for member in Approval)


def approval_of(value: object) -> Approval:
    """
    Return the approval a stored value names; ``None``/absent means ``auto``.

    A document written before AP59 carries no marker, and such a result was
    always approved on its own -- typing it as ``auto`` keeps that document
    loading and behaving as it did.
    """
    if value is None:
        return Approval.AUTO
    if isinstance(value, Approval):
        return value
    if isinstance(value, str) and value in APPROVAL_VALUES:
        return Approval(value)
    msg = f"approval: expected one of {APPROVAL_VALUES}, got {value!r}"
    raise ValueError(msg)


def is_approved(approval: Approval) -> bool:
    """Return whether the approval lets the result unlock its rule's privilege."""
    return approval in (Approval.AUTO, Approval.GRANTED)


def is_pending(approval: Approval) -> bool:
    """Return whether a parent still has to decide about the answer."""
    return approval is Approval.PENDING

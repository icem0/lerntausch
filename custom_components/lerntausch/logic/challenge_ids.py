"""
The opaque challenge id (AP40).

A challenge id is the handle every child sees: the WebSocket views, the
transition events and the notifications all carry it. Before AP40 it was built
as ``ch-<child_id>-<task_id>-<index>`` -- and a task id is a slug of the
question (``math-7-3``), so the *task* stood in the payload of every child. The
config flow even accepts an **explicit** task id, so an id that spells the
answer out ("4") travelled to every child as well.

The id is therefore a **one-way digest**: it is derived from the child, the
task and the index, and it spells out none of them. The index stays readable --
it is the counter of the child's challenges and says nothing about the task.

The digest is **stable**: the same child, the same task and the same index
always give the same id, so a document that is stored, loaded and stored again
keeps its ids -- and two challenges of one child never share one.

The invariant this module protects: **no id that reaches a child encodes the
answer of its task.** The task id is the parent's own naming (and it may spell
the answer out), so it must not travel to a child -- and the challenge id is
the one place where it did.
"""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import State, Task

__all__ = [
    "CHALLENGE_ID_DIGEST_LENGTH",
    "CHALLENGE_ID_DOMAIN",
    "challenge_id_digest",
    "new_challenge_id",
]

#: The domain separation of the digest: the numbers of a challenge id are
#: computed for this purpose alone, so the same digits mean something else
#: somewhere else.
CHALLENGE_ID_DOMAIN = "lerntausch/challenge/v1"

#: How many hex characters the digest of a challenge id has (64 bits).
CHALLENGE_ID_DIGEST_LENGTH = 16


def challenge_id_digest(child_id: str, task_id: str, index: int) -> str:
    """
    Return the digest of one challenge: child, task and index, one way.

    The digest is a SHA-256 over the three parts, so the same challenge always
    gets the same digest, while the task id cannot be read back out of it.
    """
    material = f"{CHALLENGE_ID_DOMAIN}|{child_id}|{task_id}|{index}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:CHALLENGE_ID_DIGEST_LENGTH]


def new_challenge_id(state: State, child_id: str, task: Task) -> str:
    """
    Derive a fresh challenge id unique across ``state.challenges``.

    The id is ``ch-<child_id>-<digest>-<index>``: the **digest** hides the
    task (AP40 -- a task id is a slug of the question and may spell the answer
    out), the index stays readable because it is only the counter of the
    child's challenges.

    The index is the **highest** index this child has used, plus one -- not the
    number of its challenges. The two differ as soon as a challenge is pruned
    (the history keeps a window, ``prune_history``), and with the count the id
    would be handed out twice: a duplicated ``challenge_id`` breaks
    ``validate_state``, so the document could not be loaded any more and the
    entry would not set up.
    """
    prefix = f"ch-{child_id}-"
    highest = -1
    for challenge in state.challenges:
        if not challenge.challenge_id.startswith(prefix):
            continue
        suffix = challenge.challenge_id.rsplit("-", 1)[-1]
        if not suffix.isdigit():
            continue
        highest = max(highest, int(suffix))
    index = highest + 1
    digest = challenge_id_digest(child_id, task.task_id, index)
    return f"{prefix}{digest}-{index}"

"""
The parent's list of the answers that wait for a confirmation (AP62).

**AP59** gave a correct answer a lifecycle: ``answered -> awaiting_approval ->
granted|denied``. A correct answer to a rule with ``require_approval`` waits in
``pending`` until a parent grants or denies it, and the two commands that
decide about it (``lerntausch/approve_answer`` and ``lerntausch/deny_answer``)
address one ``challenge id``.

The parent's document carried the whole state, so a frontend had to dig through
it to find the answers that wait. This module is that list: one **whitelist**
record per waiting answer, with the child it belongs to, the task it is about
and the answer the child gave -- the facts a parent needs to decide, in the
order the answers came in.

The records are built by construction -- a fresh mapping from a fixed set of
fields -- so nothing but those fields can travel with them. The task payload's
answer-carrying keys (``target``, ``correct``, ``word`` ...) are never copied:
the options of a multiple-choice task travel **without** the key that names the
right one. The answer the child gave does travel, because the parent is the one
who judges it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .logic import TaskKind, pending_approvals

if TYPE_CHECKING:
    from .logic import Child, State, Task

__all__ = ["pending_approvals_view"]


def pending_approvals_view(state: State) -> list[dict[str, Any]]:
    """
    Return the answers of ``state`` that wait for a parent's confirmation.

    One record per waiting answer, in the order
    :func:`logic.approvals.pending_approvals` returns them -- the order the
    answers came in, oldest first. A record names the challenge the decision is
    about, the child it belongs to (its id and its name), the kind and the
    question of the task, the answer the child gave, the attempts it took and
    the moment the answer came in.

    The records are whitelists: a fresh mapping from a fixed set of fields, so
    nothing else can travel with them. The answer-carrying keys of a task
    payload are never copied -- the options of a multiple-choice task travel
    without the key that names the right one -- while the **given answer**
    travels as it is, because the parent is the one who judges it.
    """
    children = {child.child_id: child for child in state.children}
    challenges = {challenge.challenge_id: challenge.task for challenge in state.challenges}
    catalogue = {task.task_id: task for task in state.tasks}
    records: list[dict[str, Any]] = []
    for result in pending_approvals(state):
        task = challenges.get(result.challenge_id)
        if task is None:
            task = catalogue.get(result.task_id)
        options = _options(task)
        extra: dict[str, Any] = {}
        if options is not None:
            extra["options"] = options
        records.append(
            {
                "challenge_id": result.challenge_id,
                "child_id": result.child_id,
                "child_name": _child_name(children, result.child_id),
                "kind": task.kind.value if task is not None else "",
                "question": _question(task),
                **extra,
                "given_answer": result.given_answer,
                "attempts": result.attempts,
                "resolved_at": result.resolved_at,
            }
        )
    return records


def _child_name(children: dict[str, Child], child_id: str) -> str:
    """Return the name of the child a waiting answer belongs to."""
    child = children.get(child_id)
    return child.name if child is not None else ""


def _question(task: Task | None) -> str:
    """Return the question of a task, or an empty string when it carries none."""
    if task is None:
        return ""
    question = task.payload.get("question")
    return question if isinstance(question, str) else ""


def _options(task: Task | None) -> list[str] | None:
    """
    Return the options of a multiple-choice task, or ``None`` for the other kinds.

    The list holds the option texts only: the key that names the right one
    (``correct``) is not part of it, so the record cannot say which option was
    right -- the parent judges the answer the child gave. A task of another kind
    has no options at all, so its record carries no such key.
    """
    if task is None or task.kind is not TaskKind.MC:
        return None
    options = task.payload.get("options")
    if not isinstance(options, (list, tuple)):
        return None
    return [str(option) for option in options]

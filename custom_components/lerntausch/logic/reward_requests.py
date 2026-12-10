"""
The **reward request** of AP61 (Q20 of ``docs/WORKINGPLAN.md`` §13).

A *reward request* is the pending half of the AP61 contract: somebody (a
parent, an automation or -- from AP76 on -- the ChoreOps bridge) asks the entry
to assign a child the task of a **privilege**. The request itself is what the
two events of the contract report on:

* the request names the **privilege** (and with it the rule that unlocks it),
* the request names its **source** -- ``service`` for the public
  ``lerntausch.request_reward`` action, ``choreops`` for the internal path the
  ChoreOps bridge uses (AP76). The source is a **fixed selection**, never a
  free text a caller could invent (**Q12**);
* the request may carry a **reason**, the free text the parent typed. It is the
  only free text of the contract, and it travels into the event so that the
  caller can tell *why* the reward was asked for.

The **registry** (:class:`RewardRequests`) holds the open requests of one entry,
keyed by the challenge id they belong to. It is deliberately *not* part of the
AP02 document: a request is a transient annotation of one open challenge, and
the decision that answers it removes it again (see :meth:`RewardRequests.take`).

The **selection** of the task is deterministic on purpose: a request names one
privilege, and the task of that privilege's rule is picked by the rule's own
order -- the first task of the rule the child may still solve. A random pick
would make the same request offer different tasks, which an automation that
watches the events cannot rely on.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .approval import is_approved
from .selector import grade_matches
from .task_filters import task_allowed

if TYPE_CHECKING:
    from .models import Rule, State, Task

#: The source of a request that came in through the public
#: ``lerntausch.request_reward`` action.
REWARD_SOURCE_SERVICE = "service"
#: The source of a request the **ChoreOps bridge** asked for (AP76). The value
#: is a fixed selection -- a caller cannot name a third source (**Q12**).
REWARD_SOURCE_CHOREOPS = "choreops"
#: Every source the contract knows. A request with another source is refused.
REWARD_SOURCES: tuple[str, ...] = (REWARD_SOURCE_SERVICE, REWARD_SOURCE_CHOREOPS)

__all__ = [
    "REWARD_SOURCE_CHOREOPS",
    "REWARD_SOURCE_SERVICE",
    "REWARD_SOURCES",
    "RewardRequest",
    "RewardRequests",
    "request_task",
    "reward_event_data",
    "rule_for_privilege",
]


@dataclass(frozen=True)
class RewardRequest:
    """
    One open reward request: the privilege, where it came from and why.

    ``privilege`` is the name the entry's rule subentries use
    (``logic.rules.PRIVILEGE_KEY``), so the request names a privilege the entry
    really unlocks and not an arbitrary string. ``source`` is one of
    :data:`REWARD_SOURCES`; ``reason`` is the parent's own words and may be
    ``None`` -- the event then carries no reason at all. ``child_id`` is the
    child the request was made for: the event names it, so a caller knows who
    the reward was for without looking the challenge up.
    """

    privilege: str
    source: str
    reason: str | None = None
    child_id: str = ""


class RewardRequests:
    """
    The open reward requests of one entry, keyed by their challenge id.

    The registry is the memory of the coordinator (a runtime fact, like the
    rewards and the parents it already holds): a request lives from the moment
    the challenge is offered until the decision that answers it, and
    :meth:`take` removes it in that moment -- so the reason of one request can
    never leak into the decision about another one.
    """

    def __init__(self) -> None:
        """Start without an open request."""
        self._requests: dict[str, RewardRequest] = {}

    def register(self, challenge_id: str, request: RewardRequest) -> None:
        """Remember the request that belongs to ``challenge_id``."""
        self._requests[challenge_id] = request

    def get(self, challenge_id: str) -> RewardRequest | None:
        """Return the request of ``challenge_id`` without removing it."""
        return self._requests.get(challenge_id)

    def open_requests(self) -> tuple[RewardRequest, ...]:
        """
        Return every open request, in the order they were made.

        The bridge of **AP76** asks whether a request of its own is still
        open -- one open challenge per child and reward -- and the caller
        wants to see what is open without taking it away.
        """
        return tuple(self._requests.values())

    def take(self, challenge_id: str) -> RewardRequest | None:
        """
        Return the request of ``challenge_id`` and remove it.

        This is how the decision consumes the request: the reason and the source
        of a request reach the event exactly once, and the registry does not
        keep a request whose challenge is already decided.
        """
        return self._requests.pop(challenge_id, None)

    def clear(self) -> None:
        """Forget every open request (an entry that reloads starts clean)."""
        self._requests.clear()

    def __contains__(self, challenge_id: object) -> bool:
        """Report whether a request is open for ``challenge_id``."""
        return challenge_id in self._requests

    def __len__(self) -> int:
        """Return how many requests are open."""
        return len(self._requests)


def rule_for_privilege(state: State, privilege: str) -> Rule | None:
    """
    Return the rule that unlocks ``privilege``, or ``None`` when no rule does.

    The rules of the entry are unique in their privilege (``logic.rules``
    refuses a duplicate), so the privilege names **one** rule -- and a privilege
    no rule unlocks belongs to no rule of this entry at all.
    """
    for rule in state.rules:
        if rule.privilege == privilege:
            return rule
    return None


def request_task(state: State, child_id: str, rule: Rule) -> Task | None:
    """
    Return the task a request for ``rule`` assigns to ``child_id``.

    The choice is deterministic: the tasks of the rule in the rule's own order,
    skipping the ones the child has already solved (a solved task would not
    unlock the privilege any more), the ones the child's own task filters forbid
    (**AP58**/Q17) and the ones whose class does not fit the child (the rule
    the selector follows). ``None`` means the rule has no task left for this
    child -- there is nothing to offer.
    """
    child = next((one for one in state.children if one.child_id == child_id), None)
    if child is None:
        return None
    solved = {
        result.task_id
        for result in state.results
        if result.correct and result.child_id == child_id and is_approved(result.approval)
    }
    known = {task.task_id: task for task in state.tasks}
    for task_id in rule.task_ids:
        task = known.get(task_id)
        if task is None or task.task_id in solved:
            continue
        if not task_allowed(child, task):
            continue
        if not grade_matches(child, task):
            continue
        return task
    return None


def reward_event_data(
    challenge_id: str,
    child_id: str,
    privilege: str,
    source: str,
    reason: str | None = None,
) -> dict[str, object]:
    """
    Return the payload of a reward event.

    The payload names **handles only**: the challenge, the child, the privilege,
    the source and -- when the parent gave one -- the reason. It carries no
    answer and no task payload, the same way the WebSocket views drop the
    answer-carrying keys (``ws_payload_filter.ANSWER_FIELDS``): a task id is a
    slug of its operands and would therefore be the answer.
    """
    data: dict[str, object] = {
        "challenge_id": challenge_id,
        "child_id": child_id,
        "privilege": privilege,
        "source": source,
    }
    if reason:
        data["reason"] = reason
    return data

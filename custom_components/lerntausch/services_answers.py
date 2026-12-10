"""
The two **approval** actions of the parent (**AP59**, **Q18** of §13).

A correct answer to a rule with ``require_approval`` waits in
``awaiting_approval``: nobody has granted the privilege, and the reward of
**Q19** (the entity action of AP60) must not have run. These two handlers are
the parent's decision, and they are the only way out of that phase:

* ``lerntausch_approve_answer`` -- grant it; the privilege of the rule is
  unlocked exactly as a plain correct answer unlocked it before AP59, and the
  **reward** of that privilege runs with it (AP60: the entity action happens
  **after** the approval, never before it);
* ``lerntausch_deny_answer`` -- refuse it; the answer stays in the history with
  ``approval = denied``, no privilege is unlocked, and the reward runs its
  optional ``revert_action`` -- the counter-action of a reward that did not
  happen (AP60/**Q19**).

**AP61** (**Q20**) hangs the two reward events on these two handlers: the
decision that answers a *reward request* is reported on the bus as
``lerntausch_reward_granted`` or ``lerntausch_reward_denied``. The request
itself lives on the coordinator (see the note below on when it is consumed), so
the reason of one request reaches exactly one event and never the next one.

**The request is consumed only by a decision that happened.** The workflow
transition *is* the decision, and it can fail: the child has not answered yet,
the answer was wrong, or it was already decided. Nothing was decided then, so
nothing may be consumed either -- the request stays open, the parent can
decide again as soon as the child has answered, and the reason the parent
typed is not thrown away with a call that never came to a decision. The
request is therefore taken **after** the transition and not before it, and the
take stands right behind it -- without an ``await`` in between -- so a
decision that happened consumes the request exactly once and its reason
reaches exactly one event. A request whose challenge does not exist (any more)
is never delivered, and it blocks no other request: every request has its own
entry, keyed by its challenge id.

They live beside the other handlers, not in :mod:`custom_components.lerntausch.services`,
because that module is at the repository's 400-line budget (AP59 split); the
registration there imports this module and adds both names to
:data:`custom_components.lerntausch.services.SERVICE_NAMES`, so the actions menu
(``services.yaml``), the icons and the translations stay one surface.

The service path's rights gate refuses both to a child
(:data:`custom_components.lerntausch.services_rights.PARENT_ONLY_SERVICES`): an
approval is the parent's word and cannot be given by the child who solved the
task. A **system** context (an automation) is let through, like every action.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .logic import Workflow
from .reward_events import fire_reward_decision
from .services_target import resolve_coordinator

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant

__all__ = ["svc_approve_answer", "svc_deny_answer"]


async def svc_approve_answer(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> str:
    """
    Grant the waiting answer of ``challenge_id`` (parent-only) and persist it.

    Returns the approval marker now stored (``granted``), the value the
    WebSocket handler reports back to the parent's card. A challenge that is
    unknown, answered wrongly or already decided is a ``ValueError`` from
    :mod:`custom_components.lerntausch.logic.approvals`, which the actions UI
    shows as the rejection of the call.

    **AP60**: the reward of the unlocked privilege runs here -- the entity
    action of **Q19** happens after the parent's word and never before it.

    **AP61**: a challenge that carries a **reward request** reports its grant
    as ``lerntausch_reward_granted``. The request is taken out of the
    coordinator **after** this transition succeeded -- a transition that fails
    (the child has not answered yet) leaves the request and its reason open,
    so the parent can decide again later.
    """
    coordinator = resolve_coordinator(hass, call_data)
    challenge_id = str(call_data["challenge_id"])
    before = coordinator.state
    coordinator.state = Workflow().approve(
        before,
        challenge_id,
        coordinator.clock(),
        history_days=coordinator.history_days(),
    )
    # The decision happened: now -- and only now -- the request it answers is
    # consumed, so its reason reaches exactly one event.
    request = coordinator.reward_requests.take(challenge_id)
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before)
    fire_reward_decision(
        hass,
        challenge_id,
        request,
        before,
        coordinator.state,
        granted=True,
    )
    return "granted"


async def svc_deny_answer(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> str:
    """
    Refuse the waiting answer of ``challenge_id`` (parent-only) and persist it.

    The result keeps its answer and gets ``denial``; the privilege stays
    locked -- a refusal is a decision, not a lost answer (**Q18**).

    **AP60**: the reward of that privilege runs its ``revert_action`` here, if
    it has one -- the counter-action of a reward that did not happen.

    **AP61**: a challenge that carries a **reward request** reports its refusal
    as ``lerntausch_reward_denied``. The request is taken out of the coordinator
    **after** this transition succeeded -- a transition that fails (the child has
    not answered yet) leaves the request and its reason open, so the parent can
    decide again later.
    """
    coordinator = resolve_coordinator(hass, call_data)
    challenge_id = str(call_data["challenge_id"])
    before = coordinator.state
    coordinator.state = Workflow().deny(
        before,
        challenge_id,
        coordinator.clock(),
        history_days=coordinator.history_days(),
    )
    # The decision happened: now -- and only now -- the request it answers is
    # consumed, so its reason reaches exactly one event.
    request = coordinator.reward_requests.take(challenge_id)
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before)
    fire_reward_decision(
        hass,
        challenge_id,
        request,
        before,
        coordinator.state,
        granted=False,
    )
    return "denied"

"""
The two **approval** actions of the parent.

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
  happen.

**AP61** hangs the two reward events on these two handlers: the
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

from .choreops_report import report_choreops_decision
from .logic import REWARD_SOURCE_CHOREOPS, Workflow
from .reward_events import fire_reward_decision
from .scoring_events import fire_scoring
from .services_rights import CALLER_USER_ID_KEY
from .services_target import resolve_coordinator

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant

__all__ = ["svc_approve_answer", "svc_deny_answer"]


def _caller(call_data: Mapping[str, object]) -> str | None:
    """
    Return the account the call was made for, if there is one.

    The rights gate writes it into the validated call data
    (:data:`custom_components.lerntausch.services_rights.CALLER_USER_ID_KEY`),
    and the WebSocket path writes the account of its connection there. A call
    of an automation has none -- the system context.
    """
    value = call_data.get(CALLER_USER_ID_KEY)
    if isinstance(value, str) and value:
        return value
    return None


async def svc_approve_answer(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
    *,
    user_id: str | None = None,
) -> str:
    """
    Grant the waiting answer of ``challenge_id`` (parent-only) and persist it.

    Returns the approval marker now stored (``granted``), the value the
    WebSocket handler reports back to the parent's card. A challenge that is
    unknown, answered wrongly or already decided is a ``ValueError`` from
    :mod:`custom_components.lerntausch.logic.approvals`, which the actions UI
    shows as the rejection of the call.

    The reward of the unlocked privilege runs here -- the entity
    action of **Q19** happens after the parent's word and never before it.

    A challenge that carries a **reward request** reports its grant
    as ``lerntausch_reward_granted``. The request is taken out of the
    coordinator **after** this transition succeeded -- a transition that fails
    (the child has not answered yet) leaves the request and its reason open,
    so the parent can decide again later.

    The decision is reported to ChoreOps **before** the entity
    action runs (ChoreOps first, the entity action behind it). ``user_id`` is
    the account that decided -- it travels into the context of the ChoreOps
    call, so ChoreOps' own rights check sees a real person.
    """
    coordinator = resolve_coordinator(hass, call_data)
    challenge_id = str(call_data["challenge_id"])
    user_id = user_id or _caller(call_data)
    before = coordinator.state
    coordinator.state = Workflow().approve(
        before,
        challenge_id,
        coordinator.clock(),
        history_days=coordinator.history_days(),
        scoring=coordinator.scoring_rules(),
    )
    # The decision happened: now -- and only now -- the request it answers is
    # consumed, so its reason reaches exactly one event.
    request = coordinator.reward_requests.take(challenge_id)
    fire_scoring(hass, before, coordinator.state)
    await coordinator.async_save()
    await report_choreops_decision(
        coordinator,
        challenge_id,
        request,
        granted=True,
        user_id=user_id,
    )
    # A challenge that came from ChoreOps has already had its reward approved
    # by the bridge: the ChoreOps-reward path of AP79 must not approve it a
    # second time.
    skip = (
        ((request.child_id, request.privilege),)
        if request is not None and request.source == REWARD_SOURCE_CHOREOPS
        else ()
    )
    await coordinator.async_apply_rewards(
        before,
        user_id=user_id,
        skip_choreops=skip,
    )
    fire_reward_decision(
        hass,
        challenge_id,
        request,
        before,
        coordinator.state,
        granted=True,
    )
    await coordinator.async_auto_offer(broadcast_events=False)
    return "granted"


async def svc_deny_answer(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
    *,
    user_id: str | None = None,
) -> str:
    """
    Refuse the waiting answer of ``challenge_id`` (parent-only) and persist it.

    The result keeps its answer and gets ``denial``; the privilege stays
    locked -- a refusal is a decision, not a lost answer.

    The reward of that privilege runs its ``revert_action`` here, if
    it has one -- the counter-action of a reward that did not happen.

    A challenge that carries a **reward request** reports its refusal
    as ``lerntausch_reward_denied``. The request is taken out of the coordinator
    **after** this transition succeeded -- a transition that fails (the child has
    not answered yet) leaves the request and its reason open, so the parent can
    decide again later.

    The refusal is reported to ChoreOps (``choreops.disapprove_reward``)
    before the entity action runs.
    """
    coordinator = resolve_coordinator(hass, call_data)
    challenge_id = str(call_data["challenge_id"])
    user_id = user_id or _caller(call_data)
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
    fire_scoring(hass, before, coordinator.state)
    await coordinator.async_save()
    await report_choreops_decision(
        coordinator,
        challenge_id,
        request,
        granted=False,
        user_id=user_id,
    )
    await coordinator.async_apply_rewards(before, user_id=user_id)
    fire_reward_decision(
        hass,
        challenge_id,
        request,
        before,
        coordinator.state,
        granted=False,
    )
    await coordinator.async_auto_offer(broadcast_events=False)
    return "denied"

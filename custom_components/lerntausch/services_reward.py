"""
The **reward request** of AP61.

``lerntausch.request_reward`` asks an entry to assign a child the task of a
**privilege**: the parent (or an automation) names the child, the privilege and
-- optionally -- the reason, and the entry offers that child the task of the
rule that unlocks the privilege. The child solves the task, the parent decides
about the answer, and the decision is reported on the bus as
``lerntausch_reward_granted`` or ``lerntausch_reward_denied``
(:mod:`custom_components.lerntausch.reward_events`).

Three things are **not** the caller's to decide:

* the **source** of the request is a fixed selection -- ``service`` for this
  action, ``choreops`` for the internal path of the ChoreOps bridge.
  A caller cannot name a third one;
* the **task** is not a field: the request names a privilege, and the task
  follows from the rule that unlocks it. The choice is *deterministic* -- the
  rule's own order, skipping the tasks the child has already solved, the ones
  their filters forbid and the ones whose class does not fit them
  (:func:`custom_components.lerntausch.logic.reward_requests.request_task`) --
  so the same request always offers the same task;
* the **challenge** is created by the ordinary workflow
  (:meth:`custom_components.lerntausch.logic.workflow.Workflow.start_challenge`),
  which keeps every check it has always had: a child who is locked out or
  already has an open challenge gets nothing.

The **privilege** is the one reference the menu cannot offer as a dropdown: a
static ``services.yaml`` does not know which rules an entry has, and Home
Assistant's select selector needs its options in the file. The field is
therefore a text field whose value is checked against the entry's own rules at
call time -- the same way ``lerntausch_link_child`` checks the typed account
against the real user list. A privilege no rule unlocks is refused with a
message that names the ones that do.

The action is **parent-only**: a reward is the parent's to give. A
**system** context (an automation) is let through, like every other action.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .logic import (
    REWARD_SOURCE_SERVICE,
    REWARD_SOURCES,
    RewardRequest,
    Workflow,
    request_task,
    rule_for_privilege,
)
from .notify.delivery import push_child_notifications
from .services_target import resolve_child_id, resolve_entry

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["async_request_reward", "svc_request_reward"]


async def svc_request_reward(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> str:
    """
    Ask the entry to assign a child the task of a privilege (parent-only).

    Returns the id of the challenge that was offered -- the handle the parent's
    card and the automation both use to follow the request.

    The action is **parent-only**: the rights gate is in front of this
    handler, the WebSocket path has its own gate on the connection's user.
    """
    entry_id, coordinator = resolve_entry(hass, call_data)
    child_id = resolve_child_id(hass, str(call_data["child_id"]))
    reason = call_data.get("reason")
    return await async_request_reward(
        hass,
        entry_id,
        coordinator,
        child_id,
        str(call_data["privilege"]),
        reason if isinstance(reason, str) else None,
        source=REWARD_SOURCE_SERVICE,
    )


async def async_request_reward(
    hass: HomeAssistant,
    entry_id: str,
    coordinator: LernTauschCoordinator,
    child_id: str,
    privilege: str,
    reason: str | None,
    *,
    source: str,
) -> str:
    """
    Offer ``child_id`` the task of ``privilege`` and return the challenge id.

    This is the one path both callers share: the public action (source
    ``service``) and -- from AP76 on -- the ChoreOps bridge (source
    ``choreops``). The source is checked against the fixed selection of the
    contract, so no caller can name a third one.

    The request is remembered on the coordinator under the id of the challenge
    it created: the decision that answers it reads the request from there and
    removes it again, so the reason of one request can never travel into the
    event of another one.

    A refusal is a :exc:`ServiceValidationError` -- the error the actions UI
    shows: an unknown child, a privilege no rule unlocks or a rule without a
    task left for that child. The workflow's own rejection (a child who is
    locked out or already has an open challenge) keeps its ``ValueError``, so
    the layer boundary stays visible.
    """
    if source not in REWARD_SOURCES:
        msg = f"request_reward: unknown source {source!r}"
        raise ServiceValidationError(msg)
    state = coordinator.state
    if not any(child.child_id == child_id for child in state.children):
        msg = f"request_reward: unknown child_id {child_id!r}"
        raise ServiceValidationError(msg)
    rule = rule_for_privilege(state, privilege)
    if rule is None:
        known = ", ".join(sorted(one.privilege for one in state.rules)) or "none"
        msg = (
            f"request_reward: unknown privilege {privilege!r}; "
            f"the entry knows: {known}"
        )
        raise ServiceValidationError(msg)
    task = request_task(state, child_id, rule)
    if task is None:
        msg = (
            f"request_reward: no task of the privilege {privilege!r} is left "
            f"for the child {child_id!r}"
        )
        raise ServiceValidationError(msg)
    before = state
    before_ids = {challenge.challenge_id for challenge in state.challenges}
    offered = Workflow().start_challenge(
        state,
        child_id,
        coordinator.clock(),
        budgets=coordinator.budgets(),
        history_days=coordinator.history_days(),
        task=task,
    )
    fresh = [one for one in offered.challenges if one.challenge_id not in before_ids]
    if not fresh:
        msg = f"request_reward: child {child_id!r} produced no new challenge"
        raise ValueError(msg)
    challenge_id = fresh[-1].challenge_id
    # The request is remembered **before** the state is published: the new
    # challenge is on the child's card from that moment on, and a decision
    # that arrives in the same moment (the child answers at once) must find
    # the request -- otherwise the reason and the source of the request never
    # reach the event of the decision.
    coordinator.reward_requests.register(
        challenge_id,
        RewardRequest(
            privilege=privilege,
            source=source,
            reason=reason,
            child_id=child_id,
        ),
    )
    coordinator.state = offered
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before)
    # **One** note for the child: the notification layer builds the notes from
    # the state, so the new challenge is the child's "pending" note -- and the
    # request raises no note of its own, which would be a second one.
    await push_child_notifications(
        hass,
        entry_id,
        coordinator.state,
        coordinator.clock(),
    )
    return challenge_id

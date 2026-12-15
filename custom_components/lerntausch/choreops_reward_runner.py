"""
The **execution** of a reward that is defined in ChoreOps.

A privilege may be fulfilled by an entity action (:mod:`custom_components.
lerntausch.reward_runner`) or by a reward the family already defines in
ChoreOps. This module is the second path: when a privilege is unlocked,
LernTausch **approves** the ChoreOps reward, so ChoreOps books the points and
the reward is granted.

The call is a **direct approval**, not a claim followed by an approval: the
parent's word in LernTausch is what grants the reward, so there is nothing to
claim first. That is also what makes a ``cost_override`` work -- ChoreOps'
``redeem_reward`` checks the reward's *full* price before an override is
known, while ``approve_reward`` checks the override it is given.

Three rules shape the call, and they are the ones of the bridge
(:mod:`custom_components.lerntausch.choreops_report`):

* **the public surface only** -- ``choreops.approve_reward``; no import of
  ChoreOps, no reading of its storage;
* **the names, never ids** -- the reward name comes from the subentry, the user
  name from the child's ``choreops_link`` mapping, and the approver label from
  that mapping as well (the deciding parent's own approver first, the mapping's
  default second, otherwise the deciding account's name);
* **a failure is a repair note** -- a child without a mapping, a reward ChoreOps
  refuses or an instance that does not answer never takes the LernTausch
  approval back. The privilege stays unlocked, the note says what did not run.

A challenge that **came from** ChoreOps is skipped: the bridge has already
approved its reward, and a second approval would charge the child twice.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_report import (
    SERVICE_APPROVE_REWARD,
    actor_name,
    call_choreops,
)
from .logic import granted_pairs

if TYPE_CHECKING:
    from collections.abc import Sequence

    from homeassistant import HomeAssistant

    from .logic import ChoreOpsLink, ChoreOpsReward, State

__all__ = [
    "NOTE_ENTRY_MISMATCH",
    "NOTE_NO_LINK",
    "run_choreops_reward_actions",
]

#: The note of a granted privilege whose child has no ChoreOps mapping.
NOTE_NO_LINK = "choreops_reward_no_link"

#: The note of a configured reward that points into another ChoreOps instance
#: than the child's mapping -- the names would not be found there.
NOTE_ENTRY_MISMATCH = "choreops_reward_entry_mismatch"


async def run_choreops_reward_actions(
    hass: HomeAssistant,
    rewards: Sequence[ChoreOpsReward],
    links: Sequence[ChoreOpsLink],
    before: State,
    after: State,
    *,
    user_id: str | None = None,
    skip: Sequence[tuple[str, str]] = (),
) -> tuple[str, ...]:
    """
    Approve the ChoreOps rewards the transition from ``before`` earned.

    Only a **granted** privilege runs a reward: a refusal or an expiry has
    nothing to grant. A child without a mapping cannot be named to ChoreOps, so
    the pair is reported and skipped; the same holds for a reward of another
    ChoreOps instance than the mapping of the child points into.

    ``user_id`` is the parent who made the decision, if there was one. It is the
    context of the ChoreOps call (so ChoreOps' own rights check sees a real
    person) and it selects the parent's own approver from the mapping.
    """
    by_privilege = {reward.privilege: reward for reward in rewards}
    by_child = {link.child_id: link for link in links}
    skipped = set(skip)
    notes: list[str] = []
    for child_id, privilege in granted_pairs(before, after):
        if (child_id, privilege) in skipped:
            continue
        reward = by_privilege.get(privilege)
        if reward is None:
            continue
        link = by_child.get(child_id)
        if link is None:
            notes.append(f"{NOTE_NO_LINK}: {child_id} ({privilege})")
            continue
        if link.choreops_entry_id != reward.choreops_entry_id:
            notes.append(
                f"{NOTE_ENTRY_MISMATCH}: {child_id} ({privilege}) -- the reward is "
                f"in {reward.choreops_entry_id}, the mapping in {link.choreops_entry_id}",
            )
            continue
        notes += await _run_reward(hass, reward, link, user_id=user_id)
    return tuple(notes)


async def _run_reward(
    hass: HomeAssistant,
    reward: ChoreOpsReward,
    link: ChoreOpsLink,
    *,
    user_id: str | None,
) -> tuple[str, ...]:
    """
    Approve one ChoreOps reward for the child of ``link``.

    A direct approval: the parent's word is what grants the reward, so no
    claim is redeemed first. ``approve_reward`` checks the ``cost_override``
    it is given -- ``redeem_reward`` would check the full price before the
    override is known and refuse a gifted reward to a child without points.
    """
    data: dict[str, object] = {
        "approver_name": await actor_name(hass, link, user_id),
        "user_name": link.user_name,
        "reward_name": reward.reward_name,
        "config_entry_id": reward.choreops_entry_id,
    }
    if reward.cost_override is not None:
        data["cost_override"] = reward.cost_override
    return await call_choreops(
        hass,
        SERVICE_APPROVE_REWARD,
        data,
        user_id=user_id,
        subject=link.child_id,
    )

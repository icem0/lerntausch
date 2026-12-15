"""
The **execution** of a reward's entity action.

The logic layer knows *which* reward a transition concerns
(:mod:`custom_components.lerntausch.logic.reward_transitions`) and *what* an
action becomes (:mod:`custom_components.lerntausch.logic.rewards`); this module
performs the call. It is the only place in the integration that calls a
**foreign** service, and it does so with the two guarantees **§13.4** asks for:

* **no entity without an allowlist** -- only the six actions of **Q19** are
  ever run, and the logic layer has already refused an action the entity's
  domain cannot carry;
* **a missing target is a repair note, not a silent error** -- an entity that
  does not exist (any more) is reported as a note and the call is skipped, so a
  vanished switch never breaks the transition that earned the reward.

The call itself is ``hass.services.async_call`` with the entity as the target,
which is what core documents for an entity action
(``components/homeassistant/__init__.py``: the ``homeassistant`` domain's
``turn_on``/``turn_off`` carry the entity in the service data).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .logic import (
    Reward,
    RewardAction,
    denied_privileges,
    expired_privileges,
    reward_payload,
    reward_service,
    solved_privileges,
)

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .logic import State

__all__ = ["run_reward_actions"]


async def run_reward_actions(
    hass: HomeAssistant,
    rewards: tuple[Reward, ...],
    before: State,
    after: State,
) -> tuple[str, ...]:
    """
    Run the entity actions the transition from ``before`` to ``after`` earned.

    Three things can happen, and each of them has its own action:

    * a **solved** task of the privilege runs the reward's ``action`` -- the
      reward itself, every time a task is solved (not only the first time);
    * a **denied** answer and an **expired** challenge run the reward's
      ``revert_action``, if it has one -- the counter-action of a reward that
      did not happen.

    The notes of what could not be run (an entity that does not exist) are
    returned, so the caller can report them as repair notes instead of
    swallowing them.
    """
    notes: list[str] = []
    by_privilege = {reward.privilege: reward for reward in rewards}
    for privilege in solved_privileges(before, after):
        reward = by_privilege.get(privilege)
        if reward is None:
            continue
        note = await _run(hass, reward, reward.action)
        if note:
            notes.append(note)
    refused = denied_privileges(before, after) + expired_privileges(before, after)
    for privilege in refused:
        reward = by_privilege.get(privilege)
        if reward is None or reward.revert_action is None:
            continue
        note = await _run(hass, reward, reward.revert_action)
        if note:
            notes.append(note)
    return tuple(notes)


def _entity_exists(hass: HomeAssistant, entity_id: str) -> bool:
    """
    Say whether the entity a reward names is known to this Home Assistant.

    Two sources answer it, and both are consulted: the **state machine** (an
    entity that has a state) and the **entity registry** (an entity that is
    registered but has no state yet -- a script or a scene that nothing has
    triggered). An entity that is in neither does not exist, and the reward
    names it wrongly.
    """
    if hass.states.get(entity_id) is not None:
        return True
    from homeassistant.helpers import entity_registry

    return entity_registry.async_get(hass).async_get(entity_id) is not None


async def _run(hass: HomeAssistant, reward: Reward, action: RewardAction) -> str:
    """
    Run one reward action and return the note of what went wrong, if anything.

    A missing entity is the note ``reward_entity_missing: <entity_id>``; a
    service that refuses the call is a note as well -- a broken reward must
    never break the transition that earned it.
    """
    if not _entity_exists(hass, reward.entity_id):
        return f"reward_entity_missing: {reward.entity_id}"
    domain, service = reward_service(reward.entity_id, action)
    payload = reward_payload(reward, action)
    try:
        await hass.services.async_call(domain, service, payload, blocking=False)
    except Exception as err:  # noqa: BLE001 -- a broken reward must not break the flow
        return f"reward_action_failed: {reward.entity_id} ({err})"
    return ""

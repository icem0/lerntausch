"""
The two **reward events** of AP61 (**Q20** of ``docs/WORKINGPLAN.md`` §13).

``lerntausch_reward_granted`` and ``lerntausch_reward_denied`` are the answer to
a **reward request**: the request asks for a privilege, the child solves the
task, the parent decides -- and the decision is reported on the Home Assistant
bus, so an automation (or the ChoreOps bridge of AP76) can react to it without
reading the state.

Three rules shape the event:

* **It answers a request.** A decision about a challenge that nobody requested
  fires no event: there is no request to answer, and the payload would have no
  source to name. The source of a request is a fixed selection -- ``service``
  for the public action, ``choreops`` for the bridge (AP76) -- and a caller
  cannot invent a third one (**Q12**).
* **It fires only when the decision really concerns a reward.** A request names
  a privilege; the event is fired only when that privilege was really unlocked
  (the grant) or really refused (the denial). A rule of several tasks whose
  other tasks are still open unlocks nothing -- and then nothing is granted,
  so no event is fired.
* **It carries handles only.** The payload names the challenge, the child, the
  privilege, the source and -- when the parent gave one -- the reason. It
  carries no answer and no task payload, the same way the WebSocket views drop
  the answer-carrying keys (``ws_payload_filter.ANSWER_FIELDS``): a task id is a
  slug of its operands and would therefore be the answer.

The event is fired by the **decision** -- the approval and the refusal of
:mod:`custom_components.lerntausch.services_answers`, which the service path and
the WebSocket path share. The request itself is read from the coordinator and
removed in the same moment, so the reason of one request reaches exactly one
event.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import EVENT_REWARD_DENIED, EVENT_REWARD_GRANTED
from .logic import RewardRequest, denied_privileges, reward_event_data, unlocked_privileges

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .logic import State

__all__ = ["fire_reward_decision"]


def fire_reward_decision(
    hass: HomeAssistant,
    challenge_id: str,
    request: RewardRequest | None,
    before: State,
    after: State,
    *,
    granted: bool,
) -> None:
    """
    Fire the reward event of one decision -- when the decision concerns a reward.

    ``request`` is the reward request the decided challenge carried (``None``
    when nobody asked for a reward): then there is nothing to report. The
    privilege of the request decides whether the event is fired at all -- a
    decision that unlocked nothing grants no reward, and a decision about
    another privilege is not the answer to this request.

    The event goes out on the Home Assistant bus, where core's
    ``hass.bus.async_fire`` runs the listeners of every automation.
    """
    if request is None:
        return
    if granted:
        privileges = unlocked_privileges(before, after)
        event = EVENT_REWARD_GRANTED
    else:
        privileges = denied_privileges(before, after)
        event = EVENT_REWARD_DENIED
    if request.privilege not in privileges:
        return
    hass.bus.async_fire(
        event,
        reward_event_data(
            challenge_id=challenge_id,
            child_id=request.child_id,
            privilege=request.privilege,
            source=request.source,
            reason=request.reason,
        ),
    )

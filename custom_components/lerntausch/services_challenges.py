"""
The two **challenge** actions of LernTausch (**AP10**, split for the budget).

``lerntausch_offer_challenge`` opens a task for a child, ``lerntausch_submit_answer``
grades an answer against it. They live in their own module because
``services.py`` is at the repository's 400-line budget; the registration there
imports the two handlers, so the actions menu, the icons and the translations
stay one surface.

The two handlers are also where the **reward** of **AP60** runs for a task that
was answered without a parent: a rule that asks for no approval unlocks its
privilege the moment the answer is right, and the entity action of that
privilege belongs to that moment -- the same moment a parent's approval would
have been, had the rule asked for one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .logic import Workflow
from .notify.delivery import push_approval_notifications
from .services_target import resolve_child_id, resolve_coordinator, resolve_entry

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["svc_offer_challenge", "svc_submit_answer"]


def _now_of(call_data: Mapping[str, object], coordinator: LernTauschCoordinator) -> str:
    """Return the timestamp a call runs with (the coordinator's clock by default)."""
    now = call_data.get("now")
    return str(now) if now else coordinator.clock()


def _seed_of(call_data: Mapping[str, object]) -> int | None:
    """Return the seed a call picks its task with, if it names one."""
    seed = call_data.get("seed")
    if isinstance(seed, int) and not isinstance(seed, bool):
        return seed
    return None


async def svc_offer_challenge(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> str:
    """
    Offer ``child_id`` a fresh challenge (idle -> offered) and return its id.

    A bare offer only *opens* the challenge; grading happens later through
    ``submit_answer``. This intentionally does **not** reuse
    ``coordinator.async_request_challenge`` because that couples the offer with
    a first graded attempt (see the module docstring's deviation note).

    The action is **parent-only**: offering a challenge is the parent's
    decision -- a child may not hand themselves a task, least of all a chosen
    one. The rights gate is in front of this handler; the WebSocket path has
    its own gate on the connection's user.
    """
    coordinator = resolve_coordinator(hass, call_data)
    now = _now_of(call_data, coordinator)
    child_id = resolve_child_id(hass, str(call_data["child_id"]))
    before_ids = {challenge.challenge_id for challenge in coordinator.state.challenges}
    before = coordinator.state
    try:
        offered = Workflow().start_challenge(
            before,
            child_id,
            now,
            seed=_seed_of(call_data),
            # The entry's own budgets and its history window: without them
            # the action ignored both the rule's values and the Options dialog.
            budgets=coordinator.budgets(),
            history_days=coordinator.history_days(),
        )
    except ValueError as err:
        # The refusals of the workflow are the answer to the parent: they say
        # why the child gets no task (locked out, a task is already open, no
        # exercise task right now). Home Assistant hides the message of an
        # unknown error -- the card would show "unknown_error" and nothing
        # else -- so the refusal becomes a service error that keeps its text.
        raise ServiceValidationError(str(err)) from err
    fresh = [c for c in offered.challenges if c.challenge_id not in before_ids]
    if not fresh:
        msg = f"offer_challenge: child {child_id!r} produced no new challenge"
        raise ServiceValidationError(msg)
    coordinator.state = offered
    await coordinator.async_save()
    # An offer may close the window of a task that ran out of time
    # (the workflow records the auto-miss), and that task's reward runs its
    # ``revert_action`` -- the counter-action of a reward that did not happen.
    await coordinator.async_apply_rewards(before)
    return fresh[-1].challenge_id


async def svc_submit_answer(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> None:
    """
    Grade ``answer`` against an already-open challenge and persist.

    This is the one action a **child** may call -- for their own open
    challenge; the owner check is in front of this handler, the
    WebSocket path has the same one on the connection's user.

    A correct answer that waits for a confirmation is told to **every** parent
    of the entry (AP101): the parents are the ones who may confirm, and each
    of them gets the request -- there is no approver to name.
    """
    entry_id, coordinator = resolve_entry(hass, call_data)
    now = _now_of(call_data, coordinator)
    before = coordinator.state
    try:
        await coordinator.async_submit_answer(
            str(call_data["challenge_id"]),
            call_data["answer"],
            now,
        )
    except ValueError as err:
        # The refusals of the workflow are the answer to the child: they say
        # why the answer was not graded (an unknown challenge, one that is
        # already resolved, one whose window closed). Home Assistant hides the
        # message of an unknown error, so the refusal keeps its text here.
        raise ServiceValidationError(str(err)) from err
    await push_approval_notifications(hass, entry_id, before, coordinator.state, now)

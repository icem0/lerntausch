"""
The two challenge actions of LernTausch.

lerntausch_offer_challenge opens a task for a child, lerntausch_submit_answer
grades an answer against it. They live in their own module so services.py
stays at the 400-line budget.

v1.1.0: the services no longer push notifications themselves. The notify
layer listens to the coordinator and delivers itself.
"""

from __future__ import annotations

from homeassistant.exceptions import ServiceValidationError

from .logic import Workflow
from .services_target import resolve_child_id, resolve_coordinator, resolve_entry

__all__ = ["svc_offer_challenge", "svc_submit_answer"]


def _now_of(call_data, coordinator):
    now = call_data.get("now")
    if now is not None and str(now):
        return str(now)
    return coordinator.clock()


def _seed_of(call_data):
    seed = call_data.get("seed")
    if isinstance(seed, int) and not isinstance(seed, bool):
        return seed
    return None


async def svc_offer_challenge(hass, call_data):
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
            budgets=coordinator.budgets(),
        )
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err
    fresh = [
        challenge
        for challenge in offered.challenges
        if challenge.challenge_id not in before_ids
    ]
    if not fresh:
        msg = f"offer_challenge: child {child_id!r} produced no new challenge"
        raise ServiceValidationError(msg)
    coordinator.state = offered
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before)
    return fresh[-1].challenge_id


async def svc_submit_answer(hass, call_data):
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
        raise ServiceValidationError(str(err)) from err

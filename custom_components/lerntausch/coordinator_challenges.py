"""
The **challenge** half of the LernTausch coordinator.

The coordinator owns the state; *how* a challenge is opened and how an answer
is graded is the workflow's business. These three functions hold that
business, so that ``coordinator.py`` stays under the repository's 400-line
budget -- the same split as ``coordinator_config.py`` (the config half) and
``coordinator_rewards.py`` (the rewards half).

They take the coordinator as their first argument, because they drive it:
they set its ``state`` (which publishes to the **AP17** listeners), they ask
it for its budgets and its history window, and they let it save and run its
rewards.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .logic import ChallengeExpiredError, Workflow
from .scoring_events import fire_scoring

if TYPE_CHECKING:
    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = ["challenge_ids", "request_challenge", "submit_answer"]


def challenge_ids(state: State) -> frozenset[str]:
    """Return the set of challenge ids already present in ``state``."""
    return frozenset(challenge.challenge_id for challenge in state.challenges)


async def request_challenge(
    coordinator: LernTauschCoordinator,
    child_id: str,
    answer: object,
    now: str,
    *,
    seed: int | None = None,
) -> str:
    """
    Offer ``child_id`` a task, grade ``answer`` and return the challenge id.

    The offer and the first grading are one transition: the child gets
    a task *and* answers it right away, so the challenge that is returned is
    already resolved. The bare offer of the services path
    (:func:`custom_components.lerntausch.services_challenges.svc_offer_challenge`)
    deliberately does not go through here -- it opens the challenge without a
    first attempt.

    The entry's own budgets and its history window come from the
    coordinator, so the transition honours the rule's values *and* the Options
    dialog. A child that gets no fresh challenge is an error, not a silent
    no-op: the caller asked for a task.
    """
    before = challenge_ids(coordinator.state)
    offered = Workflow().start_challenge(
        coordinator.state,
        child_id,
        now,
        seed=seed,
        budgets=coordinator.budgets(),
        history_days=coordinator.history_days(),
    )
    fresh = [
        challenge for challenge in offered.challenges if challenge.challenge_id not in before
    ]
    if not fresh:
        msg = f"request_challenge: child {child_id!r} produced no new challenge"
        raise ValueError(msg)
    challenge_id = fresh[-1].challenge_id
    before_state = coordinator.state
    coordinator.state = Workflow().submit_answer(
        offered,
        challenge_id,
        answer,
        now,
        budgets=coordinator.budgets(),
        history_days=coordinator.history_days(),
        scoring=coordinator.scoring_rules(),
    )
    fire_scoring(coordinator.hass, before_state, coordinator.state)
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before_state)
    await coordinator.async_auto_offer(broadcast_events=False)
    return challenge_id


async def submit_answer(
    coordinator: LernTauschCoordinator,
    challenge_id: str,
    answer: object,
    now: str,
) -> None:
    """
    Grade ``answer`` against the open challenge ``challenge_id`` and persist.

    The **AP59** approval lifecycle decides what a correct answer means: with
    a rule that asks for a parent's confirmation the result stays *pending*
    and unlocks nothing until a parent decides. An expired challenge raises
    :exc:`~custom_components.lerntausch.logic.workflow.ChallengeExpiredError`,
    whose state carries the auto-miss the expiry recorded -- that state is
    persisted here, or the miss and the resolved challenge are lost.
    """
    before = coordinator.state
    try:
        coordinator.state = Workflow().submit_answer(
            coordinator.state,
            challenge_id,
            answer,
            now,
            budgets=coordinator.budgets(),
            history_days=coordinator.history_days(),
            scoring=coordinator.scoring_rules(),
        )
    except ChallengeExpiredError as err:
        # The auto-miss the expiry recorded is in the error's state: it must
        # be persisted, or the miss and the resolved challenge are lost.
        coordinator.state = err.state
        await coordinator.async_save()
        await coordinator.async_apply_rewards(before)
        await coordinator.async_auto_offer(broadcast_events=False)
        raise
    fire_scoring(coordinator.hass, before, coordinator.state)
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before)
    await coordinator.async_auto_offer(broadcast_events=False)

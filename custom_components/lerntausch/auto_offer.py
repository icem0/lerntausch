"""
Offer the next exercise task to every child who is due for one.

An active assignment (:mod:`custom_components.lerntausch.logic.assignments`)
is the parent's standing order: inside its date window the child is to work
through the exercise's tasks. Before this module the only thing that started
the run and opened a child-visible challenge was a parent pressing *offer*
(``lerntausch_offer_challenge``) or a WebSocket command -- an assignment on
its own left the child's card empty.

The offer here is the same pure workflow transition the parent action used
(:meth:`Workflow.start_challenge`): it first lets expired challenges and runs
settle, starts the run the active assignment is due for and opens the next
task of it. The coordinator persists the resulting state and runs the rewards
of the transition; a refused offer (locked out, awaiting approval, no task
left, nothing due yet) is simply no task and never an error.

It runs on every transition that can free the next task (setup, config
update, answer, approval, denial, reset), on the timer that wakes for the
assignment window, retry wait and period boundary, and as a safety net when
the dashboard is read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .logic import State, Workflow, advance_expiry, assignment_active
from .logic.exercise_runs import open_run, sync_runs

if TYPE_CHECKING:
    from .coordinator import LernTauschCoordinator

__all__ = ["offer_due_tasks"]


def _eligible(state: State, child_id: str, now: str) -> bool:
    """Whether the child has an active assignment or an open run to continue."""
    assignments = state.assignments
    if any(assignment_active(one, child_id, now) for one in assignments):
        return True
    return open_run(state, child_id) is not None


async def offer_due_tasks(
    coordinator: LernTauschCoordinator,
    now: str | None = None,
    *,
    broadcast_events: bool = True,
) -> bool:
    """Open the next due task per child; return whether the state changed."""
    before = coordinator.state
    moment = now or coordinator.clock()
    # Settle expiry and runs first: even an entry without assignments must
    # record an expired challenge instead of leaving it open forever.
    state = sync_runs(advance_expiry(before, moment), moment)
    workflow = Workflow()
    budgets = coordinator.budgets()
    history_days = coordinator.history_days()
    if state.assignments:
        # Entries without assignments keep the old rotation: no free tasks.
        for child in state.children:
            if not _eligible(state, child.child_id, moment):
                continue
            try:
                offered = workflow.start_challenge(
                    state,
                    child.child_id,
                    moment,
                    budgets=budgets,
                    history_days=history_days,
                )
            except ValueError:
                # Locked out, waiting for an approval, nothing due or no task
                # left: the child simply has no new task right now.
                continue
            state = offered
    if state == before:
        return False
    coordinator.state = state
    await coordinator.async_save()
    await coordinator.async_apply_rewards(before)
    if broadcast_events:
        # Imported lazily: the WebSocket helpers resolve coordinators through
        # ``services_target``, which imports the coordinator module itself.
        from .ws_commands import broadcast  # noqa: PLC0415

        await broadcast(coordinator.hass, before, coordinator.state)
    return True

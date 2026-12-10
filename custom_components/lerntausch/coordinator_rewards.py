"""
The **reward** half of the coordinator (**AP60**, **Q19** of §13).

A reward names the entity action a **privilege** causes. It is *config*, like a
parent (**Q3**): it never reaches the stored ``State`` and it grants no right --
it only says what happens when a rule unlocks that privilege.

:func:`apply_rewards` reads the entry's ``reward`` subentries and reports what
is wrong with them -- a privilege no rule unlocks, a subentry the entry cannot
read. It lives here so that ``coordinator.py`` stays under the repository's
400-line budget.

The **execution** is in :mod:`custom_components.lerntausch.reward_runner`, and
the pure question "which reward does this transition concern" is in
:mod:`custom_components.lerntausch.logic.reward_transitions`. :func:`run_rewards`
joins the two for the coordinator: it runs the actions a transition earned and
records what could not be run as a repair note.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_report import report_choreops_transition
from .coordinator_config import configured_rewards
from .logic import REWARD_SUBENTRY_TYPE, Reward
from .reward_runner import run_reward_actions

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = ["apply_rewards", "run_rewards"]


def apply_rewards(
    entry: ConfigEntry,
    privileges: set[str],
) -> tuple[tuple[Reward, ...], tuple[str, ...]]:
    """
    Return the entry's rewards and the notes on them.

    A reward whose privilege no rule unlocks is **reported**, never fixed and
    never a crash -- an entry has to load, and such a reward would simply never
    run. A subentry the entry cannot read at all is counted here, so it decides
    nothing.
    """
    configured = configured_rewards(entry)
    if configured is None:
        return (), ()
    issues = [
        f"reward_privilege_unknown: {reward.privilege}"
        for reward in configured
        if reward.privilege not in privileges
    ]
    unreadable = len(entry.get_subentries_of_type(REWARD_SUBENTRY_TYPE)) - len(configured)
    if unreadable:
        issues.append(f"reward_subentry_unreadable: {unreadable} subentries")
    return configured, tuple(issues)


async def run_rewards(
    coordinator: LernTauschCoordinator,
    before: State,
) -> tuple[str, ...]:
    """
    Run the entity actions the transition from ``before`` earned (**AP60**).

    The rewards of the entry are read already, so the work is the execution
    itself: the action of every reward whose privilege the transition unlocked
    and the counter-action of every reward whose privilege was refused or whose
    task expired.

    Since **AP76** the **ChoreOps bridge** runs first: the expiry of a
    claimed reward is reported to ChoreOps before the entity action runs
    (ChoreOps first, the entity action behind it -- see
    :mod:`custom_components.lerntausch.choreops_bridge`).

    What could not be run (an entity that does not exist, a service that
    refuses the call) is returned as a note and recorded on the coordinator, so
    the caller can report it instead of swallowing it. The work lives here so
    that ``coordinator.py`` stays under the repository's 400-line budget.
    """
    notes = await report_choreops_transition(coordinator, before)
    notes += await run_reward_actions(
        coordinator.hass,
        coordinator.rewards,
        before,
        coordinator.state,
    )
    if notes:
        coordinator.repair_issues = (*coordinator.repair_issues, *notes)
    return notes

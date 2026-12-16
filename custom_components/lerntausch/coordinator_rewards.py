"""
The **reward** half of the coordinator (**AP60**, **Q19** of §13; **AP79**).

A reward names what a **privilege** causes: the entity action of AP60 or -- since
AP79 -- the reward that is defined in ChoreOps. It is *config*, like a parent:
it never reaches the stored ``State`` and it grants no right -- it only
says what happens when a rule unlocks that privilege.

:func:`apply_rewards` and :func:`apply_choreops_rewards` read the entry's
subentries and report what is wrong with them -- a privilege no rule unlocks, a
subentry the entry cannot read. They live here so that ``coordinator.py`` stays
under the repository's 400-line budget.

The **execution** is in :mod:`custom_components.lerntausch.reward_runner` (the
entity action) and :mod:`custom_components.lerntausch.choreops_reward_runner`
(the ChoreOps reward), and the pure question "which reward does this transition
concern" is in :mod:`custom_components.lerntausch.logic.reward_transitions`.
:func:`run_rewards` joins them for the coordinator: it runs the actions a
transition earned and records what could not be run as a repair note.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .choreops_report import report_choreops_transition
from .choreops_reward_runner import run_choreops_reward_actions
from .content_store import subentries_of
from .coordinator_config import configured_choreops_rewards, configured_rewards
from .logic import CHOREOPS_REWARD_SUBENTRY_TYPE, REWARD_SUBENTRY_TYPE, ChoreOpsReward, Reward
from .reward_runner import run_reward_actions

if TYPE_CHECKING:
    from collections.abc import Sequence

    from homeassistant.config_entries import ConfigEntry

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = ["apply_choreops_rewards", "apply_rewards", "known_privileges", "run_rewards"]

#: The subentry type of a reward of its own (v0.17.0, see ``reward_links``).
_REWARD_DEF_SUBENTRY_TYPE = "reward_def"


def known_privileges(state: State, entry: ConfigEntry) -> set[str]:
    """
    Return every reward name the entry knows: the rules' and the rewards' own.

    Since v0.17.0 a reward stands on its own (a ``reward_def`` subentry) and an
    exercise names it; an old rule still unlocks its privilege. A device action
    or ChoreOps reward hanging on either name is in order -- only a name that
    neither defines is worth a note.
    """
    names = {rule.privilege for rule in state.rules}
    for one in subentries_of(entry, _REWARD_DEF_SUBENTRY_TYPE):
        name = str(one.data.get("name") or "").strip()
        if name:
            names.add(name)
    return names


def _unknown_privilege_notes(
    rewards: Sequence[Reward | ChoreOpsReward],
    privileges: set[str],
    label: str,
) -> list[str]:
    """Return the note of every reward whose privilege no rule unlocks."""
    return [
        f"{label}: {reward.privilege}"
        for reward in rewards
        if reward.privilege not in privileges
    ]


def apply_rewards(
    entry: ConfigEntry,
    privileges: set[str],
) -> tuple[tuple[Reward, ...], tuple[str, ...]]:
    """
    Return the entry's entity rewards and the notes on them.

    A reward whose privilege no rule unlocks is **reported**, never fixed and
    never a crash -- an entry has to load, and such a reward would simply never
    run. A subentry the entry cannot read at all is counted here, so it decides
    nothing.
    """
    configured = configured_rewards(entry)
    if configured is None:
        return (), ()
    issues = _unknown_privilege_notes(configured, privileges, "reward_privilege_unknown")
    unreadable = len(subentries_of(entry, REWARD_SUBENTRY_TYPE)) - len(configured)
    if unreadable:
        issues.append(f"reward_subentry_unreadable: {unreadable} subentries")
    return configured, tuple(issues)


def apply_choreops_rewards(
    entry: ConfigEntry,
    privileges: set[str],
) -> tuple[tuple[ChoreOpsReward, ...], tuple[str, ...]]:
    """
    Return the entry's ChoreOps rewards and the notes on them.

    A ChoreOps reward whose privilege no rule unlocks is **reported**, never
    fixed and never a crash -- the entry has to load, and such a reward would
    simply never run. A subentry the entry cannot read at all is counted here,
    so it decides nothing.
    """
    configured = configured_choreops_rewards(entry)
    if configured is None:
        return (), ()
    issues = _unknown_privilege_notes(
        configured,
        privileges,
        "choreops_reward_privilege_unknown",
    )
    unreadable = len(subentries_of(entry, CHOREOPS_REWARD_SUBENTRY_TYPE)) - len(
        configured,
    )
    if unreadable:
        issues.append(f"choreops_reward_subentry_unreadable: {unreadable} subentries")
    return configured, tuple(issues)


async def run_rewards(
    coordinator: LernTauschCoordinator,
    before: State,
    *,
    user_id: str | None = None,
    skip_choreops: Sequence[tuple[str, str]] = (),
) -> tuple[str, ...]:
    """
    Run the rewards the transition from ``before`` earned.

    The rewards of the entry are read already, so the work is the execution
    itself: the action of every reward whose privilege the transition unlocked
    and the counter-action of every reward whose privilege was refused or whose
    task expired.

    Since **AP76** the **ChoreOps bridge** runs first: the expiry of a
    claimed reward is reported to ChoreOps before the entity action runs
    (ChoreOps first, the entity action behind it -- see
    :mod:`custom_components.lerntausch.choreops_bridge`).

    Since **AP79** a privilege may also be fulfilled by a reward defined in
    ChoreOps: it is approved there, before the entity action runs.
    ``skip_choreops`` names the ``(child, privilege)`` pairs the bridge already
    reported -- a challenge that came **from** ChoreOps must not be approved a
    second time.

    What could not be run (an entity that does not exist, a service that
    refuses the call) is returned as a note and recorded on the coordinator, so
    the caller can report it instead of swallowing it.
    """
    notes = await report_choreops_transition(coordinator, before)
    notes += await run_choreops_reward_actions(
        coordinator.hass,
        coordinator.choreops_rewards,
        coordinator.choreops_links,
        before,
        coordinator.state,
        user_id=user_id,
        skip=skip_choreops,
    )
    notes += await run_reward_actions(
        coordinator.hass,
        coordinator.rewards,
        before,
        coordinator.state,
    )
    if notes:
        coordinator.repair_issues = (*coordinator.repair_issues, *notes)
    return notes

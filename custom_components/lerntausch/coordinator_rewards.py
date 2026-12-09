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
:mod:`custom_components.lerntausch.logic.reward_transitions`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .coordinator_config import configured_rewards
from .logic import REWARD_SUBENTRY_TYPE, Reward

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

__all__ = ["apply_rewards"]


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

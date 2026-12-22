"""
The **reward** half of the logic package's public API (AP60 through AP61).

The reward model of **AP60** with its allowlist and the entity action, the
subentry helpers of the reward config subentry, the transitions of **AP60**
(which privilege a transition concerns) and the reward requests of **AP61**
with their source and their event.

Since **AP75** it also carries the **ChoreOps mapping** (``choreops_link``):
the child, the privilege and the ChoreOps names of the user and the reward --
config, like a parent and a reward, and never part of the stored ``State``.
Since **AP101** a mapping names no approver any more: the parent who decides
names himself. The **AP79** reward defined in ChoreOps sits next
to it.

The names live here so that :mod:`custom_components.lerntausch.logic` -- the
public API of the logic layer -- stays a thin facade; a caller still imports
them from the package alone.
"""

from __future__ import annotations

from .choreops_ids import (
    CHOREOPS_APPROVER,
    CHOREOPS_REWARD,
    CHOREOPS_REWARD_STATUS,
    CHOREOPS_USER,
    REWARD_STATUS_SUFFIX,
    ChoreOpsEntity,
    parse_choreops_entity,
)
from .choreops_link import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHOREOPS_DATA_KEYS,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REQUIRED_KEYS,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    LEGACY_APPROVER_KEYS,
    PARENT_APPROVERS_KEY,
    REWARD_NAME_KEY,
    USER_NAME_KEY,
    ChoreOpsLink,
    choreops_link_from_subentry,
    choreops_link_to_subentry,
    choreops_links_from_subentries,
    normalise_choreops_link_data,
    usable_choreops_links_from_subentries,
)
from .choreops_reward import (
    CHOREOPS_REWARD_DATA_KEYS,
    CHOREOPS_REWARD_REQUIRED_KEYS,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    ChoreOpsReward,
    choreops_reward_from_subentry,
    choreops_reward_to_subentry,
    choreops_rewards_from_subentries,
    normalise_choreops_reward_data,
    usable_choreops_rewards_from_subentries,
)
from .reward_requests import (
    REWARD_SOURCE_CHOREOPS,
    REWARD_SOURCE_SERVICE,
    REWARD_SOURCES,
    RewardRequest,
    RewardRequests,
    request_task,
    reward_event_data,
    rule_for_privilege,
)
from .reward_subentry import (
    REWARD_DATA_KEYS,
    REWARD_REQUIRED_KEYS,
    REWARD_SUBENTRY_TYPE,
    normalise_reward_data,
    reward_from_subentry,
    reward_to_subentry,
    rewards_from_subentries,
    usable_rewards_from_subentries,
)
from .reward_transitions import (
    denied_privileges,
    expired_privileges,
    granted_pairs,
    privileges_for_task,
    reverted_privileges,
    solved_pairs,
    solved_privileges,
    unlocked_privileges,
)
from .rewards import (
    ACTION_KEY,
    ENTITY_ID_KEY,
    NO_REVERT_ACTION,
    REVERT_ACTION_KEY,
    REWARD_ACTIONS,
    REWARD_ENTITY_DOMAINS,
    VALUE_KEY,
    Reward,
    RewardAction,
    entity_domain,
    entity_parts,
    reward_payload,
    reward_service,
    validate_reward,
)

__all__ = [
    "ACTION_KEY",
    "APPROVER_NAME_KEY",
    "BONUS_NAME_KEY",
    "CHOREOPS_APPROVER",
    "CHOREOPS_DATA_KEYS",
    "CHOREOPS_ENTRY_ID_KEY",
    "CHOREOPS_REWARD",
    "CHOREOPS_REWARD_DATA_KEYS",
    "CHOREOPS_REWARD_REQUIRED_KEYS",
    "CHOREOPS_REWARD_STATUS",
    "CHOREOPS_REWARD_SUBENTRY_TYPE",
    "CHOREOPS_REQUIRED_KEYS",
    "CHOREOPS_SUBENTRY_TYPE",
    "CHOREOPS_USER",
    "COST_OVERRIDE_KEY",
    "ENTITY_ID_KEY",
    "LEGACY_APPROVER_KEYS",
    "NO_REVERT_ACTION",
    "PARENT_APPROVERS_KEY",
    "REVERT_ACTION_KEY",
    "REWARD_ACTIONS",
    "REWARD_DATA_KEYS",
    "REWARD_ENTITY_DOMAINS",
    "REWARD_NAME_KEY",
    "REWARD_REQUIRED_KEYS",
    "REWARD_SOURCE_CHOREOPS",
    "REWARD_SOURCE_SERVICE",
    "REWARD_SOURCES",
    "REWARD_STATUS_SUFFIX",
    "REWARD_SUBENTRY_TYPE",
    "USER_NAME_KEY",
    "VALUE_KEY",
    "ChoreOpsEntity",
    "ChoreOpsLink",
    "ChoreOpsReward",
    "Reward",
    "RewardAction",
    "RewardRequest",
    "RewardRequests",
    "choreops_link_from_subentry",
    "choreops_link_to_subentry",
    "choreops_links_from_subentries",
    "choreops_reward_from_subentry",
    "choreops_reward_to_subentry",
    "choreops_rewards_from_subentries",
    "denied_privileges",
    "entity_domain",
    "entity_parts",
    "expired_privileges",
    "granted_pairs",
    "solved_pairs",
    "solved_privileges",
    "normalise_choreops_link_data",
    "normalise_choreops_reward_data",
    "normalise_reward_data",
    "parse_choreops_entity",
    "privileges_for_task",
    "request_task",
    "reward_event_data",
    "reward_from_subentry",
    "reward_payload",
    "reward_service",
    "reward_to_subentry",
    "rewards_from_subentries",
    "reverted_privileges",
    "rule_for_privilege",
    "unlocked_privileges",
    "usable_choreops_links_from_subentries",
    "usable_choreops_rewards_from_subentries",
    "usable_rewards_from_subentries",
    "validate_reward",
]

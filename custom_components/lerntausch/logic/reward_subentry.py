"""
The **reward** config subentry: its data and its roundtrip (**AP60**).

A reward subentry names one **privilege** and the entity action that fulfils
it. The keys and the normalisation live in their own module, because the model
itself (:mod:`custom_components.lerntausch.logic.rewards`) already carries the
allowlist and the service resolution, and the repository keeps every production
module under 400 lines.

The ``unique_id`` of a subentry **is** the privilege (**Q19**): a reward is
addressed by the same name a rule unlocks, so nothing is typed twice
(**Q12**). A subentry whose unique id disagrees with its privilege is refused
rather than silently ignored -- two names for one reward would make the
reward unreachable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .json_helpers import _as_mapping, _require_unique
from .rewards import (
    ACTION_KEY,
    ENTITY_ID_KEY,
    NO_REVERT_ACTION,
    REVERT_ACTION_KEY,
    VALUE_KEY,
    Reward,
    RewardAction,
    entity_parts,
    validate_reward,
)
from .rules import PRIVILEGE_KEY
from .validation import validate_optional_text, validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable

REWARD_SUBENTRY_TYPE = "reward"

REWARD_DATA_KEYS: tuple[str, ...] = (
    PRIVILEGE_KEY,
    ENTITY_ID_KEY,
    ACTION_KEY,
    VALUE_KEY,
    REVERT_ACTION_KEY,
)
REWARD_REQUIRED_KEYS: tuple[str, ...] = (PRIVILEGE_KEY, ENTITY_ID_KEY, ACTION_KEY)

__all__ = [
    "REWARD_DATA_KEYS",
    "REWARD_REQUIRED_KEYS",
    "REWARD_SUBENTRY_TYPE",
    "normalise_reward_data",
    "reward_from_subentry",
    "reward_to_subentry",
    "rewards_from_subentries",
    "usable_rewards_from_subentries",
]


def _action(value: object, label: str = ACTION_KEY) -> RewardAction:
    """Return one allowlisted action, refusing anything else."""
    text = validate_text(value, label).strip()
    try:
        return RewardAction(text)
    except ValueError as err:
        allowed = ", ".join(action.value for action in RewardAction)
        msg = f"{label}: unknown reward action {text!r}, expected one of {allowed}"
        raise ValueError(msg) from err


def _revert_action(value: object) -> RewardAction | None:
    """Return an optional revert action; the dropdown's sentinel means none."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text == NO_REVERT_ACTION:
        return None
    return _action(text, REVERT_ACTION_KEY)


def _reward_config(value: object) -> tuple[str, str, RewardAction, str | None, RewardAction | None]:
    """Return the validated ``(privilege, entity_id, action, value, revert)``."""
    mapping = _as_mapping(value, "reward subentry")
    missing = [key for key in REWARD_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"reward subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in REWARD_DATA_KEYS)
    if unknown:
        msg = f"reward subentry: unknown keys {unknown}"
        raise ValueError(msg)
    privilege = validate_text(mapping[PRIVILEGE_KEY], PRIVILEGE_KEY).strip()
    domain, object_id = entity_parts(mapping[ENTITY_ID_KEY])
    action = _action(mapping[ACTION_KEY])
    reward_value = validate_optional_text(mapping.get(VALUE_KEY), VALUE_KEY)
    revert = _revert_action(mapping.get(REVERT_ACTION_KEY))
    reward = Reward(
        privilege=privilege,
        entity_id=f"{domain}.{object_id}",
        action=action,
        value=reward_value,
        revert_action=revert,
    )
    validate_reward(reward)
    return reward.privilege, reward.entity_id, reward.action, reward.value, reward.revert_action


def normalise_reward_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one reward subentry.

    Every key is present: ``value`` and ``revert_action`` stay ``None`` when the
    form leaves them out. The action is stored as its string value, so the data
    is JSON-serialisable and a subentry written today reads back unchanged.
    """
    privilege, entity_id, action, reward_value, revert = _reward_config(value)
    return {
        PRIVILEGE_KEY: privilege,
        ENTITY_ID_KEY: entity_id,
        ACTION_KEY: action.value,
        VALUE_KEY: reward_value,
        REVERT_ACTION_KEY: revert.value if revert is not None else None,
    }


def reward_from_subentry(reward_id: object, data: object) -> Reward:
    """
    Build one validated ``Reward`` from a subentry's ``(unique_id, data)`` pair.

    The ``unique_id`` **is** the privilege (**Q19**): a different one would make
    the reward addressable by two names, so it is refused instead of silently
    ignored.
    """
    identifier = validate_text(reward_id, "reward subentry unique_id").strip()
    privilege, entity_id, action, value, revert = _reward_config(data)
    if privilege != identifier:
        msg = (
            f"reward subentry unique_id: {identifier!r} does not match the "
            f"privilege {privilege!r}"
        )
        raise ValueError(msg)
    return Reward(
        privilege=privilege,
        entity_id=entity_id,
        action=action,
        value=value,
        revert_action=revert,
    )


def rewards_from_subentries(pairs: Iterable[tuple[object, object]]) -> tuple[Reward, ...]:
    """
    Build every configured reward from ``(unique_id, data)`` pairs, in order.

    One privilege is one reward, so a second subentry for a privilege is refused
    -- the same rule the rule subentries follow for a duplicate privilege.
    """
    rewards = tuple(reward_from_subentry(reward_id, data) for reward_id, data in pairs)
    _require_unique("reward subentry privilege", tuple(reward.privilege for reward in rewards))
    return rewards


def usable_rewards_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[Reward, ...]:
    """
    Return every *usable* reward of ``(unique_id, data)`` pairs, in order.

    This is the coordinator's reading: an entry has to load, so a subentry it
    cannot make sense of is dropped and reported as a repair note, and the first
    subentry of a privilege wins. The strict :func:`rewards_from_subentries` is
    what the flow uses, where a rejection is answerable as a form error.
    """
    kept: list[Reward] = []
    privileges: set[str] = set()
    for reward_id, data in pairs:
        try:
            reward = reward_from_subentry(reward_id, data)
        except ValueError:
            continue
        if reward.privilege in privileges:
            continue
        privileges.add(reward.privilege)
        kept.append(reward)
    return tuple(kept)


def reward_to_subentry(reward: Reward) -> dict[str, object]:
    """
    Return the config data the subentry of ``reward`` should carry.

    The reverse of :func:`reward_from_subentry`, so re-reading what the
    coordinator took over yields the same reward again.
    """
    return {
        PRIVILEGE_KEY: reward.privilege,
        ENTITY_ID_KEY: reward.entity_id,
        ACTION_KEY: reward.action.value,
        VALUE_KEY: reward.value,
        REVERT_ACTION_KEY: (
            reward.revert_action.value if reward.revert_action is not None else None
        ),
    }

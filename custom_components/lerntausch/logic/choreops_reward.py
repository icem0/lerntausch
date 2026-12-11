"""
The **ChoreOps reward** config subentry: a Prämie defined in ChoreOps (**AP79**).

**Q20** of ``docs/WORKINGPLAN.md`` §13 makes ChoreOps the counterpart of
LernTausch. Since **AP79** a LernTausch privilege may also be fulfilled by a
reward that is **defined in ChoreOps** instead of by an entity action: the
``choreops_reward`` subentry names the privilege (its ``unique_id``), the
ChoreOps instance and one of the rewards that instance offers.

The subentry is **config**, like a parent, a reward and a mapping (**Q3**): it
never reaches the stored ``State`` and it grants no right. What it does is name
the reward the runner of AP79 redeems and approves -- with the ChoreOps user and
approver of the child's ``choreops_link`` mapping, so the two subentries stay
one story and no name is typed twice (**Q12**).

This module is Home-Assistant-free (rule 1 of ``docs/WORKINGPLAN.md`` §5): it
knows the shape of the data, and nothing else. The reward names offered by the
form come from the entity registry of the chosen ChoreOps entry
(:mod:`custom_components.lerntausch.choreops_entities`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from .choreops_link import CHOREOPS_ENTRY_ID_KEY, COST_OVERRIDE_KEY, REWARD_NAME_KEY
from .json_helpers import _as_mapping, _require_unique
from .rules import PRIVILEGE_KEY
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable

#: The subentry type of a reward that is defined in ChoreOps (**AP79**).
CHOREOPS_REWARD_SUBENTRY_TYPE = "choreops_reward"

#: The keys of one ChoreOps-reward subentry.
CHOREOPS_REWARD_DATA_KEYS: tuple[str, ...] = (
    PRIVILEGE_KEY,
    CHOREOPS_ENTRY_ID_KEY,
    REWARD_NAME_KEY,
    COST_OVERRIDE_KEY,
)
#: The keys a ChoreOps-reward subentry cannot do without.
CHOREOPS_REWARD_REQUIRED_KEYS: tuple[str, ...] = (
    PRIVILEGE_KEY,
    CHOREOPS_ENTRY_ID_KEY,
    REWARD_NAME_KEY,
)

__all__ = [
    "CHOREOPS_REWARD_DATA_KEYS",
    "CHOREOPS_REWARD_REQUIRED_KEYS",
    "CHOREOPS_REWARD_SUBENTRY_TYPE",
    "ChoreOpsReward",
    "choreops_reward_from_subentry",
    "choreops_reward_to_subentry",
    "choreops_rewards_from_subentries",
    "normalise_choreops_reward_data",
    "usable_choreops_rewards_from_subentries",
]


@dataclass(frozen=True)
class ChoreOpsReward:
    """
    One reward defined in ChoreOps, bound to one LernTausch privilege.

    ``cost_override`` is the optional price the reward costs in ChoreOps when
    it should differ from the price ChoreOps knows. ``0`` is a real value -- a
    gifted reward -- so "not set" (``None``) and "free" (``0``) differ.
    """

    privilege: str
    choreops_entry_id: str
    reward_name: str
    cost_override: float | None = None


def _cost(value: object) -> float | None:
    """
    Return the optional cost override as a number, ``None`` when it is not set.

    The rule is the one of the mapping (**AP75**): ``0`` is a real value, a
    negative cost is refused (it would give points instead of charging them),
    and anything that is not a number is a precise ``ValueError``.
    """
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        msg = f"{COST_OVERRIDE_KEY}: expected a number, got bool"
        raise ValueError(msg)
    if isinstance(value, int):
        number = float(value)
    elif isinstance(value, float):
        number = value
    else:
        msg = f"{COST_OVERRIDE_KEY}: expected a number, got {type(value).__name__}"
        raise ValueError(msg)
    if number < 0:
        msg = f"{COST_OVERRIDE_KEY}: a cost may not be negative, got {number}"
        raise ValueError(msg)
    return number


def _config(value: object) -> dict[str, object]:
    """
    Return the validated fields of one ChoreOps-reward subentry.

    A missing key is rejected and so is an unknown one -- a typo in the form
    must not invent config the coordinator does not know about.
    """
    mapping = _as_mapping(value, "choreops_reward subentry")
    missing = [key for key in CHOREOPS_REWARD_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"choreops_reward subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in CHOREOPS_REWARD_DATA_KEYS)
    if unknown:
        msg = f"choreops_reward subentry: unknown keys {unknown}"
        raise ValueError(msg)
    privilege = validate_text(mapping[PRIVILEGE_KEY], PRIVILEGE_KEY).strip()
    entry_id = validate_text(
        mapping[CHOREOPS_ENTRY_ID_KEY],
        CHOREOPS_ENTRY_ID_KEY,
    ).strip()
    reward_name = validate_text(mapping[REWARD_NAME_KEY], REWARD_NAME_KEY).strip()
    return {
        PRIVILEGE_KEY: privilege,
        CHOREOPS_ENTRY_ID_KEY: entry_id,
        REWARD_NAME_KEY: reward_name,
        COST_OVERRIDE_KEY: _cost(mapping.get(COST_OVERRIDE_KEY)),
    }


def normalise_choreops_reward_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one ChoreOps-reward subentry.

    Every key is present: the cost stays ``None`` when the form leaves it out.
    The names are stored verbatim, because the ChoreOps services take them
    verbatim.
    """
    return _config(value)


def choreops_reward_from_subentry(
    reward_id: object,
    data: object,
) -> ChoreOpsReward:
    """
    Build one validated ``ChoreOpsReward`` from a subentry's ``(unique_id, data)``.

    The ``unique_id`` **is** the privilege (**Q19**/**AP79**): a different one
    would make the reward addressable by two names, so it is refused instead of
    silently ignored.
    """
    identifier = validate_text(reward_id, "choreops_reward subentry unique_id").strip()
    config = _config(data)
    privilege = str(config[PRIVILEGE_KEY])
    if privilege != identifier:
        msg = (
            f"choreops_reward subentry unique_id: {identifier!r} does not match "
            f"the privilege {privilege!r}"
        )
        raise ValueError(msg)
    return ChoreOpsReward(
        privilege=privilege,
        choreops_entry_id=str(config[CHOREOPS_ENTRY_ID_KEY]),
        reward_name=str(config[REWARD_NAME_KEY]),
        cost_override=cast("float | None", config[COST_OVERRIDE_KEY]),
    )


def choreops_rewards_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[ChoreOpsReward, ...]:
    """
    Build every configured ChoreOps reward from ``(unique_id, data)`` pairs.

    One privilege is one ChoreOps reward, so a second subentry for a privilege
    is refused -- the same rule the entity rewards and the rules follow.
    """
    rewards = tuple(choreops_reward_from_subentry(reward_id, data) for reward_id, data in pairs)
    _require_unique(
        "choreops_reward subentry privilege",
        tuple(reward.privilege for reward in rewards),
    )
    return rewards


def usable_choreops_rewards_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[ChoreOpsReward, ...]:
    """
    Return every *usable* ChoreOps reward, in order.

    This is the coordinator's reading: an entry has to load, so a subentry it
    cannot make sense of is dropped and reported as a repair note, and the first
    subentry of a privilege wins. The strict
    :func:`choreops_rewards_from_subentries` is what the flow uses, where a
    rejection is answerable as a form error.
    """
    kept: list[ChoreOpsReward] = []
    privileges: set[str] = set()
    for reward_id, data in pairs:
        try:
            reward = choreops_reward_from_subentry(reward_id, data)
        except ValueError:
            continue
        if reward.privilege in privileges:
            continue
        privileges.add(reward.privilege)
        kept.append(reward)
    return tuple(kept)


def choreops_reward_to_subentry(reward: ChoreOpsReward) -> dict[str, object]:
    """
    Return the config data the subentry of ``reward`` should carry.

    The reverse of :func:`choreops_reward_from_subentry`, so re-reading what the
    coordinator took over yields the same reward again. The ``unique_id`` stays
    out: it is the subentry's handle, never a data key.
    """
    return {
        PRIVILEGE_KEY: reward.privilege,
        CHOREOPS_ENTRY_ID_KEY: reward.choreops_entry_id,
        REWARD_NAME_KEY: reward.reward_name,
        COST_OVERRIDE_KEY: reward.cost_override,
    }

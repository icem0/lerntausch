"""
Tests for the ChoreOps-reward model (**AP79**, **Q20** of §13).

A ChoreOps reward binds one LernTausch privilege to a reward that is defined in
ChoreOps. It is *config* like the entity reward: it never reaches the stored
``State`` and it grants no right. These tests pin the shape, the validation,
the ``unique_id`` rule (the privilege is the handle), the optional cost override
(``0`` is a real value -- a gifted reward) and the roundtrip.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REWARD_DATA_KEYS,
    CHOREOPS_REWARD_REQUIRED_KEYS,
    COST_OVERRIDE_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    ChoreOpsReward,
    choreops_reward_from_subentry,
    choreops_reward_to_subentry,
    choreops_rewards_from_subentries,
    normalise_choreops_reward_data,
    usable_choreops_rewards_from_subentries,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _data(**overrides: object) -> dict[str, object]:
    """Return the data of one ChoreOps reward, with the given fields replaced."""
    data: dict[str, object] = {
        PRIVILEGE_KEY: "garden",
        CHOREOPS_ENTRY_ID_KEY: "choreops-1",
        REWARD_NAME_KEY: "Bildschirmzeit",
        COST_OVERRIDE_KEY: None,
    }
    data.update(overrides)
    return data


def test_the_keys_are_the_four_of_the_subentry() -> None:
    """The subentry names the privilege, the instance, the reward and the cost."""
    expect(
        set(CHOREOPS_REWARD_DATA_KEYS)
        == {PRIVILEGE_KEY, CHOREOPS_ENTRY_ID_KEY, REWARD_NAME_KEY, COST_OVERRIDE_KEY},
        "the four data keys are named",
    )
    expect(
        set(CHOREOPS_REWARD_REQUIRED_KEYS)
        == {PRIVILEGE_KEY, CHOREOPS_ENTRY_ID_KEY, REWARD_NAME_KEY},
        "only the cost is optional",
    )


def test_the_model_carries_the_binding() -> None:
    """The validated model names the privilege and the ChoreOps reward."""
    reward = choreops_reward_from_subentry("garden", _data())
    expect(reward == ChoreOpsReward("garden", "choreops-1", "Bildschirmzeit"), "the shape")
    expect(reward.cost_override is None, "without a value the cost is not set")


def test_zero_is_a_real_cost() -> None:
    """``0`` means a gifted reward and differs from "not set"."""
    reward = choreops_reward_from_subentry("garden", _data(**{COST_OVERRIDE_KEY: 0}))
    expect(reward.cost_override == 0, "a zero cost is kept")


def test_a_negative_cost_is_refused() -> None:
    """A negative cost would give points instead of charging them."""
    with pytest.raises(ValueError, match="negative"):
        normalise_choreops_reward_data(_data(**{COST_OVERRIDE_KEY: -1}))


def test_a_missing_key_is_refused() -> None:
    """A subentry without its reward is no reward."""
    data = _data()
    del data[REWARD_NAME_KEY]
    with pytest.raises(ValueError, match="missing"):
        normalise_choreops_reward_data(data)


def test_an_unknown_key_is_refused() -> None:
    """A typo must not invent config the coordinator does not know."""
    with pytest.raises(ValueError, match="unknown"):
        normalise_choreops_reward_data(_data(typo="x"))


def test_the_unique_id_is_the_privilege() -> None:
    """Two names for one reward would disagree -- the handle must match."""
    with pytest.raises(ValueError, match="does not match"):
        choreops_reward_from_subentry("other", _data())


def test_a_privilege_is_claimed_once() -> None:
    """One privilege is one ChoreOps reward, like the entity rewards."""
    with pytest.raises(ValueError, match="duplicate"):
        choreops_rewards_from_subentries(
            [("garden", _data()), ("garden", _data())],
        )


def test_the_coordinator_reading_drops_unreadable_subentries() -> None:
    """The entry has to load: a bad subentry is dropped, the first one wins."""
    pair = ("garden", _data())
    broken = ("garden", {"privilege": "garden"})
    second = ("garden", _data(**{REWARD_NAME_KEY: "Later"}))
    rewards = usable_choreops_rewards_from_subentries([broken, pair, second])
    expect(len(rewards) == 1, "one usable reward survives")
    expect(rewards[0].reward_name == "Bildschirmzeit", "and it is the first one")


def test_the_roundtrip_keeps_the_reward() -> None:
    """What the coordinator took over reads back as the same reward."""
    reward = ChoreOpsReward("garden", "choreops-1", "Bildschirmzeit", 0)
    data = choreops_reward_to_subentry(reward)
    expect(choreops_reward_from_subentry("garden", data) == reward, "the roundtrip")

"""
Tests for the AP75 ChoreOps mapping (**Q20** of §13).

A mapping says which ChoreOps user a LernTausch child is and which ChoreOps
reward a privilege stands for. Since AP101 it names no approver any more; old
approver keys still load and are dropped. These tests pin the model, the shape
of the data, the roundtrip and the reading of ChoreOps' entity ids.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    APPROVER_NAME_KEY,
    CHOREOPS_APPROVER,
    CHOREOPS_DATA_KEYS,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REQUIRED_KEYS,
    CHOREOPS_REWARD,
    CHOREOPS_REWARD_STATUS,
    CHOREOPS_SUBENTRY_TYPE,
    CHOREOPS_USER,
    COST_OVERRIDE_KEY,
    LEGACY_APPROVER_KEYS,
    PARENT_APPROVERS_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    USER_NAME_KEY,
    choreops_link_from_subentry,
    choreops_link_to_subentry,
    choreops_links_from_subentries,
    normalise_choreops_link_data,
    parse_choreops_entity,
    usable_choreops_links_from_subentries,
)

DATA = {
    CHOREOPS_ENTRY_ID_KEY: "choreops-1",
    PRIVILEGE_KEY: "garden",
    USER_NAME_KEY: "Anna",
    REWARD_NAME_KEY: "30 Min Bildschirmzeit",
    COST_OVERRIDE_KEY: 0,
}


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_the_subentry_type_is_the_mapping() -> None:
    """The mapping is a config subentry of its own type."""
    expect(CHOREOPS_SUBENTRY_TYPE == "choreops_link", "the type is choreops_link")
    expect(
        set(CHOREOPS_REQUIRED_KEYS)
        == {CHOREOPS_ENTRY_ID_KEY, USER_NAME_KEY},
        "the entry and the user are needed; the privilege/reward pair is optional",
    )


def test_the_data_carries_the_entry_and_the_names() -> None:
    """The data holds the ChoreOps entry and the names -- never ids."""
    data = normalise_choreops_link_data(DATA)
    expect(data[CHOREOPS_ENTRY_ID_KEY] == "choreops-1", "the ChoreOps entry is stored")
    expect(data[USER_NAME_KEY] == "Anna", "the name of the user is stored")
    expect(data[REWARD_NAME_KEY] == "30 Min Bildschirmzeit", "the name of the reward is stored")
    expect(APPROVER_NAME_KEY not in data, "no approver is stored")
    expect(data[COST_OVERRIDE_KEY] == 0.0, "the cost override is stored")
    expect(data[PRIVILEGE_KEY] == "garden", "the privilege is stored")
    expect(
        set(data) == set(CHOREOPS_DATA_KEYS),
        "the data carries exactly the known keys",
    )


def test_every_key_is_present_even_when_it_is_not_set() -> None:
    """An untouched optional field is ``None``, not missing."""
    data = normalise_choreops_link_data(
        {
            CHOREOPS_ENTRY_ID_KEY: "choreops-1",
            PRIVILEGE_KEY: "garden",
            USER_NAME_KEY: "Anna",
            REWARD_NAME_KEY: "Bildschirmzeit",
        }
    )
    expect(data[COST_OVERRIDE_KEY] is None, "no cost override means ChoreOps' own price")
    expect(
        set(data) == set(CHOREOPS_DATA_KEYS),
        "every non-legacy key is present",
    )


def test_a_free_reward_costs_nothing_and_is_not_no_cost() -> None:
    """``0`` is a price, ``None`` is "not set" -- two different things."""
    free = normalise_choreops_link_data(DATA)
    unset = normalise_choreops_link_data({**DATA, COST_OVERRIDE_KEY: None})
    expect(free[COST_OVERRIDE_KEY] == 0.0, "a gifted reward costs nothing")
    expect(unset[COST_OVERRIDE_KEY] is None, "an unset cost is not a gift")


def test_a_negative_cost_is_refused() -> None:
    """A cost may not be negative -- it would give points instead of charging."""
    with pytest.raises(ValueError, match="cost_override"):
        normalise_choreops_link_data({**DATA, COST_OVERRIDE_KEY: -5})


def test_a_missing_key_is_refused() -> None:
    """A mapping without a name is not a mapping."""
    with pytest.raises(ValueError, match="missing keys"):
        normalise_choreops_link_data({CHOREOPS_ENTRY_ID_KEY: "choreops-1"})


def test_an_unknown_key_is_refused() -> None:
    """A typo in the form must not invent config the coordinator cannot read."""
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_choreops_link_data({**DATA, "user": "Anna"})


def test_legacy_approver_keys_are_accepted_and_dropped() -> None:
    """A stored mapping from before AP101 still loads; the keys are dropped."""
    legacy = {
        **DATA,
        APPROVER_NAME_KEY: "Mama",
        PARENT_APPROVERS_KEY: {"u-mom": "Mama", "u-dad": "Papa"},
    }
    data = normalise_choreops_link_data(legacy)
    expect(
        not any(key in data for key in LEGACY_APPROVER_KEYS),
        "the legacy keys are not written again",
    )
    link = choreops_link_from_subentry("c1", legacy)
    expect(link.user_name == "Anna", "the mapping loads normally")
    expect(not hasattr(link, "approver_name"), "the model names no approver")
    expect(
        not any(key in choreops_link_to_subentry(link) for key in LEGACY_APPROVER_KEYS),
        "re-saving drops the legacy keys",
    )


def test_the_roundtrip_yields_the_same_mapping() -> None:
    """Reading a subentry back yields the mapping that was stored."""
    link = choreops_link_from_subentry("c1", DATA)
    expect(link.child_id == "c1", "the child is the handle of the mapping")
    expect(link.choreops_entry_id == "choreops-1", "the entry is kept")
    expect(link.privilege == "garden", "the privilege is kept")
    expect(link.user_name == "Anna", "the user is kept")
    expect(link.reward_name == "30 Min Bildschirmzeit", "the reward is kept")
    expect(not hasattr(link, "approver_name"), "the mapping has no approver")
    expect(link.cost_override == 0.0, "the cost is kept")
    again = choreops_link_from_subentry(link.child_id, choreops_link_to_subentry(link))
    expect(again == link, "the roundtrip is lossless")


def test_one_child_has_at_most_one_mapping() -> None:
    """A second mapping for the same child is refused."""
    with pytest.raises(ValueError, match="duplicate entries"):
        choreops_links_from_subentries([("c1", DATA), ("c1", DATA)])


def test_the_coordinator_keeps_the_first_mapping_of_a_child() -> None:
    """A broken subentry is dropped, and the first mapping of a child wins."""
    links = usable_choreops_links_from_subentries(
        [
            ("c1", DATA),
            ("c1", {**DATA, USER_NAME_KEY: "Ben"}),
            ("c2", {**DATA, USER_NAME_KEY: "Ben"}),
            ("c3", {"nonsense": True}),
        ]
    )
    expect(len(links) == 2, "the broken subentry is dropped")
    expect(links[0].user_name == "Anna", "the first mapping of a child wins")
    expect(links[1].child_id == "c2", "the other child keeps its mapping")


def test_the_entity_ids_name_their_object() -> None:
    """The unique id of a ChoreOps entity says what the entity stands for."""
    user = parse_choreops_entity("e1", "e1_anna")
    expect(user is not None, "the entity of the entry is read")
    expect(user.kind == CHOREOPS_USER, "a bare id is a user")
    expect(user.object_id == "anna", "the id of the user is the first part")

    reward = parse_choreops_entity("e1", "e1_screen_reward")
    expect(reward is not None and reward.kind == CHOREOPS_REWARD, "a reward is a reward")
    expect(reward.object_id == "screen", "the id of the reward is the first part")

    approver = parse_choreops_entity("e1", "e1_mama_approver")
    expect(
        approver is not None and approver.kind == CHOREOPS_APPROVER,
        "an approver is an approver",
    )

    pair = parse_choreops_entity("e1", "e1_anna_screen_reward_status")
    expect(pair is not None and pair.kind == CHOREOPS_REWARD_STATUS, "the pair is a status")
    expect(pair.user_id == "anna", "the pair names the user")
    expect(pair.reward_id == "screen", "the pair names the reward")


def test_an_entity_of_another_entry_belongs_to_nothing() -> None:
    """Only the entities of the chosen ChoreOps entry are read."""
    expect(
        parse_choreops_entity("e1", "e2_anna") is None,
        "the entity of another entry is not read",
    )
    expect(parse_choreops_entity("e1", "") is None, "an entity without an id is not read")

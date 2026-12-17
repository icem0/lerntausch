"""
The rewards page of the panel (December 2026): "which solved task earns what".

``lerntausch/save_reward`` writes the rule and the ChoreOps reward of one
privilege in one step, ``lerntausch/delete_reward`` removes both, and
``lerntausch/save_choreops_child`` names the child's ChoreOps user. Since
AP101 there is no approver in the call and none in the document. Every ChoreOps
name is checked against what ChoreOps exposes, and ``lerntausch/get_config``
hands the panel those names.
"""

from __future__ import annotations

import asyncio
import json
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    Child,
    State,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_DELETE_REWARD,
    CMD_GET_CONFIG,
    CMD_IMPORT_TASKS,
    CMD_SAVE_CHOREOPS_CHILD,
    CMD_SAVE_REWARD,
    COMMANDS,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

STATE = State(children=(Child(child_id="anna", name="Anna", grade=3, ha_user_id="u-anna"),))
ADMIN = User("u-admin", name="Parent", is_admin=True)
ANNA = User("u-anna", name="Anna")
NOTES = [
    {"id": f"rechnen-{n}", "type": "number", "question": f"{n} · 2 = ?", "answer": n * 2}
    for n in (1, 2)
]
DOCUMENT = json.dumps({"format": "lerntausch.tasks", "version": 1, "notes": NOTES})
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> dict[str, object]:
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _choreops(hass: HomeAssistant) -> None:
    """One ChoreOps instance with Anna, a reward and the approver entity Mama."""
    entry = ConfigEntry("choreops-1", {"title": "ChoreOps"})
    entry.domain = "choreops"
    entry.title = "ChoreOps"
    asyncio.run(hass.config_entries.async_add(entry))
    registry = entity_registry.async_get(hass)
    for unique_id, name in (
        ("choreops-1_anna", "Anna"),
        ("choreops-1_screen_reward", "30 Min Tablet"),
        ("choreops-1_mama_approver", "Mama"),
    ):
        registry.async_get_or_create(
            "sensor", "choreops", unique_id, config_entry=entry, original_name=name
        )


def _setup() -> tuple[HomeAssistant, ConfigEntry]:
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ANNA):
        hass.auth.async_add_user(user)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    register_services(hass)
    register_commands(hass)
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=DOCUMENT)
    _choreops(hass)
    return hass, entry


def _data(entry: ConfigEntry, subentry_type: str) -> list[dict[str, object]]:
    return [dict(one.data) for one in subentries_of(entry, subentry_type)]


def test_the_commands_are_registered() -> None:
    """All three are documented commands."""
    expect(
        {CMD_SAVE_REWARD, CMD_DELETE_REWARD, CMD_SAVE_CHOREOPS_CHILD} <= set(COMMANDS),
        "listed",
    )


def test_the_document_offers_the_choreops_names() -> None:
    """The panel gets the instances with their users, rewards and approvers."""
    hass, _entry = _setup()
    document = _ws(hass, ADMIN, CMD_GET_CONFIG)
    choreops = document["choreops"]
    expect(choreops["installed"] is True, "ChoreOps is installed")  # type: ignore[index]
    one = choreops["entries"][0]  # type: ignore[index]
    expect(one["rewards"] == ["30 Min Tablet"], "the reward is offered")
    expect(one["users"] == ["Anna"], "the user is offered")
    expect(one["approvers"] == ["Mama"], "the ChoreOps mirror still names its approvers")
    expect("approver_suggestions" not in choreops, "the page needs no approver suggestions")  # type: ignore[operator]
    expect("parent_accounts" not in choreops, "and no parent accounts to name an approver for")  # type: ignore[operator]


def test_a_reward_writes_its_name_and_the_choreops_reward() -> None:
    """One step: the reward (v0.17.0: no tasks) and the ChoreOps reward."""
    hass, entry = _setup()
    _ws(
        hass, ADMIN, CMD_SAVE_REWARD,
        privilege="Tablet", choreops_reward="30 Min Tablet", cost_override=0,
    )
    expect(not _data(entry, RULE_SUBENTRY_TYPE), "no rule any more")
    expect(_data(entry, "reward_def") == [{"name": "Tablet"}], "the reward itself")
    rewards = _data(entry, CHOREOPS_REWARD_SUBENTRY_TYPE)
    expect(rewards[0]["reward_name"] == "30 Min Tablet", "the ChoreOps reward is stored")
    expect(rewards[0]["choreops_entry_id"] == "choreops-1", "the only instance is taken")
    expect(rewards[0]["cost_override"] == 0, "0 is a real cost")
    # v0.18.6: a ChoreOps reward of a reward of its own is in order -- no note.
    coordinator = hass.data[DOMAIN]["eid"]
    expect(
        not [one for one in coordinator.repair_issues if "privilege_unknown" in one],
        f"no privilege_unknown note: {coordinator.repair_issues}",
    )
    # A change keeps the reward and drops the ChoreOps reward when it is emptied.
    _ws(hass, ADMIN, CMD_SAVE_REWARD, privilege="Tablet", choreops_reward="")
    expect(_data(entry, "reward_def") == [{"name": "Tablet"}], "kept")
    expect(not _data(entry, CHOREOPS_REWARD_SUBENTRY_TYPE), "the ChoreOps reward is gone")


def test_an_unknown_choreops_reward_is_refused() -> None:
    """A name ChoreOps does not know is never stored."""
    hass, entry = _setup()
    with pytest.raises(ServiceValidationError, match="does not know the reward"):
        _ws(hass, ADMIN, CMD_SAVE_REWARD, privilege="Tablet", task_ids=["rechnen-1"],
            choreops_reward="Eis")
    expect(not _data(entry, "reward_def"), "nothing was written")


def test_deleting_a_reward_removes_everything() -> None:
    """The rule and the ChoreOps reward go together."""
    hass, entry = _setup()
    _ws(hass, ADMIN, CMD_SAVE_REWARD, privilege="Tablet", task_ids=["rechnen-1"],
        choreops_reward="30 Min Tablet")
    _ws(hass, ADMIN, CMD_DELETE_REWARD, privilege="Tablet")
    expect(not _data(entry, RULE_SUBENTRY_TYPE), "the rule is gone")
    expect(not _data(entry, CHOREOPS_REWARD_SUBENTRY_TYPE), "the ChoreOps reward is gone")


def test_a_child_is_connected_to_its_choreops_user() -> None:
    """The link needs no privilege and names no approver (AP101)."""
    hass, entry = _setup()
    _ws(hass, ADMIN, CMD_SAVE_CHOREOPS_CHILD, child_id="anna", user_name="Anna")
    links = _data(entry, CHOREOPS_SUBENTRY_TYPE)
    expect(links[0]["user_name"] == "Anna", "stored")
    expect("approver_name" not in links[0], "no approver is stored")
    expect("parent_approvers" not in links[0], "and no per-parent table")
    expect(links[0]["privilege"] is None, "no bridge pair")
    coordinator = hass.data[DOMAIN]["eid"]
    expect(len(coordinator.choreops_links) == 1, "the coordinator uses the link")
    _ws(hass, ADMIN, CMD_SAVE_CHOREOPS_CHILD, child_id="anna", user_name="Anna")
    expect(_data(entry, CHOREOPS_SUBENTRY_TYPE)[0]["user_name"] == "Anna", "re-saving keeps it")
    _ws(hass, ADMIN, CMD_SAVE_CHOREOPS_CHILD, child_id="anna", user_name="")
    expect(not _data(entry, CHOREOPS_SUBENTRY_TYPE), "an empty user disconnects")


def test_the_document_and_link_name_no_approver() -> None:
    """AP101: the document and the link carry no approver and no table."""
    hass, entry = _setup()
    _ws(hass, ADMIN, CMD_SAVE_CHOREOPS_CHILD, child_id="anna", user_name="Anna")
    document = _ws(hass, ADMIN, CMD_GET_CONFIG)
    stored = [one for one in document["choreops_links"] if one["child_id"] == "anna"][0]  # type: ignore[index]
    expect("approver_name" not in stored, "the link view names no approver")
    expect("parent_approvers" not in stored, "and no per-parent table")
    coordinator = hass.data[DOMAIN]["eid"]
    link = coordinator.choreops_links[0]
    expect(not hasattr(link, "approver_name"), "the model names no approver")
    expect(not hasattr(link, "parent_approvers"), "and no per-parent table")


def test_a_child_may_not_write() -> None:
    """Parent-only."""
    hass, _entry = _setup()
    with pytest.raises(PermissionsRequired):
        _ws(hass, ANNA, CMD_SAVE_REWARD, privilege="Tablet", task_ids=["rechnen-1"])

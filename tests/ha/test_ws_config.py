"""
Tests for the configuration document of the config panel (**AP80**).

The panel under **Settings > Devices & services** reads the *configuration* of
the entry: its children, its tasks, its rules, its rewards, its ChoreOps
mappings, its ChoreOps rewards and its parents. The command that hands the
document out (``lerntausch/get_config``) is **parent-only**, and the document
is a **whitelist**: the payload of a task travels without the key that names
the right answer.
"""

from __future__ import annotations

import asyncio
import json
from itertools import count

from homeassistant import HomeAssistant
from homeassistant.components.websocket_api import Connection, User

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Child,
    ChoreOpsLink,
    ChoreOpsReward,
    Parent,
    Reward,
    RewardAction,
    Rule,
    State,
    Task,
    TaskKind,
    generate_math_task,
)
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_GET_CONFIG,
    COMMANDS,
    register_commands,
    set_approvers,
)
from custom_components.lerntausch.ws_config_view import config_view
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

TASK = generate_math_task(3, seed=17)
STATE = State(
    children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),),
    tasks=(TASK,),
    rules=(
        Rule(
            rule_id="r1",
            privilege="garden",
            task_ids=(TASK.task_id,),
            max_attempts=2,
            expiry_minutes=30,
            lockout_minutes=15,
            require_approval=True,
        ),
    ),
)

ADMIN = User("u-admin", name="Admin User", is_admin=True)
APPROVER = User("u-approver", name="Approver User")
ADA = User("u-c1", name="Ada")

# Core requires every websocket message to carry an ``id``; the ids increase.
_MESSAGE_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(hass: HomeAssistant) -> LernTauschCoordinator:
    """Store the state and hand the coordinator a full configuration."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    coordinator.rewards = (
        Reward(
            privilege="garden",
            entity_id="switch.greenhouse",
            action=RewardAction.TURN_ON,
            value=None,
            revert_action=RewardAction.TURN_OFF,
        ),
    )
    coordinator.choreops_links = (
        ChoreOpsLink(
            child_id="c1",
            choreops_entry_id="choreops-1",
            privilege="garden",
            user_name="Ada",
            reward_name="Bildschirmzeit",
            cost_override=0,
        ),
    )
    coordinator.choreops_rewards = (
        ChoreOpsReward(
            privilege="garden",
            choreops_entry_id="choreops-1",
            reward_name="Garten",
            cost_override=10,
        ),
    )
    coordinator.parents = (
        Parent(
            parent_id="u-mama",
            ha_user_id="u-mama",
            notify_service="notify.mobile_app_mama",
            own_view=False,
        ),
    )
    coordinator.repair_issues = ("choreops_link_broken: Ada",)
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    register_commands(hass)
    return coordinator


def _ws(hass: HomeAssistant, user: User | None, command: str, **fields: object) -> object:
    """Dispatch a websocket message over a connection authenticated as ``user``."""
    msg: dict[str, object] = {"id": next(_MESSAGE_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def test_the_command_is_registered() -> None:
    """The panel's command is one of the documented commands."""
    hass = HomeAssistant()
    _setup(hass)
    expect(CMD_GET_CONFIG in COMMANDS, "the command is documented")
    expect(
        len(hass.websocket._commands) == len(COMMANDS),  # type: ignore[attr-defined]
        "every command is registered",
    )


def test_an_admin_gets_the_configuration() -> None:
    """An admin (parent role) gets every section of the configuration."""
    hass = HomeAssistant()
    _setup(hass)
    payload = _ws(hass, ADMIN, CMD_GET_CONFIG)
    expect(isinstance(payload, dict), "a document is returned")
    document = payload  # type: ignore[assignment]
    expect(len(document["children"]) == 1, "the child is there")  # type: ignore[index]
    expect(len(document["tasks"]) == 1, "the task is there")  # type: ignore[index]
    expect(len(document["rules"]) == 1, "the rule is there")  # type: ignore[index]
    expect(len(document["rewards"]) == 1, "the reward is there")  # type: ignore[index]
    expect(len(document["choreops_links"]) == 1, "the mapping is there")  # type: ignore[index]
    expect(len(document["choreops_rewards"]) == 1, "the ChoreOps reward is there")  # type: ignore[index]
    expect(len(document["parents"]) == 1, "the parent is there")  # type: ignore[index]
    expect(
        document["repair_issues"] == ["choreops_link_broken: Ada"],  # type: ignore[index]
        "the repair notes travel",
    )


def test_the_document_says_whether_a_parent_is_notified() -> None:
    """The parent record carries the effect, not the switch alone."""
    hass = HomeAssistant()
    coordinator = _setup(hass)
    coordinator.parents = (
        Parent(
            parent_id="u-mama",
            ha_user_id="u-mama",
            notify_service="notify.mobile_app_mama",
            own_view=False,
        ),
        Parent(
            parent_id="u-papa",
            ha_user_id="u-papa",
            notify_service=None,
            own_view=False,
        ),
    )
    document = _ws(hass, ADMIN, CMD_GET_CONFIG)  # type: ignore[assignment]
    parents = document["parents"]  # type: ignore[index]
    expect(parents[0]["notify_active"] is True, "the targeted parent is notified")  # type: ignore[index]
    expect(parents[1]["notify_active"] is False, "the targetless one is not")  # type: ignore[index]


def test_the_document_names_the_configuration() -> None:
    """The names the forms use are the names the panel shows."""
    hass = HomeAssistant()
    _setup(hass)
    document = _ws(hass, ADMIN, CMD_GET_CONFIG)  # type: ignore[assignment]
    child = document["children"][0]  # type: ignore[index]
    expect(child["child_id"] == "c1", "the child keeps its id")  # type: ignore[index]
    expect(child["ha_user_id"] == "u-c1", "and its account")  # type: ignore[index]
    reward = document["rewards"][0]  # type: ignore[index]
    expect(reward["entity_id"] == "switch.greenhouse", "the reward names its entity")  # type: ignore[index]
    expect(reward["action"] == "turn_on", "and its action")  # type: ignore[index]
    expect(reward["revert_action"] == "turn_off", "and its reverse action")  # type: ignore[index]
    link = document["choreops_links"][0]  # type: ignore[index]
    expect(link["user_name"] == "Ada", "the mapping names the ChoreOps user")  # type: ignore[index]
    # A cost of zero is a real value: a gifted reward.
    expect(link["cost_override"] == 0, "the zero cost travels")  # type: ignore[index]


def test_the_payload_of_a_task_travels_without_the_answer() -> None:
    """The panel shows the question -- never the key that names the right answer."""
    hass = HomeAssistant()
    _setup(hass)
    document = _ws(hass, ADMIN, CMD_GET_CONFIG)  # type: ignore[assignment]
    task = document["tasks"][0]  # type: ignore[index]
    expect(task["question"] != "", "the question is there")  # type: ignore[index]
    text = json.dumps(document)
    for key in ("target", "correct", "answers", "word", "expected"):
        expect(f'"{key}"' not in text, f"no {key} field travels to the panel")


def test_a_task_carries_its_grouping_keys() -> None:
    """The task page groups by Fach and tag: a catalog task names both."""
    from custom_components.lerntausch.logic.catalog import CATALOG_TASKS, task_from_catalog
    from custom_components.lerntausch.ws_config_view import config_view

    entry = CATALOG_TASKS[0]
    tagged = task_from_catalog(entry)
    document = config_view(State(tasks=(tagged, TASK)))
    catalog, generated = document["tasks"]
    expect(catalog["subject"] == entry.subject, "a catalog task names its Fach")
    expect(set(entry.topics) <= set(catalog["tags"]), "and the catalog's tags")
    expect(generated["subject"] == "math", "a generated calculation is Mathematik")
    expect(generated["tags"] == [], "and no tags")


def test_an_approver_gets_the_configuration() -> None:
    """An account the entry names as approver holds the parent role."""
    hass = HomeAssistant()
    _setup(hass)
    set_approvers(hass, (APPROVER.id,))
    payload = _ws(hass, APPROVER, CMD_GET_CONFIG)
    expect(isinstance(payload, dict), "the approver gets the document")
    expect(len(payload["children"]) == 1, "and it carries the children")  # type: ignore[index]


def test_a_child_is_refused() -> None:
    """A child never sees the configuration of the entry."""
    hass = HomeAssistant()
    _setup(hass)
    try:
        _ws(hass, ADA, CMD_GET_CONFIG)
    except PermissionsRequired as err:
        expect("requires the parent" in str(err), "the refusal names the role")
        return
    raise AssertionError("a child must not read the configuration")


def test_a_choice_task_travels_with_its_options_but_not_the_right_one() -> None:
    """The preview of the panel shows what the child chooses from (v1.2.0)."""
    task = Task(
        task_id="fluss",
        kind=TaskKind.MC,
        payload={"question": "Welcher Fluss?", "options": ["Rhein", "Elbe"], "correct": 1},
    )
    record = config_view(State(tasks=(task,)))["tasks"][0]
    expect(record["options"] == ["Rhein", "Elbe"], "the options travel")
    expect("correct" not in record, "the right answer does not")
    plain = config_view(STATE)["tasks"][0]
    expect(plain["options"] == [], "a calculation has no options")

"""
Children and parents written by the panel (v1.4.0).

Pinned here: ``lerntausch/save_child`` and ``lerntausch/save_parent`` add and
change the subentries, keep what the form does not show, refuse what the
subentry flows refuse -- with a stable key -- and are open to admins only.
"""

from __future__ import annotations

import asyncio
from itertools import count

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import CHILD_SUBENTRY_TYPE, PARENT_SUBENTRY_TYPE
from custom_components.lerntausch.websocket_api import CMD_GET_CONFIG, register_commands
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired
from custom_components.lerntausch.ws_people import CMD_SAVE_CHILD, CMD_SAVE_PARENT
from custom_components.lerntausch.ws_registry import approver_ids

ADMIN = User("u-admin", name="Mum", is_admin=True)
DAD = User("u-dad", name="Dad")
ANNA = User("u-anna", name="Anna")
BEN = User("u-ben", name="Ben")
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _ready() -> tuple[HomeAssistant, ConfigEntry]:
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {})
    entry.title = "Familie"
    asyncio.run(hass.config_entries.async_add(entry))
    anna = {
        "name": "Anna", "ha_user_id": "u-anna", "birth_year": None, "school_type": "gymnasium",
        "grade": 5, "grade_school_year": 2026, "blocked_task_ids": ["t1"],
        "generate_math": False, "notify_service": "mobile_app_anna",
    }
    dad = {"ha_user_id": "u-dad", "notify_service": None, "own_view": True}
    for data, kind, title, uid in (
        (anna, CHILD_SUBENTRY_TYPE, "Anna", "anna"),
        (dad, PARENT_SUBENTRY_TYPE, "Dad", "u-dad"),
    ):
        hass.config_entries.async_add_subentry(
            entry, ConfigSubentry(data, kind, title, unique_id=uid)
        )
    for user in (ADMIN, DAD, ANNA, BEN):
        hass.auth.async_add_user(user)
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update(entry))
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_commands(hass)
    return hass, entry


def _ws(hass: HomeAssistant, command: str, user: User = ADMIN, **fields: object) -> dict:
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _data(entry: ConfigEntry, kind: str, uid: str) -> dict[str, object]:
    return next(dict(one.data) for one in subentries_of(entry, kind) if one.unique_id == uid)


def _refused(hass: HomeAssistant, command: str, key: str, **fields: object) -> None:
    with pytest.raises(ServiceValidationError, match=f"^{key}: "):
        _ws(hass, command, **fields)


def test_a_child_is_added_and_known_at_once() -> None:
    """The name and the id come from the account; the coordinator knows the child."""
    hass, entry = _ready()
    saved = _ws(hass, CMD_SAVE_CHILD, ha_user_id="u-ben", grade=3, school_type="grundschule")
    expect(saved == {"child_id": "ben", "name": "Ben"}, f"answer: {saved}")
    data = _data(entry, CHILD_SUBENTRY_TYPE, "ben")
    expect(data["grade"] == 3 and data["school_type"] == "grundschule", f"data: {data}")
    children = [child["child_id"] for child in _ws(hass, CMD_GET_CONFIG)["children"]]
    expect(children == ["anna", "ben"], f"children: {children}")


def test_a_changed_child_keeps_what_the_form_does_not_show() -> None:
    """Its id, its exceptions and its switch stay; the notify target can be cleared."""
    hass, entry = _ready()
    _ws(hass, CMD_SAVE_CHILD, child_id="anna", ha_user_id="u-anna", grade=6,
        birth_year=None, school_type="realschule", notify_service=None)
    data = _data(entry, CHILD_SUBENTRY_TYPE, "anna")
    expect(data["grade"] == 6 and data["school_type"] == "realschule", f"data: {data}")
    expect(list(data["blocked_task_ids"]) == ["t1"], "the exceptions stay")
    expect(data["generate_math"] is False, "the switch stays")
    expect(data["notify_service"] is None, "the target is cleared")


def test_a_bad_child_is_refused_with_a_key() -> None:
    """Every refusal names its reason and writes nothing."""
    hass, entry = _ready()
    _refused(hass, CMD_SAVE_CHILD, "class_required", ha_user_id="u-ben")
    _refused(hass, CMD_SAVE_CHILD, "invalid_account", ha_user_id="", grade=3)
    _refused(hass, CMD_SAVE_CHILD, "invalid_account", ha_user_id="u-nobody", grade=3)
    _refused(hass, CMD_SAVE_CHILD, "child_is_parent", ha_user_id="u-admin", grade=3)
    _refused(hass, CMD_SAVE_CHILD, "child_is_parent", ha_user_id="u-dad", grade=3)
    _refused(hass, CMD_SAVE_CHILD, "already_enrolled", ha_user_id="u-anna", grade=3)
    _refused(hass, CMD_SAVE_CHILD, "class_out_of_range", ha_user_id="u-ben", birth_year=1980)
    _refused(hass, CMD_SAVE_CHILD, "notify_target_taken", ha_user_id="u-ben", grade=3,
             notify_service="mobile_app_anna")
    _refused(hass, CMD_SAVE_CHILD, "unknown_person", child_id="zoe", ha_user_id="u-ben", grade=3)
    expect(len(subentries_of(entry, CHILD_SUBENTRY_TYPE)) == 1, "nothing was written")


def test_a_parent_is_added_and_changed() -> None:
    """The account is the id, and it holds the parent role right away."""
    hass, entry = _ready()
    _ws(hass, CMD_SAVE_PARENT, ha_user_id="u-ben", notify_service=None, own_view=True)
    expect("u-ben" in approver_ids(hass), f"approvers: {approver_ids(hass)}")
    _ws(hass, CMD_SAVE_PARENT, parent_id="u-dad", ha_user_id="u-dad",
        notify_service="mobile_app_dad", own_view=False)
    data = _data(entry, PARENT_SUBENTRY_TYPE, "u-dad")
    expect(data["notify_service"] == "mobile_app_dad", f"data: {data}")
    expect(data["own_view"] is False, f"data: {data}")
    _refused(hass, CMD_SAVE_PARENT, "already_configured", ha_user_id="u-dad")
    _refused(hass, CMD_SAVE_PARENT, "parent_is_child", ha_user_id="u-anna")


def test_only_an_admin_may_write_and_sees_the_accounts() -> None:
    """A parent without admin rights reads the lists; they cannot hand out the role."""
    hass, _entry = _ready()
    choices = _ws(hass, CMD_GET_CONFIG)["people"]
    expect({"id": "u-ben", "name": "Ben", "admin": False} in choices["accounts"], f"{choices}")
    expect(choices["child_notify"] == {"anna": "mobile_app_anna"}, f"{choices}")
    expect("people" not in _ws(hass, CMD_GET_CONFIG, DAD), "no accounts for a non-admin")
    for user in (DAD, ANNA):
        with pytest.raises(PermissionsRequired):
            _ws(hass, CMD_SAVE_PARENT, user, ha_user_id="u-ben")
        with pytest.raises(PermissionsRequired):
            _ws(hass, CMD_SAVE_CHILD, user, ha_user_id="u-ben", grade=3)

"""
Tests for the LernTausch WebSocket **wire protocol** (AP32).

Core validates every websocket message before a handler sees it
(``components/websocket_api/connection.py``:325 calls ``schema(msg)``) and its
schema **rejects unknown keys**: ``probatio``'s default ``PREVENT_EXTRA``,
which ``BASE_COMMAND_MESSAGE_SCHEMA`` (``components/websocket_api/messages.py``:31)
does not override. Three consequences are pinned here:

* the declared fields are the **whole** protocol -- a message with ``now`` (or
  any other field the command does not declare) is refused and the command
  does not run;
* ``config_entry_id`` names the entry a command works on, and the viewer is
  resolved against **that** entry -- not against another one;
* with several entries set up, a command without a target is refused with a
  message that **names** the entries to choose from, while a command with a
  target works.

The shim validates the message the way core does (``tests/ha/conftest.py``), so
these tests are about the protocol the integration declares -- not about the
shim's own bookkeeping.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from itertools import count

import probatio
import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import Child, State
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.websocket_api import (
    CMD_GET_STATE,
    CMD_OFFER_CHALLENGE,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

ADMIN = User("u-admin", name="Admin User", is_admin=True)
CEM = User("u-c9", name="Cem")

STATE_A = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
STATE_B = State(children=(Child(child_id="c9", name="Cem", grade=3, ha_user_id="u-c9"),))

# Core requires every message to carry an ``id``; the ids have to increase.
_MESSAGE_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _ws(hass: HomeAssistant, user: User | None, command: str, **fields: object) -> object:
    """Dispatch a websocket message over a connection authenticated as ``user``."""
    msg: dict[str, object] = {"id": next(_MESSAGE_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _entry(
    hass: HomeAssistant,
    entry_id: str,
    title: str,
    state: State,
) -> LernTauschCoordinator:
    """Register one LernTausch entry with a title and a state of its own."""
    entry = ConfigEntry(entry_id)
    entry.title = title
    asyncio.run(hass.config_entries.async_add(entry))
    coordinator = LernTauschCoordinator(hass)
    coordinator.state = state
    hass.data.setdefault(DOMAIN, {})[entry_id] = coordinator
    return coordinator


def _setup(hass: HomeAssistant) -> tuple[LernTauschCoordinator, LernTauschCoordinator]:
    """Register two entries with different children, plus services and commands."""
    first = _entry(hass, "eid-a", "Familie Ada", STATE_A)
    second = _entry(hass, "eid-b", "Familie Cem", STATE_B)
    register_services(hass)
    register_commands(hass)
    return first, second


def test_unknown_field_is_refused_and_nothing_runs() -> None:
    """A message with a field the command does not declare never reaches it."""
    hass = HomeAssistant()
    coordinator, _second = _setup(hass)
    with pytest.raises(probatio.Invalid):
        _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c1", now="2026-12-03T16:00:00")
    expect(coordinator.state.challenges == (), "the refused message changed nothing")


def test_seed_is_refused() -> None:
    """``seed`` is not part of the protocol either -- the task is not the caller's."""
    hass = HomeAssistant()
    coordinator, _second = _setup(hass)
    with pytest.raises(probatio.Invalid):
        _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c1", seed=17)
    expect(coordinator.state.challenges == (), "the refused message changed nothing")


def test_message_without_id_is_refused() -> None:
    """Core requires the ``id`` of a message; the shim refuses it the same way."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(probatio.Invalid):
        asyncio.run(
            hass.websocket.async_handle_message(
                hass,
                {"type": CMD_GET_STATE},
                Connection(ADMIN),
            )
        )


def test_config_entry_id_selects_the_entry_and_its_viewer() -> None:
    """The viewer is resolved against the entry the message targets."""
    hass = HomeAssistant()
    _setup(hass)
    payload = _ws(hass, CEM, CMD_GET_STATE, config_entry_id="eid-b")
    expect(payload["viewer"] == "c9", "the child of the targeted entry is the viewer")  # type:ignore[dict-item]
    with pytest.raises(PermissionsRequired, match="not an enrolled child"):
        _ws(hass, CEM, CMD_GET_STATE, config_entry_id="eid-a")


def test_two_entries_need_a_target_and_name_them() -> None:
    """Without a target the message names the entries to choose from."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="multiple LernTausch entries") as err:
        _ws(hass, ADMIN, CMD_GET_STATE)
    message = str(err.value)
    expect("Familie Ada" in message, "the message names the first entry")
    expect("eid-b" in message, "the message names the entry id to send")


def test_command_with_config_entry_id_works_with_two_entries() -> None:
    """A command that names its entry works, even with a second entry set up."""
    hass = HomeAssistant()
    first, second = _setup(hass)
    offer = _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c9", config_entry_id="eid-b")
    expect(len(second.state.challenges) == 1, "the challenge landed in the targeted entry")
    expect(first.state.challenges == (), "the other entry stayed untouched")
    expect(offer["challenge_id"].startswith("ch-c9-"), "the challenge belongs to the child")  # type:ignore[union-attr]


def test_the_command_runs_on_the_coordinators_clock() -> None:
    """The challenge is issued on the coordinator's clock -- the message has none."""
    hass = HomeAssistant()
    _first, second = _setup(hass)
    _ws(hass, ADMIN, CMD_OFFER_CHALLENGE, child_id="c9", config_entry_id="eid-b")
    issued = datetime.fromisoformat(second.state.challenges[-1].issued_at)
    clock = datetime.fromisoformat(second.clock())
    expect(
        abs((issued - clock).total_seconds()) < 60,
        "the challenge is issued now, not on a clock the caller chose",
    )


def test_every_command_declares_its_entry_target_and_no_clock() -> None:
    """Every command declares ``config_entry_id`` -- and neither ``now`` nor ``seed``."""
    hass = HomeAssistant()
    _setup(hass)
    for command in hass.websocket._commands:  # type: ignore[attr-defined]
        names = {str(getattr(key, "schema", key)) for key in command.schema.schema}
        expect("config_entry_id" in names, f"{command.command_type} names its entry")
        expect("now" not in names, f"{command.command_type} carries no clock")
        expect("seed" not in names, f"{command.command_type} carries no seed")
        expect(
            command.schema.extra == probatio.PREVENT_EXTRA,
            "core rejects the keys a command does not declare",
        )

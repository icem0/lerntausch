"""
The plumbing every LernTausch WebSocket command shares (**AP59** split).

The handlers in :mod:`custom_components.lerntausch.websocket_api` and the two
approval commands of :mod:`custom_components.lerntausch.websocket_answers` need
the same four things before they do anything: the **call data** of a message
(its own fields plus the entry target, never a clock), the **coordinator** of
the entry it targets, the **viewer** behind the connection, and the
**broadcast** of the lifecycle events a transition produced.

They lived as private helpers in ``websocket_api.py``; AP59 added a second
command module (that file is at the repository's 400-line budget) and a helper
module keeps the two from importing each other -- the handlers stay in their
own modules, the plumbing here.
"""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any

from .services_target import resolve_entry
from .ws_payload_filter import (
    Viewer,
    transition_events,
    viewer_for_connection,
    visible_events,
)
from .ws_registry import approver_ids
from .ws_subscriptions import prune, subscriptions

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from homeassistant.core import HomeAssistant

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = ["broadcast", "call_data", "sends_result", "target", "viewer"]


#: The shape of a LernTausch command handler: it answers with its result.
type Handler = Callable[[HomeAssistant, Any, dict[str, Any]], Awaitable[Any]]
#: The same handler once it answers through the connection.
type Responder = Callable[[HomeAssistant, Any, dict[str, Any]], Awaitable[None]]


def sends_result(handler: Handler) -> Responder:
    """
    Send what a command handler returns as the command's result.

    Core's ``websocket_api.async_response`` **discards** the value a handler
    returns (``components/websocket_api/decorators.py``: ``await func(hass,
    connection, msg)``) -- the answer has to be sent with
    ``connection.send_result(msg["id"], ...)``. Without that the caller never
    hears back: the config panel waited for ``lerntausch/get_config`` until its
    deadline and showed "Die Antwort hat zu lange gedauert." (0.7.0).

    The handlers keep returning their document (that is what they are tested
    on); this decorator sends it. An exception is left alone -- core turns it
    into the error answer (``connection.async_handle_exception``).
    """

    @functools.wraps(handler)
    async def answer(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
        result = await handler(hass, connection, msg)
        connection.send_result(msg["id"], result)

    return answer


def call_data(msg: dict[str, Any], **fields: Any) -> dict[str, Any]:
    """
    Build the service call data of a message: its own fields plus the target.

    The message carries **no** clock and **no** seed -- the wire protocol has no
    such fields (core refuses a message with an unknown key), and the clock is
    not the caller's to choose. Only the entry target is taken from the message;
    every other field is named by the handler, so nothing can slip in behind the
    protocol.
    """
    data = dict(fields)
    entry_id = msg.get("config_entry_id")
    if isinstance(entry_id, str) and entry_id.strip():
        data["config_entry_id"] = entry_id.strip()
    return data


def target(hass: HomeAssistant, msg: dict[str, Any]) -> LernTauschCoordinator:
    """
    Return the coordinator of the entry a message targets.

    The message's ``config_entry_id`` names the entry; with a single entry set
    up that one is the implicit target. Several entries and no target is an
    error that **names the entries** the caller may choose from.
    """
    _entry_id, coordinator = resolve_entry(hass, call_data(msg), source="websocket")
    return coordinator


def viewer(
    hass: HomeAssistant,
    connection: Any,
    coordinator: LernTauschCoordinator,
) -> Viewer:
    """Resolve the rights viewer behind ``connection`` against the target entry."""
    return viewer_for_connection(connection, coordinator.state, approver_ids(hass))


async def broadcast(hass: HomeAssistant, before: State, after: State) -> None:
    """Push the lifecycle events of a transition to every subscribed connection."""
    events = transition_events(before, after)
    if not events:
        return
    prune(hass)
    for connection, recipient in subscriptions(hass):
        for event in visible_events(recipient, events):
            connection.send_message(event)

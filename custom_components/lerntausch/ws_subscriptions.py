"""
The subscription registry of the LernTausch WebSocket surface (AP42).

Every connection that subscribes to the state stream is remembered, so the
lifecycle events can be pushed to it. The helpers lived in ``websocket_api.py``
and grew past the repository's 400-line budget; they live here now.

They also carry the **hygiene** (AP39): a connection that hung up is dropped,
and a connection that subscribes again (the card does after every dashboard
reload) is not registered twice -- before, the list grew without bound.

The keys of the bucket come from ``ws_registry.py``, the module the WebSocket
and the service path share.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .ws_payload_filter import PermissionsRequired
from .ws_registry import WS_CONNECTIONS_KEY, WS_REGISTRY_KEY

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .ws_payload_filter import Viewer

__all__ = [
    "prune",
    "register_subscription",
    "subscriptions",
]


def subscriptions(hass: HomeAssistant) -> list[tuple[Any, Viewer]]:
    """Return the per-hass list of subscribed ``(connection, viewer)`` pairs."""
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    connections = bucket.setdefault(WS_CONNECTIONS_KEY, [])
    if not isinstance(connections, list):
        msg = "websocket: subscription registry is malformed"
        raise PermissionsRequired(msg)
    return connections


def prune(hass: HomeAssistant) -> None:
    """
    Drop the subscriptions whose connection is gone (AP39).

    A connection is gone when it has no subscribers left -- core's
    ``ActiveConnection.subscriptions`` is the map of its own subscriptions, so
    an empty map means the browser hung up.
    """
    connections = subscriptions(hass)
    alive = [pair for pair in connections if _connection_is_open(pair[0])]
    if len(alive) != len(connections):
        hass.data.setdefault(WS_REGISTRY_KEY, {})[WS_CONNECTIONS_KEY] = alive


def _connection_is_open(connection: Any) -> bool:
    """Report whether the connection still has a subscription (core's own map)."""
    subs = getattr(connection, "subscriptions", None)
    if subs is None:
        # A connection without the map (the test shim) counts as open.
        return True
    return bool(subs)


def register_subscription(hass: HomeAssistant, connection: Any, viewer: Viewer) -> None:
    """Remember a connection, without registering the same one twice (AP39)."""
    prune(hass)
    connections = subscriptions(hass)
    if not any(existing is connection for existing, _ in connections):
        connections.append((connection, viewer))

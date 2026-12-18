"""
The registry the WebSocket and the service path share (AP13, extended by AP31).

Two things live here, and both are needed by **both** rights paths:

* the key the registry bucket hangs under (``hass.data["lerntausch.ws"]``) -- a
  key of its own, so the rights bookkeeping never disturbs the
  ``hass.data[DOMAIN]`` bucket the coordinator of an entry lives in;
* the list of Home Assistant accounts that hold the parent (privilege-holder)
  role **without** being an admin (Q6 of ``docs/WORKINGPLAN.md`` §6: both are
  supported).

The list used to live in :mod:`custom_components.lerntausch.websocket_api`,
which the service path cannot import -- that module imports the service
handlers, so the dependency would be a cycle. AP31 therefore reads the *same*
list from the service path, so a non-admin parent holds the parent role in both
paths instead of only in the WebSocket one.

The coordinator derives the list from the entry's configured ``parent``
subentries on every setup and reload (:func:`set_approvers`); the default is
"admins only" until a parent subentry exists, which is the safe direction.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "WS_APPROVERS_KEY",
    "WS_CONNECTIONS_KEY",
    "WS_REGISTRY_KEY",
    "approver_ids",
    "set_approvers",
]

WS_REGISTRY_KEY = f"{DOMAIN}.ws"
WS_CONNECTIONS_KEY = "connections"
WS_APPROVERS_KEY = "approvers"


def approver_ids(hass: HomeAssistant) -> tuple[str, ...]:
    """
    Return the configured parent-account ids recorded on ``hass``.

    A malformed registry is read as "no parent accounts" rather than as an
    error: the safe direction is the one in which only admins hold the parent
    role.
    """
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    recorded = bucket.get(WS_APPROVERS_KEY, ())
    if not isinstance(recorded, tuple):
        return ()
    return recorded


def set_approvers(hass: HomeAssistant, user_ids: tuple[str, ...]) -> None:
    """
    Record the configured parent-account Home Assistant user ids for this run.

    ``ws_payload_filter`` grants the parent role to those ids as well as to every
    ``user.is_admin``. The coordinator writes the accounts of the usable
    ``parent`` subentries through this hook; reading it back defaults to the
    empty tuple, i.e. admins only.
    """
    bucket = hass.data.setdefault(WS_REGISTRY_KEY, {})
    bucket[WS_APPROVERS_KEY] = tuple(user_id for user_id in user_ids if user_id.strip())

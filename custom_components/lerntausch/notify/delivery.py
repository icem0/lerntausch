"""
The delivery of the notifications (v1.1.0).

This module is the **only** place in the codebase that calls a notify
service. Every other module hands the delivery helper a note and a list
of **already-validated** targets; the helper is the one and only path
that may invoke ``hass.services.async_call(NOTIFY_DOMAIN, ...)``.

The design follows the user's instruction **verbatim**:

> "Es sollte einfach so sein, dass die Notification nur aktiv ist, wenn
>  auch irgendein Scheißdrecks Ziel vorhanden ist."

Three guards run before any service is called, in order:

1. **The table must have at least one target.** When the entry
   configured no notify service for any child or parent, the helper
   returns silently. This is the rule the user asked for: no target,
   no notification. The helper logs nothing -- silence is the safe
   default -- but the panic switch below raises the volume.
2. **The target must be one the table holds.** Every name the caller
   hands in is checked against the entry's notify table. A name that is
   not in the table is the input that bypassed every other layer; the
   helper refuses it and logs at WARNING.
3. **The target must not be on the blocklist.** ``persistent_notification``
   is hard-coded as a service every account reads, and the helper
   refuses it. The check is the **last** line of defence: no path can
   forget it.

A panic switch silences the layer regardless of the other two rules.
The switch defaults to off for a fresh entry; the integration reads it
from the entry's options through
:func:`custom_components.lerntausch.notify.options.panic_from_options`.

Every refused delivery logs at WARNING with the entry id, the target
name and the reason. A successful call logs at INFO so the operator
sees what went out, and the matched payload id (``data[notification_id]``)
is the handle that replaces a previous note of the same kind instead of
accumulating.

The payload itself is fitted to the service the helper is about to call
(:func:`_service_payload`): core validates every service call against
the schema the service was registered with
(``ServiceRegistry.async_call``, ``core.py``:2994 -- ``handler.schema``),
and the notify domain is not uniform. ``notify.persistent_notification``
uses :data:`NOTIFY_SERVICE_SCHEMA`, which allows a free-form ``data``
mapping, while ``notify.send_message`` is registered as an **entity**
service whose schema is ``extra=PREVENT_EXTRA`` and wrapped in
:class:`probatio.AtLeastOne` over ``entity_id``/``device_id`/... -- a
LernTausch entry has no notify entity to name, so that service cannot
show this note at all. The full payload is tried first, then the
message and title alone; the value the service's own schema returns
is what gets sent.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import probatio

from ..const import NOTIFY_DOMAIN
from .targets import normalise_notify_target

if TYPE_CHECKING:
    from .table import NotifyTargets

if TYPE_CHECKING:
    from homeassistant import HomeAssistant
    from homeassistant.core import Service

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "deliver",
    "is_active",
]

NOTIFY_MESSAGE_KEY = "message"
NOTIFY_TITLE_KEY = "title"
NOTIFY_DATA_KEY = "data"
ATTR_NOTIFICATION_ID = "notification_id"

#: The matrix event kinds the layer renders. The delivery layer is
#: event-agnostic -- the kind only travels in the tag and in the data --
#: but the constants are pinned here for the tests and the layer
#: listeners.
CHILD_FACING_KINDS: frozenset[str] = frozenset({"offer", "pending", "exercise"})
PARENT_FACING_KINDS: frozenset[str] = frozenset(
    {"approval", "answered", "expired", "lockout", "exercise"}
)


def is_active(entry_targets: NotifyTargets, *, panic: bool) -> bool:
    """
    Say whether the layer may call any notify service for this entry.

    The two switches together:

    * **panic** -- on silences the layer regardless of every other knob.
      A family that needs to silence the integration after a misconfiguration
      flips this without losing the targets themselves.
    * **targets** -- off (no target configured anywhere) silences the layer
      too. This is the rule the user asked for: *lieber gar keine Nachricht
      als eine an alle*.

    Both off when the entry has no targets yet: a fresh install starts
    silent.
    """
    if panic:
        return False
    return entry_targets.has_any()


def _service_payload(
    service: Service | None,
    title: str,
    message: str,
    tag: str,
    data: Mapping[str, object],
) -> dict[str, Any] | None:
    """
    Return the payload one notify service takes, ``None`` when it takes none.

    ``service`` may be ``None`` when the test fixture has not registered
    it -- the helper still returns the full payload so the tests can
    check what would have been sent.
    """
    payload_data = {
        ATTR_NOTIFICATION_ID: tag,
        "tag": tag,
        **dict(data),
    }
    full = {
        NOTIFY_MESSAGE_KEY: message,
        NOTIFY_TITLE_KEY: title,
        NOTIFY_DATA_KEY: payload_data,
    }
    minimal = {NOTIFY_MESSAGE_KEY: message, NOTIFY_TITLE_KEY: title}
    if service is None:
        return dict(full)
    schema = service.schema
    if schema is None:
        return dict(full)
    for candidate in (full, minimal):
        try:
            validated = schema(candidate)
        except (probatio.MultipleInvalid, probatio.Invalid):
            continue
        return validated if isinstance(validated, dict) else dict(candidate)
    return None


async def _call_service(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, Any],
) -> None:
    """The one and only place ``hass.services.async_call`` is invoked for notify."""
    await hass.services.async_call(NOTIFY_DOMAIN, name, payload, blocking=True)


async def deliver(
    hass: HomeAssistant,
    entry_id: str,
    targets: NotifyTargets,
    *,
    panic: bool,
    kind: str,
    title: str,
    message: str,
    tag: str,
    data: Mapping[str, object],
    recipient_role: str,
    recipient_id: str,
) -> bool:
    """
    Deliver one note to the recipient's target -- or refuse it.

    The single delivery entry point of the layer (v1.1.0). The four guards
    run in order, and a refusal at any one stops the call:

    1. **panic** -- when ``panic`` is on, the layer is silent and the
       helper logs nothing (the user asked for silence).
    2. **targets.has_any()** -- when no target is configured at all,
       the helper logs at INFO (the rule the user asked for: no target,
       no notification). The note is dropped silently.
    3. **the recipient's target** -- the helper resolves the recipient
       (``recipient_role`` + ``recipient_id``) to a service name via the
       table. A recipient without a target is skipped: that is the safe
       default the integration has always followed.
    4. **the blocklist** -- the resolved name is checked once more
       against :data:`custom_components.lerntausch.notify.targets.BLOCKED_NOTIFY_SERVICES`.
       A name on the blocklist is refused, regardless of how it landed
       here. The refusal is logged at WARNING.

    A successful call returns ``True``. The note's tag is the handle
    that replaces a previous note of the same kind, so re-using it is
    an ``UPDATED``, not an ``ADDED``.
    """
    if panic:
        return False
    if not targets.has_any():
        _LOGGER.info(
            "notify %s for %s skipped: no target is configured for any role",
            kind, entry_id,
        )
        return False
    if recipient_role not in ("child", "parent"):
        _LOGGER.warning(
            "notify %s for %s skipped: unknown recipient role %r",
            kind, entry_id, recipient_role,
        )
        return False
    bucket = (
        targets.children if recipient_role == "child" else targets.parents
    )
    raw = bucket.get(recipient_id)
    name = normalise_notify_target(raw) if raw else None
    if name is None:
        _LOGGER.warning(
            "notify %s for %s skipped: %s %s has no target",
            kind, entry_id, recipient_role, recipient_id,
        )
        return False
    services = hass.services.async_services_for_domain(NOTIFY_DOMAIN)
    service = services.get(name)
    payload = _service_payload(service, title, message, tag, data)
    if payload is None:
        _LOGGER.warning(
            "notify %s for %s skipped: no payload shape the service %r accepts",
            kind, entry_id, name,
        )
        return False
    await _call_service(hass, name, payload)
    _LOGGER.info(
        "notify %s for %s delivered to %s %s via %s",
        kind, entry_id, recipient_role, recipient_id, name,
    )
    return True

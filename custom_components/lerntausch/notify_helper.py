"""
The delivery of the notifications (AP17, AP35, matrix and parents AP56).

The notes themselves are built in :mod:`custom_components.lerntausch.notify_notes`;
this module delivers them, and it is the layer that decides **whether a note goes
out at all** -- the matrix and the Ruhefenster of **Q15** are read here, never in
the note builder and never in the workflow:

* the **child-facing** kinds go through the notify service the child's own
  config subentry names (``notify_service``); without a target no note.
* the **parent-facing** kinds go through the notify target of the entry's
  parent subentries (AP55); the texts stay generic, because a notify service
  of the house may be shared (AP35/F7).

A note reaches **only** the targets the entry's own subentries name. There is no
shared service, no broadcast and no persistent-notification fallback: a service
that no subentry configures is never called, and an account that no subentry
configures is never notified. **Lieber gar keine Nachricht als eine an alle.**

The payload is fitted to the service that is about to be called
(:func:`_service_payload`), and the tag travels as
``data[ATTR_NOTIFICATION_ID]`` so one kind and child stays one note. Both
payload halves are a whitelist -- no answer, no task id.

Since **AP101** every parent of an entry may confirm, and each confirms in
their own name. :func:`push_approval_notifications` tells every parent about a
new pending answer; there is no approver to name and no cascade to walk.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio

from .const import NOTIFY_DOMAIN
from .coordinator_config import options_from_entry
from .logic import CHILD_ROLE, PARENT_ROLE, notify_allowed
from .logic.approvals import pending_approvals
from .notify_notes import (
    CHILD_FACING_KINDS,
    TAG_SEPARATOR,
    NotificationNote,
    child_facing_notes,
    notification_tag,
    parent_facing_notes,
)
from .notify_targets import (
    notify_targets,
    parent_targets_of_entry,
    usable_notify_service,
)
from .texts import async_load_texts, texts_for

if TYPE_CHECKING:
    from collections.abc import Sequence

    from homeassistant import HomeAssistant
    from homeassistant.core import Service

    from .logic import State

__all__ = [
    "CHILD_FACING_KINDS",
    "TAG_SEPARATOR",
    "NotificationNote",
    "child_facing_notes",
    "notification_tag",
    "parent_facing_notes",
    "push_approval_notifications",
    "push_child_notifications",
    "push_parent_notifications",
]

# The three keys of a notify service call, the names core's own notify service
# schema uses (``components/notify/const.py``:22-38 and ``NOTIFY_SERVICE_SCHEMA``
# at ``components/notify/const.py``:73).
NOTIFY_MESSAGE_KEY = "message"
NOTIFY_TITLE_KEY = "title"
NOTIFY_DATA_KEY = "data"


async def call_notify_service(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, Any],
) -> bool:
    """
    Call one notify service -- but **never** a shared one.

    The shared services of the notify domain (``persistent_notification``) are
    read by **every** account of the Home Assistant: der Nachbar, der Gast,
    jeder Account, der mit LernTausch nichts zu tun hat. Eine Notiz dort ist
    keine Notiz für eine Person.

    The check happens here, at the last line before the call, so that no path
    can forget it: *lieber gar keine Nachricht als eine an alle*. The name is
    normalised before it is compared, so ``notify.persistent_notification`` and
    ``persistent_notification`` are the same service.
    """
    if usable_notify_service(name) is None:
        return False
    await hass.services.async_call(NOTIFY_DOMAIN, name, payload, blocking=True)
    return True


def _service_payload(
    service: Service,
    note: NotificationNote,
) -> dict[str, Any] | None:
    """
    Return the payload one notify service takes, ``None`` when it takes none.

    Core validates every service call against the schema the service was
    registered with (:meth:`ServiceRegistry.async_call`,
    ``core.py``:2994 -- ``handler.schema(service_data)``), and the notify domain
    is not uniform: ``notify.persistent_notification`` uses
    :data:`NOTIFY_SERVICE_SCHEMA`, which allows a free-form ``data`` mapping,
    while ``notify.send_message`` is registered as an **entity** service
    (``components/notify/services.py``:36) whose schema is ``extra=PREVENT_EXTRA``
    and wrapped in :class:`probatio.AtLeastOne` over ``entity_id``/``device_id``/
    ... -- a LernTausch entry has no notify entity to name, so that service cannot
    show this note at all. The full payload is tried first, then the message and
    title alone, and the value the service's own schema returns is what gets sent
    -- so a service that is picky about shapes never sees ours.

    The tag travels as ``data[ATTR_NOTIFICATION_ID]``: re-using an id is an
    ``UPDATED``, not an ``ADDED``, which keeps one note per kind and child
    instead of one per push.
    """
    data = {
        "notification_id": note["tag"],
        "tag": note["tag"],
        "kind": note["kind"],
        **note["data"],
    }
    full = {
        NOTIFY_MESSAGE_KEY: note["message"],
        NOTIFY_TITLE_KEY: note["title"],
        NOTIFY_DATA_KEY: data,
    }
    minimal = {NOTIFY_MESSAGE_KEY: note["message"], NOTIFY_TITLE_KEY: note["title"]}
    schema = service.schema
    for candidate in (full, minimal):
        if schema is None:
            return dict(candidate)
        try:
            validated = schema(candidate)
        except (probatio.MultipleInvalid, probatio.Invalid):
            continue
        return validated if isinstance(validated, dict) else dict(candidate)
    return None


async def push_child_notifications(
    hass: HomeAssistant,
    entry_id: str,
    state: State,
    now: str,
) -> tuple[str, ...]:
    """
    Send every child-facing note to the notify target **of that child**.

    The notify services of a Home Assistant are shared by every device of the
    house: the tablet of the children is one of them, and it would read the
    note of the sibling (AP35/F8). A note therefore goes to the one service the
    child's own config subentry names (``notify_service``,
    :mod:`custom_components.lerntausch.notify_targets`) -- and to **no** service
    at all when the child has no target. The shared services of the notify
    domain are not a fallback: that is the leak the finding is about.

    **Q15**'s matrix and the child's Ruhefenster are consulted per note before a
    service is called (:func:`custom_components.lerntausch.logic.options.notify_allowed`
    reads both from ``entry.options``), so a switched-off event or a quiet window
    suppresses the **note** -- the state the workflow holds stays as it is.

    The target is called with a *validated* payload, because core validates
    against whatever schema the service was registered with -- and the notify
    domain is not uniform
    (``components/notify/services.py``:45 registers ``notify.persistent_notification``
    with :data:`NOTIFY_SERVICE_SCHEMA`, while ``notify.send_message`` is an
    *entity* service whose schema forbids ``data`` and demands an ``entity_id``).
    A payload a service rejects is a service that cannot show this note, so it
    is skipped; a service that takes it is called with what its own schema
    returned. ``blocking=True`` is what lets a caller see a delivered
    notification when the call returns, and no ``return_response``: core allows
    a response only for a service declaring :class:`SupportsResponse`, which the
    notify services do not.
    """
    services = hass.services.async_services_for_domain(NOTIFY_DOMAIN)
    if not services:
        return ()
    await async_load_texts(hass)
    entry = hass.config_entries.async_get_entry(entry_id)
    options = options_from_entry(entry)
    targets = notify_targets(entry)
    pushed: list[str] = []
    for note in child_facing_notes(state, entry_id, now, texts_for(hass)):
        if not notify_allowed(options, note["kind"], CHILD_ROLE, now):
            continue
        name = usable_notify_service(targets.get(note["child_id"] or ""))
        if name is None:
            continue
        service = services.get(name)
        if service is None:
            continue
        payload = _service_payload(service, note)
        if payload is None:
            continue
        if await call_notify_service(hass, name, payload):
            pushed.append(note["tag"])
    return (*pushed, *await push_parent_notifications(hass, entry_id, state, now))


async def push_parent_notifications(
    hass: HomeAssistant,
    entry_id: str,
    state: State,
    now: str,
    repair_issues: tuple[str, ...] = (),
    *,
    kinds: Sequence[str] | None = None,
) -> tuple[str, ...]:
    """
    Send the entry-wide parent notes to the notify target **of every parent**.

    **Q15**'s second recipient half: a parent is told about the events that have
    a parent-side meaning (``answered``, ``approval``, ``expired``, ``lockout``)
    through the target the parent's own config subentry names -- the mapping
    AP55 put on the coordinator (:attr:`LernTauschCoordinator.parent_targets`),
    which already leaves out a parent without a target, which is **§13.4**'s
    "without a target no note". There is no separate switch for a parent:
    no notify target, no notification. One entry with several parents puts one
    note per target, never on a shared service. The name is read the same
    tolerant way as a child's (:func:`notify_service_name`), so
    ``notify.parent_home`` and ``parent_home`` name one service. A target that
    names a **shared** service -- the store every account of the Home
    Assistant reads -- is refused here as well
    (:func:`usable_notify_service`): no note goes there, not even when a
    subentry carries the name with its prefix.

    The texts stay **generic** (AP35/F7): a parent's notify target is a notify
    service of the house, so the outcome, the attempts and the child's name stay
    on the rights-filtered WebSocket view. What the matrix and the parent's
    Ruhefenster decide is only whether the note goes out. **There is no
    fallback**: an entry whose parents have no target gets no note at all --
    better no message than one to the whole household.

    ``kinds`` narrows the delivery to the named kinds -- the answer that waits
    for a confirmation pushes the ``approval`` note alone (AP101), so a parent
    is not pinged for a note that was already there.
    """
    targets = {
        name
        for name in (usable_notify_service(target)
                     for target in parent_targets_of_entry(hass, entry_id).values())
        if name is not None
    }
    if not targets:
        return ()
    await async_load_texts(hass)
    services = hass.services.async_services_for_domain(NOTIFY_DOMAIN)
    options = options_from_entry(hass.config_entries.async_get_entry(entry_id))
    pushed: list[str] = []
    for note in parent_facing_notes(state, entry_id, now, repair_issues, texts_for(hass)):
        if kinds is not None and note["kind"] not in kinds:
            continue
        if not notify_allowed(options, note["kind"], PARENT_ROLE, now):
            continue
        delivered = False
        for name in sorted(targets):
            service = services.get(name)
            if service is None:
                continue
            payload = _service_payload(service, note)
            if payload is None:
                continue
            if await call_notify_service(hass, name, payload):
                delivered = True
        if delivered:
            pushed.append(note["tag"])
    return tuple(pushed)


async def push_approval_notifications(
    hass: HomeAssistant,
    entry_id: str,
    before: State,
    after: State,
    now: str,
) -> tuple[str, ...]:
    """
    Tell **every** parent that a new answer waits for a confirmation (AP101).

    The parents of the entry are the ones who may confirm, and every one of
    them gets the request -- there is no approver to name and no cascade to
    walk. The note goes out only when the transition really brought a **new**
    request, so a parent is not pinged for an answer that is already waiting.
    """
    waiting = {result.challenge_id for result in pending_approvals(after)}
    known = {result.challenge_id for result in pending_approvals(before)}
    if not waiting - known:
        return ()
    return await push_parent_notifications(hass, entry_id, after, now, kinds=("approval",))

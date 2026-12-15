"""
The delivery of the notifications (AP17, AP35, matrix and parents AP56).

The notes themselves are built in :mod:`custom_components.lerntausch.notify_notes`;
this module delivers them, and it is the layer that decides **whether a note goes
out at all** -- the matrix and the Ruhefenster of **Q15** are read here, never in
the note builder and never in the workflow:

* the **child-facing** kinds (``offer``, ``pending``) go through the notify
  service the **child's own** config subentry names (``notify_service``,
  :mod:`custom_components.lerntausch.notify_targets`). The services of the notify
  domain are shared by every device of the house -- the tablet of the children
  included -- so a note that went to *every* ``notify.*`` service would put the
  sibling's note on it (AP35/F8). A child without a target gets no note at all:
  the shared services are not a fallback (**§13.4**'s "without a target no note").
* the **parent-facing** kinds (``answered``, ``approval``, ``expired``, ``lockout``,
  AP56) go through the notify target of the entry's **parent** subentries
  (:attr:`custom_components.lerntausch.coordinator.LernTauschCoordinator.parent_targets`,
  AP55) -- **Q15**'s " Eltern (eigenes Ziel, ...)". Their texts are generic like
  the approver pointer, because a parent target is a notify service of the house
  just as much as the child's one is, and the details of a child stay on the
  rights-filtered WebSocket view (AP35/F7).
* the **approver-facing** note is **Q15**'s fallback for a parent that has no
  target of their own: a
  :func:`homeassistant.components.persistent_notification.async_create` call,
  which core shows in the sidebar of every account without any external
  integration -- and both :func:`async_create` and :func:`async_dismiss` are a
  ``@callback``, not a coroutine (``components/persistent_notification/helpers.py``:66
  and :96). It carries a **generic** text only, which is what AP35/F7 pinned and
  what AP56 keeps: switching the ``approval`` event off or being inside the
  parent's Ruhefenster suppresses this note, and nothing else about it changes.

The payload is fitted to the service that is about to be called
(:func:`_service_payload`), because core validates every service call against
that service's own schema and the notify domain is not uniform: the entity-service
half of it (``notify.send_message``, ``components/notify/services.py``:36) rejects a
``data`` mapping and needs an entity to address, which no LernTausch entry has.
The tag travels as ``data[ATTR_NOTIFICATION_ID]``, the one key core's
``notify.persistent_notification`` handler reads back
(``components/notify/services.py``:42) and re-uses as the ``notification_id``, so
one kind and child stays one note in the child's browser instead of one per push.
Both payload halves are the whitelist of
:func:`custom_components.lerntausch.status_views.entity_status_view` plus the
few scalars added here -- no ``challenge_id``, no ``task_id``, no answer and no
``given_answer``, because a notification reaches a child's notify target and an
entity attribute a whole browser session (``docs/entities_notifications.md`` §5:
an AP02 ``task_id`` is a slug of its operands, so it *is* the answer).

The tag namespace is the handle that makes a notification *replaceable* instead of
ever growing: :func:`notification_tag` builds ``lerntausch_<entry_id>_<kind>[_<child_id>]``
(one tag per kind and child), which is also the ``notification_id`` core keys its
``dict[str, Notification]`` by -- re-creating an id is an ``UPDATED``, not an
``ADDED``. The parent-facing tags have no child part: they name an event of the
rotation, not a person.

The asymmetry this module cannot escape: the approver half runs on the coordinator's
push seam (:meth:`LernTauschNotifier.sync` has the ``@callback`` shape of a state
listener, so it sees *every* transition), while the notify-service halves need a
coroutine and are therefore pushed from the async places that have one --
:func:`push_child_notifications` is awaited by ``async_setup_entry``, the offer
button's ``async_press`` and the grade knob's ``async_set_native_value``, and
since AP56 it also carries the parent half (:func:`push_parent_notifications`)
because that seam is the only one that may await.
A transition elsewhere (an answer over the WebSocket) refreshes the sensors and
the approver note but not the notify-service ones -- a documented caveat.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components.persistent_notification import (
    ATTR_NOTIFICATION_ID,
    async_create,
    async_dismiss,
)

from .const import NOTIFY_DOMAIN, NOTIFY_TAG_PREFIX
from .coordinator_config import options_from_entry
from .logic import CHILD_ROLE, PARENT_ROLE, notify_allowed
from .notify_notes import (
    CHILD_FACING_KINDS,
    TAG_SEPARATOR,
    NotificationNote,
    approver_note,
    child_facing_notes,
    notification_tag,
    parent_facing_notes,
)
from .notify_targets import (
    notify_service_name,
    notify_targets,
    parent_targets_of_entry,
)
from .texts import async_load_texts, texts_for

if TYPE_CHECKING:
    from homeassistant import HomeAssistant
    from homeassistant.core import Service

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = [
    "CHILD_FACING_KINDS",
    "PN_DOMAIN",
    "TAG_SEPARATOR",
    "NotificationNote",
    "approver_note",
    "child_facing_notes",
    "dismiss_entry_notifications",
    "notification_tag",
    "parent_facing_notes",
    "push_child_notifications",
    "push_parent_notifications",
]

# Core's own domain of the persistent-notification component, which is also the key
# its notification store hangs on under ``hass.data``
# (``components/persistent_notification/const.py``:12).
PN_DOMAIN = "persistent_notification"

# The three keys of a notify service call, the names core's own notify service
# schema uses (``components/notify/const.py``:22-38 and ``NOTIFY_SERVICE_SCHEMA``
# at ``components/notify/const.py``:73).
NOTIFY_MESSAGE_KEY = "message"
NOTIFY_TITLE_KEY = "title"
NOTIFY_DATA_KEY = "data"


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

    The tag travels as ``data[ATTR_NOTIFICATION_ID]``, the one key core's
    ``notify.persistent_notification`` handler reads back
    (``components/notify/services.py``:42) and hands to
    :func:`persistent_notification.async_create` as the ``notification_id``:
    re-using an id is an ``UPDATED``, not an ``ADDED``, which is what keeps the
    sidebar at one note per kind and child instead of one per push.
    """
    data = {
        ATTR_NOTIFICATION_ID: note["tag"],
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

    Since AP56 the same seam carries the parent half as well -- it is the only
    place that may await -- so the tags this returns are the child-facing ones
    plus the parent-facing ones, and the function keeps the name the entity
    surface has always awaited.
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
        name = targets.get(note["child_id"] or "")
        if name is None:
            continue
        service = services.get(name)
        if service is None:
            continue
        payload = _service_payload(service, note)
        if payload is None:
            continue
        await hass.services.async_call(
            NOTIFY_DOMAIN,
            name,
            payload,
            blocking=True,
        )
        pushed.append(note["tag"])
    return (*pushed, *await push_parent_notifications(hass, entry_id, state, now))


async def push_parent_notifications(
    hass: HomeAssistant,
    entry_id: str,
    state: State,
    now: str,
    repair_issues: tuple[str, ...] = (),
) -> tuple[str, ...]:
    """
    Send the entry-wide parent notes to the notify target **of every parent**.

    **Q15**'s second recipient half: a parent is told about the events that have
    a parent-side meaning (``answered``, ``approval``, ``expired``, ``lockout``)
    through the target the parent's own config subentry names -- the mapping
    AP55 put on the coordinator (:attr:`LernTauschCoordinator.parent_targets`),
    which already leaves out a parent without a target and a parent whose
    ``notify_enabled`` switch is off. **§13.4**'s "without a target no note" is
    therefore decided there, and one entry with several parents puts one note per
    target, never on a shared service. The name is read the same tolerant way as
    a child's (:func:`notify_service_name`), so ``notify.parent_home`` and
    ``parent_home`` name one service.

    The texts stay **generic** (AP35/F7): a notify service of the house may be a
    shared device, so which child, which outcome and how many attempts stay on
    the rights-filtered WebSocket view. What the matrix and the parent's
    Ruhefenster decide is only whether the note goes out; the approver pointer on
    the sidebar stays **Q15**'s fallback for a parent without a target and is
    written by :meth:`LernTauschNotifier.sync`, which also sees the entry's
    repair notes -- a caller of this half that has none leaves the default, and
    the parent then is not told about a repair it cannot act on anyway.
    """
    targets = {
        name
        for name in (notify_service_name(target)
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
            await hass.services.async_call(
                NOTIFY_DOMAIN,
                name,
                payload,
                blocking=True,
            )
            delivered = True
        if delivered:
            pushed.append(note["tag"])
    return tuple(pushed)


class LernTauschNotifier:
    """One entry's approver-facing notification, kept in step with the state."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        coordinator: LernTauschCoordinator,
    ) -> None:
        """Bind the notifier to an entry and to the coordinator it observes."""
        self.hass = hass
        self._entry_id = entry_id
        self._coordinator = coordinator
        self._created: frozenset[str] = frozenset()

    @property
    def created(self) -> frozenset[str]:
        """Return the tags this notifier put on the sidebar last."""
        return self._created

    def sync(self) -> None:
        """
        Push the note the current state implies and dismiss the one it no longer does.

        This is the coordinator's push listener (the AP17 seam in
        :meth:`LernTauschCoordinator.add_state_listener`), so it has the shape of
        core's ``AsyncUpdateCoordinator`` listeners -- a ``@callback`` that takes no
        argument and must not await: :func:`async_create` and :func:`async_dismiss`
        are callbacks themselves. The listener runs after the assignment, so
        :attr:`custom_components.lerntausch.coordinator.LernTauschCoordinator.state`
        already is the state the note is about, and the entry's repair notes were
        written before it (``async_new``/``async_update``). Re-creating the tag is
        core's ``UPDATED`` rather than an ``ADDED``, which is what keeps the
        sidebar at one notification.

        Since AP56 the note is **Q15**'s parent fallback and is therefore gated
        like a parent note: the ``approval`` switch of the matrix and the parent's
        Ruhefenster decide whether it is placed. The gate reads the entry's
        options off the coordinator, so a reload re-reads them -- and the text of
        the note itself stays exactly as AP35/F7 pinned it: a constant pointer
        that names no child, no outcome, no attempt count and no time.
        """
        note = approver_note(
            self._coordinator.state,
            self._entry_id,
            self._coordinator.clock(),
            self._coordinator.repair_issues,
            texts_for(self.hass),
        )
        if note is not None and not notify_allowed(
            self._coordinator.options,
            "approval",
            PARENT_ROLE,
            self._coordinator.clock(),
        ):
            note = None
        implied = frozenset({note["tag"]} if note is not None else ())
        for stale in self._created - implied:
            async_dismiss(self.hass, stale)
        if note is not None:
            async_create(self.hass, note["message"], note["title"], note["tag"])
        self._created = implied


def dismiss_entry_notifications(hass: HomeAssistant, entry_id: str) -> tuple[str, ...]:
    """
    Drop every notification this entry created, so unloading leaves none behind.

    The store is core's ``hass.data[PN_DOMAIN]``, a ``dict[str, Notification]`` keyed
    by the ``notification_id``, which :func:`notification_tag` made. The entry id is
    inside every tag, so unloading one entry cannot drop another entry's
    notifications, and the notification surface needs no book-keeping object to
    survive into :func:`custom_components.lerntausch.__init__.async_unload_entry`.
    """
    notifications = hass.data.get(PN_DOMAIN, {})
    prefix = f"{NOTIFY_TAG_PREFIX}{TAG_SEPARATOR}{entry_id}{TAG_SEPARATOR}"
    dismissed = tuple(
        notification_id for notification_id in notifications if notification_id.startswith(prefix)
    )
    for notification_id in dismissed:
        async_dismiss(hass, notification_id)
    return dismissed

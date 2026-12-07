"""
Actionable notifications per child (AP17).

Two delivery shapes, both modelled on ChoreOps (``docs/choreops_api.md`` §2):

* **child-facing** kinds (``offer``, ``pending``) go through whichever ``notify.*``
  services exist -- core's ``notify`` integration registers one legacy service per
  target (:data:`custom_components.lerntausch.const.NOTIFY_DOMAIN` is the domain
  those live in, ``components/notify/const.py``:73), and a call carries a
  ``message``, an optional ``title`` and a ``data`` mapping
  (``NOTIFY_SERVICE_SCHEMA``, ``components/notify/const.py``:73). The payload is
  fitted to the service that is about to be called (:func:`_service_payload`),
  because core validates every call against that service's own schema and the
  notify domain is not uniform: the entity-service half of it
  (``notify.send_message``, ``components/notify/services.py``:36) rejects a ``data``
  mapping and needs an entity to address, which no LernTausch entry has. The tag
  travels as ``data[ATTR_NOTIFICATION_ID]``, the one key core's
  ``notify.persistent_notification`` handler reads back
  (``components/notify/services.py``:42) and re-uses as the ``notification_id``, so
  one kind and child stays one note in the child's browser instead of one per push.
  A child's browser needs no Home Assistant login for those, so they never name a
  task or an answer.
* **approver-facing** kinds (``lockout``, ``result``, ``repair``) are
  :func:`homeassistant.components.persistent_notification.async_create` calls, which
  core shows in the sidebar without any external integration -- and both
  :func:`async_create` and :func:`async_dismiss` are a ``@callback``, not a coroutine
  (``components/persistent_notification/helpers.py``:66 and :96).

The tag namespace is the handle that makes a notification *replaceable* instead of
ever growing: :func:`notification_tag` builds ``lerntausch_<entry_id>_<kind>[_<child_id>]``,
one tag per kind and child, which is also the ``notification_id`` core keys its
``dict[str, Notification]`` by (re-creating an id is an ``UPDATED``, not an ``ADDED``).

Both payload halves are the whitelist of
:func:`custom_components.lerntausch.ws_payload_filter.entity_status_view` plus the
few scalars added here -- no ``challenge_id``, no ``task_id``, no answer and no
``given_answer``, because a notification reaches a child's notify target and an
entity attribute a whole browser session (``docs/entities_notifications.md`` §5: an
AP02 ``task_id`` is a slug of its operands, so it *is* the answer).

The asymmetry this module cannot escape: the approver half runs on the coordinator's
push seam (:meth:`LernTauschNotifier.sync` has the ``@callback`` shape of a state
listener, so it sees *every* transition), while the child half needs a coroutine and
is therefore pushed from the async places that have one -- :func:`push_child_notifications`
is awaited by ``async_setup_entry``, the offer button's ``async_press`` and the grade
knob's ``async_set_native_value``. A transition that happens elsewhere (an answer
submitted over the WebSocket) refreshes the sensors and the approver notifications
but not the child-facing ones. That is a documented caveat, not a hidden one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypedDict

import probatio
from homeassistant.components.persistent_notification import (
    ATTR_NOTIFICATION_ID,
    async_create,
    async_dismiss,
)

from .const import (
    NOTIFICATION_KINDS,
    NOTIFICATION_KINDS_APPROVER,
    NOTIFY_DOMAIN,
    NOTIFY_TAG_PREFIX,
)
from .logic.workflow_phases import child_locked
from .ws_payload_filter import entity_status_view

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant
    from homeassistant.core import Service

    from .coordinator import LernTauschCoordinator
    from .logic import Child, State, TaskResult

__all__ = [
    "CHILD_FACING_KINDS",
    "PN_DOMAIN",
    "TAG_SEPARATOR",
    "NotificationNote",
    "LernTauschNotifier",
    "approver_notes",
    "child_facing_notes",
    "dismiss_entry_notifications",
    "notification_tag",
    "push_child_notifications",
]

TAG_SEPARATOR = "_"
# Core's own domain of the persistent-notification component, which is also the key
# its notification store hangs on under ``hass.data``
# (``components/persistent_notification/const.py``:12).
PN_DOMAIN = "persistent_notification"

# The two halves of :data:`custom_components.lerntausch.const.NOTIFICATION_KINDS`:
# the approver-facing ones are listed there, the rest are child-facing, and a note
# may only carry a kind of the group that renders it.
CHILD_FACING_KINDS: frozenset[str] = frozenset(NOTIFICATION_KINDS) - NOTIFICATION_KINDS_APPROVER

class NotificationNote(TypedDict):
    kind: str
    tag: str
    title: str
    message: str
    data: dict[str, object]


def notification_tag(
    entry_id: str,
    kind: str,
    child_id: str | None = None,
) -> str:
    """
    Return the tag of one notification: prefix, entry, kind and optional child.

    ChoreOps prefixes its tags so that a notification of one kind replaces the one
    of the same kind instead of accumulating (``docs/choreops_api.md`` §2, risk F);
    the entry id is in there too, because two LernTausch entries may run the same
    child id. ``repair`` has no child and therefore gets no child part.
    """
    parts = [NOTIFY_TAG_PREFIX, entry_id, kind]
    if child_id is not None:
        parts.append(child_id)
    return TAG_SEPARATOR.join(parts)


def _note(
    entry_id: str,
    kind: str,
    child_id: str | None,
    title: str,
    message: str,
    data: Mapping[str, object],
    *,
    approver: bool,
) -> NotificationNote:
    """Return one notification record: its tag, title, message and safe data."""
    allowed = NOTIFICATION_KINDS_APPROVER if approver else CHILD_FACING_KINDS
    if kind not in allowed:
        group = "approver-facing" if approver else "child-facing"
        msg = f"notify_helper: kind {kind!r} is not {group}"
        raise ValueError(msg)
    return {
        "kind": kind,
        "tag": notification_tag(entry_id, kind, child_id),
        "title": title,
        "message": message,
        "data": dict(data),
    }


def child_facing_notes(
    state: State,
    entry_id: str,
    now: str,
) -> tuple[NotificationNote, ...]:
    """
    Return one child-facing note per child that can act now.

    A locked child gets none -- the offer would be refused by the workflow, and what
    a child cannot do, the approver is told (``lockout``). Otherwise there is exactly
    one thing a child can act on: an open challenge still inside its due window is
    ``pending`` and says when that window closes, while no open challenge -- or one
    already past its window, which the workflow auto-misses -- is an ``offer``, the
    notification form of "press the button".
    """
    notes: list[NotificationNote] = []
    for child in state.children:
        view = entity_status_view(state, child, now)
        if view["locked"]:
            continue
        issued = view["challenge_issued_at"] is not None
        if issued and view["expired"] is False:
            kind = "pending"
            title = f"{child.name}: challenge still open"
            message = (
                f"{child.name} has a challenge still open, due before "
                f"{view['challenge_due_at']} ({view['attempts_used']} of "
                f"{view['max_attempts']} attempts used)."
            )
        elif not issued or view["expired"] is True:
            kind = "offer"
            title = f"{child.name}: no challenge open"
            message = f"{child.name} has no open challenge; press the offer button."
        else:
            continue
        notes.append(
            _note(entry_id, kind, child.child_id, title, message, {"status": view}, approver=False)
        )
    return tuple(notes)


def approver_notes(
    state: State,
    entry_id: str,
    now: str,
    repair_issues: tuple[str, ...],
) -> tuple[NotificationNote, ...]:
    """
    Return the approver-facing notes the state implies: lockouts, results, repairs.

    One note per kind and child, keyed by its tag, so a sidebar never grows: a
    child's ``result`` note always shows that child's *latest* recorded outcome, and
    a ``lockout`` names when it expires so the reset action has a target. The
    ``result`` note carries only ``correct``, ``attempts`` and ``resolved_at`` --
    never ``task_id``, ``challenge_id`` or ``given_answer``.
    """
    notes: list[NotificationNote] = []
    for child in state.children:
        if not child_locked(child, now):
            continue
        notes.append(
            _note(
                entry_id,
                "lockout",
                child.child_id,
                f"{child.name} is locked out",
                (
                    f"{child.name} is locked out until {child.locked_until}; "
                    "run the reset-lockout action."
                ),
                {
                    "locked_until": child.locked_until,
                    "status": entity_status_view(state, child, now),
                },
                approver=True,
            )
        )
    for child in state.children:
        latest = _latest_result(state, child)
        if latest is None:
            continue
        notes.append(
            _note(
                entry_id,
                "result",
                child.child_id,
                f"{child.name}: latest challenge graded",
                (
                    f"{child.name} answered the last challenge "
                    f"{'correctly' if latest.correct else 'incorrectly'} "
                    f"after {latest.attempts} attempt(s) at {latest.resolved_at}."
                ),
                {
                    "correct": latest.correct,
                    "attempts": latest.attempts,
                    "resolved_at": latest.resolved_at,
                },
                approver=True,
            )
        )
    if repair_issues:
        notes.append(
            _note(
                entry_id,
                "repair",
                None,
                "LernTausch repaired the state",
                "LernTausch dropped or repaired: " + "; ".join(repair_issues),
                {"issues": list(repair_issues)},
                approver=True,
            )
        )
    return tuple(notes)


def _latest_result(state: State, child: Child) -> TaskResult | None:
    """Return the newest recorded outcome of ``child``, since results are appended."""
    return next(
        (result for result in reversed(state.results) if result.child_id == child.child_id),
        None,
    )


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
    child's sidebar at one note per kind and child instead of one per push.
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
    Send the child-facing notes through the ``notify.*`` services that take them.

    The targets are discovered instead of assumed -- ``notify.<name>`` exists only
    if some notify integration defined one -- through core's
    :meth:`ServiceRegistry.async_services_for_domain`, which is a ``@callback``
    returning a copy of that domain's services. A *validated* payload is handed to
    :meth:`ServiceRegistry.async_call`, because core validates against whatever
    schema the service was registered with -- and the two services a stock Home
    Assistant has do not take the same one
    (``components/notify/services.py``:45 registers ``notify.persistent_notification``
    with :data:`NOTIFY_SERVICE_SCHEMA`, while ``notify.send_message`` is an
    *entity* service whose schema forbids ``data`` and demands an ``entity_id``).
    A payload a service rejects is a service that cannot show this note, so it is
    skipped; a service that takes it is called with what its own schema returned.
    ``blocking=True`` is what lets a caller see a delivered notification when the
    call returns, and no ``return_response``: core allows a response only for a
    service declaring :class:`SupportsResponse`, which the notify services do not.
    """
    services = hass.services.async_services_for_domain(NOTIFY_DOMAIN)
    if not services:
        return ()
    pushed: list[str] = []
    for note in child_facing_notes(state, entry_id, now):
        delivered = False
        for name in sorted(services):
            payload = _service_payload(services[name], note)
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
    """One entry's approver-facing notifications, kept in step with the state."""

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
        Push the notes the current state implies and dismiss the ones it no longer does.

        This is the coordinator's push listener (the AP17 seam in
        :meth:`LernTauschCoordinator.add_state_listener`), so it has the shape of
        core's ``AsyncUpdateCoordinator`` listeners -- a ``@callback`` that takes no
        argument and must not await: :func:`async_create` and :func:`async_dismiss`
        are callbacks themselves. The listener runs after the assignment, so
        :attr:`custom_components.lerntausch.coordinator.LernTauschCoordinator.state`
        already is the state the notes are about, and the entry's repair notes were
        written before it (``async_new``/``async_update``). Re-creating a tag is core's
        ``UPDATED`` rather than an ``ADDED``, which is what makes the sidebar one
        notification per kind and child.
        """
        implied = approver_notes(
            self._coordinator.state,
            self._entry_id,
            self._coordinator.clock(),
            self._coordinator.repair_issues,
        )
        tags = frozenset(note["tag"] for note in implied)
        for stale in self._created - tags:
            async_dismiss(self.hass, stale)
        for note in implied:
            async_create(self.hass, note["message"], note["title"], note["tag"])
        self._created = tags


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

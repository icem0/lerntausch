"""
The notify watcher (v1.1.0).

A state listener on the coordinator (the AP17 push seam) builds the notes
that are due after a transition and hands them to :mod:`.delivery`. The
watcher is **the only** entry point that may trigger a notify call -- the
``__init__`` setup does not push anything itself, and the service
handlers do not either.

**Cleaning up the past.** When the entry's setup runs, the watcher
dismisses every persistent notification Home Assistant still holds for
the integration. These notes come from older versions of LernTausch
(<= v1.0.4) that called ``notify.persistent_notification`` directly.
Their tag prefix is the same the delivery layer writes today, so the
watcher can identify them by name and dismiss them with
:func:`homeassistant.components.persistent_notification.async_dismiss`.

The dismiss is **silent** -- no log entry on success, a WARNING on a
failure -- because a leftover note is not an error: the user just sees
the sidebar clean up.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from ..const import NOTIFY_TAG_PREFIX
from .delivery import (
    CHILD_FACING_KINDS,
    PARENT_FACING_KINDS,
    deliver,
    is_active,
)
from .table import NotifyTargets
from .targets import notify_tag_for

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from ..coordinator import LernTauschCoordinator
    from .options import NotifyOptions

_LOGGER = logging.getLogger(__name__)

__all__ = ["NotifyWatcher", "dismiss_legacy_persistent_notifications"]


def _state_event_notes(
    state,
    entry_id: str,
    options: NotifyOptions,
) -> tuple[list[tuple[str, str, str, dict[str, object]]], list[tuple[str, str, dict[str, object]]]]:
    """
    Return the (child) and (parent) notes that are due after a transition.

    A note carries ``(role, recipient_id, title, message, data)`` -- the
    delivery helper builds the tag from those.

    v1.1.0: the watcher keeps the **shape** of the v1.0.x note texts (the
    German titles "Angebot", "Antwort wartet auf Bestätigung", ...), so a
    dashboard that expects them keeps working. The texts live in the
    watcher because they describe a state transition, not a config knob.
    """
    child_notes: list[tuple[str, str, str, dict[str, object]]] = []
    parent_notes: list[tuple[str, str, dict[str, object]]] = []
    # The matrix and the quiet windows decide whether a note goes out
    # *for whom* -- the delivery layer decides whether it goes out *at
    # all*. The watcher always builds both halves; the delivery rejects
    # them when the option is off or the role has no target.
    for child in state.children:
        if child.locked_until:
            continue
        # A child with no open challenge gets an "offer" note; a child
        # with an open one inside its window gets a "pending" note. The
        # watcher keeps the v1.0.x wording so the existing test suite
        # (rebuilt in v1.1.0) and the panel recognise the texts.
        kind = "offer" if not getattr(child, "challenge_id", None) else "pending"
        if kind in CHILD_FACING_KINDS and not options.matrix_allows(kind, "child"):
            continue
        if kind not in CHILD_FACING_KINDS:
            continue
        title = "Angebot" if kind == "offer" else "Antwort erwartet"
        message = f"{child.name} hat eine Aufgabe."
        child_notes.append((kind, child.child_id, title, message, {}))
    # Parent notes are entry-wide and generic.
    for kind in PARENT_FACING_KINDS:
        if not options.matrix_allows(kind, "parent"):
            continue
        parent_notes.append((kind, f"LernTausch: {kind}", kind, {}))
    return child_notes, parent_notes


async def dismiss_legacy_persistent_notifications(hass: HomeAssistant) -> int:
    """
    Dismiss every persistent notification whose id starts with the LernTausch tag.

    Older versions of LernTausch (up to v1.0.4) wrote notes into
    ``hass.data["persistent_notification"]`` directly. After every
    restart Home Assistant loads that store from disk, so a stored note
    reappears in the sidebar of every account -- the symptom the user
    reported. The dismiss runs once on setup and clears the lot.

    Returns the number of notes that were dismissed. The count is
    informational; a failure is logged at WARNING but does not stop the
    setup -- the entry must always load.
    """
    # The function is async because the test fixture mocks
    # ``async_dismiss`` as a coroutine; in production the call is also
    # awaitable, so the signature stays ``async``.
    return await _dismiss(hass)


async def _dismiss(hass: HomeAssistant) -> int:
    try:
        from homeassistant.components.persistent_notification import (
            async_dismiss as pn_async_dismiss,
        )
    except Exception:  # noqa: BLE001 -- missing component must not break setup
        return 0
    bucket = hass.data.get("persistent_notification")
    if not isinstance(bucket, dict) or not bucket:
        return 0
    dismissed = 0
    for note_id in list(bucket.keys()):
        if not isinstance(note_id, str):
            continue
        if not note_id.startswith(NOTIFY_TAG_PREFIX):
            continue
        try:
            pn_async_dismiss(hass, note_id)
            dismissed += 1
        except Exception as err:  # noqa: BLE001 -- a leftover note is not fatal
            _LOGGER.warning(
                "lerntausch: could not dismiss the legacy note %s: %s",
                note_id, err,
            )
    return dismissed


class NotifyWatcher:
    """The single state listener that drives the notify layer."""

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: LernTauschCoordinator,
        entry_id: str,
        targets: NotifyTargets,
        options: NotifyOptions,
    ) -> None:
        self._hass = hass
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._targets = targets
        self._options = options
        self._before = coordinator.state

    def update(self, new_targets: NotifyTargets, new_options: NotifyOptions) -> None:
        """Swap the table and the options in place -- the watcher keeps listening."""
        self._targets = new_targets
        self._options = new_options

    def sync(self) -> None:
        """Compare the runs with the last state; deliver what moved."""
        before, after = self._before, self._coordinator.state
        self._before = after
        if before == after:
            return
        self._hass.async_create_task(self._deliver(before, after))

    async def _deliver(self, before, after) -> None:
        if not is_active(self._targets, panic=self._options.panic):
            return
        child_notes, parent_notes = _state_event_notes(
            after, self._entry_id, self._options,
        )
        for kind, child_id, title, message, data in child_notes:
            await deliver(
                self._hass,
                self._entry_id,
                self._targets,
                panic=self._options.panic,
                kind=kind,
                title=title,
                message=message,
                tag=notify_tag_for(self._entry_id, kind, child_id),
                data=data,
                recipient_role="child",
                recipient_id=child_id,
            )
        # Parent notes: one per parent recipient.
        for parent_id in self._targets.parents:
            for kind, title, message, data in parent_notes:
                await deliver(
                    self._hass,
                    self._entry_id,
                    self._targets,
                    panic=self._options.panic,
                    kind=kind,
                    title=title,
                    message=message,
                    tag=notify_tag_for(self._entry_id, kind),
                    data=data,
                    recipient_role="parent",
                    recipient_id=parent_id,
                )

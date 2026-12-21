"""
The cleanup of the notes older LernTausch versions left in the sidebar.

Versions up to v0.30 wrote their notes for the parents **directly** into the store
of ``persistent_notification`` -- with no notify target at all, because none was
needed then. Home Assistant keeps that store on disk and loads it at every
start, so those notes are shown to **every** account after every restart until
they are dismissed once. The later versions stopped writing them; nothing
removed what was already there.

:func:`dismiss_legacy_notifications` removes them when an entry is set up. It
touches a note only when its id starts with the tag prefix of LernTausch
(:data:`custom_components.lerntausch.const.NOTIFY_TAG_PREFIX`), the same handle
the old versions gave their notes -- a note of another integration is never
dismissed.

The function is a plain callback: core's ``async_dismiss`` is one too, and it
never keeps the entry from loading.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from ..const import NOTIFY_TAG_PREFIX

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = ["dismiss_legacy_notifications"]

_LOGGER = logging.getLogger(__name__)

#: The key of the store of ``persistent_notification`` under ``hass.data``
#: (``components/persistent_notification/const.py``), which core loads at start.
NOTIFICATION_STORE_KEY = "persistent_notification"

_LEGACY_PREFIX = f"{NOTIFY_TAG_PREFIX}_"


def dismiss_legacy_notifications(hass: HomeAssistant) -> int:
    """
    Remove the stored sidebar notes of older LernTausch versions; return the count.

    A store that is not there, a note whose id is no text and a failing dismiss
    are all harmless: the entry loads, and the failure is logged as a warning.
    """
    store = hass.data.get(NOTIFICATION_STORE_KEY)
    if not isinstance(store, dict):
        return 0
    ours = [
        notification_id
        for notification_id in list(store)
        if isinstance(notification_id, str) and notification_id.startswith(_LEGACY_PREFIX)
    ]
    if not ours:
        return 0
    try:
        from homeassistant.components.persistent_notification import async_dismiss
    except ImportError:  # noqa: BLE001 -- without the component there is nothing to clean
        _LOGGER.warning("lerntausch: persistent_notification is missing, old notes stay")
        return 0
    dismissed = 0
    for notification_id in ours:
        try:
            async_dismiss(hass, notification_id)
        except Exception as err:  # noqa: BLE001 -- a leftover note never stops the entry
            _LOGGER.warning(
                "lerntausch: the old note %s could not be removed: %s", notification_id, err
            )
            continue
        dismissed += 1
    if dismissed:
        _LOGGER.info(
            "lerntausch: removed %d old sidebar notification(s) of an earlier version",
            dismissed,
        )
    return dismissed

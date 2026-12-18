"""
The notify target of a child (AP35, finding F8).

A child-facing notification may only go to the target that belongs to **that**
child. The notify services of a Home Assistant are shared by every device of
the house -- the tablet of the children is one of them -- so a note that
carries the class, the school type or the attempts of a sibling must never
reach one. The target is therefore configured **per child**, and a child
without a target gets no note at all: the note of the *shared* services would
be the sibling's leak the finding is about.

The target is a key of the child **config subentry** (``notify_service``), the
per-child configuration surface of the entry (**Q3** of
``docs/WORKINGPLAN.md`` §6). Its value is the name of a service of the
``notify`` domain -- ``notify.mobile_app_ada_tablet`` or just
``mobile_app_ada_tablet``; the prefix is optional.

Since **AP56** the same module answers the second half of **Q15**'s recipients:
which **parent** a note goes to. A parent's target is configured the same way --
in the parent's own ``parent`` subentry -- and the entry's coordinator
already keeps the validated mapping, so :func:`parent_targets_of_entry` hands it
over. Note the asymmetry with :data:`SHARED_NOTIFY_SERVICES`: a *child* may never
point at ``persistent_notification``, because its store is read by every account
and the child's note names the child; for a **parent** that same store is
**Q15**'s documented fallback -- " Eltern (eigenes Ziel, sonst generische
persistent_notification)" -- and the note in it stays generic (AP35/F7).

The key is a **runtime** key of the subentry: the Home-Assistant-free logic
layer knows the person's data only (name, account, birth year, school type)
and refuses every other key (``logic/children.py``, ``CHILD_DATA_KEYS``). The
two seams that hand subentry data to the logic layer strip it first -- the
coordinator (:func:`custom_components.lerntausch.coordinator.configured_children`)
and the config flow -- which is what :func:`without_notify_service` is for.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import DOMAIN, NOTIFY_SERVICE_KEY, NOTIFY_TARGET_NONE
from .content_store import subentries_of
from .logic import CHILD_SUBENTRY_TYPE

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = [
    "NOTIFY_SERVICE_KEY",
    "SHARED_NOTIFY_SERVICES",
    "notify_service_name",
    "notify_target_error",
    "notify_targets",
    "parent_targets_of_entry",
    "without_notify_service",
]

#: The notify services whose store **every** account may read: core shows the
#: notes of ``persistent_notification`` in the sidebar of every account
#: (``persistent_notification/subscribe`` has no admin gate). A child's note
#: would be the sibling's leak there again -- the note names the child, the due
#: window and the attempts -- so it may not be the target of a child
#: (AP35/F7/F8).
SHARED_NOTIFY_SERVICES: frozenset[str] = frozenset({"persistent_notification"})


def notify_service_name(value: object) -> str | None:
    """
    Return the name of the notify service a configured target names.

    The prefix ``notify.`` is optional, so both ``notify.mobile_app_ada`` and
    ``mobile_app_ada`` name the same service. A value that is no service name
    (blank, a dot in it, a space in it) is refused: a target that cannot be
    called would only hide the fact that the child gets no note.

    The dropdown's empty choice (:data:`NOTIFY_TARGET_NONE`) names no service
    either, so it is refused as well -- it is the **sentinel** for *no target*,
    and a stored value that still carries it is read as *no target* rather than
    as a service nobody registered.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if text.startswith("notify."):
        text = text[len("notify.") :].strip()
    if not text or "." in text or " " in text:
        return None
    if text == NOTIFY_TARGET_NONE:
        return None
    return text


def notify_target_error(value: object) -> str | None:
    """
    Return why a submitted notify target is unusable, or ``None`` if it is fine.

    The message is the one the config flow shows as its form error. An empty
    target is fine: a child without a target gets no note, which is the safe
    default.
    """
    if value is None:
        return None
    text = value.strip() if isinstance(value, str) else ""
    if not text:
        return None
    name = notify_service_name(value)
    if name is None:
        return (
            "notify_service: expected the name of a notify service, "
            "e.g. mobile_app_ada_tablet"
        )
    if name in SHARED_NOTIFY_SERVICES:
        return (
            "notify_service: persistent_notification is read by every account, "
            "so it cannot be the target of a child"
        )
    return None


def notify_targets(entry: ConfigEntry | None) -> dict[str, str]:
    """
    Return the notify service of every child subentry that configures one.

    The key is the ``unique_id`` of the subentry, which **is** the
    ``Child.child_id`` (``logic/children.py``), so the caller can address the
    target of the child a note belongs to. A child without a target is not in
    the mapping -- that child gets no note. A target in
    :data:`SHARED_NOTIFY_SERVICES` is skipped as well: its store is read by
    every account, so the note would be the sibling's leak again.
    """
    if entry is None:
        return {}
    targets: dict[str, str] = {}
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        name = notify_service_name(subentry.data.get(NOTIFY_SERVICE_KEY))
        if name is None or name in SHARED_NOTIFY_SERVICES:
            continue
        if subentry.unique_id is not None:
            targets[subentry.unique_id] = name
    return targets


def parent_targets_of_entry(hass: HomeAssistant, entry_id: str) -> dict[str, str]:
    """
    Return the notify service of every parent of one entry, keyed by the parent.

    **Q15**'s second recipient half. The mapping is the coordinator's --
    AP55 built it from the ``parent`` config subentries and already left out a
    parent without a target and a parent whose ``notify_enabled`` switch is off,
    which is **§13.4**'s "without a target no note". An entry whose coordinator
    is not on the ``hass.data`` bucket (unloaded, or a hand-built test entry)
    simply has no parent target here, and no note is claimed for it.
    """
    coordinator = (hass.data.get(DOMAIN) or {}).get(entry_id)
    if coordinator is None:
        return {}
    return dict(coordinator.parent_targets)


def without_notify_service(data: Mapping[str, Any]) -> dict[str, Any]:
    """
    Return the subentry data without the notify key -- the logic layer's shape.

    The logic layer validates the shape of a child subentry and refuses an
    unknown key, and it knows nothing about a notify target. The seams that
    read a subentry strip the key here, so the stored data may carry it while
    the model never sees it.
    """
    return {key: value for key, value in data.items() if key != NOTIFY_SERVICE_KEY}

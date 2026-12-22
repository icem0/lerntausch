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
and the child's note names the child; for a **parent** the same store is not a
target either -- there is no persistent-notification fallback any more, and a
note must reach only the targets the subentries name.

The key is a **runtime** key of the subentry: the Home-Assistant-free logic
layer knows the person's data only (name, account, birth year, school type)
and refuses every other key (``logic/children.py``, ``CHILD_DATA_KEYS``). The
two seams that hand subentry data to the logic layer strip it first -- the
coordinator (:func:`custom_components.lerntausch.coordinator.configured_children`)
and the config flow -- which is what :func:`without_notify_service` is for.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..const import DOMAIN, NOTIFY_SERVICE_KEY, NOTIFY_TARGET_NONE, SHARED_NOTIFY_SERVICES
from ..content_store import subentries_of
from ..logic import CHILD_SUBENTRY_TYPE

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = [
    "NOTIFY_SERVICE_KEY",
    "SHARED_NOTIFY_SERVICES",
    "child_notify_targets",
    "notify_service_name",
    "notify_target_error",
    "notify_target_issues",
    "notify_target_owner",
    "notify_targets",
    "parent_targets_of_entry",
    "usable_notify_service",
    "without_notify_service",
]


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
            "notify_service: persistent_notification and the generic notify "
            "service reach more than one account, so they cannot be the "
            "target of a child or a parent"
        )
    return None


def usable_notify_service(value: object) -> str | None:
    """
    Return the name of a notify service a note may go to, ``None`` for none.

    The name is **normalised** (the prefix ``notify.`` is optional) and the
    **shared/broadcast** services are refused: the store of
    ``persistent_notification`` is read by **every** account of the Home
    Assistant, and ``notify`` broadcasts to every registered push device when
    called without a target. A note there is not a note for one person, so
    such a target means **no note at all**: *lieber gar keine Nachricht als eine
    an alle*.

    This is the last line of defence of the delivery: whatever a subentry
    carries -- a name with its prefix, a name a hand-written document brought
    in, a name an older version stored -- the service that is called is never
    one whose store every account reads.
    """
    name = notify_service_name(value)
    if name is None or name in SHARED_NOTIFY_SERVICES:
        return None
    return name


def child_notify_targets(
    entry: ConfigEntry | None,
) -> tuple[dict[str, str], tuple[str, ...]]:
    """
    Return the usable target per child and the notes on shared targets.

    The key is the ``unique_id`` of the child subentry, which **is** the
    ``Child.child_id`` (``logic/children.py``), so the caller can address the
    target of the child a note belongs to. A child without a target is not in
    the mapping -- that child gets no note. A target that names a **shared**
    service is skipped as well: its store is read by every account, so the note
    would be the sibling's leak again. Such a target is **reported**, so the
    parent sees why the child gets no note.

    A target may belong to **one** child (AP35/F8). The first child in subentry
    order keeps a target several children name; the others get no target and
    are reported in the second half of the result. A duplicate is a repair
    note, never an exception: an entry has to load and the first child's note
    still reaches the device, while no sibling's note does.
    """
    if entry is None:
        return {}, ()
    targets: dict[str, str] = {}
    owners: dict[str, str] = {}
    shared: dict[str, list[str]] = {}
    refused: list[str] = []
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        raw = subentry.data.get(NOTIFY_SERVICE_KEY)
        name = usable_notify_service(raw)
        if name is None:
            # A target whose store every account reads is refused: the child
            # gets no note at all -- and the entry says why.
            refused_name = notify_service_name(raw)
            if refused_name is not None and refused_name in SHARED_NOTIFY_SERVICES:
                refused.append(refused_name)
            continue
        if subentry.unique_id is None:
            continue
        child_id = str(subentry.unique_id)
        owner = owners.get(name)
        if owner is not None:
            shared.setdefault(name, [owner]).append(child_id)
            continue
        owners[name] = child_id
        targets[child_id] = name
    issues = tuple(
        f"child_notify_target_shared: {name} ({', '.join(children)})"
        for name, children in shared.items()
    )
    issues += tuple(f"notify_target_shared_service: {name}" for name in refused)
    return targets, issues


def notify_targets(entry: ConfigEntry | None) -> dict[str, str]:
    """
    Return the notify service of every child subentry that may use one.

    This is :func:`child_notify_targets` without its notes, for the delivery
    paths: a shared target stays with its first child only, so one device
    never receives the notes of two children.
    """
    targets, _ = child_notify_targets(entry)
    return targets


def notify_target_issues(entry: ConfigEntry | None) -> tuple[str, ...]:
    """Return one repair note per notify target several children claim."""
    _, issues = child_notify_targets(entry)
    return issues


def notify_target_owner(
    entry: ConfigEntry | None,
    target: object,
    excluding: object = None,
) -> str | None:
    """
    Return the child that already uses ``target``, or ``None``.

    Both sides are compared as service names, so ``notify.mobile_app_ada`` and
    ``mobile_app_ada`` are the same target. ``excluding`` is the child a
    reconfigure is editing: its own target is no conflict with itself.
    """
    name = notify_service_name(target)
    if entry is None or name is None or name in SHARED_NOTIFY_SERVICES:
        return None
    own = str(excluding) if excluding is not None else None
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        if subentry.unique_id is None:
            continue
        child_id = str(subentry.unique_id)
        if child_id == own:
            continue
        if notify_service_name(subentry.data.get(NOTIFY_SERVICE_KEY)) == name:
            return child_id
    return None


def parent_targets_of_entry(hass: HomeAssistant, entry_id: str) -> dict[str, str]:
    """
    Return the notify service of every parent of one entry, keyed by the parent.

    **Q15**'s second recipient half. The mapping is the coordinator's --
    AP55 built it from the ``parent`` config subentries and already left out a
    parent without a target, which is **§13.4**'s "without a target no note".
    There is no separate switch for a parent: no notify target, no
    notification. An entry whose coordinator is not on the ``hass.data`` bucket
    (unloaded, or a hand-built test entry) simply has no parent target here,
    and no note is claimed for it.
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

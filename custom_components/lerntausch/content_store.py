"""
The content of a LernTausch entry that is **not** a config subentry (v0.19.0).

Up to v0.18 every task, task set, exercise and reward was a config subentry,
and Home Assistant lists every subentry on the integration page
(``/config/integrations/integration/lerntausch``) -- with hundreds of tasks
that page became unusable, and it offered "Aufgabe hinzufügen" next to the
LernTausch panel that manages the tasks anyway.

Since v0.19.0 only **children** and **parents** stay subentries (they own the
devices and the entities). Everything the panel manages lives in the entry's
own ``data`` under :data:`CONTENT_KEY`::

    {"content": {"task": {"<unique_id>": {"title": "...", "data": {...}}}, ...}}

The records keep the shape of a subentry -- type, ``unique_id``, title, data --
so the code that reads them did not change its logic: :func:`subentries_of`
hands out :class:`ContentItem` records with the same attributes a
``ConfigSubentry`` has. A real subentry of a content type (an entry from before
v0.19.0, before :func:`migrate_content` ran) is still read, so nothing is lost
on the way.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = [
    "CONTENT_KEY",
    "CONTENT_TYPES",
    "ContentItem",
    "all_unique_ids",
    "content_records",
    "content_signature",
    "item_count",
    "migrate_content",
    "remove_item",
    "subentries_of",
    "write_item",
]

#: The key of :attr:`ConfigEntry.data` the content lives under.
CONTENT_KEY = "content"

#: The kinds that are no config subentries any more: everything but children and parents.
CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "task",
        "task_set",
        "exercise",
        "assignment",
        "reward_def",
        "rule",
        "reward",
        "choreops_link",
        "choreops_reward",
    }
)


@dataclass(frozen=True, kw_only=True)
class ContentItem:
    """One stored record, with the attributes of a ``ConfigSubentry``."""

    subentry_type: str
    unique_id: str
    title: str
    data: Mapping[str, Any]

    @property
    def subentry_id(self) -> str:
        """Return a stable id: ``<type>:<unique_id>`` (unique ids are unique across types)."""
        return f"{self.subentry_type}:{self.unique_id}"


def _content(entry: ConfigEntry) -> dict[str, dict[str, dict[str, Any]]]:
    """Return a copy of the stored content, by type and ``unique_id``."""
    raw = entry.data.get(CONTENT_KEY) if entry.data else None
    if not isinstance(raw, dict):
        return {}
    return {
        str(kind): {str(uid): dict(record) for uid, record in records.items()}
        for kind, records in raw.items()
        if isinstance(records, dict)
    }


def _stored(entry: ConfigEntry, kind: str) -> list[ContentItem]:
    """Return the stored records of one type, in the order they were written."""
    records = _content(entry).get(kind, {})
    return [
        ContentItem(
            subentry_type=kind,
            unique_id=uid,
            title=str(record.get("title") or uid),
            data=MappingProxyType(dict(record.get("data") or {})),
        )
        for uid, record in records.items()
    ]


def subentries_of(entry: ConfigEntry, kind: str) -> list[Any]:
    """
    Return the records of one type: the real subentries, then the stored ones.

    Children and parents are subentries only. For a content type the real
    subentries are those of an entry that was not migrated yet.
    """
    real = list(entry.get_subentries_of_type(kind))
    if kind not in CONTENT_TYPES:
        return real
    return [*real, *_stored(entry, kind)]


def all_unique_ids(entry: ConfigEntry) -> list[str]:
    """Return the ``unique_id`` of every subentry and every stored record."""
    ids = [str(one.unique_id) for one in entry.subentries.values()]
    for records in _content(entry).values():
        ids.extend(records)
    return ids


def item_count(entry: ConfigEntry) -> int:
    """Return how many subentries and stored records the entry holds."""
    return len(entry.subentries) + sum(len(records) for records in _content(entry).values())


def content_signature(entry: ConfigEntry) -> frozenset[str]:
    """Return what an add or a removal changes: subentry ids and stored record ids."""
    stored = {
        f"{kind}:{uid}" for kind, records in _content(entry).items() for uid in records
    }
    return frozenset(entry.subentries) | stored


def content_snapshot(entry: ConfigEntry) -> tuple[object, object]:
    """Return everything the coordinator derives from the entry, to compare it later."""
    # Core changes a subentry in place, so its data is copied, not the record.
    subentries = {
        key: (one.unique_id, one.title, dict(one.data)) for key, one in entry.subentries.items()
    }
    return dict(entry.data or {}), subentries


def content_records(entry: ConfigEntry) -> frozenset[str]:
    """
    Return the ids of the stored records -- the content of the entry, without the subentries.

    The reload that follows a write of the content waits for the write to be
    done (:mod:`custom_components.lerntausch.subentry_reload`): a write changes
    the content store in several steps, and the entry must not be set up again
    while it is half written.
    """
    return frozenset(
        f"{kind}:{uid}" for kind, records in _content(entry).items() for uid in records
    )


def _save(
    hass: HomeAssistant, entry: ConfigEntry, content: dict[str, dict[str, dict[str, Any]]]
) -> None:
    """Write the content back into the entry's data (core persists it)."""
    cleaned = {kind: records for kind, records in content.items() if records}
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONTENT_KEY: cleaned})


def _drop_real(hass: HomeAssistant, entry: ConfigEntry, kind: str, unique_id: str) -> bool:
    """Remove an unmigrated subentry of that type and id; report whether one was there."""
    for one in entry.get_subentries_of_type(kind):
        if str(one.unique_id) == unique_id:
            hass.config_entries.async_remove_subentry(entry, one.subentry_id)
            return True
    return False


def write_item(  # noqa: PLR0913 -- the fields of one record, spelled out
    hass: HomeAssistant,
    entry: ConfigEntry,
    kind: str,
    unique_id: str,
    data: Mapping[str, Any],
    title: str,
) -> None:
    """Create or replace one stored record (a real subentry of that id moves into the store)."""
    if kind not in CONTENT_TYPES:
        msg = f"content: {kind!r} is a config subentry, not stored content"
        raise ValueError(msg)
    _drop_real(hass, entry, kind, unique_id)
    content = _content(entry)
    content.setdefault(kind, {})[unique_id] = {"title": title, "data": dict(data)}
    _save(hass, entry, content)


def remove_item(hass: HomeAssistant, entry: ConfigEntry, kind: str, unique_id: str) -> bool:
    """Remove one record; ``False`` when the entry has none of that type and id."""
    removed = _drop_real(hass, entry, kind, unique_id)
    content = _content(entry)
    if unique_id in content.get(kind, {}):
        del content[kind][unique_id]
        _save(hass, entry, content)
        removed = True
    return removed


def migrate_content(hass: HomeAssistant, entry: ConfigEntry) -> int:
    """
    Move every subentry of a content type into the entry's data; return how many moved.

    The data is written first and the subentries are removed afterwards, so a
    failure in between leaves a record twice (read once from each place, the
    stored one wins on the next write), never zero times. No entity or device
    hangs below these subentries, so removing them takes nothing else along.
    """
    moving = [one for one in entry.subentries.values() if one.subentry_type in CONTENT_TYPES]
    if not moving:
        return 0
    content = _content(entry)
    for one in moving:
        records = content.setdefault(one.subentry_type, {})
        records.setdefault(
            str(one.unique_id), {"title": one.title, "data": dict(one.data)}
        )
    _save(hass, entry, content)
    for one in moving:
        hass.config_entries.async_remove_subentry(entry, one.subentry_id)
    return len(moving)


def restore_items(
    hass: HomeAssistant, entry: ConfigEntry, items: Iterable[ContentItem]
) -> None:
    """Write records back as they were (the undo of a failed write)."""
    for one in items:
        write_item(hass, entry, one.subentry_type, one.unique_id, one.data, one.title)

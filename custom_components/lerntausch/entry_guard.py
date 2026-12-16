"""
One LernTausch entry, one store.

All entries of the domain would share the storage key ``lerntausch.data``: a
second entry loads the first one's document, rebuilds it from its own
subentries -- dropping the other entry's children, tasks and rules -- and saves
it back. The manifest therefore declares ``single_config_entry`` and the config
flow aborts a second setup.

An installation that already has two entries (created before 0.8.3) keeps them,
but only one of them may own the store: the entry with the most subentries,
the older one on a tie. Every other entry refuses to set up with a translated
``ConfigEntryError`` and can be deleted in the UI without touching the data.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryError

from .const import DOMAIN
from .content_store import item_count

if TYPE_CHECKING:
    from collections.abc import Sequence

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["ensure_store_owner", "store_owner_id"]


def store_owner_id(entries: Sequence[ConfigEntry]) -> str | None:
    """Return the id of the entry that owns the store, or ``None`` without entries."""
    owner: ConfigEntry | None = None
    for entry in entries:
        if owner is None or item_count(entry) > item_count(owner):
            owner = entry
    return None if owner is None else owner.entry_id


def ensure_store_owner(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Raise ``ConfigEntryError`` unless ``entry`` owns the LernTausch store."""
    entries = [
        known
        for known in hass.config_entries.async_entries(DOMAIN)
        if getattr(known, "source", None) != "ignore"
    ]
    if entry not in entries:
        # An entry core does not list (a test double) is alone by definition.
        return
    owner = store_owner_id(entries)
    if owner is None or owner == entry.entry_id:
        return
    owner_title = next((known.title for known in entries if known.entry_id == owner), owner)
    msg = (
        f"LernTausch supports one entry only; '{owner_title}' owns the data, "
        f"delete the entry '{entry.title}'"
    )
    raise ConfigEntryError(
        msg,
        translation_domain=DOMAIN,
        translation_key="duplicate_entry",
        translation_placeholders={"owner": str(owner_title), "entry": str(entry.title)},
    )

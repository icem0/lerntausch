"""
JSON persistence for the LernTausch integration (AP07).

The whole domain document (the AP02 ``State``) is stored through
``homeassistant.helpers.storage`` as a single JSON document keyed by
``STORAGE_KEY``. Loading migrates an older schema to the current version,
rebuilds the validated ``State`` (via the logic layer) and keeps the roundtrip
lossless; saving re-encodes the document with the deterministic key order. The
migration hook is reserved so future schema bumps can translate stored documents
before validation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.storage import Store

from .const import STORAGE_KEY, STORAGE_VERSION
from .logic import State, state_from_json, state_to_json, validate_state

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "SAVE_DELAY",
    "async_load_state",
    "async_save_state",
    "migrate",
    "new_store",
]

#: Seconds a transition waits before the document is written: a burst of
#: transitions (an answer, its approval, a reward) becomes one write, which
#: spares SD cards. Core writes a pending document at the final write of a
#: stop, and the unload writes immediately.
SAVE_DELAY = 10

_STORE_KEY = f"{STORAGE_KEY}.store"


def new_store(hass: HomeAssistant) -> Store:
    """
    Return the one JSON store of this Home Assistant, bound to the LernTausch key.

    One instance per run, not one per call: core's ``Store.async_load`` answers
    with a document that waits for its delayed write only on the same instance.
    """
    store = hass.data.get(_STORE_KEY)
    if not isinstance(store, Store):
        store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        hass.data[_STORE_KEY] = store
    return store


def migrate(data: object, from_version: int) -> object:
    """
    Translate a stored document to the current schema version, or fail loudly.

    ``STORAGE_VERSION`` (1) is the current shape, so an equal version is a
    documented identity. Stored documents may one day be written by an older
    schema; each future bump would rewrite the raw mapping here before
    validation. Any unknown or future version raises ``NotImplementedError`` so
    a corrupted or not-yet-supported store fails fast instead of silently
    mis-parsing.
    """
    if from_version == STORAGE_VERSION:
        return data
    msg = (
        f"storage: migrating a document from version {from_version} is not implemented "
        f"(version {STORAGE_VERSION} is the only supported schema)"
    )
    raise NotImplementedError(msg)


async def async_load_state(hass: HomeAssistant) -> State:
    """Load, migrate and validate the persisted document, or a fresh state."""
    store = new_store(hass)
    raw = await store.async_load()
    if raw is None:
        return State()
    if not isinstance(raw, dict):
        msg = f"storage: stored document is not a mapping, got {type(raw).__name__}"
        raise ValueError(msg)
    from_version = raw.get("version", STORAGE_VERSION)
    version = from_version if isinstance(from_version, int) else STORAGE_VERSION
    data = migrate(raw, version)
    state = state_from_json(data)
    return validate_state(state)


async def async_save_state(hass: HomeAssistant, state: State, *, delay: bool = False) -> None:
    """Persist a state document now, or bundled after :data:`SAVE_DELAY` seconds."""
    store = new_store(hass)
    if delay:
        store.async_delay_save(lambda: state_to_json(state), SAVE_DELAY)
        return
    await store.async_save(state_to_json(state))

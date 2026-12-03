"""
Home Assistant shim so AP07 integration tests run without HA installed.

The CI/workspace environment ships no ``homeassistant`` package, so this
conftest injects a minimal but faithful stand-in into ``sys.modules`` before any
test module imports the integration. It provides a fake ``HomeAssistant`` (a
``data`` map plus an in-memory JSON store), ``ConfigEntry`` for setup entries,
``homeassistant.helpers.storage.Store`` with async ``load``/``save`` backed by
that store, and the ``homeassistant.config`` config-flow machinery (``ConfigFlow``
with the ``domain=`` keyword, ``ConfigResult`` and ``InvalidAuth``). The store is
deliberately stateless per call so repeated loads reflect the last save.
"""

from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path
from types import ModuleType

__all__: list[str] = []

# --- Fake Home Assistant objects (exposed through the injected modules). -----


class HomeAssistant:
    """Minimal ``hass`` stand-in with the maps the integration touches."""

    def __init__(self) -> None:
        """Start with an empty ``data`` registry and an empty JSON store."""
        self.data: dict[str, dict[str, object]] = {}
        self._storage: dict[str, object] = {}


class ConfigEntry:
    """Minimal config-entry record: an id, a data map and a title."""

    def __init__(self, entry_id: str, data: dict[str, object] | None = None) -> None:
        """Bind an entry id to its data map."""
        self.entry_id = entry_id
        self.data: dict[str, object] = data if data is not None else {}


class Store:
    """In-memory JSON store: ``async_load``/``async_save`` against ``hass``."""

    def __init__(
        self,
        hass: HomeAssistant,
        version: int | None = None,
        key: str | None = None,
    ) -> None:
        """Bind the store to ``hass`` under ``key`` (core ``Store(hass, version, key)``)."""
        self._hass = hass
        self._version = version
        self._key = key

    async def async_load(self) -> object:
        """Return a fresh copy of the stored document, or ``None``."""
        return deepcopy(self._hass._storage.get(self._key))

    async def async_save(self, data: object) -> None:
        """Store a deep copy of ``data`` under the store key."""
        self._hass._storage[self._key] = deepcopy(data)


class InvalidAuthError(Exception):
    """Raised by a config flow when submitted input cannot create an entry."""


class ConfigFlow:
    """Config-flow base class: the subset of the real helper used by tests."""

    def __init_subclass__(cls, *, domain: str | None = None, **_: object) -> None:
        """Capture the ``domain=`` keyword on subclasses, like real HA."""
        cls.domain = domain

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember the hass instance for a flow."""
        self.hass = hass

    def async_show_form(self, **fields: object) -> dict[str, object]:
        """Describe a form step as a plain result dict."""
        return {"type": "form", **fields}

    def async_create_entry(self, **fields: object) -> dict[str, object]:
        """Describe a finished entry as a plain result dict."""
        return {"type": "create_entry", **fields}

    def async_abort(self, **fields: object) -> dict[str, object]:
        """Describe an aborted flow as a plain result dict."""
        return {"type": "abort", **fields}


# --- Module injection --------------------------------------------------------


def _install_homeassistant_shim() -> None:
    """Insert the fake ``homeassistant`` package tree into ``sys.modules``."""
    names = [
        "homeassistant",
        "homeassistant.config",
        "homeassistant.helpers",
        "homeassistant.helpers.storage",
    ]
    modules = {name: ModuleType(name) for name in names}

    root = modules["homeassistant"]
    root.HomeAssistant = HomeAssistant
    root.ConfigEntry = ConfigEntry
    root.config = modules["homeassistant.config"]
    root.helpers = modules["homeassistant.helpers"]

    config = modules["homeassistant.config"]
    config.ConfigFlow = ConfigFlow
    config.ConfigResult = object
    config.InvalidAuth = InvalidAuthError

    helpers = modules["homeassistant.helpers"]
    helpers.storage = modules["homeassistant.helpers.storage"]

    storage = modules["homeassistant.helpers.storage"]
    storage.Store = Store

    for name in names:
        sys.modules[name] = modules[name]


_INSTALL_STARTED = _install_homeassistant_shim()

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

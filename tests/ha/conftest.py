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
from inspect import isawaitable
from pathlib import Path
from types import ModuleType

__all__: list[str] = []

# --- Fake Home Assistant objects (exposed through the injected modules). -----


class HomeAssistant:
    """Minimal ``hass`` stand-in with the maps the integration touches."""

    def __init__(self) -> None:
        """Start with an empty ``data`` registry, an empty JSON store and services."""
        self.data: dict[str, dict[str, object]] = {}
        self._storage: dict[str, object] = {}
        self.services = _FakeServices(self)
        self.websocket = _FakeWebSocket()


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


class PermissionsRequiredError(Exception):
    """Raised by a websocket command when the caller lacks the rights (AP11)."""


class _FakeWebSocket:
    """
    Minimal ``hass.websocket`` stand-in: register commands and dispatch messages.

    ``async_register_command`` records a :class:`Command` (built by the ``cmd``
    decorator). ``async_handle_message`` finds the command whose type and required
    keys match the message and awaits its handler, mirroring how HA resolves a
    websocket command from a parsed ``WebSocketMessageDict``.
    """

    def __init__(self) -> None:
        """Start with an empty command registry."""
        self._commands: list[Command] = []

    def async_register_command(self, command: Command) -> None:
        """Remember a registered websocket command."""
        self._commands.append(command)

    async def async_handle_message(
        self,
        hass: HomeAssistant,
        msg: dict[str, object],
        connection: Connection,
    ) -> object:
        """Dispatch ``msg`` to the matching command's handler and await it."""
        message_type = msg.get("type")
        for command in self._commands:
            if command.command_type == message_type and all(
                key in msg for key in command.required_keys
            ):
                return await command.async_handle_message(hass, msg, connection)
        msg = f"websocket: no command registered for {message_type!r}"
        raise KeyError(msg)


class Command:
    """A registered websocket command: a type, required keys and a handler."""

    def __init__(self, command_type: str, required_keys: tuple[str, ...], handler: object) -> None:
        """Bind the command type, required message keys and the handler."""
        self.command_type = command_type
        self.required_keys = required_keys
        self.async_handle_message = handler


class Connection:
    """A fake websocket connection that records delivered events/results."""

    def __init__(self, user: str | None = None) -> None:
        """Bind an authenticated user token (the rights viewer) to the connection."""
        self.user = user
        self.result: object = None
        self.events: list[object] = []

    def send_json(self, payload: object) -> None:
        """Deliver one JSON message to the connection (recorded for tests)."""
        self.events.append(payload)

    def send_result_message(self, payload: object) -> None:
        """Record the command acknowledgement on the connection."""
        self.result = payload


def cmd(*schema_args: dict[str, object]) -> object:
    """
    Decorate an ``async`` websocket handler into a :class:`Command`.

    HA's real decorator validates the message with ``vol.Schema``; without
    ``volupta`` here we only capture the ``type`` and the required (non-``type``)
    keys so the fake registry can match a message. The handler's own schema
    validation is done by reusing the ``services.py`` validators.
    """
    schema: dict[str, object] = {}
    for arg in schema_args:
        schema.update(arg)
    command_type = str(schema.get("type", ""))
    required = tuple(key for key in schema if key != "type")

    def wrap(handler: object) -> Command:
        return Command(command_type, required, handler)

    return wrap


class _FakeServices:
    """
    Minimal ``hass.services`` stand-in: register handlers and call them.

    ``async_register`` records ``(handler, schema)`` under ``domain.name``;
    ``async_call`` applies the schema (a plain callable validator in this repo,
    not ``volupta``) to the raw call data and then awaits the registered handler.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the registry to a ``hass`` instance and start empty."""
        self._registry: dict[tuple[str, str], tuple[object, object | None]] = {}

    def async_register(
        self,
        domain: str,
        name: str,
        handler: object,
        schema: object | None = None,
    ) -> str:
        """Remember a service handler and its schema, return the service id."""
        self._registry[(domain, name)] = (handler, schema)
        return f"{domain}.{name}"

    async def async_call(self, domain: str, name: str, call_data: dict[str, object]) -> object:
        """Validate with the schema, then invoke the handler and await if needed."""
        if (domain, name) not in self._registry:
            msg = f"no service registered for {domain}.{name}"
            raise KeyError(msg)
        handler, schema = self._registry[(domain, name)]
        data = schema(call_data) if schema is not None else dict(call_data)
        result = handler(data)  # type: ignore[call-arg]
        if isawaitable(result):
            result = await result
        return result

    def names(self) -> set[str]:
        """Return the registered service names for this domain."""
        return {name for (domain, name) in self._registry}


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
        "homeassistant.websocket",
    ]
    modules = {name: ModuleType(name) for name in names}

    root = modules["homeassistant"]
    root.HomeAssistant = HomeAssistant
    root.ConfigEntry = ConfigEntry
    root.config = modules["homeassistant.config"]
    root.helpers = modules["homeassistant.helpers"]
    root.websocket = modules["homeassistant.websocket"]

    config = modules["homeassistant.config"]
    config.ConfigFlow = ConfigFlow
    config.ConfigResult = object
    config.InvalidAuth = InvalidAuthError

    websocket = modules["homeassistant.websocket"]
    websocket.Command = Command
    websocket.cmd = cmd
    websocket.Connection = Connection
    websocket.PermissionsRequired = PermissionsRequiredError

    helpers = modules["homeassistant.helpers"]
    helpers.storage = modules["homeassistant.helpers.storage"]

    storage = modules["homeassistant.helpers.storage"]
    storage.Store = Store

    for name in names:
        sys.modules[name] = modules[name]


_INSTALL_STARTED = _install_homeassistant_shim()

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

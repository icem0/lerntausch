"""
Home Assistant shim so AP07+ integration tests run without HA installed.

The CI/workspace environment ships no ``homeassistant`` package, so this
conftest injects a minimal but faithful stand-in into ``sys.modules`` before any
test module imports the integration. It provides a fake ``HomeAssistant`` (a
``data`` map plus an in-memory JSON store and fake services/websocket registries)
and ``ConfigEntry`` for setup entries, which carries ``runtime_data``, backed by
``homeassistant.helpers.storage`` ``Store`` with async ``load``/``save``.

The config machinery lives at the **real core module paths** (AP12 shim honesty):
``homeassistant.config_entries`` (``ConfigFlow`` with the ``domain=`` keyword,
``ConfigEntry``, ``ConfigFlowResult``), ``homeassistant.exceptions``
(``HomeAssistantError``, ``ConfigAuthFailed``, ``ServiceValidationError``) and
``homeassistant.helpers.config_validation`` (``config_entry_only_config_schema``).
The invented ``homeassistant.config`` module of AP07 is gone, because production
code no longer imports it. The store is deliberately stateless per call so
repeated loads reflect the last save.

AP14 grew the config surface to what the reconfigure and options flows need,
still at real core paths: ``homeassistant.config_entries`` also exports
``OptionsFlow`` and ``OptionsFlowWithReload`` (``automatic_reload = True``) plus
``add_suggested_values_to_schema`` and ``config_entry``, ``ConfigEntry`` carries
``options``/``title``/``update_listeners``/``add_update_listener``, and
``ConfigFlow`` gained the documented ``_get_reconfigure_entry()`` and
``async_update_reload_and_abort`` helpers. The latter drive a fake
``hass.config_entries`` manager (``async_update_entry``/``async_schedule_reload``),
so a test can observe the entry change and the reload core would perform. The
entry is handed to the reconfigure flow through the ``_reconfigure_entry`` slot
core's own reconfigure manager fills before the first step runs.

Since AP13 the fake ``Connection`` carries a fake core ``User`` record
(``id``, ``name``, ``is_admin``, ``is_owner``, ``active``) on its ``user`` slot --
the attributes ``ActiveConnection.user`` exposes in core (``docs/config_ui.md``
§2.6). Where that record lives in core's module tree is **UNVERIFIED** here, so
the shim exposes it on ``homeassistant.websocket`` next to the connection and
aliases the connection class as ``ActiveConnection``; only the attribute names
are pinned by the research notes.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from copy import deepcopy
from inspect import isawaitable
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from collections.abc import Callable

__all__: list[str] = []

# --- Fake Home Assistant objects (exposed through the injected modules). -----


class HomeAssistant:
    """Minimal ``hass`` stand-in with the maps the integration touches."""

    def __init__(self) -> None:
        """Start with an empty ``data`` registry, an empty JSON store and services."""
        self.data: dict[str, dict[str, object]] = {}
        self._storage: dict[str, object] = {}
        self.config_entries = _FakeConfigEntries()
        self.services = _FakeServices(self)
        self.websocket = _FakeWebSocket()


class ConfigEntry:
    """Minimal config-entry record: an id, data/options maps and ``runtime_data``."""

    def __init__(
        self,
        entry_id: str,
        data: dict[str, object] | None = None,
        options: dict[str, object] | None = None,
    ) -> None:
        """Bind an entry id to its data and options maps, clear the runtime slot."""
        self.entry_id = entry_id
        self.title: str = ""
        self.data: dict[str, object] = data if data is not None else {}
        self.options: dict[str, object] = dict(options) if options is not None else {}
        self.update_listeners: list[object] = []
        self.runtime_data: object = None

    def add_update_listener(self, listener: object) -> object:
        """Remember an update listener, return its unlisten callback (core API)."""
        self.update_listeners.append(listener)
        return lambda: self.update_listeners.remove(listener)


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


class HomeAssistantError(Exception):
    """Base of the core error types the integration raises (``homeassistant.exceptions``)."""


class ConfigAuthFailedError(HomeAssistantError):
    """Raised by a config flow when submitted input cannot create an entry."""


class ServiceValidationError(HomeAssistantError):
    """Raised by a service/action when user-supplied call data is invalid."""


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


class User:
    """Fake core ``User`` record: what a connection's authenticated ``user`` is."""

    def __init__(
        self,
        uid: str,
        *,
        name: str = "",
        is_admin: bool = False,
        is_owner: bool = False,
        active: bool = True,
    ) -> None:
        """Bind the attributes the rights model reads (core ``User`` shape)."""
        self.id = uid
        self.name = name
        self.is_admin = is_admin
        self.is_owner = is_owner
        self.active = active


class Connection:
    """A fake websocket connection: it carries the authenticated core ``User``."""

    def __init__(self, user: User | None = None) -> None:
        """Bind the authenticated user record (rights never come from ``msg``)."""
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


class ConfigFlowResult(TypedDict, total=False):
    """Result of a config flow step: core spells this out as a ``TypedDict``."""

    type: str
    reason: str
    step_id: str
    last_step_id: str
    title: str
    data: dict[str, object]
    errors: dict[str, str]
    description_placeholders: dict[str, str]


class ConfigEntryBaseFlow:
    """Base of config and options flows: the step-result helpers and ``hass``."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember the hass instance a flow runs on."""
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


class ConfigFlow(ConfigEntryBaseFlow):
    """Config-flow base class: the subset of the real ``config_entries`` helper."""

    def __init_subclass__(cls, *, domain: str | None = None, **_: object) -> None:
        """Capture the ``domain=`` keyword on subclasses, like real HA."""
        cls.domain = domain

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember the hass instance and start without an entry to reconfigure."""
        super().__init__(hass)
        self._reconfigure_entry: ConfigEntry | None = None

    def _get_reconfigure_entry(self) -> ConfigEntry:
        """Return the entry core handed the flow, or fail when there is none."""
        if self._reconfigure_entry is None:
            msg = "config flow: no entry to reconfigure"
            raise RuntimeError(msg)
        return self._reconfigure_entry

    def async_show_form(self, **fields: object) -> dict[str, object]:
        """Describe a form step as a plain result dict."""
        return {"type": "form", **fields}

    def async_create_entry(self, **fields: object) -> dict[str, object]:
        """Describe a finished entry as a plain result dict."""
        return {"type": "create_entry", **fields}

    def async_abort(self, **fields: object) -> dict[str, object]:
        """Describe an aborted flow as a plain result dict."""
        return {"type": "abort", **fields}

    def async_update_reload_and_abort(
        self,
        entry: ConfigEntry,
        **changes: object,
    ) -> dict[str, object]:
        """Apply the changes through core's manager, then abort with a reload."""
        self.hass.config_entries.async_update_entry(entry, **changes)
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return {"type": "abort", "reason": "reload_required"}


class OptionsFlow(ConfigEntryBaseFlow):
    """Base of an options flow: the entry being edited is set by core."""

    automatic_reload = False

    def __init__(self) -> None:
        """Start without an entry, core assigns ``config_entry`` before a step."""
        self.config_entry: ConfigEntry | None = None

    def add_suggested_values_to_schema(
        self,
        schema: dict[str, object],
        suggested: Mapping[str, object] | None,
    ) -> dict[str, object]:
        """
        Return the form shape with the suggested values filled in.

        Core rebuilds a ``vol``/probatio schema whose keys default to the
        suggestions; without a validation engine here the merged plain mapping
        carries the same information.
        """
        merged = dict(schema)
        if suggested is not None:
            merged.update({key: suggested[key] for key in suggested if key in merged})
        return merged


class OptionsFlowWithReload(OptionsFlow):
    """Options flow that reloads the entry afterwards, never an update listener."""

    automatic_reload = True


class _FakeConfigEntries:
    """
    Minimal ``hass.config_entries`` stand-in: update an entry, schedule reloads.

    ``async_update_entry`` writes the changed fields back onto the fake entry and
    ``async_schedule_reload`` records that core would reload it, which is what an
    :class:`OptionsFlowWithReload` relies on instead of an update listener.
    """

    def __init__(self) -> None:
        """Start with no reload scheduled."""
        self._reloads: list[str] = []

    def async_update_entry(self, entry: ConfigEntry, **changes: object) -> None:
        """Write the changed fields of an entry, rejecting unknown ones."""
        for key, value in changes.items():
            if key == "options" and isinstance(value, Mapping):
                entry.options = dict(value)
            elif hasattr(entry, key):
                setattr(entry, key, value)
            else:
                msg = f"config entries: cannot update the {key!r} field of an entry"
                raise KeyError(msg)

    def async_schedule_reload(self, entry_id: str) -> None:
        """Record that the entry is going to be reloaded."""
        self._reloads.append(entry_id)

    def reloads(self) -> list[str]:
        """Return the entry ids a reload was scheduled for."""
        return list(self._reloads)


# --- Fake YAML-config schema helper (homeassistant.helpers.config_validation) --


def config_entry_only_config_schema(
    key: str,
) -> Callable[[dict[str, object]], dict[str, object]]:
    """
    Stand-in for ``cv.config_entry_only_config_schema``: accept no YAML config.

    Core returns a probatio schema that logs an error and opens a repair issue
    when the domain is configured in YAML anyway. Only the acceptance shape
    matters here, so the validator takes ``{}`` or a bare ``{key: {}}`` and
    rejects any other document the way a schema failure would.
    """

    def validate(config: dict[str, object]) -> dict[str, object]:
        """Accept an empty config or a bare domain key, reject other YAML keys."""
        if config in ({}, {key: {}}):
            return config
        msg = f"{key}: configured in YAML is not supported, set it up in the UI"
        raise ValueError(msg)

    return validate


# --- Module injection --------------------------------------------------------


def _install_homeassistant_shim() -> None:
    """Insert the fake ``homeassistant`` package tree into ``sys.modules``."""
    names = [
        "homeassistant",
        "homeassistant.config_entries",
        "homeassistant.exceptions",
        "homeassistant.helpers",
        "homeassistant.helpers.config_validation",
        "homeassistant.helpers.storage",
        "homeassistant.websocket",
    ]
    modules = {name: ModuleType(name) for name in names}

    root = modules["homeassistant"]
    root.HomeAssistant = HomeAssistant
    root.ConfigEntry = ConfigEntry
    root.config_entries = modules["homeassistant.config_entries"]
    root.exceptions = modules["homeassistant.exceptions"]
    root.helpers = modules["homeassistant.helpers"]
    root.websocket = modules["homeassistant.websocket"]

    config_entries = modules["homeassistant.config_entries"]
    config_entries.ConfigFlow = ConfigFlow
    config_entries.ConfigEntry = ConfigEntry
    config_entries.ConfigFlowResult = ConfigFlowResult
    config_entries.ConfigAuthFailed = ConfigAuthFailedError
    config_entries.OptionsFlow = OptionsFlow
    config_entries.OptionsFlowWithReload = OptionsFlowWithReload

    exceptions = modules["homeassistant.exceptions"]
    exceptions.HomeAssistantError = HomeAssistantError
    exceptions.ConfigAuthFailed = ConfigAuthFailedError
    exceptions.ServiceValidationError = ServiceValidationError

    websocket = modules["homeassistant.websocket"]
    websocket.Command = Command
    websocket.cmd = cmd
    websocket.Connection = Connection
    websocket.ActiveConnection = Connection
    websocket.User = User
    websocket.PermissionsRequired = PermissionsRequiredError

    helpers = modules["homeassistant.helpers"]
    helpers.config_validation = modules["homeassistant.helpers.config_validation"]
    helpers.storage = modules["homeassistant.helpers.storage"]

    config_validation = modules["homeassistant.helpers.config_validation"]
    config_validation.config_entry_only_config_schema = config_entry_only_config_schema

    storage = modules["homeassistant.helpers.storage"]
    storage.Store = Store

    for name in names:
        sys.modules[name] = modules[name]


_INSTALL_STARTED = _install_homeassistant_shim()

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

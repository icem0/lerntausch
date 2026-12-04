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

Since AP15 the shim covers the config **subentry** surface and child devices,
still at real core paths: ``homeassistant.config_entries`` also exports
``ConfigSubentry`` (core's frozen record: read-only ``data``, an auto-assigned
``subentry_id`` -- a counter instead of a ULID -- plus ``subentry_type``,
``title`` and ``unique_id``) and ``ConfigSubentryFlow`` (``handler`` being the
``(entry_id, subentry_type)`` pair core sets, with the documented in-flow
``_get_entry()``/``_get_reconfigure_subentry()`` helpers and
``async_update_reload_and_abort(entry, subentry, ...)``), ``ConfigEntry`` carries
``subentries`` plus ``get_subentries_of_type``, and the fake ``hass.config_entries``
manager gained ``async_add``/``async_get_known_entry`` and
``async_add_subentry``/``async_update_subentry``/``async_remove_subentry`` (core's
public manager API, and removal takes the ``subentry_id``).
``homeassistant.helpers.device_registry`` provides ``DeviceInfo``/``ChildDeviceInfo``
with the fields core's dataclasses declare and a ``DeviceRegistry`` with
``async_get_or_create``, ``async_get_or_create_child_from_info`` and
``async_child_entries_for_config_entry``,
plus the module-level ``async_get(hass)`` and core's ``DeviceInfoError`` for the
parent-ordering rule; it hangs on the fake ``hass`` as a ``device_registry`` slot
instead of ``hass.data[DATA_REGISTRY]``, because the fake ``data`` map is typed
per-domain. Device and subentry ids are plain counters, not core's hashes/ULIDs.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from copy import deepcopy
from inspect import isawaitable
from itertools import count
from pathlib import Path
from types import MappingProxyType, ModuleType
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
        self.device_registry: DeviceRegistry | None = None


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
        self.domain: str = ""
        self.title: str = ""
        self.data: dict[str, object] = data if data is not None else {}
        self.options: dict[str, object] = dict(options) if options is not None else {}
        self.update_listeners: list[object] = []
        self.runtime_data: object = None
        self.subentries: dict[str, ConfigSubentry] = {}

    def get_subentries_of_type(self, subentry_type: str) -> list[ConfigSubentry]:
        """Return the subentries of one subentry type, in insertion order (core API)."""
        return [
            subentry
            for subentry in self.subentries.values()
            if subentry.subentry_type == subentry_type
        ]

    def add_update_listener(self, listener: object) -> object:
        """Remember an update listener, return its unlisten callback (core API)."""
        self.update_listeners.append(listener)
        return lambda: self.update_listeners.remove(listener)


class ConfigSubentry:
    """
    Core's frozen subentry record: read-only ``data`` plus ids and titles.

    Core spells this out as a frozen ``kw_only`` dataclass whose ``subentry_id``
    defaults to a fresh ULID (``config_entries.py``); a counter stands in for the
    ULID here, which only has to be unique per run. ``data`` is a
    ``MappingProxyType``, so the integration cannot mutate a stored subentry -- an
    edit goes through ``hass.config_entries.async_update_subentry``, which mirrors
    core by assigning through ``object.__setattr__``.
    """

    _SUBENTRY_IDS = count(1)

    def __init__(
        self,
        data: Mapping[str, object],
        subentry_type: str,
        title: str,
        unique_id: str | None = None,
        subentry_id: str | None = None,
    ) -> None:
        """Bind the subentry's data, type, title and its (unique) ids."""
        for name, value in (
            ("data", MappingProxyType(dict(data))),
            ("subentry_type", subentry_type),
            ("title", title),
            ("unique_id", unique_id),
            ("subentry_id", subentry_id or f"sub{next(self._SUBENTRY_IDS):04d}"),
        ):
            object.__setattr__(self, name, value)

    def __setattr__(self, name: str, value: object) -> None:
        """Refuse to write a field, the way core's frozen dataclass does."""
        msg = f"ConfigSubentry is immutable, use async_update_subentry: {name}"
        raise AttributeError(msg)


class AbortFlowError(Exception):
    """Stand-in for ``data_entry_flow.AbortFlow``, raised for a duplicate subentry."""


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


class ConfigError(HomeAssistantError):
    """Core's base of the config-entry errors (``config_entries.py``)."""


class UnknownEntryError(ConfigError):
    """Core's ``UnknownEntry``, raised for an entry id the manager does not hold."""


class UnknownSubEntryError(ConfigError):
    """Core's ``UnknownSubEntry``, raised for a subentry id an entry does not hold."""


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


class SubentryFlowResult(ConfigFlowResult, total=False):
    """
    Result of a config subentry flow step: the entry result plus ``unique_id``.

    Core's ``SubentryFlowResult`` is a ``FlowResult`` over the same keys, extended
    with ``unique_id``, which its subentry flow manager passes on as the
    ``ConfigSubentry``'s ``unique_id``.
    """

    unique_id: str | None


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


_UNCHANGED = object()


class ConfigSubentryFlow(ConfigEntryBaseFlow):
    """
    Base of a config subentry flow: add one subentry, edit one subentry.

    Core's :class:`ConfigSubentryFlow` extends ``data_entry_flow.FlowHandler`` with
    ``handler`` being the ``(entry_id, subentry_type)`` pair core's subentry flow
    manager fills, and its ``async_create_entry`` puts ``unique_id`` into the result,
    which that manager hands to ``hass.config_entries.async_add_subentry`` together
    with a fresh :class:`ConfigSubentry`. Removal has no step: core calls
    ``async_remove_subentry`` itself. ``supported_subentry_types`` reports
    ``supports_reconfigure`` from ``hasattr(handler, "async_step_reconfigure")``, so
    the shim only has to expose the two in-flow helpers used here.
    """

    handler: tuple[str, str]

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember the hass instance and start without a flow context."""
        super().__init__(hass)
        self.context: dict[str, object] = {}

    @property
    def _entry_id(self) -> str:
        """Return the config entry id this flow is bound to (core's ``handler[0]``)."""
        return self.handler[0]

    def _get_entry(self) -> ConfigEntry:
        """Return the config entry linked to the current context (core helper)."""
        return self.hass.config_entries.async_get_known_entry(self._entry_id)

    def _get_reconfigure_subentry(self) -> ConfigSubentry:
        """Return the subentry core put into this flow's context (core helper)."""
        entry = self.hass.config_entries.async_get_known_entry(self._entry_id)
        subentry_id = self.context["subentry_id"]
        if subentry_id not in entry.subentries:
            raise UnknownSubEntryError(subentry_id)
        return entry.subentries[subentry_id]

    def async_create_entry(self, **fields: object) -> dict[str, object]:
        """Describe a finished subentry flow, carrying its ``unique_id``."""
        return {"type": "create_entry", **fields}

    def async_update_reload_and_abort(
        self,
        entry: ConfigEntry,
        subentry: ConfigSubentry,
        **changes: object,
    ) -> dict[str, object]:
        """Apply the subentry change through core's manager, then abort with a reload."""
        self.hass.config_entries.async_update_subentry(entry, subentry, **changes)
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return {"type": "abort", "reason": str(changes.get("reason", "reconfigure_successful"))}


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
    :class:`OptionsFlowWithReload` relies on instead of an update listener. Since
    AP15 the manager also holds the subentry API core exposes on it --
    ``async_add_subentry``/``async_update_subentry``/``async_remove_subentry`` (removal
    keyed by the ``subentry_id``, not by the record) plus ``async_add`` and
    ``async_get_known_entry``, which the in-flow ``_get_entry()`` resolves through,
    plus ``async_get_entry`` that the registry resolves an owning entry through.
    """

    def __init__(self) -> None:
        """Start with no reload scheduled and no entry handed over."""
        self._reloads: list[str] = []
        self._known: dict[str, ConfigEntry] = {}

    async def async_add(self, entry: ConfigEntry) -> None:
        """Remember an entry (core additionally sets it up, which the shim skips)."""
        self._known[entry.entry_id] = entry

    def async_get_entry(self, entry_id: str) -> ConfigEntry | None:
        """Return a remembered entry or ``None`` (core API)."""
        return self._known.get(entry_id)

    def async_get_known_entry(self, entry_id: str) -> ConfigEntry:
        """Return a remembered entry, raising ``UnknownEntry`` when there is none."""
        if (entry := self._known.get(entry_id)) is None:
            raise UnknownEntryError(entry_id)
        return entry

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

    def _raise_if_subentry_unique_id_exists(
        self,
        entry: ConfigEntry,
        unique_id: object,
    ) -> None:
        """Refuse a second subentry carrying the same ``unique_id`` (core helper)."""
        for existing in entry.subentries.values():
            if existing.unique_id is not None and existing.unique_id == unique_id:
                msg = f"Subentry unique_id {unique_id!r} is already added"
                raise AbortFlowError(msg)

    def async_add_subentry(
        self,
        entry: ConfigEntry,
        subentry: ConfigSubentry,
    ) -> bool:
        """Add a subentry to an entry, refusing a duplicate ``unique_id`` (core API)."""
        self._raise_if_subentry_unique_id_exists(entry, subentry.unique_id)
        entry.subentries = entry.subentries | {subentry.subentry_id: subentry}
        return True

    def async_remove_subentry(
        self,
        entry: ConfigEntry,
        subentry_id: str,
    ) -> bool:
        """Drop a subentry by its ``subentry_id`` (core API)."""
        subentries = dict(entry.subentries)
        try:
            subentries.pop(subentry_id)
        except KeyError as err:
            raise UnknownSubEntryError from err
        entry.subentries = subentries
        return True

    def async_update_subentry(
        self,
        entry: ConfigEntry,
        subentry: ConfigSubentry,
        *,
        data: object = _UNCHANGED,
        title: object = _UNCHANGED,
        unique_id: object = _UNCHANGED,
    ) -> bool:
        """Write the changed fields of a subentry, as core assigns them (core API)."""
        if subentry.subentry_id not in entry.subentries:
            raise UnknownSubEntryError(subentry.subentry_id)
        changed = False
        if unique_id is not _UNCHANGED and subentry.unique_id != unique_id:
            self._raise_if_subentry_unique_id_exists(entry, unique_id)
            changed = True
            object.__setattr__(subentry, "unique_id", unique_id)
        if title is not _UNCHANGED and subentry.title != title:
            changed = True
            object.__setattr__(subentry, "title", title)
        if data is not _UNCHANGED and dict(subentry.data) != data:
            changed = True
            object.__setattr__(subentry, "data", MappingProxyType(dict(data)))
        return changed

    def async_schedule_reload(self, entry_id: str) -> None:
        """Record that the entry is going to be reloaded."""
        self._reloads.append(entry_id)

    def reloads(self) -> list[str]:
        """Return the entry ids a reload was scheduled for."""
        return list(self._reloads)


# --- Fake device registry (homeassistant.helpers.device_registry) -------------


class DeviceInfoError(HomeAssistantError):
    """Core's error for invalid device info, formatted with the same message shape."""

    def __init__(self, domain: str, device_info: object, message: str) -> None:
        """Bind the domain, the offending device info and the reason."""
        super().__init__(
            f"Invalid device info {device_info} for '{domain}' config entry: {message}"
        )
        self.device_info = device_info
        self.domain = domain


class DeviceInfo:
    """Stand-in for core's ``DeviceInfo``: what identifies a plain device."""

    def __init__(self, *, identifiers: set[tuple[str, str]], name: str = "") -> None:
        """Bind the identifying pairs and the display name."""
        self.identifiers = identifiers
        self.name = name


class ChildDeviceInfo:
    """
    Core's ``ChildDeviceInfo``: identifiers plus the parent device id.

    Core's docstring pins the rules :meth:`DeviceRegistry.async_get_or_create_child_from_info`
    enforces: "The parent is referenced by its device id, must already be registered
    by the same config entry, and must belong to the same config subentry."
    """

    def __init__(
        self,
        *,
        identifiers: set[tuple[str, str]],
        name: str = "",
        parent_device_id: str,
    ) -> None:
        """Bind the identifying pairs, the display name and the parent device."""
        self.identifiers = identifiers
        self.name = name
        self.parent_device_id = parent_device_id


class DeviceEntry:
    """A registered device: the fields the registry hands back."""

    def __init__(
        self,
        device_id: str,
        config_entry_id: str,
        identifiers: set[tuple[str, str]],
        name: str,
    ) -> None:
        """Bind the device id, its owning entry and its identifiers."""
        self.id = device_id
        self.name = name
        self.identifiers = identifiers
        self.config_entry_id = config_entry_id
        self.config_subentry_id: str | None = None


class ChildDeviceEntry:
    """A registered child device: the parent link plus the device fields."""

    def __init__(
        self,
        device_id: str,
        config_entry_id: str,
        identifiers: set[tuple[str, str]],
        name: str,
        parent_device_id: str,
    ) -> None:
        """Bind the child device to its parent device and owning entry."""
        self.id = device_id
        self.name = name
        self.identifiers = identifiers
        self.config_entry_id = config_entry_id
        self.config_subentry_id: str | None = None
        self.parent_device_id = parent_device_id


class DeviceRegistry:
    """
    Stand-in for core's ``DeviceRegistry``: main devices and child devices.

    Only the creation path is modelled, since that is all AP15 needs:
    ``async_get_or_create`` is idempotent per identifier set within a config entry,
    and ``async_get_or_create_child_from_info`` keeps core's three rejections --
    no identifier, an unregistered parent (the parent must be created first) and a
    parent from another config entry or config subentry. Device ids are counters.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the registry to a hass instance and start without devices."""
        self.hass = hass
        self._devices: dict[str, DeviceEntry] = {}
        self._child_devices: dict[str, ChildDeviceEntry] = {}
        self._ids = count(1)

    def _owner(self, config_entry_id: str) -> str:
        """Return the domain of the owning entry, empty when the shim does not know it."""
        entry = self.hass.config_entries.async_get_entry(config_entry_id)
        return entry.domain if entry is not None else ""

    def async_get(self, device_id: str) -> DeviceEntry | ChildDeviceEntry | None:
        """Return a registered device or child device by its id (core API)."""
        return self._devices.get(device_id) or self._child_devices.get(device_id)

    def async_get_or_create(
        self,
        *,
        config_entry_id: str,
        identifiers: set[tuple[str, str]],
        name: str = "",
    ) -> DeviceEntry:
        """Return the device for these identifiers, creating it when unknown."""
        if not identifiers:
            msg = "a device must have at least one identifier"
            raise DeviceInfoError(self._owner(config_entry_id), DeviceInfo(), msg)
        found = next(
            (
                device
                for device in self._devices.values()
                if device.config_entry_id == config_entry_id and device.identifiers & identifiers
            ),
            None,
        )
        if found is not None:
            return found
        device = DeviceEntry(f"dev{next(self._ids):04d}", config_entry_id, identifiers, name)
        self._devices[device.id] = device
        return device

    def async_get_or_create_child_from_info(
        self,
        *,
        config_entry_id: str,
        device_info: ChildDeviceInfo,
        config_subentry_id: str | None = None,
    ) -> ChildDeviceEntry:
        """Return the child device for these identifiers, creating it when unknown."""
        domain = self._owner(config_entry_id)
        if not device_info.identifiers:
            msg = "a child device must have at least one identifier"
            raise DeviceInfoError(domain, device_info, msg)
        parent = self._devices.get(device_info.parent_device_id)
        if parent is None:
            msg = (
                f"parent_device_id {device_info.parent_device_id} is not a registered "
                "device id; the parent device must be created before its child devices"
            )
            raise DeviceInfoError(domain, device_info, msg)
        if parent.config_entry_id != config_entry_id:
            msg = (
                "a child device must belong to the same config entry as its "
                f"parent device {parent.id}"
            )
            raise DeviceInfoError(domain, device_info, msg)
        if config_subentry_id != parent.config_subentry_id:
            msg = (
                "a child device must belong to the same config subentry as its "
                f"parent device {parent.id}"
            )
            raise DeviceInfoError(domain, device_info, msg)
        found = next(
            (
                child
                for child in self._child_devices.values()
                if child.config_entry_id == config_entry_id
                and child.identifiers & device_info.identifiers
            ),
            None,
        )
        if found is not None:
            return found
        child = ChildDeviceEntry(
            f"dev{next(self._ids):04d}",
            config_entry_id,
            set(device_info.identifiers),
            device_info.name,
            parent.id,
        )
        self._child_devices[child.id] = child
        return child


def async_get_device_registry(hass: HomeAssistant) -> DeviceRegistry:
    """
    Stand-in for the module-level ``device_registry.async_get(hass)``.

    Core returns the registry it put on ``hass.data[DATA_REGISTRY]`` during its own
    ``async_setup`` and raises ``RuntimeError`` when that is missing. The fake
    ``hass.data`` map is typed per domain, so the shim keeps the registry on a
    ``device_registry`` slot and installs it on first access instead.
    """
    registry = getattr(hass, "device_registry", None)
    if registry is None:
        registry = DeviceRegistry(hass)
        hass.device_registry = registry
    return registry


def async_child_entries_for_config_entry(
    registry: DeviceRegistry,
    config_entry_id: str,
) -> list[ChildDeviceEntry]:
    """Return the child device entries of one config entry (core helper)."""
    return [
        child
        for child in registry._child_devices.values()  # noqa: SLF001
        if child.config_entry_id == config_entry_id
    ]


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
        "homeassistant.helpers.device_registry",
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
    config_entries.ConfigSubentry = ConfigSubentry
    config_entries.ConfigSubentryFlow = ConfigSubentryFlow
    config_entries.SubentryFlowResult = SubentryFlowResult
    config_entries.OptionsFlow = OptionsFlow
    config_entries.OptionsFlowWithReload = OptionsFlowWithReload
    config_entries.UnknownEntry = UnknownEntryError
    config_entries.UnknownSubEntry = UnknownSubEntryError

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
    helpers.device_registry = modules["homeassistant.helpers.device_registry"]
    helpers.storage = modules["homeassistant.helpers.storage"]

    config_validation = modules["homeassistant.helpers.config_validation"]
    config_validation.config_entry_only_config_schema = config_entry_only_config_schema

    devices = modules["homeassistant.helpers.device_registry"]
    devices.DeviceInfo = DeviceInfo
    devices.ChildDeviceInfo = ChildDeviceInfo
    devices.DeviceEntry = DeviceEntry
    devices.ChildDeviceEntry = ChildDeviceEntry
    devices.DeviceRegistry = DeviceRegistry
    devices.DeviceInfoError = DeviceInfoError
    devices.async_get = async_get_device_registry
    devices.async_child_entries_for_config_entry = async_child_entries_for_config_entry

    storage = modules["homeassistant.helpers.storage"]
    storage.Store = Store

    for name in names:
        sys.modules[name] = modules[name]


_INSTALL_STARTED = _install_homeassistant_shim()

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

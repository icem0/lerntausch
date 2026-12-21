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
(``HomeAssistantError``, ``ConfigEntryAuthFailed``, ``ServiceValidationError``) and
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

Since AP17 the shim drives core's **entity chain**: ``homeassistant.helpers.entity``
(``Entity`` plus ``SensorEntity``/``NumberEntity``/``ButtonEntity`` and the
``AddConfigEntryEntitiesCallback``/``AddEntitiesCallback`` protocols),
``homeassistant.helpers.entity_registry`` (``EntityRegistry.async_get_or_create``
keeping ``config_entry_id``/``config_subentry_id``/``device_id``/``translation_key``
per record), ``helpers.entity_platform`` (``_async_schedule_add_entities_for_entry``
and ``async_add_entities``, which *refuses* an unknown ``config_subentry_id``),
``helpers.entity_component`` (``EntityComponent`` plus core's ``Integration``),
``homeassistant.components.{sensor,number,button}`` (those bases),
``homeassistant.components.persistent_notification`` (``async_create``/``async_dismiss``
as ``@callback`` and core's ``dict[str, Notification]`` keyed by ``notification_id``)
and ``hass.states`` (``State``/``StateMachine``, the record an entity writes).
``hass.config_entries`` gained ``async_forward_entry_setups`` and core's raising
``async_unload_platforms_or_raise`` -- a failing unload raises rather than returning
``False`` -- and ``homeassistant.exceptions`` ``ConfigEntryError``. One
``EntityComponent`` per domain is cached on an ``entity_components()`` slot of the fake
``hass``, because core caches it inside its ``loader.Integration`` and the fake ``data``
map is typed per domain; ``EntityComponent.entities_for_entry`` is a shim convenience
core has no equivalent of (an integration keeps its own objects instead).
Simplifications, recorded in ``docs/STATUS.md``: an entity's object-id base is its
*translation key* rather than core's translated full name, entities are added
synchronously rather than as tasks, and unloading a config entry forgets its entities
outright instead of keeping core's orphaned ones.

Since AP32 the shim's **websocket dispatcher validates the message** the way
core does: the ``cmd`` decorator builds the command's schema the way core's
``websocket_command`` does (``components/websocket_api/decorators.py``:152
extends ``messages.BASE_COMMAND_MESSAGE_SCHEMA``, which requires the message
``id`` and rejects unknown keys -- ``probatio``'s default ``PREVENT_EXTRA``),
and the dispatcher hands the handler the **validated** message
(``components/websocket_api/connection.py``:325). A message with a field the
command does not declare is therefore refused with ``probatio.Invalid`` -- the
exception core reports as ``invalid_format`` -- instead of reaching the
handler. Before AP32 the shim only checked that the required keys were
present, so the whole suite ran a protocol that real Home Assistant rejects
(shim honesty, WORKINGPLAN §5 rule 3).

The shim also knows **what a service answers with**. Core keeps a flag on every
registered service (``Service.supports_response``, ``core.py``:2650) and reads
it before the handler runs (``core.py``:2964-2987): a caller may only ask for
the response of a service that supports one, and a service that supports
nothing but the response refuses a call that does not ask for it. The
``homeassistant.core`` module of the shim therefore exports core's
``SupportsResponse``, the registry carries the flag, and ``async_call`` refuses
what core refuses. Without it the export of **AP22** -- the document is the
response of the service call -- looked like it worked while real Home
Assistant never handed the document to the caller.
"""

from __future__ import annotations

import asyncio
import functools
import importlib
import json
import sys
from collections.abc import Iterable, Mapping
from copy import copy, deepcopy
from datetime import UTC, datetime, tzinfo
from enum import Enum, StrEnum
from inspect import isawaitable
from itertools import count
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import TYPE_CHECKING, Any, Protocol, TypedDict

import probatio
from selector_shim import (
    BooleanSelector,
    BooleanSelectorConfig,
    ConfigEntrySelector,
    ConfigEntrySelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    Selector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

__all__: list[str] = []

# The repository root: the config directory a fake run reads integration folders
# from, so ``hass.config.path("custom_components/<domain>/...")`` finds the JS a
# build shipped inside the integration folder (the shipping precedents' call).
_REPO_ROOT = Path(__file__).resolve().parents[2]

# --- Fake Home Assistant objects (exposed through the injected modules). -----


class _FakeConfig:
    """``hass.config`` stand-in: the config directory core's ``path()`` joins onto."""

    def __init__(self, config_dir: Path = _REPO_ROOT) -> None:
        """Bind the config directory this run reads integration folders from."""
        self.config_dir: str = str(config_dir)
        # Core's ``hass.config.language`` (Settings > System > General).
        self.language: str = "en"

    def path(self, *path: str) -> str:
        """
        Join onto the config directory (core's ``hass.config.path``).

        This is how the shipping precedents find the folder their JS was built
        into (``docs/dashboard_integration.md`` §3: ``bergfex`` and browser_mod
        call ``hass.config.path(f"custom_components/{DOMAIN}/...")``).
        """
        return str(Path(self.config_dir).joinpath(*path))


class _FakeEventBus:
    """
    ``hass.bus`` stand-in: one-shot listeners and firing an event.

    ``async_listen_once`` is core's ``@callback`` method, which registers the
    listener straight away and returns the unsubscribe callback -- which is why
    the shipping precedents call it without awaiting it. ``async_listen`` is
    core's permanent variant of it (``EventBus.async_listen``): the listener
    stays, and every event of that name reaches it.

    ``async_fire`` is core's shape since **AP61**: a ``@callback`` that runs the
    listeners right away and returns nothing (``EventBus.async_fire``,
    ``core.py``:1090). A listener that is a coroutine function becomes a task of
    the running loop, the way core's ``async_run_hass_job`` schedules it -- so
    the caller lets it run with one ``await asyncio.sleep(0)``. The data core
    hands a listener is the mapping it was given plus the ``event_type`` core
    adds to it.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the bus to a ``hass`` instance and start without listeners (core's shape)."""
        self.hass = hass
        self._once: dict[str, list[object]] = {}
        self._all: dict[str, list[object]] = {}

    def async_listen_once(self, event_name: str, callback: object) -> object:
        """Remember a one-shot listener, return its unsubscribe callback."""
        listeners = self._once.setdefault(event_name, [])
        listeners.append(callback)

        def unsubscribe() -> None:
            """Stop listening to this one callback."""
            listeners.remove(callback)

        return unsubscribe

    def async_listen(self, event_name: str, callback: object) -> object:
        """Remember a listener for every event of that name (core's shape)."""
        listeners = self._all.setdefault(event_name, [])
        listeners.append(callback)

        def unsubscribe() -> None:
            """Stop listening to this one callback."""
            listeners.remove(callback)

        return unsubscribe

    def async_fire(
        self,
        event_name: str,
        event_data: Mapping[str, Any] | None = None,
    ) -> None:
        """Hand the event data to every listener of that event, once."""
        data: dict[str, Any] = dict(event_data or {})
        data["event_type"] = event_name
        callbacks = [*self._all.get(event_name, []), *self._once.pop(event_name, [])]
        for callback in callbacks:
            result = callback(data)  # type: ignore[operator]
            if isawaitable(result):
                asyncio.get_running_loop().create_task(result)


class _FakeHTTP:
    """
    ``hass.http`` stand-in: the one static-path registration core offers.

    Core's :meth:`HomeAssistantHTTP.async_register_static_paths` creates the
    aiohttp resources in a thread and registers one route per
    :class:`StaticPathConfig` (``components/http/server.py``) -- and it is all
    there is: core has no API to unregister a path, which is what the
    precedents' asset snapshot works around (``docs/dashboard_integration.md``
    §3). Registering one URL path a second time fails the way aiohttp does it,
    by reusing the resource of that path and raising
    ``RuntimeError("Added route will never be executed, ...")``, so the
    precedents' ``except RuntimeError`` is the guard that catches it.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the server to a ``hass`` instance and start without paths."""
        self.hass = hass
        self.static_paths: dict[str, StaticPathConfig] = {}

    async def async_register_static_paths(self, configs: Iterable[StaticPathConfig]) -> None:
        """Remember one served path per ``StaticPathConfig``, reject a re-add."""
        for config in configs:
            if config.url_path in self.static_paths:
                raise RuntimeError(
                    "Added route will never be executed, "
                    "method GET is already registered"
                )
            self.static_paths[config.url_path] = config


class HomeAssistant:
    """Minimal ``hass`` stand-in with the maps the integration touches."""

    def __init__(self, config_dir: str | None = None) -> None:
        """
        Bind a config directory, then the maps and services core wires up.

        Core's constructor takes the config directory and hangs ``bus``,
        ``services``, ``states`` and ``config`` on it -- which is how the
        precedents resolve a ``custom_components/...`` path out of it -- and the
        config directory is what decides which frontend assets the run ships.
        Without one the shim uses this repository, i.e. the folder as the build
        left it.
        """
        self.data: dict[str, dict[str, object]] = {}
        self._storage: dict[str, object] = {}
        self.frontend_changes: list[tuple[str, str]] = []
        self.config = _FakeConfig(
            Path(config_dir) if config_dir is not None else _REPO_ROOT
        )
        self.bus = _FakeEventBus(self)
        # Core sets the frontend integration up before any custom integration runs,
        # and that is what puts the module-URL manager on ``hass.data`` the
        # ``add_extra_js_url``/``remove_extra_js_url`` pair adds to. The shim has
        # no component-setup order, so its constructor runs it here.
        async_setup_frontend(self, {})
        self.http = _FakeHTTP(self)
        self.config_entries = _FakeConfigEntries(self)
        self.services = _FakeServices(self)
        self.websocket = _FakeWebSocket()
        self.device_registry: DeviceRegistry | None = None
        self.entity_registry: EntityRegistry | None = None
        self.states = StateMachine(self)
        self._components: dict[str, EntityComponent] = {}
        self._installed_integrations: dict[str, str | None] = {}
        self.auth = _FakeAuth(self)
        # **AP76**: the listeners of ``async_track_state_change_event``.
        self._state_listeners: list[tuple[set[str], object]] = []
        # The targets of ``helpers.dispatcher``, keyed by signal.
        self._dispatcher: dict[str, list[Callable[..., object]]] = {}

    async def async_add_executor_job(
        self,
        target: Callable[..., object],
        *args: object,
    ) -> object:
        """
        Run a job the way core's method does (``core.py``: a thread-pool future).

        The shim has no event loop and no pool, so it runs the callable straight
        away and hands back an already-finished awaitable: the call shape the
        integration uses, ``await hass.async_add_executor_job(work, arg)``, is the
        same one core offers -- and the same one core's own
        :meth:`HomeAssistantHTTP.async_register_static_paths` wraps its file work
        in.
        """
        return target(*args)

    def async_create_task(
        self,
        target: Coroutine[Any, Any, object],
        name: str | None = None,
        eager_start: bool = True,
    ) -> asyncio.Task[object]:
        """
        Run a coroutine as a task, the way core's method does (``core.py``).

        Core's ``HomeAssistant.async_create_task`` schedules the coroutine on the
        run's loop and returns the task; the shim does the same, so the code
        that fires a task from a callback (**AP76**'s state-change listener) is
        exercised the way core exercises it. A coroutine that returns a value
        instead of awaiting is run straight away.
        """
        return asyncio.get_running_loop().create_task(target, name=name)

    def _track_state_change(
        self,
        entity_ids: str | list[str],
        action: object,
    ) -> Callable[[], None]:
        """
        Keep one state-change listener (shim internals, not a core API).

        Core has **no** ``HomeAssistant.async_track_state_change_event`` method:
        the public API is the *function*
        :func:`homeassistant.helpers.event.async_track_state_change_event`
        (``helpers/event.py``:198), which the shim's module of the same name
        routes here. Before 0.7.2 the shim offered the method, the bridge
        called it, and every test was green while real core raised an
        ``AttributeError``.
        """
        wanted = {entity_ids} if isinstance(entity_ids, str) else set(entity_ids)
        entry = (wanted, action)
        self._state_listeners.append(entry)

        def remove() -> None:
            """Stop listening to the state changes of these entities."""
            if entry in self._state_listeners:
                self._state_listeners.remove(entry)

        return remove

    def _fire_state_change(
        self,
        entity_id: str,
        old_state: State | None,
        new_state: State | None,
    ) -> None:
        """Hand one state change to the listeners of that entity."""
        for wanted, action in list(self._state_listeners):
            if entity_id not in wanted:
                continue
            event = Event(
                "state_changed",
                {"entity_id": entity_id, "old_state": old_state, "new_state": new_state},
            )
            result = action(event)  # type: ignore[operator]
            if isawaitable(result):
                asyncio.get_running_loop().create_task(result)

    def tracked_state_changes(self) -> int:
        """
        Return how many state-change listeners this run holds (shim helper).

        Core has no such counter, but a test that watches the **AP76** bridge
        needs to see that its listener is gone again after the unload.
        """
        return len(self._state_listeners)

    def entity_components(self) -> dict[str, EntityComponent]:
        """
        Return this run's entity component per platform domain (the shim's loader).

        Core keeps a component inside its :class:`loader.Integration`, which the
        forward path resolves once per domain and run -- which is what lets an
        unload find the platforms a setup created. The fake ``data`` map is typed
        per domain and is not that, so the cache sits on the fake ``hass`` itself.
        """
        return self._components

    def installed_integrations(self) -> dict[str, str | None]:
        """
        Return the manifest version per installed domain (the shim's loader).

        Core resolves an integration through its loader, which reads the
        ``manifest.json`` of the installed custom component and hands out the
        release it names there (``Integration.version``). The shim cannot read
        a manifest that is not in this repository, so a test says which release
        is installed: ``hass.installed_integrations()["choreops"] = "1.5.2"``.

        A domain that is **not** in the map is not installed at all -- core's
        loader raises ``IntegrationNotFound`` for it. A domain in the map with
        the value ``None`` is installed but names no version in its manifest.
        """
        return self._installed_integrations


class ConfigEntryState(Enum):
    """Core's ``config_entries.ConfigEntryState``, the values the integration reads."""

    LOADED = "loaded"
    SETUP_IN_PROGRESS = "setup_in_progress"
    NOT_LOADED = "not_loaded"


class ConfigEntry:
    """
    Minimal config-entry record: an id, data/options maps and ``runtime_data``.

    Core's own record carries a ``version`` and a ``minor_version`` there, but
    those are the **config entry's own schema version** (the numbers
    ``async_migrate`` compares) -- *not* the release of the integration that
    created the entry. The **AP77** version floor therefore does not read them:
    it reads the release of the installed ChoreOps out of its manifest, the
    way core's loader hands it out.
    """

    def __init__(
        self,
        entry_id: str,
        data: Mapping[str, object] | None = None,
        options: Mapping[str, object] | None = None,
    ) -> None:
        """Bind an entry id to its data and options maps, clear the runtime slot."""
        self.entry_id = entry_id
        self.domain: str = ""
        self.title: str = ""
        # Core's ``ConfigEntryState``; an entry of the shim counts as set up.
        # Its ``value`` is the text core's enum carries (``"loaded"``).
        self.state: ConfigEntryState = ConfigEntryState.LOADED
        # Core hands integration code read-only mappings, never the live dict.
        self.data: Mapping[str, object] = MappingProxyType(dict(data or {}))
        self.options: Mapping[str, object] = MappingProxyType(dict(options or {}))
        self.update_listeners: list[object] = []
        self.runtime_data: object = None
        self.subentries: dict[str, ConfigSubentry] = {}
        self._on_unload: list[object] = []

    def async_on_unload(self, func: object) -> None:
        """
        Remember a function to call when the entry is unloaded (core API).

        Core's ``ConfigEntry.async_on_unload`` collects the callbacks and runs
        them after the integration unloaded -- awaiting a coroutine function.
        The shim does the same, so the **AP76** bridge really stops watching
        when the entry goes away.
        """
        self._on_unload.append(func)

    async def _async_process_on_unload(self) -> None:
        """Run the unload callbacks, awaiting the coroutine ones."""
        while self._on_unload:
            job = self._on_unload.pop()
            result = job()  # type: ignore[operator]
            if isawaitable(result):
                await result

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

    async def async_setup(self, hass: HomeAssistant, *, integration: Integration) -> None:
        """
        Set this entry up through an integration's component (core's forward path).

        :meth:`hass.config_entries.async_forward_entry_setups` ends here
        (``config_entries.py``:3060 ``entry.async_setup(self.hass, integration=...)``),
        where the integration is the *target domain's* -- ``sensor``, not
        ``lerntausch``. Core's ``ConfigEntryState`` bookkeeping and the entry's
        ``setup_lock``, which make a forward that was not awaited visible, are not
        modelled.
        """
        component = await integration.async_get_component()
        await component.async_setup_entry(self)

    async def async_unload(self, hass: HomeAssistant, *, integration: Integration) -> bool:
        """Unload through the component, then forget this entry's entities."""
        component = await integration.async_get_component()
        if not await component.async_unload_entry(self):
            return False
        await self._async_process_on_unload()
        async_get_entity_registry(hass).async_clear_config_entry(self.entry_id)
        return True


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
        #: The delay of every write: ``0`` for an immediate one.
        self.saves: list[float] = []

    async def async_load(self) -> object:
        """Return a fresh copy of the stored document, or ``None``."""
        return deepcopy(self._hass._storage.get(self._key))

    async def async_save(self, data: object) -> None:
        """Store a deep copy of ``data`` under the store key."""
        self._hass._storage[self._key] = deepcopy(data)
        self.saves.append(0)

    def async_delay_save(self, data_func: Callable[[], object], delay: float = 0) -> None:
        """
        Core's delayed write, written at once here; the delay is recorded.

        Core keeps the document on the instance until the delay passed (and
        answers ``async_load`` with it); the shim writes it immediately, so a
        test sees the same document, and :attr:`saves` tells the two apart.
        """
        self._hass._storage[self._key] = deepcopy(data_func())
        self.saves.append(delay)


class HomeAssistantError(Exception):
    """Base of the core error types the integration raises (``homeassistant.exceptions``)."""

    def __init__(
        self,
        *args: object,
        translation_domain: str | None = None,
        translation_key: str | None = None,
        translation_placeholders: dict[str, str] | None = None,
    ) -> None:
        """Keep core's translation keywords next to the plain message."""
        super().__init__(*args)
        self.translation_domain = translation_domain
        self.translation_key = translation_key
        self.translation_placeholders = translation_placeholders


class ConfigError(HomeAssistantError):
    """Core's base of the config-entry errors (``config_entries.py``)."""


class UnknownEntryError(ConfigError):
    """Core's ``UnknownEntry``, raised for an entry id the manager does not hold."""


class UnknownSubEntryError(ConfigError):
    """Core's ``UnknownSubEntry``, raised for a subentry id an entry does not hold."""


class ConfigEntryError(ConfigError):
    """Core's ``ConfigEntryError``: an entry that cannot be set up (AP17 platforms)."""


class ConfigEntryAuthFailedError(HomeAssistantError):
    """Raised by a config flow when submitted input cannot create an entry."""


class ServiceValidationError(HomeAssistantError):
    """Raised by a service/action when user-supplied call data is invalid."""


class UnauthorizedError(HomeAssistantError):
    """Core's ``homeassistant.exceptions.Unauthorized`` (AP11 rights gate)."""


class LoaderError(Exception):
    """Core's ``loader.LoaderError``: the base of the loader's failures."""


class IntegrationNotFoundError(LoaderError):
    """
    Core's ``loader.IntegrationNotFound``: the domain is not installed.

    Core's own class derives from ``LoaderError`` (not from ``HomeAssistantError``)
    and carries the domain it did not find.
    """

    def __init__(self, domain: str) -> None:
        """Bind the domain that was not found, as core's message does."""
        super().__init__(f"Integration '{domain}' not found.")
        self.domain = domain


# Core's base schema for every websocket message
# (``components/websocket_api/messages.py``:31): it requires the ``id`` of the
# message and -- because ``probatio``'s default ``PREVENT_EXTRA`` is not
# overridden -- **rejects unknown keys**. Core's ``cv.positive_int`` is
# ``probatio.All(probatio.Coerce(int), probatio.NonNegative())``
# (``helpers/config_validation.py``:180), which the shim mirrors.
_BASE_COMMAND_MESSAGE_SCHEMA = probatio.Schema(
    {probatio.Required("id"): probatio.All(probatio.Coerce(int), probatio.NonNegative())},
)


class _FakeWebSocket:
    """
    Minimal ``hass.websocket`` stand-in: register commands and dispatch messages.

    ``async_register_command`` records the decorated **handler function** (the
    ``cmd`` decorator attaches the command type and the message schema to it),
    and ``async_handle_message`` finds the command whose type matches the
    message, **validates the message against that command's schema** and awaits
    its handler -- in core's call order, ``func(hass, connection, msg)``
    (``components/websocket_api/decorators.py``:26).

    The validation is core's, not a convenience: core validates every message
    before the handler sees it (``components/websocket_api/connection.py``:325
    calls ``schema(msg)``) and hands the handler the **validated** message. The
    shim does the same, so a protocol the real core would refuse -- an unknown
    field, a missing ``id``, a wrong type -- cannot pass here (AP32, shim
    honesty: WORKINGPLAN §5 rule 3).
    """

    def __init__(self) -> None:
        """Start with an empty command registry."""
        self._commands: list[object] = []

    def async_register_command(self, command: object) -> None:
        """Remember a registered websocket command."""
        self._commands.append(command)

    async def async_handle_message(
        self,
        hass: HomeAssistant,
        msg: dict[str, object],
        connection: Connection,
    ) -> object:
        """
        Validate ``msg`` against the command's schema, then run its handler.

        Core calls a websocket handler as ``func(hass, connection, msg)``
        (``components/websocket_api/decorators.py``:26), so the shim calls it in
        that order too -- a handler that takes ``(hass, msg, connection)`` would
        get the connection as the message and die in real Home Assistant. The
        message is validated first (``schema(msg)``, core's
        ``connection.py``:325) and the **validated** message is handed over, so
        a field the command does not declare is refused with
        ``probatio.Invalid`` -- the exception core reports as ``invalid_format``
        -- instead of reaching the handler.
        """
        message_type = msg.get("type")
        for command in self._commands:
            if command.command_type == message_type:
                validated = command.schema(msg)
                await command(hass, connection, validated)
                if validated.get("id") not in connection.answered_ids:
                    error = (
                        f"websocket: {message_type!r} never answered -- core would "
                        "leave the caller waiting (no connection.send_result)"
                    )
                    raise AssertionError(error)
                return connection.result
        msg = f"websocket: no command registered for {message_type!r}"
        raise KeyError(msg)


class Command:
    """A registered websocket command: a type, its schema and a handler."""

    def __init__(
        self,
        command_type: str,
        required_keys: tuple[str, ...],
        handler: object,
        schema: probatio.Schema,
    ) -> None:
        """Bind the command type, required message keys, the schema and the handler."""
        self.command_type = command_type
        self.required_keys = required_keys
        self.schema = schema
        self.async_handle_message = handler


class _FakeAuth:
    """
    Core's ``homeassistant.auth.auth.Auth``: the account list, nothing more.

    Core's real ``Auth`` carries the credential providers and the store; the
    integration only asks it two questions -- *which accounts exist?* (so that a
    typed Home Assistant user id can be checked against the real list, see
    :func:`custom_components.lerntausch.entities_lookup.user_id_is_known`) and
    *which account is this one?* (so that the service path can resolve the role
    of the caller, AP31). ``async_get_users`` and ``async_get_user`` are core's
    public accessors (``auth/__init__.py``:238 and ``:242``) and are coroutines
    there, so they are ones here.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the auth stand-in to its hass and start without accounts."""
        self.hass = hass
        self.users: list[User] = []

    def async_add_user(self, user: User) -> User:
        """Register one account (the shim's way to fill the list)."""
        self.users.append(user)
        return user

    async def async_get_users(self) -> list[User]:
        """Return the registered accounts (core's accessor, same name and shape)."""
        return list(self.users)

    async def async_get_user(self, user_id: str) -> User | None:
        """Return the account of that id, or ``None`` (core's accessor)."""
        return next((user for user in self.users if user.id == user_id), None)


class User:
    """Fake core ``User`` record: what a connection's authenticated ``user`` is."""

    def __init__(
        self,
        uid: str,
        *,
        name: str = "",
        is_admin: bool = False,
        is_owner: bool = False,
        is_active: bool = True,
    ) -> None:
        """
        Bind the attributes the rights model reads (core ``User`` shape).

        Core's ``User`` (``auth/models.py``) carries ``is_active`` -- not
        ``active`` -- and derives ``is_admin`` from the admin group, so the shim
        names the fields the same way.
        """
        self.id = uid
        self.name = name
        self.is_admin = is_admin
        self.is_owner = is_owner
        self.is_active = is_active


class Connection:
    """
    A fake websocket connection: it carries the authenticated core ``User``.

    Core's ``ActiveConnection`` has a ``subscriptions`` map (its own
    subscriptions); an empty map means the browser hung up. The shim carries it
    too, so the code that prunes the subscription registry can be tested.
    """

    def __init__(self, user: User | None = None) -> None:
        """Bind the authenticated user record (rights never come from ``msg``)."""
        self.user = user
        self.result: object = None
        self.events: list[object] = []
        # The ids of the commands answered with ``send_result``.
        self.answered_ids: list[object] = []
        # A connection that subscribed counts as open: core's map holds its
        # subscriptions, and an empty map means the browser hung up. The shim
        # starts with one entry, so a fresh connection behaves like a browser
        # that is connected.
        self.subscriptions: dict[str, object] = {"lerntausch/state": object()}

    def send_message(self, payload: object) -> None:
        """Deliver one JSON message to the connection (core's method name)."""
        self.events.append(payload)

    def send_result_message(self, payload: object) -> None:
        """Record the command acknowledgement on the connection."""
        self.result = payload

    def send_result(self, msg_id: object, result: object = None) -> None:
        """
        Answer the command ``msg_id`` with ``result`` (core's method).

        This is the **only** way a command answers in core: the value a handler
        returns is discarded by ``async_response``. The shim records the answer
        so the dispatcher can hand it to the test -- and can tell when a handler
        never answered (the caller would wait for ever).
        """
        self.result = result
        self.answered_ids.append(msg_id)


def async_register_ws_command(hass: HomeAssistant, handler: object) -> None:
    """
    Register one decorated command on the fake ``hass.websocket`` registry.

    Core's ``websocket_api.async_register_command`` takes the **handler
    function** and reads the command type off the decorator's metadata; the
    shim does the same, so the handler stays a plain function and the
    dispatcher's call order (``func(hass, connection, msg)``, core
    ``decorators.py``:26) is the one core uses.
    """
    hass.websocket.async_register_command(handler)


def async_response(handler: object) -> object:
    """
    Core's ``async_response`` decorator: await the handler, **drop its value**.

    Core runs ``await func(hass, connection, msg)`` and throws the return value
    away (``components/websocket_api/decorators.py``); a command answers only
    through ``connection.send_result``. The shim drops the value too -- before
    0.7.1 it passed it through, so a handler that never answered looked fine
    here while the panel waited for ever in real Home Assistant. Exceptions
    still reach the test (core would turn them into the error answer).
    """

    @functools.wraps(handler)  # type: ignore[arg-type]
    async def schedule_handler(
        hass: object, connection: object, msg: dict[str, object]
    ) -> None:
        await handler(hass, connection, msg)  # type: ignore[operator]

    return schedule_handler


def cmd(*schema_args: dict[object, object]) -> object:
    """
    Decorate an ``async`` websocket handler, the way core's decorator does.

    Core's ``websocket_api.websocket_command`` returns the **handler function**
    with the command type and the message schema attached
    (``components/websocket_api/decorators.py``:87) -- it does not replace the
    function with an object. The shim does the same, so the module attribute
    stays the function a caller would inspect, and the type and the schema
    travel with it.

    The schema is the one core builds (``decorators.py``:152):
    ``messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(schema)`` -- the base schema
    (``messages.py``:31) requires the ``id`` of the message and rejects unknown
    keys, because ``probatio``'s default ``PREVENT_EXTRA`` is not overridden.
    The command's own fields are the extension, so they are declared with
    ``probatio.Required``/``probatio.Optional`` -- the way core declares its
    own commands (``components/websocket_api/commands.py``:345). A field the
    command does not declare is therefore **refused** (AP32): before AP32 the
    shim only checked that the required keys were present, so the whole suite
    ran a protocol that real Home Assistant rejects.
    """
    schema: dict[object, object] = {}
    for arg in schema_args:
        schema.update(arg)
    command_type = str(_schema_value(schema, "type"))
    message_schema = _BASE_COMMAND_MESSAGE_SCHEMA.extend(schema)

    def wrap(handler: object) -> object:
        handler.command_type = command_type
        handler.required_keys = _required_keys(schema)
        handler.schema = message_schema
        return handler

    return wrap


def _schema_key_name(key: object) -> str:
    """Return the literal name of a schema key (core matches on it)."""
    return str(getattr(key, "schema", key))


def _schema_value(schema: dict[object, object], name: str) -> object:
    """Return the value a schema declares under ``name`` (markers count)."""
    for key, value in schema.items():
        if _schema_key_name(key) == name:
            return value
    return ""


def _required_keys(schema: dict[object, object]) -> tuple[str, ...]:
    """Return the names of the keys a schema declares as required."""
    return tuple(
        _schema_key_name(key)
        for key in schema
        if isinstance(key, probatio.Required) and _schema_key_name(key) != "type"
    )


class Context:
    """
    Core's ``homeassistant.core.Context``: the id and the user behind a call.

    Core sets ``user_id`` when the call comes from a person -- the WebSocket
    API builds the context in ``ActiveConnection.context``
    (``components/websocket_api/connection.py``:124) and the REST view in
    ``HomeAssistantView.context`` (``helpers/http.py``:144) -- while an
    automation runs in the **system** context, whose ``user_id`` is ``None``.
    That difference is what the LernTausch service path reads to tell a person
    from an automation (AP31).
    """

    _CONTEXT_IDS = count(1)

    def __init__(
        self,
        user_id: str | None = None,
        parent_id: str | None = None,
        id: str | None = None,  # noqa: A002 - core spells the parameter that way
    ) -> None:
        """Bind the user, the parent and the id of one context."""
        self.id = id or f"ctx{next(self._CONTEXT_IDS):04d}"
        self.user_id = user_id
        self.parent_id = parent_id


class ServiceCall(Mapping[str, Any]):
    """
    Core's ``homeassistant.core.ServiceCall``: the data and the context of a call.

    Core hands a service handler a ``ServiceCall`` (``core.py``:3011), never the
    plain data mapping: the handler reads ``call.data`` (the validated data) and
    ``call.context`` (who the call was made for). The shim mirrors that, and
    adds the **mapping protocol** over the data so that the fake notify targets
    of the tests -- which stand in for core's own notify services -- keep the
    dict shape they had. The integration itself reads ``.data`` and
    ``.context`` only.
    """

    __slots__ = ("context", "data", "domain", "hass", "return_response", "service")

    def __init__(
        self,
        hass: HomeAssistant,
        domain: str,
        service: str,
        data: Mapping[str, Any] | None = None,
        context: Context | None = None,
        return_response: bool = False,
    ) -> None:
        """Bind the call to its domain, its service, its data and its context."""
        self.hass = hass
        self.domain = domain
        self.service = service
        self.data = MappingProxyType(dict(data or {}))
        self.context = context or Context()
        self.return_response = return_response

    def __getitem__(self, key: str) -> Any:
        """Return one call-data value (the mapping protocol over ``data``)."""
        return self.data[key]

    def __iter__(self) -> Any:
        """Iterate over the call-data keys (the mapping protocol over ``data``)."""
        return iter(self.data)

    def __len__(self) -> int:
        """Return the number of call-data keys (the mapping protocol)."""
        return len(self.data)


class SupportsResponse(StrEnum):
    """
    Core's ``homeassistant.core.SupportsResponse``: what a service may answer with.

    Core keeps the flag on the registered service (``Service.supports_response``,
    ``core.py``:2650) and ``ServiceRegistry.async_call`` reads it before the
    handler runs (``core.py``:2964): ``NONE`` is the default and means the
    service has no response at all, ``OPTIONAL`` means the service answers when
    the caller asks for the response, and ``ONLY`` means the service is
    read-only -- the caller has to ask for the response.
    """

    NONE = "none"
    OPTIONAL = "optional"
    ONLY = "only"


class _FakeService:
    """
    One registered service, the shape core's ``Service`` hands around (``core.py``:2554).

    ``notify.delivery`` reads ``service.schema`` to fit a payload to the service it is
    about to call, exactly as core validates a call against the schema the service
    was registered with (``ServiceRegistry.async_call``, ``core.py``:2994), so the
    shim has to expose the schema next to the handler, not hide it behind the call.
    The ``supports_response`` flag is core's next to it (``Service.supports_response``,
    ``core.py``:2650): it decides whether a caller may ask the service for a response
    at all, so the shim has to carry it too.
    """

    def __init__(
        self,
        handler: object,
        schema: object | None,
        supports_response: SupportsResponse = SupportsResponse.NONE,
    ) -> None:
        """Bind the handler to the schema and the response flag core registered it with."""
        self.handler = handler
        self.schema = schema
        self.supports_response = supports_response


class _FakeServices:
    """
    Minimal ``hass.services`` stand-in: register handlers and call them.

    ``async_register`` records one :class:`_FakeService` (handler, schema and the
    response flag) under ``domain.name``;
    ``async_call`` keeps core's full signature (``core.py``:2923) -- ``blocking=True``
    is what makes a caller wait, and a ``target`` mapping, the ``target:`` of an
    action in ``services.yaml``, is merged over the data the user filled in
    (``service_data.update(target)``, ``core.py``:2969). The schema (a plain callable
    validator in this repo, not ``volupta``) is applied to that merged data, the
    handler is awaited, and the call is recorded so a test can see which service ran
    with which data. ``has_service`` and ``async_services_for_domain`` are core's
    registration-discovery API, which is what ``notify.delivery`` discovers the
    ``notify.*`` targets through.

    The **response** of a call follows core's rules (``core.py``:2964-2987): a
    caller that asks for a response (``return_response=True``) may only do so for a
    service that supports one, and a service that supports nothing but the response
    (``SupportsResponse.ONLY``) refuses a call that does not ask for it. A response
    that is not a JSON object is refused as well (``core.py``:3029-3040) -- that is
    the rule that catches an action whose handler answers with something core cannot
    hand to a caller.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the registry to a ``hass`` instance and start empty."""
        self.hass = hass
        self._registry: dict[tuple[str, str], _FakeService] = {}
        self._calls: list[tuple[str, str, dict[str, object]]] = []

    def async_register(
        self,
        domain: str,
        name: str,
        handler: object,
        schema: object | None = None,
        supports_response: SupportsResponse = SupportsResponse.NONE,
    ) -> str:
        """Remember a service handler, its schema and its response flag."""
        self._registry[(domain, name)] = _FakeService(handler, schema, supports_response)
        return f"{domain}.{name}"

    async def async_call(
        self,
        domain: str,
        name: str,
        call_data: dict[str, object] | None = None,
        blocking: bool = False,
        context: Context | None = None,
        target: dict[str, object] | None = None,
        return_response: bool = False,
    ) -> object:
        """
        Validate with the schema, then invoke the handler and await if needed.

        Core's signature (``core.py``:2923) is kept: ``blocking=True`` is what makes
        a caller wait for the handler, and a ``target`` mapping -- what the actions
        UI resolved from a ``target:`` declaration in ``services.yaml`` -- is merged
        over the data the user filled in (``service_data.update(target)``,
        ``core.py``:2969). The shim runs the handler in place either way, since it has
        no event loop to schedule a task on, and it records the call so a test can see
        both that a service was reached and with which data.

        The handler is called with a :class:`ServiceCall`, the way core calls it
        (``core.py``:3011 builds the call, ``core.py``:3078 hands it to the
        handler) -- so a handler that reads ``call.data`` and ``call.context`` is
        exercised the way core exercises it. The ``context`` argument is the
        context of the call: core builds one with the id of the account the call
        was made for, and an automation calls without one (the system context).

        The **response** follows core's rules (``core.py``:2964-2987): asking for
        the response of a service that supports none is refused with
        ``service_does_not_support_response``, and calling a service that supports
        nothing but the response without asking for it is refused with
        ``service_lacks_response_request``. A response that is not a JSON object is
        refused as well (``core.py``:3029-3040), the way core refuses it.

        Two deviations from core are left: the shim does not insist on
        ``blocking=True`` for a response -- it has no event loop to schedule a
        task on -- and a service that supports no response at all still hands the
        value of its handler to the caller, which core would answer with ``None``.
        The older actions of this repo are read that way by their tests.
        """
        if (domain, name) not in self._registry:
            msg = f"no service registered for {domain}.{name}"
            raise KeyError(msg)
        service = self._registry[(domain, name)]
        handler, schema = service.handler, service.schema
        supports_response = service.supports_response
        if return_response:
            if supports_response is SupportsResponse.NONE:
                msg = f"service_does_not_support_response: {domain}.{name} has no response"
                raise ServiceValidationError(msg)
        elif supports_response is SupportsResponse.ONLY:
            msg = f"service_lacks_response_request: {domain}.{name} answers only with a response"
            raise ServiceValidationError(msg)
        data = dict(call_data or {})
        if target is not None:
            data.update(target)
        self._calls.append((domain, name, data))
        data = schema(data) if schema is not None else data
        service_call = ServiceCall(self.hass, domain, name, data, context, return_response)
        result = handler(service_call)  # type: ignore[call-arg]
        if isawaitable(result):
            result = await result
        if return_response:
            if not isinstance(result, dict):
                msg = (
                    f"service_reponse_invalid: {domain}.{name} answered with a "
                    f"{type(result).__name__}, not a JSON object"
                )
                raise HomeAssistantError(msg)
            return result
        if supports_response is not SupportsResponse.NONE:
            # Core answers ``None`` when the caller did not ask for a response
            # (``core.py``:3030) -- and a service that supports a response hands
            # it to the caller who asked for it and to nobody else.
            return None
        return result

    def calls(self) -> list[tuple[str, str, dict[str, object]]]:
        """Return the calls made so far as ``(domain, name, data)``."""
        return list(self._calls)

    def supports_response(self, domain: str, service: str) -> SupportsResponse:
        """
        Return what a service supports as a response (core's own API).

        Core's ``ServiceRegistry.supports_response`` (``core.py``:2744) tells a
        caller what to expect from a service before it calls it, so the shim
        offers the same method. A service that is not registered supports no
        response at all.
        """
        registered = self._registry.get((domain, service))
        if registered is None:
            return SupportsResponse.NONE
        return registered.supports_response

    def has_service(self, domain: str, name: str) -> bool:
        """Say whether one service is registered (core API, async friendly)."""
        return (domain, name) in self._registry

    def async_services_for_domain(self, domain: str) -> dict[str, _FakeService]:
        """Return the services of one domain, a copy (core's is a ``@callback``)."""
        return {
            name: service
            for (known, name), service in self._registry.items()
            if known == domain
        }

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

    def add_suggested_values_to_schema(
        self,
        schema: object,
        suggested: Mapping[str, object] | None,
    ) -> object:
        """
        Return a copy of ``schema`` with the suggested values on the markers.

        Core's ``FlowHandler`` copies each matching marker and sets its
        ``description = {"suggested_value": value}`` so the browser prefills the
        form; the shim mirrors that with probatio (HA 2026.11's schema library).
        """
        if not isinstance(schema, probatio.Schema):
            merged = dict(schema)  # type: ignore[arg-type]
            if suggested is not None:
                merged.update({key: suggested[key] for key in suggested if key in merged})
            return merged
        rebuilt: dict[object, object] = {}
        for key, validator in schema.schema.items():
            name = key.schema if isinstance(key, probatio.Marker) else key
            new_key = key
            if suggested is not None and name in suggested and isinstance(key, probatio.Marker):
                new_key = copy(key)
                new_key.description = {"suggested_value": suggested[name]}
            rebuilt[new_key] = validator
        return probatio.Schema(rebuilt)


class ConfigFlow(ConfigEntryBaseFlow):
    """Config-flow base class: the subset of the real ``config_entries`` helper."""

    def __init_subclass__(cls, *, domain: str | None = None, **_: object) -> None:
        """Capture the ``domain=`` keyword on subclasses, like real HA."""
        cls.domain = domain

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember the hass instance and start without an entry to reconfigure."""
        super().__init__(hass)
        self._reconfigure_entry: ConfigEntry | None = None

    def _async_current_entries(self, include_ignore: bool | None = None) -> list[ConfigEntry]:
        """Return the existing entries of the flow's domain (core API)."""
        return self.hass.config_entries.async_entries(str(self.domain))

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
        # Core's flow manager assigns ``hass`` before the first step runs
        # (``data_entry_flow.FlowHandler.hass``); the shim has no options-flow
        # manager, so the caller assigns it -- the way core's manager does.
        self.hass: HomeAssistant | None = None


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
    Since **AP75** the manager also knows ``async_entries(domain)`` -- core's way
    to ask whether another integration is set up (the ChoreOps entries).
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the manager to a ``hass`` instance and start without entries."""
        self.hass = hass
        self._reloads: list[str] = []
        self._known: dict[str, ConfigEntry] = {}

    async def async_add(self, entry: ConfigEntry) -> None:
        """Remember an entry (core additionally sets it up, which the shim skips)."""
        self._known[entry.entry_id] = entry

    def async_get_entry(self, entry_id: str) -> ConfigEntry | None:
        """Return a remembered entry or ``None`` (core API)."""
        return self._known.get(entry_id)

    def async_entries(self, domain: str) -> list[ConfigEntry]:
        """
        Return the config entries of one domain, in order (core API).

        Core's ``ConfigEntries.async_entries(domain)`` is how an integration
        learns that **another** integration is set up: **AP75** asks it for the
        entries of the domain ``choreops`` to know whether the ChoreOps
        mapping may be offered at all.
        """
        return [entry for entry in self._known.values() if entry.domain == domain]

    def async_get_known_entry(self, entry_id: str) -> ConfigEntry:
        """Return a remembered entry, raising ``UnknownEntry`` when there is none."""
        if (entry := self._known.get(entry_id)) is None:
            raise UnknownEntryError(entry_id)
        return entry

    def async_update_entry(self, entry: ConfigEntry, **changes: object) -> None:
        """Write the changed fields of an entry, rejecting unknown ones."""
        for key, value in changes.items():
            if key in {"data", "options"} and isinstance(value, Mapping):
                setattr(entry, key, MappingProxyType(dict(value)))
            elif hasattr(entry, key):
                setattr(entry, key, value)
            else:
                msg = f"config entries: cannot update the {key!r} field of an entry"
                raise KeyError(msg)
        # Core dispatches the change like a subentry change (``_async_dispatch``).
        self._changed(entry)

    def _raise_if_subentry_unique_id_exists(
        self,
        entry: ConfigEntry,
        unique_id: object,
        subentry_type: object = None,
    ) -> None:
        """
        Refuse a second subentry with the same id -- of **any** type.

        Core compares the id alone (2026.11 ``config_entries.py``
        ``_raise_if_subentry_unique_id_exists``): a ``rule`` and a ``reward``
        may **not** both carry the id ``garden``. The shim once compared the
        type as well, and that hid the ``already_configured`` of every
        ChoreOps mapping (v0.8.1). ``subentry_type`` is kept for the callers.
        """
        del subentry_type
        for existing in entry.subentries.values():
            if existing.unique_id is None or existing.unique_id != unique_id:
                continue
            msg = f"Subentry unique_id {unique_id!r} is already added"
            raise AbortFlowError(msg)

    def async_add_subentry(
        self,
        entry: ConfigEntry,
        subentry: ConfigSubentry,
    ) -> bool:
        """Add a subentry to an entry, refusing a duplicate ``unique_id`` (core API)."""
        self._raise_if_subentry_unique_id_exists(entry, subentry.unique_id, subentry.subentry_type)
        entry.subentries = entry.subentries | {subentry.subentry_id: subentry}
        self._changed(entry)
        return True

    def _changed(self, entry: ConfigEntry) -> None:
        """Dispatch core's ``SIGNAL_CONFIG_ENTRY_CHANGED`` for an updated entry."""
        async_dispatcher_send(
            self.hass, SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntryChange.UPDATED, entry
        )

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
        self._changed(entry)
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
            self._raise_if_subentry_unique_id_exists(entry, unique_id, subentry.subentry_type)
            changed = True
            object.__setattr__(subentry, "unique_id", unique_id)
        if title is not _UNCHANGED and subentry.title != title:
            changed = True
            object.__setattr__(subentry, "title", title)
        if data is not _UNCHANGED and dict(subentry.data) != data:
            changed = True
            object.__setattr__(subentry, "data", MappingProxyType(dict(data)))
        if changed:
            self._changed(entry)
        return changed

    async def async_forward_entry_setups(
        self,
        entry: ConfigEntry,
        platforms: Iterable[str],
    ) -> None:
        """
        Hand the entry to every platform integration, as core's forward does.

        Core resolves an :class:`Integration` per platform name through the loader and
        ends at ``entry.async_setup(hass, integration=integration)``
        (``config_entries.py``:3060), where the integration is the *platform's* --
        ``sensor``, not ``lerntausch`` -- which is what pins the rule that an
        integration's platform needs a module file of that name. The shim awaits each
        platform in the given order instead of scheduling tasks, so a test sees the
        entities once setup returned.
        """
        for platform in platforms:
            await entry.async_setup(
                self.hass,
                integration=platform_integration(self.hass, platform),
            )

    async def async_unload_platforms_or_raise(
        self,
        entry: ConfigEntry,
        platforms: Iterable[str],
    ) -> None:
        """
        Unload every platform, failing as a whole when one refuses (core API).

        Core's raising variant of ``async_unload_platforms``, which reports the
        failure as a translated :exc:`ConfigEntryError` -- the shape the config-entry
        manager shows in the UI -- instead of leaving a half-unloaded entry behind.
        """
        for platform in platforms:
            if await entry.async_unload(
                self.hass,
                integration=platform_integration(self.hass, platform),
            ):
                continue
            msg = f"Platforms failed to unload for entry {entry.entry_id}"
            raise ConfigEntryError(msg)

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

    The creation path is what AP15 needs, and since AP17 the lookup path an
    entity uses: ``async_get_or_create`` is idempotent per identifier set within a
    config entry, ``async_get_or_create_child_from_info`` keeps core's three
    rejections -- no identifier, an unregistered parent (the parent must be
    created first) and a parent from another config entry or config subentry --
    and ``async_get_child_device_by_identifier`` is core's scoped lookup
    (``helpers/device_registry.py``:2252), the non-deprecated way of hanging an
    entity below an existing child device. Device ids are counters.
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

    def async_get_child_device_by_identifier(
        self,
        identifier: tuple[str, str],
        config_entry_id: str,
    ) -> ChildDeviceEntry | None:
        """
        Return one config entry's child device with that identifier (core API).

        Core's own docstring is the reason the entry id is a parameter: "identifiers
        are unique within a config entry, so the lookup cannot be ambiguous"
        (``helpers/device_registry.py``:2254). The deprecated module-level
        ``async_get_device_id_by_identifier`` searches all entries and is not used.
        """
        return next(
            (
                child
                for child in self._child_devices.values()
                if child.config_entry_id == config_entry_id
                and identifier in child.identifiers
            ),
            None,
        )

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


# --- Fake entity surface (helpers.entity, entity_registry, entity_platform) ---

STATE_UNKNOWN = "unknown"
PERSISTENT_NOTIFICATION_DOMAIN = "persistent_notification"
# core's ``components/persistent_notification/const.py``:28 ``ATTR_NOTIFICATION_ID``
ATTR_NOTIFICATION_ID = "notification_id"


class EntityCategory(StrEnum):
    """Core's ``homeassistant/const.py``:1026 ``EntityCategory``, its two members."""

    CONFIG = "config"
    DIAGNOSTIC = "diagnostic"


def _slugify(text: str) -> str:
    """Return an object-id slug: lowercased letters/digits joined by single dashes."""
    slug = "".join(char.lower() if char.isalnum() else "-" for char in text)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


class State:
    """
    Core's state-machine state record (``core.py``:1920 ``State``).

    Not to be confused with the integration's ``logic/models.State``: this is one
    entity's row in the state machine. Only the fields an entity writes are modelled
    -- ``state`` plus ``attributes`` -- not core's ``last_changed``/``last_reported``
    timestamps nor the friendly-name machinery.
    """

    def __init__(self, entity_id: str, state: str, attributes: dict[str, object]) -> None:
        """Bind one state string plus its attributes to an entity id."""
        self.entity_id = entity_id
        self.domain = entity_id.partition(".")[0]
        self.object_id = entity_id.partition(".")[2]
        self.state = state
        self.attributes = attributes


class StateMachine:
    """
    Core's ``hass.states`` (``core.py``:2268 ``StateMachine``): the entity state store.

    ``async_set`` and ``async_remove`` are core's callbacks, i.e. synchronous, and
    ``get`` is the plain read. Core additionally fires a state event onto its event
    bus for every write and has ``async_block_set`` hand out a future to wait for;
    neither is modelled, so a test reads the store instead of observing an event.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the store to a ``hass`` instance and start without states."""
        self.hass = hass
        self._states: dict[str, State] = {}

    def async_set(
        self,
        entity_id: str,
        state: str,
        attributes: dict[str, object] | None = None,
    ) -> None:
        """
        Store one state write, replacing that entity id's record (core API).

        Since **AP76** the write also reaches the listeners of
        ``helpers.event.async_track_state_change_event``: core fires the
        ``state_changed`` event here, and the helper of the core listens to it.
        """
        old_state = self._states.get(entity_id)
        self._states[entity_id] = State(entity_id, state, dict(attributes or {}))
        self.hass._fire_state_change(entity_id, old_state, self._states[entity_id])

    def async_remove(self, entity_id: str, context: object = None) -> bool:
        """Drop one state record, saying whether it was there (core API)."""
        return self._states.pop(entity_id, None) is not None

    def get(self, entity_id: str) -> State | None:
        """Return a state record by entity id (core API)."""
        return self._states.get(entity_id)

    def entity_ids(self, domain_filter: str | None = None) -> list[str]:
        """Return the entity ids written, optionally of one domain (core API)."""
        if domain_filter is None:
            return list(self._states)
        return [
            entity_id
            for entity_id, state in self._states.items()
            if state.domain == domain_filter
        ]


def _attr_read(name: str, default: object = None) -> property:
    """
    Return a read-only property for one ``_attr_`` slot, as core generates them.

    Core's ``helpers/entity.py``:359 ``_make_attr_property`` builds a get/set/delete
    property over a ``__attr_`` slot so writing the property itself is caught; the
    shim needs only the read, which is what an integration and the platform code
    consume.
    """
    return property(lambda entity: getattr(entity, f"_attr_{name}", default))


class Entity:
    """
    Core's ``helpers.entity.Entity``: the ``_attr_`` slots and the platform handshake.

    :meth:`async_write_ha_state` is a ``@callback`` (``helpers/entity.py``:1093), so
    an integration calls it *without* awaiting. The force-refresh variants,
    ``async_update_ha_state``, polling and ``async_device_update`` are not modelled,
    which is what a ``local_push`` integration that never polls leaves unused.
    """

    entity_id: str | None = None
    hass: HomeAssistant | None = None
    platform: EntityPlatform | None = None
    registry_entry: RegistryEntry | None = None
    device_entry: DeviceEntry | ChildDeviceEntry | None = None
    device_info: None = None
    available = _attr_read("available", True)
    capability_attributes = _attr_read("capability_attributes")
    entity_category = _attr_read("entity_category")
    extra_state_attributes = _attr_read("extra_state_attributes")
    has_entity_name = _attr_read("has_entity_name", False)
    icon = _attr_read("icon")
    name = _attr_read("name")
    should_poll = _attr_read("should_poll", True)
    state = _attr_read("state")
    suggested_object_id = _attr_read("suggested_object_id")
    supported_features = _attr_read("supported_features")
    translation_key = _attr_read("translation_key")
    unit_of_measurement = _attr_read("unit_of_measurement")
    unique_id = _attr_read("unique_id")
    _context: Context | None = None

    def async_set_context(self, context: Context) -> None:
        """
        Remember the context of the call that drives this entity (core API).

        Core's entity-service path (``helpers/service.py``) sets the context of
        the ``number.set_value``/``button.press`` call on the entity before it
        runs the method, so an entity that calls an action can pass it on.
        """
        self._context = context

    def async_write_ha_state(self) -> None:
        """Write this entity's state and attributes into ``hass.states`` (core API)."""
        if self.hass is None or self.entity_id is None:
            return
        attributes: dict[str, object] = {}
        available = self.available
        value = self.state
        if available:
            if extra := self.extra_state_attributes:
                attributes |= dict(extra)
        if (unit := self.unit_of_measurement) is not None:
            attributes["unit_of_measurement"] = unit
        self.hass.states.async_set(
            self.entity_id,
            STATE_UNKNOWN if value is None else str(value),
            attributes,
        )

    def add_to_platform_start(
        self,
        hass: HomeAssistant,
        platform: EntityPlatform,
        parallel_updates: object = None,
    ) -> None:
        """Bind the entity to hass and the platform, as core's add path does."""
        self.hass = hass
        self.platform = platform

    def add_to_platform_abort(self) -> None:
        """Unbind an entity whose add was aborted (core API)."""
        self.hass = None
        self.platform = None

    async def add_to_platform_finish(self) -> None:
        """Run the integration hooks and write the first state (core API)."""
        await self.async_internal_added_to_hass()
        await self.async_added_to_hass()
        self.async_write_ha_state()

    async def async_prepare_to_add_to_hass(self) -> None:
        """Run before the entity is registered -- empty base for integrations."""

    async def async_internal_added_to_hass(self) -> None:
        """Run when the entity is registered -- empty base for integrations."""

    async def async_added_to_hass(self) -> None:
        """Run once the entity is added to hass -- to be extended by integrations."""

    async def async_internal_will_remove_from_hass(self) -> None:
        """Run before removal -- empty base for integrations."""

    async def async_will_remove_from_hass(self) -> None:
        """Run when the entity is about to be removed -- extended by integrations."""

    async def async_remove(self) -> None:
        """Remove this entity from hass and drop its state record (core API)."""
        await self.async_internal_will_remove_from_hass()
        await self.async_will_remove_from_hass()
        if self.hass is not None and self.entity_id is not None:
            self.hass.states.async_remove(self.entity_id)
        self.registry_entry = None
        self.hass = None


class SensorEntity(Entity):
    """Core's ``components/sensor.entity.SensorEntity``, only the read side."""

    native_value = _attr_read("native_value")
    # core's ``state`` performs unit conversions and device-class checks
    # (``components/sensor/entity.py``:528); the shim reports the native value.
    state = property(lambda entity: getattr(entity, "_attr_native_value", None))


class NumberEntity(Entity):
    """
    Core's ``components/number/entity.NumberEntity``, only the write side.

    ``set_value``/``async_set_value`` are ``@final`` there (``:383`` and ``:392``), so
    a subclass overrides ``set_native_value``/``async_set_native_value`` instead --
    and only the latter is overridden in this repo, from an async caller.
    """

    native_value = _attr_read("native_value")
    native_max_value = _attr_read("native_max_value")
    native_min_value = _attr_read("native_min_value")
    native_step = _attr_read("native_step")
    state = property(lambda entity: getattr(entity, "_attr_native_value", None))

    def set_native_value(self, value: float) -> None:
        """Set the value -- to be overridden by an integration."""
        msg = "NumberEntity: set_native_value not implemented"
        raise NotImplementedError(msg)

    async def async_set_native_value(self, value: float) -> None:
        """Set the value asynchronously (core's base defers to an executor job)."""
        self.set_native_value(value)


class ButtonEntity(Entity):
    """
    Core's ``components/button/entity.ButtonEntity``, only the press path.

    :meth:`_async_press_action` is ``@final`` and records the press timestamp as the
    button's state *before* awaiting :meth:`async_press`
    (``components/button/entity.py``:88). Restoring a button's last state through
    ``async_get_last_state`` is core's ``RestoreButton`` plumbing and is not modelled.
    """

    last_pressed = _attr_read("last_pressed")
    state = property(lambda entity: getattr(entity, "_attr_last_pressed", None))

    async def _async_press_action(self) -> None:
        """Record the press and write it, then press (core's final path)."""
        self._attr_last_pressed = datetime.now().isoformat(timespec="seconds")
        self.async_write_ha_state()
        await self.async_press()

    async def async_press(self) -> None:
        """Press the button -- to be overridden by an integration."""
        msg = "ButtonEntity: async_press not implemented"
        raise NotImplementedError(msg)


class RegistryEntry:
    """
    Core's ``helpers.entity_registry.RegistryEntry``, the fields this AP reads.

    Core spells it out as an ``attr`` object (``:264``) with a UUID id, aliases,
    categories, labels and entity options; the shim carries the identity, the
    linkage -- ``config_entry_id``, ``config_subentry_id``, ``device_id`` -- and the
    object-id parts that make the entity id.
    """

    def __init__(
        self,
        entity_id: str,
        unique_id: str,
        domain: str,
        platform: str,
        *,
        config_entry_id: str | None,
        config_subentry_id: str | None,
        device_id: str | None,
        entity_category: object,
        has_entity_name: bool,
        translation_key: str | None,
        object_id_base: str | None,
        suggested_object_id: str | None,
        original_name: str | None,
    ) -> None:
        """Bind one registered entity: its ids and everything it is linked to."""
        self.entity_id = entity_id
        self.unique_id = unique_id
        self.domain = domain
        self.platform = platform
        self.config_entry_id = config_entry_id
        self.config_subentry_id = config_subentry_id
        self.device_id = device_id
        self.entity_category = entity_category
        self.has_entity_name = has_entity_name
        self.translation_key = translation_key
        self.object_id_base = object_id_base
        self.suggested_object_id = suggested_object_id
        self.original_name = original_name
        self.disabled_by: object = None

    def __repr__(self) -> str:
        """Return the entity id, which is what a test names an entry by."""
        return f"<RegistryEntry {self.entity_id}>"


class EntityRegistry:
    """
    Core's ``helpers.entity_registry.EntityRegistry``: unique id to entity id.

    ``async_get_or_create`` takes the keywords ``EntityPlatform`` passes down
    (``helpers/entity_platform.py``, ``_async_add_entity_impl``) and keeps core's
    idempotence on ``(domain, platform, unique_id)``, which is what lets entities
    survive a config-entry reload. Entity ids follow core's device-prefixed shape
    (:meth:`_object_id`) with a documented simplification: the translation key stands
    in for the translated name core reads through ``_async_derive_object_ids``, since
    the shim has no translation layer. Orphaned entities, entity-id conflicts against
    aliases and core's per-entry entity limit are not modelled.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the registry to a ``hass`` instance and start without entries."""
        self.hass = hass
        self._entries: dict[str, RegistryEntry] = {}

    def async_get(self, entity_id: str) -> RegistryEntry | None:
        """Return a registered entry by entity id (core API)."""
        return self._entries.get(entity_id)

    def async_get_entity_id(self, domain: str, platform: str, unique_id: str) -> str | None:
        """Return the entity id registered for one unique id (core API)."""
        return next(
            (
                entry.entity_id
                for entry in self._entries.values()
                if (entry.domain, entry.platform, entry.unique_id) == (domain, platform, unique_id)
            ),
            None,
        )

    def _object_id(self, entry: RegistryEntry) -> str:
        """
        Return an entry's object id: the device's slug, then the entity's part.

        Core composes it from its ``EntityNamePart`` device/area/parent parts
        (``entity_registry.py``:1518 ``_async_generate_entity_id``); the shim's rule
        is the same shape for this integration -- an entity with ``has_entity_name``
        below a named device reads as ``<device>_<entity>``, otherwise it stands
        alone. ``logic/children.child_id_from_name`` uses the same slug rule for ids.
        """
        if entry.device_id and entry.has_entity_name:
            device = async_get_device_registry(self.hass).async_get(entry.device_id)
            if device is not None and device.name:
                entity_part = _slugify(
                    entry.object_id_base or entry.suggested_object_id or entry.unique_id
                )
                return f"{_slugify(device.name)}_{entity_part}"
        return _slugify(entry.suggested_object_id or entry.object_id_base or entry.unique_id)

    def async_get_or_create(
        self,
        domain: str,
        platform: str,
        unique_id: str,
        *,
        config_entry: ConfigEntry | None = None,
        config_subentry_id: str | None = None,
        device_id: str | None = None,
        entity_category: object = None,
        has_entity_name: bool = False,
        object_id_base: str | None = None,
        original_name: str | None = None,
        suggested_object_id: str | None = None,
        translation_key: str | None = None,
    ) -> RegistryEntry:
        """Return the entry for this triple, creating and naming it when unknown."""
        if (entity_id := self.async_get_entity_id(domain, platform, unique_id)) is not None:
            entry = self._entries[entity_id]
            entry.config_entry_id = config_entry.entry_id if config_entry else None
            entry.config_subentry_id = config_subentry_id
            entry.device_id = device_id
            return entry
        created = RegistryEntry(
            "",
            unique_id,
            domain,
            platform,
            config_entry_id=config_entry.entry_id if config_entry else None,
            config_subentry_id=config_subentry_id,
            device_id=device_id,
            entity_category=entity_category,
            has_entity_name=has_entity_name,
            translation_key=translation_key,
            object_id_base=object_id_base,
            suggested_object_id=suggested_object_id,
            original_name=original_name,
        )
        created.entity_id = f"{domain}.{self._object_id(created)}"
        self._entries[created.entity_id] = created
        return created

    def async_remove(self, entity_id: str) -> None:
        """Drop one registered entry (core API)."""
        self._entries.pop(entity_id, None)

    def async_clear_config_entry(self, config_entry_id: str) -> None:
        """Forget every entry of one config entry (core API)."""
        for entity_id in [
            entity_id
            for entity_id, entry in self._entries.items()
            if entry.config_entry_id == config_entry_id
        ]:
            self.async_remove(entity_id)

    def _entries_of(self, config_entry_id: str) -> list[RegistryEntry]:
        """
        Return one config entry's registered entities, in order.

        **Not** core API: core's registry has no ``async_entries_for_config_entry``
        *method* -- only the module-level helper below. The shim offered the
        method once, and that hid the 500 of the ChoreOps flow (v0.8.0).
        """
        return [
            entry for entry in self._entries.values() if entry.config_entry_id == config_entry_id
        ]


def async_get_entity_registry(hass: HomeAssistant) -> EntityRegistry:
    """
    Stand-in for the module-level ``entity_registry.async_get(hass)``.

    Core returns the registry it keeps on ``hass.data[DATA_REGISTRY]``; the fake
    ``hass.data`` map is typed per domain, so -- like the device registry -- the shim
    hangs it on an ``entity_registry`` slot of the fake ``hass`` and creates it on
    first access.
    """
    registry = getattr(hass, "entity_registry", None)
    if registry is None:
        registry = EntityRegistry(hass)
        hass.entity_registry = registry  # type: ignore[attr-defined]
    return registry


def async_entries_for_config_entry(
    registry: EntityRegistry,
    config_entry_id: str,
) -> list[RegistryEntry]:
    """Return one config entry's registered entities (core's module-level helper)."""
    return registry._entries_of(config_entry_id)  # noqa: SLF001


class EntityPlatform:
    """
    Core's ``helpers.entity_platform.EntityPlatform``: one platform's entities.

    A platform module gets core's ``_async_schedule_add_entities_for_entry`` -- which
    in core *schedules a task* per batch (``helpers/entity_platform.py``:633) -- and
    a test has to see the entities once the platform module returned, so the shim
    records what was asked for and :meth:`async_setup_entry` awaits it: the entities
    are added in the order the platform asked for them, just not as tasks.

    :meth:`async_add_entities` keeps core's rejection of an unknown
    ``config_subentry_id`` (``:752``), which is what makes the subentry linkage of an
    entity testable at all, and :meth:`_async_add_entity` walks core's own chain:
    device first, then the registry, then the hooks.
    """

    def __init__(
        self,
        *,
        hass: HomeAssistant,
        domain: str,
        platform_name: str,
        platform: ModuleType,
        scan_interval: object = None,
        entity_namespace: str | None = None,
    ) -> None:
        """Bind the platform to a component domain, its module and hass."""
        self.hass = hass
        self.domain = domain
        self.platform_name = platform_name
        self.platform = platform
        self.entity_namespace = entity_namespace
        self.config_entry: ConfigEntry | None = None
        self.entities: dict[str, Entity] = {}
        self._pending: list[tuple[Entity, str | None]] = []

    async def async_setup_entry(self, config_entry: ConfigEntry) -> bool:
        """Hand the entry to the platform module, then add what it asked for."""
        self.config_entry = config_entry
        await self.platform.async_setup_entry(
            self.hass,
            config_entry,
            self._async_schedule_add_entities_for_entry,
        )
        for entity, config_subentry_id in self._pending:
            await self.async_add_entities(
                [entity],
                config_subentry_id=config_subentry_id,
            )
        self._pending.clear()
        return True

    def _async_schedule_add_entities_for_entry(
        self,
        new_entities: Iterable[Entity],
        update_before_add: bool = False,
        *,
        config_subentry_id: str | None = None,
    ) -> None:
        """Remember what a platform module asked to add (core schedules it instead)."""
        for entity in new_entities:
            self._pending.append((entity, config_subentry_id))

    async def async_add_entities(
        self,
        new_entities: Iterable[Entity],
        update_before_add: bool = False,
        *,
        config_subentry_id: str | None = None,
    ) -> None:
        """Add entities to this platform, refusing an unknown subentry (core API)."""
        if self.config_entry is None:
            msg = f"no config entry to add entities to for {self.domain}.{self.platform_name}"
            raise HomeAssistantError(msg)
        if config_subentry_id and config_subentry_id not in self.config_entry.subentries:
            msg = (
                f"Can't add entities to unknown subentry {config_subentry_id} "
                f"of config entry {self.config_entry.entry_id}"
            )
            raise HomeAssistantError(msg)
        registry = async_get_entity_registry(self.hass)
        for entity in new_entities:
            await self._async_add_entity(entity, registry, config_subentry_id)

    async def _async_add_entity(
        self,
        entity: Entity,
        registry: EntityRegistry,
        config_subentry_id: str | None,
    ) -> None:
        """Register one entity below this platform: device, registry, then hooks."""
        config_entry = self.config_entry
        if config_entry is None:
            msg = f"no config entry to add entities to for {self.domain}.{self.platform_name}"
            raise HomeAssistantError(msg)
        known = self._async_find_entity_id(entity, registry)
        if known in self.entities:
            msg = f"Entity id already exists - ignoring: {known}"
            raise HomeAssistantError(msg)
        entity.add_to_platform_start(self.hass, self, None)
        try:
            await entity.async_prepare_to_add_to_hass()
            device = self._async_get_entity_device(
                entity,
                config_entry.entry_id,
                config_subentry_id,
            )
            entity.device_entry = device
            entry = registry.async_get_or_create(
                self.domain,
                self.platform_name,
                entity.unique_id,
                config_entry=config_entry,
                config_subentry_id=config_subentry_id,
                device_id=device.id if device is not None else None,
                entity_category=entity.entity_category,
                has_entity_name=entity.has_entity_name,
                # core derives the object-id base from the translated name
                # (``helpers/entity_platform.py``:1105 ``_async_derive_object_ids``);
                # the shim has no translation layer to read, so the key stands in.
                object_id_base=entity.translation_key,
                original_name=entity.name,
                suggested_object_id=entity.suggested_object_id,
                translation_key=entity.translation_key,
            )
            entity.registry_entry = entry
            entity.entity_id = entry.entity_id
            await entity.add_to_platform_finish()
        except BaseException:
            entity.add_to_platform_abort()
            raise
        self.entities[entity.entity_id] = entity

    def _async_get_entity_device(
        self,
        entity: Entity,
        config_entry_id: str,
        config_subentry_id: str | None,
    ) -> DeviceEntry | ChildDeviceEntry | None:
        """Return the entity's device (core would create one from a ``device_info``)."""
        if entity.device_info is None:
            return entity.device_entry
        msg = "the shim models no device_info creation: an entity carries a device entry"
        raise HomeAssistantError(msg)

    def _async_find_entity_id(self, entity: Entity, registry: EntityRegistry) -> str | None:
        """Return the entity id this entity's unique id is registered under already."""
        if entity.unique_id is None:
            return entity.entity_id
        return registry.async_get_entity_id(self.domain, self.platform_name, entity.unique_id)

    async def async_reset(self) -> None:
        """Remove every entity of this platform (core API)."""
        for entity in list(self.entities.values()):
            await entity.async_remove()
        self.entities.clear()

    async def async_destroy(self) -> None:
        """Destroy this platform, removing its entities (core API)."""
        await self.async_reset()


class EntityComponent:
    """
    Core's ``helpers.entity_component.EntityComponent``: the component of a domain.

    ``async_setup_entry`` keeps core's resolution order (``helpers/entity_component.py``:165
    and :414): the *component* domain is the entity's domain -- ``sensor`` -- while the
    platform key is ``entry.domain``, and the platform module is the integration's
    file named after the platform domain, exactly as ``loader.py``:1271 imports it.
    One ``EntityPlatform`` per entry id is what core keys its ``_platforms`` map by,
    and unloading destroys it.
    """

    def __init__(self, hass: HomeAssistant, domain: str) -> None:
        """Bind the component to a component domain (``sensor``, ``number``, ...)."""
        self.hass = hass
        self.domain = domain
        self._platforms: dict[str, EntityPlatform] = {}

    async def async_setup_entry(self, config_entry: ConfigEntry) -> bool:
        """Set up this component's platform for one config entry (core API)."""
        key = config_entry.entry_id
        if key in self._platforms:
            msg = (
                f"Config entry {config_entry.title} ({key}) for "
                f"{config_entry.domain}.{self.domain} has already been set up!"
            )
            raise ValueError(msg)
        platform = await _async_prepare_setup_platform(
            self.hass,
            self.domain,
            config_entry.domain,
        )
        if platform is None:
            return False
        entity_platform = self._platforms[key] = EntityPlatform(
            hass=self.hass,
            domain=self.domain,
            platform_name=config_entry.domain,
            platform=platform,
        )
        return await entity_platform.async_setup_entry(config_entry)

    async def async_unload_entry(self, config_entry: ConfigEntry) -> bool:
        """Unload this component's platform for one config entry (core API)."""
        key = config_entry.entry_id
        if key not in self._platforms:
            return True
        await self._async_destroy_platform(key)
        return True

    async def _async_destroy_platform(self, key: str) -> None:
        """Remove one platform this component owns (core's private helper)."""
        await self._platforms.pop(key).async_destroy()

    def entities_for_entry(self, config_entry_id: str) -> tuple[Entity, ...]:
        """
        Return the entities this component set up for one config entry.

        Shim convenience, not a core method: core keeps an integration's entities in
        :attr:`EntityPlatform.entities` and hands an integration no public handle on
        them -- an integration that needs one keeps the object itself, which LernTausch
        does not, since its entities live only on the platform. A test that has to
        *press* a button or turn a knob reads them through here.
        """
        platform = self._platforms.get(config_entry_id)
        if platform is None:
            return ()
        return tuple(platform.entities.values())


async def _async_prepare_setup_platform(
    hass: HomeAssistant,
    component_domain: str,
    platform_type: str,
) -> ModuleType | None:
    """
    Return an integration's platform module, or ``None`` when it has none.

    Core's ``async_prepare_setup_platform`` imports
    ``f"{pkg_path}.{platform_name}"`` after
    :meth:`Integration.async_get_platforms` (``loader.py``:1271); the shim resolves
    the same file name from the integration's package, which pins the rule that a
    platform listed in ``PLATFORMS`` needs a module file of that name. An entry whose
    domain names no integration package -- an entry the older AP07 tests build without
    one -- gets no platform at all, the way an unknown integration does in core.
    """
    if not platform_type:
        return None
    return importlib.import_module(f"custom_components.{platform_type}.{component_domain}")


class Integration:
    """
    Stand-in for ``loader.Integration``: the component and the manifest version.

    Core's own class carries the whole manifest; the shim keeps the two things
    the tests need: the component a platform setup resolves and the release
    the manifest names (``Integration.version``, which is ``None`` when the
    manifest names no version).
    """

    def __init__(
        self,
        domain: str,
        component: EntityComponent,
        version: str | None = None,
    ) -> None:
        """Bind a domain to the component core would resolve for it."""
        self.domain = domain
        self._component = component
        # The release the manifest of the installed integration names -- what
        # core's ``Integration.version`` hands out and what the **AP77** floor
        # compares. ``None`` is a manifest that names no version.
        self.version = version

    async def async_get_component(self) -> EntityComponent:
        """Return this domain's component (core's loader hook)."""
        return self._component


def _async_get_component(hass: HomeAssistant, domain: str) -> EntityComponent:
    """
    Return the one component of a domain per ``hass`` run, creating it once.

    Core caches a component inside its :class:`Integration` (``loader.py``), which is
    what lets the unload of a platform find the setup it already did; the shim caches
    it on the fake ``hass`` (:meth:`HomeAssistant.entity_components`) instead.
    """
    cache = hass.entity_components()
    component = cache.get(domain)
    if component is None:
        component = cache[domain] = EntityComponent(hass, domain)
    return component


def platform_integration(hass: HomeAssistant, domain: str) -> Integration:
    """
    Return one entry's platform's integration, component included (core's loader).

    This is the **platform** half of core's loader: the component a forward
    sets up. The **manifest** half -- the release the installed integration
    names -- is :func:`async_get_installed_integration`, which core's
    ``loader.async_get_integration`` offers.
    """
    return Integration(domain, _async_get_component(hass, domain))


async def async_get_installed_integration(hass: HomeAssistant, domain: str) -> Integration:
    """
    Return the **installed** integration of a domain, as core's loader does.

    Core's ``loader.async_get_integration`` resolves an installed integration
    and hands out its manifest; the release is the manifest's ``version`` key
    (``Integration.version``, ``None`` when the manifest names none). The shim
    cannot read a manifest that is not in this repository, so a test says
    which release is installed: ``hass.installed_integrations()["choreops"] =
    "1.5.2"``. A domain that is not in the map is not installed at all, and
    core's ``loader.IntegrationNotFound`` is raised for it.
    """
    installed = hass.installed_integrations()
    if domain not in installed:
        raise IntegrationNotFoundError(domain)
    return Integration(
        domain,
        _async_get_component(hass, domain),
        version=installed[domain],
    )


class PersistentNotification(TypedDict):
    """Core's ``components/persistent_notification/const.py``:8 ``Notification``."""

    created_at: datetime
    message: str
    notification_id: str
    title: str | None


_NOTIFICATION_IDS = count(1)


def async_create(
    hass: HomeAssistant,
    message: str,
    title: str | None = None,
    notification_id: str | None = None,
) -> str:
    """
    Add or replace one persistent notification, return its id (core's ``@callback``).

    Core keys its ``dict[str, Notification]`` by the notification id and reports an
    id it already has as ``UpdateType.UPDATED`` instead of ``ADDED``
    (``components/persistent_notification/helpers.py``:66) -- a notification of one
    id replaces the previous one, which is the handle ``notify.delivery`` builds its
    tags from. The dispatcher signal that makes core redraw the sidebar is not modelled.
    """
    notifications = hass.data.setdefault(PERSISTENT_NOTIFICATION_DOMAIN, {})
    notification_id = notification_id or f"n{next(_NOTIFICATION_IDS):04d}"
    notifications[notification_id] = {
        "created_at": datetime.now(),
        "message": message,
        "notification_id": notification_id,
        "title": title,
    }
    return notification_id


def async_dismiss(hass: HomeAssistant, notification_id: str) -> None:
    """Remove one persistent notification by id (core's ``@callback``)."""
    notifications = hass.data.setdefault(PERSISTENT_NOTIFICATION_DOMAIN, {})
    notifications.pop(notification_id, None)


class AddConfigEntryEntitiesCallback(Protocol):
    """Core's protocol for the callback a config-entry platform module gets."""

    def __call__(
        self,
        new_entities: Iterable[Entity],
        update_before_add: bool = False,
        *,
        config_subentry_id: str | None = None,
    ) -> None: ...


class AddEntitiesCallback(Protocol):
    """Core's protocol for the callback a platform without a config entry gets."""

    def __call__(self, new_entities: Iterable[Entity], update_before_add: bool = False) -> None: ...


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


# --- Fake frontend/http surface (homeassistant.components.*, AP18) ------------

# Core's keys are ``HassKey`` values, a ``str`` subclass (``helpers/__init__.py``
# and ``components/frontend/__init__.py``), so the shim keeps the plain string it
# wraps and ``hass.data`` looks the same up.
DATA_EXTRA_MODULE_URL = "frontend_extra_module_url"
DATA_EXTRA_JS_URL_ES5 = "frontend_extra_js_url_es5"
# The key of the registered panels (``components/frontend/__init__.py``).
DATA_PANELS = "frontend_panels"
# Core's event the frontend fires when a panel came or went.
EVENT_PANELS_UPDATED = "panel_updated"


class StaticPathConfig:
    """
    Core's static-path record (``components/http/server.py``, a ``slots`` dataclass).

    ``url_path`` is the path the browser asks for, ``path`` the file or folder
    behind it -- a folder becomes an aiohttp ``StaticResource``, a single file a
    GET route that serves exactly that URL, which is what a query like
    ``?v=<version>`` still matches -- and ``cache_headers`` says whether to send
    the long-lived headers of core's ``CachingStaticResource``.
    """

    def __init__(
        self,
        url_path: str,
        path: str,
        cache_headers: bool = True,
    ) -> None:
        """Bind one served path to the file or folder behind it."""
        self.url_path = url_path
        self.path = path
        self.cache_headers = cache_headers


class UrlManager:
    """
    Core's url manager (``components/frontend/__init__.py``).

    A frozenset of the module URLs the frontend loads, plus the ``on_change``
    point every add and remove fires -- that is what makes core tell the open
    dashboards to reload their modules, and why a repeated ``add`` is not
    harmless. ``hass.data[DATA_EXTRA_MODULE_URL]`` holds one per run.
    """

    def __init__(
        self,
        on_change: Callable[[str, str], None],
        urls: list[str],
    ) -> None:
        """Bind the reload point to the set this run starts out with."""
        self._on_change = on_change
        self.urls = frozenset(urls)

    def add(self, url: str) -> None:
        """Add one url and fire the reload point."""
        self.urls = frozenset([*self.urls, url])
        self._on_change("added", url)

    def remove(self, url: str) -> None:
        """Remove one url and fire the reload point."""
        self.urls = self.urls - {url}
        self._on_change("removed", url)


def add_extra_js_url(
    hass: HomeAssistant,
    url: str,
    es5: bool = False,
) -> None:
    """Load one more module URL on the frontend (core's ``@callback``)."""
    key = DATA_EXTRA_JS_URL_ES5 if es5 else DATA_EXTRA_MODULE_URL
    hass.data[key].add(url)


def remove_extra_js_url(
    hass: HomeAssistant,
    url: str,
    es5: bool = False,
) -> None:
    """Stop loading one module URL on the frontend (core's ``@callback``)."""
    key = DATA_EXTRA_JS_URL_ES5 if es5 else DATA_EXTRA_MODULE_URL
    hass.data[key].remove(url)


def async_setup_frontend(
    hass: HomeAssistant,
    config: dict[str, object],
) -> bool:
    """
    Stand-in for the frontend integration's ``async_setup`` (core's own name).

    Core puts a fresh :class:`UrlManager` per run on ``hass.data`` keyed by
    :data:`DATA_EXTRA_MODULE_URL`, wired to a listener that tells the dashboards
    about a change; the shim records the change into ``hass.frontend_changes``
    so a test can see that a registration really fired the reload point.
    """
    hass.data[DATA_EXTRA_MODULE_URL] = UrlManager(
        lambda change_type, url: hass.frontend_changes.append((change_type, url)),
        list(config.get("extra_module_url", [])),  # type: ignore[assignment]
    )
    return True


class Panel:
    """
    Core's panel record (``components/frontend/__init__.py``).

    The fields are the ones the frontend reads back over the
    ``get_panels`` command: the component that owns the panel, its title and
    icon, the url path it is served under, the config it hands to the web
    component, and the two flags that decide who may see it.
    """

    def __init__(
        self,
        component_name: str,
        sidebar_title: str | None,
        sidebar_icon: str | None,
        sidebar_default_visible: bool,
        frontend_url_path: str | None,
        config: dict[str, Any] | None,
        require_admin: bool,
        config_panel_domain: str | None,
        show_in_sidebar: bool,
    ) -> None:
        """Bind the panel to its fields, the way core's constructor does."""
        self.component_name = component_name
        self.sidebar_title = sidebar_title
        self.sidebar_icon = sidebar_icon
        self.sidebar_default_visible = sidebar_default_visible
        self.frontend_url_path = frontend_url_path or component_name
        self.config = config
        self.require_admin = require_admin
        self.config_panel_domain = config_panel_domain
        self.show_in_sidebar = show_in_sidebar


def async_register_built_in_panel(
    hass: HomeAssistant,
    component_name: str,
    sidebar_title: str | None = None,
    sidebar_icon: str | None = None,
    sidebar_default_visible: bool = True,
    frontend_url_path: str | None = None,
    config: dict[str, Any] | None = None,
    require_admin: bool = False,
    *,
    update: bool = False,
    config_panel_domain: str | None = None,
    show_in_sidebar: bool = True,
) -> None:
    """
    Register a built-in panel (core's ``components/frontend``).

    Core refuses to overwrite a panel of another owner unless ``update`` is
    asked for -- the ``ValueError`` is what the integration's registration has
    to live with.
    """
    panel = Panel(
        component_name,
        sidebar_title,
        sidebar_icon,
        sidebar_default_visible,
        frontend_url_path,
        config,
        require_admin,
        config_panel_domain,
        show_in_sidebar,
    )
    panels = hass.data.setdefault(DATA_PANELS, {})
    if not update and (existing := panels.get(panel.frontend_url_path)) is not None:
        msg = (
            f"Overwriting panel {panel.frontend_url_path} owned by"
            f" {existing.component_name}"
        )
        raise ValueError(msg)
    panels[panel.frontend_url_path] = panel
    hass.bus.async_fire(EVENT_PANELS_UPDATED)


def async_remove_panel(
    hass: HomeAssistant,
    frontend_url_path: str,
    *,
    warn_if_unknown: bool = True,
) -> None:
    """Remove a built-in panel (core's ``components/frontend``)."""
    panel = hass.data.get(DATA_PANELS, {}).pop(frontend_url_path, None)
    if panel is None:
        if warn_if_unknown:
            hass.frontend_changes.append(("removed unknown", frontend_url_path))
        return
    hass.bus.async_fire(EVENT_PANELS_UPDATED)


def async_panel_exists(hass: HomeAssistant, frontend_url_path: str) -> bool:
    """Return whether a panel is registered for the url path."""
    return frontend_url_path in hass.data.get(DATA_PANELS, {})


async def async_register_custom_panel(
    hass: HomeAssistant,
    frontend_url_path: str,
    webcomponent_name: str,
    sidebar_title: str | None = None,
    sidebar_icon: str | None = None,
    js_url: str | None = None,
    module_url: str | None = None,
    embed_iframe: bool = False,
    trust_external: bool = False,
    config: dict[str, Any] | None = None,
    require_admin: bool = False,
    config_panel_domain: str | None = None,
    handle_safe_area: bool = False,
) -> None:
    """
    Register a custom panel (core's ``components/panel_custom``).

    Core's own function builds the ``_panel_custom`` block of the panel config
    -- the name of the web component, the iframe flags and the url of the
    module -- and hands the whole thing to the frontend integration. It is a
    coroutine in core, and it refuses a panel without a script and a config
    that is not a mapping.
    """
    if js_url is None and module_url is None:
        msg = "Either js_url, module_url or html_url is required."
        raise ValueError(msg)
    if config is not None and not isinstance(config, dict):
        msg = "Config needs to be a dictionary."
        raise ValueError(msg)
    custom_panel_config: dict[str, Any] = {
        "name": webcomponent_name,
        "embed_iframe": embed_iframe,
        "trust_external": trust_external,
        "handle_safe_area": handle_safe_area,
    }
    if js_url is not None:
        custom_panel_config["js_url"] = js_url
    if module_url is not None:
        custom_panel_config["module_url"] = module_url
    panel_config = dict(config) if config is not None else {}
    panel_config["_panel_custom"] = custom_panel_config
    async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title=sidebar_title,
        sidebar_icon=sidebar_icon,
        frontend_url_path=frontend_url_path,
        config=panel_config,
        require_admin=require_admin,
        config_panel_domain=config_panel_domain,
    )


# --- Module injection --------------------------------------------------------


class FlowRequired(probatio.Required):
    """
    Core's ``homeassistant.data_entry_flow.Required`` (core ``data_entry_flow.py``:64).

    Core's marker carries a ``visible`` condition: unless the condition matches
    the other fields, the field is not rendered, is treated as optional and its
    value is omitted from the submitted data. The shim keeps the condition, so
    a test can check that a form declares it -- the rendering happens in the
    frontend.
    """

    def __init__(
        self,
        *args: object,
        visible: object = None,
        **kwargs: object,
    ) -> None:
        """Bind the marker and its visibility condition."""
        super().__init__(*args, **kwargs)
        self.visible = visible


class FlowOptional(probatio.Optional):
    """Core's ``homeassistant.data_entry_flow.Optional`` (core ``data_entry-flow.py``:83)."""

    def __init__(
        self,
        *args: object,
        visible: object = None,
        **kwargs: object,
    ) -> None:
        """Bind the marker and its visibility condition."""
        super().__init__(*args, **kwargs)
        self.visible = visible


class Event:
    """Core's ``homeassistant.core.Event``: an event type plus its ``data``."""

    def __init__(self, event_type: str, data: Mapping[str, Any]) -> None:
        """Keep the event type and its data, the two fields the bridge reads."""
        self.event_type = event_type
        self.data = data


def callback(func: Any) -> Any:
    """Core's ``homeassistant.core.callback``: mark a function as loop-safe."""
    func._hass_callback = True
    return func


def async_track_state_change_event(
    hass: HomeAssistant,
    entity_ids: str | list[str],
    action: object,
) -> Callable[[], None]:
    """
    Core's ``helpers/event.py`` ``async_track_state_change_event`` (a function).

    The action receives one ``state_changed`` :class:`Event`; the return value
    removes the listener again. Core runs a non-``@callback`` action in the
    executor, so the shim refuses one: that is the call shape real core needs.
    """
    if not getattr(action, "_hass_callback", False):
        msg = "async_track_state_change_event: the action must be a @callback"
        raise TypeError(msg)
    return hass._track_state_change(entity_ids, action)


def _timers(hass: HomeAssistant) -> list[list[object]]:
    """Return the timers planned through :func:`async_track_point_in_utc_time`."""
    if not hasattr(hass, "_lerntausch_timers"):
        hass._lerntausch_timers = []  # type: ignore[attr-defined]
    return hass._lerntausch_timers  # type: ignore[attr-defined, no-any-return]


def async_track_point_in_utc_time(
    hass: HomeAssistant,
    action: object,
    point_in_time: datetime,
) -> Callable[[], None]:
    """
    Core's ``helpers/event.py`` ``async_track_point_in_utc_time``.

    The shim runs nothing on its own: a test reads the planned timers with
    :func:`planned_timers` and fires them with :func:`fire_timers`. The return
    value cancels the timer, as in core.
    """
    if point_in_time.tzinfo is None:
        msg = "async_track_point_in_utc_time: the point in time must be aware"
        raise TypeError(msg)
    timer: list[object] = [point_in_time, action]
    timers = _timers(hass)
    timers.append(timer)
    return lambda: timer in timers and timers.remove(timer)  # type: ignore[func-returns-value]


def planned_timers(hass: HomeAssistant) -> list[datetime]:
    """Return the points in time of the timers still planned for ``hass``."""
    return [timer[0] for timer in _timers(hass)]  # type: ignore[misc]


def fire_timers(hass: HomeAssistant, until: datetime) -> int:
    """Run every planned timer due at ``until``; return how many ran."""
    due = [timer for timer in _timers(hass) if timer[0] <= until]  # type: ignore[operator]
    for timer in due:
        _timers(hass).remove(timer)
        result = timer[1](timer[0])  # type: ignore[operator]
        if asyncio.iscoroutine(result):
            asyncio.run(result)
    return len(due)


#: The zone ``homeassistant.util.dt`` works in (core: the configured zone).
_DT_ZONE: list[tzinfo] = [UTC]
#: A frozen "now" for tests, ``None`` for the real clock.
_DT_NOW: list[datetime | None] = [None]


def dt_get_default_time_zone() -> tzinfo:
    """Core's ``dt_util.get_default_time_zone``."""
    return _DT_ZONE[0]


def dt_set_default_time_zone(zone: tzinfo) -> None:
    """Core's ``dt_util.set_default_time_zone``."""
    _DT_ZONE[0] = zone


def dt_now(time_zone: tzinfo | None = None) -> datetime:
    """Core's ``dt_util.now``: an aware datetime in the default zone."""
    frozen = _DT_NOW[0]
    moment = frozen if frozen is not None else datetime.now(UTC)
    return moment.astimezone(time_zone or _DT_ZONE[0])


def freeze_now(moment: datetime | None) -> None:
    """Freeze ``dt_util.now`` at ``moment`` (``None`` thaws it)."""
    _DT_NOW[0] = moment


class ConfigEntryChange(StrEnum):
    """Core's ``config_entries.ConfigEntryChange``: what a dispatched change was."""

    ADDED = "added"
    REMOVED = "removed"
    UPDATED = "updated"


#: Core's ``config_entries.SIGNAL_CONFIG_ENTRY_CHANGED``.
SIGNAL_CONFIG_ENTRY_CHANGED = "config_entry_changed"


def async_dispatcher_connect(
    hass: HomeAssistant,
    signal: str,
    target: Callable[..., object],
) -> Callable[[], None]:
    """
    Core's ``helpers/dispatcher.py`` ``async_dispatcher_connect``.

    The target is remembered per signal; the return value disconnects it again.
    Core's unsubscribe is not idempotent either, so the shim raises on a second call.
    """
    targets = hass._dispatcher.setdefault(signal, [])  # noqa: SLF001
    targets.append(target)
    return lambda: targets.remove(target)


def async_dispatcher_send(hass: HomeAssistant, signal: str, *args: object) -> None:
    """Call every target connected to ``signal`` with ``args`` (core's send)."""
    for target in list(hass._dispatcher.get(signal, [])):  # noqa: SLF001
        target(*args)


def _flatten(prefix: str, value: object, out: dict[str, str]) -> None:
    """Flatten one translation tree into core's dotted keys."""
    if isinstance(value, dict):
        for key, inner in value.items():
            _flatten(f"{prefix}.{key}", inner, out)
    elif isinstance(value, str):
        out[prefix] = value


async def async_get_translations(
    hass: HomeAssistant,
    language: str,
    category: str,
    integrations: Iterable[str] | None = None,
) -> dict[str, str]:
    """
    Core's ``helpers.translation.async_get_translations``, read from the files.

    Core reads ``custom_components/<domain>/translations/<language>.json`` and
    answers the flattened keys of one category
    (``component.<domain>.<category>.<key>...``); a language without a file
    answers nothing here, the caller merges English itself.
    """
    out: dict[str, str] = {}
    for domain in integrations or ():
        file = ("custom_components", domain, "translations", f"{language}.json")
        path = Path(hass.config.path(*file))
        if not path.is_file():
            continue
        tree = json.loads(path.read_text(encoding="utf-8"))
        if category in tree:
            _flatten(f"component.{domain}.{category}", tree[category], out)
    return out


def _install_homeassistant_shim() -> None:
    """
    Insert the fake ``homeassistant`` package tree into ``sys.modules``.

    Installing twice would leave **two** sets of classes in the process: the
    modules already imported would hold the first set while a later import
    would find the second -- and a test comparing an exception raised by the
    integration with the one it imported would compare two different classes.
    The installation is therefore idempotent, which is what lets
    ``tests/logic/conftest.py`` load this file by path (pytest imports every
    ``conftest.py`` under the same module name).
    """
    if getattr(sys.modules.get("homeassistant"), "_lerntausch_shim", False):
        return
    names = [
        "homeassistant",
        "homeassistant.components",
        "homeassistant.components.button",
        "homeassistant.components.frontend",
        "homeassistant.components.http",
        "homeassistant.components.number",
        "homeassistant.components.panel_custom",
        "homeassistant.components.persistent_notification",
        "homeassistant.components.sensor",
        "homeassistant.components.websocket_api",
        "homeassistant.config_entries",
        "homeassistant.data_entry_flow",
        "homeassistant.const",
        "homeassistant.core",
        "homeassistant.exceptions",
        "homeassistant.helpers",
        "homeassistant.helpers.config_validation",
        "homeassistant.helpers.device_registry",
        "homeassistant.helpers.dispatcher",
        "homeassistant.helpers.entity",
        "homeassistant.helpers.entity_component",
        "homeassistant.helpers.entity_platform",
        "homeassistant.helpers.entity_registry",
        "homeassistant.helpers.event",
        "homeassistant.helpers.selector",
        "homeassistant.helpers.storage",
        "homeassistant.helpers.translation",
        "homeassistant.loader",
        "homeassistant.util",
        "homeassistant.util.dt",
    ]
    modules = {name: ModuleType(name) for name in names}

    root = modules["homeassistant"]
    root.HomeAssistant = HomeAssistant
    root.ConfigEntry = ConfigEntry
    root.const = modules["homeassistant.const"]
    root.components = modules["homeassistant.components"]
    root.config_entries = modules["homeassistant.config_entries"]
    root.core = modules["homeassistant.core"]
    root.exceptions = modules["homeassistant.exceptions"]
    root.helpers = modules["homeassistant.helpers"]
    root.websocket_api = modules["homeassistant.components.websocket_api"]

    core = modules["homeassistant.core"]
    core.HomeAssistant = HomeAssistant
    core.Context = Context
    core.ServiceCall = ServiceCall
    core.SupportsResponse = SupportsResponse
    core.Event = Event
    core.callback = callback

    data_entry_flow = modules["homeassistant.data_entry_flow"]
    data_entry_flow.Required = FlowRequired
    data_entry_flow.Optional = FlowOptional
    data_entry_flow.AbortFlow = AbortFlowError

    config_entries = modules["homeassistant.config_entries"]
    config_entries.ConfigFlow = ConfigFlow
    config_entries.ConfigEntry = ConfigEntry
    config_entries.ConfigEntryState = ConfigEntryState
    config_entries.ConfigFlowResult = ConfigFlowResult
    config_entries.ConfigEntryAuthFailed = ConfigEntryAuthFailedError
    config_entries.ConfigSubentry = ConfigSubentry
    config_entries.ConfigSubentryFlow = ConfigSubentryFlow
    config_entries.SubentryFlowResult = SubentryFlowResult
    config_entries.OptionsFlow = OptionsFlow
    config_entries.OptionsFlowWithReload = OptionsFlowWithReload
    config_entries.UnknownEntry = UnknownEntryError
    config_entries.UnknownSubEntry = UnknownSubEntryError
    config_entries.ConfigEntryChange = ConfigEntryChange
    config_entries.SIGNAL_CONFIG_ENTRY_CHANGED = SIGNAL_CONFIG_ENTRY_CHANGED

    exceptions = modules["homeassistant.exceptions"]
    exceptions.HomeAssistantError = HomeAssistantError
    exceptions.ConfigEntryError = ConfigEntryError
    exceptions.ConfigEntryAuthFailed = ConfigEntryAuthFailedError
    exceptions.ServiceValidationError = ServiceValidationError
    exceptions.Unauthorized = UnauthorizedError

    # Core's loader: the installed integration of a domain and the release its
    # manifest names (**AP77** reads the release of the installed ChoreOps).
    loader = modules["homeassistant.loader"]
    loader.Integration = Integration
    loader.IntegrationNotFound = IntegrationNotFoundError
    loader.async_get_integration = async_get_installed_integration

    websocket_api = modules["homeassistant.components.websocket_api"]
    websocket_api.async_register_command = async_register_ws_command
    websocket_api.async_response = async_response
    websocket_api.websocket_command = cmd
    websocket_api.Connection = Connection
    websocket_api.ActiveConnection = Connection
    websocket_api.User = User

    helpers = modules["homeassistant.helpers"]
    helpers.config_validation = modules["homeassistant.helpers.config_validation"]
    helpers.device_registry = modules["homeassistant.helpers.device_registry"]
    helpers.dispatcher = modules["homeassistant.helpers.dispatcher"]
    modules["homeassistant.helpers.dispatcher"].async_dispatcher_connect = (
        async_dispatcher_connect
    )
    modules["homeassistant.helpers.dispatcher"].async_dispatcher_send = async_dispatcher_send
    helpers.entity = modules["homeassistant.helpers.entity"]
    helpers.entity_component = modules["homeassistant.helpers.entity_component"]
    helpers.entity_platform = modules["homeassistant.helpers.entity_platform"]
    helpers.entity_registry = modules["homeassistant.helpers.entity_registry"]
    helpers.event = modules["homeassistant.helpers.event"]
    modules["homeassistant.helpers.event"].async_track_state_change_event = (
        async_track_state_change_event
    )
    modules["homeassistant.helpers.event"].async_track_point_in_utc_time = (
        async_track_point_in_utc_time
    )
    dt_module = modules["homeassistant.util.dt"]
    dt_module.now = dt_now
    dt_module.get_default_time_zone = dt_get_default_time_zone
    dt_module.set_default_time_zone = dt_set_default_time_zone
    modules["homeassistant.util"].dt = dt_module
    root.util = modules["homeassistant.util"]
    helpers.selector = modules["homeassistant.helpers.selector"]
    helpers.storage = modules["homeassistant.helpers.storage"]

    selector = modules["homeassistant.helpers.selector"]
    selector.Selector = Selector
    selector.TextSelector = TextSelector
    selector.NumberSelector = NumberSelector
    selector.NumberSelectorConfig = NumberSelectorConfig
    selector.NumberSelectorMode = NumberSelectorMode
    selector.EntitySelector = EntitySelector
    selector.ConfigEntrySelector = ConfigEntrySelector
    selector.SelectSelector = SelectSelector
    selector.SelectSelectorConfig = SelectSelectorConfig
    selector.SelectSelectorMode = SelectSelectorMode
    selector.SelectOptionDict = SelectOptionDict
    selector.TextSelectorConfig = TextSelectorConfig
    selector.NumberSelectorConfig = NumberSelectorConfig
    selector.EntitySelectorConfig = EntitySelectorConfig
    selector.ConfigEntrySelectorConfig = ConfigEntrySelectorConfig
    selector.BooleanSelector = BooleanSelector
    selector.BooleanSelectorConfig = BooleanSelectorConfig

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

    entity = modules["homeassistant.helpers.entity"]
    entity.Entity = Entity
    entity_registry = modules["homeassistant.helpers.entity_registry"]
    entity_registry.RegistryEntry = RegistryEntry
    entity_registry.EntityRegistry = EntityRegistry
    entity_registry.async_get = async_get_entity_registry
    entity_registry.async_entries_for_config_entry = async_entries_for_config_entry
    platform = modules["homeassistant.helpers.entity_platform"]
    platform.EntityPlatform = EntityPlatform
    platform.AddConfigEntryEntitiesCallback = AddConfigEntryEntitiesCallback
    platform.AddEntitiesCallback = AddEntitiesCallback
    component = modules["homeassistant.helpers.entity_component"]
    component.EntityComponent = EntityComponent

    const = modules["homeassistant.const"]
    const.EntityCategory = EntityCategory
    const.EVENT_HOMEASSISTANT_STOP = "homeassistant_stop"
    # Core's ``homeassistant/const.py``: the event the frontend fires when a
    # panel came or went (``components/frontend/__init__.py``).
    const.EVENT_PANELS_UPDATED = EVENT_PANELS_UPDATED

    http = modules["homeassistant.components.http"]
    http.StaticPathConfig = StaticPathConfig

    frontend = modules["homeassistant.components.frontend"]
    frontend.async_setup = async_setup_frontend
    frontend.DATA_EXTRA_MODULE_URL = DATA_EXTRA_MODULE_URL
    frontend.DATA_PANELS = DATA_PANELS
    frontend.UrlManager = UrlManager
    frontend.add_extra_js_url = add_extra_js_url
    frontend.remove_extra_js_url = remove_extra_js_url
    frontend.async_register_built_in_panel = async_register_built_in_panel
    frontend.async_remove_panel = async_remove_panel
    frontend.async_panel_exists = async_panel_exists

    # Core's ``components/panel_custom``: the documented way to get an
    # integration-owned page out of the settings (AP21).
    panel_custom = modules["homeassistant.components.panel_custom"]
    panel_custom.async_register_panel = async_register_custom_panel

    notifications = modules["homeassistant.components.persistent_notification"]
    notifications.DOMAIN = PERSISTENT_NOTIFICATION_DOMAIN
    # core's ``components/persistent_notification/const.py``:28, the key its
    # ``Notification`` TypedDict and its store use; ``notify.delivery`` sends it as
    # ``data[ATTR_NOTIFICATION_ID]`` because that is the one key core's
    # ``notify.persistent_notification`` handler reads back
    # (``components/notify/services.py``:42) and re-uses as the id.
    notifications.ATTR_NOTIFICATION_ID = ATTR_NOTIFICATION_ID
    notifications.async_create = async_create
    notifications.async_dismiss = async_dismiss

    sensors = modules["homeassistant.components.sensor"]
    sensors.SensorEntity = SensorEntity
    numbers = modules["homeassistant.components.number"]
    numbers.NumberEntity = NumberEntity
    buttons = modules["homeassistant.components.button"]
    buttons.ButtonEntity = ButtonEntity

    storage = modules["homeassistant.helpers.storage"]
    storage.Store = Store
    translation = modules["homeassistant.helpers.translation"]
    translation.async_get_translations = async_get_translations
    helpers.translation = translation

    for name in names:
        sys.modules[name] = modules[name]
    root._lerntausch_shim = True  # type: ignore[attr-defined]


_INSTALL_STARTED = _install_homeassistant_shim()

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

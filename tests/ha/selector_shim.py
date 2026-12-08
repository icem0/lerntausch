"""
The selector surface of ``homeassistant.helpers.selector`` (AP24).

Core's config flows render a **selector** instead of a plain text field: the
frontend asks for the selector's *type* and *config* and draws the matching
input -- a dropdown for a ``select``, a picker for an ``entity``, and so on.
Core's own integrations put those selector objects straight into a
``probatio.Schema`` (``components/anglian_water/config_flow.py``:37,
``components/lastfm/config_flow.py``:114), so a flow can offer a real dropdown.

This module mirrors the part of core's ``helpers/selector.py`` the LernTausch
flows use, so the tests exercise the same call shape:

* :class:`Selector` -- the base class with the ``CONFIG_SCHEMA`` and the
  ``__call__`` that validates a submitted value (``helpers/selector.py``:105),
* :class:`TextSelector`, :class:`NumberSelector`, :class:`EntitySelector`,
  :class:`ConfigEntrySelector` -- the types the flows use,
* :class:`SelectSelector` with :class:`SelectSelectorConfig` -- the dropdown
  whose ``options`` carry the real data (a child, an account, a task kind),
* :class:`SelectOptionDict` and :class:`SelectSelectorMode` -- the option shape
  and the dropdown/list modes.

What the shim deliberately does **not** model: the registry of selector types
(``SELECTORS``), the frontend's rendering, and the entity filter's evaluation
against real entities. The flows only ever *build* a selector and hand it to
core, so the shim has to construct them and validate a submitted value -- which
is what the tests check.
"""

from __future__ import annotations

from typing import Any, TypedDict

import probatio

__all__ = [
    "ConfigEntrySelector",
    "ConfigEntrySelectorConfig",
    "EntitySelector",
    "EntitySelectorConfig",
    "NumberSelector",
    "NumberSelectorConfig",
    "SelectOptionDict",
    "SelectSelector",
    "SelectSelectorConfig",
    "SelectSelectorMode",
    "Selector",
    "TextSelector",
    "TextSelectorConfig",
]


class SelectorConfig(TypedDict, total=False):
    """Core's ``BaseSelectorConfig``: the one key every selector config has."""

    read_only: bool


class TextSelectorConfig(SelectorConfig, total=False):
    """Core's ``TextSelectorConfig`` (``helpers/selector.py``:2291)."""

    multiline: bool
    prefix: str
    suffix: str
    type: str


class NumberSelectorConfig(SelectorConfig, total=False):
    """Core's ``NumberSelectorConfig`` (``helpers/selector.py``:1509)."""

    min: float
    max: float
    step: float | str
    unit_of_measurement: str
    mode: str


class EntitySelectorConfig(SelectorConfig, total=False):
    """Core's ``EntitySelectorConfig`` (``helpers/selector.py``:1127)."""

    integration: str
    domain: str | list[str]
    device_class: str | list[str]
    filter: list[dict[str, Any]]
    multiple: bool
    exclude_entities: list[str]
    include_entities: list[str]


class ConfigEntrySelectorConfig(SelectorConfig, total=False):
    """Core's ``ConfigEntrySelectorConfig`` (``helpers/selector.py``:782)."""

    integration: str


class SelectOptionDict(TypedDict):
    """Core's ``SelectOptionDict`` (``helpers/selector.py``:1954)."""

    value: str
    label: str


class SelectSelectorConfig(SelectorConfig, total=False):
    """Core's ``SelectSelectorConfig`` (``helpers/selector.py``:1968)."""

    options: list[SelectOptionDict] | list[str]
    multiple: bool
    custom_value: bool
    mode: str
    translation_key: str
    sort: bool


class SelectSelectorMode:
    """Core's ``SelectSelectorMode`` (``helpers/selector.py``:1961)."""

    LIST = "list"
    DROPDOWN = "dropdown"
    DROPDOWN_MULTIPLE = "dropdown_multiple"


class Selector:
    """
    Core's selector base class (``helpers/selector.py``:105).

    Core's ``__init__`` validates the config against the type's
    ``CONFIG_SCHEMA``; the shim keeps the config as given, because the flows
    build the config themselves and a test asserts on what they built.
    """

    selector_type: str = ""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """Bind the selector to its config."""
        self.config = config or {}

    def __eq__(self, other: object) -> bool:
        """Compare two selectors by their type and config (core compares both)."""
        if not isinstance(other, Selector):
            return NotImplemented
        return self.selector_type == other.selector_type and self.config == other.config

    def __call__(self, data: Any) -> Any:
        """Validate the submitted value (core's every selector does this)."""
        return data


class TextSelector(Selector):
    """Core's ``TextSelector`` (``helpers/selector.py``:2291)."""

    selector_type = "text"

    def __call__(self, data: Any) -> str:
        """Return the submitted text, validated as a string (core's shape)."""
        return probatio.Schema(str)(data)


class NumberSelector(Selector):
    """Core's ``NumberSelector`` (``helpers/selector.py``:1509)."""

    selector_type = "number"

    def __call__(self, data: Any) -> float:
        """Return the submitted number, bounded by the config's min/max."""
        value = probatio.Coerce(float)(data)
        if "min" in self.config and value < self.config["min"]:
            raise probatio.Invalid("Value is too small")
        if "max" in self.config and value > self.config["max"]:
            raise probatio.Invalid("Value is too large")
        return value


class EntitySelector(Selector):
    """Core's ``EntitySelector`` (``helpers/selector.py``:1146)."""

    selector_type = "entity"

    def __call__(self, data: Any) -> str:
        """Return the submitted entity id (core validates the shape only)."""
        return probatio.Schema(str)(data)


class ConfigEntrySelector(Selector):
    """Core's ``ConfigEntrySelector`` (``helpers/selector.py``:782)."""

    selector_type = "config_entry"

    def __call__(self, data: Any) -> str:
        """Return the submitted config entry id (core validates the shape only)."""
        return probatio.Schema(str)(data)


class SelectSelector(Selector):
    """
    Core's ``SelectSelector`` (``helpers/selector.py``:1979).

    The dropdown: its ``options`` carry the real data (a child's name, an
    account's name), and ``custom_value`` decides whether a value outside the
    list is accepted -- core's own flows use that to offer the known accounts
    *and* let a new one be typed (``components/lastfm/config_flow.py``:114).
    """

    selector_type = "select"

    def __call__(self, data: Any) -> Any:
        """Return the submitted value, refusing one outside the option list."""
        options = self.config.get("options") or []
        if self.config.get("custom_value"):
            return data
        allowed = [
            option["value"] if isinstance(option, dict) else option for option in options
        ]
        if data not in allowed:
            msg = f"Value {data!r} is not a valid option"
            raise probatio.Invalid(msg)
        return data

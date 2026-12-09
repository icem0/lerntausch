"""
The selector surface of ``homeassistant.helpers.selector`` (AP24).

Core's config flows render a **selector** instead of a plain text field: the
frontend asks for the selector's *type* and *config* and draws the matching
input -- a dropdown for a ``select``, a number box for a ``number``, and so on.
Core's own integrations put those selector objects straight into a
``probatio.Schema`` (``components/anglian_water/config_flow.py``:37,
``components/lastfm/config_flow.py``:114), so a flow can offer a real input.

This module mirrors the part of core's ``helpers/selector.py`` the LernTausch
flows use, so the tests exercise the same call shape:

* :class:`Selector` -- the base class with the ``CONFIG_SCHEMA`` and the
  ``__call__`` that validates a submitted value (``helpers/selector.py``:105),
* :class:`TextSelector`, :class:`NumberSelector`, :class:`EntitySelector`,
  :class:`ConfigEntrySelector` -- the types the flows use,
* :class:`SelectSelector` with :class:`SelectSelectorConfig` -- the dropdown
  whose ``options`` carry the real data (a child, an account, a task kind),
* :class:`NumberSelectorMode` -- ``box`` (the number input) or ``slider``,
* :class:`SelectOptionDict` and :class:`SelectSelectorMode` -- the option shape
  and the dropdown/list modes.
* :class:`BooleanSelector` with :class:`BooleanSelectorConfig` -- the switch of
  the parent form (AP55); core registers the selector type ``boolean``.

**The shim mirrors core's behaviour, not the intent.** Two details matter for
that:

* core's ``NumberSelector`` coerces to **float** (``probatio.Coerce(float)``)
  and refuses a value outside ``min``/``max``;
* core's ``SelectSelectorMode`` knows **only** ``list`` and ``dropdown`` -- a
  multiple selection is the ``multiple`` flag of the config, not a third mode
  (``components/workday/config_flow.py``:173 uses
  ``SelectSelectorConfig(options=..., multiple=True, mode=DROPDOWN)``). The
  shim therefore does **not** offer a ``dropdown_multiple`` mode: core has
  none, and a shim that invents one hides the ``AttributeError`` a real Home
  Assistant would raise.

What the shim deliberately does **not** model: the registry of selector types
(``SELECTORS``), the config schemas core validates a selector config with
(core keeps the config as built, because the flows build the config themselves
and a test asserts on what they built), the frontend's rendering, and the
entity filter's evaluation against real entities. The flows only ever *build* a
selector and hand it to core, so the shim has to construct them and validate a
submitted value -- which is what the tests check.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, TypedDict

import probatio

__all__ = [
    "BooleanSelector",
    "BooleanSelectorConfig",
    "ConfigEntrySelector",
    "ConfigEntrySelectorConfig",
    "EntitySelector",
    "EntitySelectorConfig",
    "NumberSelector",
    "NumberSelectorConfig",
    "NumberSelectorMode",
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
    autocomplete: str
    multiple: bool


class NumberSelectorConfig(SelectorConfig, total=False):
    """Core's ``NumberSelectorConfig`` (``helpers/selector.py``:1509)."""

    min: float
    max: float
    step: float | str
    unit_of_measurement: str
    mode: NumberSelectorMode
    translation_key: str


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


class BooleanSelectorConfig(SelectorConfig, total=False):
    """
    Core's ``BooleanSelectorConfig`` (``helpers/selector.py``:557).

    Core's class adds **no** key: a switch has nothing to configure beyond the
    one ``read_only`` of the base config.
    """


class SelectOptionDict(TypedDict):
    """Core's ``SelectOptionDict`` (``helpers/selector.py``:1954)."""

    value: str
    label: str


class SelectSelectorConfig(SelectorConfig, total=False):
    """Core's ``SelectSelectorConfig`` (``helpers/selector.py``:1968)."""

    options: list[SelectOptionDict] | list[str]
    multiple: bool
    custom_value: bool
    mode: SelectSelectorMode
    translation_key: str
    sort: bool


class SelectSelectorMode(StrEnum):
    """Core's ``SelectSelectorMode`` (``helpers/selector.py``:1961)."""

    LIST = "list"
    DROPDOWN = "dropdown"


class NumberSelectorMode(StrEnum):
    """Core's ``NumberSelectorMode`` (``helpers/selector.py``:1489)."""

    BOX = "box"
    SLIDER = "slider"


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

    def serialize(self) -> dict[str, dict[str, Any]]:
        """Serialize the selector for ``to_field_list`` (core: ``helpers/selector.py``:86)."""
        return {"selector": {self.selector_type: self.config}}


class TextSelector(Selector):
    """Core's ``TextSelector`` (``helpers/selector.py``:2291)."""

    selector_type = "text"

    def __call__(self, data: Any) -> str | list[str]:
        """Return the submitted text (core coerces nothing, it only checks)."""
        if not self.config.get("multiple"):
            text: str = probatio.Schema(str)(data)
            return text
        if not isinstance(data, list):
            msg = "Value should be a list"
            raise probatio.Invalid(msg)
        return [probatio.Schema(str)(item) for item in data]


class NumberSelector(Selector):
    """Core's ``NumberSelector`` (``helpers/selector.py``:1509)."""

    selector_type = "number"

    def __call__(self, data: Any) -> float:
        """Return the submitted number, bounded by the config's min/max."""
        value: float = probatio.Coerce(float)(data)
        if "min" in self.config and value < self.config["min"]:
            msg = f"Value {value} is too small"
            raise probatio.Invalid(msg)
        if "max" in self.config and value > self.config["max"]:
            msg = f"Value {value} is too large"
            raise probatio.Invalid(msg)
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


class BooleanSelector(Selector):
    """
    Core's ``BooleanSelector`` (``helpers/selector.py``:561).

    The switch the frontend sends as ``true``/``false``; core coerces with
    ``probatio.Coerce(bool)``, which means a non-empty string is ``True`` -- the
    browser sends a real boolean, so this is core's own behaviour, not a shim
    invention.
    """

    selector_type = "boolean"

    def __call__(self, data: Any) -> bool:
        """Return the submitted switch value (core coerces to ``bool``)."""
        value: bool = probatio.Coerce(bool)(data)
        return value


class SelectSelector(Selector):
    """
    Core's ``SelectSelector`` (``helpers/selector.py``:1979).

    The dropdown: its ``options`` carry the real data (a child's name, an
    account's name), and ``custom_value`` decides whether a value outside the
    list is accepted -- core's own flows use that to offer the known accounts
    *and* let a new one be typed (``components/lastfm/config_flow.py``:114).
    A ``multiple`` dropdown takes a **list** of values, each checked on its own.
    """

    selector_type = "select"

    def __call__(self, data: Any) -> Any:
        """Return the submitted value(s), refusing one outside the option list."""
        options = self.config.get("options") or []
        values = [option["value"] if isinstance(option, dict) else option for option in options]
        allowed: probatio.In | probatio.Any = probatio.In(values)
        if self.config.get("custom_value"):
            allowed = probatio.Any(allowed, str)
        if not self.config.get("multiple"):
            return allowed(probatio.Schema(str)(data))
        if not isinstance(data, list):
            msg = "Value should be a list"
            raise probatio.Invalid(msg)
        return [allowed(probatio.Schema(str)(item)) for item in data]

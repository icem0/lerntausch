"""
JSON decoding helpers for LernTausch model documents (AP02).

Plain converters from parsed JSON values (objects, arrays, primitives) to the
plain Python values the models use. They know nothing about the model classes,
so ``models.py`` can import them without an import cycle. Every helper raises
``ValueError`` naming the offending key on invalid input.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import fields
from datetime import datetime
from typing import TYPE_CHECKING

from .validation import validate_text

if TYPE_CHECKING:
    from typing import Any


def _expect_keys(
    data: Mapping[str, object],
    cls: type,
    label: str,
    optional: tuple[str, ...] = (),
) -> None:
    """
    Reject documents with missing or unknown keys for a dataclass.

    ``optional`` names keys a document may leave out; those fields keep the
    model's default, which is how the optional ``Child.ha_user_id`` link of AP13
    stays compatible with documents written before it existed.
    """
    required = {field.name for field in fields(cls)}
    missing = sorted(required - set(data) - set(optional))
    unknown = sorted(set(data) - required)
    if missing:
        msg = f"{label}: missing keys {missing}"
        raise ValueError(msg)
    if unknown:
        msg = f"{label}: unknown keys {unknown}"
        raise ValueError(msg)


def _as_mapping(value: object, label: str) -> dict[str, object]:
    """Return ``value`` as a plain string-keyed dict or raise ``ValueError``."""
    if not isinstance(value, Mapping):
        msg = f"{label}: expected a JSON object, got {type(value).__name__}"
        raise ValueError(msg)
    result: dict[str, object] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            msg = f"{label}: expected a string key, got {type(key).__name__}"
            raise ValueError(msg)
        result[key] = item
    return result


def _as_str(data: Mapping[str, object], key: str) -> str:
    """Read a required string field."""
    value = data[key]
    if not isinstance(value, str):
        msg = f"{key}: expected a string, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_int(data: Mapping[str, object], key: str) -> int:
    """Read a required integer field, rejecting booleans."""
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{key}: expected an integer, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_bool(data: Mapping[str, object], key: str) -> bool:
    """Read a required boolean field."""
    value = data[key]
    if not isinstance(value, bool):
        msg = f"{key}: expected a boolean, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_optional_bool(
    data: Mapping[str, object],
    key: str,
    default: bool = False,
) -> bool:
    """Read an optional boolean field, ``default`` when it is absent or ``null``."""
    value = data.get(key, default)
    if value is None:
        return default
    if not isinstance(value, bool):
        msg = f"{key}: expected a boolean or null, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_optional_str(
    data: Mapping[str, object],
    key: str,
    default: str | None = None,
) -> str | None:
    """Read an optional string field that may be ``null`` or absent (``default``)."""
    value = data.get(key, default)
    if value is None:
        return None
    if not isinstance(value, str):
        msg = f"{key}: expected a string or null, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_optional_int(
    data: Mapping[str, object],
    key: str,
    default: int | None = None,
) -> int | None:
    """Read an optional integer field that may be ``null`` or absent (``default``)."""
    value = data.get(key, default)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{key}: expected an integer or null, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_str_tuple(data: Mapping[str, object], key: str) -> tuple[str, ...]:
    """Read a required JSON array of non-empty strings."""
    value = data[key]
    if not isinstance(value, list):
        msg = f"{key}: expected a JSON array, got {type(value).__name__}"
        raise ValueError(msg)
    return tuple(validate_text(item, f"{key}[{index}]") for index, item in enumerate(value))


def _as_optional_str_tuple(
    data: Mapping[str, object],
    key: str,
    default: tuple[str, ...] = (),
) -> tuple[str, ...]:
    """
    Read an optional JSON array of non-empty strings, ``default`` when absent.

    AP58's filter lists (``allowed_task_ids``/``allowed_topics``/
    ``blocked_task_ids``/``blocked_topics``) are optional the same way AP13's
    ``ha_user_id`` is: a document written before AP58 does not carry them and
    still has to load, so an absent key keeps the model's default instead of
    being demanded by ``_expect_keys``.
    """
    value = data.get(key)
    if value is None:
        return default
    if not isinstance(value, list):
        msg = f"{key}: expected a JSON array, got {type(value).__name__}"
        raise ValueError(msg)
    return tuple(validate_text(item, f"{key}[{index}]") for index, item in enumerate(value))


def _as_list(data: Mapping[str, object], key: str) -> list[object]:
    """Read a required JSON array of arbitrary items."""
    value = data[key]
    if not isinstance(value, list):
        msg = f"{key}: expected a JSON array, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def _as_payload(data: Mapping[str, object], key: str) -> dict[str, Any]:
    """Read a required payload object, keeping nested JSON values as-is."""
    value = data[key]
    if not isinstance(value, Mapping):
        msg = f"{key}: expected a JSON object, got {type(value).__name__}"
        raise ValueError(msg)
    payload: dict[str, Any] = {}
    for name, item in value.items():
        if not isinstance(name, str):
            msg = f"{key}: expected a string key, got {type(name).__name__}"
            raise ValueError(msg)
        payload[name] = item
    return payload


def _as_json_value(data: Mapping[str, object], key: str) -> Any:
    """Read an arbitrary JSON value, rejecting non-JSON-safe values."""
    return _json_value(data[key], key)



def _json_value(value: object, label: str) -> Any:
    """Return plain JSON data, rejecting sets, tuples and other objects."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_json_value(item, f"{label}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, Mapping):
        encoded: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                msg = f"{label}: expected a string key, got {type(key).__name__}"
                raise ValueError(msg)
            encoded[key] = _json_value(item, f"{label}[{key!r}]")
        return encoded
    msg = f"{label}: only plain JSON data is allowed, got {type(value).__name__}"
    raise ValueError(msg)


def _require_iso(value: str, label: str) -> None:
    """Ensure ``value`` parses as an ISO-8601 timestamp."""
    try:
        datetime.fromisoformat(value)
    except ValueError as exc:
        msg = f"{label}: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg) from exc


def _require_unique(label: str, items: tuple[str, ...]) -> None:
    """Reject duplicate entries in a tuple of identifiers."""
    duplicates = sorted({item for item in items if items.count(item) > 1})
    if duplicates:
        msg = f"{label}: duplicate entries {duplicates}"
        raise ValueError(msg)

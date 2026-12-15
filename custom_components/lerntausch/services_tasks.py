"""
The actions of the task exchange format.

``lerntausch_export_tasks`` returns the entry's tasks as a ``lerntausch.tasks``
document (JSON, plus an Anki-style table when asked for);
``lerntausch_import_tasks`` writes such a document into the entry's task
subentries, or with ``dry_run`` only checks it. Both are **parent-only** like
the configuration pair of AP22: the tasks carry their solutions.

The export is registered with ``SupportsResponse.ONLY`` (the document is its
output), the import with ``SupportsResponse.OPTIONAL`` (it answers with a
summary a caller may ask for).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .logic.task_exchange_csv import FORMAT_JSON, FORMATS
from .services_schemas import copy_target, require_field, text_value
from .services_target import resolve_entry
from .task_transfer import export_tasks, import_tasks, set_task_image

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = [
    "schema_export_tasks",
    "schema_import_tasks",
    "svc_export_tasks",
    "svc_import_tasks",
    "svc_set_task_image",
]


def _format_value(value: object) -> str:
    """Return the form a call names: JSON or the table form."""
    text = text_value(value, "format")
    if text not in FORMATS:
        msg = f"format: expected one of {list(FORMATS)}, got {text!r}"
        raise ServiceValidationError(msg)
    return text


def _bool_value(value: object, label: str) -> bool:
    """Return a switch value, refusing anything but a boolean."""
    if not isinstance(value, bool):
        msg = f"{label}: expected true or false, got {value!r}"
        raise ServiceValidationError(msg)
    return value


def schema_export_tasks(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate an ``export_tasks`` call: the form and an optional deck name."""
    out: dict[str, object] = {}
    if call_data.get("format") is not None:
        out["format"] = _format_value(call_data["format"])
    for key in ("deck", "set_id"):
        if call_data.get(key) is not None:
            out[key] = text_value(call_data[key], key)
    copy_target(out, call_data)
    return out


def schema_import_tasks(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate an ``import_tasks`` call: the document, its form and ``dry_run``."""
    out: dict[str, object] = {
        "document": text_value(require_field(call_data, "document"), "document"),
    }
    if call_data.get("format") is not None:
        out["format"] = _format_value(call_data["format"])
    if call_data.get("dry_run") is not None:
        out["dry_run"] = _bool_value(call_data["dry_run"], "dry_run")
    for key in ("set_id", "set_name"):
        if call_data.get(key):
            out[key] = text_value(call_data[key], key)
    copy_target(out, call_data)
    return out


def _entry(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> tuple[ConfigEntry, LernTauschCoordinator]:
    """Return the targeted entry and its coordinator."""
    entry_id, coordinator = resolve_entry(hass, call_data)
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        msg = f"services: entry {entry_id!r} not found"
        raise ServiceValidationError(msg)
    return entry, coordinator


async def svc_export_tasks(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> dict[str, object]:
    """Return the entry's tasks as a document (parent-only)."""
    entry, _coordinator = _entry(hass, call_data)
    deck = call_data.get("deck")
    set_id = call_data.get("set_id")
    return export_tasks(
        entry,
        str(call_data.get("format") or FORMAT_JSON),
        str(deck) if isinstance(deck, str) else None,
        str(set_id) if isinstance(set_id, str) else None,
    )


async def svc_import_tasks(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> dict[str, object]:
    """Write (or with ``dry_run`` only check) the tasks of a document (parent-only)."""
    entry, coordinator = _entry(hass, call_data)
    fmt = call_data.get("format")
    return await import_tasks(
        hass,
        entry,
        coordinator,
        str(call_data["document"]),
        str(fmt) if isinstance(fmt, str) else None,
        dry_run=bool(call_data.get("dry_run", False)),
        task_set=(_optional(call_data, "set_id"), _optional(call_data, "set_name")),
    )


def _optional(call_data: Mapping[str, object], key: str) -> str | None:
    """Return an optional text field of a call, ``None`` when it is absent."""
    value = call_data.get(key)
    return value if isinstance(value, str) and value else None


async def svc_set_task_image(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> dict[str, object]:
    """Store a task's picture or take it away (parent-only, the panel's upload)."""
    entry, coordinator = _entry(hass, call_data)
    image = call_data.get("image")
    return await set_task_image(
        hass,
        entry,
        coordinator,
        text_value(require_field(call_data, "task_id"), "task_id"),
        text_value(image, "image") if image is not None else None,
    )

"""
The import and the export of the entry's configuration (**AP22**).

Two actions carry the pair: ``lerntausch_export_config`` returns the entry's
configuration as a document -- the canonical JSON or the flat CSV -- and
``lerntausch_import_config`` writes such a document into the entry's config
subentries. The document itself is the shape of
:mod:`custom_components.lerntausch.logic.config_document`, the write is
:mod:`custom_components.lerntausch.config_import` and the read is
:mod:`custom_components.lerntausch.config_export`.

Both actions are **parent-only**: the configuration of a family is the parents'
business, and a child may neither read the whole of it nor rewrite it. An
**automation** -- a system context without a user -- is let through, like every
other action (see :mod:`custom_components.lerntausch.services_rights`).

The export returns the document as the **response of the service call**, so an
automation or the REST API can write it down. It is deliberately not fired as an
event: an event is read by every account of the Home Assistant, and the whole
configuration of a family must not reach a child's browser that way.

Core hands a response to a caller only for a service that is registered with
``supports_response`` (``ServiceRegistry.async_register``), and such a response
is a JSON object (``ServiceResponse``). The export is therefore registered with
``SupportsResponse.ONLY`` -- it is read-only and its output is the result, so a
caller has to ask for the response -- and the import with
``SupportsResponse.OPTIONAL``: it writes the configuration and answers with a
summary, which a caller may ask for. The document leaves as a JSON object.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_export import export_config
from .config_import import import_config
from .logic.config_document import DOCUMENT_FORMATS, FORMAT_JSON
from .services_schemas import copy_target, require_field, text_value
from .services_target import resolve_entry

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant

__all__ = [
    "schema_export_config",
    "schema_import_config",
    "svc_export_config",
    "svc_import_config",
]


def _format_value(value: object) -> str:
    """Return the form a call names: the canonical JSON or the flat CSV."""
    text = text_value(value, "format")
    if text not in DOCUMENT_FORMATS:
        msg = f"format: expected one of {list(DOCUMENT_FORMATS)}, got {text!r}"
        raise ServiceValidationError(msg)
    return text


def schema_export_config(call_data: Mapping[str, object]) -> dict[str, object]:
    """Validate an ``export_config`` call: the form of the document, nothing else."""
    out: dict[str, object] = {}
    fmt = call_data.get("format")
    if fmt is not None:
        out["format"] = _format_value(fmt)
    copy_target(out, call_data)
    return out


def schema_import_config(call_data: Mapping[str, object]) -> dict[str, object]:
    """
    Validate an ``import_config`` call: the document and the form it is in.

    The document is the whole text of a configuration document -- the JSON form
    or the CSV form. It is free text on purpose: it is the document itself, not
    a reference to an object of the entry (**Q12**).
    """
    out: dict[str, object] = {
        "document": text_value(require_field(call_data, "document"), "document"),
    }
    fmt = call_data.get("format")
    if fmt is not None:
        out["format"] = _format_value(fmt)
    copy_target(out, call_data)
    return out


async def svc_export_config(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> dict[str, object]:
    """
    Return the configuration of the entry as a document (parent-only).

    The document carries the children, the tasks and the rules the entry
    configures -- not the runtime data of the children. It is returned as the
    response of the call, so a parent (or an automation) can write it down.

    The response is a **JSON object**: core hands a response to a caller as one
    (``ServiceResponse``), and a document that is not plain JSON data would
    break the JSON encoder of the caller. The flat CSV form adds the table
    under :data:`~custom_components.lerntausch.config_export.CSV_KEY`.
    """
    entry_id, coordinator = resolve_entry(hass, call_data)
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        msg = f"services: entry {entry_id!r} not found"
        raise ServiceValidationError(msg)
    fmt = str(call_data.get("format") or FORMAT_JSON)
    try:
        return export_config(entry, coordinator, fmt)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err


async def svc_import_config(
    hass: HomeAssistant,
    call_data: Mapping[str, object],
) -> dict[str, object]:
    """
    Write the configuration of a document into the entry (parent-only).

    The write creates and updates the config subentries of the entry and
    reloads it once, so the imported configuration is part of the state right
    away. The runtime data of the children is not touched: it is not in the
    document.
    """
    entry_id, coordinator = resolve_entry(hass, call_data)
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        msg = f"services: entry {entry_id!r} not found"
        raise ServiceValidationError(msg)
    fmt = call_data.get("format")
    try:
        return await import_config(
            hass,
            entry,
            coordinator,
            str(call_data["document"]),
            str(fmt) if isinstance(fmt, str) else None,
        )
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err

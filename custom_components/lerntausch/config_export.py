"""
The export of the entry's configuration.

The export is the reading half of the import/export pair: it turns what an
entry **configures** into a document that can be written down, sent to another
Home Assistant or kept as a backup. What it reads is the entry's **config
subentries** -- the children, the tasks and the rules -- because those are the
source of truth. The stored ``State`` is
not read for the export: it also holds the runtime data and the tasks the
generator produced at runtime, and neither belongs in a configuration document.

The document itself is built and rendered by the logic layer
(:mod:`custom_components.lerntausch.logic.config_document` and its CSV twin);
this module only reads the entry and hands the three collections over. The
document leaves here as a **JSON object**: it is the response of the service
call, and core hands a response to a caller as a JSON object (``ServiceResponse``).

An entry that still configures its children the old way -- in ``entry.data``
instead of in subentries, the shape AP15 kept for old entries -- falls back to
the children of its state, so such an entry does not export an empty document.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .coordinator_config import configured_children, configured_rules, configured_tasks
from .logic.config_document import FORMAT_CSV, document_from_config, document_to_json_object
from .logic.config_document_csv import document_to_csv
from .task_sets_config import configured_task_sets

if TYPE_CHECKING:
    from homeassistant import ConfigEntry

    from .coordinator import LernTauschCoordinator

__all__ = ["CSV_KEY", "export_config"]

#: The key the flat table of the CSV form travels under: a table is text, and a
#: JSON object cannot carry one in place of the document.
CSV_KEY = "csv"


def export_config(
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fmt: str,
) -> dict[str, object]:
    """
    Return the configuration of an entry as a document.

    ``fmt`` names the form: the canonical JSON or the flat CSV. The three
    collections are read the way the coordinator reads them -- the children, the
    tasks and the rules of the entry's subentries -- so the document carries
    exactly what the entry configures and nothing of the runtime.

    The document is the **response** of the service call, and core hands a
    response to a caller as a JSON object (``ServiceResponse``), so the
    document leaves here as one. The flat CSV form adds the table under
    :data:`CSV_KEY`: a table is text, and a JSON object cannot carry one in
    place of the document.
    """
    children = configured_children(entry, coordinator.state)
    if children is None:
        # No child subentry at all: the entry still uses the old shape, where
        # the children live in the stored document.
        children = coordinator.state.children
    tasks = configured_tasks(entry) or ()
    rules = configured_rules(entry, coordinator.state, coordinator.options) or ()
    document = document_from_config(children, tasks, rules, configured_task_sets(entry))
    response = document_to_json_object(document)
    if fmt == FORMAT_CSV:
        response[CSV_KEY] = document_to_csv(document)
    return response

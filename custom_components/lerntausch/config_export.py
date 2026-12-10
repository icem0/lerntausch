"""
The export of the entry's configuration (**AP22**).

The export is the reading half of the import/export pair: it turns what an
entry **configures** into a document that can be written down, sent to another
Home Assistant or kept as a backup. What it reads is the entry's **config
subentries** -- the children, the tasks and the rules -- because those are the
source of truth (**Q3** of ``docs/WORKINGPLAN.md`` §6). The stored ``State`` is
not read for the export: it also holds the runtime data and the tasks the
generator produced at runtime, and neither belongs in a configuration document.

The document itself is built and rendered by the logic layer
(:mod:`custom_components.lerntausch.logic.config_document` and its CSV twin);
this module only reads the entry and hands the three collections over.

An entry that still configures its children the old way -- in ``entry.data``
instead of in subentries, the shape AP15 kept for old entries -- falls back to
the children of its state, so such an entry does not export an empty document.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .coordinator_config import configured_children, configured_rules, configured_tasks
from .logic.config_document import FORMAT_CSV, document_from_config, document_to_json
from .logic.config_document_csv import document_to_csv

if TYPE_CHECKING:
    from homeassistant import ConfigEntry

    from .coordinator import LernTauschCoordinator

__all__ = ["export_config"]


def export_config(
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fmt: str,
) -> str:
    """
    Return the configuration of an entry as a document.

    ``fmt`` names the form: the canonical JSON or the flat CSV. The three
    collections are read the way the coordinator reads them -- the children, the
    tasks and the rules of the entry's subentries -- so the document carries
    exactly what the entry configures and nothing of the runtime.
    """
    children = configured_children(entry, coordinator.state)
    if children is None:
        # No child subentry at all: the entry still uses the old shape, where
        # the children live in the stored document.
        children = coordinator.state.children
    tasks = configured_tasks(entry) or ()
    rules = configured_rules(entry, coordinator.state, coordinator.options) or ()
    document = document_from_config(children, tasks, rules)
    if fmt == FORMAT_CSV:
        return document_to_csv(document)
    return document_to_json(document)

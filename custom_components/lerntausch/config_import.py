"""
The import of a configuration document into a LernTausch entry.

The import is the writing half of the pair: a document -- the canonical JSON or
the flat CSV -- becomes **config subentries** of the entry. It goes through
core's public entry points (``hass.config_entries.async_add_subentry`` and
``async_update_subentry``), never through a raw state write, because the
subentries are the source of truth and the
coordinator derives the state from them on load.

Three things the write has to get right, and all three are handled here:

* **The whole document is checked before anything is written.** The plan the
  logic layer builds (:func:`custom_components.lerntausch.logic.config_document_import.plan_import`)
  validates every child, task and rule of the document and resolves the task
  ids a rule names. A malformed document is therefore refused as a whole and
  never applied in part.
* **The import merges.** A subentry the document names is updated, one it does
  not name stays as it is -- an import never deletes a configuration the
  document says nothing about. The merged configuration has to stay loadable,
  so two children may not share an account and two rules may not unlock the
  same privilege; the plan refuses such a document.
* **The write and the reload are one step.** The subentries only become visible
  through the reload that follows them. A failing reload therefore takes the
  written subentries back off -- the added ones are removed, the changed ones
  get their old data back -- and reports the failure as a
  :exc:`homeassistant.exceptions.ServiceValidationError`. An entry whose
  configuration and whose runtime disagree is worse than a refused import.

What the import does **not** touch is the **runtime data**: the open
challenges, the recorded results, the unlocked privileges, the streaks and the
lockouts are not in the document, so they stay what they are.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from .content_store import CONTENT_TYPES, ContentItem, remove_item, subentries_of, write_item
from .logic.children import CHILD_SUBENTRY_TYPE, HA_USER_ID_KEY, NAME_KEY
from .logic.config_document_csv import document_from_text
from .logic.config_document_import import ExistingConfig, plan_import
from .logic.rules import PRIVILEGE_KEY, RULE_SUBENTRY_TYPE
from .logic.task_sets import TASK_SET_SUBENTRY_TYPE
from .logic.tasks import TASK_SUBENTRY_TYPE, task_title

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["SubentryWriter", "import_config"]


class _Writer:
    """
    The writes of one import, with the undo a rollback needs.

    Every write is remembered: the subentries that were **added** go back off,
    the ones that were **updated** get their old data back. Without that memory
    a failing reload would leave the entry with a configuration the runtime
    never saw.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Bind the writer to the entry it writes into."""
        self.hass = hass
        self.entry = entry
        self.created: list[Any] = []
        self.changed: list[tuple[Any, dict[str, object], str]] = []
        self.removed: list[Any] = []

    def _existing(self, subentry_type: str, unique_id: str) -> Any:
        """Return the record of that type with that id, or ``None``."""
        for subentry in subentries_of(self.entry, subentry_type):
            if subentry.unique_id == unique_id:
                return subentry
        return None

    def write(
        self,
        subentry_type: str,
        unique_id: str,
        data: dict[str, object],
        title: str,
    ) -> None:
        """Create the record, or update the one that is already there."""
        subentry = self._existing(subentry_type, unique_id)
        if subentry_type in CONTENT_TYPES:
            # v0.19.0: tasks, sets, exercises and rewards are no subentries.
            write_item(self.hass, self.entry, subentry_type, unique_id, data, title)
            if subentry is None:
                self.created.append(_item(subentry_type, unique_id, data, title))
            else:
                self.changed.append((subentry, dict(subentry.data), subentry.title))
            return
        if subentry is None:
            subentry = ConfigSubentry(
                data=data,
                subentry_type=subentry_type,
                title=title,
                unique_id=unique_id,
            )
            self.hass.config_entries.async_add_subentry(self.entry, subentry)
            self.created.append(subentry)
            return
        self.changed.append((subentry, dict(subentry.data), subentry.title))
        self.hass.config_entries.async_update_subentry(
            self.entry,
            subentry,
            data=data,
            title=title,
        )

    def remove(self, subentry_type: str, unique_id: str) -> bool:
        """Remove the record of that type with that id; ``False`` when there is none."""
        subentry = self._existing(subentry_type, unique_id)
        if subentry is None:
            return False
        if subentry_type in CONTENT_TYPES:
            remove_item(self.hass, self.entry, subentry_type, str(unique_id))
        else:
            self.hass.config_entries.async_remove_subentry(self.entry, subentry.subentry_id)
        self.removed.append(subentry)
        return True

    async def undo(self, coordinator: LernTauschCoordinator) -> None:
        """
        Take the written records back off, best effort.

        A rollback that itself fails is not reported -- it must not mask the
        reason of the first failure.
        """
        try:
            for subentry in reversed(self.created):
                if subentry.subentry_type in CONTENT_TYPES:
                    remove_item(
                        self.hass, self.entry, subentry.subentry_type, str(subentry.unique_id)
                    )
                else:
                    self.hass.config_entries.async_remove_subentry(
                        self.entry, subentry.subentry_id
                    )
            for subentry, data, title in self.changed:
                if subentry.subentry_type in CONTENT_TYPES:
                    write_item(
                        self.hass,
                        self.entry,
                        subentry.subentry_type,
                        str(subentry.unique_id),
                        data,
                        title,
                    )
                else:
                    self.hass.config_entries.async_update_subentry(
                        self.entry,
                        subentry,
                        data=data,
                        title=title,
                    )
            for subentry in self.removed:
                if subentry.subentry_type in CONTENT_TYPES:
                    write_item(
                        self.hass,
                        self.entry,
                        subentry.subentry_type,
                        str(subentry.unique_id),
                        subentry.data,
                        subentry.title,
                    )
                else:
                    self.hass.config_entries.async_add_subentry(self.entry, subentry)
            await coordinator.async_update(self.entry)
        except Exception:
            return


def _item(kind: str, unique_id: str, data: dict[str, object], title: str) -> ContentItem:
    """Return the record a content write created (what its undo removes)."""
    return ContentItem(subentry_type=kind, unique_id=unique_id, title=title, data=data)


#: The writer with its undo, shared with the task import of **AP81**.
SubentryWriter = _Writer


def _existing(entry: ConfigEntry) -> ExistingConfig:
    """
    Return what the entry configures already: the ids, accounts and privileges.

    The import merges, so the merged configuration has to stay loadable: the
    account of a child and the privilege of a rule may not be taken twice.
    """
    task_ids = {
        str(subentry.unique_id)
        for subentry in subentries_of(entry, TASK_SUBENTRY_TYPE)
    }
    child_accounts = {
        str(subentry.unique_id): str(subentry.data[HA_USER_ID_KEY])
        for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE)
        if subentry.data.get(HA_USER_ID_KEY)
    }
    rule_privileges = {
        str(subentry.unique_id): str(subentry.data[PRIVILEGE_KEY])
        for subentry in subentries_of(entry, RULE_SUBENTRY_TYPE)
        if subentry.data.get(PRIVILEGE_KEY)
    }
    return ExistingConfig(
        task_ids=frozenset(task_ids),
        child_accounts=child_accounts,
        rule_privileges=rule_privileges,
    )


async def import_config(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    text: str,
    fmt: str | None = None,
) -> dict[str, object]:
    """
    Write the configuration of a document into the entry's subentries.

    ``text`` is the document, ``fmt`` the form it is written in (``json`` or
    ``csv``); without a form the text is read as JSON when it starts with a
    brace and as CSV otherwise. The document is checked as a whole before the
    first write, the writes go through core's public subentry API, and the
    entry is reloaded **once** at the end -- which is what makes the imported
    configuration part of the state right away.

    The returned summary names what the import wrote: how many children, tasks
    and rules it carried and which subentries it created and which it updated.
    A document that cannot be applied is refused with a
    :exc:`homeassistant.exceptions.ServiceValidationError`.
    """
    document = document_from_text(text, fmt)
    plan = plan_import(document, _existing(entry))
    writer = _Writer(hass, entry)
    try:
        for child_id, data in plan.children:
            writer.write(
                CHILD_SUBENTRY_TYPE,
                child_id,
                data,
                str(data.get(NAME_KEY) or child_id),
            )
        for task_id, data in plan.tasks:
            writer.write(TASK_SUBENTRY_TYPE, task_id, data, task_title(data))
        for rule_id, data in plan.rules:
            writer.write(
                RULE_SUBENTRY_TYPE,
                rule_id,
                data,
                str(data.get(PRIVILEGE_KEY) or rule_id),
            )
        for set_id, data in plan.task_sets:
            writer.write(TASK_SET_SUBENTRY_TYPE, set_id, data, str(data.get(NAME_KEY) or set_id))
        await coordinator.async_update(entry)
    except Exception as err:
        await writer.undo(coordinator)
        msg = f"services: importing the configuration into the entry {entry.title!r} failed: {err}"
        raise ServiceValidationError(msg) from err
    return {
        "children": len(plan.children),
        "tasks": len(plan.tasks),
        "rules": len(plan.rules),
        "task_sets": len(plan.task_sets),
        "created": sorted(str(subentry.unique_id) for subentry in writer.created),
        "updated": sorted(str(subentry.unique_id) for subentry, _, _ in writer.changed),
    }

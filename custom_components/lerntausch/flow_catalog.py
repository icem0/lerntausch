"""
The catalog import of LernTausch.

The catalog of ``logic/catalog.py`` is what a parent chooses from; choosing is an
**import**: the entries a filter selects are laid down as ordinary ``task`` config
subentries -- the source of truth -- so the coordinator keeps
deriving ``State.tasks`` from the subentries and an imported task is edited,
removed or reconfigured like a hand-configured one. The math **generators** stay
untouched: they are the fallback for a child no configured task fits, not the
thing a parent seeds.

This is the *pure* half of the action, mirroring :mod:`custom_components.lerntausch.services_link`:
it takes the entry, the coordinator and the filters and does the write. Resolving
the call to an entry and validating its filters stays in
:mod:`custom_components.lerntausch.services` and
:mod:`custom_components.lerntausch.services_schemas`.

Two things the write has to get right, and both are handled here:

* **An already configured task is skipped, never replaced.** The catalog ids are
  stable slugs, so a second import of the same Fach does not duplicate a task the
  entry already has -- and core refuses a second subentry with the same
  ``unique_id`` anyway (``AbortFlowError``). The ids that were really written are
  returned, so the caller learns what changed and not what was requested.
* **The write and the reload are one step.** The subentries only become visible
  through the reload that follows them. A failing reload therefore removes the
  subentries that were added -- an entry whose configuration and whose runtime
  disagree is worse than a refused import -- and reports the failure as a
  :exc:`homeassistant.exceptions.ServiceValidationError`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigSubentry
from homeassistant.exceptions import ServiceValidationError

from .logic import (
    TASK_SUBENTRY_TYPE,
    catalog_for,
    catalog_id,
    normalise_task_data,
    task_from_catalog,
    task_title,
    task_to_subentry,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["import_catalog_tasks"]


def _text_of(filters: Mapping[str, object], label: str) -> str | None:
    """Return an optional text filter, trimmed, or ``None`` when absent or blank."""
    value = filters.get(label)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _int_of(filters: Mapping[str, object], label: str) -> int | None:
    """Return an optional integer filter, or ``None`` when absent or not a number."""
    value = filters.get(label)
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


async def import_catalog_tasks(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    filters: Mapping[str, object],
) -> tuple[str, ...]:
    """
    Lay the filtered catalog entries down as ``task`` config subentries.

    ``filters`` carries the fields of the action -- ``subject``, ``topic``,
    ``grade``, ``school_type`` and ``limit`` -- all of them optional, and all of
    them **categories**: an import never names a task id, so it stays a choice of
    content the parent reads in a dropdown (Q12 of §13.4: no free text for
    references). The filters mean what :func:`custom_components.lerntausch.logic.catalog_for`
    means by them, an unknown Fach, tag or Schulart being a ``ValueError`` the
    handler turns into a :exc:`ServiceValidationError`.

    Entries whose task id is already configured are skipped; the ids that were
    really added are returned, so a parent learns what changed and not what was
    requested. After the writes the entry is reloaded once, which is what makes
    the new tasks part of ``State.tasks`` right away; a failing reload rolls the
    added subentries back.
    """
    grade = _int_of(filters, "grade")
    limit = _int_of(filters, "limit")
    configured = {
        str(subentry.unique_id)
        for subentry in entry.get_subentries_of_type(TASK_SUBENTRY_TYPE)
    }
    added: list[ConfigSubentry] = []
    for record in catalog_for(
        grade=grade,
        school_type=_text_of(filters, "school_type"),
        subject=_text_of(filters, "subject"),
        topic=_text_of(filters, "topic"),
        limit=limit,
    ):
        task_id = catalog_id(record)
        if task_id in configured:
            continue
        data = normalise_task_data(task_to_subentry(task_from_catalog(record)))
        subentry = ConfigSubentry(
            data=data,
            subentry_type=TASK_SUBENTRY_TYPE,
            title=task_title(data),
            unique_id=task_id,
        )
        hass.config_entries.async_add_subentry(entry, subentry)
        added.append(subentry)
    if not added:
        return ()
    # v0.16.0: a new task always lands in a set -- here "Allgemein".
    from .config_import import SubentryWriter
    from .task_admin import add_tasks_to_set

    add_tasks_to_set(
        SubentryWriter(hass, entry), entry, None, None, [str(one.unique_id) for one in added]
    )
    try:
        await coordinator.async_update(entry)
    except Exception as err:
        await _rollback(hass, entry, added, coordinator)
        msg = f"services: importing the catalog for the entry {entry.title!r} failed: {err}"
        raise ServiceValidationError(msg) from err
    return tuple(str(subentry.unique_id) for subentry in added)


async def _rollback(
    hass: HomeAssistant,
    entry: ConfigEntry,
    added: list[ConfigSubentry],
    coordinator: LernTauschCoordinator,
) -> None:
    """
    Remove the subentries an import added, best effort.

    The reload is what makes a written subentry visible, so a failing reload
    leaves a configuration the runtime does not know about. Removal goes back
    through the ``subentry_id`` core assigned; a rollback that itself fails is
    not reported -- it must not mask the reason of the first failure.
    """
    for subentry in reversed(added):
        hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    try:
        await coordinator.async_update(entry)
    except Exception:
        return

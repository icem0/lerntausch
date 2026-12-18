"""
The export and the import of learning tasks.

The Home-Assistant half of the task exchange format: the logic layer
(:mod:`custom_components.lerntausch.logic.task_exchange` and its table twin)
turns documents into validated ``Task`` objects and back; this module reads the
entry's **task subentries** for the export and writes them for the import.

The import goes through the same writer as the configuration import of AP22
(:data:`custom_components.lerntausch.config_import.SubentryWriter`): core's
public subentry API, **merge** semantics (a task the document names is created
or updated, every other task stays), one reload at the end and a **rollback**
of every write when that reload fails. The whole document is validated before
the first write, so a document with one ambiguous task writes nothing.

``dry_run`` checks a document and reports what it *would* write, without
writing -- the way to test a hand-written file before it reaches a child.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .content_store import subentries_of
from .coordinator_config import configured_tasks
from .logic.task_exchange import document_from_tasks, tasks_from_document
from .logic.task_exchange_csv import FORMAT_CSV, document_to_table, task_document_from_text
from .logic.task_exchange_ids import known_tasks
from .logic.task_extras import IMAGE_KEY
from .logic.tasks import PAYLOAD_KEY, TASK_SUBENTRY_TYPE, task_title, task_to_subentry
from .task_admin import add_tasks_to_set
from .task_images import async_store_image, async_store_task_images
from .task_sets_config import configured_task_sets

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["TABLE_KEY", "export_tasks", "import_tasks", "set_task_image"]

#: The key the table form travels under in the response (a JSON object).
TABLE_KEY = "csv"


def export_tasks(
    entry: ConfigEntry, fmt: str, deck: str | None = None, set_id: str | None = None
) -> dict[str, object]:
    """
    Return the entry's configured tasks as a ``lerntausch.tasks`` document.

    With ``set_id`` only the tasks of that task set travel, and the set's name
    becomes the deck name unless the call names one.

    The response carries the document under ``document``, the table form under
    :data:`TABLE_KEY` when asked for, and under ``skipped`` every configured
    task the strict rules refuse -- with the reason, so it can be fixed. The
    document itself therefore always imports again.
    """
    tasks = configured_tasks(entry) or ()
    if set_id:
        task_set = next((one for one in configured_task_sets(entry) if one.set_id == set_id), None)
        if task_set is None:
            msg = f"export: the entry {entry.title!r} has no task set {set_id!r}"
            raise ServiceValidationError(msg)
        tasks = tuple(task for task in tasks if task.task_id in task_set.task_ids)
        deck = deck or task_set.name
    document, skipped = document_from_tasks(tasks, deck)
    response: dict[str, object] = {"document": document, "skipped": skipped}
    if fmt == FORMAT_CSV:
        response[TABLE_KEY] = document_to_table(document)
    return response


async def import_tasks(  # noqa: PLR0913 -- the call's fields, spelled out
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    text: str,
    fmt: str | None = None,
    *,
    dry_run: bool = False,
    task_set: tuple[str | None, str | None] = (None, None),
) -> dict[str, object]:
    """
    Write the tasks of a document into the entry's task subentries.

    ``task_set`` is ``(set_id, set_name)``: the imported tasks join that set --
    an existing one by id, or the one with that name, created when missing.
    Without either, a document that names a ``deck`` fills the set of that name,
    and every other import fills "Allgemein": a new task always lands in a set.

    Returns a summary: how many tasks the document yields and which task ids
    were (or, for ``dry_run``, would be) created and updated. A document that
    breaks a rule is refused as a whole with every problem listed.
    """
    try:
        document = task_document_from_text(text, fmt)
        tasks = tasks_from_document(document, known_tasks(configured_tasks(entry) or ()))
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err
    existing = {
        str(subentry.unique_id) for subentry in subentries_of(entry, TASK_SUBENTRY_TYPE)
    }
    ids = [task.task_id for task in tasks]
    summary: dict[str, object] = {
        "tasks": len(tasks),
        "created": sorted(task_id for task_id in ids if task_id not in existing),
        "updated": sorted(task_id for task_id in ids if task_id in existing),
        "dry_run": dry_run,
    }
    if dry_run:
        return summary
    tasks = await async_store_task_images(hass, tasks)
    writer = SubentryWriter(hass, entry)
    try:
        for task in tasks:
            data = task_to_subentry(task)
            writer.write(TASK_SUBENTRY_TYPE, task.task_id, data, task_title(data))
        set_id, set_name = task_set
        deck = document.get("deck")
        set_name = set_name or (deck if isinstance(deck, str) and deck.strip() else None)
        summary["set_id"] = add_tasks_to_set(writer, entry, set_id, set_name, ids)
        await coordinator.async_update(entry)
    except Exception as err:
        await writer.undo(coordinator)
        msg = f"services: importing the tasks into the entry {entry.title!r} failed: {err}"
        raise ServiceValidationError(msg) from err
    return summary


async def set_task_image(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    task_id: str,
    image: str | None,
) -> dict[str, object]:
    """
    Give one task a picture (a ``data:`` URL from the panel) or take it away (``None``).

    The picture is stored first, then the task subentry is written through the
    same writer as the import, with the same rollback when the reload fails.
    """
    subentry = next(
        (
            one for one in subentries_of(entry, TASK_SUBENTRY_TYPE)
            if str(one.unique_id) == task_id
        ),
        None,
    )
    if subentry is None:
        msg = f"image: the entry {entry.title!r} has no task {task_id!r}"
        raise ServiceValidationError(msg)
    payload = dict(subentry.data.get(PAYLOAD_KEY) or {})
    if image is None:
        payload.pop(IMAGE_KEY, None)
    else:
        payload[IMAGE_KEY] = await async_store_image(hass, image)
    data = {**subentry.data, PAYLOAD_KEY: payload}
    writer = SubentryWriter(hass, entry)
    try:
        writer.write(TASK_SUBENTRY_TYPE, task_id, data, task_title(data))
        await coordinator.async_update(entry)
    except Exception as err:
        await writer.undo(coordinator)
        msg = f"image: saving the picture of the task {task_id!r} failed: {err}"
        raise ServiceValidationError(msg) from err
    return {"task_id": task_id, IMAGE_KEY: payload.get(IMAGE_KEY)}

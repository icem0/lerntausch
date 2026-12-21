"""
The notifications of the exercise runs (v0.18.3).

A run that **started**, **passed**, **failed** or **expired** is told to the
child's own notify target (with the child's name, the exercise and the counts,
like the other child notes) and -- except the start -- to the parents' targets
with a **generic** text that names no child (AP35/F7: a parent target can be a
shared device of the house). The matrix row ``exercise`` and the Ruhefenster
decide per role whether a note goes out (**Q15**).

The texts come from the translation files (``notify_exercise_<what>_title`` /
``_message``) in the language Home Assistant is set to, see
:mod:`custom_components.lerntausch.texts`. The watcher of
:mod:`custom_components.lerntausch.exercise_events` sees the transitions in a
``@callback``; it schedules :func:`push_exercise_notifications`, which awaits
the notify services.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import NOTIFY_DOMAIN
from .coordinator_config import options_from_entry
from .logic import CHILD_ROLE, PARENT_ROLE, notify_allowed
from .notify_helper import _service_payload
from .notify_notes import NotificationNote, notification_tag
from .notify_targets import notify_targets, parent_targets_of_entry, usable_notify_service
from .texts import async_load_texts, clock_time, text

if TYPE_CHECKING:
    from collections.abc import Sequence

    from homeassistant import HomeAssistant

__all__ = ["EXERCISE_KIND", "exercise_notes", "push_exercise_notifications"]

EXERCISE_KIND = "exercise"
# The parents hear of the outcome, not of every start.
_PARENT_CHANGES = frozenset({"passed", "failed", "expired"})
# What of a progress record may travel with a note: counts and names only.
_SAFE = (
    "exercise_id", "status", "right", "wrong", "done", "left", "count", "grade", "pass_grade",
)


def _note(tag: str, title: str, message: str, data: dict[str, object],
          child_id: str | None) -> NotificationNote:
    return {"kind": EXERCISE_KIND, "tag": tag, "title": title, "message": message,
            "data": data, "child_id": child_id}


def exercise_notes(
    hass: HomeAssistant,
    entry_id: str,
    changes: Sequence[tuple[str, str, str, dict[str, Any]]],
) -> tuple[list[NotificationNote], list[NotificationNote]]:
    """
    Return the child notes and the parent notes of ``(what, child_id, name, record)``.

    One parent note per kind of outcome at most: the text is the same for every
    child, so two children passing at once are one note, not two.
    """
    child_notes: list[NotificationNote] = []
    parent_notes: dict[str, NotificationNote] = {}
    for what, child_id, name, record in changes:
        values = {
            "name": name, "exercise": record.get("exercise", ""),
            "right": record.get("right", 0), "count": record.get("count", 0),
            "grade": record.get("grade") if record.get("grade") is not None else "",
            "pass_grade": record.get("pass_grade") or "",
            "left": record.get("left", 0), "reward": record.get("reward") or "",
            "retry": clock_time(record.get("retry_at")) if record.get("retry_at") else "",
        }
        key = f"notify_exercise_{what}"
        if what == "passed" and values["reward"]:
            key = "notify_exercise_passed_reward"
        if what == "failed" and values["retry"]:
            key = "notify_exercise_failed_retry"
        data = {field: record[field] for field in _SAFE if field in record}
        child_notes.append(_note(
            notification_tag(entry_id, EXERCISE_KIND, child_id),
            text(hass, f"{key}_title", **values), text(hass, f"{key}_message", **values),
            data, child_id,
        ))
        if what in _PARENT_CHANGES and what not in parent_notes:
            parent_notes[what] = _note(
                notification_tag(entry_id, f"{EXERCISE_KIND}_{what}"),
                text(hass, f"notify_exercise_parent_{what}_title"),
                text(hass, f"notify_exercise_parent_{what}_message"),
                {"status": what}, None,
            )
    return child_notes, list(parent_notes.values())


async def _send(hass: HomeAssistant, name: str, note: NotificationNote) -> bool:
    service = hass.services.async_services_for_domain(NOTIFY_DOMAIN).get(name)
    payload = _service_payload(service, note) if service is not None else None
    if payload is None:
        return False
    await hass.services.async_call(NOTIFY_DOMAIN, name, payload, blocking=True)
    return True


async def push_exercise_notifications(
    hass: HomeAssistant,
    entry_id: str,
    changes: Sequence[tuple[str, str, str, dict[str, Any]]],
    now: str,
) -> tuple[str, ...]:
    """Send the notes of the run changes; return the tags that reached a target."""
    if not changes or not hass.services.async_services_for_domain(NOTIFY_DOMAIN):
        return ()
    await async_load_texts(hass)
    entry = hass.config_entries.async_get_entry(entry_id)
    options = options_from_entry(entry)
    child_notes, parent_notes = exercise_notes(hass, entry_id, changes)
    pushed: list[str] = []
    if notify_allowed(options, EXERCISE_KIND, CHILD_ROLE, now):
        targets = notify_targets(entry)
        for note in child_notes:
            name = usable_notify_service(targets.get(note["child_id"] or ""))
            if name is not None and await _send(hass, name, note):
                pushed.append(note["tag"])
    if parent_notes and notify_allowed(options, EXERCISE_KIND, PARENT_ROLE, now):
        names = sorted({
            name for name in (usable_notify_service(target)
                              for target in parent_targets_of_entry(hass, entry_id).values())
            if name is not None
        })
        for note in parent_notes:
            sent = [await _send(hass, name, note) for name in names]
            if any(sent):
                pushed.append(note["tag"])
    return tuple(pushed)

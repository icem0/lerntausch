"""
The bus events and the notes of the exercise runs (v0.17.2).

A state listener on the coordinator (the AP17 push seam) compares the runs of
the state before and after every change:

* every run that **started**, **passed**, **failed** or **expired** fires
  ``lerntausch_exercise_<what>`` on the Home Assistant bus, with the progress
  record of :func:`.logic.exercise_progress.run_progress` and the child id --
  counts and names only, never a task id or an answer;
* a run that passed or failed sends a note, gated by the matrix event
  ``exercise``: to the **child's own** notify target with the outcome ("Geschafft!
  Belohnung: Tablet"), and to every **parent** target a generic note without the
  child (a parent target may be a shared device of the house, AP35/F7).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import EVENT_EXERCISE_PREFIX, NOTIFY_DOMAIN
from .coordinator_config import options_from_entry
from .logic import CHILD_ROLE, PARENT_ROLE, notify_allowed
from .logic.exercise_progress import run_changes, run_progress
from .logic.timestamps import default_timezone, parse_timestamp
from .notify_helper import _service_payload
from .notify_notes import NotificationNote, notification_tag
from .notify_targets import notify_service_name, notify_targets, parent_targets_of_entry

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = ["ExerciseWatcher", "child_text", "parent_text"]

_TEXTS = {
    "de": {
        "passed": "Geschafft! {right} von {count} richtig.",
        "reward": " Belohnung: {reward}.",
        "failed": "Nicht geschafft ({right} von {count} richtig).",
        "retry": " Neuer Anlauf ab {time}.",
        "parent_passed": "LernTausch: Eine Übung wurde bestanden. Das Panel zeigt Kind "
        "und Ergebnis.",
        "parent_failed": "LernTausch: Eine Übung wurde nicht bestanden. Das Panel zeigt Kind "
        "und Ergebnis.",
        "title": "LernTausch: Übung",
    },
    "en": {
        "passed": "Done! {right} of {count} right.",
        "reward": " Reward: {reward}.",
        "failed": "Not passed ({right} of {count} right).",
        "retry": " New try from {time}.",
        "parent_passed": "LernTausch: an exercise was passed. The panel shows the child "
        "and the result.",
        "parent_failed": "LernTausch: an exercise was not passed. The panel shows the child "
        "and the result.",
        "title": "LernTausch: exercise",
    },
}


def _texts(language: str | None) -> dict[str, str]:
    return _TEXTS["de" if (language or "").startswith("de") else "en"]


def child_text(record: dict[str, Any], language: str | None) -> str:
    """Return the child's note about its finished run: outcome, reward or next try."""
    texts = _texts(language)
    if record["status"] == "passed":
        text = texts["passed"].format(**record)
        return text + (texts["reward"].format(**record) if record["reward"] else "")
    text = texts["failed"].format(**record)
    if record["retry_at"]:
        moment = parse_timestamp("retry_at", record["retry_at"]).astimezone(default_timezone())
        text += texts["retry"].format(time=moment.strftime("%H:%M"))
    return text


def parent_text(status: str, language: str | None) -> str:
    """Return the generic parent note: what happened, never who."""
    return _texts(language)["parent_passed" if status == "passed" else "parent_failed"]


class ExerciseWatcher:
    """Fire the exercise events and send the notes of one entry's coordinator."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, coordinator: LernTauschCoordinator
    ) -> None:
        """Remember the state the next change is compared with."""
        self.hass = hass
        self.entry_id = entry_id
        self.coordinator = coordinator
        self._before: State = coordinator.state

    def sync(self) -> None:
        """Compare the runs with the last state; fire and notify what moved."""
        before, after = self._before, self.coordinator.state
        self._before = after
        if before.exercise_runs == after.exercise_runs:
            return
        now = self.coordinator.clock()
        for what, run in run_changes(before, after):
            record = run_progress(after, run, now)
            self.hass.bus.async_fire(
                f"{EVENT_EXERCISE_PREFIX}{what}", {"child_id": run.child_id, **record}
            )
            if what in ("passed", "failed"):
                self.hass.async_create_task(self._notify(run.child_id, record, now))

    async def _notify(self, child_id: str, record: dict[str, Any], now: str) -> None:
        """Send the child's note and the parents' generic note, as the matrix allows."""
        entry = self.hass.config_entries.async_get_entry(self.entry_id)
        options = options_from_entry(entry)
        language = getattr(self.hass.config, "language", None)
        texts = _texts(language)
        title = f"{texts['title']} {record['exercise']}"
        if notify_allowed(options, "exercise", CHILD_ROLE, now):
            target = notify_targets(entry).get(child_id)
            if target is not None:
                await self._send(target, self._note(child_id, title, child_text(record, language)))
        if notify_allowed(options, "exercise", PARENT_ROLE, now):
            note = self._note(None, texts["title"], parent_text(record["status"], language))
            for target in sorted(set(parent_targets_of_entry(self.hass, self.entry_id).values())):
                await self._send(target, note)

    def _note(self, child_id: str | None, title: str, message: str) -> NotificationNote:
        return {
            "kind": "exercise",
            "tag": notification_tag(self.entry_id, "exercise", child_id),
            "title": title,
            "message": message,
            "data": {},
            "child_id": child_id,
        }

    async def _send(self, target: str, note: NotificationNote) -> None:
        name = notify_service_name(target)
        service = self.hass.services.async_services_for_domain(NOTIFY_DOMAIN).get(name or "")
        payload = _service_payload(service, note) if service is not None else None
        if name and payload is not None:
            await self.hass.services.async_call(NOTIFY_DOMAIN, name, payload, blocking=True)

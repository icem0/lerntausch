"""
The bus events of the exercise runs (v0.17.2).

A state listener on the coordinator (the AP17 push seam) compares the runs of
the state before and after every change: every run that **started**,
**passed**, **failed** or **expired** fires ``lerntausch_exercise_<what>`` on
the Home Assistant bus, with the child id and the progress record of
:func:`.logic.exercise_progress.run_progress` -- counts and names only, never a
task id or an answer. Automations (a note, a light, a ChoreOps bonus) hang on
these events. The same changes become notifications of their own
(:mod:`custom_components.lerntausch.notify.exercises`, v0.18.3).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import EVENT_EXERCISE_PREFIX
from .logic.exercise_progress import run_changes, run_progress

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = ["ExerciseWatcher"]


class ExerciseWatcher:
    """Fire the exercise events of one entry's coordinator."""

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: LernTauschCoordinator,
        entry_id: str | None = None,
    ) -> None:
        """Remember the state the next change is compared with (and the entry to notify)."""
        self.hass = hass
        self.coordinator = coordinator
        self.entry_id = entry_id
        self._before: State = coordinator.state

    def sync(self) -> None:
        """Compare the runs with the last state; fire what moved."""
        before, after = self._before, self.coordinator.state
        self._before = after
        if before.exercise_runs == after.exercise_runs:
            return
        now = self.coordinator.clock()
        names = {child.child_id: child.name for child in after.children}
        changes = []
        for what, run in run_changes(before, after):
            record = run_progress(after, run, now)
            self.hass.bus.async_fire(
                f"{EVENT_EXERCISE_PREFIX}{what}", {"child_id": run.child_id, **record}
            )
            changes.append((what, run.child_id, names.get(run.child_id, run.child_id), record))
        if changes and self.entry_id is not None:
            from .notify.exercises import push_exercise_notifications

            self.hass.async_create_task(
                push_exercise_notifications(self.hass, self.entry_id, changes, now)
            )

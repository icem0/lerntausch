"""
Push the moments the state turns over on its own.

An open challenge expires at its deadline and a lockout ends at
``locked_until`` without any transition writing the state. Without a timer,
``phase``, ``locked`` and ``expired`` of the status sensor stayed stale until
something unrelated happened -- and an automation on them never fired.

:class:`WakeupTimer` listens to the coordinator's state changes, plans one
timer for the earliest such moment (:func:`logic.wakeups.next_wakeup`) and,
when it fires, re-renders every listener and plans the next one. The entry
cancels it on unload.
"""

from __future__ import annotations

from contextlib import suppress
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers.event import async_track_point_in_utc_time

from .logic.wakeups import next_wakeup

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["WakeupTimer"]

#: Fire just after the moment, so a lockout that ends *at* it is over.
_GRACE = timedelta(seconds=1)


class WakeupTimer:
    """One planned refresh at the next deadline or lockout end of the state."""

    def __init__(self, hass: HomeAssistant, coordinator: LernTauschCoordinator) -> None:
        """Bind the timer to the coordinator whose state it watches."""
        self._hass = hass
        self._coordinator = coordinator
        self._cancel: Callable[[], None] | None = None
        self.planned: datetime | None = None

    def start(self) -> None:
        """Listen to state changes and plan the first refresh."""
        self._coordinator.add_state_listener(self.schedule)
        self.schedule()

    def stop(self) -> None:
        """Cancel the planned refresh and stop listening (the entry unloads)."""
        self._cancel_planned()
        with suppress(ValueError):  # the unload may have cleared the listeners
            self._coordinator.remove_state_listener(self.schedule)

    @callback
    def schedule(self) -> None:
        """Plan the refresh for the next moment of the current state, if any."""
        moment = next_wakeup(self._coordinator.state, self._coordinator.clock())
        at = None if moment is None else moment.astimezone(UTC) + _GRACE
        if at == self.planned and self._cancel is not None:
            return
        self._cancel_planned()
        if at is None:
            return
        self.planned = at
        self._cancel = async_track_point_in_utc_time(self._hass, self._fire, at)

    @callback
    def _fire(self, _now: datetime) -> None:
        """Re-render the views at the planned moment, then plan the next one."""
        self._cancel = None
        self.planned = None
        self._coordinator.publish()
        self.schedule()

    def _cancel_planned(self) -> None:
        """Cancel the planned timer, if there is one."""
        if self._cancel is not None:
            self._cancel()
        self._cancel = None
        self.planned = None

"""
Coordinator: the in-memory owner of the LernTausch state for HA (AP07).

An ``AsyncUpdateCoordinator``-style entity that keeps the current logic ``State``
in memory, reloads it from storage on demand and applies the AP06 ``Workflow``
transitions. It is ``local_push`` (``iot_class``): there is no scan listener and
nothing schedules itself on a timer -- callers push an event (a child requesting
or answering) and the coordinator awaits the transition plus a save. The
challenge id created by a request is returned so a later ``submit_answer`` can
target an already-open challenge across calls.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import MIN_GRADE, STORAGE_VERSION
from .logic import Child, State, Workflow
from .storage import async_load_state, async_save_state

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["LernTauschCoordinator"]


def children_from_entry(entry: ConfigEntry) -> tuple[Child, ...]:
    """Build validated seed children from a config entry's display names."""
    data = getattr(entry, "data", None) or {}
    names = data.get("children", []) if isinstance(data, dict) else []
    if not isinstance(names, list):
        return ()
    seeded: list[Child] = []
    for index, name in enumerate(names):
        if isinstance(name, str) and name.strip():
            seeded.append(Child(child_id=f"c{index}", name=name.strip(), grade=MIN_GRADE))
    return tuple(seeded)


class LernTauschCoordinator:
    """Owns the current state and persists it through ``storage``."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the coordinator to a Home Assistant instance with empty state."""
        self.hass = hass
        self.state: State = State()

    def _challenge_ids(self, state: State) -> frozenset[str]:
        """Return the set of challenge ids already present in ``state``."""
        return frozenset(challenge.challenge_id for challenge in state.challenges)

    async def async_new(self, entry: ConfigEntry) -> None:
        """Adopt the stored state, seeding enrolled children on first setup."""
        state = await async_load_state(self.hass)
        if not state.children:
            state = State(version=STORAGE_VERSION, children=children_from_entry(entry))
            await async_save_state(self.hass, state)
        self.state = state

    async def async_update(self) -> None:
        """Reload the authoritative state from storage into memory."""
        self.state = await async_load_state(self.hass)

    async def async_save(self) -> None:
        """Persist the current state through the storage layer."""
        await async_save_state(self.hass, self.state)

    async def async_request_challenge(
        self,
        child_id: str,
        answer: object,
        now: str,
        *,
        seed: int | None = None,
    ) -> str:
        """Offer ``child_id`` a task and grade ``answer``; return the challenge id."""
        before = self._challenge_ids(self.state)
        offered = Workflow().start_challenge(self.state, child_id, now, seed=seed)
        fresh = [c for c in offered.challenges if c.challenge_id not in before]
        if not fresh:
            msg = f"request_challenge: child {child_id!r} produced no new challenge"
            raise ValueError(msg)
        challenge_id = fresh[-1].challenge_id
        self.state = Workflow().submit_answer(offered, challenge_id, answer, now)
        await self.async_save()
        return challenge_id

    async def async_submit_answer(
        self,
        challenge_id: str,
        answer: object,
        now: str,
    ) -> None:
        """Grade an answer against an already-open challenge and persist."""
        self.state = Workflow().submit_answer(self.state, challenge_id, answer, now)
        await self.async_save()

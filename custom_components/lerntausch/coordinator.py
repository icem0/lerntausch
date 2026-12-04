"""
Coordinator: the in-memory owner of the LernTausch state for HA (AP07, options AP14).

An ``AsyncUpdateCoordinator``-style entity that keeps the current logic ``State``
in memory, reloads it from storage on demand and applies the AP06 ``Workflow``
transitions. It is ``local_push`` (``iot_class``): there is no scan listener and
nothing schedules itself on a timer -- callers push an event (a child requesting
or answering) and the coordinator awaits the transition plus a save. The
challenge id created by a request is returned so a later ``submit_answer`` can
target an already-open challenge across calls.

Since AP14 the coordinator also owns the entry's *options* (the global knobs of
the Options dialog): they are re-read and normalised from ``entry.options`` on
entry load/new, so an ``OptionsFlowWithReload`` reload -- not an update
listener -- is what applies an edited value. They stay *defaults* (Q4 in
``docs/WORKINGPLAN.md`` §6): a rule or task naming its own budget still wins.

Since AP15 the coordinator also owns the entry's **children** (Q3 of
``docs/WORKINGPLAN.md`` §6, rule 5 of §5: the child *config subentry* is the
source of truth). On load, ``State.children`` is derived from the entry's
``child`` subentries through ``logic/children.py``: the subentry declares name,
grade, privileges and account link, while the stored child only contributes
runtime data (``locked_until``, an unnamed grade, privileges the workflow already
unlocked). A stored child with no matching subentry is **dropped** -- with its
open challenges and results, which would otherwise reference an unknown child --
and the drop is recorded in ``repair_issues`` as a named note, the same
invariant-summary shape ``adapter_repair.py`` reports for ``lerntausch_repair_state``.
An entry that has no child subentries at all keeps the AP07/AP14 shape, where the
children seeded from ``entry.data`` stay authoritative.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import MIN_GRADE, STORAGE_VERSION
from .logic import (
    CHILD_SUBENTRY_TYPE,
    Child,
    State,
    Workflow,
    children_from_subentries,
    normalise_options,
    options_defaults,
    reconcile_children,
)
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


def configured_children(
    entry: ConfigEntry,
    state: State | None = None,
) -> tuple[Child, ...] | None:
    """
    Return the children an entry's ``child`` subentries declare, or ``None``.

    ``None`` means the entry has **no** child subentries at all -- the AP07/AP14
    shape, where ``entry.data`` stays authoritative -- so seeding old entries keeps
    working. Otherwise every subentry is read through core's public ``ConfigSubentry``
    attributes (``unique_id`` plus ``data``) and handed to the logic layer together
    with ``state``, which only contributes the runtime data of a still-configured
    child (its lockout, an unnamed grade, privileges the workflow unlocked).
    """
    subentries = entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return children_from_subentries(pairs, state)


def options_from_entry(entry: ConfigEntry) -> dict[str, object]:
    """Return the normalised options a config entry carries, defaults filling in."""
    return normalise_options(getattr(entry, "options", None))


class LernTauschCoordinator:
    """Owns the current state, the entry's options and persists state via storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the coordinator to a Home Assistant instance with empty state."""
        self.hass = hass
        self.state: State = State()
        self.options: dict[str, object] = options_defaults()
        self.repair_issues: tuple[str, ...] = ()

    def _challenge_ids(self, state: State) -> frozenset[str]:
        """Return the set of challenge ids already present in ``state``."""
        return frozenset(challenge.challenge_id for challenge in state.challenges)

    def _derive_children(self, state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
        """
        Return ``state`` with its children taken from ``entry``, plus repair notes.

        With child subentries they win (Q3): the stored document keeps only runtime
        data and a stored child without a subentry is dropped together with its
        runtime references. Without subentries the AP07 seeding from ``entry.data``
        still fills an empty document and an already-populated one is left alone.
        """
        configured = configured_children(entry, state)
        if configured is None:
            if state.children:
                return state, ()
            return State(version=STORAGE_VERSION, children=children_from_entry(entry)), ()
        return reconcile_children(state, configured)

    async def async_new(self, entry: ConfigEntry) -> None:
        """Adopt the stored state and the entry's options, seeding on first setup."""
        self.options = options_from_entry(entry)
        stored = await async_load_state(self.hass)
        state, issues = self._derive_children(stored, entry)
        if state != stored:
            await async_save_state(self.hass, state)
        self.state = state
        self.repair_issues = issues

    async def async_update(self, entry: ConfigEntry | None = None) -> None:
        """Reload the state from storage and re-read ``entry.options`` when given."""
        self.state = await async_load_state(self.hass)
        if entry is not None:
            self.options = options_from_entry(entry)
            self.state, self.repair_issues = self._derive_children(self.state, entry)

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

"""
The **ChoreOps bridge** of LernTausch (**AP76**, **Q20** of §13).

A child claims a reward in ChoreOps, solves the task in LernTausch, and the
parent's word decides -- in ChoreOps as well (**Q20**). The bridge speaks
**only ChoreOps' public surface** (services, entities, states; **§13.4**),
and it is **optional**: without a mapping it is not even set up (v0.8.1).

Two directions:

* **ChoreOps -> LernTausch.** The bridge watches the **reward-status sensor**
  of every mapped pair. ChoreOps fires no bus events for a reward and has no
  WebSocket API, so the sensor is the only reliable channel: a state that
  changes to ``requested`` means the child claimed the reward, and the bridge
  asks LernTausch for the task of the privilege -- over the **AP61 path**
  (:func:`custom_components.lerntausch.services_reward.async_request_reward`,
  source ``choreops``), so the child gets the same task the rule names and
  the same note. The request is **idempotent**: one open challenge per child
  and reward, a second ``requested`` creates no second task.

* **LernTausch -> ChoreOps.** After the parent's decision the bridge reports
  it back: ``choreops.approve_reward`` after an approval,
  ``choreops.disapprove_reward`` after a refusal and after the window closed.
  Every call carries the ``config_entry_id`` of the ChoreOps instance and the
  **context of the parent who decided**, so ChoreOps' own rights check
  (``is_user_authorized_for_action``) sees a real person. The calls themselves
  live in :mod:`custom_components.lerntausch.choreops_report`.

Two rules shape the reporting: **the order is ChoreOps first, the entity
action second** (the call is the *report of the decision to the world outside
LernTausch*, the entity action of **AP60** is LernTausch's own follow-up -- and
a ChoreOps that refuses the call does **not** take the decision back: the
entity action runs anyway), and **a failure is a repair note, never a silent
error** (a renamed name, a deleted reward, an unloaded ChoreOps: the note
``choreops_link_broken`` says so, and the **LernTausch approval stays as it
is** -- the decision belongs to the parents, not to ChoreOps).

The bridge lives with the entry: it is set up with it and unloaded with it,
so an unloaded entry keeps no listener and no coordinator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event

from .choreops_entities import ATTR_REWARD_NAME, ATTR_USER_NAME, attribute_text
from .choreops_pairs import (
    choreops_pair_sensors,
    choreops_reward_status_entities,
    choreops_starting,
)
from .choreops_report import (
    NOTE_BROKEN,
    report_auto_bonus,
    report_bonus,
    report_decision,
    report_expiry,
)
from .logic import REWARD_SOURCE_CHOREOPS, ChoreOpsLink, RewardRequest, is_expiry_miss

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from homeassistant import HomeAssistant
    from homeassistant.core import Event

    from .coordinator import LernTauschCoordinator
    from .logic import State
    from .logic.models import Challenge, TaskResult

__all__ = [
    "ChoreOpsBridge",
    "NOTE_BROKEN",
    "NOTE_REFUSED",
    "REWARD_STATUS_REQUESTED",
]

#: The state of a reward-status sensor that means "the child claimed it".
REWARD_STATUS_REQUESTED = "requested"

#: The repair note of a request LernTausch refused (the child is busy, the
#: privilege is unknown): the task was not offered, and the user should know.
NOTE_REFUSED = "choreops_request_refused"


class ChoreOpsBridge:
    """
    The live bridge between one ChoreOps instance and one LernTausch entry.

    The bridge holds the **open** requests it made: the challenges it created
    over the AP61 path, keyed by their challenge id. That map is what makes
    the reporting exact -- the decision names a challenge, and the challenge
    names the pair it belongs to.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        coordinator: LernTauschCoordinator,
    ) -> None:
        """Bind the bridge to its Home Assistant, its entry and its coordinator."""
        self._hass = hass
        self._entry_id = entry_id
        self._coordinator = coordinator
        self._watched: dict[str, ChoreOpsLink] = {}
        self._pending: list[ChoreOpsLink] = []
        self._open: dict[str, ChoreOpsLink] = {}
        self._unsubscribers: list[Callable[[], None]] = []

    # --- the setup and the teardown ----------------------------------------

    async def async_setup(self) -> None:
        """
        Watch the reward-status sensors of the configured mappings.

        The sensor of a pair is found by its **names**. While ChoreOps is
        still starting its sensors carry no names yet: the bridge then watches
        **every** reward-status sensor of that instance and matches the pair
        on change. Only a sensor missing from a *loaded* ChoreOps is reported
        as ``choreops_link_broken``.
        """
        notes: list[str] = []
        watched: dict[str, ChoreOpsLink] = {}
        pending: list[ChoreOpsLink] = []
        entity_ids: set[str] = set()
        for link in self._coordinator.choreops_links:
            sensors = choreops_pair_sensors(self._hass, link.choreops_entry_id)
            entity_id = sensors.get((link.user_name, link.reward_name))
            if entity_id:
                watched[entity_id] = link
                entity_ids.add(entity_id)
            elif not choreops_starting(self._hass, link.choreops_entry_id):
                notes.append(
                    f"{NOTE_BROKEN}: {link.child_id} (no reward-status sensor for "
                    f"{link.user_name!r} / {link.reward_name!r})",
                )
            else:
                pending.append(link)
                entity_ids.update(
                    choreops_reward_status_entities(self._hass, link.choreops_entry_id),
                )
        self._watched = watched
        self._pending = pending
        if entity_ids:
            self._unsubscribers.append(
                async_track_state_change_event(
                    self._hass, sorted(entity_ids), self._on_state_change
                ),
            )
        self._note(notes)

    def _link_for(self, entity_id: str, new_state: object) -> ChoreOpsLink | None:
        """
        Return the mapping a changed sensor belongs to, ``None`` for none.

        A sensor of an instance that was still starting is matched by the
        names its state now carries -- and remembered for the next change.
        """
        link = self._watched.get(entity_id)
        if link is not None or not self._pending:
            return link
        attributes = getattr(new_state, "attributes", None) or {}
        user = attribute_text(attributes, ATTR_USER_NAME)
        reward = attribute_text(attributes, ATTR_REWARD_NAME)
        for candidate in self._pending:
            if (candidate.user_name, candidate.reward_name) == (user, reward):
                self._watched[entity_id] = candidate
                self._pending.remove(candidate)
                return candidate
        return None

    async def async_unload(self) -> None:
        """
        Stop watching the sensors -- an unloaded entry keeps nothing.

        The listeners go first: a late state change reaches no coordinator.
        """
        for unsubscribe in self._unsubscribers:
            unsubscribe()
        self._unsubscribers.clear()
        self._watched.clear()
        self._pending.clear()
        self._open.clear()

    # --- ChoreOps -> LernTausch --------------------------------------------

    @callback
    def _on_state_change(self, event: Event) -> None:
        """
        React to a change of a watched reward-status sensor.

        Core's :func:`homeassistant.helpers.event.async_track_state_change_event`
        hands the listener **one** ``state_changed`` event whose ``data`` carries
        ``entity_id``, ``old_state`` and ``new_state``. The listener is a
        ``@callback``, so core runs it in the event loop (a plain function would
        run in the executor, where ``async_create_task`` is not thread-safe);
        the request itself runs as a task.
        """
        data = getattr(event, "data", None) or {}
        new_state = data.get("new_state")
        entity_id = str(data.get("entity_id") or getattr(new_state, "entity_id", "") or "")
        if str(getattr(new_state, "state", "")) != REWARD_STATUS_REQUESTED:
            return
        link = self._link_for(entity_id, new_state)
        if link is None:
            return
        self._hass.async_create_task(self._async_request(link))

    async def _async_request(self, link: ChoreOpsLink) -> None:
        """
        Ask LernTausch for the task of the privilege of ``link``.

        The **AP61 path** is used -- the same one the public action uses --
        with the source ``choreops``: the task follows from the privilege and
        the child gets the ordinary note. A request that LernTausch refuses
        (the child is busy, the privilege is unknown) is a repair note, not a
        crash: ChoreOps keeps its claim, and the user is told.
        """
        if self._is_open(link):
            return
        # The import is local: ``services_reward`` reaches the coordinator,
        # and the coordinator reaches this module -- a module-level import
        # would close the circle.
        from .services_reward import async_request_reward

        try:
            challenge_id = await async_request_reward(
                self._hass,
                self._entry_id,
                self._coordinator,
                link.child_id,
                link.privilege,
                link.reward_name,
                source=REWARD_SOURCE_CHOREOPS,
            )
        except Exception as err:  # noqa: BLE001 -- a refusal must not break the bridge
            self._note((f"{NOTE_REFUSED}: {link.child_id} ({err})",))
            return
        self._open[challenge_id] = link

    def _is_open(self, link: ChoreOpsLink) -> bool:
        """Say whether a challenge of this child and privilege is already open."""
        return any(
            open_link.child_id == link.child_id and open_link.privilege == link.privilege
            for open_link in self._open.values()
        )

    # --- LernTausch -> ChoreOps --------------------------------------------

    async def async_decided(
        self,
        challenge_id: str,
        request: RewardRequest | None,
        *,
        granted: bool,
        user_id: str | None,
    ) -> tuple[str, ...]:
        """
        Report the parent's decision about a challenge to ChoreOps.

        A challenge that came from ChoreOps (the request carries the source
        ``choreops``) is reported back: the reward is approved or refused. A
        challenge **without** a ChoreOps relation is the other half of the
        bridge -- "Lernen bringt Punkte": a granted task awards the ChoreOps
        bonus of the mapping, if the mapping names one.
        """
        link = self._open.pop(challenge_id, None)
        notes: list[str] = []
        if request is not None and request.source == REWARD_SOURCE_CHOREOPS:
            if link is None:
                # The challenge was not opened by this bridge -- the entry was
                # reloaded in between, for instance. The mapping of the child
                # and the privilege names the pair all the same.
                link = self._link_of(request.child_id, request.privilege)
            if link is None:
                notes.append(
                    f"{NOTE_BROKEN}: {request.child_id} (no ChoreOps mapping for "
                    f"the privilege {request.privilege!r})",
                )
            else:
                notes += await report_decision(
                    self._hass,
                    link,
                    granted=granted,
                    user_id=user_id,
                )
        elif granted:
            child_id = request.child_id if request is not None else self._child_of(challenge_id)
            if child_id:
                notes += await self._report_bonus(child_id, user_id=user_id)
        return tuple(notes)

    async def async_transition(self, before: State, after: State) -> tuple[str, ...]:
        """
        Report what a transition did to the bridge's own challenges.

        Two things are reported here:

        * the **expiry** of a challenge the bridge asked for -- the window
          closed, nobody answered, so ChoreOps is told that the reward was
          refused (``choreops.disapprove_reward``), and
        * the **bonus** of a task that was granted without a parent (a rule
          that asks for no confirmation unlocks the privilege with the answer
          itself): the bonus of the mapping, if it names one.
        """
        notes = await self._report_expiry(before, after)
        notes += await self._report_auto_bonus(before, after)
        return tuple(notes)

    async def _report_bonus(self, child_id: str, *, user_id: str | None) -> tuple[str, ...]:
        """Award the ChoreOps bonus of the mapping of one child."""
        link = self._link_of_child(child_id)
        if link is None:
            return ()
        return await report_bonus(self._hass, link, user_id=user_id)

    async def _report_expiry(self, before: State, after: State) -> tuple[str, ...]:
        """Tell ChoreOps that the window of a claimed reward closed."""
        notes: list[str] = []
        for challenge_id, link in list(self._open.items()):
            result = self._new_result(before, after, challenge_id)
            if result is None:
                continue
            # The challenge is decided in this transition: the bridge's own
            # bookkeeping is done -- a later claim of the same reward may ask
            # for a new task.
            del self._open[challenge_id]
            challenge = self._challenge(after, challenge_id)
            if challenge is None or not is_expiry_miss(challenge, result):
                continue
            notes += await report_expiry(self._hass, link)
        return tuple(notes)

    async def _report_auto_bonus(self, before: State, after: State) -> tuple[str, ...]:
        """Award the bonus of a task that was granted without a parent."""
        return await report_auto_bonus(
            self._hass,
            self._coordinator.choreops_links,
            before,
            after,
        )

    # --- the small helpers --------------------------------------------------

    def _link_of_child(self, child_id: str) -> ChoreOpsLink | None:
        """Return the mapping of one child, if it has one."""
        return next(
            (link for link in self._coordinator.choreops_links if link.child_id == child_id),
            None,
        )

    def _link_of(self, child_id: str, privilege: str) -> ChoreOpsLink | None:
        """Return the mapping of one child and privilege, if there is one."""
        return next(
            (
                link
                for link in self._coordinator.choreops_links
                if link.child_id == child_id and link.privilege == privilege
            ),
            None,
        )

    def _child_of(self, challenge_id: str) -> str | None:
        """Return the child a challenge belongs to."""
        for result in self._coordinator.state.results:
            if result.challenge_id == challenge_id:
                return result.child_id
        for challenge in self._coordinator.state.challenges:
            if challenge.challenge_id == challenge_id:
                return challenge.child_id
        return None

    def _new_result(self, before: State, after: State, challenge_id: str) -> TaskResult | None:
        """Return the result this transition recorded for a challenge."""
        known = {result.challenge_id for result in before.results}
        return next(
            (
                result
                for result in after.results
                if result.challenge_id == challenge_id and result.challenge_id not in known
            ),
            None,
        )

    def _challenge(self, state: State, challenge_id: str) -> Challenge | None:
        """Return the challenge record of one challenge id."""
        return next(
            (challenge for challenge in state.challenges if challenge.challenge_id == challenge_id),
            None,
        )

    def _note(self, notes: Sequence[str]) -> None:
        """Record the repair notes of the bridge on the coordinator."""
        if not notes:
            return
        self._coordinator.repair_issues = (*self._coordinator.repair_issues, *notes)

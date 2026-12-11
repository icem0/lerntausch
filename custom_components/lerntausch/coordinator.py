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
listener -- is what applies an edited value. They stay *defaults* (**Q4** in
``docs/WORKINGPLAN.md`` §6): a rule or task naming its own budget still wins.

Since AP15/AP16 the coordinator also owns every **config subentry** of the entry
(**Q3** of ``docs/WORKINGPLAN.md`` §6, rule 5 of §5: a subentry is the source of
truth for what an entry configures). On load the stored document is re-derived
through ``logic/children.py``, ``logic/tasks.py`` and ``logic/rules.py``:

* ``State.children`` comes from the entry's ``child`` subentries; the stored child
  only contributes runtime data (``locked_until``, the privileges the workflow
  already unlocked) -- the class is **derived** from the birth year the subentry
  names (``logic/school.py``), not configured;
* ``State.tasks`` comes from the ``task`` subentries, and a stored task nobody
  configures is kept **only** while an open challenge or a recorded result still
  references it -- that is how the tasks AP04/AP05 generate at runtime survive;
* ``State.rules`` comes from the ``rule`` subentries, whose budgets fall back to
  the stored rule and then to the entry knobs (**Q4**, never a cap).

A stored child/task/rule without a matching subentry is **dropped** -- with the
open challenges and results that would otherwise reference an unknown object --
and every drop or repair is recorded in ``repair_issues`` as a named note, the
same invariant-summary shape ``adapter_repair.py`` reports for
``lerntausch_repair_state``. An entry that has **no** subentries of one type at
all keeps the AP07 shape for that half, where ``entry.data`` (and the stored
document) stays authoritative, so seeding old entries keeps working.

Since AP17 ``state`` became a **property** whose setter hands a change to the
push listeners of the entity/notification surface (:meth:`add_state_listener`):
the manifest declares ``iot_class: local_push``, so nothing polls a status
sensor -- the coordinator reporting a new state is what writes its snapshot.
Every transition in AP07-AP16 assigns to ``state`` (the AP12 services and the
AP13 WebSocket handlers included), so the seam sees all of them and neither of
those files had to change. A listener raising surfaces in the transition that
triggered it, which is how a broken entity shows up.

Since AP36 the coordinator also owns the **approver list** of the entry: the
accounts that hold the parent role without being an admin (**Q6**). They live in
``entry.options`` under ``approvers``, the Options dialog is where the user picks
them, and the coordinator hands them to the rights registry on every setup and
every reload (:meth:`LernTauschCoordinator._apply_approvers`).

Since AP55 it also reads the entry's **``parent`` config subentries** (**Q14**
of ``docs/WORKINGPLAN.md`` §13): the account, the parent's own notify target and
the two switches -- *config*, so no ``Parent`` joins the stored ``State`` and the
parent role stays the account's. :meth:`_apply_parents` keeps them in ``parents``
and ``parent_targets``, and the delivery layer reads the latter as **Q15**'s
parent half -- which since AP56 is gated by the matrix switches and the two
Ruhefenster that joined the same ``entry.options``.

Since AP61 it also owns the **open reward requests** of the entry: the
privilege, the source and the reason of a reward somebody asked for (**Q20**).
Since AP75 it also reads the entry's **``choreops_link`` config subentries**
(**Q20**): the mapping of a child, a privilege and a parent into ChoreOps --
*config*, like a parent and a reward (**Q3**): it grants no right and reaches
no stored ``State``. Since **AP77** it also reports the two guards of the
ChoreOps support: a loaded ``kidschores`` entry and a ChoreOps below 1.6.0.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from .choreops_support import apply_choreops
from .coordinator_config import (
    apply_parents,
    configured_children,
    configured_rules,
    configured_tasks,
    derive_subentries,
    options_from_entry,
)
from .coordinator_rewards import apply_choreops_rewards, apply_rewards, run_rewards
from .logic import (
    ChallengeExpiredError,
    ChoreOpsLink,
    ChoreOpsReward,
    Parent,
    Reward,
    RewardRequests,
    State,
    Workflow,
    approver_ids_from_options,
    entry_budgets,
    history_days_from_options,
    options_defaults,
)
from .storage import async_load_state, async_save_state
from .ws_registry import set_approvers

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant import ConfigEntry, HomeAssistant

    from .choreops_bridge import ChoreOpsBridge

__all__ = [
    "LernTauschCoordinator",
    "configured_children",
    "configured_rules",
    "configured_tasks",
    "options_from_entry",
]


class LernTauschCoordinator:
    """Owns the current state, the entry's options and persists state via storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the coordinator to a Home Assistant instance with empty state."""
        self.hass = hass
        self._state: State = State()
        self.options: dict[str, object] = options_defaults()
        self.repair_issues: tuple[str, ...] = ()
        self._state_listeners: list[Callable[[], None]] = []
        self.parents: tuple[Parent, ...] = ()
        self.parent_targets: dict[str, str] = {}
        # **AP60** (**Q19**): the rewards of the entry -- one per privilege.
        self.rewards: tuple[Reward, ...] = ()
        # **AP79** (**Q20**): the rewards defined in ChoreOps -- one per privilege.
        self.choreops_rewards: tuple[ChoreOpsReward, ...] = ()
        # **AP61** (**Q20**): the open reward requests, keyed by their challenge.
        self.reward_requests: RewardRequests = RewardRequests()
        # **AP75** (**Q20**): the ChoreOps mappings of the entry -- one per child.
        self.choreops_links: tuple[ChoreOpsLink, ...] = ()
        # **AP76** (**Q20**): the live bridge to ChoreOps, set up with the entry.
        self.choreops_bridge: ChoreOpsBridge | None = None

    def _state_get(self) -> State:
        """Return the current state (the AP02 document the transitions replace)."""
        return self._state

    def _state_set(self, replacement: State) -> None:
        """Adopt a new state and report the change to every listener."""
        previous = self._state
        self._state = replacement
        if replacement is not previous and replacement != previous:
            self._publish()

    # A real get/set property, the way core builds its ``_attr_`` ones
    # (``helpers/entity.py``:359 ``_make_attr_property``): the reads of ``state``
    # the AP07-AP16 code does must keep working while the writes are what the
    # push listeners hang on. A second plain ``def state`` instead -- mypy's
    # write-only idiom -- would replace the getter at runtime, i.e. publish
    # nothing and make every read of ``state`` return a method.
    state = property(_state_get, _state_set)

    def _publish(self) -> None:
        """Hand one state change to every listener registered on this coordinator."""
        for listener in self._state_listeners:
            listener()

    def add_state_listener(self, listener: Callable[[], None]) -> None:
        """
        Register a push listener on the AP17 seam.

        A listener is called once per *changed* state assignment, and the state it
        reads is already the new one, since the assignment happens before the
        publication. This is the coordinator's own stand-in for core's
        ``AsyncUpdateCoordinator.async_add_listener``, whose callback takes no
        argument (``helpers/event``-free, ``coordinator.py``): this integration is
        ``local_push`` (``manifest.json`` ``iot_class``), so a status sensor is
        written when the coordinator reports a new state instead of being polled on
        a scan interval. The transition itself is not handed over, which is why a
        listener that needs the state *before* the change cannot use this seam --
        and none of this integration's listeners does.
        """
        self._state_listeners.append(listener)

    def remove_state_listener(self, listener: Callable[[], None]) -> None:
        """Unregister a push listener, so a removed entity stops being written."""
        self._state_listeners.remove(listener)

    def clear_state_listeners(self) -> None:
        """
        Forget every push listener, so a dropped coordinator stops being observed.

        The entity platforms unregister their own listeners when core removes an
        entity (:meth:`async_will_remove_from_hass`), but the entry's notification
        listener belongs to the integration, which :func:`async_unload_entry` holds
        until it drops the coordinator -- so unloading clears the rest.
        """
        self._state_listeners.clear()

    def clock(self) -> str:
        """Return the wall clock the runtime views of ``state`` are evaluated at."""
        return datetime.now().isoformat(timespec="seconds")

    def history_days(self) -> int:
        """
        Return the entry's own history window in days (AP34).

        The knob ``history_max_days`` in the Options dialog used to be ignored --
        the pruning used the constant instead. The window belongs to the entry,
        so it is read from its options.
        """
        return history_days_from_options(self.options)

    def budgets(self) -> tuple[int, int, int]:
        """
        Return the entry's own budgets as the fallback for a task no rule names.

        **Q4**: a rule that names its own values wins over these, and these win
        over the ``const.py`` defaults -- so the Options dialog really reaches
        the challenges (AP33).
        """
        return entry_budgets(self.options)

    def _challenge_ids(self, state: State) -> frozenset[str]:
        """Return the set of challenge ids already present in ``state``."""
        return frozenset(challenge.challenge_id for challenge in state.challenges)

    async def _apply_parents(self, entry: ConfigEntry) -> tuple[str, ...]:
        """
        Take the entry's ``parent`` subentries over and return the notes on them.

        The work lives in :func:`custom_components.lerntausch.coordinator_config.apply_parents`
        so that this module stays under the repository's 400-line budget.
        """
        return await apply_parents(self, entry)

    async def _apply_choreops(self, entry: ConfigEntry) -> tuple[str, ...]:
        """
        Take the ChoreOps half of the entry over and return the notes on it.

        The work lives in :func:`custom_components.lerntausch.choreops_support.apply_choreops`
        so that this module stays under the repository's 400-line budget.
        """
        return await apply_choreops(self, entry)

    def _apply_rewards(self, entry: ConfigEntry) -> tuple[str, ...]:
        """
        Take the entry's ``reward`` subentries over and return the notes on them.

        **AP60** (**Q19**): a reward names the entity action a **privilege**
        causes -- *config*, like a parent (**Q3**), never part of the stored
        ``State``. The reading is in ``coordinator_rewards``.
        """
        privileges = {rule.privilege for rule in self.state.rules}
        self.rewards, issues = apply_rewards(entry, privileges)
        self.choreops_rewards, choreops_issues = apply_choreops_rewards(
            entry,
            privileges,
        )
        return issues + choreops_issues

    async def async_apply_rewards(
        self,
        before: State,
        *,
        user_id: str | None = None,
        skip_choreops: tuple[tuple[str, str], ...] = (),
    ) -> tuple[str, ...]:
        """
        Run the entity actions the transition from ``before`` earned (**AP60**).

        A reward runs **after** the privilege is unlocked -- which is after the
        parent's approval when the rule asks for one (**Q18**/**Q19**) -- and a
        denied or expired challenge runs the reward's optional ``revert_action``.

        What could not be run (an entity that does not exist, a service that
        refuses the call) is returned as a note, so the caller can report it
        instead of swallowing it. The work itself lives in ``coordinator_rewards``.

        Since **AP76** the ChoreOps bridge is part of it: the expiry of a
        claimed reward is reported to ChoreOps **before** the entity action
        runs -- ChoreOps first, the entity action behind it.
        """
        return await run_rewards(
            self,
            before,
            user_id=user_id,
            skip_choreops=skip_choreops,
        )

    async def async_new(self, entry: ConfigEntry) -> None:
        """Adopt the stored state and the entry's options, seeding on first setup."""
        self.options = options_from_entry(entry)
        self._apply_approvers()
        stored = await async_load_state(self.hass)
        state, issues = derive_subentries(stored, entry, self.options)
        issues += await self._apply_parents(entry)
        self.state = state
        issues += self._apply_rewards(entry)
        issues += await self._apply_choreops(entry)
        if state != stored:
            await async_save_state(self.hass, state)
        # The notes are written *before* the state is adopted, so a listener of the
        # AP17 push seam sees both halves of one transition (notify_helper reports
        # them as the ``repair`` notification).
        self.repair_issues = issues
        self.state = state

    async def async_update(self, entry: ConfigEntry | None = None) -> None:
        """Reload the state from storage and re-read ``entry.options`` when given."""
        self.state = await async_load_state(self.hass)
        if entry is not None:
            self.options = options_from_entry(entry)
            self._apply_approvers()
            derived, issues = derive_subentries(self.state, entry, self.options)
            issues += await self._apply_parents(entry)
            self.state = derived
            issues += self._apply_rewards(entry)
            issues += await self._apply_choreops(entry)
            self.repair_issues = issues

    def _apply_approvers(self) -> None:
        """
        Hand the entry's approver accounts to the rights registry (AP36).

        The **approver list** is a setting of the entry (``entry.options``
        under ``approvers``): it is the second way to hold the parent role
        (**Q6**) -- an admin is a parent anyway, an approver is one without
        admin rights. The registry is what both rights paths read
        (:func:`custom_components.lerntausch.ws_payload_filter.resolve_viewer`).

        The list is written on every setup and on every reload, so an edited
        Options dialog takes effect with the reload core performs for an
        ``OptionsFlowWithReload``. The registry holds the list of the **entry
        that is set up last** -- the integration is a single ``device`` entry
        (``manifest.json``), so there is one list.
        """
        set_approvers(self.hass, approver_ids_from_options(self.options))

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
        offered = Workflow().start_challenge(
            self.state,
            child_id,
            now,
            seed=seed,
            budgets=self.budgets(),
            history_days=self.history_days(),
        )
        fresh = [
            challenge for challenge in offered.challenges if challenge.challenge_id not in before
        ]
        if not fresh:
            msg = f"request_challenge: child {child_id!r} produced no new challenge"
            raise ValueError(msg)
        challenge_id = fresh[-1].challenge_id
        before_state = self.state
        self.state = Workflow().submit_answer(
            offered,
            challenge_id,
            answer,
            now,
            budgets=self.budgets(),
            history_days=self.history_days(),
        )
        await self.async_save()
        await self.async_apply_rewards(before_state)
        return challenge_id

    async def async_submit_answer(
        self,
        challenge_id: str,
        answer: object,
        now: str,
    ) -> None:
        """Grade an answer against an already-open challenge and persist."""
        before = self.state
        try:
            self.state = Workflow().submit_answer(
                self.state,
                challenge_id,
                answer,
                now,
                budgets=self.budgets(),
                history_days=self.history_days(),
            )
        except ChallengeExpiredError as err:
            # The auto-miss the expiry recorded is in the error's state: it must
            # be persisted, or the miss and the resolved challenge are lost.
            self.state = err.state
            await self.async_save()
            await self.async_apply_rewards(before)
            raise
        await self.async_save()
        await self.async_apply_rewards(before)

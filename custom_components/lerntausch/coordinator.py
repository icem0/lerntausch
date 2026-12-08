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
accounts that hold the parent role without being an admin (**Q6**). They live
in ``entry.options`` under ``approvers``, the Options dialog is where the user
picks them, and the coordinator hands them to the rights registry on every
setup and every reload (:meth:`LernTauschCoordinator._apply_approvers`).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import TYPE_CHECKING

from .const import MIN_GRADE, STORAGE_VERSION
from .logic import (
    CHILD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    ChallengeExpiredError,
    Child,
    Rule,
    State,
    Task,
    Workflow,
    approver_ids_from_options,
    children_from_subentries,
    entry_budgets,
    history_days_from_options,
    normalise_options,
    options_defaults,
    reconcile_children,
    reconcile_tasks_and_rules,
    rules_from_subentries,
    tasks_from_subentries,
)
from .notify_targets import without_notify_service
from .storage import async_load_state, async_save_state
from .ws_registry import set_approvers

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = [
    "LernTauschCoordinator",
    "configured_children",
    "configured_rules",
    "configured_tasks",
    "options_from_entry",
]


def children_from_entry(entry: ConfigEntry) -> tuple[Child, ...]:
    """Build validated seed children from a config entry's display names."""
    data = getattr(entry, "data", None) or {}
    names = data.get("children", []) if isinstance(data, Mapping) else []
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
    child (its lockout, the privileges the workflow unlocked).

    The notify target of a child (``notify_service``, AP35/F8) is stripped before
    the data reaches the logic layer: the model knows the person's data only and
    refuses every other key.
    """
    subentries = entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple(
        (subentry.unique_id, without_notify_service(subentry.data))
        for subentry in subentries
    )
    return children_from_subentries(pairs, state)


def configured_tasks(entry: ConfigEntry) -> tuple[Task, ...] | None:
    """
    Return the tasks an entry's ``task`` subentries configure, or ``None``.

    ``None`` again means "this entry names no task subentries at all", which keeps
    the AP07 shape for that half of the document. A task is whole config -- the
    AP02 ``Task`` has no runtime half -- so the subentry wins outright and no
    stored task is consulted here; which *stored* tasks an open challenge or a
    recorded result still needs is a decision
    :func:`logic.rules.reconcile_tasks_and_rules` makes jointly with the rules.
    """
    subentries = entry.get_subentries_of_type(TASK_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return tasks_from_subentries(pairs)


def configured_rules(
    entry: ConfigEntry,
    state: State | None = None,
    options: object = None,
) -> tuple[Rule, ...] | None:
    """
    Return the rules an entry's ``rule`` subentries configure, or ``None``.

    ``state`` supplies the budgets of the rules that are still configured and
    ``options`` the entry knobs that fill a budget no rule names -- **Q4**'s
    fallback chain subentry → stored rule → entry options → ``const.py``, which
    :func:`logic.rules.rule_from_subentry` applies. Nothing here clamps a value.
    """
    subentries = entry.get_subentries_of_type(RULE_SUBENTRY_TYPE)
    if not subentries:
        return None
    pairs = tuple((subentry.unique_id, subentry.data) for subentry in subentries)
    return rules_from_subentries(pairs, state, options)


def options_from_entry(entry: ConfigEntry) -> dict[str, object]:
    """Return the normalised options a config entry carries, defaults filling in."""
    return normalise_options(getattr(entry, "options", None))


class LernTauschCoordinator:
    """Owns the current state, the entry's options and persists state via storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Bind the coordinator to a Home Assistant instance with empty state."""
        self.hass = hass
        self._state: State = State()
        self.options: dict[str, object] = options_defaults()
        self.repair_issues: tuple[str, ...] = ()
        self._state_listeners: list[Callable[[], None]] = []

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

    def _derive_tasks_and_rules(
        self,
        state: State,
        entry: ConfigEntry,
    ) -> tuple[State, tuple[str, ...]]:
        """
        Return ``state`` with its tasks and rules taken from ``entry``, plus notes.

        A half with no subentries of its type passes ``None`` and therefore stays
        runtime data (rule 5 of §5), so the AP07 document of an entry that only
        configures children is untouched. The repair is joint -- a ``Rule`` only
        makes sense against the tasks it names -- so
        :func:`logic.rules.reconcile_tasks_and_rules` drops a task nobody
        configures, prunes the challenges and results that referenced it and
        repairs a rule naming such a task, one note per step.
        """
        return reconcile_tasks_and_rules(
            state,
            configured_tasks(entry),
            configured_rules(entry, state, self.options),
        )

    def _derive_subentries(self, state: State, entry: ConfigEntry) -> tuple[State, tuple[str, ...]]:
        """Return ``state`` re-derived from every config subentry type, plus all notes."""
        derived, notes = self._derive_children(state, entry)
        derived, task_notes = self._derive_tasks_and_rules(derived, entry)
        return derived, notes + task_notes

    async def async_new(self, entry: ConfigEntry) -> None:
        """Adopt the stored state and the entry's options, seeding on first setup."""
        self.options = options_from_entry(entry)
        self._apply_approvers()
        stored = await async_load_state(self.hass)
        state, issues = self._derive_subentries(stored, entry)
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
            derived, issues = self._derive_subentries(self.state, entry)
            self.repair_issues = issues
            self.state = derived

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
        self.state = Workflow().submit_answer(
            offered,
            challenge_id,
            answer,
            now,
            budgets=self.budgets(),
            history_days=self.history_days(),
        )
        await self.async_save()
        return challenge_id

    async def async_submit_answer(
        self,
        challenge_id: str,
        answer: object,
        now: str,
    ) -> None:
        """Grade an answer against an already-open challenge and persist."""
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
            raise
        await self.async_save()

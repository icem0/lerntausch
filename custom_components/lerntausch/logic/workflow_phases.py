"""
Pure building blocks for the LernTausch challenge lifecycle (AP06).

Every helper is a pure function over the AP02 ``State``: no frozen dataclass
is mutated in place, callers receive new instances, and the JSON roundtrip
of the resulting state stays lossless. ``workflow.py`` composes these into
the state machine itself.

Lifecycle (per child): idle -> offered (a task with an expiry window) ->
answered (a wrong attempt inside the attempt budget) -> graded -> unlocked
(the rule's privilege is added to the child) or wrong-attempt exhausted ->
locked out for ``lockout_minutes`` -> idle again. Expired-but-open
challenges auto-miss on every transition, and the history is pruned by
timestamp to the entry's own ``history_max_days`` window.

**AP34** corrected three things here: the history window is a parameter
(``prune_history``) instead of the ``HISTORY_MAX_DAYS`` constant; an expired
challenge that nobody answered has the phase ``expired`` instead of
``offered`` (the task is dead -- the card must not offer it); and the phase
``unlocked`` is read from the **child's own** privileges, so the pruning of
old results cannot take a privilege away from the child.

**AP40** made the **challenge id opaque**: it is a one-way digest of the
challenge, so no id a child sees spells out the task -- and with it the
answer a freely configured task id may carry.

Randomness follows the AP04/AP05 convention (standard library PRNG via the
selector); it is only used to pick which task to offer and never protects
anything.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from enum import StrEnum

from ..const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from .approval import Approval, is_approved, is_pending
from .challenge_ids import new_challenge_id
from .history import history_days_from_options, prune_history
from .models import Challenge, Child, State, Task, TaskResult
from .timestamps import format_timestamp, parse_timestamp
from .validation import validate_lockout_minutes

__all__ = [
    "ChallengePhase",
    "advance_expiry",
    "apply_unlocks",
    "build_challenge",
    "challenge_phase",
    "child_locked",
    "child_phase",
    "child_privileges",
    "completed_privileges",
    "deadline_of",
    "history_days_from_options",
    "is_expired",
    "is_expiry_miss",
    "lockout_until",
    "new_challenge_id",
    "prune_history",
    "resolved_challenge_ids",
    "rule_config_for",
    "stable_answer",
]


class ChallengePhase(StrEnum):
    """Lifecycle phase of a challenge as observed at a given point in time."""

    IDLE = "idle"
    OFFERED = "offered"
    ANSWERED = "answered"
    UNLOCKED = "unlocked"
    GRADED = "graded"
    LOCKED_OUT = "locked_out"
    #: AP34.3: the window closed and nobody answered -- the task is dead,
    #: so the card must not offer it any more.
    EXPIRED = "expired"
    #: **AP59** (**Q18**): the answer is correct, but the parent has not
    #: confirmed it yet -- the privilege is not unlocked and the card waits.
    AWAITING_APPROVAL = "awaiting_approval"
    #: **AP59**: the parent refused the answer; the result stays, no privilege.
    DENIED = "denied"


def rule_config_for(state: State, task: Task) -> tuple[int, int, int]:
    """
    Return ``(max_attempts, expiry_minutes, lockout_minutes)`` for a task.

    A task inherits the configuration of the first rule that references it;
    otherwise the ``const.py`` defaults apply.
    """
    for rule in state.rules:
        if task.task_id in rule.task_ids:
            return rule.max_attempts, rule.expiry_minutes, rule.lockout_minutes
    return DEFAULT_MAX_ATTEMPTS, DEFAULT_CHALLENGE_EXPIRY_MIN, DEFAULT_LOCKOUT_MIN


def deadline_of(challenge: Challenge) -> str:
    """
    Return the ISO timestamp at which the challenge's window closes.

    The deadline is ``issued_at`` plus the challenge's own ``expiry_minutes``
    -- the same window ``is_expired`` measures against. It is what the caller
    reports when an answer arrives too late (AP34): the child learns *when*
    the task died, not just that it did.
    """
    issued = parse_timestamp(f"challenge {challenge.challenge_id}.issued_at", challenge.issued_at)
    return format_timestamp(issued + timedelta(minutes=challenge.expiry_minutes))


def build_challenge(
    state: State,
    child_id: str,
    task: Task,
    now: str,
    budgets: tuple[int, int, int] | None = None,
) -> Challenge:
    """
    Create an offered challenge with the config of its rule or the defaults.

    The budgets are resolved in this order (**Q4**): the **rule** that names the
    task wins, then the entry's own knobs (``budgets``, the fallback the caller
    passes), and only then the ``const.py`` defaults -- a rule that names its own
    values overrides the entry, an entry value overrides the default.
    """
    max_attempts, expiry_minutes, _lockout = budgets_for(state, task, budgets)
    return Challenge(
        challenge_id=new_challenge_id(state, child_id, task),
        child_id=child_id,
        task=task,
        max_attempts=max_attempts,
        expiry_minutes=expiry_minutes,
        attempts_used=0,
        issued_at=now,
    )


def budgets_for(
    state: State,
    task: Task,
    budgets: tuple[int, int, int] | None = None,
) -> tuple[int, int, int]:
    """
    Return the ``(max_attempts, expiry_minutes, lockout_minutes)`` of a task.

    **Q4**: a rule that names the task wins over the entry's own knobs, and the
    entry's knobs win over the ``const.py`` defaults. ``rule_config_for`` answers
    the same question for the rule alone; this one adds the fallback.
    """
    for rule in state.rules:
        if task.task_id in rule.task_ids:
            return rule.max_attempts, rule.expiry_minutes, rule.lockout_minutes
    if budgets is not None:
        return budgets
    return DEFAULT_MAX_ATTEMPTS, DEFAULT_CHALLENGE_EXPIRY_MIN, DEFAULT_LOCKOUT_MIN


def resolved_challenge_ids(state: State) -> frozenset[str]:
    """Return the challenge ids that already have a recorded result."""
    return frozenset(result.challenge_id for result in state.results)


def is_expired(challenge: Challenge, now: str) -> bool:
    """Report whether an open challenge has reached its expiry window at ``now``."""
    issued = parse_timestamp(f"challenge {challenge.challenge_id}.issued_at", challenge.issued_at)
    return parse_timestamp("now", now) >= issued + timedelta(minutes=challenge.expiry_minutes)


def advance_expiry(state: State, now: str) -> State:
    """
    Resolve every open-but-expired challenge as a miss (auto-miss).

    A miss records ``correct=False`` with the attempt budget considered used
    up; unlike the attempts-exhausted path, no ``locked_until`` penalty is
    applied here. Expiry is a separate path from wrong attempts (see module
    docstring).
    """
    resolved = resolved_challenge_ids(state)
    results = list(state.results)
    changed = False
    for challenge in state.challenges:
        if challenge.challenge_id in resolved:
            continue
        if not is_expired(challenge, now):
            continue
        results.append(
            TaskResult(
                challenge_id=challenge.challenge_id,
                child_id=challenge.child_id,
                task_id=challenge.task.task_id,
                correct=False,
                attempts=max(challenge.max_attempts, 1),
                given_answer=None,
                resolved_at=now,
            ),
        )
        changed = True
    if not changed:
        return state
    return State(
        version=state.version,
        children=state.children,
        tasks=state.tasks,
        rules=state.rules,
        challenges=state.challenges,
        results=tuple(results),
    )


def lockout_until(now: str, minutes: int) -> str | None:
    """Return the lockout timestamp, or ``None`` when the penalty is disabled."""
    validated = validate_lockout_minutes(minutes, "lockout_minutes")
    if validated <= 0:
        return None
    return format_timestamp(parse_timestamp("now", now) + timedelta(minutes=validated))


def completed_privileges(state: State, child_id: str) -> tuple[str, ...]:
    """Return the privileges of rules whose whole task set is solved by a child."""
    # **AP59** (**Q18**): only an **approved** correct answer counts -- a
    # result that waits for a parent (``pending``) or was refused (``denied``)
    # must not unlock the rule's privilege yet (or ever).
    correct = {
        result.task_id
        for result in state.results
        if result.correct and is_approved(result.approval) and result.child_id == child_id
    }
    return tuple(
        rule.privilege
        for rule in state.rules
        if all(task_id in correct for task_id in rule.task_ids)
    )


def apply_unlocks(state: State, child_id: str) -> State:
    """
    Add the privileges of newly completed rules to the child (no duplicates).

    **AP59**: a privilege is only added for an **approved** result --
    :func:`completed_privileges` filters the pending and denied ones out -- so
    granting an approval calls this exactly the way a plain correct answer did
    before AP59.
    """
    privileges = completed_privileges(state, child_id)
    if not privileges:
        return state
    children: list[Child] = []
    for child in state.children:
        if child.child_id == child_id:
            extras = tuple(p for p in privileges if p not in child.privileges)
            if extras:
                child = replace(child, privileges=child.privileges + extras)
        children.append(child)
    return replace(state, children=tuple(children))


def child_privileges(state: State, child_id: str) -> tuple[str, ...]:
    """
    Return the privileges a child **owns** -- read from the child, not the history.

    A privilege is earned once and stays: the child carries it in
    ``child.privileges``, while the *result history* that proves it is pruned
    by the history window (AP34). So the phase of a challenge must be read
    from the child -- otherwise the pruning would take a privilege away from
    the child that owns it.
    """
    for child in state.children:
        if child.child_id == child_id:
            return child.privileges
    return ()


def child_locked(child: Child, now: str) -> bool:
    """Report whether a child's lockout is still active at ``now``."""
    if child.locked_until is None:
        return False
    return parse_timestamp("child.locked_until", child.locked_until) > parse_timestamp("now", now)


def is_expiry_miss(challenge: Challenge, result: TaskResult) -> bool:
    """
    Report whether a recorded result is the auto-miss of the expiry window.

    The auto-miss (:func:`advance_expiry`) records the miss **at** the moment
    the window closed -- so the result is resolved at or after the deadline. A
    miss the child caused itself (the attempts exhausted) was recorded before
    the deadline: an answer that arrives too late never reaches the checker
    (see :meth:`Workflow.submit_answer`), it is auto-missed instead.
    """
    if result.correct:
        return False
    resolved = parse_timestamp(
        f"result {result.challenge_id}.resolved_at",
        result.resolved_at,
    )
    deadline = parse_timestamp(
        f"challenge {challenge.challenge_id}.issued_at",
        challenge.issued_at,
    ) + timedelta(minutes=challenge.expiry_minutes)
    return resolved >= deadline


def challenge_phase(state: State, challenge: Challenge, now: str) -> ChallengePhase:
    """
    Classify a single challenge by its lifecycle phase at ``now``.

    An **expired** challenge has the phase ``expired`` (AP34): its window
    closed, nobody answered, and the task is dead -- the card must not offer
    it as if it were waiting. That holds both while the challenge is still
    open and after the auto-miss recorded the miss.

    The phase ``unlocked`` is read from the **child's own** privileges
    (AP34): the result history that proves the rule is pruned by the history
    window, but the privilege the child earned stays with the child.
    """
    resolved = resolved_challenge_ids(state)
    if challenge.challenge_id not in resolved:
        if is_expired(challenge, now):
            return ChallengePhase.EXPIRED
        if challenge.attempts_used == 0:
            return ChallengePhase.OFFERED
        return ChallengePhase.ANSWERED
    result = next(item for item in state.results if item.challenge_id == challenge.challenge_id)
    if result.correct:
        return _approved_phase(state, result)
    for child in state.children:
        if child.child_id == result.child_id and child_locked(child, now):
            return ChallengePhase.LOCKED_OUT
    if is_expiry_miss(challenge, result):
        return ChallengePhase.EXPIRED
    return ChallengePhase.GRADED


def _approved_phase(state: State, result: TaskResult) -> ChallengePhase:
    """
    Return the phase of a **correct** result: waiting, refused or done (**AP59**).

    **Q18**: ``answered -> awaiting_approval -> granted|denied``. A pending
    answer has no privilege yet and a denied one never gets it, so neither can
    be the ``unlocked`` phase; an approved one (``auto`` or ``granted``) falls
    back to AP34's own rule -- unlocked when the child holds the privilege,
    graded otherwise.
    """
    if is_pending(result.approval):
        return ChallengePhase.AWAITING_APPROVAL
    if result.approval is Approval.DENIED:
        return ChallengePhase.DENIED
    privileges = child_privileges(state, result.child_id)
    unlocked_here = any(
        result.task_id in rule.task_ids and rule.privilege in privileges
        for rule in state.rules
    )
    return ChallengePhase.UNLOCKED if unlocked_here else ChallengePhase.GRADED


def child_phase(state: State, child_id: str, now: str) -> ChallengePhase:
    """Whole-child phase: idle/locked out or the phase of the open challenge."""
    resolved = resolved_challenge_ids(state)
    pending = [
        c
        for c in state.challenges
        if c.child_id == child_id and c.challenge_id not in resolved
    ]
    if pending:
        return challenge_phase(state, pending[-1], now)
    # **AP59**: a correct answer that waits for a parent is not ``idle`` -- the
    # child's next step is the parent's confirmation, not a new task.
    for result in state.results:
        if result.child_id == child_id and result.correct and is_pending(result.approval):
            return ChallengePhase.AWAITING_APPROVAL
    for child in state.children:
        if child.child_id == child_id:
            if child_locked(child, now):
                return ChallengePhase.LOCKED_OUT
            return ChallengePhase.IDLE
    msg = f"child_phase: unknown child_id {child_id!r}"
    raise ValueError(msg)


def stable_answer(value: object) -> object:
    """
    Return a JSON-stable copy of a graded answer (tuples become lists).

    ``check_mc`` reports ``normalized`` as a tuple; JSON roundtrips of tuples
    would decode back as lists, so we normalize once at the state boundary
    to keep ``state_from_json(state_to_json(state)) == state``.
    """
    if isinstance(value, tuple):
        return list(value)
    return value


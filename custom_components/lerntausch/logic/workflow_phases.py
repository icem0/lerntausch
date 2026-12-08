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
challenges auto-miss on every transition, and history is pruned by
timestamp to ``HISTORY_MAX_DAYS``.

Randomness follows the AP04/AP05 convention (standard library PRNG via the
selector); it is only used to pick which task to offer and never protects
anything.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import StrEnum

from ..const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    HISTORY_MAX_DAYS,
)
from .models import Challenge, Child, State, Task, TaskResult
from .validation import validate_lockout_minutes

__all__ = [
    "ChallengePhase",
    "advance_expiry",
    "build_challenge",
    "challenge_phase",
    "child_locked",
    "child_phase",
    "completed_privileges",
    "is_expired",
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


def _parse_time(label: str, value: str) -> datetime:
    """Parse an ISO-8601 timestamp or raise ``ValueError`` naming the field."""
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        msg = f"{label}: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg) from exc


def _format_time(value: datetime) -> str:
    """Render a datetime as the ISO-8601 shape used by the models."""
    return value.isoformat(timespec="seconds")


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


def new_challenge_id(state: State, child_id: str, task: Task) -> str:
    """
    Derive a fresh challenge id unique across ``state.challenges``.

    The index is the **highest** index this child has used, plus one -- not the
    number of its challenges. The two differ as soon as a challenge is pruned
    (the history keeps a window, ``prune_history``), and with the count the id
    would be handed out twice: a duplicated ``challenge_id`` breaks
    ``validate_state``, so the document could not be loaded any more and the
    entry would not set up.
    """
    prefix = f"ch-{child_id}-"
    highest = -1
    for challenge in state.challenges:
        if not challenge.challenge_id.startswith(prefix):
            continue
        suffix = challenge.challenge_id.rsplit("-", 1)[-1]
        if not suffix.isdigit():
            continue
        highest = max(highest, int(suffix))
    index = highest + 1
    return f"ch-{child_id}-{task.task_id}-{index}"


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
    issued = _parse_time(f"challenge {challenge.challenge_id}.issued_at", challenge.issued_at)
    return _parse_time("now", now) >= issued + timedelta(minutes=challenge.expiry_minutes)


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
    return _format_time(_parse_time("now", now) + timedelta(minutes=validated))


def completed_privileges(state: State, child_id: str) -> tuple[str, ...]:
    """Return the privileges of rules whose whole task set is solved by a child."""
    correct = {
        result.task_id
        for result in state.results
        if result.correct and result.child_id == child_id
    }
    return tuple(
        rule.privilege
        for rule in state.rules
        if all(task_id in correct for task_id in rule.task_ids)
    )


def child_locked(child: Child, now: str) -> bool:
    """Report whether a child's lockout is still active at ``now``."""
    if child.locked_until is None:
        return False
    return _parse_time("child.locked_until", child.locked_until) > _parse_time("now", now)


def challenge_phase(state: State, challenge: Challenge, now: str) -> ChallengePhase:
    """Classify a single challenge by its lifecycle phase at ``now``."""
    resolved = resolved_challenge_ids(state)
    if challenge.challenge_id not in resolved:
        if is_expired(challenge, now):
            return ChallengePhase.OFFERED
        if challenge.attempts_used == 0:
            return ChallengePhase.OFFERED
        return ChallengePhase.ANSWERED
    result = next(item for item in state.results if item.challenge_id == challenge.challenge_id)
    if result.correct:
        privileges = completed_privileges(state, result.child_id)
        unlocked_here = any(
            challenge.task.task_id in rule.task_ids and rule.privilege in privileges
            for rule in state.rules
        )
        if unlocked_here:
            return ChallengePhase.UNLOCKED
        return ChallengePhase.GRADED
    for child in state.children:
        if child.child_id == result.child_id and child_locked(child, now):
            return ChallengePhase.LOCKED_OUT
    return ChallengePhase.GRADED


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


def prune_history(state: State, now: str) -> State:
    """Drop results older than ``HISTORY_MAX_DAYS`` and their challenges."""
    cutoff = _parse_time("now", now) - timedelta(days=HISTORY_MAX_DAYS)
    kept_results: list[TaskResult] = []
    dropped_challenge_ids: set[str] = set()
    for result in state.results:
        if _parse_time(f"result {result.challenge_id}.resolved_at", result.resolved_at) < cutoff:
            dropped_challenge_ids.add(result.challenge_id)
        else:
            kept_results.append(result)
    if not dropped_challenge_ids:
        return state
    kept_challenges = tuple(
        challenge
        for challenge in state.challenges
        if challenge.challenge_id not in dropped_challenge_ids
    )
    return State(
        version=state.version,
        children=state.children,
        tasks=state.tasks,
        rules=state.rules,
        challenges=kept_challenges,
        results=tuple(kept_results),
    )

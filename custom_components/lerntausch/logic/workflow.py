"""
The LernTausch challenge lifecycle state machine.

``Workflow`` runs on top of the AP02 ``State`` root: children move through
``idle -> offered -> answered -> graded -> unlocked`` (privileges gained) or
``wrong-attempt -> locked out -> idle`` (lockout penalty). Expired-but-open
challenges are auto-missed on every transition (expiry window honoured); the
selector supplies the next task and the checkers grade the
answer; the recorded result history is pruned to the entry's own
``history_max_days`` window. Every transition is a pure function over the
``State``: the input document is never mutated, a new document is returned and
its JSON roundtrip stays lossless.

A late answer raises :class:`ChallengeExpiredError`, which carries the resolved
state (AP34). A graded answer moves the child's streak, the lockout grows with
each strike, and an expiry miss moves neither (AP38). Since v0.17.0 the
exercises (:mod:`.exercise_flow`) choose the task and count the first tries.

Randomness is only used to pick which task to offer; it follows the AP04/AP05
convention (standard library PRNG) and never protects anything.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .approval import Approval
from .approvals import approve_result, deny_result
from .checkers import check
from .exercise_flow import (
    exercise_approval,
    exercise_budgets,
    exercise_offer,
    exercise_record,
    exercise_settle,
)
from .history import prune_history
from .models import Challenge, Child, State, Task, TaskResult
from .progress import apply_lockout, fold_answer, lockout_minutes_for
from .selector import Assignment, generate_allocation
from .workflow_phases import (
    ChallengePhase,
    advance_expiry,
    apply_unlocks,
    budgets_for,
    build_challenge,
    challenge_phase,
    child_locked,
    child_phase,
    deadline_of,
    is_expiry_miss,
    lockout_until,
    resolved_challenge_ids,
    stable_answer,
)

if TYPE_CHECKING:
    from random import Random

__all__ = ["ChallengeExpiredError", "ChallengePhase", "Workflow"]


class ChallengeExpiredError(ValueError):
    """
    The answer arrived after the challenge's window closed.

    The error carries the **resolved state**: the auto-miss that the expiry
    recorded is in it, so the caller can persist the miss and report the
    expiry to the child instead of losing the result. The message names the
    expiry -- the old "already resolved" said nothing about the deadline.
    """

    def __init__(self, message: str, *, state: State, challenge_id: str) -> None:
        super().__init__(message)
        self.state = state
        self.challenge_id = challenge_id


class Workflow:
    """
    Pure, per-child challenge lifecycle driven by the AP05 selector and AP03 checkers.

    Every transition takes the current ``State`` plus a ``now`` timestamp (ISO-8601)
    and returns a new ``State``: nothing is mutated in place and the resulting
    document stays losslessly JSON-encodable.
    """

    def start_challenge(
        self,
        state: State,
        child_id: str,
        now: str,
        *,
        rng: Random | None = None,
        seed: int | None = None,
        budgets: tuple[int, int, int] | None = None,
        history_days: int | None = None,
        task: Task | None = None,
    ) -> State:
        """
        Offer ``child_id`` a fresh challenge (idle -> offered).

        Rejects a child who is locked out or already has an open challenge;
        the selector (``generate_allocation``) picks the task. ``budgets`` are the
        entry's own knobs -- the fallback for a task no rule names;
        ``history_days`` is the window the result history is pruned to.

        **AP61**: ``task`` names the task to offer instead of letting the
        selector pick one -- the *reward request* offers the task of a
        privilege, and that choice must not be a random one. Everything else
        stays the same: the same checks, the same budgets, the same window and
        the same challenge id.
        """
        advanced = advance_expiry(state, now)
        _require_open_child(advanced, child_id, now)
        if task is None and advanced.exercises:
            advanced, task = exercise_offer(advanced, child_id, now, rng, seed)
        assignment = _pick_assignment(advanced, child_id, now, rng=rng, seed=seed, task=task)
        budgets = exercise_budgets(advanced, child_id, assignment.task, budgets)
        challenge = build_challenge(advanced, child_id, assignment.task, now, budgets)
        tasks = list(advanced.tasks)
        if not any(existing.task_id == assignment.task.task_id for existing in tasks):
            tasks.append(assignment.task)
        offered = replace(
            advanced,
            tasks=tuple(tasks),
            challenges=(*advanced.challenges, challenge),
        )
        offered = exercise_record(offered, challenge.challenge_id, child_id, challenge.task)
        return prune_history(offered, now, history_days)

    def submit_answer(
        self,
        state: State,
        challenge_id: str,
        answer: object,
        now: str,
        *,
        budgets: tuple[int, int, int] | None = None,
        history_days: int | None = None,
    ) -> State:
        """
        Grade one attempt against an open challenge (offered/answered -> graded).

        On correct: records a graded result and unlocks privileges of rules
        whose whole task set is now solved by that child. On wrong: burns an
        attempt; once the attempt budget is exhausted, records a miss and
        applies the ``lockout_minutes`` penalty from the matching rule (0
        disables the penalty). ``budgets`` are the entry's own knobs -- the
        fallback for a task no rule names; ``history_days`` is the
        window the result history is pruned to.

        An answer that arrives **after** the window closed raises
        :class:`ChallengeExpiredError`: the challenge is auto-missed, and the
        error carries that resolved state so the miss is not lost. A
        challenge that an earlier call already auto-missed reports the expiry
        too -- not the misleading "already resolved".
        """
        advanced = advance_expiry(state, now)
        challenge = _find_challenge(advanced, challenge_id)
        if challenge is None:
            msg = f"submit_answer: unknown challenge_id {challenge_id!r}"
            raise ValueError(msg)
        recorded = _recorded_result(state, challenge.challenge_id)
        if recorded is not None:
            if is_expiry_miss(challenge, recorded):
                raise _expired_error(challenge, advanced, now, history_days)
            msg = f"submit_answer: challenge {challenge_id!r} already resolved"
            raise ValueError(msg)
        if challenge.challenge_id in resolved_challenge_ids(advanced):
            raise _expired_error(challenge, advanced, now, history_days)
        graded = check(challenge.task.kind, challenge.task.payload, answer)
        used = challenge.attempts_used + 1
        updated_challenge = replace(challenge, attempts_used=used)
        challenges = tuple(
            updated_challenge if existing is challenge else existing
            for existing in advanced.challenges
        )
        if graded.correct:
            # A rule that asks for a parent's confirmation
            # records the answer as ``pending`` and unlocks nothing yet -- the
            # privilege follows the approval (``approve_result``), not the
            # answer. A rule without the switch records ``auto`` and unlocks
            # right away, exactly as before AP59.
            needs_approval = exercise_approval(advanced, challenge.child_id, challenge.task)
            if needs_approval is None:
                needs_approval = _task_needs_approval(advanced, challenge.task)
            result = TaskResult(
                challenge_id=challenge.challenge_id,
                child_id=challenge.child_id,
                task_id=challenge.task.task_id,
                correct=True,
                attempts=used,
                given_answer=stable_answer(graded.normalized),
                resolved_at=now,
                approval=Approval.PENDING if needs_approval else Approval.AUTO,
            )
            folded = fold_answer(advanced, challenge.child_id, challenge.task, True)
            with_result = replace(
                folded,
                challenges=challenges,
                results=folded.results + (result,),
            )
            if not needs_approval:
                with_result = apply_unlocks(with_result, challenge.child_id)
            return prune_history(exercise_settle(with_result, now), now, history_days)
        if used >= challenge.max_attempts:
            own = exercise_budgets(advanced, challenge.child_id, challenge.task, budgets)
            _budget, _window, lockout_minutes = budgets_for(advanced, challenge.task, own)
            result = TaskResult(
                challenge_id=challenge.challenge_id,
                child_id=challenge.child_id,
                task_id=challenge.task.task_id,
                correct=False,
                attempts=used,
                given_answer=None,
                resolved_at=now,
            )
            folded = fold_answer(advanced, challenge.child_id, challenge.task, False)
            with_result = replace(
                folded,
                challenges=challenges,
                results=folded.results + (result,),
            )
            penalty = lockout_until(
                now,
                lockout_minutes_for(lockout_minutes, _strikes_of(advanced, challenge.child_id)),
            )
            locked = apply_lockout(with_result, challenge.child_id, penalty)
            return prune_history(exercise_settle(locked, now), now, history_days)
        open_state = replace(advanced, challenges=challenges)
        return prune_history(open_state, now, history_days)

    def approve(
        self,
        state: State,
        challenge_id: str,
        now: str,
        *,
        history_days: int | None = None,
    ) -> State:
        """
        Grant the correct answer of ``challenge_id``.

        The answer must still be waiting -- :mod:`approvals` owns the check and
        the unlock; ``now`` and ``history_days`` are the caller's clock and
        window, so the same pruning rule applies as to every other transition.
        """
        settled = exercise_settle(approve_result(state, challenge_id), now)
        return prune_history(settled, now, history_days)

    def deny(
        self,
        state: State,
        challenge_id: str,
        now: str,
        *,
        history_days: int | None = None,
    ) -> State:
        """Refuse the waiting answer of ``challenge_id``."""
        settled = exercise_settle(deny_result(state, challenge_id), now)
        return prune_history(settled, now, history_days)

    def phase_of_challenge(self, state: State, challenge: Challenge, now: str) -> ChallengePhase:
        """Return the lifecycle phase of a single challenge at ``now``."""
        return challenge_phase(state, challenge, now)

    def phase_of_child(self, state: State, child_id: str, now: str) -> ChallengePhase:
        """Return the whole-child lifecycle phase (idle/offered/.../locked out)."""
        return child_phase(state, child_id, now)


def _require_open_child(state: State, child_id: str, now: str) -> None:
    """Reject ``start_challenge`` when the child is locked or already has an open one."""
    child = _find_child(state, child_id)
    if child is None:
        msg = f"start_challenge: unknown child_id {child_id!r}"
        raise ValueError(msg)
    if child_locked(child, now):
        msg = f"start_challenge: child {child_id!r} is still locked out at {now}"
        raise ValueError(msg)
    resolved = resolved_challenge_ids(state)
    open_here = any(
        challenge.child_id == child_id and challenge.challenge_id not in resolved
        for challenge in state.challenges
    )
    if open_here:
        msg = f"start_challenge: child {child_id!r} already has an open challenge"
        raise ValueError(msg)
    # While a parent has not decided about the last answer, the child
    # gets no new task -- otherwise the same rule could be farmed for a second
    # pending privilege before the first one is answered.
    if any(
        result.child_id == child_id
        and result.correct
        and result.approval is Approval.PENDING
        for result in state.results
    ):
        msg = f"start_challenge: child {child_id!r} is waiting for an approval"
        raise ValueError(msg)


def _find_child(state: State, child_id: str) -> Child | None:
    """Return the child with ``child_id`` or ``None`` if unknown."""
    for child in state.children:
        if child.child_id == child_id:
            return child
    return None


def _find_challenge(state: State, challenge_id: str) -> Challenge | None:
    """Return the challenge with ``challenge_id`` or ``None`` if unknown."""
    for challenge in state.challenges:
        if challenge.challenge_id == challenge_id:
            return challenge
    return None


def _recorded_result(state: State, challenge_id: str) -> TaskResult | None:
    """Return the result recorded for ``challenge_id`` or ``None`` if there is none."""
    for result in state.results:
        if result.challenge_id == challenge_id:
            return result
    return None


def _expired_error(
    challenge: Challenge,
    state: State,
    now: str,
    history_days: int | None,
) -> ChallengeExpiredError:
    """
    Build the error of an answer that arrived after the window closed.

    The error carries the **resolved state**: the auto-miss of the expiry is
    in it, so the caller can persist the miss instead of losing it.
    """
    deadline = deadline_of(challenge)
    msg = (
        f"submit_answer: challenge {challenge.challenge_id!r} expired at {deadline} "
        "-- the answer arrived after the window closed"
    )
    return ChallengeExpiredError(
        msg,
        state=prune_history(state, now, history_days),
        challenge_id=challenge.challenge_id,
    )


def _pick_assignment(
    state: State,
    child_id: str,
    now: str,
    rng: Random | None,
    seed: int | None,
    task: Task | None = None,
) -> Assignment:
    """
    Ask the selector for the child's next task; raise if none is available.

    A named ``task`` is the reward request's own choice -- the task
    of the privilege the request named -- and it is used as it is: the selector
    would have picked a random one, which is exactly what a request must not
    do.
    """
    if task is not None:
        return Assignment(child_id=child_id, task=task)
    assignments = generate_allocation(state, rng, seed=seed, now=now, per_child=1)
    for assignment in assignments:
        if assignment.child_id == child_id:
            return assignment
    msg = f"start_challenge: child {child_id!r} got no task (locked out or no candidates)"
    raise ValueError(msg)


def _task_needs_approval(state: State, task: Task) -> bool:
    """
    Return whether the rule of ``task`` asks for a parent's confirmation.

    A task inherits the configuration of the **first** rule that names it, the
    same rule :func:`workflow_phases.rule_config_for` reads its budgets from --
    so budgets and the approval switch can never come from different rules. A
    task **no** rule names unlocks no privilege at all, so there is nothing to
    confirm: it needs no approval (and asking for one would block a child on a
    reward that cannot exist).
    """
    for rule in state.rules:
        if task.task_id in rule.task_ids:
            return rule.require_approval
    return False


def _strikes_of(state: State, child_id: str) -> int:
    """Return how many lockouts the child has collected so far."""
    for child in state.children:
        if child.child_id == child_id:
            return child.lockout_count
    return 0

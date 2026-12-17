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
from .models import Challenge, State, Task, TaskResult
from .progress import apply_lockout, fold_answer, lockout_minutes_for
from .scoring import score_answer, score_approval
from .workflow_helpers import (
    ChallengeExpiredError,
    expired_error,
    find_challenge,
    pick_assignment,
    recorded_result,
    require_open_child,
    strikes_of,
    task_needs_approval,
)
from .workflow_phases import (
    ChallengePhase,
    advance_expiry,
    apply_unlocks,
    budgets_for,
    build_challenge,
    challenge_phase,
    child_phase,
    is_expiry_miss,
    lockout_until,
    resolved_challenge_ids,
    stable_answer,
)

if TYPE_CHECKING:
    from random import Random

    from .points import ScoringRules

__all__ = ["ChallengeExpiredError", "ChallengePhase", "Workflow"]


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
        require_open_child(advanced, child_id, now)
        if task is None and advanced.assignments:
            advanced, task = exercise_offer(advanced, child_id, now, rng, seed)
        assignment = pick_assignment(advanced, child_id, now, rng=rng, seed=seed, task=task)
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
        scoring: ScoringRules | None = None,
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

        **AP87**: the answer is scored as well -- the points, the counters and
        the day streak. A correct answer that waits for a parent is **not**
        scored here: it is scored when the parent grants it (:meth:`approve`).

        An answer that arrives **after** the window closed raises
        :class:`ChallengeExpiredError`: the challenge is auto-missed, and the
        error carries that resolved state so the miss is not lost. A
        challenge that an earlier call already auto-missed reports the expiry
        too -- not the misleading "already resolved".
        """
        advanced = advance_expiry(state, now)
        challenge = find_challenge(advanced, challenge_id)
        if challenge is None:
            msg = f"submit_answer: unknown challenge_id {challenge_id!r}"
            raise ValueError(msg)
        recorded = recorded_result(state, challenge.challenge_id)
        if recorded is not None:
            if is_expiry_miss(challenge, recorded):
                raise expired_error(challenge, advanced, now, history_days)
            msg = f"submit_answer: challenge {challenge_id!r} already resolved"
            raise ValueError(msg)
        if challenge.challenge_id in resolved_challenge_ids(advanced):
            raise expired_error(challenge, advanced, now, history_days)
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
                needs_approval = task_needs_approval(advanced, challenge.task)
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
                with_result, _score = score_answer(
                    with_result,
                    challenge.child_id,
                    correct=True,
                    attempts=used,
                    now=now,
                    rules=scoring,
                )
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
                lockout_minutes_for(lockout_minutes, strikes_of(advanced, challenge.child_id)),
            )
            locked = apply_lockout(with_result, challenge.child_id, penalty)
            # AP87: a wrong answer counts as an answered task, but it is worth
            # no points -- the points measure what was achieved.
            locked, _score = score_answer(
                locked,
                challenge.child_id,
                correct=False,
                attempts=used,
                now=now,
                rules=scoring,
            )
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
        scoring: ScoringRules | None = None,
    ) -> State:
        """
        Grant the correct answer of ``challenge_id``.

        The answer must still be waiting -- :mod:`approvals` owns the check and
        the unlock; ``now`` and ``history_days`` are the caller's clock and
        window, so the same pruning rule applies as to every other transition.

        **AP87**: the answer is scored now -- the points it was worth are the
        ones the child gets when the parent says yes (Q24).
        """
        waiting = recorded_result(state, challenge_id)
        settled = exercise_settle(approve_result(state, challenge_id), now)
        if waiting is not None:
            settled, _score = score_approval(
                settled,
                waiting.child_id,
                attempts=waiting.attempts,
                now=now,
                rules=scoring,
            )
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

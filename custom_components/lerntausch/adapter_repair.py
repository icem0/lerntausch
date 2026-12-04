"""
Invariant-repair helpers for the LernTausch adapter (AP09).

Normalisers and reference-pruners backing ``choreops_adapter.repair_state``.
They mirror the ChoreOps ``integrity/boot_repairs.py`` contract: each fix is
named by an invariant, is idempotent and is safe to re-run on every load. They
only target failure modes the model validators already check (``validate_state``)
-- no new invariants are invented -- and live in the integration (HA-file) zone,
so they are not part of the ``mypy --strict`` logic layer.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .adapter_mapping import _bad_int_below, _clamp, _dedupe, _iso_or_none
from .const import DEFAULT_CHALLENGE_EXPIRY_MIN, DEFAULT_MAX_ATTEMPTS
from .logic import (
    MAX_GRADE,
    MIN_GRADE,
    Challenge,
    Child,
    Rule,
    Task,
    TaskResult,
    validate_challenge,
    validate_child,
    validate_rule,
    validate_task,
    validate_task_result,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any


__all__ = [
    "normalize_children",
    "normalize_tasks",
    "normalize_rules",
    "normalize_challenges",
    "normalize_results",
    "prune_rules",
    "prune_challenges",
    "prune_results",
]


def _violates(validator: Callable[..., object], model: Any) -> bool:
    """Return ``True`` when the given model validator rejects ``model``."""
    try:
        validator(model)
    except ValueError:
        return True
    return False


def _repair_child(child: Any, fixes: list[str]) -> Child | None:
    """Normalise one child's grade, lockout and privileges; drop it if still bad."""
    fixed: Child = child
    if _bad_int_below(fixed.grade, MIN_GRADE) or fixed.grade > MAX_GRADE:
        fixed = replace(fixed, grade=_clamp(fixed.grade, MIN_GRADE, MAX_GRADE))
        fixes.append("child_grade_out_of_range")
    if fixed.locked_until is not None and _iso_or_none(fixed.locked_until) is None:
        fixed = replace(fixed, locked_until=None)
        fixes.append("child_locked_until_not_iso")
    if isinstance(fixed.privileges, tuple):
        priv = _dedupe(fixed.privileges)
        if priv != fixed.privileges:
            fixed = replace(fixed, privileges=priv)
            fixes.append("child_privileges_duplicate")
    if _violates(validate_child, fixed):
        fixes.append("child_missing_required_text")
        return None
    return fixed


def normalize_children(children: tuple[Any, ...], fixes: list[str]) -> tuple[Child, ...]:
    """Repair and de-duplicate children, keeping the first record per child id."""
    out: list[Child] = []
    seen: set[str] = set()
    for child in children:
        if child.child_id in seen:
            fixes.append("duplicate_child_id")
            continue
        fixed = _repair_child(child, fixes)
        if fixed is None:
            continue
        seen.add(child.child_id)
        out.append(fixed)
    return tuple(out)


def normalize_tasks(tasks: tuple[Any, ...], fixes: list[str]) -> tuple[Task, ...]:
    """Drop invalid and duplicate tasks, keeping the first record per task id."""
    out: list[Task] = []
    seen: set[str] = set()
    for task in tasks:
        if task.task_id in seen:
            fixes.append("duplicate_task_id")
            continue
        if _violates(validate_task, task):
            fixes.append("task_invalid_payload")
            continue
        seen.add(task.task_id)
        out.append(task)
    return tuple(out)


def _repair_rule(rule: Any, fixes: list[str]) -> Rule | None:
    """Clamp a rule's numeric windows and unique task ids; drop it if still bad."""
    fixed: Rule = rule
    if _bad_int_below(fixed.max_attempts, 1):
        fixed = replace(fixed, max_attempts=DEFAULT_MAX_ATTEMPTS)
        fixes.append("rule_max_attempts_below_minimum")
    if _bad_int_below(fixed.expiry_minutes, 1):
        fixed = replace(fixed, expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN)
        fixes.append("rule_expiry_minutes_below_minimum")
    if _bad_int_below(fixed.lockout_minutes, 0):
        fixed = replace(fixed, lockout_minutes=0)
        fixes.append("rule_lockout_minutes_below_minimum")
    if isinstance(fixed.task_ids, tuple):
        deduped = _dedupe(fixed.task_ids)
        if deduped != fixed.task_ids:
            fixed = replace(fixed, task_ids=deduped)
            fixes.append("rule_task_ids_duplicate")
    if _violates(validate_rule, fixed):
        fixes.append("rule_invalid")
        return None
    return fixed


def normalize_rules(rules: tuple[Any, ...], fixes: list[str]) -> tuple[Rule, ...]:
    """Repair every rule and drop duplicates by rule id."""
    out: list[Rule] = []
    seen: set[str] = set()
    for rule in rules:
        if rule.rule_id in seen:
            fixes.append("duplicate_rule_id")
            continue
        fixed = _repair_rule(rule, fixes)
        if fixed is None:
            continue
        seen.add(rule.rule_id)
        out.append(fixed)
    return tuple(out)


def _repair_challenge(challenge: Any, fixes: list[str]) -> Challenge | None:
    """Clamp a challenge's windows; drop it when its issued_at or task is bad."""
    fixed: Challenge = challenge
    if _bad_int_below(fixed.max_attempts, 1):
        fixed = replace(fixed, max_attempts=DEFAULT_MAX_ATTEMPTS)
        fixes.append("challenge_max_attempts_below_minimum")
    if _bad_int_below(fixed.expiry_minutes, 1):
        fixed = replace(fixed, expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN)
        fixes.append("challenge_expiry_minutes_below_minimum")
    used = _clamp(fixed.attempts_used, 0, fixed.max_attempts)
    if used != fixed.attempts_used:
        fixed = replace(fixed, attempts_used=used)
        fixes.append("challenge_attempts_used_out_of_range")
    if _iso_or_none(fixed.issued_at) is None:
        fixes.append("challenge_issued_at_not_iso")
        return None
    if _violates(validate_challenge, fixed):
        fixes.append("challenge_invalid")
        return None
    return fixed


def normalize_challenges(
    challenges: tuple[Any, ...],
    fixes: list[str],
) -> tuple[Challenge, ...]:
    """Repair every challenge and drop duplicates by challenge id."""
    out: list[Challenge] = []
    seen: set[str] = set()
    for challenge in challenges:
        if challenge.challenge_id in seen:
            fixes.append("duplicate_challenge_id")
            continue
        fixed = _repair_challenge(challenge, fixes)
        if fixed is None:
            continue
        seen.add(challenge.challenge_id)
        out.append(fixed)
    return tuple(out)


def _repair_result(result: Any, fixes: list[str]) -> TaskResult | None:
    """Clamp a result's attempts; drop it when timestamps or answers fail."""
    fixed: TaskResult = result
    if _bad_int_below(fixed.attempts, 1):
        fixed = replace(fixed, attempts=1)
        fixes.append("result_attempts_below_minimum")
    if _iso_or_none(fixed.resolved_at) is None:
        fixes.append("result_resolved_at_not_iso")
        return None
    if fixed.correct and fixed.given_answer is None:
        fixes.append("result_correct_without_answer")
        return None
    if _violates(validate_task_result, fixed):
        fixes.append("result_invalid")
        return None
    return fixed


def normalize_results(results: tuple[Any, ...], fixes: list[str]) -> tuple[TaskResult, ...]:
    """Repair every result and drop duplicates by referenced challenge id."""
    out: list[TaskResult] = []
    seen: set[str] = set()
    for result in results:
        if result.challenge_id in seen:
            fixes.append("duplicate_result_challenge_id")
            continue
        fixed = _repair_result(result, fixes)
        if fixed is None:
            continue
        seen.add(result.challenge_id)
        out.append(fixed)
    return tuple(out)


def prune_rules(
    rules: tuple[Rule, ...],
    task_ids: set[str],
    fixes: list[str],
) -> tuple[tuple[Rule, ...], bool]:
    """Drop rules whose only task refs are unknown; filter unknown task ids."""
    kept: list[Rule] = []
    changed = False
    for rule in rules:
        known = _dedupe(tuple(tid for tid in rule.task_ids if tid in task_ids))
        if len(known) != len(rule.task_ids):
            fixes.append("rule_unknown_task_ref")
            changed = True
            if not known:
                continue
            rule = replace(rule, task_ids=known)
        kept.append(rule)
    return tuple(kept), changed


def prune_challenges(
    challenges: tuple[Challenge, ...],
    child_ids: set[str],
    task_ids: set[str],
    fixes: list[str],
) -> tuple[tuple[Challenge, ...], bool]:
    """Drop challenges whose child or embedded task is absent from the state."""
    kept: list[Challenge] = []
    changed = False
    for challenge in challenges:
        if challenge.child_id not in child_ids or challenge.task.task_id not in task_ids:
            fixes.append("challenge_unknown_ref")
            changed = True
            continue
        kept.append(challenge)
    return tuple(kept), changed


def prune_results(
    results: tuple[TaskResult, ...],
    child_ids: set[str],
    task_ids: set[str],
    challenge_ids: set[str],
    fixes: list[str],
) -> tuple[tuple[TaskResult, ...], bool]:
    """Drop results that reference a missing child, task or challenge."""
    kept: list[TaskResult] = []
    changed = False
    for result in results:
        dangling = (
            result.challenge_id not in challenge_ids
            or result.child_id not in child_ids
            or result.task_id not in task_ids
        )
        if dangling:
            fixes.append("result_unknown_challenge_ref")
            changed = True
            continue
        kept.append(result)
    return tuple(kept), changed

"""
The joint repair of the stored tasks, rules and runtime data (**AP16**, moved AP59).

**Q3** of ``docs/WORKINGPLAN.md`` §6: a config subentry is the source of truth,
runtime data is not. :func:`reconcile_tasks_and_rules` replaces the state's tasks
and rules with the configured ones and repairs the runtime that referenced them,
each step as a named note in the invariant summary AP15 introduced.

The module lives on its own because :mod:`custom_components.lerntausch.logic.rules`
ran past the repository's 400-line budget when **AP59** added the
``require_approval`` switch to every rule; ``rules.py`` re-exports
:func:`reconcile_tasks_and_rules`, so the public API is unchanged.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .models_validation import validate_state

if TYPE_CHECKING:
    from .models import Challenge, Rule, State, Task, TaskResult

__all__ = ["reconcile_tasks_and_rules"]


def _state_references(state: State) -> set[str]:
    """Return every task id the open challenges and recorded results reference."""
    referenced = {challenge.task.task_id for challenge in state.challenges}
    return referenced | {result.task_id for result in state.results}


def _surviving_tasks(
    state: State,
    configured: tuple[Task, ...],
) -> tuple[tuple[Task, ...], list[str]]:
    """
    Return the tasks the state keeps and the ids of the ones it drops.

    Rule 5 of ``docs/WORKINGPLAN.md`` §5: the subentries are the source of truth,
    so a stored task nobody configures is dropped -- except while an open
    challenge or a recorded result still references it, which is how the tasks
    AP04/AP05 generate at runtime survive.
    """
    configured_ids = {task.task_id for task in configured}
    referenced = _state_references(state)
    unconfigured = [stored for stored in state.tasks if stored.task_id not in configured_ids]
    kept = list(configured)
    kept += [stored for stored in unconfigured if stored.task_id in referenced]
    dropped = [stored.task_id for stored in unconfigured if stored.task_id not in referenced]
    return tuple(kept), dropped


def _pruned_runtime(
    state: State,
    known: set[str],
) -> tuple[tuple[Challenge, ...], tuple[TaskResult, ...]]:
    """
    Return the open challenges and recorded results whose task is still known.

    Dropping a task without its open challenge would break :func:`validate_state`,
    which rejects a challenge referencing an unknown ``task_id`` -- and a result
    whose challenge vanished has to go with it.
    """
    challenges = tuple(
        challenge for challenge in state.challenges if challenge.task.task_id in known
    )
    present = {challenge.challenge_id for challenge in challenges}
    results = tuple(
        result
        for result in state.results
        if result.task_id in known and result.challenge_id in present
    )
    return challenges, results


def _repaired_rules(
    configured: tuple[Rule, ...],
    known: set[str],
) -> tuple[tuple[Rule, ...], list[str]]:
    """
    Return the rules still naming a known task, plus one note per repaired rule.

    A ``Rule`` only makes sense against the tasks it names: one naming a dropped
    task is repaired to the tasks it still knows, and one left without any is
    dropped outright, since AP02's :func:`validate_rule` requires at least one.
    """
    repaired: list[Rule] = []
    notes: list[str] = []
    for rule in configured:
        keep = tuple(task_id for task_id in rule.task_ids if task_id in known)
        if keep == rule.task_ids:
            repaired.append(rule)
            continue
        unknown = sorted(set(rule.task_ids) - known)
        if keep:
            repaired.append(replace(rule, task_ids=keep))
        note = "rule_task_ids_without_task" if keep else "dropped_rule_without_known_tasks"
        notes.append(f"{note}: {rule.rule_id}: {unknown}" if keep else f"{note}: {rule.rule_id}")
    return tuple(repaired), notes


def reconcile_tasks_and_rules(
    state: State,
    tasks: tuple[Task, ...] | None,
    rules: tuple[Rule, ...] | None,
) -> tuple[State, tuple[str, ...]]:
    """
    Replace the state's tasks and rules with the configured ones, repairing runtime.

    Rule 5 of ``docs/WORKINGPLAN.md`` §5: a ``State`` task or rule without a
    matching subentry is dropped, not kept alive -- ``None`` for one half means
    the entry names no such subentries at all, so that half stays runtime data
    (the AP07 shape AP15 kept for children). The repair is joint because a
    ``Rule`` only makes sense against the tasks it names, and every step is a
    named note in the invariant-summary shape AP15 introduced:

    * ``state_tasks_without_subentry`` -- a stored task nobody configures, kept
      **only** while an open challenge or a recorded result still references it;
    * ``pruned_runtime_of_dropped_tasks`` -- the challenges and results whose task
      is no longer known, which is what keeps :func:`validate_state` passing;
    * ``state_rules_without_subentry`` -- runtime rules the subentries no longer name;
    * ``rule_task_ids_without_task`` / ``dropped_rule_without_known_tasks`` -- a
      rule repaired to the tasks it still knows, or dropped when none are left.
    """
    configured_tasks = tasks if tasks is not None else state.tasks
    configured_rules = rules if rules is not None else state.rules
    kept_tasks, dropped = _surviving_tasks(state, configured_tasks)
    issues: list[str] = []
    if dropped:
        issues.append(f"state_tasks_without_subentry: {sorted(dropped)}")
    known = {task.task_id for task in kept_tasks}
    challenges, results = _pruned_runtime(state, known)
    if len(challenges) != len(state.challenges) or len(results) != len(state.results):
        issues.append(
            "pruned_runtime_of_dropped_tasks: "
            f"{len(state.challenges) - len(challenges)} challenges, "
            f"{len(state.results) - len(results)} results"
        )
    if rules is not None:
        named = {rule.rule_id for rule in configured_rules}
        orphans = sorted(r.rule_id for r in state.rules if r.rule_id not in named)
        if orphans:
            issues.append(f"state_rules_without_subentry: {orphans}")
    repaired, rule_notes = _repaired_rules(configured_rules, known)
    issues.extend(rule_notes)
    reconciled = replace(
        state,
        tasks=kept_tasks,
        rules=repaired,
        challenges=challenges,
        results=results,
    )
    validate_state(reconciled)
    return reconciled, tuple(issues)

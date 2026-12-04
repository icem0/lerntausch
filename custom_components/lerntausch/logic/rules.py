"""
Shape, builders and the shared reconciliation of the rule config subentries (AP16).

**Q3** of ``docs/WORKINGPLAN.md`` §6 makes a *config subentry* the source of truth
for what a parent entry configures, while the ``State`` document keeps the runtime
data -- this module owns that shape for the **rule** half (rule 1 and rule 5 of §5)
next to :mod:`logic.tasks`, so ``config_flow.py`` and ``coordinator.py`` stay thin.

What one rule subentry configures (``docs/config_ui.md`` §3) mirrors the AP02
``Rule`` model one-for-one: the ``unique_id`` **is** the ``rule_id`` and the data
names the ``privilege`` the rule unlocks, the ``task_ids`` that have to be solved
for it and the budgets one challenge of those tasks gets --

    {"privilege": "garden", "task_ids": ["math-g3-7-3"], "max_attempts": 3,
     "expiry_minutes": 45, "lockout_minutes": 20}

The three budgets are **optional in the form** and default the way **Q4** of
``docs/WORKINGPLAN.md`` §6 settled them: the subentry value wins, then the budget
the stored rule already had, then the entry's *options* knobs
(:func:`budgets_from_options`, which maps the ``challenge_expiry_minutes`` knob of
AP14 onto the ``expiry_minutes`` field of a ``Rule``) and finally ``const.py``.
Nothing is clamped, so a rule naming 40 attempts still gets 40 next to an entry
default of 2 -- and a task no rule names keeps inheriting the entry defaults
through :func:`workflow_phases.rule_config_for`.

:func:`reconcile_tasks_and_rules` is the joint repair of both AP16 halves: a
``Rule`` only makes sense against the tasks it names, so a stored task nobody
configures is dropped, a ``Rule`` naming such a task is repaired and a rule left
without any is dropped -- each step reported in the named-invariant summary shape
AP15 introduced; :func:`reconcile_tasks_and_rules` lists the note names.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .json_helpers import _as_mapping, _require_unique
from .models import Challenge, Rule, State, Task, TaskResult
from .models_validation import validate_rule, validate_state
from .options import EXPIRY_KEY as OPTION_EXPIRY_KEY
from .options import normalise_options
from .validation import (
    validate_expiry_minutes,
    validate_lockout_minutes,
    validate_max_attempts,
    validate_text,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

RULE_SUBENTRY_TYPE = "rule"
RULE_ID_KEY = "rule_id"
PRIVILEGE_KEY = "privilege"
TASK_IDS_KEY = "task_ids"
MAX_ATTEMPTS_KEY = "max_attempts"
EXPIRY_MINUTES_KEY = "expiry_minutes"
LOCKOUT_MINUTES_KEY = "lockout_minutes"

RULE_DATA_KEYS: tuple[str, ...] = (
    PRIVILEGE_KEY,
    TASK_IDS_KEY,
    MAX_ATTEMPTS_KEY,
    EXPIRY_MINUTES_KEY,
    LOCKOUT_MINUTES_KEY,
)
RULE_REQUIRED_KEYS: tuple[str, ...] = (PRIVILEGE_KEY, TASK_IDS_KEY)

__all__ = [
    "EXPIRY_MINUTES_KEY",
    "LOCKOUT_MINUTES_KEY",
    "MAX_ATTEMPTS_KEY",
    "PRIVILEGE_KEY",
    "RULE_DATA_KEYS",
    "RULE_ID_KEY",
    "RULE_REQUIRED_KEYS",
    "RULE_SUBENTRY_TYPE",
    "TASK_IDS_KEY",
    "budgets_from_options",
    "reconcile_tasks_and_rules",
    "rule_from_subentry",
    "rule_id_for",
    "rule_to_subentry",
    "rules_from_subentries",
    "normalise_rule_data",
]


def _trimmed(value: object, label: str) -> str:
    """Return a submitted text value trimmed, rejecting a non-string or a blank one."""
    if isinstance(value, str):
        return validate_text(value.strip(), label)
    return validate_text(value, label)


def _task_ids(value: object, label: str = TASK_IDS_KEY) -> tuple[str, ...]:
    """Return the task ids one rule names, as a unique non-empty tuple keeping the order."""
    if not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list of task ids, got {type(value).__name__}"
        raise ValueError(msg)
    names = tuple(_trimmed(item, f"{label}[{index}]") for index, item in enumerate(value))
    if not names:
        msg = f"{label}: expected at least one task id"
        raise ValueError(msg)
    _require_unique(label, names)
    return names


def _budget(value: object, key: str) -> int | None:
    """Return a validated optional budget, ``None`` when the form leaves it out."""
    if value is None:
        return None
    if key == MAX_ATTEMPTS_KEY:
        return validate_max_attempts(value, key)
    if key == EXPIRY_MINUTES_KEY:
        return validate_expiry_minutes(value, key)
    return validate_lockout_minutes(value, key)


def _rule_config(value: object) -> tuple[str, tuple[str, ...], int | None, int | None, int | None]:
    """Return the validated ``(privilege, task_ids, budgets)`` of one rule subentry."""
    mapping = _as_mapping(value, "rule subentry")
    missing = [key for key in RULE_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"rule subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in RULE_DATA_KEYS)
    if unknown:
        msg = f"rule subentry: unknown keys {unknown}"
        raise ValueError(msg)
    return (
        _trimmed(mapping[PRIVILEGE_KEY], PRIVILEGE_KEY),
        _task_ids(mapping[TASK_IDS_KEY]),
        _budget(mapping.get(MAX_ATTEMPTS_KEY), MAX_ATTEMPTS_KEY),
        _budget(mapping.get(EXPIRY_MINUTES_KEY), EXPIRY_MINUTES_KEY),
        _budget(mapping.get(LOCKOUT_MINUTES_KEY), LOCKOUT_MINUTES_KEY),
    )


def normalise_rule_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one rule subentry.

    An unnamed budget stays ``None`` -- "not named by config", not "reset to a
    default" -- which is what makes a reconfigure form that only touches the
    ``privilege`` keep the rule's own window. ``task_ids`` must name at least one
    task, rejected here and again by AP02's :func:`validate_rule` once the rule is
    built, since a privilege is only unlocked by solving tasks.
    """
    privilege, task_ids, max_attempts, expiry_minutes, lockout_minutes = _rule_config(value)
    return {
        PRIVILEGE_KEY: privilege,
        TASK_IDS_KEY: task_ids,
        MAX_ATTEMPTS_KEY: max_attempts,
        EXPIRY_MINUTES_KEY: expiry_minutes,
        LOCKOUT_MINUTES_KEY: lockout_minutes,
    }


def budgets_from_options(options: object) -> dict[str, int]:
    """
    Return the budgets the entry's default knobs name, keyed by the ``Rule`` fields.

    AP14's Options knob for the expiry window is named ``challenge_expiry_minutes``
    on the entry but ``expiry_minutes`` on a ``Rule``, so this is the one place the
    two names meet. Unknown knobs are rejected by ``normalise_options``, and **Q4**
    keeps these values defaults: nothing here compares or clamps a rule's own
    budget against them.
    """
    knobs = normalise_options(options)
    return {
        MAX_ATTEMPTS_KEY: validate_max_attempts(knobs[MAX_ATTEMPTS_KEY], MAX_ATTEMPTS_KEY),
        EXPIRY_MINUTES_KEY: validate_expiry_minutes(knobs[OPTION_EXPIRY_KEY], EXPIRY_MINUTES_KEY),
        LOCKOUT_MINUTES_KEY: validate_lockout_minutes(
            knobs[LOCKOUT_MINUTES_KEY],
            LOCKOUT_MINUTES_KEY,
        ),
    }


def rule_from_subentry(
    rule_id: object,
    data: object,
    runtime: Rule | None = None,
    budgets: Mapping[str, int] | None = None,
) -> Rule:
    """
    Build a validated ``Rule`` from one subentry, filling an unnamed budget.

    ``rule_id`` is the subentry's ``unique_id``, ``runtime`` the rule the same id
    had in the stored document and ``budgets`` the entry defaults from
    :func:`budgets_from_options`. The subentry names identity (**Q3**): the
    ``privilege`` and the ``task_ids`` always come from it, while an unnamed
    budget falls back to the stored rule and then to the entry defaults (**Q4**),
    which keeps a budget changed at runtime alive across a reload.
    """
    identifier = validate_text(rule_id, "rule subentry unique_id")
    privilege, task_ids, max_attempts, expiry_minutes, lockout_minutes = _rule_config(data)
    defaults = budgets if budgets is not None else budgets_from_options(None)
    if max_attempts is None:
        max_attempts = runtime.max_attempts if runtime is not None else defaults[MAX_ATTEMPTS_KEY]
    if expiry_minutes is None:
        expiry_minutes = (
            runtime.expiry_minutes if runtime is not None else defaults[EXPIRY_MINUTES_KEY]
        )
    if lockout_minutes is None:
        lockout_minutes = (
            runtime.lockout_minutes if runtime is not None else defaults[LOCKOUT_MINUTES_KEY]
        )
    rule = Rule(
        rule_id=identifier,
        privilege=privilege,
        task_ids=task_ids,
        max_attempts=max_attempts,
        expiry_minutes=expiry_minutes,
        lockout_minutes=lockout_minutes,
    )
    validate_rule(rule)
    return rule


def rules_from_subentries(
    pairs: Iterable[tuple[object, object]],
    state: State | None = None,
    options: object = None,
) -> tuple[Rule, ...]:
    """
    Build every configured rule from ``(unique_id, data)`` pairs, in subentry order.

    ``state`` only supplies the budgets of rules that are still configured, and
    ``options`` the entry knobs that fill a budget no rule names. Duplicate rule
    ids and duplicate privileges are rejected here: AP02's ``validate_state``
    refuses a document naming one rule twice and -- for **rule 5 of §5** -- a
    privilege unlocked by two rules at once is ambiguous.
    """
    budgets = budgets_from_options(options)
    runtime = {rule.rule_id: rule for rule in (state.rules if state else ())}
    rules: list[Rule] = []
    for rule_id, data in pairs:
        identifier = validate_text(rule_id, "rule subentry unique_id")
        rules.append(rule_from_subentry(identifier, data, runtime.get(identifier), budgets))
    _require_unique("rule subentry unique_id", tuple(rule.rule_id for rule in rules))
    _require_unique("rule subentry privilege", tuple(rule.privilege for rule in rules))
    return tuple(rules)


def rule_id_for(submitted: object, privilege: object) -> str:
    """Return the ``unique_id`` a rule subentry gets: an explicit id wins, else the privilege."""
    if submitted is not None:
        return _trimmed(submitted, RULE_ID_KEY)
    return _trimmed(privilege, PRIVILEGE_KEY)


def rule_to_subentry(rule: Rule) -> dict[str, object]:
    """
    Return the config data the rule subentry of ``rule`` should carry.

    The reverse of :func:`rule_from_subentry`: every field it names -- including
    the budgets, which a ``Rule`` always has -- is stored in the subentry, so
    re-reading it yields the same rule again.
    """
    return {
        PRIVILEGE_KEY: rule.privilege,
        TASK_IDS_KEY: tuple(rule.task_ids),
        MAX_ATTEMPTS_KEY: rule.max_attempts,
        EXPIRY_MINUTES_KEY: rule.expiry_minutes,
        LOCKOUT_MINUTES_KEY: rule.lockout_minutes,
    }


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

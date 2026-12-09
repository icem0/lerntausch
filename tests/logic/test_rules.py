"""
Tests for the rule config-subentry shape and the task/rule reconciliation (AP16).

**Q3** of ``docs/WORKINGPLAN.md`` §6 is pinned for the rule half: the *config
subentry* is the source of truth, the ``unique_id`` **is** the ``rule_id`` and the
data names the privilege the rule unlocks, the task ids that have to be solved for
it and the budgets one challenge of those tasks gets. **Q4** decides those budgets
stay *defaults*: the subentry value wins, then the budget the stored rule already
had, then the entry's options knobs, then ``const.py`` -- nothing clamps, so a
rule naming 40 attempts still gets 40 next to an entry default of 2.

:func:`reconcile_tasks_and_rules` is joint because a rule only makes sense against
the tasks it names, so rule 5 of §5 (a ``State`` object without a matching subentry
is dropped or repaired, never kept alive) is checked for both halves at once:
dropped tasks, the challenges and results that referenced them, and a rule naming
a task that is gone.

The subentry is handled as the plain ``(unique_id, data)`` pair core exposes on
``ConfigSubentry``, never as a core object, so these tests need no shim.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.logic import (
    EXPIRY_MINUTES_KEY,
    LOCKOUT_MINUTES_KEY,
    MAX_ATTEMPTS_KEY,
    PRIVILEGE_KEY,
    REQUIRE_APPROVAL_KEY,
    RULE_DATA_KEYS,
    RULE_ID_KEY,
    RULE_REQUIRED_KEYS,
    RULE_SUBENTRY_TYPE,
    TASK_IDS_KEY,
    Challenge,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    TaskResult,
    budgets_from_options,
    normalise_rule_data,
    reconcile_tasks_and_rules,
    rule_from_subentry,
    rule_id_for,
    rule_to_subentry,
    rules_from_subentries,
    validate_state,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


NOW = "2026-12-03T16:00:00"
LATER = "2026-12-03T17:00:00"
SOLVED = Task(task_id="math-7-3", kind=TaskKind.MATH, payload={"question": "7 - 3 = ?"})
GONE = Task(task_id="vocab-old", kind=TaskKind.VOCAB, payload={"question": "Old?", "word": "old"})
KEPT = Task(
    task_id="math-2-2",
    kind=TaskKind.MATH,
    payload={"question": "2 + 2 = ?", "expected": 4},
)
STORED_RULE = Rule(
    rule_id="garden-rule",
    privilege="garden",
    task_ids=("math-7-3",),
    max_attempts=4,
    expiry_minutes=45,
    lockout_minutes=20,
)


def _state(
    tasks: tuple[Task, ...],
    rules: tuple[Rule, ...],
    runtime: tuple[str, ...] | None = None,
) -> State:
    """Return a stored document whose ``runtime`` tasks have a challenge and a result."""
    named = tuple(task for task in tasks if runtime is None or task.task_id in runtime)
    challenges = tuple(
        Challenge(
            challenge_id=f"ch-{task.task_id}",
            child_id="ada",
            task=task,
            max_attempts=DEFAULT_MAX_ATTEMPTS,
            expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
            issued_at=NOW,
        )
        for task in named
    )
    results = tuple(
        TaskResult(
            challenge_id=f"ch-{task.task_id}",
            child_id="ada",
            task_id=task.task_id,
            correct=False,
            attempts=1,
            given_answer="no",
            resolved_at=LATER,
        )
        for task in named
    )
    return State(
        children=(Child(child_id="ada", name="Ada", grade=3),),
        tasks=tasks,
        rules=rules,
        challenges=challenges,
        results=results,
    )


def test_subentry_type_and_keys() -> None:
    """The subentry type and the config keys of one rule are pinned."""
    expect(RULE_SUBENTRY_TYPE == "rule", "the subentry type is rule")
    expect(
        RULE_DATA_KEYS
        == (
            PRIVILEGE_KEY,
            TASK_IDS_KEY,
            MAX_ATTEMPTS_KEY,
            EXPIRY_MINUTES_KEY,
            LOCKOUT_MINUTES_KEY,
            REQUIRE_APPROVAL_KEY,
        ),
        "a rule names its privilege, its tasks, its budgets and its approval switch",
    )
    expect(RULE_REQUIRED_KEYS == (PRIVILEGE_KEY, TASK_IDS_KEY), "only the budgets are optional")
    expect(RULE_ID_KEY not in RULE_DATA_KEYS, "the rule id is the subentry's unique_id")


def test_normalise_keeps_an_unnamed_budget() -> None:
    """A budget the form leaves out stays ``None``: not named, not reset."""
    data = normalise_rule_data(
        {PRIVILEGE_KEY: " garden ", TASK_IDS_KEY: ["math-7-3", "math-2-2"]}
    )
    expect(data[PRIVILEGE_KEY] == "garden", "the privilege is trimmed")
    expect(data[TASK_IDS_KEY] == ("math-7-3", "math-2-2"), "the task ids keep their order")
    expect(
        data[MAX_ATTEMPTS_KEY] is None and data[EXPIRY_MINUTES_KEY] is None,
        "an unnamed budget is not filled with a default here",
    )


def test_normalise_rejects_an_unusable_form() -> None:
    """A missing or unknown key, a bad budget or a duplicate task id is rejected."""
    malformed = (
        {TASK_IDS_KEY: ["math-7-3"]},
        {PRIVILEGE_KEY: "garden"},
        {PRIVILEGE_KEY: " ", TASK_IDS_KEY: ["math-7-3"]},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: "math-7-3"},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["a", "a"]},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"], "reward": "star"},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"], MAX_ATTEMPTS_KEY: 0},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"], EXPIRY_MINUTES_KEY: -5},
    )
    for submitted in malformed:
        with pytest.raises(ValueError):
            normalise_rule_data(submitted)


def test_rule_id_defaults_to_the_privilege() -> None:
    """One rule unlocks one privilege, so the privilege labels a usable default id."""
    expect(rule_id_for("custom", "garden") == "custom", "an explicit id wins")
    expect(rule_id_for(None, " Garden ") == "Garden", "else the privilege is the id")
    with pytest.raises(ValueError, match="privilege"):
        rule_id_for(None, " ")


def test_budgets_fall_back_step_by_step() -> None:
    """**Q4**: subentry wins, then the stored rule, then the entry knobs (**never a cap**)."""
    form = {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"], MAX_ATTEMPTS_KEY: 40}
    options = {"max_attempts": 2, "challenge_expiry_minutes": 60, "lockout_minutes": 4}
    budgets = budgets_from_options(options)
    rule = rule_from_subentry("garden-rule", form, STORED_RULE, budgets)
    expect(rule.max_attempts == 40, "the submitted budget wins over rule and options")
    expect(rule.expiry_minutes == 45, "an unnamed budget keeps the stored rule's window")
    expect(rule.privilege == "garden", "the privilege comes from config")
    expect(rule.task_ids == ("math-7-3",), "so do the task ids")

    named_by_entry = rule_from_subentry(
        "garden-rule",
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"]},
        None,
        budgets,
    )
    expect(named_by_entry.expiry_minutes == 60, "the entry knob fills a budget nobody named")
    expect(named_by_entry.lockout_minutes == 4, "and so does the lockout knob")

    nobody_named = rule_from_subentry(
        "garden-rule",
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"]},
    )
    expect(
        nobody_named.max_attempts == DEFAULT_MAX_ATTEMPTS,
        "a budget nobody names at all falls to const.py",
    )
    expect(
        nobody_named.expiry_minutes == DEFAULT_CHALLENGE_EXPIRY_MIN,
        "and so does the expiry window",
    )


def test_rules_from_subentries_rejects_ambiguity() -> None:
    """One rule id or one privilege configured twice is ambiguous and refused."""
    pairs = (
        ("garden-rule", {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"]}),
        ("bed-rule", {PRIVILEGE_KEY: "bed", TASK_IDS_KEY: ["math-2-2"]}),
    )
    rules = rules_from_subentries(pairs)
    expect(
        tuple(rule.rule_id for rule in rules) == ("garden-rule", "bed-rule"),
        "the subentry order is kept",
    )
    with pytest.raises(ValueError, match="unique_id"):
        rules_from_subentries((pairs[0], pairs[0]))
    twin = ("other-rule", {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-2-2"]})
    with pytest.raises(ValueError, match="privilege"):
        rules_from_subentries((pairs[0], twin))


def test_rule_needs_a_task() -> None:
    """AP02's ``validate_rule`` rejects a rule without any task, so the builder does."""
    with pytest.raises(ValueError, match="at least one task id"):
        rule_from_subentry("garden-rule", {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: []})


def test_rule_to_subentry_roundtrips() -> None:
    """Re-reading what one rule stores gives the same rule back."""
    data = rule_to_subentry(STORED_RULE)
    rebuilt = rule_from_subentry(STORED_RULE.rule_id, data, None, budgets_from_options(None))
    expect(rebuilt == STORED_RULE, "the roundtrip is stable")
    expect(data[TASK_IDS_KEY] == ("math-7-3",), "the task ids are stored as a list")


def test_approval_switch_roundtrips() -> None:
    """The AP59 switch is stored and read back."""
    rule = Rule(
        rule_id="garden-rule",
        privilege="garden",
        task_ids=("math-7-3",),
        max_attempts=4,
        expiry_minutes=45,
        lockout_minutes=20,
        require_approval=True,
    )
    data = rule_to_subentry(rule)
    expect(data[REQUIRE_APPROVAL_KEY] is True, "the switch is stored")
    rebuilt = rule_from_subentry(rule.rule_id, data, None, budgets_from_options(None))
    expect(rebuilt == rule, "the roundtrip keeps the switch")


def test_approval_switch_falls_back_to_the_stored_rule() -> None:
    """A rule that names no switch keeps the one it had; a new rule defaults off."""
    stored = Rule(
        rule_id="garden-rule",
        privilege="garden",
        task_ids=("math-7-3",),
        max_attempts=4,
        expiry_minutes=45,
        lockout_minutes=20,
        require_approval=True,
    )
    form = {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"]}
    kept = rule_from_subentry("garden-rule", form, stored, budgets_from_options(None))
    expect(kept.require_approval is True, "an unnamed switch keeps the stored answer")
    fresh = rule_from_subentry("garden-rule", form, None, budgets_from_options(None))
    expect(fresh.require_approval is False, "a new rule without a switch never asks")


def test_approval_switch_rejects_a_non_boolean() -> None:
    """A switch that is not a boolean is a precise error."""
    with pytest.raises(ValueError, match="require_approval: expected a boolean"):
        rule_from_subentry(
            "garden-rule",
            {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["math-7-3"], REQUIRE_APPROVAL_KEY: "yes"},
            None,
            budgets_from_options(None),
        )


def test_reconcile_drops_an_unreferenced_task() -> None:
    """Rule 5 of §5: a stored task nobody configures and nothing references goes."""
    stored = _state((SOLVED, GONE), (), runtime=(SOLVED.task_id,))
    reconciled, issues = reconcile_tasks_and_rules(stored, (KEPT,), ())
    expect(
        tuple(task.task_id for task in reconciled.tasks) == ("math-2-2", "math-7-3"),
        "the configured task and the still-referenced one are kept",
    )
    expect(
        any(issue.startswith("state_tasks_without_subentry") for issue in issues),
        "the dropped task is reported by name",
    )
    validate_state(reconciled)


def test_reconcile_keeps_a_referenced_task_and_its_runtime() -> None:
    """A task nobody configures but a challenge references survives, with its runtime."""
    stored = _state((SOLVED, GONE), ())
    reconciled, issues = reconcile_tasks_and_rules(stored, (SOLVED,), ())
    expect(
        tuple(task.task_id for task in reconciled.tasks) == ("math-7-3", "vocab-old"),
        "the referenced task stays",
    )
    expect(
        tuple(challenge.challenge_id for challenge in reconciled.challenges)
        == (f"ch-{SOLVED.task_id}", f"ch-{GONE.task_id}"),
        "and so does the runtime of both tasks",
    )
    expect(issues == (), "nothing had to be dropped or repaired")
    validate_state(reconciled)


def test_reconcile_repairs_a_rule_naming_an_unknown_task() -> None:
    """A rule naming a task the subentries dropped is repaired; without any it goes."""
    both = Rule(
        rule_id="both-rule",
        privilege="garden",
        task_ids=(SOLVED.task_id, GONE.task_id),
        max_attempts=3,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    stored = _state((SOLVED, GONE), (both,), runtime=(SOLVED.task_id,))
    reconciled, issues = reconcile_tasks_and_rules(stored, (SOLVED,), (both,))
    expect(
        len(reconciled.rules) == 1 and reconciled.rules[0].task_ids == (SOLVED.task_id,),
        "the rule keeps the tasks that are still known",
    )
    expect(
        any(issue.startswith("rule_task_ids_without_task") for issue in issues),
        "the repair is reported",
    )

    only_gone = Rule(
        rule_id="gone-rule",
        privilege="bed",
        task_ids=(GONE.task_id,),
        max_attempts=3,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    orphaned = _state((SOLVED, GONE), (only_gone,), runtime=(SOLVED.task_id,))
    reconciled, issues = reconcile_tasks_and_rules(orphaned, (SOLVED,), (only_gone,))
    expect(reconciled.rules == (), "a rule left without any known task is dropped")
    expect(
        any(issue.startswith("dropped_rule_without_known_tasks") for issue in issues),
        "the dropped rule is reported",
    )


def test_reconcile_keeps_a_half_without_subentries() -> None:
    """``None`` means the entry names no subentries of that type: the half stays as is."""
    stored = _state((SOLVED,), (STORED_RULE,))
    reconciled, issues = reconcile_tasks_and_rules(stored, None, None)
    expect(reconciled == stored, "nothing was dropped or repaired")
    expect(issues == (), "no note at all")

    without_rules = reconcile_tasks_and_rules(stored, (SOLVED,), None)
    expect(without_rules[0].rules == (STORED_RULE,), "runtime rules survive a task-only edit")
    expect(without_rules[1] == (), "and nothing had to be reported")


def test_reconcile_reports_an_orphan_rule() -> None:
    """A runtime rule the subentries no longer name is dropped and reported."""
    stored = _state((SOLVED,), (STORED_RULE,))
    configured = Rule(
        rule_id="other-rule",
        privilege="bed",
        task_ids=(SOLVED.task_id,),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    reconciled, issues = reconcile_tasks_and_rules(stored, (SOLVED,), (configured,))
    expect(
        tuple(rule.rule_id for rule in reconciled.rules) == ("other-rule",),
        "the configured rule replaces the runtime one",
    )
    expect(
        any(issue.startswith("state_rules_without_subentry") for issue in issues),
        "the orphan rule is reported",
    )

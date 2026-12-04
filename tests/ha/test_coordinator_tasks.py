"""
Tests for the task and rule halves of the LernTausch coordinator (AP16).

Split out of ``test_coordinator.py`` for the 400-line file convention: this file
owns the AP16 derivation, i.e. that ``State.tasks``/``State.rules`` come from the
entry's ``task``/``rule`` config subentries (**Q3** and rule 5 of
``docs/WORKINGPLAN.md`` §6) and that a stored task or rule nobody configures is
dropped -- with the open challenges and results that referenced it -- and reported
in ``coordinator.repair_issues`` as a named note. The budgets a rule subentry
leaves unnamed are resolved the way **Q4** settled them: subentry -> stored rule
-> ``entry.options`` knobs -> ``const.py``, never a cap.

The subentries are added through the fake ``hass.config_entries`` manager from
``conftest.py``, which is what core's subentry flow manager does with the result of
``async_create_entry`` -- the flows themselves are pinned in
``tests/ha/test_subentry_flows.py``.
"""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch.const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
)
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    Challenge,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
)
from custom_components.lerntausch.storage import async_load_state, async_save_state

MATH_DATA = {"kind": "math", "payload": {"question": "7 - 3 = ?", "target": 4}}
ORPHAN = Task(task_id="t-old", kind=TaskKind.VOCAB, payload={"question": "Old?", "word": "old"})
STORED = State(
    children=(Child(child_id="ada", name="Ada", grade=3),),
    tasks=(Task(task_id="t-runtime", kind=TaskKind.MATH, payload={"question": "1 + 1 = ?"}),),
    rules=(
        Rule(
            rule_id="r-runtime",
            privilege="attic",
            task_ids=("t-runtime",),
            max_attempts=DEFAULT_MAX_ATTEMPTS,
            expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
            lockout_minutes=DEFAULT_LOCKOUT_MIN,
        ),
    ),
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def enroll_task(hass: HomeAssistant, entry: ConfigEntry, task_id: str) -> ConfigSubentry:
    """Add one ``task`` subentry to an entry the way core's manager does."""
    subentry = ConfigSubentry(
        data=dict(MATH_DATA),
        subentry_type="task",
        title="7 - 3 = ?",
        unique_id=task_id,
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return subentry


def enroll_rule(
    hass: HomeAssistant,
    entry: ConfigEntry,
    rule_id: str,
    privilege: str,
    task_ids: list[str],
    budgets: dict[str, object],
) -> ConfigSubentry:
    """Add one ``rule`` subentry, its budgets possibly left unnamed."""
    subentry = ConfigSubentry(
        data={"privilege": privilege, "task_ids": task_ids, **budgets},
        subentry_type="rule",
        title=privilege,
        unique_id=rule_id,
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return subentry


def test_tasks_and_rules_come_from_subentries() -> None:
    """Task and rule subentries replace the stored halves; orphans are dropped (Q3)."""
    hass = HomeAssistant()
    asyncio.run(async_save_state(hass, STORED))
    entry = ConfigEntry("eid")
    enroll_task(hass, entry, "math-7-3")
    enroll_rule(hass, entry, "garden-rule", "garden", ["math-7-3"], {"max_attempts": 4})
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        tuple(task.task_id for task in coordinator.state.tasks) == ("math-7-3",),
        "the configured task replaces the runtime one",
    )
    expect(
        tuple(rule.rule_id for rule in coordinator.state.rules) == ("garden-rule",),
        "the configured rule replaces the runtime one",
    )
    expect(coordinator.state.rules[0].max_attempts == 4, "the subentry budget wins")
    notes = list(coordinator.repair_issues)
    expect(
        any(note.startswith("state_tasks_without_subentry") for note in notes),
        "the stored task nobody configures is reported",
    )
    expect(
        any(note.startswith("state_rules_without_subentry") for note in notes),
        "the stored rule nobody configures is reported",
    )
    reloaded = asyncio.run(async_load_state(hass))
    expect(reloaded == coordinator.state, "the repaired document is stored back")


def test_unconfigured_task_with_an_open_challenge_survives() -> None:
    """Rule 5 keeps a task while a challenge still references it (AP04/AP05 runtime)."""
    hass = HomeAssistant()
    asyncio.run(
        async_save_state(
            hass,
            State(
                children=(Child(child_id="ada", name="Ada", grade=3),),
                tasks=(ORPHAN,),
                challenges=(
                    Challenge(
                        challenge_id="ch1",
                        child_id="ada",
                        task=ORPHAN,
                        max_attempts=DEFAULT_MAX_ATTEMPTS,
                        expiry_minutes=DEFAULT_CHALLENGE_EXPIRY_MIN,
                        issued_at="2026-12-03T16:00:00",
                    ),
                ),
            )
        )
    )
    entry = ConfigEntry("eid")
    enroll_task(hass, entry, "math-7-3")
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        tuple(task.task_id for task in coordinator.state.tasks) == ("math-7-3", "t-old"),
        "the referenced task stays configured-then-referenced",
    )
    expect(len(coordinator.state.challenges) == 1, "and its open challenge survives")
    expect(coordinator.repair_issues == (), "nothing had to be dropped or repaired")


def test_budgets_of_a_rule_fall_back_to_the_entry_options() -> None:
    """**Q4**: an unnamed budget of a rule subentry takes the entry knob, never a cap."""
    hass = HomeAssistant()
    asyncio.run(
        async_save_state(hass, State(children=(Child(child_id="ada", name="Ada", grade=3),)))
    )
    entry = ConfigEntry(
        "eid",
        {"title": "Family"},
        {"max_attempts": 5, "challenge_expiry_minutes": 45, "lockout_minutes": 7},
    )
    enroll_task(hass, entry, "math-7-3")
    enroll_rule(hass, entry, "garden-rule", "garden", ["math-7-3"], {})
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    rule = coordinator.state.rules[0]
    expect(rule.max_attempts == 5, "the entry knob fills an unnamed budget")
    expect(rule.expiry_minutes == 45, "and the expiry window")
    expect(rule.lockout_minutes == 7, "and the lockout")


def test_rule_naming_a_dropped_task_is_repaired() -> None:
    """A rule naming a task the subentries no longer configure is repaired (rule 5)."""
    hass = HomeAssistant()
    asyncio.run(
        async_save_state(
            hass,
            State(
                children=(Child(child_id="ada", name="Ada", grade=3),),
                tasks=(ORPHAN,),
            )
        )
    )
    entry = ConfigEntry("eid")
    enroll_task(hass, entry, "math-7-3")
    enroll_rule(hass, entry, "both-rule", "garden", ["math-7-3", "t-old"], {"max_attempts": 3})
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        coordinator.state.rules[0].task_ids == ("math-7-3",),
        "the rule keeps the task that is still configured",
    )
    notes = list(coordinator.repair_issues)
    expect(
        any(note.startswith("rule_task_ids_without_task") for note in notes),
        "the repair is reported",
    )

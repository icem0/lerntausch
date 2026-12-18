"""
Tests for the configuration document of LernTausch (**AP22**).

The document is the shape that carries an entry's configuration out of it and
back into it. These tests pin the pure half -- the shape in
``logic/config_document.py``, its CSV twin and the plan an import writes -- and
they stand on their own: the document is plain data, so a document can be read,
written and refused without an instance of Home Assistant.

What they pin:

* the **shape**: a document names its format and its version and carries the
  children, the tasks and the rules -- and nothing else,
* the **scope**: the runtime data (the open challenges, the recorded results, the
  unlocked privileges, the streaks, the lockouts) is not in the document, and
  neither is the class of a child that was configured by its birth year -- since
  v0.27.0 the class a child's settings **name** is in it, with its anchor,
* the **roundtrip**: export, import, export yields the same document -- in the
  JSON form and in the CSV form,
* the **refusals**: a rule naming a task nobody knows is refused with a precise
  error, a malformed document is refused as a whole and never applied in part,
  and a document that would give one account to two children or one privilege
  to two rules is refused as well.
"""

from __future__ import annotations

import json
from datetime import date

import pytest

from custom_components.lerntausch.logic import school_year_start
from custom_components.lerntausch.logic.children import child_from_subentry
from custom_components.lerntausch.logic.config_document import (
    CHILDREN_KEY,
    CONFIG_DOCUMENT_FORMAT,
    CONFIG_DOCUMENT_VERSION,
    FORMAT_KEY,
    RULES_KEY,
    TASKS_KEY,
    VERSION_KEY,
    document_from_config,
    document_from_json,
    document_to_json,
    document_to_json_object,
)
from custom_components.lerntausch.logic.config_document_csv import (
    CSV_COLUMNS,
    CSV_LEGACY_COLUMNS,
    document_from_csv,
    document_from_text,
    document_to_csv,
)
from custom_components.lerntausch.logic.config_document_import import (
    ConfigPlan,
    ExistingConfig,
    plan_import,
)
from custom_components.lerntausch.logic.models import Child, Rule, State, Task, TaskKind
from custom_components.lerntausch.logic.rules import rule_from_subentry
from custom_components.lerntausch.logic.tasks import task_from_subentry

CHILD = Child(
    child_id="anna",
    name="Anna",
    grade=4,
    privileges=("garden",),
    ha_user_id="u-anna",
    birth_year=2015,
    school_type="gymnasium",
    streak=3,
    lockout_count=2,
    allowed_task_ids=("math-7-4",),
)
TASK = Task(
    task_id="math-7-4",
    kind=TaskKind.MATH,
    payload={"question": "7 + 4 = ?", "operands": [7, 4], "operator": "+", "target": 11},
)
RULE = Rule(
    rule_id="garden",
    privilege="garden",
    task_ids=("math-7-4",),
    max_attempts=3,
    expiry_minutes=45,
    lockout_minutes=20,
    require_approval=True,
)
STATE = State(children=(CHILD,), tasks=(TASK,), rules=(RULE,))


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def document() -> dict[str, object]:
    """Return the configuration document of the state of the run."""
    return document_from_config(STATE.children, STATE.tasks, STATE.rules)


def document_of_plan(plan: ConfigPlan) -> dict[str, object]:
    """Return the document the written subentries read back as."""
    children = tuple(child_from_subentry(cid, data) for cid, data in plan.children)
    tasks = tuple(task_from_subentry(tid, data) for tid, data in plan.tasks)
    rules = tuple(rule_from_subentry(rid, data) for rid, data in plan.rules)
    return document_from_config(children, tasks, rules)


def test_the_document_names_its_format_and_its_version() -> None:
    """A reader knows what it is before it reads it, and a later change is seen."""
    doc = document()
    expect(doc[FORMAT_KEY] == CONFIG_DOCUMENT_FORMAT, "the document names its format")
    expect(doc[VERSION_KEY] == CONFIG_DOCUMENT_VERSION, "the document names its version")
    expect(set(doc) == {FORMAT_KEY, VERSION_KEY, CHILDREN_KEY, TASKS_KEY, RULES_KEY}, "no more")


def test_the_document_carries_the_children_the_tasks_and_the_rules() -> None:
    """The three halves of the configuration are the three halves of the document."""
    doc = document()
    children = doc[CHILDREN_KEY]
    tasks = doc[TASKS_KEY]
    rules = doc[RULES_KEY]
    expect(isinstance(children, list) and len(children) == 1, "one child")
    expect(isinstance(tasks, list) and len(tasks) == 1, "one task")
    expect(isinstance(rules, list) and len(rules) == 1, "one rule")
    child = children[0]
    task = tasks[0]
    rule = rules[0]
    expect(child["child_id"] == "anna", "the child is named by its id")
    expect(child["name"] == "Anna", "the child carries its name")
    expect(child["ha_user_id"] == "u-anna", "the child carries its account")
    expect(child["birth_year"] == 2015, "the child carries its birth year")
    expect(child["school_type"] == "gymnasium", "the child carries its school type")
    expect(child["allowed_task_ids"] == ["math-7-4"], "the child carries its filter")
    expect(task["task_id"] == "math-7-4", "the task is named by its id")
    expect(task["kind"] == "math", "the task carries its kind")
    expect(task["payload"]["question"] == "7 + 4 = ?", "the task carries its payload")
    expect(rule["rule_id"] == "garden", "the rule is named by its id")
    expect(rule["privilege"] == "garden", "the rule carries its privilege")
    expect(rule["task_ids"] == ["math-7-4"], "the rule names its tasks")
    expect(rule["max_attempts"] == 3, "the rule carries its budgets")
    expect(rule["require_approval"] is True, "the rule carries the approval switch")


def test_the_document_carries_no_runtime_data() -> None:
    """The progress of a child is not the configuration of an entry."""
    doc = document()
    child = doc[CHILDREN_KEY][0]
    for key in ("privileges", "streak", "lockout_count", "locked_until", "grade"):
        expect(key not in child, f"the child holds no {key}")
    expect(
        set(doc) == {FORMAT_KEY, VERSION_KEY, CHILDREN_KEY, TASKS_KEY, RULES_KEY},
        "the document has no half for the challenges and the results",
    )


def test_the_class_of_a_birth_year_child_stays_out_of_the_document() -> None:
    """A child configured by its birth year exports neither class key."""
    doc = document()
    child = doc[CHILDREN_KEY][0]
    expect("grade" not in child, "the document holds no class")
    expect(child["birth_year"] == 2015, "the document holds the birth year")


def test_a_configured_class_is_written_with_its_anchor() -> None:
    """
    Since v0.27.0 a child whose settings named a class exports it and its anchor.

    The class that is written is the one of **today** -- the child counted up
    since the anchor the settings carried -- and the anchor that is written next
    to it is the school year that runs today, so reading the document on another
    machine starts counting again from there and counts the class up once more.
    """
    anchored = Child(
        child_id="ada",
        name="Ada",
        grade=3,
        ha_user_id="u-ada",
        grade_school_year=2024,
    )
    doc = document_from_config((anchored,), STATE.tasks, STATE.rules)
    child = doc[CHILDREN_KEY][0]
    expect(child["grade"] == anchored.grade, "today's class of the child is exported")
    expect(
        child["grade_school_year"] == school_year_start(date.today()),
        "the anchor says which school year that class was read for",
    )
    plan = plan_import(doc, ExistingConfig())
    again = document_of_plan(plan)
    expect(
        again[CHILDREN_KEY][0] == child,
        "the class and its anchor round-trip -- it is not counted up twice",
    )


def test_a_legacy_csv_header_is_still_read() -> None:
    """A CSV written before v0.27.0, without the two class columns, is read as well."""
    header = ",".join(CSV_LEGACY_COLUMNS)
    row = "child,anna,Anna,u-anna,2015,gymnasium" + "," * 12
    doc = document_from_csv(f"{header}\n{row}\n")
    child = doc[CHILDREN_KEY][0]
    expect(child["child_id"] == "anna", "the child of the older file is read")
    expect(child["birth_year"] == 2015, "the birth year is still what gives the class")
    expect("grade" not in child, "a file that names no class carries no class")
    expect(
        document_from_text(f"{header}\n{row}\n") == doc,
        "the older header is read without being told",
    )


def test_the_document_round_trips_through_the_import() -> None:
    """Export, import, export yields the same document."""
    doc = document()
    plan = plan_import(doc, ExistingConfig())
    expect(document_of_plan(plan) == doc, "the same document comes back")


def test_the_csv_form_round_trips_too() -> None:
    """The flat form carries the same content as the canonical one."""
    doc = document()
    text = document_to_csv(doc)
    expect(text.splitlines()[0] == ",".join(CSV_COLUMNS), "the header row is the documented one")
    expect(document_from_csv(text) == doc, "the CSV form reads back as the same document")
    expect(document_from_text(text) == doc, "the text is read as CSV without being told")


def test_the_json_form_round_trips_too() -> None:
    """The canonical form carries the same content as the flat one."""
    doc = document()
    text = document_to_json(doc)
    expect(document_from_json(text) == doc, "the JSON form reads back as the same document")
    expect(document_from_text(text) == doc, "the text is read as JSON without being told")


def test_a_rule_naming_an_unknown_task_is_refused() -> None:
    """A dangling reference is refused with a precise error, not imported."""
    doc = document()
    rules = doc[RULES_KEY]
    rule = dict(rules[0])
    rule["task_ids"] = ["math-unknown"]
    rules[0] = rule
    with pytest.raises(ValueError, match="unknown task id"):
        plan_import(doc, ExistingConfig())


def test_a_rule_may_name_a_task_the_entry_already_has() -> None:
    """The ids of a rule resolve against the tasks of the entry as well."""
    doc = document()
    rules = doc[RULES_KEY]
    rule = dict(rules[0])
    rule["task_ids"] = ["math-other"]
    rules[0] = rule
    existing = ExistingConfig(task_ids=frozenset({"math-other"}))
    plan = plan_import(doc, existing)
    expect(len(plan.rules) == 1, "the rule is planned")


def test_a_malformed_document_is_refused_as_a_whole() -> None:
    """A document that does not make sense is refused, never applied in part."""
    for broken, note in (
        ({"format": "something else", "version": 1}, "expected the format"),
        ({"format": CONFIG_DOCUMENT_FORMAT, "version": 99}, "unsupported version"),
        ({"format": CONFIG_DOCUMENT_FORMAT, "version": 1, "children": {}}, "must be a list"),
        ({"format": CONFIG_DOCUMENT_FORMAT, "version": 1, "unknown": []}, "unknown keys"),
    ):
        with pytest.raises(ValueError, match=note):
            plan_import(broken, ExistingConfig())


def test_a_child_without_a_name_is_refused() -> None:
    """The shape of a child is the shape the child form writes."""
    doc = document()
    children = doc[CHILDREN_KEY]
    child = dict(children[0])
    child.pop("name")
    children[0] = child
    with pytest.raises(ValueError, match="missing keys"):
        plan_import(doc, ExistingConfig())


def test_a_task_with_a_broken_payload_is_refused() -> None:
    """A task the checker would refuse never reaches a child."""
    doc = document()
    tasks = doc[TASKS_KEY]
    task = dict(tasks[0])
    task["payload"] = {"question": ""}
    tasks[0] = task
    with pytest.raises(ValueError, match="question"):
        plan_import(doc, ExistingConfig())


def test_two_children_may_not_share_an_account() -> None:
    """The rights model resolves an account to exactly one child."""
    doc = document()
    children = doc[CHILDREN_KEY]
    second = dict(children[0])
    second["child_id"] = "bo"
    second["name"] = "Bo"
    children.append(second)
    with pytest.raises(ValueError, match="belongs to the child"):
        plan_import(doc, ExistingConfig())


def test_two_rules_may_not_unlock_the_same_privilege() -> None:
    """A privilege unlocked by two rules at once is ambiguous."""
    doc = document()
    rules = doc[RULES_KEY]
    second = dict(rules[0])
    second["rule_id"] = "garden-2"
    rules.append(second)
    with pytest.raises(ValueError, match="belongs to the rule"):
        plan_import(doc, ExistingConfig())


def test_an_import_merges_with_what_the_entry_has() -> None:
    """A subentry the document names is updated, one it does not name stays."""
    doc = document()
    existing = ExistingConfig(
        task_ids=frozenset({"math-old"}),
        child_accounts={"bo": "u-bo"},
        rule_privileges={"screen": "screen"},
    )
    plan = plan_import(doc, existing)
    expect(len(plan.children) == 1, "the document plans its own child")
    expect(len(plan.tasks) == 1, "the document plans its own task")
    expect(len(plan.rules) == 1, "the document plans its own rule")


def test_a_rule_without_a_known_task_is_left_out() -> None:
    """A rule without a task cannot be imported, so the document leaves it out."""
    dangling = Rule(
        rule_id="ghost",
        privilege="ghost",
        task_ids=("math-unknown",),
        max_attempts=2,
        expiry_minutes=30,
        lockout_minutes=15,
    )
    doc = document_from_config(STATE.children, STATE.tasks, (RULE, dangling))
    expect(len(doc[RULES_KEY]) == 1, "the rule without a known task is left out")
    expect(doc[RULES_KEY][0]["rule_id"] == "garden", "the rule with a known task stays")


def test_the_document_is_plain_json_data() -> None:
    """The document is a JSON object, the way a response of a service call is."""
    data = document_to_json_object(document())
    expect(isinstance(data, dict), "the document is a JSON object")
    expect(json.loads(json.dumps(data)) == data, "the document survives a JSON round trip")


def test_a_document_that_is_no_plain_json_is_refused() -> None:
    """A payload JSON cannot carry is refused instead of quietly changed."""
    task = Task(
        task_id="math-7-4",
        kind=TaskKind.MATH,
        payload={"question": "7 + 4 = ?", "operands": (7, 4)},
    )
    doc = document_from_config(STATE.children, (task,), STATE.rules)
    with pytest.raises(ValueError, match="plain JSON"):
        document_to_json_object(doc)

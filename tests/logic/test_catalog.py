"""
The built-in task catalog and its filters (**AP57**, **Q16** of §13).

The catalog is the ready-made task set a parent seeds: school content grouped by
Fach, Klassenstufe and Schulart. Two things are pinned here:

* every entry is a **legal task**: its payload passes AP02's ``validate_task``
  and the checker of its own kind accepts its own answer -- a task the child
  cannot answer correctly must never reach them, and ``logic/catalog.py`` checks
  the whole catalog at import, so these tests read the same data back;
* **AP40**'s invariant still holds for the catalog: the id of a math task names
  the expression and never the **result**, because the id is the handle a child
  is given.

The filters are pinned as well: they are **AND-combined**, the answer follows the
catalog's own order (a tuple, never a set) and an unknown Fach, tag, Schulart or
class is a ``ValueError`` -- a silent empty answer would tell the parent nothing.

The tests are in the ``logic`` package on purpose: they need no Home Assistant.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    CATALOG_TASKS,
    MAX_GRADE,
    MIN_GRADE,
    CatalogTask,
    TaskKind,
    catalog_for,
    catalog_id,
    catalog_subjects,
    catalog_tasks,
    catalog_topics,
    check_math,
    check_mc,
    check_vocab,
    task_from_catalog,
    validate_task,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def ids(entries: tuple[CatalogTask, ...]) -> tuple[str, ...]:
    """Return the task ids of an answer, so a filter is checked by its result."""
    return tuple(catalog_id(entry) for entry in entries)


def own_answer(entry: CatalogTask) -> bool:
    """Return whether the checker of the entry's kind accepts its own answer."""
    task = task_from_catalog(entry)
    payload = dict(task.payload)
    if task.kind is TaskKind.MATH:
        return check_math(payload, payload["target"]).correct
    if task.kind is TaskKind.MC:
        return check_mc(payload, payload["correct"]).correct
    return all(check_vocab(payload, answer).correct for answer in payload["answers"])


def test_the_catalog_holds_a_ready_made_task_set() -> None:
    """The catalog is a fixed tuple of legal tasks, grouped by Fach and class."""
    entries = catalog_tasks()
    expect(len(entries) >= 12, "a parent needs a real choice, not a token set")
    expect(len(set(ids(entries))) == len(entries), "task ids are unique")
    expect(ids(entries) == ids(CATALOG_TASKS), "the catalog keeps its own order")
    expect(
        {entry.subject for entry in entries} == set(catalog_subjects()),
        "every Fach of the catalog has entries, so the dropdown offers all",
    )
    unknown = [
        topic
        for entry in entries
        for topic in entry.topics
        if topic not in catalog_topics()
    ]
    expect(not unknown, f"every tag is known, got {unknown}")


def test_every_entry_is_a_task_the_child_can_answer() -> None:
    """The payload passes AP02's validator and the kind's checker accepts it."""
    for entry in catalog_tasks():
        task = task_from_catalog(entry)
        validate_task(task)
        expect(task.task_id == entry.task_id, "the task keeps the catalog's id")
        expect(task.kind is entry.kind, "the task keeps the kind of the entry")
        expect(own_answer(entry), f"{task.task_id} must answer itself")


def test_a_math_id_never_carries_the_result() -> None:
    """**AP40**: the handle a child gets does not spell the answer out."""
    for entry in catalog_tasks():
        if entry.kind is not TaskKind.MATH:
            continue
        target = entry.payload["target"]
        expect(str(target) not in entry.task_id, f"{entry.task_id} carries {target}")
        expect(str(abs(target)) not in entry.task_id, f"{entry.task_id} carries {abs(target)}")


def test_the_class_of_an_entry_is_in_its_payload() -> None:
    """The selector reaches a child within one class: the payload names one."""
    for entry in catalog_tasks():
        grade = entry.payload["grade"]
        expect(grade in entry.grades, f"{entry.task_id} names a class it does not span")
        expect(MIN_GRADE <= grade <= MAX_GRADE, "the class is a real one")


def test_the_filters_are_and_combined() -> None:
    """Fach and class together keep the entries that satisfy both."""
    math = catalog_for(subject="math")
    expect(len(math) == 10, "the math Fach has its own entries")
    expect(set(ids(math)) < set(ids(CATALOG_TASKS)), "an answer is a subset")
    both = catalog_for(subject="math", grade=4)
    expect(both == tuple(entry for entry in math if 4 in entry.grades), "Fach AND class")
    expect(
        ids(both) == ("math-9-8", "math-6-7", "math-12-9", "math-15-7"),
        "the class 4 tasks of the math Fach",
    )


def test_a_school_type_offers_only_its_own_classes() -> None:
    """A Gymnasium has no third class, so a class 3 task stays unoffered."""
    gymnasium = catalog_for(school_type="gymnasium")
    expect(
        ids(gymnasium)
        == ("math-24-8", "math-11-12", "math-150-6", "mc-meer-1", "mc-planet-2", "mc-century-1"),
        "the Gymnasium's classes only",
    )
    expect(catalog_for(grade=3, school_type="gymnasium") == (), "a class 3 task fits nowhere")
    eighth = catalog_for(grade=8, school_type="gymnasium")
    expect("math-24-8" in ids(eighth), "an entry naming no school type fits all schools")
    expect("mc-meer-1" in ids(eighth), "so it is offered at a Gymnasium as well")
    expect("math-8-13" not in ids(eighth), "a Realschule task is not offered there")


def test_the_grundschule_offers_only_its_own_classes() -> None:
    """A Grundschule ends at class 4 and does not get the class 8 tasks."""
    grundschule = catalog_for(school_type="grundschule")
    grundschule_ids = ids(grundschule)
    expect("math-7-4" in grundschule_ids, "the class 1..3 task is offered")
    expect("vocab-obst-1" in grundschule_ids, "and the class 1..3 vocabulary task")
    expect("math-24-8" not in grundschule_ids, "a class 8 task fits no Grundschule")
    expect(
        all(max(entry.grades) <= 4 for entry in grundschule),
        "every task of the Grundschule lies in classes 1..4",
    )


def test_a_tag_groups_tasks_of_several_faches() -> None:
    """One tag is no Fach: the sea is a word task and an earth-knowledge task."""
    sea = catalog_for(topic="meer")
    expect(len(sea) == 2, "both sea tasks are found")
    expect({entry.subject for entry in sea} == {"geography", "vocabulary"}, "two different Faches")


def test_the_limit_caps_in_the_catalogs_own_order() -> None:
    """``limit`` is deterministic: the catalog is a tuple, nothing gets shuffled."""
    whole = catalog_for(subject="geography")
    expect(ids(whole) == ("mc-fluss-1", "mc-kontinent-1", "mc-meer-1"), "the Erdkunde tasks")
    expect(catalog_for(subject="geography", limit=2) == whole[:2], "the first two of one order")
    expect(catalog_for(limit=1) == catalog_tasks()[:1], "even without a filter")


def test_an_unknown_filter_is_refused() -> None:
    """An unknown Fach, tag, Schulart or class is an error, not an empty answer."""
    with pytest.raises(ValueError, match="unknown subject"):
        catalog_for(subject="cooking")
    with pytest.raises(ValueError, match="unknown topic"):
        catalog_for(topic="alphabet")
    with pytest.raises(ValueError, match="unknown school type"):
        catalog_for(school_type="homeschool")
    with pytest.raises(ValueError, match="grade must be between"):
        catalog_for(grade=13)
    with pytest.raises(ValueError, match="the limit must be at least"):
        catalog_for(limit=0)
    expect(catalog_for(subject="math", topic="meer") == (), "an empty answer is no error")

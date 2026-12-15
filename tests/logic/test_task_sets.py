"""
The task sets (Aufgabensätze) and who is offered their tasks.

Pinned here: the subentry data of a set, the rule :func:`set_allows` applies
(a task in no set reaches everybody, a task in sets only the children of one
of its enabled sets), and that the selector follows that rule -- for the
rotation, for the reward request and for the panel's "who gets what".
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    Child,
    State,
    Task,
    TaskKind,
    TaskSet,
    generate_allocation,
    normalise_task_set_data,
    offered_task_ids,
    reconcile_task_sets,
    set_allows,
    set_id_for_name,
    state_from_json,
    state_to_json,
    task_allowed,
    task_set_from_subentry,
    task_set_to_subentry,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


ANNA = Child(child_id="anna", name="Anna", grade=3)
BEN = Child(child_id="ben", name="Ben", grade=3)


def _task(task_id: str) -> Task:
    return Task(
        task_id=task_id,
        kind=TaskKind.MC,
        payload={"question": f"{task_id}?", "options": ["a", "b"], "answer": "a", "grade": 3},
    )


def test_the_subentry_data_is_normalised_and_read_back() -> None:
    """Name trimmed, switch on by default, ids unique; the builder reverses it."""
    data = normalise_task_set_data({"name": "  Englisch 5 ", "task_ids": ["a", "a", "b"]})
    expect(data == {"name": "Englisch 5", "enabled": True, "child_ids": [], "task_ids": ["a", "b"]},
           f"normalised: {data}")
    task_set = task_set_from_subentry("englisch-5", data)
    expect(task_set_to_subentry(task_set) == data, "the builder reverses the data")


@pytest.mark.parametrize(
    "data",
    [{"name": ""}, {"name": "x", "enabled": "yes"}, {"name": "x", "colour": "red"},
     {"name": "x" * 81}, {"name": "x", "task_ids": "a"}],
)
def test_broken_set_data_is_refused(data: dict[str, object]) -> None:
    """A blank or overlong name, a non-boolean switch, an unknown key, a non-list."""
    with pytest.raises(ValueError):
        normalise_task_set_data(data)


def test_a_new_set_id_is_the_slug_numbered_when_taken() -> None:
    """The id follows the name and never collides with one that exists."""
    expect(set_id_for_name("Mathe Klasse 3") == "satz-mathe-klasse-3", "the prefixed slug")
    taken = ["satz-mathe-klasse-3"]
    expect(set_id_for_name("Mathe Klasse 3", taken) == "satz-mathe-klasse-3-2", "numbered")


def test_a_task_in_no_set_reaches_everybody() -> None:
    """Without sets nothing changes -- the backwards-compatible default."""
    sets = (TaskSet(set_id="s", name="S", task_ids=("other",)),)
    expect(set_allows((), "anna", "t1"), "no sets at all")
    expect(set_allows(sets, "anna", "t1"), "a task outside every set")


def test_a_set_reaches_its_children_while_it_is_enabled() -> None:
    """Assigned children only; an empty list means everybody; a disabled set nobody."""
    for_anna = TaskSet(set_id="a", name="A", child_ids=("anna",), task_ids=("t1",))
    expect(set_allows((for_anna,), "anna", "t1"), "Anna's set reaches Anna")
    expect(not set_allows((for_anna,), "ben", "t1"), "but not Ben")
    for_all = TaskSet(set_id="all", name="Alle", task_ids=("t1",))
    expect(set_allows((for_all,), "ben", "t1"), "a set without children reaches everybody")
    off = TaskSet(set_id="off", name="Aus", enabled=False, task_ids=("t1",))
    expect(not set_allows((off,), "anna", "t1"), "a disabled set reaches nobody")
    expect(set_allows((off, for_anna), "anna", "t1"), "one enabled set is enough")


def test_reconcile_drops_ids_nobody_configures() -> None:
    """A set never names a task or a child that is gone."""
    sets = (TaskSet(set_id="s", name="S", child_ids=("anna", "gone"), task_ids=("t1", "old")),)
    (clean,) = reconcile_task_sets(sets, ["t1"], ["anna"])
    expect(clean.task_ids == ("t1",) and clean.child_ids == ("anna",), f"reconciled: {clean}")


def test_the_rotation_follows_the_sets() -> None:
    """Anna's set reaches Anna; Ben gets the task outside every set."""
    sets = (TaskSet(set_id="a", name="A", child_ids=("anna",), task_ids=("t1",)),)
    state = State(children=(ANNA, BEN), tasks=(_task("t1"), _task("t2")), task_sets=sets)
    expect(task_allowed(ANNA, _task("t1"), sets), "the filter predicate agrees")
    expect(offered_task_ids(state, ANNA) == ("t1", "t2"), "Anna: both")
    expect(offered_task_ids(state, BEN) == ("t2",), "Ben: only the free task")
    allocation = generate_allocation(state, seed=1, per_child=2)
    served = {(one.child_id, one.task.task_id) for one in allocation}
    expect(("ben", "t1") not in served, f"Ben never gets Anna's task: {served}")


def test_the_sets_are_not_written_to_the_store() -> None:
    """They are config, rebuilt on every derive; an older version still reads the store."""
    state = State(children=(ANNA,), task_sets=(TaskSet(set_id="s", name="S"),))
    stored = state_to_json(state)
    expect("task_sets" not in stored, f"stored: {sorted(stored)}")
    expect(state_from_json(stored).task_sets == (), "and read back without them")


def test_the_config_document_carries_the_sets() -> None:
    """Exported only when there are sets; imported with the unknown tasks left out."""
    from custom_components.lerntausch.logic.config_document import document_from_config
    from custom_components.lerntausch.logic.config_document_import import plan_import

    plain = document_from_config((ANNA,), (_task("t1"),), ())
    expect("task_sets" not in plain, "no sets, no key: an older version reads it")
    sets = (TaskSet(set_id="s", name="S", child_ids=("anna",), task_ids=("t1",)),)
    document = document_from_config((ANNA,), (_task("t1"),), (), sets)
    expect(document["task_sets"][0]["set_id"] == "s", f"exported: {document['task_sets']}")
    document["task_sets"][0]["task_ids"].append("gone")
    plan = plan_import(document)
    expect(plan.task_sets == (("s", task_set_to_subentry(sets[0])),), f"planned: {plan.task_sets}")

"""
The task sets (Aufgabensätze) and who is offered their tasks.

Pinned here: the subentry data of a set, the rule of v0.16.0 (a child gets
exactly the tasks of the enabled sets ticked for it, minus its exceptions),
and that the selector follows that rule -- for the rotation, for the reward
request and for the panel's "who gets what".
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
    set_id_for_name,
    set_reaches,
    state_from_json,
    state_to_json,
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
    expect(data == {"name": "Englisch 5", "enabled": True, "all_children": True, "child_ids": [],
                    "match_grade": True, "task_ids": ["a", "b"]}, f"normalised: {data}")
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


def test_a_set_reaches_the_children_ticked_for_it() -> None:
    """Ticked children, or everybody with "all children"; a disabled set nobody."""
    for_anna = TaskSet(set_id="a", name="A", child_ids=("anna",), task_ids=("t1",))
    expect(set_reaches(for_anna, "anna"), "Anna's set reaches Anna")
    expect(not set_reaches(for_anna, "ben"), "but not Ben")
    nobody = TaskSet(set_id="n", name="N", task_ids=("t1",))
    expect(not set_reaches(nobody, "ben"), "since v0.16.0 a set without ticks reaches nobody")
    for_all = TaskSet(set_id="all", name="Alle", all_children=True, task_ids=("t1",))
    expect(set_reaches(for_all, "ben"), "all children reaches everybody")
    off = TaskSet(set_id="off", name="Aus", enabled=False, all_children=True)
    expect(not set_reaches(off, "anna"), "a disabled set reaches nobody")


def test_a_task_is_offered_through_a_set_only() -> None:
    """With sets a task in no set reaches nobody; class matching is per set."""
    from custom_components.lerntausch.logic import task_offered

    far = Task(task_id="far", kind=TaskKind.MC,
               payload={"question": "?", "options": ["a", "b"], "answer": "a", "grade": 8})
    loose = TaskSet(set_id="l", name="L", all_children=True, match_grade=False,
                    task_ids=("far",))
    strict = TaskSet(set_id="s", name="S", all_children=True, task_ids=("far", "t1"))
    expect(task_offered(ANNA, 3, far, (loose,)), "the switch off: any class")
    expect(not task_offered(ANNA, 3, far, (strict,)), "the switch on: class 3 +-1 only")
    expect(task_offered(ANNA, 3, _task("t1"), (strict,)), "a fitting task of the set")
    expect(not task_offered(ANNA, 3, _task("t9"), (strict,)), "a task in no set: nobody")
    expect(task_offered(ANNA, 3, _task("t9"), ()), "no sets at all: by class, as before")
    hidden = Child(child_id="anna", name="Anna", grade=3, blocked_task_ids=("t1",))
    expect(not task_offered(hidden, 3, _task("t1"), (strict,)), "an exception hides it")


def test_the_set_switches_are_normalised() -> None:
    """Old sets: an empty child list meant everybody; the class switch is on."""
    old = normalise_task_set_data({"name": "Alt"})
    expect(old["all_children"] is True and old["match_grade"] is True, f"old: {old}")
    ticked = normalise_task_set_data({"name": "A", "child_ids": ["anna"]})
    expect(ticked["all_children"] is False, f"ticked: {ticked}")
    explicit = normalise_task_set_data({"name": "N", "all_children": False})
    expect(explicit["all_children"] is False, "an explicit switch stays")


def test_reconcile_drops_ids_nobody_configures() -> None:
    """A set never names a task or a child that is gone."""
    sets = (TaskSet(set_id="s", name="S", child_ids=("anna", "gone"), task_ids=("t1", "old")),)
    (clean,) = reconcile_task_sets(sets, ["t1"], ["anna"])
    expect(clean.task_ids == ("t1",) and clean.child_ids == ("anna",), f"reconciled: {clean}")


def test_the_rotation_follows_the_sets() -> None:
    """Anna's set reaches Anna; the set for everybody reaches Ben too."""
    sets = (TaskSet(set_id="a", name="A", child_ids=("anna",), task_ids=("t1",)),
            TaskSet(set_id="b", name="B", all_children=True, task_ids=("t2",)))
    state = State(children=(ANNA, BEN), tasks=(_task("t1"), _task("t2"), _task("t3")),
                  task_sets=sets)
    expect(offered_task_ids(state, ANNA) == ("t1", "t2"), "Anna: both, never the free t3")
    expect(offered_task_ids(state, BEN) == ("t2",), "Ben: only the set for everybody")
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

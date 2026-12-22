"""
The filter of an exercise over the tasks a child gets (v0.20.0).

Pinned here: Fach, Klasse, Schulart, Tags und Task-Sätze schränken ein, ein
leerer Filter schränkt nicht ein, und eine feste Aufgabensource ignoriert den
Filter ganz. Rein und ohne Home Assistant.
"""

from __future__ import annotations

from dataclasses import replace

from custom_components.lerntausch.logic import Child, State, Task, TaskKind, TaskSet
from custom_components.lerntausch.logic.exercise_candidates import candidates_for
from custom_components.lerntausch.logic.exercises import (
    Exercise,
    exercise_from_subentry,
    reconcile_exercises,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


NOW = "2026-12-16T10:00:00+00:00"


def _task(task_id: str, grade: int | None = None, subject: str | None = None,
          school_type: str | None = None, tags: tuple[str, ...] = ()) -> Task:
    """One configured MC task: a grade is read from the payload, otherwise none."""
    payload: dict[str, object] = {"question": f"{task_id}?"}
    if grade is not None:
        payload["grade"] = grade
    if subject is not None:
        payload["subject"] = subject
    if school_type is not None:
        payload["school_type"] = school_type
    if tags:
        payload["tags"] = list(tags)
    return Task(task_id=task_id, kind=TaskKind.MC, payload=payload)


def _child() -> Child:
    return Child(child_id="anna", name="Anna", grade=3)


def _state(*tasks: Task, task_sets: tuple[TaskSet, ...] = ()) -> State:
    return State(
        children=(_child(),),
        tasks=tasks,
        task_sets=task_sets,
    )


def _ids(tasks: tuple[Task, ...]) -> tuple[str, ...]:
    return tuple(task.task_id for task in tasks)


def test_no_filter_keeps_every_task_the_child_may_work_on() -> None:
    """Ohne Filter kommt jedes nicht-generierte Task infrage."""
    state = _state(_task("t1"), _task("t2"), _task("t3"))
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3)
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t2", "t3"), "alles drin")


def test_filter_subject_keeps_only_that_fach() -> None:
    """Der Fach-Filter lässt nur Aufgaben des gewählten Faches durch."""
    state = _state(
        _task("t1", subject="math"), _task("t2", subject="german"),
        _task("t3", subject="math"),
    )
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3,
                        filter_subject="math")
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t3"), "nur Mathe")


def test_filter_grade_keeps_only_that_class() -> None:
    """Der Klassen-Filter lässt nur Aufgaben der exakten Klasse durch."""
    state = _state(_task("t1", grade=3), _task("t2", grade=4), _task("t3", grade=3))
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3, filter_grade=3)
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t3"), "nur Klasse 3")


def test_filter_school_type_keeps_only_that_school_type() -> None:
    """Der Schularten-Filter lässt nur Aufgaben der gewählten Schulart durch."""
    state = _state(
        _task("t1", school_type="gymnasium"),
        _task("t2", school_type="realschule"),
        _task("t3", school_type="gymnasium"),
        _task("t4"),  # ohne Schulart: passt zu keinem Schularten-Filter
    )
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3,
                        filter_school_type="gymnasium")
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t3"), "nur Gymnasium")


def test_filter_school_type_empty_restricts_nothing() -> None:
    """Ein leerer Schularten-Filter schränkt nicht ein."""
    state = _state(_task("t1", school_type="gymnasium"), _task("t2", school_type="realschule"))
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3)
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t2"), "alles drin")


def test_filter_tags_keeps_tasks_that_carry_one_of_the_tags() -> None:
    """Der Tag-Filter lässt nur Aufgaben durch, die mindestens einen der Tags tragen."""
    state = _state(
        _task("t1", tags=("bruch",)),
        _task("t2", tags=("prozent",)),
        _task("t3", tags=("bruch", "prozent")),
        _task("t4"),
    )
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3,
                        filter_tags=("bruch",))
    expect(
        _ids(candidates_for(state, exercise, _child())) == ("t1", "t3"), "nur Aufgaben mit Bruch"
    )


def test_filter_tags_empty_restricts_nothing() -> None:
    """Ein leerer Tag-Filter schränkt nicht ein."""
    state = _state(_task("t1", tags=("bruch",)), _task("t2", tags=("prozent",)))
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3, filter_tags=())
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t2"), "alles drin")


def test_filter_set_ids_keeps_only_tasks_of_the_named_sets() -> None:
    """Der Satz-Filter lässt nur Aufgaben der gewählten Task-Sätze durch."""
    state = _state(
        _task("t1"), _task("t2"), _task("t3"),
        task_sets=(
            TaskSet(set_id="satz-a", name="A", all_children=True, task_ids=("t1", "t2")),
            TaskSet(set_id="satz-b", name="B", all_children=True, task_ids=("t2", "t3")),
        ),
    )
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3,
                        filter_set_ids=("satz-a",))
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t2"), "nur Satz A")


def test_filters_combine() -> None:
    """Mehrere Filter gelten gleichzeitig; eine Aufgabe muss alle erfüllen."""
    state = _state(
        _task("t1", subject="math", school_type="gymnasium", tags=("bruch",), grade=3),
        _task("t2", subject="math", school_type="gymnasium", tags=("prozent",), grade=3),
        _task("t3", subject="math", school_type="realschule", tags=("bruch",), grade=3),
        _task("t4", subject="german", school_type="gymnasium", tags=("bruch",), grade=3),
    )
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3,
                        filter_subject="math", filter_school_type="gymnasium",
                        filter_tags=("bruch",), filter_grade=3)
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1",), "nur t1 passt zu allem")


def test_a_fixed_list_ignores_the_filter() -> None:
    """Eine feste Aufgabenliste ignoriert den Filter."""
    state = _state(_task("t1", subject="math"), _task("t2", subject="german"))
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=3, source="tasks",
                        task_ids=("t1", "t2"), filter_subject="german")
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t2"), "feste Liste gewinnt")


def test_the_ticks_on_the_sets_do_not_decide() -> None:
    """Nur die Zuteilung sagt, wer übt: Haken, Schalter und Klasse der Sätze zählen nicht."""
    state = _state(
        _task("t1", grade=3), _task("t2", grade=9), _task("t3"),
        task_sets=(TaskSet(set_id="satz-a", name="A", child_ids=("ben",), task_ids=("t1", "t2")),),
    )
    exercise = Exercise(exercise_id="uebung", name="Uebung", count=1)
    expect(_ids(candidates_for(state, exercise, _child())) == ("t1", "t2", "t3"), "alle Treffer")
    legacy = replace(exercise, legacy_sets=True)
    expect(candidates_for(state, legacy, _child()) == [], "die alte Regel fragt die Sätze")
    hidden = replace(_child(), blocked_task_ids=("t1",))
    expect(_ids(candidates_for(state, exercise, hidden)) == ("t2", "t3"), "Ausnahmen bleiben")


def test_stored_data_of_before_keeps_the_old_rule() -> None:
    """Ohne den Schlüssel gilt für eine Filter-Übung die alte Regel, für feste Aufgaben nie."""
    old = {"name": "Alt", "source": "filter"}
    expect(exercise_from_subentry("u", old).legacy_sets, "alte Regel")
    new = exercise_from_subentry("u", {**old, "legacy_sets": False})
    expect(not new.legacy_sets, "neue Regel")
    fixed = exercise_from_subentry("u", {"name": "Fest", "source": "tasks", "task_ids": ["t1"]})
    expect(not fixed.legacy_sets, "feste Liste")
    (left,), _notes = reconcile_exercises([fixed], set())
    expect(left.source == "filter" and left.legacy_sets, "leer: nicht plötzlich alle Aufgaben")

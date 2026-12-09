"""
The built-in task catalog of LernTausch (**Q16** of ``docs/WORKINGPLAN.md`` §13).

The catalog is what a parent asks for when they say "give me tasks I can choose
from": a ready-made set of school content -- the small times table, vocabulary,
multiple choice -- grouped by **Fach** (``subject``), by **Klassenstufe**
(``grades``) and by **Schulart** (``school_types``). It **seeds** only: importing
an entry lays a normal ``task`` config subentry, so the subentries stay the
source of truth (**Q3** of §6) and the coordinator keeps deriving ``State.tasks``
from them. The math **generators** (``logic/generators.py``) stay separate -- they
are the fallback for a child no configured task fits; the catalog is what the
parent seeds.

One :class:`CatalogTask` records a ``task_id`` slug (**AP40**: a math id never
carries the result, so a child cannot read an answer off the handle they are
given), a ``kind`` and the ``payload`` of that kind as ``logic/checkers.py``
reads it -- ``question`` plus ``operands``/``operator``/``target`` for math,
``options``/``correct`` for ``mc``, ``word``/``answers`` for ``vocab``. It adds
the grouping: a ``subject``, ``topics``, the ``grades`` the task is built for and
the ``school_types`` that offer **all** of them, where empty means every school
type (``_SCHOOL_GRADES`` holds the school structure). ``payload["grade"]`` is the
middle of ``grades``: the selector of **AP33** reaches a child within **one**
class of a task, so the entry naming 3, 4 and 5 is the entry naming 4.
Every entry is checked at import (:func:`_validate_catalog`): its payload passes
AP02's ``validate_task`` and the checker of its own kind accepts its own answer,
so a broken catalog is a broken import and never a task that reaches a child.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .checkers import check_math, check_mc, check_vocab
from .models import Task
from .models_validation import validate_task
from .school import SCHOOL_TYPES
from .task_kinds import TaskKind
from .validation import MAX_GRADE, MIN_GRADE, validate_grade, validate_school_type, validate_text

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

__all__ = [
    "CATALOG_SUBJECTS",
    "CATALOG_TASKS",
    "CATALOG_TOPICS",
    "CatalogSubject",
    "CatalogTask",
    "catalog_for",
    "catalog_id",
    "catalog_subjects",
    "catalog_tasks",
    "catalog_topics",
    "task_from_catalog",
]


@dataclass(frozen=True)
class CatalogSubject:
    """One Fach of the catalog: the technical key and the German label."""

    key: str
    label: str


@dataclass(frozen=True)
class CatalogTask:
    """One ready-made task, grouped by Fach, Klassenstufe and Schulart."""

    task_id: str
    kind: TaskKind
    payload: dict[str, Any]
    subject: str
    topics: tuple[str, ...]
    grades: tuple[int, ...]
    school_types: tuple[str, ...]


#: The Faches of the catalog. The keys are what a filter and the action's
#: dropdown name; the labels are what the user reads.
CATALOG_SUBJECTS: tuple[CatalogSubject, ...] = (
    CatalogSubject(key="math", label="Mathematik"),
    CatalogSubject(key="vocabulary", label="Vokabular"),
    CatalogSubject(key="geography", label="Erdkunde"),
    CatalogSubject(key="science", label="Naturkunde"),
    CatalogSubject(key="grammar", label="Grammatik"),
    CatalogSubject(key="history", label="Historie"),
)

#: The Fach keys of :data:`CATALOG_SUBJECTS`, in the same fixed order.
_SUBJECT_KEYS: tuple[str, ...] = tuple(subject.key for subject in CATALOG_SUBJECTS)

#: The tags of the catalog, in one fixed order. An entry may name several, so
#: one tag groups tasks of different Faches. They stay free of umlauts: the
#: parent picks them in a dropdown, and they are the filter's technical keys.
CATALOG_TOPICS: tuple[str, ...] = (
    "einmaleins", "plus", "minus", "division", "negative",
    "obst", "monat", "tier", "meer",
    "fluss", "kontinent", "planet", "verb", "plural", "century", "club",
)

#: The classes each school type of ``SCHOOL_TYPES`` teaches. A Mittelschule
#: starts at class 1, a Realschule takes over from class 5 and a Gymnasium runs
#: from class 8 up to class 13, which the model caps at ``MAX_GRADE``. The
#: school types therefore overlap around class 8 -- which is why an entry may
#: name no school type at all: it fits every school that has that class.
_SCHOOL_GRADES: dict[str, tuple[int, int]] = {
    "mittelschule": (MIN_GRADE, 8),
    "realschule": (5, 9),
    "gymnasium": (8, MAX_GRADE),
}


def _entry(
    task_id: str, kind: TaskKind, subject: str, topics: tuple[str, ...], grades: tuple[int, ...],
    school_types: tuple[str, ...], payload: dict[str, Any],
) -> CatalogTask:
    """Return one catalog record; the payload gains the class it is built for."""
    grade = grades[len(grades) // 2]
    return CatalogTask(
        task_id, kind, {**payload, "grade": grade}, subject, topics, grades, school_types
    )


def task_from_catalog(entry: CatalogTask) -> Task:
    """Return the AP02 task an import lays down -- what a task subentry holds."""
    return Task(task_id=entry.task_id, kind=entry.kind, payload=dict(entry.payload))


def _answerable(task: Task) -> None:
    """Ensure a task's own checker accepts the answer the task itself names."""
    payload = dict(task.payload)
    checker: Callable[..., object]
    answers: tuple[object, ...]
    if task.kind is TaskKind.MATH:
        checker, answers = check_math, (payload["target"],)
        if str(payload["target"]) in task.task_id:
            msg = f"catalog {task.task_id}: a math id must not carry the result (**AP40**)"
            raise ValueError(msg)
    elif task.kind is TaskKind.MC:
        checker, answers = check_mc, (payload["correct"],)
    else:
        checker, answers = check_vocab, tuple(payload["answers"])
    for answer in answers:
        if not checker(payload, answer).correct:
            msg = f"catalog {task.task_id}: {task.kind.value} rejects its own answer {answer!r}"
            raise ValueError(msg)


def _grouping(entry: CatalogTask) -> None:
    """Check the grouping keys of one entry: known Fach, known tags, real classes."""
    if entry.subject not in _SUBJECT_KEYS:
        msg = f"catalog {entry.task_id}: unknown subject {entry.subject!r}"
        raise ValueError(msg)
    unknown = [topic for topic in entry.topics if topic not in CATALOG_TOPICS]
    if unknown:
        msg = f"catalog {entry.task_id}: unknown topics {unknown}"
        raise ValueError(msg)
    if not entry.grades or list(entry.grades) != sorted(set(entry.grades)):
        msg = f"catalog {entry.task_id}: the grades must be unique and increasing"
        raise ValueError(msg)
    for school in entry.school_types:
        validate_school_type(school, f"catalog {entry.task_id} school_type")
    for grade in entry.grades:
        validate_grade(grade, f"catalog {entry.task_id} grade")
        for school in entry.school_types or _SCHOOL_GRADES:
            low, high = _SCHOOL_GRADES[school]
            if not low <= grade <= high:
                msg = f"catalog {entry.task_id}: {school} offers {low}..{high}, not {grade}"
                raise ValueError(msg)


def _validate_catalog(tasks: tuple[CatalogTask, ...]) -> None:
    """
    Check the catalog's own sanity, so a broken entry is a broken import.

    A task the child cannot answer correctly is a task that must not reach them
    -- that is what ``checkers.py`` warns about, and this is where the catalog
    keeps its promise: every payload passes AP02's ``validate_task`` and the
    checker of its own kind accepts its own answer. Beyond that the grouping is
    pinned (unique ids, known Faches and tags, classes a school really offers) and
    AP40's invariant is re-asserted, so a result inside a math id fails here.
    """
    if set(_SCHOOL_GRADES) != {school.key for school in SCHOOL_TYPES}:
        msg = "catalog: the school grades must name every school type of logic/school.py"
        raise ValueError(msg)
    seen: set[str] = set()
    for entry in tasks:
        if entry.task_id in seen:
            msg = f"catalog: the task id {entry.task_id} is used twice"
            raise ValueError(msg)
        seen.add(entry.task_id)
        validate_text(entry.task_id, f"catalog task_id {entry.task_id}")
        _grouping(entry)
        task = task_from_catalog(entry)
        validate_task(task)
        _answerable(task)


# --- the catalog itself -------------------------------------------------------

_CATALOG: tuple[CatalogTask, ...] = (
    # Mathematik: the four operations as the classes learn them -- the small
    # Einmaleins from class 3 on, division from class 5, a negative result from
    # class 8 (the curriculum of AP37) and the big numbers in the Gymnasium.
    _entry(
        "math-7-4", TaskKind.MATH, "math", ("plus",), (1, 2, 3), ("mittelschule",),
        {"question": "7 + 4 = ?", "operands": [7, 4], "operator": "+", "target": 11},
    ),
    _entry(
        "math-9-8", TaskKind.MATH, "math", ("einmaleins",), (3, 4, 5), ("mittelschule",),
        {"question": "9 * 8 = ?", "operands": [9, 8], "operator": "*", "target": 72},
    ),
    _entry(
        "math-6-7", TaskKind.MATH, "math", ("einmaleins",), (3, 4, 5), ("mittelschule",),
        {"question": "6 * 7 = ?", "operands": [6, 7], "operator": "*", "target": 42},
    ),
    _entry(
        "math-12-9", TaskKind.MATH, "math", ("plus",), (4, 5, 6), ("mittelschule",),
        {"question": "12 + 9 = ?", "operands": [12, 9], "operator": "+", "target": 21},
    ),
    _entry(
        "math-15-7", TaskKind.MATH, "math", ("minus",), (4, 5, 6), ("mittelschule",),
        {"question": "15 - 7 = ?", "operands": [15, 7], "operator": "-", "target": 8},
    ),
    _entry(
        "math-12-4", TaskKind.MATH, "math", ("division",), (5, 6, 7),
        ("mittelschule", "realschule"),
        {"question": "12 / 4 = ?", "operands": [12, 4], "operator": "/", "target": 3},
    ),
    _entry(
        "math-24-8", TaskKind.MATH, "math", ("division",), (8,), (),
        {"question": "24 / 8 = ?", "operands": [24, 8], "operator": "/", "target": 3},
    ),
    _entry(
        "math-8-13", TaskKind.MATH, "math", ("minus", "negative"), (8, 9),
        ("realschule",),
        {"question": "8 - 13 = ?", "operands": [8, 13], "operator": "-", "target": -5},
    ),
    _entry(
        "math-11-12", TaskKind.MATH, "math", ("einmaleins",), (10, 11, 12),
        ("gymnasium",),
        {"question": "11 * 12 = ?", "operands": [11, 12], "operator": "*", "target": 132},
    ),
    _entry(
        "math-150-6", TaskKind.MATH, "math", ("division",), (10, 11, 12),
        ("gymnasium",),
        {"question": "150 / 6 = ?", "operands": [150, 6], "operator": "/", "target": 25},
    ),
    # Vokabular: the words a child of that class learns. The ids name the topic
    # and not the word, so the handle a child gets does not spell the answer.
    _entry(
        "vocab-obst-1", TaskKind.VOCAB, "vocabulary", ("obst",), (1, 2, 3),
        ("mittelschule",),
        {"question": "Which fruit is yellow and long?", "word": "Banane", "answers": ["Banane"]},
    ),
    _entry(
        "vocab-tier-1", TaskKind.VOCAB, "vocabulary", ("tier",), (3, 4, 5),
        ("mittelschule",),
        {"question": "Which animal gives milk and climbs?", "word": "Ziege",
         "answers": ["Ziege", "eine Ziege"]},
    ),
    _entry(
        "vocab-monat-1", TaskKind.VOCAB, "vocabulary", ("monat",), (5, 6, 7),
        ("mittelschule", "realschule"),
        {"question": "In which month is Christmas?", "word": "December",
         "answers": ["December", "the December month"]},
    ),
    _entry(
        "vocab-meer-1", TaskKind.VOCAB, "vocabulary", ("meer",), (9,), ("realschule",),
        {"question": "Which animal lives in the sea?", "word": "Delphin",
         "answers": ["Delphin", "Delfin"]},
    ),
    # Erdkunde and Naturkunde: multiple choice, the kind a child clicks.
    _entry(
        "mc-fluss-1", TaskKind.MC, "geography", ("fluss",), (3, 4, 5), ("mittelschule",),
        {"question": "Which river flows through Cologne?",
         "options": ["the Rhine", "the Nile", "the Amazon"], "correct": 0},
    ),
    _entry(
        "mc-kontinent-1", TaskKind.MC, "geography", ("kontinent",), (6, 7),
        ("mittelschule", "realschule"),
        {"question": "Which continent is the largest?",
         "options": ["America", "Africa", "Europe"], "correct": 0},
    ),
    _entry(
        "mc-meer-1", TaskKind.MC, "geography", ("meer",), (8,), (),
        {"question": "Which sea is the largest one?",
         "options": ["the Sea of Coral", "the Sargasso Sea", "the Caribbean Sea"],
         "correct": 1},
    ),
    _entry(
        "mc-planet-1", TaskKind.MC, "science", ("planet",), (9,), ("realschule",),
        {"question": "Which planet is nearest the Sun?",
         "options": ["Mercury", "Venus", "Mars"], "correct": 0},
    ),
    _entry(
        "mc-planet-2", TaskKind.MC, "science", ("planet",), (10, 11, 12), ("gymnasium",),
        {"question": "Which planet is the largest one?",
         "options": ["Earth", "Saturn", "Jupiter"], "correct": 2},
    ),
    # Grammatik: what a child of that class can already do with words.
    _entry(
        "mc-verb-1", TaskKind.MC, "grammar", ("verb",), (3, 4, 5), ("mittelschule",),
        {"question": "Which word is a verb?",
         "options": ["quickly", "the House", "eat"], "correct": 2},
    ),
    _entry(
        "vocab-plural-1", TaskKind.VOCAB, "grammar", ("plural",), (5, 6, 7),
        ("mittelschule", "realschule"),
        {"question": "What is the plural of 'das House'?", "word": "die Houses",
         "answers": ["die Houses", "Houses"]},
    ),
    # History: the past a child of an upper class learns about.
    _entry(
        "mc-century-1", TaskKind.MC, "history", ("century",), (10, 11, 12),
        ("gymnasium",),
        {"question": "In which century did the First World War begin?",
         "options": ["the 18th century", "the 20th century", "the 21st century"],
         "correct": 1},
    ),
    _entry(
        "mc-club-1", TaskKind.MC, "history", ("club",), (6, 7, 8),
        ("mittelschule", "realschule"),
        {"question": "What kind of organization is FC Prussia?",
         "options": ["a school", "a soccer club", "a university"], "correct": 1},
    ),
)

CATALOG_TASKS: tuple[CatalogTask, ...] = _CATALOG
"""The catalog entries, in one fixed order -- the order they are imported in."""

_validate_catalog(CATALOG_TASKS)


def catalog_tasks() -> tuple[CatalogTask, ...]:
    """Return every catalog entry, in one fixed order."""
    return CATALOG_TASKS


def catalog_subjects() -> tuple[str, ...]:
    """Return the Fach keys the catalog groups its entries by."""
    return _SUBJECT_KEYS


def catalog_topics() -> tuple[str, ...]:
    """Return every tag the catalog entries use, in one fixed order."""
    return CATALOG_TOPICS


def catalog_for(
    grade: int | None = None,
    school_type: str | None = None,
    subject: str | None = None,
    topic: str | None = None,
    limit: int | None = None,
) -> tuple[CatalogTask, ...]:
    """
    Return the catalog entries the filters allow, in the catalog's own order.

    Every filter is optional and they are **AND-combined**: ``grade`` keeps the
    entries built for that class, ``school_type`` the ones a child of that school
    type can be taught (an entry naming no school type fits all of them),
    ``subject`` the entries of one Fach and ``topic`` the ones carrying one tag.
    A grade outside 1..12, an unknown Schulart, Fach or tag is a **ValueError**:
    the service shows that as an unsupported filter and a silent empty result
    would tell the parent nothing. ``limit`` caps the result at the first entries
    of the catalog's own order: the catalog is a tuple, never a set, so nothing
    sorts or shuffles it and the result stays deterministic.
    """
    if grade is not None:
        validate_grade(grade, "catalog_for grade")
    if school_type is not None:
        validate_school_type(school_type, "catalog_for school_type")
    if subject is not None and subject not in _SUBJECT_KEYS:
        msg = f"catalog_for: unknown subject {subject!r}, expected one of {_SUBJECT_KEYS}"
        raise ValueError(msg)
    if topic is not None and topic not in CATALOG_TOPICS:
        msg = f"catalog_for: unknown topic {topic!r}, expected one of {CATALOG_TOPICS}"
        raise ValueError(msg)
    if limit is not None and limit < 1:
        msg = f"catalog_for: the limit must be at least 1, got {limit}"
        raise ValueError(msg)
    picked = tuple(
        entry
        for entry in CATALOG_TASKS
        if (grade is None or grade in entry.grades)
        and (school_type is None or not entry.school_types or school_type in entry.school_types)
        and (subject is None or entry.subject == subject)
        and (topic is None or topic in entry.topics)
    )
    return picked if limit is None else picked[:limit]


def catalog_id(entry: CatalogTask) -> str:
    """Return the id of a catalog entry, the ``unique_id`` of its task subentry."""
    return entry.task_id

"""
The pool of the selector: the class of a task and the questions of one class.

The selector hands out two kinds of tasks: the tasks the entry
**configures** (``state.tasks``) and the **generated** math questions it makes
for the children no configured task fits. This module owns the facts that tell
the two apart and the batch that keeps the questions of a class apart:

* :func:`task_grade` reads the class of a task -- the **payload** first,
  the id ``math:g3:7-3`` second. It is the **one** implementation of
  that reading: :mod:`.selector` re-exports it, so no second copy can drift
  away from it and report a different class.
* :func:`is_generated` tells a **computation** (one question, one child) from a
  **template** (a task the entry configures, which several children may work
  on at the same time).
* :func:`grade_ok` decides whether a task reaches a child of a class: a
  **configured** task keeps the tolerance of one class, a
  **generated** task belongs to **exactly** the class it was generated for, and
  a task without any class marker reaches everybody.
* :func:`class_batch` draws the **distinct questions of one class** -- at most
  the class's capacity (:func:`.generators.math_capacity`), so a class that
  runs out of questions says so instead of handing the same sum out twice;
* :func:`questions_for` gives those questions to the children of the class:
  one question each, none of them twice;
* :func:`build_pool` assembles both halves: the tasks of the entry and the
  questions the children no configured task reaches are waiting for.

**AP78** is why the class batch exists. Before it, every child of a class
drew a batch of its own, and two batches of the same class could hold the very
same question. The selector's "used" set then skipped the duplicate and the
second child of the class got **nothing** -- not a wrong answer, but an empty
hand, which the workflow reported as a missing challenge. One batch per class
makes the duplicate impossible: the questions of a class are drawn once and are
pairwise distinct, so two children of one class never receive the
same sum.

The pool has **two layers**, and the order matters:

1. the **templates** -- the tasks the entry configures. They are *reusable*:
   several children may work on the same one at the same time, and a
   rule that names one is what unlocks a privilege.
2. the **computations** -- the generated questions. One question belongs to one
   child: the stored ones (the questions a previous round left behind) as well
   as the fresh ones of the class batch. A computation that is already on a
   child's desk stays there.

The module lives on its own because ``selector.py`` ran past the repository's
400-line budget once the class batches joined it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .generators import generate_math_batch, math_capacity
from .task_filters import filters_configured, task_allowed
from .task_sets import set_reaches
from .validation import MAX_GRADE, MIN_GRADE
from .workflow_phases import resolved_challenge_ids

if TYPE_CHECKING:
    import random
    from collections.abc import Mapping, Sequence

    from .models import Child, State, Task
    from .task_sets import TaskSet

__all__ = [
    "Pool",
    "build_pool",
    "class_batch",
    "grade_ok",
    "is_generated",
    "questions_for",
    "task_grade",
    "task_offered",
]

#: The prefix of a **generated** task id: the class is encoded in the id
#: (``math:g3:7-3``), because a generated task has no payload to name it.
_GENERATED_PREFIX = "math:g"


@dataclass(frozen=True)
class Pool:
    """
    The candidates of one allocation: the entry's own tasks and the questions.

    ``tasks`` are the **templates** the entry configures -- several children
    may work on the same one, and ``reusable`` names them for
    :func:`.selector.allocate`. ``questions`` maps a child id to the
    **computations** it may work on: the questions of its own class, each of
    them for this child alone.
    """

    tasks: tuple[Task, ...] = ()
    reusable: frozenset[str] = frozenset()
    questions: Mapping[str, tuple[Task, ...]] = field(default_factory=dict)


def _names_a_class(task: Task) -> bool:
    """Return whether the payload names a class at all (a configured task)."""
    payload_grade = task.payload.get("grade")
    return isinstance(payload_grade, int) and not isinstance(payload_grade, bool)


def _payload_grade(task: Task) -> int | None:
    """Return the class the payload names, or ``None`` if it names none."""
    payload_grade = task.payload.get("grade")
    if isinstance(payload_grade, int) and not isinstance(payload_grade, bool):
        if MIN_GRADE <= payload_grade <= MAX_GRADE:
            return payload_grade
    return None


def _id_grade(task_id: str) -> int | None:
    """Return the class the generated id names, or ``None`` if it names none."""
    if not task_id.startswith(_GENERATED_PREFIX):
        return None
    number, separator, _ = task_id[len(_GENERATED_PREFIX):].partition(":")
    if not separator or not number.isdigit():
        return None
    grade = int(number)
    if grade < MIN_GRADE or grade > MAX_GRADE:
        return None
    return grade


def task_grade(task: Task) -> int | None:
    """
    Read the school grade of a task, or ``None`` if it carries none.

    The **payload** comes first: a task the entry configures by hand
    names its class there (``{"grade": 3}``), because its id (``math-7-3``) says
    nothing about the difficulty. Only a generated math task encodes the class in
    its id (``math:g7:12/4``); other kinds carry no difficulty marker and are
    therefore grade-neutral.

    This is the **one** reading of a task's class in the whole logic layer:
    :mod:`.selector` re-exports it and :mod:`.progress` asks it, so the class
    a task carries is the same fact everywhere.
    """
    if _names_a_class(task):
        return _payload_grade(task)
    return _id_grade(task.task_id)


def is_generated(task: Task) -> bool:
    """
    Return whether the task is one **generated** computation.

    A generated task names its class in its id (``math:g3:7-3``) and carries no
    class in its payload: it is one computation, so it goes to one child at a
    time. A task the entry configures names its class in the payload and is a
    **template** -- several children may work on it at the same time.
    """
    if _names_a_class(task):
        return False
    return _id_grade(task.task_id) is not None


def grade_ok(grade: int, task: Task) -> bool:
    """
    Report whether a task reaches a child of the class ``grade``.

    Three kinds of task, three rules:

    * a **configured** task -- one whose payload names a class -- keeps the
      tolerance of **one class**. The class follows the child's streak
      and the streak is bounded to one step, so a task of the child's
      **school-year** class is always within reach: without the tolerance a
      child who answered twice in a row would lose the tasks the entry
      configures -- and with them the privileges those rules unlock. The
      rotation must not become unreachable because a child learned something.
    * a **generated** task -- one whose class is encoded in its id -- belongs to
      **exactly** the class it was generated for. The questions of a class are
      that class's own; a neighbour class does not get them.
    * a task **without** any class marker is **grade-neutral** and reaches every
      child: its difficulty is unknown, so it says nothing about the child's
      level.
    """
    task_grade_value = task_grade(task)
    if task_grade_value is None:
        return True
    if is_generated(task):
        return task_grade_value == grade
    return abs(task_grade_value - grade) <= 1


def class_batch(grade: int, count: int, source: random.Random) -> tuple[Task, ...]:
    """
    Return the **distinct** questions of one class.

    The generator promises distinct questions within a batch, so the
    children of a class never get the same sum. The batch is capped at the
    capacity of the class (:func:`.generators.math_capacity`): a class that
    offers fewer distinct questions than the children ask for is served
    honestly -- the children who get nothing are named by the caller -- and
    never with the same computation twice. The generator's own "offers only N
    distinct questions" error must not reach the user here: the class simply
    runs out.
    """
    wanted = min(count, math_capacity(grade))
    if wanted < 1:
        return ()
    return generate_math_batch(grade, wanted, source)


def questions_for(
    children: Sequence[Child],
    batch: Sequence[Task],
    per_child: int,
) -> dict[str, list[Task]]:
    """
    Give the questions of a class to the children that wait for one.

    A question goes to **one** child only (a generated task is one computation)
    and a question the child's own filters forbid is skipped
    for them. The children take turns, so a child whose filters allow little is
    served before the others have taken their share.
    """
    given: dict[str, list[Task]] = {child.child_id: [] for child in children}
    remaining = list(batch)
    for _ in range(per_child):
        for child in children:
            index = next(
                (i for i, task in enumerate(remaining) if task_allowed(child, task)),
                None,
            )
            if index is None:
                continue
            given[child.child_id].append(remaining.pop(index))
    return given


def _no_task_left(child: Child) -> str:
    """Build the AP58 message of a child whose filters leave nothing to offer."""
    allowed = child.allowed_task_ids + child.allowed_topics
    blocked = child.blocked_task_ids + child.blocked_topics
    return (
        f"generate_allocation: child {child.child_id!r} has no task left to offer: "
        f"the whitelist {allowed} names no fitting task and the blacklist {blocked} "
        "strikes the rest -- a generated task carries no topic, so only a task id whitelists one"
    )


def _class_exhausted(child: Child, grade: int, offered: int) -> str:
    """Build the message of a child whose class ran out of distinct questions."""
    return (
        f"generate_allocation: child {child.child_id!r} has no task left to offer: "
        f"the class {grade} offers only {offered} distinct questions and they are all taken"
    )


def _busy_tasks(state: State) -> frozenset[str]:
    """Return the ids of the tasks that are already on a child's desk."""
    resolved = resolved_challenge_ids(state)
    return frozenset(
        challenge.task.task_id
        for challenge in state.challenges
        if challenge.challenge_id not in resolved
    )


def _templates_for(
    state: State,
    active: Sequence[Child],
    grades: Mapping[str, int],
    templates: Sequence[Task],
    per_child: int,
) -> tuple[list[Task], list[Child]]:
    """Return the configured tasks the children get, and the children left waiting."""
    tasks: list[Task] = []
    seen: set[str] = set()
    waiting: list[Child] = []
    for child in active:
        fitting = [
            task
            for task in templates
            if task_offered(child, grades[child.child_id], task, state.task_sets)
        ]
        if fitting:
            for task in fitting[:per_child]:
                if task.task_id not in seen:
                    seen.add(task.task_id)
                    tasks.append(task)
        elif child.generate_math:
            # Nothing of the child's sets fits: math questions of its class,
            # unless the parent switched that off for this child.
            waiting.append(child)

    return tasks, waiting


def build_pool(
    state: State,
    active: Sequence[Child],
    grades: Mapping[str, int],
    source: random.Random,
    per_child: int,
) -> Pool:
    """
    Build the candidates of one allocation.

    The **tasks of the entry** come first: a child a configured task reaches
    may work on it, and several children may work on the same one. The
    **children no configured task reaches** wait for a **question of their own
    class**: the questions of a class are drawn **once** and handed out
    one by one, so two children of one class never get the same sum. A
    computation that is already on a child's desk stays there -- it is one
    sum, and a second child would work on the same question.

    A child whose filters strike every question gets the precise AP58 error
    instead of an empty card; a child whose class ran out of distinct
    questions gets the same refusal with the class named.
    """
    solved = {result.task_id for result in state.results if result.correct}
    busy = _busy_tasks(state)
    entry = [task for task in state.tasks if task.task_id not in solved]
    templates = [task for task in entry if not is_generated(task)]
    computations = [
        task
        for task in entry
        if is_generated(task) and task.task_id not in busy
    ]

    tasks, waiting = _templates_for(state, active, grades, templates, per_child)

    groups: dict[int, list[Child]] = {}
    for child in waiting:
        groups.setdefault(grades[child.child_id], []).append(child)

    questions: dict[str, tuple[Task, ...]] = {}
    for grade, group in groups.items():
        stored = [task for task in computations if task_grade(task) == grade]
        batch = class_batch(grade, len(group) * per_child, source)
        candidates = [*stored, *batch]
        given = questions_for(group, candidates, per_child)
        for child in group:
            share = given[child.child_id]
            if share:
                questions[child.child_id] = tuple(share)
                continue
            if filters_configured(child) and not any(
                task_allowed(child, task) for task in candidates
            ):
                raise ValueError(_no_task_left(child))
            raise ValueError(_class_exhausted(child, grade, len(candidates)))
    return Pool(
        tasks=tuple(tasks),
        reusable=frozenset(task.task_id for task in templates),
        questions=questions,
    )


def task_offered(child: Child, grade: int, task: Task, sets: Sequence[TaskSet]) -> bool:
    """
    Return whether the rotation may offer this task to this child (v0.16.0).

    The one rule of assignment: a configured task reaches a child through an
    **enabled set ticked for the child** -- with the class check (±1) only when
    the set says ``match_grade`` -- and never when it is one of the child's
    **exceptions**. A generated question belongs to exactly its class. An entry
    without any set keeps the old rule: every task whose class fits.
    """
    if not task_allowed(child, task):
        return False
    if is_generated(task) or not sets:
        return grade_ok(grade, task)
    return any(
        task.task_id in one.task_ids
        and set_reaches(one, child.child_id)
        and (not one.match_grade or grade_ok(grade, task))
        for one in sets
    )

"""
The query half of the built-in task catalog (**AP57**, filters of **AP58**).

``catalog.py`` owns the **data**: the records, the grouping keys and the check
that runs at import so a broken entry is a broken import. This module owns the
**question** a parent asks the catalog -- "show me the tasks of one Fach, of one
tag, of one class, of one school type" -- which is what the import action and
the child's filters need. The split is the repository's usual one (``models.py``
versus ``models_validation.py``, ``adapter_mapping`` versus ``adapter_repair``):
data and shape in one module, queries in another, so both stay under the 400-line
budget.

Everything here is deterministic: the catalog is a tuple in one fixed order, so
nothing sorts or shuffles it and a filter returns the same entries every run --
which is what keeps an import reproducible in a test.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .catalog import (
    CATALOG_TASKS,
    CATALOG_TOPICS,
    CatalogTask,
    catalog_subjects,
    school_offers_grade,
)
from .validation import validate_grade, validate_school_type

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["catalog_for", "catalog_subject_of", "task_subject_of"]

#: The Fach of every catalog task keyed by task id (the config panel groups by it).
_SUBJECT_BY_ID: dict[str, str] = {entry.task_id: entry.subject for entry in CATALOG_TASKS}


def catalog_subject_of(task_id: str) -> str | None:
    """Return the Fach of a catalog task id, ``None`` for a task not from the catalog."""
    return _SUBJECT_BY_ID.get(task_id)


def task_subject_of(task_id: str, kind: str, payload: Mapping[str, object]) -> str | None:
    """
    Return the Fach of any task: the catalog's, the task's own, or Mathematik.

    A calculation (kind ``math``) is always Mathematik -- that covers the tasks
    the generator builds at runtime (``math:g3:7-3``), which carry no ``subject``
    of their own and otherwise showed up "without Fach" on the task page.
    ``None`` means the task really has no Fach.
    """
    subject = _SUBJECT_BY_ID.get(task_id) or payload.get("subject")
    if isinstance(subject, str) and subject.strip():
        return subject.strip()
    return "math" if kind == "math" else None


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
    subjects = catalog_subjects()
    if grade is not None:
        validate_grade(grade, "catalog_for grade")
    if school_type is not None:
        validate_school_type(school_type, "catalog_for school_type")
    if subject is not None and subject not in subjects:
        msg = f"catalog_for: unknown subject {subject!r}, expected one of {subjects}"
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
        and (
            school_type is None
            or (
                school_type in entry.school_types
                if entry.school_types
                else any(
                    school_offers_grade(school_type, grade) for grade in entry.grades
                )
            )
        )
        and (subject is None or entry.subject == subject)
        and (topic is None or topic in entry.topics)
    )
    return picked if limit is None else picked[:limit]

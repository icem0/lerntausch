"""
The per-child **task filters** of LernTausch.

A child may restrict the tasks they are offered: a **whitelist** of task ids and
catalog topics, a **blacklist** of task ids and catalog topics. The four lists
are stored on the child (**Q12**: the form fills them from dropdowns, nobody
types an id) and are applied in exactly one place -- :func:`task_allowed`, which
the selector (:mod:`.selector`) asks for every candidate **before** it picks one.
The coordinator, the workflow and the catalog never filter again.

The module keeps the two halves of the feature together and apart from the two
modules that own the surrounding concern: :func:`parse_filter_list` reads what
the **config subentry** submitted, :func:`task_allowed` decides for a **task**.
Both are pure: no randomness, no state, so a filter is a fact a test can pin.

The documented limit: a **topic** belongs to the **catalog**, so it is looked up
by task id (:func:`.catalog.catalog_topics_of`). A task a parent wrote by hand --
and a **generated** fallback task -- has no topic at all and is therefore only
filterable by **task id**.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .catalog import catalog_topics_of
from .json_helpers import _require_unique
from .task_sets import set_allows
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .models import Child, Task
    from .task_sets import TaskSet

__all__ = ["filter_lists", "filters_configured", "parse_filter_list", "task_allowed"]


def parse_filter_list(value: object, label: str) -> tuple[str, ...] | None:
    """
    Return one configured filter list as a unique tuple, ``None`` when absent.

    ``None`` means "the subentry says nothing about this filter", which is not the
    same answer as an **empty** list: an empty list is real input -- a user who
    deselected everything -- and means "this filter restricts nothing". Keeping
    the two apart is what lets a document from before **AP58** keep its filters
    across a reload while a reconfigured child can switch one off.

    Duplicate names are rejected: they restrict nothing beyond naming the task
    once, and a list the form cannot read back is a setting the parent cannot fix.
    """
    if value is None:
        return None
    if not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list of task ids or topics, got {type(value).__name__}"
        raise ValueError(msg)
    names = tuple(
        validate_text(item.strip() if isinstance(item, str) else item, f"{label}[{index}]")
        for index, item in enumerate(value)
    )
    _require_unique(label, names)
    return names


def filter_lists(child: Child) -> tuple[tuple[str, ...], ...]:
    """Return the four filter lists of a child, whitelist first."""
    return (
        child.allowed_task_ids,
        child.allowed_topics,
        child.blocked_task_ids,
        child.blocked_topics,
    )


def filters_configured(child: Child) -> bool:
    """Return whether a child names any of the four task filters at all."""
    return any(filter_lists(child))


def task_allowed(child: Child, task: Task, sets: Sequence[TaskSet] = ()) -> bool:
    """
    Return whether the **task sets** and the **filters** of the child leave this task.

    The task sets come first (:func:`.task_sets.set_allows`): a task that belongs
    to sets reaches only the children one of its enabled sets is assigned to.

    The order is **Q17** of ``docs/WORKINGPLAN.md`` §13 and reads off the two
    dropdowns: a **non-empty whitelist** restricts first -- the task must be named
    by ``allowed_task_ids`` **or** carry one of ``allowed_topics`` -- and the
    **blacklist** removes afterwards, so a blacklisted task is out even when the
    whitelist allowed it. An empty whitelist restricts nothing, which is what keeps
    a child without filters behaving exactly as before.

    A **topic** is a fact of the catalog, so it is looked up by task id
    (:func:`catalog_topics_of`): a task imported from the catalog is an ordinary
    task subentry again and is recognisable by its id. A task a parent wrote by
    hand has no topic and a **generated** task has none either -- both are only
    filterable by **task id**, which is why a whitelist of topics does not bring
    generated tasks back. That limit is documented here and in the working plan.
    """
    if not set_allows(sets, child.child_id, task.task_id):
        return False
    topics = catalog_topics_of(task.task_id)
    allowed_ids, allowed_topics, blocked_ids, blocked_topics = filter_lists(child)
    if allowed_ids or allowed_topics:
        named = task.task_id in allowed_ids
        tagged = any(topic in allowed_topics for topic in topics)
        if not (named or tagged):
            return False
    if task.task_id in blocked_ids:
        return False
    return not any(topic in blocked_topics for topic in topics)

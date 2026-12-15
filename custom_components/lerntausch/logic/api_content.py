"""
The **content** half of the logic package's public API (AP03 through AP05).

What a challenge can be: the catalog of the **AP57** tasks with its queries and
the German topic labels, the answer checkers of AP03, the math generators of
AP04 with their capacity, the selector of AP05 with the per-child task filters
of **AP58** and the adaptive grading next to it.

The names live here so that :mod:`custom_components.lerntausch.logic` -- the
public API of the logic layer -- stays a thin facade; a caller still imports
them from the package alone.
"""

from __future__ import annotations

from .catalog import (
    CATALOG_SUBJECTS,
    CATALOG_TASKS,
    CATALOG_TOPICS,
    CatalogSubject,
    CatalogTask,
    catalog_id,
    catalog_subjects,
    catalog_tasks,
    catalog_topics,
    catalog_topics_of,
    task_from_catalog,
)
from .catalog_query import catalog_for
from .catalog_topic_labels import catalog_topic_label, catalog_topic_options
from .checkers import (
    MATH_TOLERANCE,
    CheckResult,
    check,
    check_math,
    check_mc,
    check_vocab,
)
from .generators import (
    MAX_TABLE,
    MIN_TABLE,
    MathDifficulty,
    generate_math_batch,
    generate_math_task,
    math_capacity,
    math_difficulty,
    seeded_random,
)
from .selector import (
    ADAPTIVE_STREAK,
    Assignment,
    allocate,
    eligible_children,
    generate_allocation,
    grade_matches,
    next_grade,
    offered_task_ids,
    results_for_child,
    task_grade,
)
from .selector_pool import task_offered
from .task_filters import filter_lists, filters_configured, parse_filter_list, task_allowed
from .task_sets import (
    TASK_SET_SUBENTRY_TYPE,
    TaskSet,
    normalise_task_set_data,
    reconcile_task_sets,
    set_id_for_name,
    set_reaches,
    sets_of_task,
    task_set_from_subentry,
    task_set_to_subentry,
    task_sets_from_subentries,
)

__all__ = [
    "ADAPTIVE_STREAK",
    "CATALOG_SUBJECTS",
    "CATALOG_TASKS",
    "CATALOG_TOPICS",
    "MATH_TOLERANCE",
    "MAX_TABLE",
    "MIN_TABLE",
    "TASK_SET_SUBENTRY_TYPE",
    "Assignment",
    "CatalogSubject",
    "CatalogTask",
    "CheckResult",
    "MathDifficulty",
    "TaskSet",
    "allocate",
    "catalog_for",
    "catalog_id",
    "catalog_subjects",
    "catalog_tasks",
    "catalog_topic_label",
    "catalog_topic_options",
    "catalog_topics",
    "catalog_topics_of",
    "check",
    "check_math",
    "check_mc",
    "check_vocab",
    "eligible_children",
    "filter_lists",
    "filters_configured",
    "generate_allocation",
    "generate_math_batch",
    "generate_math_task",
    "grade_matches",
    "math_capacity",
    "math_difficulty",
    "next_grade",
    "normalise_task_set_data",
    "offered_task_ids",
    "parse_filter_list",
    "reconcile_task_sets",
    "results_for_child",
    "seeded_random",
    "set_reaches",
    "set_id_for_name",
    "sets_of_task",
    "task_allowed",
    "task_grade",
    "task_offered",
    "task_from_catalog",
    "task_set_from_subentry",
    "task_set_to_subentry",
    "task_sets_from_subentries",
]

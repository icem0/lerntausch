"""
Shape, builders and reconciliation of the child config subentries (AP15).

**Q3** of ``docs/WORKINGPLAN.md`` §6 makes a child's *config subentry* the source of
truth for what a parent configures about that child, while the ``State`` document keeps
the runtime data (open challenges, history, lockouts). This module owns that shape --
the key names, the plain-callable validators that turn submitted form input into the
mapping core stores as ``ConfigSubentry.data``, the two-way conversion to the AP02
``Child`` model and the reconciliation of subentries against a stored ``State`` -- so
``config_flow.py`` and ``coordinator.py`` stay thin transports (rule 1 and rule 5 in
``docs/WORKINGPLAN.md`` §5).

The module is Home-Assistant-free: a subentry is handled as the ``(unique_id, data)``
pair the flow and the coordinator read through core's public ``ConfigSubentry``
attributes (``docs/config_ui.md`` §2), never as a core object.

What one child subentry configures (``docs/config_ui.md`` §3):

* ``name`` -- required, trimmed, non-empty.
* ``grade`` -- optional school grade (1..12). Absent means "not named by config",
  which is what keeps a grade changed at runtime through
  ``lerntausch_set_child_grade`` alive across a reload; an explicitly configured
  grade still wins (config is the source of truth).
* ``privileges`` -- optional tuple of privilege ids. Reconciled with the stored
  document by *union*: the configured ones first, then whatever the workflow already
  unlocked for that child (``logic/workflow.py`` appends to ``Child.privileges``).
* ``ha_user_id`` -- optional account link of AP13's rights model; config wins over a
  link that is already stored.
* ``pin`` -- reserved placeholder only. It is accepted and kept in the subentry data,
  never read here and never part of the rights model: the PIN is a card-level gate,
  not a websocket identity (``docs/config_ui.md`` §5), and rights stay AP13's.
* ``allowed_task_ids``/``allowed_topics`` and ``blocked_task_ids``/``blocked_topics``
  -- **AP58** (**Q17** of ``docs/WORKINGPLAN.md`` §13): the per-child task filters.
  A non-empty whitelist restricts, the blacklist removes afterwards, and the order
  is applied in :mod:`custom_components.lerntausch.logic.selector`, the only place
  that picks a task. They are **not** person data, so the form draws them as their
  own block of multiple dropdowns -- never as typed ids (**Q12**).

The subentry's ``unique_id`` **is** the ``Child.child_id``: the add step derives it
from the name (``child_id_for``) and core stores it on the subentry, so duplicate ids
and duplicate account links are rejected here rather than in the flow.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING

from ..const import MIN_GRADE
from .catalog import catalog_topics
from .json_helpers import _as_mapping, _require_unique
from .models import Child, State
from .models_validation import validate_child, validate_state
from .school import class_for_birth_year
from .task_filters import filter_lists, parse_filter_list
from .validation import (
    validate_birth_year,
    validate_optional_text,
    validate_school_type,
    validate_text,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

CHILD_SUBENTRY_TYPE = "child"
CHILD_ID_KEY = "child_id"
NAME_KEY = "name"
GRADE_KEY = "grade"
PRIVILEGES_KEY = "privileges"
HA_USER_ID_KEY = "ha_user_id"
PIN_KEY = "pin"
BIRTH_YEAR_KEY = "birth_year"
SCHOOL_TYPE_KEY = "school_type"
ALLOWED_TASK_IDS_KEY = "allowed_task_ids"
ALLOWED_TOPICS_KEY = "allowed_topics"
BLOCKED_TASK_IDS_KEY = "blocked_task_ids"
BLOCKED_TOPICS_KEY = "blocked_topics"
#: **AP58** (**Q17**): the filter keys of a child subentry, whitelist first.
FILTER_KEYS: tuple[str, ...] = (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
)

# **Q13** of ``docs/WORKINGPLAN.md`` §6: the child subentry carries the
# **person's** data -- the account, the birth year and the school type. The
# class (``grade``) is *derived* from the birth year (``logic/school.py``), so it
# is not configured here any more, and the privileges are runtime data the
# workflow unlocks (the rules name them), not a form field. The PIN is gone:
# the card gate is not a right and belongs to the frontend, not to the model.
#
# **AP58** (**Q17** of §13) adds the four **task filters** of a child. They are
# not person data -- they say which tasks the child may work on -- so the form
# draws them as a clearly separated second block of multiple dropdowns, never
# as typed ids (**Q12**).
CHILD_DATA_KEYS: tuple[str, ...] = (
    NAME_KEY,
    HA_USER_ID_KEY,
    BIRTH_YEAR_KEY,
    SCHOOL_TYPE_KEY,
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
)
CHILD_REQUIRED_KEYS: tuple[str, ...] = (NAME_KEY,)

__all__ = [
    "ALLOWED_TASK_IDS_KEY",
    "ALLOWED_TOPICS_KEY",
    "BIRTH_YEAR_KEY",
    "BLOCKED_TASK_IDS_KEY",
    "BLOCKED_TOPICS_KEY",
    "CHILD_DATA_KEYS",
    "CHILD_ID_KEY",
    "CHILD_REQUIRED_KEYS",
    "FILTER_KEYS",
    "CHILD_SUBENTRY_TYPE",
    "GRADE_KEY",
    "HA_USER_ID_KEY",
    "NAME_KEY",
    "PIN_KEY",
    "PRIVILEGES_KEY",
    "SCHOOL_TYPE_KEY",
    "child_from_subentry",
    "child_id_for",
    "child_id_from_name",
    "children_from_subentries",
    "child_to_subentry",
    "normalise_child_data",
    "reconcile_children",
]


def _trimmed(value: object, label: str) -> str:
    """Return a submitted text value trimmed, rejecting a non-string or a blank one."""
    if isinstance(value, str):
        return validate_text(value.strip(), label)
    return validate_text(value, label)


def child_id_from_name(name: object, label: str = CHILD_ID_KEY) -> str:
    """Return the slug of a child name: lowercased letters/digits joined by dashes."""
    text = _trimmed(name, label)
    slug = "".join(char.lower() if char.isalnum() else "-" for char in text)
    while "--" in slug:
        slug = slug.replace("--", "-")
    slug = slug.strip("-")
    if not slug:
        msg = f"{label}: a name without letters or digits gives no child id, got {text!r}"
        raise ValueError(msg)
    return slug


def child_id_for(submitted: object, name: object) -> str:
    """Return the ``unique_id`` a child subentry gets: an explicit id wins, else a slug."""
    if submitted is not None:
        return _trimmed(submitted, CHILD_ID_KEY)
    return child_id_from_name(name, CHILD_ID_KEY)


def _privileges(value: object, label: str = PRIVILEGES_KEY) -> tuple[str, ...]:
    """Return privilege ids as a unique tuple, keeping the configured order."""
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        msg = f"{label}: expected a list of privileges, got {type(value).__name__}"
        raise ValueError(msg)
    names = tuple(_trimmed(item, f"{label}[{index}]") for index, item in enumerate(value))
    _require_unique(label, names)
    return names


def _optional_name(value: object, label: str) -> str | None:
    """Return a trimmed optional text value, ``None`` for an absent one."""
    if value is None:
        return None
    return validate_optional_text(_trimmed(value, label), label)


def _child_config(
    value: object,
) -> tuple[str, str | None, int | None, str | None, dict[str, tuple[str, ...] | None]]:
    """
    Return the validated ``(name, ha_user_id, birth_year, school_type, filters)``.

    The first four are the **person's** data (**Q13**). The fifth holds the
    **filters** of **AP58** (**Q17**): each of the four lists is a tuple or
    ``None`` when the subentry stays silent about it -- an empty tuple means
    "restricts nothing", which is a different answer and must survive a reload.
    """
    mapping = _as_mapping(value, "child subentry")
    missing = [key for key in CHILD_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"child subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in CHILD_DATA_KEYS)
    if unknown:
        msg = f"child subentry: unknown keys {unknown}"
        raise ValueError(msg)
    birth_year = mapping.get(BIRTH_YEAR_KEY)
    school_type = mapping.get(SCHOOL_TYPE_KEY)
    return (
        _trimmed(mapping[NAME_KEY], NAME_KEY),
        _optional_name(mapping.get(HA_USER_ID_KEY), HA_USER_ID_KEY),
        validate_birth_year(birth_year, BIRTH_YEAR_KEY) if birth_year is not None else None,
        validate_school_type(school_type, SCHOOL_TYPE_KEY) if school_type is not None else None,
        {key: parse_filter_list(mapping.get(key), key) for key in FILTER_KEYS},
    )


def normalise_child_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one child subentry.

    ``ha_user_id``/``birth_year``/``school_type`` stay ``None`` when the form
    leaves them out. An unknown key is rejected, so a typo in the child form
    cannot invent config data the reconciliation does not know about.
    """
    name, ha_user_id, birth_year, school_type, filters = _child_config(value)
    data: dict[str, object] = {
        NAME_KEY: name,
        HA_USER_ID_KEY: ha_user_id,
        BIRTH_YEAR_KEY: birth_year,
        SCHOOL_TYPE_KEY: school_type,
    }
    # **AP58** (**Q17**): a filter the subentry **named** is kept as it stands --
    # an empty tuple means "restricts nothing" and has to survive a reload. A
    # filter it says nothing about is left **out**, which is the one shape a
    # document from before AP58 has and keeps the data of an unfiltered child
    # exactly as it was.
    data.update({key: names for key, names in filters.items() if names is not None})
    return data


def child_from_subentry(
    child_id: object,
    data: object,
    runtime: Child | None = None,
) -> Child:
    """
    Build a validated ``Child`` from one subentry, keeping the stored runtime data.

    ``runtime`` is the ``Child`` the same ``child_id`` had in the loaded document, or
    ``None`` for a newly added child. The **person's** data comes from the subentry
    (**Q13**): the account, the birth year and the school type. The **class** is
    derived from the birth year (``logic/school.py``) -- it is no longer a field of
    the form -- and the privileges and the lockout are runtime data, so they always
    come from the stored child.
    """
    identifier = validate_text(child_id, "child subentry unique_id")
    name, ha_user_id, birth_year, school_type, filters = _child_config(data)
    if ha_user_id is None and runtime is not None:
        ha_user_id = runtime.ha_user_id
    if birth_year is None and runtime is not None:
        birth_year = runtime.birth_year
    if school_type is None and runtime is not None:
        school_type = runtime.school_type
    # **AP58** (**Q17**): a filter the subentry names **wins** over the stored
    # one -- the subentry is the source of truth (**Q3**). A subentry that says
    # nothing keeps the stored list, which is what lets a document from before
    # AP58 keep its filters after a reload.
    resolved = {
        key: (
            value
            if value is not None
            else (getattr(runtime, key) if runtime is not None else ())
        )
        for key, value in filters.items()
    }
    # **AP58** (**Q17**): a **topic** is a fact of the catalog, so a topic name the
    # catalog does not use is a typo the parent cannot read off the form any more,
    # and a filter naming one would silently restrict nothing. A **task id** gets
    # no such check: hand-made tasks are legitimate and have no topic at all.
    known = catalog_topics()
    for key in (ALLOWED_TOPICS_KEY, BLOCKED_TOPICS_KEY):
        for topic in resolved[key]:
            if topic not in known:
                msg = (
                    f"{key}: unknown topic {topic!r} of child {identifier!r}, "
                    f"expected one of {known}"
                )
                raise ValueError(msg)
    grade = (
        class_for_birth_year(birth_year, date.today())
        if birth_year is not None
        else (runtime.grade if runtime is not None else MIN_GRADE)
    )
    child = Child(
        child_id=identifier,
        name=name,
        grade=grade,
        privileges=runtime.privileges if runtime is not None else (),
        ha_user_id=ha_user_id,
        locked_until=runtime.locked_until if runtime is not None else None,
        birth_year=birth_year,
        school_type=school_type,
        lockout_count=runtime.lockout_count if runtime is not None else 0,
        streak=runtime.streak if runtime is not None else 0,
        allowed_task_ids=resolved[ALLOWED_TASK_IDS_KEY],
        allowed_topics=resolved[ALLOWED_TOPICS_KEY],
        blocked_task_ids=resolved[BLOCKED_TASK_IDS_KEY],
        blocked_topics=resolved[BLOCKED_TOPICS_KEY],
    )
    validate_child(child)
    return child


def children_from_subentries(
    pairs: Iterable[tuple[object, object]],
    state: State | None = None,
) -> tuple[Child, ...]:
    """
    Build every configured child from ``(unique_id, data)`` pairs, in subentry order.

    ``state`` only supplies the runtime data of children that are still configured.
    Duplicate child ids and duplicate account links are rejected here: the add step
    must not be able to enroll the same child twice, and AP13 resolves a child role
    through ``Child.ha_user_id``, which has to stay unique.
    """
    runtime = {child.child_id: child for child in (state.children if state else ())}
    children: list[Child] = []
    for child_id, data in pairs:
        identifier = validate_text(child_id, "child subentry unique_id")
        children.append(child_from_subentry(identifier, data, runtime.get(identifier)))
    _require_unique("child subentry unique_id", tuple(child.child_id for child in children))
    linked = tuple(child.ha_user_id for child in children if child.ha_user_id is not None)
    _require_unique("child subentry ha_user_id", linked)
    return tuple(children)


def child_to_subentry(child: Child) -> dict[str, object]:
    """
    Return the config data the child subentry of ``child`` should carry.

    The reverse of :func:`child_from_subentry`: every field it names is stored in the
    subentry, so re-reading it yields the same child again (apart from the class,
    which is derived from the birth year, and the privileges and the lockout, which
    are runtime data).
    """
    return {
        NAME_KEY: child.name,
        HA_USER_ID_KEY: child.ha_user_id,
        BIRTH_YEAR_KEY: child.birth_year,
        SCHOOL_TYPE_KEY: child.school_type,
        # **AP58** (**Q17**): a filter list is written back only when it does
        # something -- an empty one restricts nothing, so leaving it out keeps
        # the subentry of an unfiltered child byte-identical to the old shape.
        **{
            key: names
            for key, names in zip(FILTER_KEYS, filter_lists(child), strict=True)
            if names
        },
    }


def reconcile_children(state: State, children: tuple[Child, ...]) -> tuple[State, tuple[str, ...]]:
    """
    Replace the state's children with the configured ones, pruning orphaned runtime.

    Rule 5 of ``docs/WORKINGPLAN.md`` §5: a ``State`` child without a matching
    subentry is *dropped*, not kept alive. Its open challenges and recorded results
    would otherwise reference an unknown child and fail ``validate_state``, so they
    are pruned together with it and reported as a repair note -- the same named-invariant
    summary shape ``adapter_repair.py`` returns for ``lerntausch_repair_state``.
    """
    keep = {child.child_id for child in children}
    issues: list[str] = []
    dropped = sorted(child.child_id for child in state.children if child.child_id not in keep)
    if dropped:
        issues.append(f"state_children_without_subentry: {dropped}")
    challenges = tuple(
        challenge for challenge in state.challenges if challenge.child_id in keep
    )
    results = tuple(result for result in state.results if result.child_id in keep)
    lost_challenges = len(state.challenges) - len(challenges)
    lost_results = len(state.results) - len(results)
    if lost_challenges or lost_results:
        issues.append(
            f"pruned_runtime_of_dropped_children: {lost_challenges} challenges, "
            f"{lost_results} results"
        )
    reconciled = replace(
        state,
        children=children,
        challenges=challenges,
        results=results,
    )
    validate_state(reconciled)
    return reconciled, tuple(issues)

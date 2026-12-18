"""
Shape, builders and reconciliation of the child config subentries.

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
* ``grade`` and ``grade_school_year`` -- the class (1..12) the parent set and the
  school year that class belongs to: its **anchor**. From the anchor the class
  counts up every 1 September (``logic/school.py``), so one setting follows the
  child as long as they are at school. A child whose settings name no class gets
  it from the ``birth_year`` -- the older way, and what an entry configured
  before v0.27.0 reads.
* ``ha_user_id`` -- optional account link of AP13's rights model; config wins
  over a link that is already stored. The privileges, the lockout and the PIN
  are no fields: they are runtime data or the frontend's card gate.
* ``allowed_task_ids``/``allowed_topics`` and ``blocked_task_ids``/``blocked_topics``
  -- **AP58**: the per-child task filters.
  A non-empty whitelist restricts, the blacklist removes afterwards, and the order
  is applied in :mod:`custom_components.lerntausch.logic.selector`, the only place
  that picks a task. They are **not** person data, so the form draws them as their
  own block of multiple dropdowns -- never as typed ids.

The subentry's ``unique_id`` **is** the ``Child.child_id``: the add step derives it
from the name (``child_id_for``) and core stores it on the subentry, so duplicate ids
and duplicate account links are rejected here rather than in the flow.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from ..const import MIN_GRADE
from .catalog import catalog_topics
from .json_helpers import _as_mapping, _require_unique
from .models import Child, State
from .models_validation import validate_child
from .school import configured_class, effective_grade, school_year_start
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
#: The school year a configured class belongs to: its anchor (v0.27.0).
GRADE_SCHOOL_YEAR_KEY = "grade_school_year"
PRIVILEGES_KEY = "privileges"
HA_USER_ID_KEY = "ha_user_id"
PIN_KEY = "pin"
BIRTH_YEAR_KEY = "birth_year"
SCHOOL_TYPE_KEY = "school_type"
ALLOWED_TASK_IDS_KEY = "allowed_task_ids"
ALLOWED_TOPICS_KEY = "allowed_topics"
BLOCKED_TASK_IDS_KEY = "blocked_task_ids"
BLOCKED_TOPICS_KEY = "blocked_topics"
GENERATE_MATH_KEY = "generate_math"
#: The filter keys of a child subentry, whitelist first.
FILTER_KEYS: tuple[str, ...] = (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
)

# **Q13** of ``docs/WORKINGPLAN.md`` §6: the child subentry carries the
# **person's** data -- the account, the class and its anchor school year, the
# birth year and the school type. Since v0.27.0 the class is **configured** and
# counts up every 1 September (``logic/school.py``); the birth year is the older
# way of naming one, used only when the settings leave the class empty.
#
# **AP58** adds the four **task filters** of a child. They are not person data
# -- they say which tasks the child may work on -- so the form draws them as a
# clearly separated second block of multiple dropdowns, never as typed ids.
CHILD_DATA_KEYS: tuple[str, ...] = (
    NAME_KEY,
    HA_USER_ID_KEY,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    BIRTH_YEAR_KEY,
    SCHOOL_TYPE_KEY,
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    GENERATE_MATH_KEY,
)
CHILD_REQUIRED_KEYS: tuple[str, ...] = (NAME_KEY,)

__all__ = [
    "ALLOWED_TASK_IDS_KEY",
    "ALLOWED_TOPICS_KEY",
    "BIRTH_YEAR_KEY",
    "BLOCKED_TASK_IDS_KEY",
    "BLOCKED_TOPICS_KEY",
    "GENERATE_MATH_KEY",
    "CHILD_DATA_KEYS",
    "CHILD_ID_KEY",
    "CHILD_REQUIRED_KEYS",
    "FILTER_KEYS",
    "CHILD_SUBENTRY_TYPE",
    "GRADE_KEY",
    "GRADE_SCHOOL_YEAR_KEY",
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

    The first four are the **person's** data. The fifth holds the
    **filters** of **AP58**: each of the four lists is a tuple or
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


def _class_config(value: object) -> tuple[int | None, int | None]:
    """Return the validated ``(grade, grade_school_year)`` of one child subentry."""
    mapping = _as_mapping(value, "child subentry")
    return configured_class(
        mapping.get(GRADE_KEY),
        mapping.get(GRADE_SCHOOL_YEAR_KEY),
        date.today(),
    )


def normalise_child_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one child subentry.

    ``ha_user_id``/``birth_year``/``school_type`` stay ``None`` when the form
    leaves them out; a class a form leaves out stays out altogether -- the
    subentry says nothing about the class and the birth year gives it. An
    unknown key is rejected, so a typo cannot invent config data the
    reconciliation does not know about.
    """
    name, ha_user_id, birth_year, school_type, filters = _child_config(value)
    data: dict[str, object] = {
        NAME_KEY: name,
        HA_USER_ID_KEY: ha_user_id,
        BIRTH_YEAR_KEY: birth_year,
        SCHOOL_TYPE_KEY: school_type,
    }
    grade, anchor = _class_config(value)
    if grade is not None:
        data[GRADE_KEY] = grade
        data[GRADE_SCHOOL_YEAR_KEY] = anchor
    # A named filter is kept (empty = restricts nothing); an unnamed one stays out.
    data.update({key: names for key, names in filters.items() if names is not None})
    if GENERATE_MATH_KEY in _as_mapping(value, "child subentry"):
        data[GENERATE_MATH_KEY] = _generate_math(value, True)
    return data


def _generate_math(data: object, default: bool) -> bool:
    """Return the child's switch for generated math questions (v0.16.0)."""
    value = _as_mapping(data, "child subentry").get(GENERATE_MATH_KEY, default)
    if not isinstance(value, bool):
        msg = f"{GENERATE_MATH_KEY}: expected true or false, got {value!r}"
        raise ValueError(msg)
    return value


def child_from_subentry(
    child_id: object,
    data: object,
    runtime: Child | None = None,
) -> Child:
    """
    Build a validated ``Child`` from one subentry, keeping the stored runtime data.

    ``runtime`` is the ``Child`` the same ``child_id`` had in the loaded document, or
    ``None`` for a newly added child. The **person's** data -- the account, the
    class and its anchor school year, the birth year and the school type -- comes
    from the subentry; the class counts up since its anchor (``logic/school.py``)
    and falls back to the birth year and then to the class the stored child
    carries. The anchor stays with the model: it is config, never stored in the
    state document. The privileges, the lockout and the score are runtime data.
    """
    identifier = validate_text(child_id, "child subentry unique_id")
    name, ha_user_id, birth_year, school_type, filters = _child_config(data)
    if ha_user_id is None and runtime is not None:
        ha_user_id = runtime.ha_user_id
    if birth_year is None and runtime is not None:
        birth_year = runtime.birth_year
    if school_type is None and runtime is not None:
        school_type = runtime.school_type
    # A filter the subentry names wins; one it says nothing about keeps the stored list.
    resolved = {
        key: (
            value
            if value is not None
            else (getattr(runtime, key) if runtime is not None else ())
        )
        for key, value in filters.items()
    }
    # A topic the catalog does not use would silently restrict nothing: refused.
    known = catalog_topics()
    for key in (ALLOWED_TOPICS_KEY, BLOCKED_TOPICS_KEY):
        for topic in resolved[key]:
            if topic not in known:
                msg = (
                    f"{key}: unknown topic {topic!r} of child {identifier!r}, "
                    f"expected one of {known}"
                )
                raise ValueError(msg)
    # The configured class counts up; else the birth year; else the state's.
    configured, anchor = _class_config(data)
    stored = runtime.grade if runtime is not None else MIN_GRADE
    grade = effective_grade(configured, anchor, birth_year, stored, date.today())
    child = Child(
        child_id=identifier,
        name=name,
        grade=grade,
        privileges=runtime.privileges if runtime is not None else (),
        ha_user_id=ha_user_id,
        locked_until=runtime.locked_until if runtime is not None else None,
        birth_year=birth_year,
        school_type=school_type,
        grade_school_year=anchor,
        lockout_count=runtime.lockout_count if runtime is not None else 0,
        streak=runtime.streak if runtime is not None else 0,
        # **The gamification of AP86 is runtime data** -- like the privileges
        # and the lockout: the subentry configures the *person*, the score
        # belongs to the child. Without these six lines the score would be
        # gone after every restart of Home Assistant.
        points=runtime.points if runtime is not None else 0,
        total_solved=runtime.total_solved if runtime is not None else 0,
        total_correct=runtime.total_correct if runtime is not None else 0,
        day_streak=runtime.day_streak if runtime is not None else 0,
        last_active_day=runtime.last_active_day if runtime is not None else None,
        badges=runtime.badges if runtime is not None else (),
        allowed_task_ids=resolved[ALLOWED_TASK_IDS_KEY],
        allowed_topics=resolved[ALLOWED_TOPICS_KEY],
        blocked_task_ids=resolved[BLOCKED_TASK_IDS_KEY],
        blocked_topics=resolved[BLOCKED_TOPICS_KEY],
        generate_math=_generate_math(data, runtime.generate_math if runtime else True),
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
    subentry, so re-reading it yields the same child again (apart from the privileges
    and the lockout, which are runtime data). The class is written back together
    with its anchor school year, so a configured class keeps counting up from the
    school year it was set for and not from the one it is read in.
    """
    return {
        NAME_KEY: child.name,
        HA_USER_ID_KEY: child.ha_user_id,
        BIRTH_YEAR_KEY: child.birth_year,
        SCHOOL_TYPE_KEY: child.school_type,
        # Only a class that was configured -- not one that was only ever derived
        # from the birth year -- is written back. The class that is written is the
        # one the child is in today, so its anchor is the school year that runs
        # today: re-reading the subentry derives the same class again and counts
        # it up in the next one.
        **(
            {
                GRADE_KEY: child.grade,
                GRADE_SCHOOL_YEAR_KEY: school_year_start(date.today()),
            }
            if child.grade_school_year is not None
            else {}
        ),
        # Only a filter list that restricts something is written back.
        **{
            key: names
            for key, names in zip(FILTER_KEYS, filter_lists(child), strict=True)
            if names
        },
        **({GENERATE_MATH_KEY: False} if not child.generate_math else {}),
    }

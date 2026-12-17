"""The migrations of v0.17.0 and v0.20.0: rules and legacy exercises."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .config_import import SubentryWriter
from .content_store import all_unique_ids, subentries_of
from .logic import CHILD_SUBENTRY_TYPE, RULE_SUBENTRY_TYPE, TASK_SUBENTRY_TYPE
from .logic.assignments import (
    ASSIGNMENT_SUBENTRY_TYPE,
    DEFAULT_PASS_GRADE,
    assignment_id_for,
    normalise_assignment_data,
)
from .logic.exercises import (
    EXERCISE_SUBENTRY_TYPE,
    MAX_EXERCISE_COUNT,
    exercise_id_for_name,
    normalise_exercise_data,
)
from .logic.grades import grade_for
from .reward_links import write_reward_def

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["REWARD_VERSION", "REWARD_VERSION_KEY", "exercise_of_rule", "migrate_rewards"]

REWARD_VERSION_KEY = "reward_version"
REWARD_VERSION = 3
#: The legacy exercise fields of v0.17 that moved onto an assignment.
_LEGACY = ("required", "reward", "all_children", "child_ids", "start_date", "end_date")


def exercise_of_rule(rule: Mapping[str, object], tasks: set[str]) -> dict[str, object] | None:
    """Return the exercise data a rule becomes, ``None`` when none of its tasks is left."""
    raw = rule.get("task_ids")
    task_ids = [str(one) for one in raw if str(one) in tasks] if isinstance(raw, list) else []
    if not task_ids:
        return None
    task_ids = task_ids[:MAX_EXERCISE_COUNT]
    attempts, window = rule.get("max_attempts"), rule.get("expiry_minutes")
    return normalise_exercise_data(
        {
            "name": str(rule.get("privilege") or "Belohnung"),
            "source": "tasks",
            "task_ids": task_ids,
            "count": len(task_ids),
            "repeat": "again",
            "require_approval": rule.get("require_approval") is True,
            "max_attempts": attempts if isinstance(attempts, int) and 1 <= attempts <= 20 else None,
            "expiry_minutes": window if isinstance(window, int) and 1 <= window <= 10080 else None,
        }
    )


def _child_ids(entry: ConfigEntry) -> list[str]:
    """Return the children the entry configures (subentries, else the seeded names)."""
    ids = [str(one.unique_id) for one in subentries_of(entry, CHILD_SUBENTRY_TYPE)]
    if ids:
        return ids
    raw = entry.data.get("children", []) if isinstance(entry.data, Mapping) else []
    if not isinstance(raw, list):
        return []
    return [f"c{i}" for i, name in enumerate(raw) if isinstance(name, str) and name.strip()]


def _add_assignment(
    writer: SubentryWriter,
    entry: ConfigEntry,
    exercise_id: str,
    child_id: str,
    fields: Mapping[str, object],
    taken: list[str],
) -> None:
    """Write one migrated assignment (unique id derived from exercise and child)."""
    assignment_id = assignment_id_for(exercise_id, child_id, taken)
    taken.append(assignment_id)
    try:
        data = normalise_assignment_data(
            {
                "exercise_id": exercise_id,
                "child_id": child_id,
                "reward": fields.get("reward") or "",
                "pass_grade": fields.get("pass_grade", DEFAULT_PASS_GRADE),
                "start_date": fields.get("start_date") or "",
                "end_date": fields.get("end_date") or "",
                "enabled": True,
            }
        )
    except ValueError:
        return
    title = f"{child_id} – {exercise_id}"
    writer.write(ASSIGNMENT_SUBENTRY_TYPE, assignment_id, data, title)


def _assign_legacy_exercise(
    writer: SubentryWriter,
    entry: ConfigEntry,
    exercise_id: str,
    data: Mapping[str, object],
    children: list[str],
    taken: list[str],
) -> None:
    """Rewrite a legacy exercise without its old fields and write its assignments."""
    try:
        clean = normalise_exercise_data(dict(data))
    except ValueError:
        clean = None
    if clean is not None:
        title = str(clean.get("name") or exercise_id)
        writer.write(EXERCISE_SUBENTRY_TYPE, exercise_id, clean, title)
    all_children = data.get("all_children") is True
    raw = data.get("child_ids")
    named = [str(one) for one in raw] if isinstance(raw, list) else []
    targets = children if all_children else [one for one in named if one in children]
    if not targets:
        return
    count = data.get("count")
    required = data.get("required")
    pass_grade = DEFAULT_PASS_GRADE
    if isinstance(count, int) and isinstance(required, int) and count > 0:
        grade = grade_for(min(max(required, 0), count), count)
        pass_grade = grade if grade is not None else DEFAULT_PASS_GRADE
    fields = {
        "reward": data.get("reward") or "",
        "pass_grade": pass_grade,
        "start_date": data.get("start_date") or "",
        "end_date": data.get("end_date") or "",
    }
    for child_id in targets:
        _add_assignment(writer, entry, exercise_id, child_id, fields, taken)


def migrate_rewards(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Turn rules and legacy exercises into rewards, exercises, assignments."""
    version = entry.data.get(REWARD_VERSION_KEY, 1)
    if not isinstance(version, int) or version >= REWARD_VERSION:
        return False
    writer = SubentryWriter(hass, entry)
    tasks = {str(one.unique_id) for one in subentries_of(entry, TASK_SUBENTRY_TYPE)}
    children = _child_ids(entry)
    taken = all_unique_ids(entry)
    if version < 2:
        for rule in list(subentries_of(entry, RULE_SUBENTRY_TYPE)):
            privilege = str(rule.data.get("privilege") or "")
            data = exercise_of_rule(rule.data, tasks)
            writer.remove(RULE_SUBENTRY_TYPE, str(rule.unique_id))
            if privilege:
                write_reward_def(writer, entry, privilege)
            if data is not None:
                exercise_id = exercise_id_for_name(data["name"], taken)
                taken.append(exercise_id)
                writer.write(EXERCISE_SUBENTRY_TYPE, exercise_id, data, str(data["name"]))
                fields = {
                    "reward": privilege,
                    "pass_grade": 1,
                    "start_date": "",
                    "end_date": "",
                }
                for child_id in children:
                    _add_assignment(writer, entry, exercise_id, child_id, fields, taken)
    for one in list(subentries_of(entry, EXERCISE_SUBENTRY_TYPE)):
        if any(key in one.data for key in _LEGACY):
            _assign_legacy_exercise(
                writer, entry, str(one.unique_id), dict(one.data), children, taken
            )
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, REWARD_VERSION_KEY: REWARD_VERSION}
    )
    return bool(writer.created or writer.changed or writer.removed)

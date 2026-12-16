"""
The one-time migration of v0.17.0: rules become rewards and exercises.

Before v0.17.0 a **rule** tied a privilege (the reward) to tasks, and every
solved task fired the reward. Since v0.17.0 a reward stands on its own and an
**exercise** says what a child has to do for it. Each rule becomes:

* a **reward** (``reward_def``) with the rule's privilege as its name -- the
  ChoreOps reward and the device action hang on that name and stay as they are;
* an **exercise** of the same name: the rule's tasks as a fixed list, all of
  them right on the first try (X = Y = the number of tasks, at most 50), for
  every child, starting again after every run, with the rule's attempt budget,
  window and confirmation switch.

The rule itself is removed. The migration runs once per entry before the
coordinator derives the state and marks it (``reward_version = 2``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .config_import import SubentryWriter
from .content_store import all_unique_ids, subentries_of
from .logic import RULE_SUBENTRY_TYPE, TASK_SUBENTRY_TYPE
from .logic.exercises import (
    EXERCISE_SUBENTRY_TYPE,
    MAX_EXERCISE_COUNT,
    exercise_id_for_name,
    normalise_exercise_data,
)
from .reward_links import write_reward_def

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

__all__ = ["REWARD_VERSION", "REWARD_VERSION_KEY", "exercise_of_rule", "migrate_rewards"]

REWARD_VERSION_KEY = "reward_version"
REWARD_VERSION = 2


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
            "required": len(task_ids),
            "all_children": True,
            "reward": str(rule.get("privilege") or ""),
            "repeat": "again",
            "require_approval": rule.get("require_approval") is True,
            "max_attempts": attempts if isinstance(attempts, int) and 1 <= attempts <= 20 else None,
            "expiry_minutes": window if isinstance(window, int) and 1 <= window <= 10080 else None,
        }
    )


def migrate_rewards(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Turn every rule into a reward and an exercise; return whether anything changed."""
    if entry.data.get(REWARD_VERSION_KEY, 1) >= REWARD_VERSION:
        return False
    writer = SubentryWriter(hass, entry)
    tasks = {str(one.unique_id) for one in subentries_of(entry, TASK_SUBENTRY_TYPE)}
    taken = all_unique_ids(entry)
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
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, REWARD_VERSION_KEY: REWARD_VERSION}
    )
    return bool(writer.created or writer.changed or writer.removed)

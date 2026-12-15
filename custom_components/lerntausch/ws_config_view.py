"""
The configuration document the config panel shows.

The panel under **Settings > Devices & services** answers one question: *what is
this entry configured to do?* Until **AP80** it read the runtime document of the
WebSocket command ``lerntausch/get_state`` -- the children, the tasks and the
rules of the entry -- and showed **nothing** about the rewards, the ChoreOps
mappings or the parents, although those are configuration too. It also showed
the empty state of a viewer without the parent's rights, which reads like a
broken page rather than like a right.

This module builds the document the panel reads instead: one **whitelist**
record per configured object, in the order the entry configures them:

* a **child** by its id, its name, its account, its class, its birth year and
  its school type;
* a **task** by its id, its kind, its **question**, the class it is meant
  for, its catalog Fach and its tags -- the payload's answer is never copied
  (the panel is a Settings page, but the whitelist is the same one every other
  frontend surface uses);
* a **rule** by its id, its privilege, the tasks it names and its three budgets;
* a **reward** by its privilege, its entity and its action;
* a **ChoreOps mapping** by its child, its privilege and the ChoreOps names;
* a **ChoreOps reward** by its privilege and the ChoreOps reward it names;
* a **parent** by its account, its own notify target and its switches;
* the **approvers** -- the accounts that hold the parent role without being an
  admin -- and the **repair notes** of the entry.

The document is built **by construction**: every record is a fresh mapping from
a fixed set of fields, so nothing but those fields can travel with it. It is
**parent-only**: the command that hands it out refuses everybody else, so the
panel never has to guess what a viewer may see.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .logic.catalog import catalog_topics_of
from .logic.catalog_query import catalog_subject_of
from .logic.selector import offered_task_ids
from .logic.task_sets import sets_of_task
from .ws_payload_filter import sanitize_task_payload

if TYPE_CHECKING:
    from collections.abc import Iterable

    from .logic import Child, ChoreOpsLink, ChoreOpsReward, Parent, Reward, Rule, State, Task
    from .logic.task_sets import TaskSet

__all__ = ["config_view"]


def _child_view(child: Child, state: State) -> dict[str, Any]:
    """Return the record of one child, with the configured tasks the rotation offers it."""
    return {
        "task_ids": list(offered_task_ids(state, child)),
        "child_id": child.child_id,
        "name": child.name,
        "ha_user_id": child.ha_user_id,
        "grade": child.grade,
        "birth_year": child.birth_year,
        "school_type": child.school_type,
    }


def _task_view(task: Task, sets: tuple[TaskSet, ...] = ()) -> dict[str, Any]:
    """
    Return the record of one task: its id, its kind and its question.

    The question comes from the **whitelist** of
    :func:`custom_components.lerntausch.ws_payload_filter.sanitize_task_payload`,
    so the payload's answer-carrying keys never travel with it.
    """
    payload = sanitize_task_payload(task)
    grade = task.payload.get("grade")
    tags = task.payload.get("tags")
    own_tags = [str(tag) for tag in tags] if isinstance(tags, list) else []
    return {
        "task_id": task.task_id,
        "kind": task.kind.value,
        "question": str(payload.get("question", "")),
        "grade": grade if isinstance(grade, int) and not isinstance(grade, bool) else None,
        # The grouping keys of the task page: the Fach of a catalog task and
        # the tags of the task (its own plus the catalog's), never the answer.
        "subject": catalog_subject_of(task.task_id) or _text(task.payload.get("subject")),
        "tags": list(dict.fromkeys([*own_tags, *catalog_topics_of(task.task_id)])),
        "lang": _text(task.payload.get("lang")),
        "image": _text(payload.get("image")),
        "sets": [one.set_id for one in sets_of_task(sets, task.task_id)],
    }


def _task_set_view(task_set: TaskSet) -> dict[str, Any]:
    """Return the record of one task set: its name, its switch, its children and tasks."""
    return {
        "set_id": task_set.set_id,
        "name": task_set.name,
        "enabled": task_set.enabled,
        "child_ids": list(task_set.child_ids),
        "task_ids": list(task_set.task_ids),
    }


def _text(value: object) -> str | None:
    """Return a non-empty string, or ``None``."""
    return value if isinstance(value, str) and value else None


def _rule_view(rule: Rule) -> dict[str, Any]:
    """Return the record of one rule: its privilege, its tasks and its budgets."""
    return {
        "rule_id": rule.rule_id,
        "privilege": rule.privilege,
        "task_ids": list(rule.task_ids),
        "max_attempts": rule.max_attempts,
        "expiry_minutes": rule.expiry_minutes,
        "lockout_minutes": rule.lockout_minutes,
        "require_approval": rule.require_approval,
    }


def _reward_view(reward: Reward) -> dict[str, Any]:
    """Return the record of one reward: the entity action behind a privilege."""
    return {
        "privilege": reward.privilege,
        "entity_id": reward.entity_id,
        "action": reward.action.value,
        "value": reward.value,
        "revert_action": reward.revert_action.value if reward.revert_action else None,
    }


def _link_view(link: ChoreOpsLink) -> dict[str, Any]:
    """Return the record of one ChoreOps mapping: the names ChoreOps knows."""
    return {
        "child_id": link.child_id,
        "choreops_entry_id": link.choreops_entry_id,
        "privilege": link.privilege,
        "user_name": link.user_name,
        "reward_name": link.reward_name,
        "approver_name": link.approver_name,
        "cost_override": link.cost_override,
        "bonus_name": link.bonus_name,
    }


def _choreops_reward_view(reward: ChoreOpsReward) -> dict[str, Any]:
    """Return the record of one ChoreOps reward: the privilege it fulfils."""
    return {
        "privilege": reward.privilege,
        "choreops_entry_id": reward.choreops_entry_id,
        "reward_name": reward.reward_name,
        "cost_override": reward.cost_override,
    }


def _parent_view(parent: Parent) -> dict[str, Any]:
    """Return the record of one parent: the account and its two switches."""
    return {
        "parent_id": parent.parent_id,
        "ha_user_id": parent.ha_user_id,
        "notify_service": parent.notify_service,
        "notify_enabled": parent.notify_enabled,
        "own_view": parent.own_view,
    }


def config_view(
    state: State,
    *,
    rewards: Iterable[Reward] = (),
    choreops_links: Iterable[ChoreOpsLink] = (),
    choreops_rewards: Iterable[ChoreOpsReward] = (),
    parents: Iterable[Parent] = (),
    repair_issues: Iterable[str] = (),
    approver_ids: Iterable[str] = (),
) -> dict[str, Any]:
    """
    Return the configuration document of one entry.

    The children, the tasks and the rules come from the **state** -- the
    coordinator derives them from the entry's config subentries, so
    they are the configuration and not a copy of it. Everything else is the
    configuration the coordinator holds as config: the rewards, the
    ChoreOps mappings, the ChoreOps rewards and the
    parents.

    The document carries the **configuration** and nothing else: no open
    challenge, no recorded answer, no unlocked privilege -- the panel is a
    picture of what the entry is set up to do, not of what happened today.
    """
    return {
        "children": [_child_view(child, state) for child in state.children],
        "tasks": [_task_view(task, state.task_sets) for task in state.tasks],
        "task_sets": [_task_set_view(task_set) for task_set in state.task_sets],
        "rules": [_rule_view(rule) for rule in state.rules],
        "rewards": [_reward_view(reward) for reward in rewards],
        "choreops_links": [_link_view(link) for link in choreops_links],
        "choreops_rewards": [_choreops_reward_view(reward) for reward in choreops_rewards],
        "parents": [_parent_view(parent) for parent in parents],
        "approvers": list(approver_ids),
        "repair_issues": list(repair_issues),
    }

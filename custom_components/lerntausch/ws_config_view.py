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
* the **repair notes** of the entry.

The document is built **by construction**: every record is a fresh mapping from
a fixed set of fields, so nothing but those fields can travel with it. It is
**parent-only**: the command that hands it out refuses everybody else, so the
panel never has to guess what a viewer may see.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .logic.assignments import assignment_to_subentry
from .logic.catalog import catalog_topics_of
from .logic.catalog_query import task_subject_of
from .logic.exercise_runs import assignment_of, exercise_candidates, exercise_of, open_run
from .logic.exercises import exercise_to_subentry
from .logic.grades import subject_grades
from .logic.parents import parent_receives_notes
from .logic.points import level_of
from .logic.selector import offered_task_ids
from .logic.task_sets import set_reaches, sets_of_task
from .ws_payload_filter import sanitize_task_payload

if TYPE_CHECKING:
    from collections.abc import Iterable

    from .logic import Child, ChoreOpsLink, ChoreOpsReward, Parent, Reward, Rule, State, Task
    from .logic.task_sets import TaskSet

__all__ = ["config_view"]


def _exercise_task_ids(child: Child, state: State) -> list[str]:
    """Return the tasks the exercises assigned to this child may draw."""
    assigned = {
        one.exercise_id
        for one in state.assignments
        if one.enabled and one.child_id == child.child_id
    }
    reached = {
        task.task_id
        for exercise in state.exercises
        if exercise.exercise_id in assigned
        for task in exercise_candidates(state, exercise, child)
    }
    return [task.task_id for task in state.tasks if task.task_id in reached]


def _set_task_ids(child: Child, state: State) -> list[str]:
    """Return the tasks of the child's sets, its exceptions left out, any class."""
    reached = {
        task_id
        for one in state.task_sets
        if set_reaches(one, child.child_id)
        for task_id in one.task_ids
    }
    hidden = set(child.blocked_task_ids)
    return [
        task.task_id for task in state.tasks
        if task.task_id in reached and task.task_id not in hidden
    ]


def _runs_view(child: Child, state: State) -> list[dict[str, Any]]:
    """Return the child's runs (v0.17.0), newest first, the open one marked."""
    current = open_run(state, child.child_id)
    runs = [run for run in state.exercise_runs if run.child_id == child.child_id]
    records: list[dict[str, Any]] = []
    for run in reversed(runs[-20:]):
        exercise = exercise_of(state, run)
        assignment = assignment_of(state, run)
        records.append(
            {
                "run_id": run.run_id,
                "exercise_id": run.exercise_id,
                "assignment_id": run.assignment_id,
                "name": exercise.name if exercise else run.exercise_id,
                "status": run.status,
                "current": current is not None and current.run_id == run.run_id,
                "count": exercise.count if exercise else len(run.task_ids),
                "right": len(run.right),
                "wrong": len(run.wrong),
                "grade": run.grade,
                "pass_grade": assignment.pass_grade if assignment else None,
                "subject": run.subject,
                "started_at": run.started_at,
                "finished_at": run.finished_at,
                "reward": assignment.reward if assignment else "",
            }
        )
    return records


def _exercise_view(state: State) -> list[dict[str, Any]]:
    """Return every exercise with, per child, how many tasks it could draw."""
    return [
        {
            "exercise_id": exercise.exercise_id,
            **exercise_to_subentry(exercise),
            "available": {
                child.child_id: len(exercise_candidates(state, exercise, child))
                for child in state.children
            },
        }
        for exercise in state.exercises
    ]


def _assignment_view(state: State) -> list[dict[str, Any]]:
    """Return every assignment (v0.20.0): exercise, child, window, reward and grade."""
    return [
        {"assignment_id": one.assignment_id, **assignment_to_subentry(one)}
        for one in state.assignments
    ]


def _child_view(
    child: Child, state: State, grade_window: int | None = None
) -> dict[str, Any]:
    """
    Return the record of one child, with the configured tasks the rotation offers it.

    ``set_task_ids`` are the tasks of its sets whatever their class (the
    "34 tasks" of the panel), ``task_ids`` the ones that reach it ("28 fit
    its class"). Once the entry has an exercise, both are the tasks of the
    exercises assigned to the child (v1.3.0); ``exceptions`` are the tasks hidden for it alone.

    The **score** of the child (AP87) travels with it: the panel is a page of
    parents, and the level of a child belongs next to its name. It is a number
    and a level -- never an answer.
    """
    level = level_of(child.points)
    practised = _exercise_task_ids(child, state) if state.exercises else None
    return {
        "task_ids": list(offered_task_ids(state, child)) if practised is None else practised,
        "set_task_ids": _set_task_ids(child, state) if practised is None else practised,
        "exceptions": list(child.blocked_task_ids),
        "generate_math": child.generate_math,
        "runs": _runs_view(child, state),
        "child_id": child.child_id,
        "name": child.name,
        "ha_user_id": child.ha_user_id,
        "grade": child.grade,
        "birth_year": child.birth_year,
        "school_type": child.school_type,
        "points": child.points,
        "level": level.level,
        "day_streak": child.day_streak,
        "subject_grades": subject_grades(state.exercise_runs, child.child_id, grade_window),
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
    options = payload.get("options")
    return {
        "task_id": task.task_id,
        "kind": task.kind.value,
        "question": str(payload.get("question", "")),
        "title": _text(task.payload.get("title")),
        "school_type": _text(task.payload.get("school_type")),
        "grade": grade if isinstance(grade, int) and not isinstance(grade, bool) else None,
        # The grouping keys of the task page: the Fach (a calculation is
        # Mathematik) and the tags (its own plus the catalog's), never the answer.
        "subject": task_subject_of(task.task_id, task.kind.value, task.payload),
        "tags": list(dict.fromkeys([*own_tags, *catalog_topics_of(task.task_id)])),
        "own_tags": own_tags,
        "lang": _text(task.payload.get("lang")),
        "image": _text(payload.get("image")),
        "solution_hint": _text(payload.get("solution_hint")),
        "tip": _text(payload.get("tip")),
        # What the child chooses from (the preview shows it), never which one is right.
        "options": [str(one) for one in options] if isinstance(options, (list, tuple)) else [],
        "sets": [one.set_id for one in sets_of_task(sets, task.task_id)],
    }


def _task_set_view(task_set: TaskSet) -> dict[str, Any]:
    """Return the record of one task set: its name, its switches, its children and tasks."""
    return {
        "set_id": task_set.set_id,
        "name": task_set.name,
        "enabled": task_set.enabled,
        "all_children": task_set.all_children,
        "match_grade": task_set.match_grade,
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
    """
    Return the record of one parent: the account, its target and its switches.

    ``notify_active`` says whether a note can reach this parent at all -- a
    parent without a notify target delivers nothing (§13.4), so the panel
    shows the effect and not a switch that does not exist.
    """
    return {
        "parent_id": parent.parent_id,
        "ha_user_id": parent.ha_user_id,
        "notify_service": parent.notify_service,
        "notify_active": parent_receives_notes(parent),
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
    grade_window: int | None = None,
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
        "children": [_child_view(child, state, grade_window) for child in state.children],
        "tasks": [_task_view(task, state.task_sets) for task in state.tasks],
        "task_sets": [_task_set_view(task_set) for task_set in state.task_sets],
        "exercises": _exercise_view(state),
        "assignments": _assignment_view(state),
        "rules": [_rule_view(rule) for rule in state.rules],
        "rewards": [_reward_view(reward) for reward in rewards],
        "choreops_links": [_link_view(link) for link in choreops_links],
        "choreops_rewards": [_choreops_reward_view(reward) for reward in choreops_rewards],
        "parents": [_parent_view(parent) for parent in parents],
        "repair_issues": list(repair_issues),
    }

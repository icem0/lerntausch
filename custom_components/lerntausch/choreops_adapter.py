"""
ChoreOps -> LernTausch adapter and the invariant-repair hook.

``from_choreops`` mirrors a ChoreOps storage document (schema 160, per
``docs/choreops_api.md``) into LernTausch ``State`` fragments, keeping ChoreOps
UUIDs as ids so a round-trip stays lossless. ``repair_state`` mirrors the
philosophy of ChoreOps ``integrity/boot_repairs.py`` -- repairs are named by
invariant, are idempotent and safe to run on every load and never invent
constraints beyond the models' ``validate_state``. The mapping primitives and
the per-element repair normalisers live in ``adapter_mapping`` / ``adapter_repair``
(HA-file zone, not ``mypy --strict``); this module keeps the public surface.

The adapter is a pure function: it performs no Home Assistant imports and does
not touch storage. Writing through LernTausch's store lives in ``storage.py``,
whose ``Store`` argument order was corrected this AP to the core signature
``Store(hass, version, key)`` (see ``docs/choreops_api.md`` section 4).
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .adapter_mapping import (
    _COMPLETED_STATES,
    _KNOWN_STATES,
    _as_object,
    _bucket,
    _child_from_user,
    _clamp,
    _entries,
    _first_iso,
    _iso_or_none,
    _offset_to_minutes,
    _rule_from_chore,
    _task_from_chore,
)
from .adapter_repair import (
    normalize_challenges,
    normalize_children,
    normalize_results,
    normalize_rules,
    normalize_tasks,
    prune_challenges,
    prune_results,
    prune_rules,
)
from .const import DEFAULT_CHALLENGE_EXPIRY_MIN, DEFAULT_MAX_ATTEMPTS, STORAGE_VERSION
from .logic import (
    MIN_STATE_VERSION,
    Challenge,
    State,
    TaskResult,
    validate_state,
)

if TYPE_CHECKING:
    from typing import Any

__all__ = ["from_choreops", "repair_state"]


# --- ChoreOps -> LernTausch fragments ---------------------------------------


def from_choreops(
    choreops_data: dict[str, Any],
    *,
    now: str,
) -> dict[str, tuple[Any, ...]]:
    """
    Mirror a ChoreOps document into LernTausch ``State`` fragments.

    The mapping keeps ChoreOps UUIDs as ids (lossless round-trip): ``users``
    become ``Child`` records, ``chores`` become a ``Task`` and a privilege
    ``Rule`` each, and per-assignee ``chore_data`` becomes an open ``Challenge``
    (pending/claimed/overdue/missed) plus a ``TaskResult`` when approved/completed.
    Rewards redeem into ``Child.privileges``; ``overdue_handling_type`` drives
    ``lockout_minutes`` and ``due_window_offset`` drives ``expiry_minutes``.

    ``now`` (ISO-8601) fills timestamps ChoreOps leaves blank. Unknown or
    incompatible ChoreOps shapes raise ``ValueError`` with a precise message;
    ChoreOps runtime residue LernTausch cannot represent (paused/due/waiting
    states, dangling ``chore_data`` refs) is not mapped.
    """
    if _iso_or_none(now) is None:
        msg = "adapter now: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg.format(value=now))
    doc = _as_object(choreops_data, "document")
    users = _entries(doc, "users")
    chores = _entries(doc, "chores")
    rewards = _entries(doc, "rewards")

    children = tuple(_child_from_user(uid, user, rewards) for uid, user in users.items())

    tasks: list[Any] = []
    rules: list[Any] = []
    tasks_by_id: dict[str, Any] = {}
    expiry_by_id: dict[str, int] = {}
    for cid, chore in chores.items():
        task = _task_from_chore(cid, chore)
        tasks.append(task)
        tasks_by_id[cid] = task
        rules.append(_rule_from_chore(cid, chore))
        expiry_by_id[cid] = _offset_to_minutes(
            chore.get("due_window_offset"), DEFAULT_CHALLENGE_EXPIRY_MIN
        )

    challenges: list[Any] = []
    results: list[Any] = []
    for uid, user in users.items():
        chore_data = _bucket(user, "chore_data")
        for cid, entry in chore_data.items():
            if cid not in chores:
                continue
            record = _as_object(entry, f"chore_data[{uid!r}][{cid!r}]")
            if record.get("state") not in _KNOWN_STATES:
                continue
            challenge = _build_challenge(record, uid, cid, tasks_by_id, expiry_by_id, now)
            challenges.append(challenge)
            if record.get("state") in _COMPLETED_STATES:
                results.append(_build_result(record, chores[cid], uid, cid, challenge, now))

    fragments = {
        "children": children,
        "tasks": tuple(tasks),
        "rules": tuple(rules),
        "challenges": tuple(challenges),
        "results": tuple(results),
    }
    validate_state(_assemble_state(fragments))
    return fragments


def _assemble_state(fragments: dict[str, tuple[Any, ...]]) -> State:
    """Rebuild a ``State`` from mapping fragments for the internal validity check."""
    return State(
        version=STORAGE_VERSION,
        children=fragments["children"],
        tasks=fragments["tasks"],
        rules=fragments["rules"],
        challenges=fragments["challenges"],
        results=fragments["results"],
    )


def _build_challenge(
    record: dict[str, Any],
    uid: str,
    cid: str,
    tasks_by_id: dict[str, Any],
    expiry_by_id: dict[str, int],
    now: str,
) -> Challenge:
    """Build the open ``Challenge`` mirror of one assignee/chore pairing."""
    issued_at = (
        _first_iso(
            [
                record.get("last_claimed"),
                record.get("approval_period_start"),
                record.get("overdue_started_at"),
            ]
        )
        or now
    )
    return Challenge(
        challenge_id=f"{uid}-{cid}",
        child_id=uid,
        task=tasks_by_id[cid],
        max_attempts=DEFAULT_MAX_ATTEMPTS,
        expiry_minutes=expiry_by_id[cid],
        attempts_used=_clamp(record.get("pending_claim_count"), 0, DEFAULT_MAX_ATTEMPTS),
        issued_at=issued_at,
    )


def _build_result(
    record: dict[str, Any],
    chore: dict[str, Any],
    uid: str,
    cid: str,
    challenge: Challenge,
    now: str,
) -> TaskResult:
    """Build the graded ``TaskResult`` mirror of one approved/completed pairing."""
    points = chore.get("default_points")
    given = float(points) if isinstance(points, (int, float)) else 0.0
    resolved_at = (
        _iso_or_none(record.get("last_approved"))
        or _iso_or_none(chore.get("last_completed"))
        or now
    )
    return TaskResult(
        challenge_id=challenge.challenge_id,
        child_id=uid,
        task_id=cid,
        correct=True,
        attempts=max(1, challenge.attempts_used),
        given_answer=given,
        resolved_at=resolved_at,
    )


# --- invariant repair (delegates to adapter_repair normalisers) --------------


def repair_state(state: State) -> tuple[State, list[str]]:
    """
    Normalise a ``State`` until it satisfies ``validate_state``; return it plus fixes.

    Repairs are named by invariant, idempotent and safe on every load. Each one
    targets a single failure mode of the model validators (it never invents new
    invariants): dangling ``result``->``challenge``/``child``/``task`` refs,
    dangling ``challenge``/``rule`` refs, out-of-range grades, malformed numeric
    windows, non-ISO timestamps, missing required text and duplicate ids. A
    valid document is returned unchanged with an empty fix list.
    """
    fixes: list[str] = []
    version = _clamp(state.version, MIN_STATE_VERSION, None)
    if version != state.version:
        fixes.append("version_below_minimum")

    children = normalize_children(state.children, fixes)
    tasks = normalize_tasks(state.tasks, fixes)
    rules = normalize_rules(state.rules, fixes)
    challenges = normalize_challenges(state.challenges, fixes)
    results = normalize_results(state.results, fixes)

    while True:
        child_ids = {child.child_id for child in children}
        task_ids = {task.task_id for task in tasks}
        challenge_ids = {challenge.challenge_id for challenge in challenges}
        rules, rules_changed = prune_rules(rules, task_ids, fixes)
        challenges, chal_changed = prune_challenges(challenges, child_ids, task_ids, fixes)
        results, res_changed = prune_results(results, child_ids, task_ids, challenge_ids, fixes)
        if not (rules_changed or chal_changed or res_changed):
            break

    repaired = replace(
        state,
        version=version,
        children=children,
        tasks=tasks,
        rules=rules,
        challenges=challenges,
        results=results,
    )
    validate_state(repaired)
    return repaired, fixes

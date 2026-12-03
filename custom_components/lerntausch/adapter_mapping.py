"""
Mapping helpers for the ChoreOps -> LernTausch adapter (AP09).

These helpers translate the ChoreOps storage document (schema 160, see
``docs/choreops_api.md``) into LernTausch ``State`` fragments and provide the
primitive coercions used by the invariant ``repair_state``. They are free of
Home Assistant imports so the adapter and its tests run standalone. The public
API (``from_choreops`` / ``repair_state``) lives in ``choreops_adapter.py``.

Shape -> model design (documented per AP09):

- ``users[uid]``  -> ``Child``. ``child_id`` keeps the ChoreOps UUID so a
  round-trip is lossless; ``grade`` is derived from the number of privileges
  unlocked (ChoreOps has no grade concept); ``privileges`` are the reward names
  the assignee redeemed (``reward_data`` keys resolved through ``rewards``).
- ``chores[cid]`` -> one ``Task`` (the challengeable unit, ``task_id`` = UUID,
  neutral ``TaskKind.MATH`` with the chore name as the question; a chore label
  may override the kind) and one ``Rule`` (``privilege`` = chore name, ``task_ids``
  = the mirrored task). ``overdue_handling_type`` selects ``lockout_minutes``;
  ``due_window_offset`` selects ``expiry_minutes``.
- ``users[uid].chore_data[cid]`` -> an open ``Challenge`` for pending/claimed/
  overdue/missed assignee states, or a ``Challenge`` + ``TaskResult`` for
  approved/completed. Overdue/missed facts LernTausch cannot store natively are
  folded into the open challenge (window from the rule, ``attempts_used`` from
  ``pending_claim_count``).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import TYPE_CHECKING

from .const import (
    DEFAULT_CHALLENGE_EXPIRY_MIN,
    DEFAULT_LOCKOUT_MIN,
    DEFAULT_MAX_ATTEMPTS,
    MAX_GRADE,
    MIN_GRADE,
)
from .logic import Child, Rule, Task, TaskKind

if TYPE_CHECKING:
    from typing import Any

CHORE_STATE_APPROVED = "approved"
_COMPLETED_STATES = frozenset({CHORE_STATE_APPROVED, "completed"})
_OPEN_STATES = frozenset({"pending", "claimed", "overdue", "missed"})
_KNOWN_STATES = _COMPLETED_STATES | _OPEN_STATES

_RELAXED_OVERDUE_TYPES = frozenset(
    {
        "at_due_date",
        "at_due_date_clear_at_approval_reset",
        "at_due_date_clear_immediate_on_late",
        "at_due_date_clear_and_mark_missed",
    }
)
_NEVER_OVERDUE_TYPES = frozenset(
    {"never_overdue", "never_overdue_clear_at_approval_reset"}
)
_KNOWN_OVERDUE_TYPES = _RELAXED_OVERDUE_TYPES | _NEVER_OVERDUE_TYPES | frozenset(
    {"at_due_date_mark_missed_and_lock", "at_due_date_allow_steal"}
)

_OFFSET_FACTORS = {"d": 1440, "h": 60, "m": 1}
_TASK_KIND_BY_LABEL = {kind.value: kind for kind in TaskKind}


def _as_object(value: object, label: str) -> dict[str, Any]:
    """Return ``value`` as a plain string-keyed ``dict`` or raise ``ValueError``."""
    if not isinstance(value, Mapping):
        msg = f"choreops {label}: expected a JSON object, got {type(value).__name__}"
        raise ValueError(msg)
    return {str(key): item for key, item in value.items()}


def _bucket(data: Mapping[str, Any], key: str) -> dict[str, Any]:
    """Read an optional top-level ChoreOps bucket, tolerating a missing one."""
    if key not in data or data[key] is None:
        return {}
    return _as_object(data[key], key)


def _entries(data: Mapping[str, Any], key: str) -> dict[str, dict[str, Any]]:
    """
    Read a ChoreOps bucket and enforce the ``internal_id == key`` invariant.

    ChoreOps keeps ``value == key`` as a hard storage invariant (re-normalised
    on every load in ``_normalize_and_validate_data``). A bucket whose entry
    disagrees with its key is an incompatible shape and raises ``ValueError``.
    """
    raw = _bucket(data, key)
    cleaned: dict[str, dict[str, Any]] = {}
    for bucket_key, value in raw.items():
        obj = _as_object(value, f"{key}[{bucket_key!r}]")
        internal = obj.get("internal_id")
        if internal != bucket_key:
            msg = (
                f"choreops {key}[{bucket_key!r}]: internal_id {internal!r} "
                f"does not match the bucket key {bucket_key!r}"
            )
            raise ValueError(msg)
        cleaned[bucket_key] = obj
    return cleaned


def _require_iso(value: str, label: str) -> None:
    """Raise ``ValueError`` unless ``value`` parses as an ISO-8601 timestamp."""
    try:
        datetime.fromisoformat(value)
    except ValueError as exc:
        msg = f"{label}: expected an ISO-8601 timestamp, got {value!r}"
        raise ValueError(msg) from exc


def _iso_or_none(value: object) -> str | None:
    """Return ``value`` when it is a parseable ISO-8601 string, else ``None``."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return None
    return value


def _first_iso(candidates: object) -> str | None:
    """Return the first candidate that parses as an ISO-8601 string."""
    if isinstance(candidates, (list, tuple)):
        for candidate in candidates:
            iso = _iso_or_none(candidate)
            if iso is not None:
                return iso
    return None


def _clamp(value: object, low: int, high: int | None) -> int:
    """Return ``value`` coerced into an integer inside ``[low, high]``."""
    if isinstance(value, bool) or not isinstance(value, int):
        return low
    if high is not None and value > high:
        return high
    return value if value >= low else low


def _bad_int_below(value: object, low: int) -> bool:
    """Report whether ``value`` is not an int at least as large as ``low``."""
    if isinstance(value, bool) or not isinstance(value, int):
        return True
    return value < low


def _dedupe(items: tuple[str, ...]) -> tuple[str, ...]:
    """Return ``items`` with duplicates removed, keeping first occurrences."""
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return tuple(out)


def _offset_to_minutes(raw: object, default: int) -> int:
    """
    Parse a ChoreOps offset (``1d 6h 30m``) into a positive minute count.

    A missing, disabled (``0``/``None``) or unparseable offset falls back to
    ``default`` so the derived challenge window is always valid.
    """
    if raw is None or not isinstance(raw, str):
        return default
    text = raw.strip()
    if not text or text == "0":
        return default
    total = 0
    matched = False
    for token in text.split():
        if len(token) >= 2 and token[-1] in _OFFSET_FACTORS and token[:-1].isdigit():
            total += int(token[:-1]) * _OFFSET_FACTORS[token[-1]]
            matched = True
        else:
            return default
    if not matched:
        return default
    return max(total, 1)


def _lockout_for_overdue(handling: object) -> int:
    """Map ``overdue_handling_type`` onto a LernTausch ``lockout_minutes``."""
    if handling is None:
        return DEFAULT_LOCKOUT_MIN
    if not isinstance(handling, str) or handling not in _KNOWN_OVERDUE_TYPES:
        allowed = ", ".join(sorted(_KNOWN_OVERDUE_TYPES))
        msg = (
            "choreops overdue_handling_type "
            f"{handling!r} is not one of [{allowed}]"
        )
        raise ValueError(msg)
    if handling in _NEVER_OVERDUE_TYPES or handling == "at_due_date_allow_steal":
        return 0
    return DEFAULT_LOCKOUT_MIN


def _grade_from_privileges(count: int) -> int:
    """Derive a school grade (1..12) from the number of unlocked privileges."""
    return min(MAX_GRADE, MIN_GRADE + count)


def _child_from_user(uid: str, user: Mapping[str, Any], rewards: Mapping[str, Any]) -> Child:
    """Build a validated ``Child`` from one ChoreOps user/assignee record."""
    name = user.get("name")
    if not isinstance(name, str) or not name.strip():
        msg = f"choreops user {uid!r}: name must be a non-empty string"
        raise ValueError(msg)
    reward_data = _bucket(user, "reward_data")
    privileges: list[str] = []
    for reward_id in reward_data:
        reward = rewards.get(reward_id)
        privilege = reward.get("name") if isinstance(reward, Mapping) else None
        if isinstance(privilege, str) and privilege.strip() and privilege not in privileges:
            privileges.append(privilege)
    privileges.sort()
    return Child(
        child_id=uid,
        name=name.strip(),
        grade=_grade_from_privileges(len(privileges)),
        privileges=tuple(privileges),
    )


def _task_from_chore(cid: str, chore: Mapping[str, Any]) -> Task:
    """Build the challengeable ``Task`` mirror of one ChoreOps chore."""
    name = chore.get("name")
    if not isinstance(name, str) or not name.strip():
        msg = f"choreops chore {cid!r}: name must be a non-empty string"
        raise ValueError(msg)
    kind = _task_kind_from_labels(chore.get("chore_labels"))
    return Task(task_id=cid, kind=kind, payload={"question": name.strip()})


def _task_kind_from_labels(labels: object) -> TaskKind:
    """Pick an explicit task kind from chore labels, else the neutral ``MATH``."""
    if isinstance(labels, (list, tuple)):
        for label in labels:
            kind = _TASK_KIND_BY_LABEL.get(str(label).lower())
            if kind is not None:
                return kind
    return TaskKind.MATH


def _rule_from_chore(cid: str, chore: Mapping[str, Any]) -> Rule:
    """Build the privilege ``Rule`` mirror of one ChoreOps chore."""
    name = chore.get("name")
    if not isinstance(name, str) or not name.strip():
        msg = f"choreops chore {cid!r}: name must be a non-empty string"
        raise ValueError(msg)
    return Rule(
        rule_id=cid,
        privilege=name.strip(),
        task_ids=(cid,),
        max_attempts=DEFAULT_MAX_ATTEMPTS,
        expiry_minutes=_offset_to_minutes(
            chore.get("due_window_offset"), DEFAULT_CHALLENGE_EXPIRY_MIN
        ),
        lockout_minutes=_lockout_for_overdue(chore.get("overdue_handling_type")),
    )


__all__ = [
    "_as_object",
    "_bucket",
    "_entries",
    "_require_iso",
    "_iso_or_none",
    "_first_iso",
    "_clamp",
    "_bad_int_below",
    "_dedupe",
    "_offset_to_minutes",
    "_lockout_for_overdue",
    "_grade_from_privileges",
    "_child_from_user",
    "_task_from_chore",
    "_rule_from_chore",
    "_task_kind_from_labels",
    "CHORE_STATE_APPROVED",
    "_COMPLETED_STATES",
    "_OPEN_STATES",
    "_KNOWN_STATES",
]

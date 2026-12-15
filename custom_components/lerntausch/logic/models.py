"""
Data models for the LernTausch domain.

Frozen dataclasses for children, tasks, challenges, results and rules plus a
JSON roundtrip with plain JSON-serializable dicts (no custom codecs) and a
deterministic key order (the field order of the dataclasses). Validation is
explicit: every ``*_from_json`` and ``validate_*`` function raises ``ValueError``
with a precise message on invalid input.

``Child.ha_user_id`` links a child to one Home Assistant account so the
rights model can resolve ``ActiveConnection.user`` to that child. It is optional:
``None``/absent means "no account link yet", and a document written without the
key still decodes (see ``_expect_keys`` ``optional`` keys), which keeps the
roundtrip lossless and deterministic.

**AP38** added two more runtime counters to the child: ``lockout_count`` (the
strikes the child collected -- the lockout grows with them) and ``streak`` (the
child's account of their streaks of answers, which the class follows). Both are
optional in the same way, so a document written before AP38 still loads.

**AP58** added the four per-child **task filters** (**Q17** of
``docs/WORKINGPLAN.md`` §13): ``allowed_task_ids``/``allowed_topics`` (a
non-empty whitelist restricts) and ``blocked_task_ids``/``blocked_topics``
(remove afterwards). They are optional in the same way again, so a document
written before AP58 still loads -- and an empty list filters nothing, which is
the behaviour such a document had.

Task kinds (math, multiple choice, vocabulary) are modelled generically with a
kind discriminator plus a free-form payload, so the checkers and
generators can plug in their own payload schema. The module stays free
of Home Assistant imports so the logic layer can be unit-tested standalone.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from .approval import Approval, approval_of
from .json_helpers import (
    _as_bool,
    _as_int,
    _as_json_value,
    _as_list,
    _as_mapping,
    _as_optional_bool,
    _as_optional_int,
    _as_optional_str,
    _as_optional_str_tuple,
    _as_payload,
    _as_str,
    _as_str_tuple,
    _expect_keys,
)
from .models_validation import (
    validate_challenge,
    validate_child,
    validate_rule,
    validate_state,
    validate_task,
    validate_task_result,
)
from .task_kinds import TaskKind, task_kind_of
from .validation import (
    MIN_STATE_VERSION,
    validate_lockout_count,
    validate_streak,
)

if TYPE_CHECKING:
    from typing import Any

    from .task_sets import TaskSet


@dataclass(frozen=True)
class Child:
    """A child enrolled in the LernTausch rotation."""

    child_id: str
    name: str
    grade: int
    privileges: tuple[str, ...] = ()
    ha_user_id: str | None = None
    locked_until: str | None = None
    # The person behind the child. The birth year is what the class
    # (Jahrgangsstufe) is derived from (``logic/school.py``), the school type is
    # the school the child attends -- both are facts about the person, not
    # about the learning rotation.
    birth_year: int | None = None
    school_type: str | None = None
    # The strikes of the child (the lockout grows with every strike and
    # ``reset_lockout`` sets them back) and the streak account of the child (the
    # class follows it: two correct answers in a row raise the class, two wrong
    # answers in a row lower it, a mixed pair leaves it standing).
    lockout_count: int = 0
    streak: int = 0
    # The per-child task
    # filters. A non-empty **whitelist** restricts the candidates first, the
    # blacklist removes afterwards -- the order is decided in §13.1 and lives
    # in :mod:`logic/selector`, which is the only place that picks a task.
    # Both halves are optional the same way AP13's ``ha_user_id`` is, so a
    # document written before AP58 still loads -- and keeps behaving: an
    # empty list filters nothing.
    allowed_task_ids: tuple[str, ...] = ()
    allowed_topics: tuple[str, ...] = ()
    blocked_task_ids: tuple[str, ...] = ()
    blocked_topics: tuple[str, ...] = ()


@dataclass(frozen=True)
class Task:
    """A concrete learning task: kind discriminator plus generic payload."""

    task_id: str
    kind: TaskKind
    payload: dict[str, Any]


@dataclass(frozen=True)
class TaskResult:
    """The outcome of one challenge for one child."""

    challenge_id: str
    child_id: str
    task_id: str
    correct: bool
    attempts: int
    given_answer: object = None
    resolved_at: str = ""
    # Whether the answer was
    # approved. ``auto`` is the value of every result written before AP59 and of
    # a rule that asks for no confirmation, so those documents load and behave
    # unchanged; ``pending``/``granted``/``denied`` are the parent's decision.
    approval: Approval = Approval.AUTO

    @property
    def approved(self) -> bool | None:
        """Return ``True``/``False`` for a decision, ``None`` while it waits."""
        if self.approval is Approval.PENDING:
            return None
        return self.approval is not Approval.DENIED


@dataclass(frozen=True)
class Challenge:
    """A task handed to a child together with its attempt window."""

    challenge_id: str
    child_id: str
    task: Task
    max_attempts: int
    expiry_minutes: int
    attempts_used: int = 0
    issued_at: str = ""


@dataclass(frozen=True)
class Rule:
    """A privilege unlocked by completing a set of tasks."""

    rule_id: str
    privilege: str
    task_ids: tuple[str, ...]
    max_attempts: int
    expiry_minutes: int
    lockout_minutes: int
    # A correct answer to one of the rule's tasks waits for
    # a parent before the privilege is unlocked. Absent in a rule from before
    # AP59 -- such a rule never asked, so it keeps unlocking on its own.
    require_approval: bool = False


@dataclass(frozen=True)
class State:
    """Root document persisted as JSON under ``lerntausch.data``."""

    version: int = MIN_STATE_VERSION
    children: tuple[Child, ...] = ()
    tasks: tuple[Task, ...] = ()
    rules: tuple[Rule, ...] = ()
    challenges: tuple[Challenge, ...] = ()
    results: tuple[TaskResult, ...] = ()
    #: The configured task sets: copied from the subentries, never stored.
    task_sets: tuple[TaskSet, ...] = ()


def _encode(value: Any) -> Any:
    """Convert any model value to a plain JSON-serializable structure."""
    if isinstance(value, StrEnum):
        return value.value
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _encode(getattr(value, field.name)) for field in fields(value)}
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_encode(item) for item in value]
    if isinstance(value, Mapping):
        return {key: _encode(item) for key, item in value.items()}
    msg = f"cannot JSON-encode value of type {type(value).__name__}: only plain JSON allowed"
    raise ValueError(msg)


def to_json(model: object) -> dict[str, Any]:
    """Encode any model instance as a plain JSON-serializable dict."""
    encoded = _encode(model)
    if not isinstance(encoded, dict):
        msg = f"cannot JSON-encode bare value {model!r}; expected a model instance"
        raise ValueError(msg)
    return encoded


def state_to_json(state: State) -> dict[str, Any]:
    """Encode the stored document; the task sets are config and stay out of it."""
    encoded = to_json(state)
    encoded.pop("task_sets", None)
    return encoded


def state_to_json_text(state: State) -> str:
    """Serialize a state document to JSON text with deterministic key order."""
    return json.dumps(state_to_json(state), ensure_ascii=False, indent=2)


def state_from_json_text(text: str) -> State:
    """Parse JSON text into a validated state document."""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        msg = f"state: invalid JSON text: {exc}"
        raise ValueError(msg) from exc
    return state_from_json(parsed)


def _as_count(mapping: Mapping[str, object], key: str) -> int:
    """
    Read a counter field, defaulting to 0 for a document written without it.

    The counters of AP38 (``lockout_count``, ``streak``) are optional: a state
    document written before AP38 does not carry them, and it still has to load.
    """
    value = mapping.get(key, 0)
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{key}: expected an integer, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def child_from_json(data: object) -> Child:
    """Build a validated ``Child`` from a plain dict or raise ``ValueError``."""
    mapping = _as_mapping(data, "child")
    _expect_keys(
        mapping,
        Child,
        "child",
        optional=(
            "ha_user_id",
            "birth_year",
            "school_type",
            "lockout_count",
            "streak",
            "allowed_task_ids",
            "allowed_topics",
            "blocked_task_ids",
            "blocked_topics",
        ),
    )
    child = Child(
        child_id=_as_str(mapping, "child_id"),
        name=_as_str(mapping, "name"),
        grade=_as_int(mapping, "grade"),
        privileges=_as_str_tuple(mapping, "privileges"),
        ha_user_id=_as_optional_str(mapping, "ha_user_id"),
        locked_until=_as_optional_str(mapping, "locked_until"),
        birth_year=_as_optional_int(mapping, "birth_year"),
        school_type=_as_optional_str(mapping, "school_type"),
        lockout_count=validate_lockout_count(_as_count(mapping, "lockout_count")),
        streak=validate_streak(_as_count(mapping, "streak")),
        allowed_task_ids=_as_optional_str_tuple(mapping, "allowed_task_ids"),
        allowed_topics=_as_optional_str_tuple(mapping, "allowed_topics"),
        blocked_task_ids=_as_optional_str_tuple(mapping, "blocked_task_ids"),
        blocked_topics=_as_optional_str_tuple(mapping, "blocked_topics"),
    )
    validate_child(child)
    return child


def task_from_json(data: object) -> Task:
    """Build a validated ``Task`` from a plain dict or raise ``ValueError``."""
    mapping = _as_mapping(data, "task")
    _expect_keys(mapping, Task, "task")
    task = Task(
        task_id=_as_str(mapping, "task_id"),
        kind=task_kind_of(_as_str(mapping, "kind")),
        payload=_as_payload(mapping, "payload"),
    )
    validate_task(task)
    return task


def task_result_from_json(data: object) -> TaskResult:
    """Build a validated ``TaskResult`` from a plain dict or raise ``ValueError``."""
    mapping = _as_mapping(data, "result")
    _expect_keys(mapping, TaskResult, "result", optional=("approval",))
    result = TaskResult(
        challenge_id=_as_str(mapping, "challenge_id"),
        child_id=_as_str(mapping, "child_id"),
        task_id=_as_str(mapping, "task_id"),
        correct=_as_bool(mapping, "correct"),
        attempts=_as_int(mapping, "attempts"),
        given_answer=_as_json_value(mapping, "given_answer"),
        resolved_at=_as_str(mapping, "resolved_at"),
        approval=approval_of(mapping.get("approval")),
    )
    validate_task_result(result)
    return result


def challenge_from_json(data: object) -> Challenge:
    """Build a validated ``Challenge``, including its task, from a plain dict."""
    mapping = _as_mapping(data, "challenge")
    _expect_keys(mapping, Challenge, "challenge")
    challenge = Challenge(
        challenge_id=_as_str(mapping, "challenge_id"),
        child_id=_as_str(mapping, "child_id"),
        task=task_from_json(mapping["task"]),
        max_attempts=_as_int(mapping, "max_attempts"),
        expiry_minutes=_as_int(mapping, "expiry_minutes"),
        attempts_used=_as_int(mapping, "attempts_used"),
        issued_at=_as_str(mapping, "issued_at"),
    )
    validate_challenge(challenge)
    return challenge


def rule_from_json(data: object) -> Rule:
    """Build a validated ``Rule`` from a plain dict or raise ``ValueError``."""
    mapping = _as_mapping(data, "rule")
    _expect_keys(mapping, Rule, "rule", optional=("require_approval",))
    rule = Rule(
        rule_id=_as_str(mapping, "rule_id"),
        privilege=_as_str(mapping, "privilege"),
        task_ids=_as_str_tuple(mapping, "task_ids"),
        max_attempts=_as_int(mapping, "max_attempts"),
        expiry_minutes=_as_int(mapping, "expiry_minutes"),
        lockout_minutes=_as_int(mapping, "lockout_minutes"),
        require_approval=_as_optional_bool(mapping, "require_approval"),
    )
    validate_rule(rule)
    return rule


def state_from_json(data: object) -> State:
    """Build a validated ``State`` from a plain dict or raise ``ValueError``."""
    mapping = _as_mapping(data, "state")
    _expect_keys(mapping, State, "state", optional=("task_sets",))
    state = State(
        version=_as_int(mapping, "version"),
        children=tuple(child_from_json(item) for item in _as_list(mapping, "children")),
        tasks=tuple(task_from_json(item) for item in _as_list(mapping, "tasks")),
        rules=tuple(rule_from_json(item) for item in _as_list(mapping, "rules")),
        challenges=tuple(challenge_from_json(item) for item in _as_list(mapping, "challenges")),
        results=tuple(task_result_from_json(item) for item in _as_list(mapping, "results")),
    )
    validate_state(state)
    return state


__all__ = [
    "Approval",
    "Challenge",
    "Child",
    "Rule",
    "State",
    "Task",
    "TaskKind",
    "TaskResult",
    "child_from_json",
    "challenge_from_json",
    "rule_from_json",
    "state_from_json",
    "state_from_json_text",
    "state_to_json",
    "state_to_json_text",
    "task_from_json",
    "task_result_from_json",
    "to_json",
    "validate_challenge",
    "validate_child",
    "validate_rule",
    "validate_state",
    "validate_task",
    "validate_task_result",
]

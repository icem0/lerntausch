"""
Object validators for the LernTausch models.

Each validator inspects a model instance, raises ``ValueError`` with a
precise message on invalid data and returns the instance. The model classes
are imported for typing only, so importing this module never triggers a
round trip through ``models.py`` at runtime.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .approval import Approval
from .json_helpers import _require_iso, _require_unique
from .task_kinds import TaskKind
from .validation import (
    MAX_GRADE,
    MIN_GRADE,
    validate_attempt_count,
    validate_birth_year,
    validate_counter,
    validate_expiry_minutes,
    validate_grade,
    validate_lockout_count,
    validate_lockout_minutes,
    validate_max_attempts,
    validate_optional_text,
    validate_points,
    validate_result_attempts,
    validate_school_type,
    validate_streak,
    validate_text,
    validate_version,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .models import Challenge, Child, Rule, State, Task, TaskResult


def validate_child(child: Child) -> Child:
    """Check a child object and return it, raising ValueError on bad data."""
    validate_text(child.child_id, "child.child_id")
    validate_text(child.name, "child.name")
    validate_grade(child.grade, "child.grade")
    validate_optional_text(child.locked_until, "child.locked_until")
    if child.locked_until is not None:
        _require_iso(child.locked_until, "child.locked_until")
    if child.ha_user_id is not None:
        validate_text(child.ha_user_id, "child.ha_user_id")
    if child.birth_year is not None:
        validate_birth_year(child.birth_year)
    if child.school_type is not None:
        validate_school_type(child.school_type)
    validate_lockout_count(child.lockout_count, "child.lockout_count")
    validate_streak(child.streak, "child.streak")
    # The gamification of AP86: counters that count and a day that is a date.
    validate_points(child.points, "child.points")
    validate_counter(child.total_solved, "child.total_solved")
    validate_counter(child.total_correct, "child.total_correct")
    validate_counter(child.day_streak, "child.day_streak")
    if child.last_active_day is not None:
        validate_text(child.last_active_day, "child.last_active_day")
    _require_unique("child.badges", child.badges)
    _require_unique("child.privileges", child.privileges)
    # The four filter lists. An empty list means "no filter"
    # and is therefore valid; inside a list every entry has to be a real,
    # distinct name -- a whitelist that names the same task twice restricts
    # nothing more than naming it once, and a blacklist that does so is a
    # setting the user cannot read off the form any more.
    for label, names in (
        ("child.allowed_task_ids", child.allowed_task_ids),
        ("child.allowed_topics", child.allowed_topics),
        ("child.blocked_task_ids", child.blocked_task_ids),
        ("child.blocked_topics", child.blocked_topics),
    ):
        _require_unique(label, names)
        for index, name in enumerate(names):
            validate_text(name, f"{label}[{index}]")
    return child


def validate_task(task: Task) -> Task:
    """
    Check a task object and return it.

    The basic payload sanity is enforced here; the kind-specific payload schema
    belongs to the checkers and generators of the later APs.

    Since AP33 the **class** a configured task names in its payload is checked
    too (1..12), and the kind-specific fields are checked **here** and not only
    when the child answers -- a broken task must not reach a child.
    """
    validate_text(task.task_id, "task.task_id")
    validate_text(task.payload.get("question"), "task.payload['question']")
    _validate_task_grade(task)
    if task.kind is TaskKind.MC:
        options = task.payload.get("options")
        if not isinstance(options, (list, tuple)) or not options:
            msg = "task.payload['options']: multiple choice tasks need a non-empty option list"
            raise ValueError(msg)
        for index, option in enumerate(options):
            validate_text(option, f"task.payload['options'][{index}]")
        _validate_task_correct(task, options)
    if task.kind is TaskKind.VOCAB:
        validate_text(task.payload.get("word"), "task.payload['word']")
        answers = task.payload.get("answers")
        if answers is not None:
            if not isinstance(answers, (list, tuple)) or not answers:
                msg = "task.payload['answers']: vocabulary tasks need a non-empty answer list"
                raise ValueError(msg)
            for index, answer in enumerate(answers):
                validate_text(answer, f"task.payload['answers'][{index}]")
    return task


def _validate_task_grade(task: Task) -> None:
    """Check the class a task names in its payload (1..12), if it names one."""
    grade = task.payload.get("grade")
    if grade is None:
        return
    if isinstance(grade, bool) or not isinstance(grade, int):
        msg = f"task.payload['grade']: expected an integer, got {type(grade).__name__}"
        raise ValueError(msg)
    if grade < MIN_GRADE or grade > MAX_GRADE:
        msg = (
            f"task.payload['grade']: grade must be between {MIN_GRADE} and "
            f"{MAX_GRADE}, got {grade}"
        )
        raise ValueError(msg)


def _validate_task_correct(task: Task, options: Sequence[object]) -> None:
    """
    Check that a multiple choice task names one of its own options as correct.

    ``correct`` is optional -- a task may be stored before the parent names the
    right option. But **when** it is named, it has to be one of the options: a
    task naming an answer that is not among them is unanswerable, and the child
    would find that out the hard way.
    """
    correct = task.payload.get("correct")
    if correct is None:
        return
    if isinstance(correct, int) and not isinstance(correct, bool):
        if not 0 <= correct < len(options):
            msg = (
                f"task.payload['correct']: index {correct} is outside the "
                f"{len(options)} options"
            )
            raise ValueError(msg)
        return
    validate_text(correct, "task.payload['correct']")
    texts = [str(option).strip().casefold() for option in options]
    if str(correct).strip().casefold() not in texts:
        msg = f"task.payload['correct']: {correct!r} is not one of the options"
        raise ValueError(msg)


def validate_task_result(result: TaskResult) -> TaskResult:
    """Check a task result object and return it."""
    validate_text(result.challenge_id, "result.challenge_id")
    validate_text(result.child_id, "result.child_id")
    validate_text(result.task_id, "result.task_id")
    validate_result_attempts(result.attempts, "result.attempts")
    _require_iso(result.resolved_at, "result.resolved_at")
    if result.correct and result.given_answer is None:
        msg = "result: a correct result must record the given answer"
        raise ValueError(msg)
    # Only a **correct** answer can wait for or carry an approval --
    # a wrong answer has no privilege to confirm.
    if not result.correct and result.approval is not Approval.AUTO:
        msg = f"result: a wrong answer cannot carry the approval {result.approval.value!r}"
        raise ValueError(msg)
    return result


def validate_challenge(challenge: Challenge) -> Challenge:
    """Check a challenge object, including its embedded task, and return it."""
    validate_text(challenge.challenge_id, "challenge.challenge_id")
    validate_text(challenge.child_id, "challenge.child_id")
    validate_task(challenge.task)
    validate_max_attempts(challenge.max_attempts, "challenge.max_attempts")
    validate_expiry_minutes(challenge.expiry_minutes, "challenge.expiry_minutes")
    used = validate_attempt_count(challenge.attempts_used, "challenge.attempts_used")
    if used > challenge.max_attempts:
        msg = "challenge: more attempts used than allowed"
        raise ValueError(msg)
    _require_iso(challenge.issued_at, "challenge.issued_at")
    return challenge


def validate_rule(rule: Rule) -> Rule:
    """Check a rule object and return it."""
    validate_text(rule.rule_id, "rule.rule_id")
    validate_text(rule.privilege, "rule.privilege")
    if not rule.task_ids:
        msg = "rule: at least one task id is required"
        raise ValueError(msg)
    _require_unique("rule.task_ids", rule.task_ids)
    validate_max_attempts(rule.max_attempts, "rule.max_attempts")
    validate_expiry_minutes(rule.expiry_minutes, "rule.expiry_minutes")
    validate_lockout_minutes(rule.lockout_minutes, "rule.lockout_minutes")
    if not isinstance(rule.require_approval, bool):
        msg = "rule: require_approval must be a boolean"
        raise ValueError(msg)
    return rule


def _validate_members(state: State) -> None:
    """Validate every member document of the state."""
    for child in state.children:
        validate_child(child)
    for task in state.tasks:
        validate_task(task)
    for rule in state.rules:
        validate_rule(rule)
    for challenge in state.challenges:
        validate_challenge(challenge)
    for result in state.results:
        validate_task_result(result)


def _validate_unique_ids(state: State) -> None:
    """Ensure identifiers are unique within each collection."""
    _require_unique("state.child_id", tuple(child.child_id for child in state.children))
    _require_unique("state.task_id", tuple(task.task_id for task in state.tasks))
    _require_unique("state.rule_id", tuple(rule.rule_id for rule in state.rules))
    _require_unique(
        "state.challenge_id",
        tuple(challenge.challenge_id for challenge in state.challenges),
    )
    _require_unique(
        "state.result.challenge_id",
        tuple(result.challenge_id for result in state.results),
    )
    _require_unique("state.privilege", tuple(rule.privilege for rule in state.rules))
    linked = tuple(child.ha_user_id for child in state.children if child.ha_user_id is not None)
    _require_unique("state.ha_user_id", linked)


def _validate_challenge_refs(state: State, child_ids: set[str], task_ids: set[str]) -> None:
    """Ensure challenges reference known children and tasks."""
    for challenge in state.challenges:
        if challenge.child_id not in child_ids:
            msg = f"challenge {challenge.challenge_id}: unknown child_id {challenge.child_id!r}"
            raise ValueError(msg)
        if challenge.task.task_id not in task_ids:
            msg = (
                f"challenge {challenge.challenge_id}: unknown task_id {challenge.task.task_id!r}"
            )
            raise ValueError(msg)


def _validate_rule_refs(state: State, task_ids: set[str]) -> None:
    """Ensure rules reference known tasks."""
    for rule in state.rules:
        unknown = sorted(task_id for task_id in rule.task_ids if task_id not in task_ids)
        if unknown:
            msg = f"rule {rule.rule_id}: unknown task_ids {unknown}"
            raise ValueError(msg)


def _validate_result_refs(
    state: State,
    child_ids: set[str],
    task_ids: set[str],
    challenge_ids: set[str],
) -> None:
    """Ensure results reference a known challenge, child and task."""
    for result in state.results:
        if result.challenge_id not in challenge_ids:
            msg = f"result {result.challenge_id}: unknown challenge_id {result.challenge_id!r}"
            raise ValueError(msg)
        if result.child_id not in child_ids:
            msg = f"result for {result.challenge_id}: unknown child_id {result.child_id!r}"
            raise ValueError(msg)
        if result.task_id not in task_ids:
            msg = f"result for {result.challenge_id}: unknown task_id {result.task_id!r}"
            raise ValueError(msg)


def validate_state(state: State) -> State:
    """Validate a whole document: members valid, ids unique, references resolve."""
    validate_version(state.version, "state.version")
    _validate_members(state)
    _validate_unique_ids(state)
    child_ids = {child.child_id for child in state.children}
    task_ids = {task.task_id for task in state.tasks}
    challenge_ids = {challenge.challenge_id for challenge in state.challenges}
    _validate_challenge_refs(state, child_ids, task_ids)
    _validate_rule_refs(state, task_ids)
    _validate_result_refs(state, child_ids, task_ids, challenge_ids)
    return state

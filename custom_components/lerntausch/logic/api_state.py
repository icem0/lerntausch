"""
The **document** half of the logic package's public API (AP02 through AP06).

The state document and the transitions that write it: the models of AP02 with
their JSON roundtrip, the validators, the challenge lifecycle (``Workflow``
with its phases and the **AP59** approval transitions), the result history and
its window, the progress of a child (streak and lockout, **AP38**) and the
school helpers.

The names live here so that :mod:`custom_components.lerntausch.logic` -- the
public API of the logic layer -- stays a thin facade; a caller still imports
them from the package alone.
"""

from __future__ import annotations

from .approval import Approval, approval_of, is_approved, is_pending
from .approvals import approve_result, deny_result, pending_approvals
from .badges import BADGES, Badge, BadgeFacts, badge_catalog, badge_def, new_badges
from .grades import (
    DEFAULT_GRADE_WINDOW,
    GRADE_MAX,
    GRADE_MIN,
    GRADE_THRESHOLDS,
    grade_for,
    subject_grade,
    subject_grades,
)
from .history import history_days_from_options, prune_history
from .models import (
    Challenge,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    TaskResult,
    challenge_from_json,
    child_from_json,
    rule_from_json,
    state_from_json,
    state_from_json_text,
    state_to_json,
    state_to_json_text,
    task_from_json,
    task_result_from_json,
    to_json,
    validate_challenge,
    validate_child,
    validate_rule,
    validate_state,
    validate_task,
    validate_task_result,
)
from .points import (
    LEVEL_THRESHOLDS,
    Level,
    ScoringRules,
    day_streak_update,
    level_of,
    points_for,
)
from .progress import (
    apply_lockout,
    counts_for_class,
    fold_answer,
    lockout_minutes_for,
    reset_lockout,
)
from .school import (
    SCHOOL_TYPES,
    SchoolType,
    class_for_birth_year,
    school_type_label,
    school_year_start,
)
from .validation import (
    MAX_GRADE,
    MAX_LOCKOUT_MINUTES,
    MIN_BIRTH_YEAR,
    MIN_EXPIRY_MINUTES,
    MIN_GRADE,
    MIN_LOCKOUT_MINUTES,
    MIN_MAX_ATTEMPTS,
    MIN_STATE_VERSION,
    clamp_streak,
    validate_attempt_count,
    validate_expiry_minutes,
    validate_grade,
    validate_lockout_count,
    validate_lockout_minutes,
    validate_max_attempts,
    validate_result_attempts,
    validate_streak,
    validate_text,
    validate_version,
)
from .workflow import (
    ChallengeExpiredError,
    ChallengePhase,
    Workflow,
)
from .workflow_phases import advance_expiry, is_expiry_miss

__all__ = [
    "BADGES",
    "DEFAULT_GRADE_WINDOW",
    "GRADE_MAX",
    "GRADE_MIN",
    "GRADE_THRESHOLDS",
    "LEVEL_THRESHOLDS",
    "MAX_GRADE",
    "MAX_LOCKOUT_MINUTES",
    "MIN_BIRTH_YEAR",
    "MIN_EXPIRY_MINUTES",
    "MIN_GRADE",
    "MIN_LOCKOUT_MINUTES",
    "MIN_MAX_ATTEMPTS",
    "MIN_STATE_VERSION",
    "SCHOOL_TYPES",
    "Approval",
    "Badge",
    "BadgeFacts",
    "Challenge",
    "ChallengeExpiredError",
    "ChallengePhase",
    "Child",
    "Level",
    "Rule",
    "SchoolType",
    "ScoringRules",
    "State",
    "Task",
    "TaskKind",
    "TaskResult",
    "Workflow",
    "advance_expiry",
    "apply_lockout",
    "approval_of",
    "approve_result",
    "badge_catalog",
    "badge_def",
    "challenge_from_json",
    "child_from_json",
    "clamp_streak",
    "class_for_birth_year",
    "counts_for_class",
    "day_streak_update",
    "deny_result",
    "fold_answer",
    "grade_for",
    "history_days_from_options",
    "is_approved",
    "is_expiry_miss",
    "is_pending",
    "level_of",
    "lockout_minutes_for",
    "new_badges",
    "pending_approvals",
    "points_for",
    "prune_history",
    "reset_lockout",
    "rule_from_json",
    "school_type_label",
    "school_year_start",
    "state_from_json",
    "state_from_json_text",
    "state_to_json",
    "state_to_json_text",
    "subject_grade",
    "subject_grades",
    "task_from_json",
    "task_result_from_json",
    "to_json",
    "validate_attempt_count",
    "validate_challenge",
    "validate_child",
    "validate_expiry_minutes",
    "validate_grade",
    "validate_lockout_count",
    "validate_lockout_minutes",
    "validate_max_attempts",
    "validate_result_attempts",
    "validate_rule",
    "validate_state",
    "validate_streak",
    "validate_task",
    "validate_task_result",
    "validate_text",
    "validate_version",
]

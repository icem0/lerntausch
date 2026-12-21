"""
The public API of the logic package must stay complete (AP02 through AP06).

``custom_components.lerntausch.logic`` is the *only* import path the
integration layer uses: it re-exports the domain models and their JSON
roundtrip, the validation, the answer checkers, the math generators, the
selector, the challenge lifecycle, the config-entry options, the result
history, the config-subentry helpers, the task catalog, the per-child task
filters and the notification matrix -- the whole surface of the logic layer in
one place.

That surface is split over four topical modules (``api_state``,
``api_content``, ``api_config``, ``api_rewards``) so that no module of the
package grows past the repository's 400-line budget. The split is only worth
anything if it loses nothing, so this test pins it: every name the package
exported before the split is still exported now, every one of them is really
there (not just listed), and ``from ...logic import <name>`` still works for
each of them.

The names are pinned as a set, because the *order* of ``__all__`` is an
implementation detail of the split while the *set* is the contract.
"""

from __future__ import annotations

import importlib

from custom_components.lerntausch.logic import (
    api_config,
    api_content,
    api_rewards,
    api_state,
)

#: The public surface of the logic package, name by name.
EXPECTED_API: frozenset[str] = frozenset(
    {
        "ACTION_KEY",
        "ASSIGNMENT_ID_PREFIX",
        "ASSIGNMENT_SUBENTRY_TYPE",
        "DEFAULT_GRADE_WINDOW",
        "DEFAULT_PASS_GRADE",
        "GRADE_MAX",
        "GRADE_MIN",
        "GRADE_THRESHOLDS",
        "GRADE_WINDOW_KEY",
        "MAX_PASS_GRADE",
        "MIN_PASS_GRADE",
        "ExerciseAssignment",
        "assignment_active",
        "assignment_from_subentry",
        "assignment_id_for",
        "assignment_in_window",
        "assignment_to_subentry",
        "assignments_from_subentries",
        "grade_for",
        "grade_window_from_options",
        "normalise_assignment_data",
        "reconcile_assignments",
        "subject_grade",
        "subject_grades",
        "ADAPTIVE_STREAK",
        "ALLOWED_TASK_IDS_KEY",
        "ALLOWED_TOPICS_KEY",
        "BADGES",
        "BADGES_ENABLED_KEY",
        "BONUS_FIRST_TRY_KEY",
        "DAILY_GOAL_KEY",
        "POINTS_PER_CORRECT_KEY",
        "STREAK_BONUS_KEY",
        "STREAK_BONUS_MAX_KEY",
        "CHOREOPS_ENABLED_KEY",
        "APPROVER_NAME_KEY",
        "Approval",
        "Assignment",
        "BIRTH_YEAR_KEY",
        "BLOCKED_TASK_IDS_KEY",
        "BLOCKED_TOPICS_KEY",
        "BONUS_NAME_KEY",
        "Badge",
        "BadgeFacts",
        "CATALOG_SUBJECTS",
        "CATALOG_TASKS",
        "CATALOG_TOPICS",
        "CHILD_DATA_KEYS",
        "CHILD_ID_KEY",
        "CHILD_REQUIRED_KEYS",
        "CHILD_ROLE",
        "CHILD_SUBENTRY_TYPE",
        "CHOREOPS_APPROVER",
        "CHOREOPS_DATA_KEYS",
        "CHOREOPS_ENTRY_ID_KEY",
        "CHOREOPS_REWARD",
        "CHOREOPS_REWARD_DATA_KEYS",
        "CHOREOPS_REWARD_REQUIRED_KEYS",
        "CHOREOPS_REWARD_STATUS",
        "CHOREOPS_REWARD_SUBENTRY_TYPE",
        "CHOREOPS_REQUIRED_KEYS",
        "CHOREOPS_SUBENTRY_TYPE",
        "CHOREOPS_USER",
        "COST_OVERRIDE_KEY",
        "CatalogSubject",
        "CatalogTask",
        "Challenge",
        "ChallengeExpiredError",
        "ChallengePhase",
        "CheckResult",
        "Child",
        "ChoreOpsEntity",
        "ChoreOpsLink",
        "ChoreOpsReward",
        "ENTITY_ID_KEY",
        "EXPIRY_MINUTES_KEY",
        "FILTER_KEYS",
        "GRADE_KEY",
        "GRADE_SCHOOL_YEAR_KEY",
        "HA_USER_ID_KEY",
        "KIND_KEY",
        "LEVEL_THRESHOLDS",
        "LOCKOUT_MINUTES_KEY",
        "MATH_TOLERANCE",
        "MATRIX_PREFIX",
        "MAX_ATTEMPTS_KEY",
        "MAX_GRADE",
        "MAX_LOCKOUT_MINUTES",
        "MAX_TABLE",
        "MIN_BIRTH_YEAR",
        "MIN_EXPIRY_MINUTES",
        "MIN_GRADE",
        "MIN_HISTORY_DAYS",
        "MIN_LOCKOUT_MINUTES",
        "MIN_MAX_ATTEMPTS",
        "MIN_STATE_VERSION",
        "MIN_TABLE",
        "Level",
        "MathDifficulty",
        "NAME_KEY",
        "NO_REVERT_ACTION",
        "OPTION_KEYS",
        "OWN_VIEW_KEY",
        "PARENT_APPROVERS_KEY",
        "PARENT_DATA_KEYS",
        "PARENT_REQUIRED_KEYS",
        "PARENT_ROLE",
        "PARENT_SUBENTRY_TYPE",
        "PAYLOAD_KEY",
        "PIN_KEY",
        "PRIVILEGE_KEY",
        "PRIVILEGES_KEY",
        "QUESTION_KEY",
        "QUIET_CHILD_KEY",
        "QUIET_PARENT_KEY",
        "REQUIRE_APPROVAL_KEY",
        "REVERT_ACTION_KEY",
        "REWARD_ACTIONS",
        "REWARD_DATA_KEYS",
        "REWARD_ENTITY_DOMAINS",
        "REWARD_NAME_KEY",
        "REWARD_REQUIRED_KEYS",
        "REWARD_SOURCE_CHOREOPS",
        "REWARD_SOURCE_SERVICE",
        "REWARD_SOURCES",
        "REWARD_STATUS_SUFFIX",
        "REWARD_SUBENTRY_TYPE",
    "LEGACY_APPROVER_KEYS",
        "RULE_DATA_KEYS",
        "RULE_ID_KEY",
        "RULE_REQUIRED_KEYS",
        "RULE_SUBENTRY_TYPE",
        "Parent",
        "Reward",
        "RewardAction",
        "RewardRequest",
        "RewardRequests",
        "Rule",
        "SCHOOL_TYPES",
        "ScoringRules",
        "SCHOOL_TYPE_KEY",
        "SchoolType",
        "State",
        "TASK_DATA_KEYS",
        "TASK_IDS_KEY",
        "TASK_ID_KEY",
        "TASK_REQUIRED_KEYS",
        "TASK_SUBENTRY_TYPE",
        "Task",
        "TaskKind",
        "TaskResult",
        "USER_NAME_KEY",
        "VALUE_KEY",
        "Workflow",
        "advance_expiry",
        "allocate",
        "apply_lockout",
        "approval_of",
        "badge_catalog",
        "badge_def",
        "approve_result",
        "badges_enabled_from_options",
        "choreops_enabled_from_options",
        "budgets_from_options",
        "catalog_for",
        "catalog_id",
        "catalog_subjects",
        "catalog_tasks",
        "catalog_topic_label",
        "catalog_topic_options",
        "catalog_topics",
        "catalog_topics_of",
        "challenge_from_json",
        "check",
        "check_math",
        "check_mc",
        "check_vocab",
        "child_from_json",
        "child_from_subentry",
        "child_id_for",
        "child_id_from_name",
        "child_to_subentry",
        "children_from_subentries",
        "choreops_link_from_subentry",
        "choreops_link_to_subentry",
        "choreops_links_from_subentries",
        "choreops_reward_from_subentry",
        "choreops_reward_to_subentry",
        "choreops_rewards_from_subentries",
        "clamp_streak",
        "class_after_school_year_change",
        "class_for_birth_year",
        "configured_class",
        "counts_for_class",
        "day_streak_update",
        "daily_goal_from_options",
        "deliver",
        "denied_privileges",
        "deny_result",
        "effective_grade",
        "eligible_children",
        "entity_domain",
        "entity_parts",
        "entry_budgets",
        "expired_privileges",
        "filter_lists",
        "filters_configured",
        "fold_answer",
        "generate_allocation",
        "generate_math_batch",
        "generate_math_task",
        "grade_matches",
        "granted_pairs",
        "solved_pairs",
        "solved_privileges",
        "history_days_from_options",
        "is_approved",
        "is_expiry_miss",
        "is_pending",
        "level_of",
        "lockout_minutes_for",
        "math_capacity",
        "math_difficulty",
        "matrix_from_switches",
        "matrix_keys",
        "new_badges",
        "next_grade",
        "normalise_choreops_link_data",
        "normalise_choreops_reward_data",
        "normalise_child_data",
        "normalise_matrix",
        "normalise_options",
        "normalise_parent_data",
        "normalise_reward_data",
        "normalise_rule_data",
        "normalise_task_data",
        "notify_allowed",
        "notify_matrix_from_options",
        "options_defaults",
        "options_suggestions",
        "parent_account_ids",
        "parent_conflicts",
        "parent_from_subentry",
        "parent_id_for",
        "parent_notify_targets",
        "parent_receives_notes",
        "parent_shared_target_notes",
        "parent_to_subentry",
        "parents_from_subentries",
        "parents_without_child_accounts",
        "parse_choreops_entity",
        "parse_filter_list",
        "pending_approvals",
        "points_for",
        "privileges_for_task",
        "prune_history",
        "quiet_hours_from_options",
        "quiet_window",
        "quiet_window_text",
        "reconcile_children",
        "reconcile_tasks_and_rules",
        "request_task",
        "reset_lockout",
        "results_for_child",
        "reward_event_data",
        "reward_from_subentry",
        "reward_payload",
        "reward_service",
        "reward_to_subentry",
        "reverted_privileges",
        "rewards_from_subentries",
        "scoring_rules_from_options",
        "rule_for_privilege",
        "rule_from_json",
        "rule_from_subentry",
        "rule_id_for",
        "rule_to_subentry",
        "rules_from_subentries",
        "school_type_label",
        "school_year_start",
        "seeded_random",
        "state_from_json",
        "state_from_json_text",
        "state_to_json",
        "state_to_json_text",
        "switch_key",
        "task_allowed",
        "TASK_SET_SUBENTRY_TYPE",
        "TaskSet",
        "normalise_task_set_data",
        "offered_task_ids",
        "reconcile_task_sets",
        "set_reaches",
        "task_offered",
        "GENERATE_MATH_KEY",
        "set_id_for_name",
        "sets_of_task",
        "task_set_from_subentry",
        "task_set_to_subentry",
        "task_sets_from_subentries",
        "task_from_catalog",
        "task_from_json",
        "task_from_subentry",
        "task_grade",
        "task_id_for",
        "task_id_from_payload",
        "task_result_from_json",
        "task_title",
        "task_to_subentry",
        "tasks_from_subentries",
        "to_json",
        "unlocked_privileges",
        "usable_choreops_links_from_subentries",
        "usable_choreops_rewards_from_subentries",
        "usable_parents_from_subentries",
        "usable_rewards_from_subentries",
        "validate_attempt_count",
        "validate_challenge",
        "validate_child",
        "validate_expiry_minutes",
        "validate_grade",
        "validate_history_days",
        "validate_lockout_count",
        "validate_lockout_minutes",
        "validate_max_attempts",
        "validate_options",
        "validate_palette",
        "validate_quiet_hours",
        "validate_result_attempts",
        "validate_reward",
        "validate_rule",
        "validate_state",
        "validate_streak",
        "validate_task",
        "validate_task_result",
        "validate_text",
        "validate_version",
    }
)

#: The slices the package's public API is split over.
SLICES = (api_config, api_content, api_rewards, api_state)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_the_package_exports_exactly_the_pinned_api() -> None:
    """The public API of the package is the pinned one -- no name lost, none added."""
    logic = importlib.import_module("custom_components.lerntausch.logic")

    expect(
        set(logic.__all__) == set(EXPECTED_API),
        f"the exported names differ: "
        f"missing {sorted(set(EXPECTED_API) - set(logic.__all__))}, "
        f"added {sorted(set(logic.__all__) - set(EXPECTED_API))}",
    )


def test_every_exported_name_really_exists() -> None:
    """Every name in ``__all__`` is bound in the package -- no empty re-export."""
    logic = importlib.import_module("custom_components.lerntausch.logic")

    missing = [name for name in logic.__all__ if not hasattr(logic, name)]
    expect(not missing, f"the exported names that are not bound: {missing}")


def test_every_exported_name_is_importable() -> None:
    """``from ...logic import <name>`` works for every exported name."""
    logic = importlib.import_module("custom_components.lerntausch.logic")

    broken = []
    for name in logic.__all__:
        try:
            exec(  # noqa: S102 - the statement is the thing under test
                f"from custom_components.lerntausch.logic import {name}",
                {},
            )
        except ImportError:
            broken.append(name)
    expect(not broken, f"the names that cannot be imported: {broken}")


def test_the_slices_cover_the_whole_api() -> None:
    """The four topical slices together carry the whole API -- none is dropped."""
    covered = {name for module in SLICES for name in module.__all__}
    expect(
        covered == set(EXPECTED_API),
        f"the slices cover a different set: "
        f"missing {sorted(set(EXPECTED_API) - covered)}, "
        f"added {sorted(covered - set(EXPECTED_API))}",
    )


def test_the_slices_do_not_overlap() -> None:
    """No name is exported twice -- every name has exactly one home."""
    seen: set[str] = set()
    doubled = []
    for module in SLICES:
        doubled.extend(sorted(seen & set(module.__all__)))
        seen |= set(module.__all__)
    expect(not doubled, f"the names exported twice: {doubled}")

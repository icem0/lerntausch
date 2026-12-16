# ChoreOps API

Technical report on the open-source Home Assistant integration **ChoreOps**, written in
AP08 as the research base for AP09 (`choreops_adapter.py` + repair issue).
All facts below were read from the repository sources listed in §10; code snippets are
copied faithfully from `main` at the commit serving release `1.6.0`.

## 1. Repo identity

| Item | Value |
|------|-------|
| Repository | `ccpk1/ChoreOps` (HACS Custom **integration**) |
| Companion repo | `ccpk1/ChoreOps-Dashboards` (dashboard templates/registry assets only) |
| Author / codeowner | `@ccpk1` (project lead; 196 of 230 commits, `codeowners: ["@ccpk1"]`) |
| Predecessor | ChoreOps is the official evolution of **KidsChores**; original creator `@ad-ha` |
| License | **GPL-3.0** + `NOTICE` (attribution/fork notice) |
| Manifest `version` | **`1.6.0`** |
| Latest GitHub release | `1.6.0`, published 2026-09-29 (later pre-releases `1.5.3-beta.x` were published before it) |
| Repo created / last push | 2026-02-16 / 2026-09-29 (475 stars, 27 forks, 13 open issues at read time) |
| HA minimum | `hacs.json`: `"homeassistant": "2025.6"`, `"hacs": "2.0.5"` |
| Manifest keys | `domain: choreops`, `config_flow: true`, `integration_type: service`, `iot_class: calculated`, `quality_scale: platinum`, `dependencies: ["lovelace"]`, `requirements: ["python-dateutil>=2.9.0"]` |

Storage/schema versioning is independent of the release version:

```python
SCHEMA_VERSION_STORAGE_ONLY: Final = (43)   # 0.5.0b3 checkpoint
SCHEMA_VERSION_BETA4: Final = 44           # Post-migration schema checkpoint.
SCHEMA_VERSION_BETA5: Final = 45           # Legacy schema45 checkpoint.
SCHEMA_VERSION_1_0_0: Final = 100          # First GA schema checkpoint.
SCHEMA_VERSION_1_5_0: Final = 150          # Release 1.5.0 schema checkpoint.
SCHEMA_VERSION_1_5_3: Final = 153          # Release 1.5.3: badge streak_history added.
SCHEMA_VERSION_1_6_0: Final = 160          # Release 1.6.0: pause resume-intent added.
SCHEMA_VERSION_CURRENT: Final = SCHEMA_VERSION_1_6_0
```

A search for `choreops home assistant` returns exactly the two repos above; the common
guess `checkin/ChoreOps` does not exist (HTTP 404).

## 2. Feature surface

**Layout of `custom_components/choreops/`** (source of truth for everything below):

```
__init__.py  config_flow.py  options_flow.py  const.py  type_defs.py  store.py
coordinator.py  entity.py  button.py  calendar.py  datetime.py  select.py
sensor.py  sensor_legacy.py  services.py  services.yaml  diagnostics.py
notification_action_handler.py  data_builders.py
engines/    chore_engine.py  economy_engine.py  gamification_engine.py
            schedule_engine.py  statistics_engine.py
managers/   base_manager.py  chore_manager.py  economy_manager.py
            gamification_manager.py  notification_manager.py  reward_manager.py
            statistics_manager.py  system_manager.py  ui_manager.py  user_manager.py
helpers/    auth_helpers.py  backup_helpers.py  dashboard_builder.py
            dashboard_helpers.py  device_helpers.py  entity_helpers.py
            flow_helpers.py  report_helpers.py  storage_helpers.py
            translation_helpers.py
integrity/  __init__.py  _point_ledger.py  boot_repairs.py
migrations/ modern.py  pre_v50.py  pre_v50_constants.py
dashboards/ registry.json + templates/*.yaml + preferences/*.md + translations/*_dashboard.json
utils/      dt_utils.py  math_utils.py   translations/ + translations_custom/  icons.json
```

Architecture contract (verbatim from `coordinator.py` docstring):

```
Architecture (v0.5.0+):
    - Coordinator = Routing layer (handles persistence, routes to Managers)
    - Managers = Stateful workflows (ChoreManager, EconomyManager, etc.)
    - Engines = Pure logic (ChoreEngine, EconomyEngine, etc.)
```

**Configuration (UI-only, config flow + options flow)**

- **Users/profiles** with capability roles: assignees (doers) vs approvers (admins).
  A user record carries `ha_user_id` (HA account link), `associated_user_ids`,
  `mobile_notify_service`, `use_persistent_notifications`, `notification_priority`
  (`normal|high`), `notification_ttl`, `dashboard_language`, `notif_click_url`,
  `notif_approve_click_url`, `ui_preferences`, `points`, `points_multiplier`.
  Post schema 45 users and assignees share one record shape (`UserData = AssigneeData`).
- **Points economy**: `default_points`, `points_label`, `points_icon`, `approval_reset_type`
  (`at_midnight_once|at_midnight_multi|at_due_date_once|at_due_date_multi|upon_completion|manual`),
  `approval_reset_pending_claim_action` (`hold_pending|clear_pending|auto_approve_pending`).
- **Chores**: name, points, `recurring_frequency` (incl. `custom`, `custom_from_complete`,
  `daily_multi`, period-ends), `applicable_days`, `due_window_offset`,
  `due_reminder_offset`, `completion_criteria`
  (`shared|shared_first|independent|rotation_simple|rotation_smart|rotation_primary_standby|rotation_simple_from_turn_holder`),
  `overdue_handling_type` (8 values), `auto_approve`, `show_on_calendar`,
  `chore_claim_lock_until_window`, per-assignee schedule overrides, notification flags.
- **Rewards** (`cost`, `reward_labels`, `assigned_user_ids`), **penalties/bonuses**
  (points + period tracking), **badges** (`PERIODIC`/`CUMULATIVE` with `target`,
  `reset_schedule`, `awards`, `tracked_chores`, streak history), **achievements**,
  **challenges**.
- Multi-instance support: several config entries per HA instance; every runtime object
  (storage key, dispatcher signal, entity unique_id) is namespaced by `entry_id`.

**Scheduling engine** (`engines/schedule_engine.py::RecurrenceEngine`)

```
Unified scheduling engine using a hybrid approach:
- `dateutil.rrule` for standard patterns (DAILY, WEEKLY, period-ends)
- `dateutil.relativedelta` for month/year clamping (Jan 31 + 1 month = Feb 28)
```

API: `get_next_occurrence`, `get_occurrences`, `has_missed_occurrences`,
`advance_period_end_preserve_time`, `to_rrule_string`, applicable-day snapping.
Time scanning is driven from `ChoreManager` (`CHORE_SCAN_RESULT_OVERDUE`,
`IN_DUE_WINDOW`, `DUE_REMINDER`, `APPROVAL_RESET_SHARED`, `APPROVAL_RESET_INDEPENDENT`)
and a `ChoreTimeEntry` tuple contract
(`user_id`, `chore_id`, `due_dt`, `chore_info`, `time_until_due`).

**Coordinator / timers / events**

- `DataUpdateCoordinator` named `choreops_coordinator`,
  `update_interval = timedelta(minutes=options[CONF_UPDATE_INTERVAL])`,
  `DEFAULT_UPDATE_INTERVAL = 5`.
- Midnight rollover: `SystemManager.async_setup()` owns **all**
  `async_track_time_change` registrations and persists
  `meta.last_midnight_processed`, plus a startup catch-up safety net.
- Persist is debounced: `self._persist_debounce_seconds = 0 if self._test_mode else 5`.

**Storage**

- HA `Store` helper only (no custom file writer): `.storage/choreops/choreops_data_<entry_id>`
  (see §4 for the exact call and arg order).
- `helpers/storage_helpers.py` is the single key helper:

```python
def get_entry_storage_key(entry_id: str) -> str:
    """Return the canonical storage key for a config entry."""
    return f"{const.STORAGE_KEY}_{entry_id}"
```

- `STORAGE_DIRECTORY: Final = "choreops"`, `STORAGE_KEY: Final = "choreops_data"`,
  `STORAGE_VERSION: Final = 1`.
- One-time legacy import from root keys `LEGACY_STORAGE_KEY` /
  `LEGACY_STORAGE_KEY_TRANSITIONAL` (KidsChores migration), pending-flow handoff keys
  `{STORAGE_KEY}_pending_{flow_id}`, and timestamped backups
  (`helpers/backup_helpers.py`, retention cleanup).

**Services (27)** — `hass.services.async_register("choreops", …)`, all accept optional
`config_entry_id` / `config_entry_title` targeting fields:

```
claim_chore  approve_chore  disapprove_chore  create_chore  update_chore  delete_chore
set_chore_due_date  skip_chore_due_date  reschedule_chores_after  reset_overdue_chores
reset_chores_to_pending_state  reset_transactional_data  pause_user_chores
create_reward  update_reward  delete_reward  redeem_reward  approve_reward  disapprove_reward
apply_penalty  apply_bonus  manual_adjust_points  get_ledger  generate_activity_report
manage_ui_control  remove_awarded_badges  repair_badge_streak
set_rotation_turn  reset_rotation  open_rotation_cycle
```

Response-first services exist (`generate_activity_report`, `get_ledger`,
`reschedule_chores_after`, `repair_badge_streak`); `get_ledger` returns
`{assignee_id, assignee_name, count, limit, truncated, summary{total_earned,total_spent,net}, entries[]}`.

**Entities**: platforms `BUTTON, CALENDAR, DATETIME, SELECT, SENSOR`; per-user chore
status sensors + workflow buttons, shared/global chore sensors, points sensors, badge/achievement
sensors, assignee calendars and datetime helpers. Dynamic creation is guarded by
registry lookups (`async_get_entity_id("sensor", DOMAIN, unique_id)`); orphan and
conditional-entity cleanup is centralised in `SystemManager` + `helpers/entity_helpers.py`.

**Notifications (outgoing)**: HA notify services (`"<domain>.<service>"` resolved from
`user.mobile_notify_service`, e.g. `notify.<name>`), tag namespace for idempotent
replacement (`NOTIFY_TAG_PREFIX = "choreops"`, types `pending|rewards|system|status|overdue|due_window`),
importance `min|low|default|high|max` (plus `none` stored-only sentinel), persistent
notifications for approvers, and deep-link action buttons carried as
`extra_data["clickAction"]` / `extra_data["url"]`.

**Notifications (incoming)**: `hass.bus.async_listen("mobile_app_notification_action", …)`
in `async_setup_entry`, routed by `notification_action_handler.py`; action string is
pipe-separated `action_type|entry_id[:8]|user_id|entity_id[|notif_id]`
(e.g. `approve_chore|abc12345|user-123|chore-456`), actions `APPROVE_CHORE`,
`CLAIM_CHORE`, `COMPLETE_FOR_ASSIGNEE`, `DISAPPROVE_CHORE`, `SKIP_CHORE`.

**API surface: no WebSocket.** `grep websocket` over the whole repo (py/yaml/json) returns
nothing. The externally usable surface is: HA **services**, HA **entities** (sensors/buttons/
calendar/select/datetime), **dispatcher signals**, and **Lovelace dashboard templates**
(`dashboards/dashboard_registry.json`, `dashboards/templates/*.yaml`,
`dashboards/translations/<lang>_dashboard.json`). Authorization is enforced by
`helpers/auth_helpers.py` (`AUTH_ACTION_APPROVAL/MANAGEMENT/PARTICIPATION`,
`is_user_authorized_for_action`, `self.hass.auth.async_get_users()`) plus the
"Enforce Authorization for Admin Buttons" option; the wiki explicitly recommends services
over admin buttons for automations.

## 3. Data model sketch (faithful shapes)

**Canonical storage document** (`ChoreOpsStore.get_default_structure()` — "SINGLE SOURCE OF TRUTH"):

```python
return {
    const.DATA_META: {
        const.DATA_META_SCHEMA_VERSION: const.SCHEMA_VERSION_CURRENT,   # "meta"."schema_version" = 160
        const.DATA_META_PENDING_EVALUATIONS: [],
        const.DATA_META_LAST_MIDNIGHT_PROCESSED: None,
        const.DATA_META_SHARED_ADMIN_UI_CONTROL: {},
    },
    const.DATA_USERS: {}, const.DATA_CHORES: {}, const.DATA_BADGES: {},
    const.DATA_REWARDS: {}, const.DATA_PENALTIES: {}, const.DATA_BONUSES: {},
    const.DATA_ACHIEVEMENTS: {}, const.DATA_CHALLENGES: {}, const.DATA_NOTIFICATIONS: {},
}
```

As JSON (bucket keys are `internal_id` UUIDs; value == key invariant enforced by
`_normalize_and_validate_data`):

```json
{
  "meta": {
    "schema_version": 160,
    "pending_evaluations": [],
    "last_midnight_processed": null,
    "shared_admin_ui_control": {}
  },
  "users":         { "<uuid>": { "...": "UserData" } },
  "chores":        { "<uuid>": { "...": "ChoreData" } },
  "badges":        { "<uuid>": { "...": "BadgeData" } },
  "rewards":       { "<uuid>": { "...": "RewardData" } },
  "penalties":     { "<uuid>": { "...": "PenaltyData" } },
  "bonuses":       { "<uuid>": { "...": "BonusData" } },
  "achievements":  { "<uuid>": { "...": "AchievementData" } },
  "challenges":    { "<uuid>": { "...": "ChallengeData" } },
  "notifications": {}
}
```

On disk the document is wrapped by the HA `Store` envelope
`{"version": 1, "minor_version": 1, "key": "choreops/choreops_data_<entry_id>", "data": { … }}`.

**ChoreData** (`custom_components/choreops/type_defs.py`, keys as in `const.py`):

```python
class ChoreData(TypedDict):
    internal_id: str
    name: str
    state: str                              # PENDING, CLAIMED, APPROVED, OVERDUE
    default_points: float
    approval_reset_type: str
    overdue_handling_type: str
    approval_reset_pending_claim_action: str
    description: str
    chore_labels: list[str]
    icon: str
    assigned_assignees: list[str]           # assignee UUIDs
    assigned_user_ids: NotRequired[list[str]]   # Phase 3 key migration target
    recurring_frequency: str
    custom_interval: NotRequired[int | None]
    custom_interval_unit: NotRequired[str | None]
    daily_multi_times: NotRequired[list[str]]   # "HH:MM", DAILY_MULTI frequency
    due_date: NotRequired[str | None]           # ISO datetime
    per_assignee_due_dates: dict[str, str | None]
    applicable_days: list[str]                  # weekday names or ints
    per_assignee_applicable_days: NotRequired[dict[str, list[str]]]
    per_assignee_daily_multi_times: NotRequired[dict[str, list[str]]]
    due_window_offset: NotRequired[str | None]  # "1d 6h 30m" or "0" disabled
    due_reminder_offset: NotRequired[str | None]
    notification_channel: NotRequired[str]
    notification_importance: NotRequired[Literal["none","min","low","default","high","max"]]
    last_completed: NotRequired[str | None]
    last_claimed: NotRequired[str | None]
    approval_period_start: NotRequired[str | None]
    claimed_by: NotRequired[list[str]]
    completed_by: NotRequired[list[str]]
    notify_on_claim: bool
    notify_on_approval: bool
    notify_on_disapproval: bool
    notify_on_overdue: NotRequired[bool]         # v0.5.0-beta4 schema 44+
    notify_on_due_window: NotRequired[bool]
    notify_due_reminder: NotRequired[bool]
    show_on_calendar: NotRequired[bool]
    auto_approve: NotRequired[bool]
    completion_criteria: str                    # SHARED, SHARED_FIRST, INDEPENDENT, ROTATION_*
    rotation_current_assignee_id: NotRequired[str | None]
    rotation_cycle_override: NotRequired[bool]
    chore_claim_lock_until_window: NotRequired[bool]
```

**User/assignee record** (relevant subset, incl. overdue bookkeeping):

```python
class AssigneeData(TypedDict):
    internal_id: str
    name: str
    points: float
    points_multiplier: float
    ha_user_id: NotRequired[str | None]
    mobile_notify_service: str
    use_persistent_notifications: bool
    notification_priority: NotRequired[Literal["normal", "high"]]
    notification_ttl: NotRequired[str]
    ui_preferences: NotRequired[dict[str, Any]]
    badges_earned: dict[str, BadgesEarnedEntry]
    chore_data: NotRequired[dict[str, AssigneeChoreDataEntry]]   # chore_id -> entry
    reward_data: dict[str, AssigneeRewardDataEntry]
    penalty_applies: dict[str, dict[str, Any]]
    bonus_applies: dict[str, dict[str, Any]]
    current_streak: NotRequired[int]
    last_date: NotRequired[str]
    overdue_chores: NotRequired[list[str]]       # chore UUIDs
```

Per-assignee/per-chore tracking entry keys (`const.py` `DATA_USER_CHORE_DATA_*`):

```python
DATA_USER_CHORE_DATA: Final = "chore_data"
DATA_USER_CHORE_DATA_STATE: Final = "state"
DATA_USER_CHORE_DATA_PENDING_CLAIM_COUNT: Final = "pending_claim_count"
DATA_USER_CHORE_DATA_LAST_APPROVED: Final = "last_approved"
DATA_USER_CHORE_DATA_LAST_CLAIMED: Final = "last_claimed"
DATA_USER_CHORE_DATA_LAST_DISAPPROVED: Final = "last_disapproved"
DATA_USER_CHORE_DATA_LAST_OVERDUE: Final = "last_overdue"
DATA_USER_CHORE_DATA_OVERDUE_STARTED_AT: Final = "overdue_started_at"
DATA_USER_CHORE_DATA_LAST_MISSED: Final = "last_missed"
DATA_USER_CHORE_DATA_APPROVAL_PERIOD_START: Final = "approval_period_start"
DATA_USER_CHORE_DATA_PERIODS: Final = "periods"   # daily|weekly|monthly|yearly|all_time
```

Period buckets (`AssigneeChoreDataPeriodEntry`):

```python
class AssigneeChoreDataPeriodEntry(TypedDict, total=False):
    approved: int
    claimed: int
    disapproved: int
    overdue: int
    overdue_duration_total_seconds: int
    overdue_duration_count: int
    overdue_duration_max_seconds: int
    points: float
    longest_streak: int
```

Other entity shapes:

```python
class RewardData(TypedDict):
    internal_id: str
    name: str
    cost: float
    description: str
    icon: str
    reward_labels: list[str]
    assigned_user_ids: list[str]

class PenaltyData(TypedDict):
    internal_id: str
    name: str
    points: float
    description: str
    icon: str
    penalty_labels: list[str]
    periods: NotRequired[dict[str, Any]]

class BadgeData(TypedDict):
    internal_id: str
    name: str
    badge_type: str                  # PERIODIC, CUMULATIVE
    occasion_type: NotRequired[str]
    assigned_user_ids: list[str]
    earned_by: list[str]
    target: BadgeTarget
    reset_schedule: NotRequired[BadgeResetSchedule]
    awards: NotRequired[BadgeAwards]
    tracked_chores: NotRequired[dict[str, list[str]]]
    associated_achievement: NotRequired[str]
    associated_challenge: NotRequired[str]

class ScheduleConfig(TypedDict, total=False):
    frequency: str          # FREQUENCY_* or PERIOD_*_END
    interval: int
    interval_unit: str
    base_date: str          # ISO datetime
    applicable_days: list[int]   # 0=Mon .. 6=Sun
    reference_datetime: str
    daily_multi_times: str       # "08:00|12:00|18:00"
```

**State machine** (`engines/chore_engine.py`):

```python
VALID_TRANSITIONS: dict[str, list[str]] = {
    const.CHORE_STATE_PENDING:  [CHORE_STATE_CLAIMED, CHORE_STATE_OVERDUE],
    const.CHORE_STATE_CLAIMED:  [CHORE_STATE_APPROVED, CHORE_STATE_PENDING, CHORE_STATE_OVERDUE],
    const.CHORE_STATE_APPROVED: [CHORE_STATE_PENDING],
    const.CHORE_STATE_OVERDUE:  [CHORE_STATE_CLAIMED, CHORE_STATE_PENDING, CHORE_STATE_APPROVED],
    const.CHORE_STATE_CLAIMED_IN_PART:  [CHORE_STATE_APPROVED_IN_PART, CHORE_STATE_CLAIMED, CHORE_STATE_PENDING],
    const.CHORE_STATE_APPROVED_IN_PART: [CHORE_STATE_APPROVED, CHORE_STATE_PENDING],
}
```

Full state vocabulary (`const.py`): `pending, claimed, approved, overdue, missed,
claimed_in_part, approved_in_part, independent, unknown, completed, completed_in_part,
completed_by_other, due, waiting, not_my_turn, standby, paused`.

Overdue policy enum (all 8 values):

```python
OVERDUE_HANDLING_AT_DUE_DATE: Final = "at_due_date"
OVERDUE_HANDLING_NEVER_OVERDUE: Final = "never_overdue"
OVERDUE_HANDLING_NEVER_OVERDUE_CLEAR_AT_APPROVAL_RESET: Final = "never_overdue_clear_at_approval_reset"
OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_AT_APPROVAL_RESET: Final = "at_due_date_clear_at_approval_reset"
OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_IMMEDIATE_ON_LATE: Final = "at_due_date_clear_immediate_on_late"
OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_AND_MARK_MISSED: Final = "at_due_date_clear_and_mark_missed"
OVERDUE_HANDLING_AT_DUE_DATE_MARK_MISSED_AND_LOCK: Final = "at_due_date_mark_missed_and_lock"
OVERDUE_HANDLING_AT_DUE_DATE_ALLOW_STEAL: Final = "at_due_date_allow_steal"
DEFAULT_OVERDUE_HANDLING_TYPE: Final = OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_IMMEDIATE_ON_LATE
```

Relaxed overdue types (overdue state but still claimable) — `engines/chore_engine.py`:

```python
_RELAXED_OVERDUE_TYPES: frozenset[str] = frozenset(
    {
        const.OVERDUE_HANDLING_AT_DUE_DATE,
        const.OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_AT_APPROVAL_RESET,
        const.OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_IMMEDIATE_ON_LATE,
        const.OVERDUE_HANDLING_AT_DUE_DATE_CLEAR_AND_MARK_MISSED,
    }
)
```

**Event payloads** (dispatcher signals, namespaced `choreops_{entry_id}_{suffix}`):

```python
class ChoreOverdueEvent(TypedDict, total=False):
    user_id: str
    chore_id: str
    user_name: str
    chore_name: str
    days_overdue: int
    due_date: str                  # ISO
    chore_labels: list[str]
    overdue_message_type: str      # default | steal_available | standby_needed

class ChoreOverdueResolvedEvent(TypedDict, total=False):
    user_id: str
    chore_id: str
    chore_name: str
    overdue_duration_seconds: int
    overdue_started_at: str
    overdue_resolved_at: str
```

Other chore signals: `chore_claimed, chore_approved, chore_points_awarded, chore_completed,
chore_disapproved, chore_undone, chore_claim_undone, chore_overdue, chore_overdue_resolved,
chore_missed, chore_due_reminder, chore_due_window, chore_status_reset, chore_rescheduled,
chore_rotation_advanced`; economy: `points_changed, transaction_failed`;
lifecycle: `data_ready, chores_ready, stats_ready, stats_updated, gamification_ready,
periodic_update, midnight_rollover`; CRUD: `user_created/updated/deleted`.

## 4. API surface LernTausch can reuse / must reimplement

**Reuse the patterns (HA-core primitives, no ChoreOps import):**

- `ConfigFlow(domain=DOMAIN)` with `VERSION = 1`, `OptionsFlowManager`, and an
  `entry.add_update_listener(...)` reload hook (ChoreOps updates
  `coordinator.config_entry = entry` before cleanup).
- `DataUpdateCoordinator` + `entry.runtime_data` (modern, not `hass.data[DOMAIN][entry_id]`).
- `hass.services.async_register(DOMAIN, name, handler, schema=...)` +
  `SupportsResponse` for query services, `ServiceValidationError` with
  `translation_domain`/`translation_key` for actionable errors.
- `homeassistant.helpers.dispatcher` with per-entry signal namespacing
  (`get_event_signal(entry_id, suffix) -> "choreops_{entry_id}_{suffix}"`).
- `EntityRegistry.async_entries_for_config_entry` + `async_get_entity_id(domain, …)` for
  orphan/conditional entity removal; `DeviceRegistry` identifiers `(DOMAIN, identifier)`.
- `hass.async_add_executor_job` for disk work; `entry.async_on_unload(...)` for all
  subscriptions/timers.
- Auth: `hass.auth.async_get_users()` + role/action predicates before mutating state.

**ChoreOps-specific ideas to reimplement (not import):**

- `internal_id == dict key` invariant, re-normalised on every load
  (`_normalize_and_validate_data` overwrites mismatched `internal_id` with the bucket key).
- `meta.schema_version` + explicit migration checkpoints
  (`migrations/modern.py::run_modern_schema_migrations`, `migrations/pre_v50.py`),
  plus acceptance of unknown/legacy schema payloads.
- Dual-identity service fields (`user_id`/`user_name`, `chore_id`/`chore_name`,
  `chore_ids`/`chore_names`) with `["*"]` sentinel for "all".
- Multi-instance targeting (`config_entry_id` / `config_entry_title`) and a
  `hass.data` registration refcount guard for services.
- Debounced persist (`_persist()`, `_persist_and_update()`, 5 s debounce) and
  "persist-then-emit" signal ordering.
- `data_builders.build_*(user_input, existing=None|old)` as single create/update builder
  (create ⇒ UUID + `const.DEFAULT_*`; update ⇒ merge over existing).

**Storage helper call (exact, from `store.py`):**

```python
scoped_storage_key = f"{const.STORAGE_DIRECTORY}/{storage_key}"   # "choreops/choreops_data_<entry_id>"
self._store: Store = Store(hass, const.STORAGE_VERSION, scoped_storage_key)
```

Note the **current core signature is `Store(hass, version: int, key: str, …)`**
(verified in `home-assistant/core` `homeassistant/helpers/storage.py`; the stored
envelope is `{"version","minor_version","key","data"}` and the file path is
`hass.config.path(".storage", key)`). LernTausch's AP07 call
`custom_components/lerntausch/storage.py:35` passes `(hass, STORAGE_KEY, STORAGE_VERSION)`
— swapped for this signature. AP09 must fix that ordering (or route through an adapter
helper) before it relies on ChoreOps-shaped stores.

## 5. Repair / issue hooks relevant to AP09

**How ChoreOps represents overdue** (the model an adapter must consume):

- Chore-level `state` (`overdue`, `missed`) **aggregated** from per-assignee states
  (`compute_global_chore_state(chore_data, assignee_states)`).
- Per-assignee truth lives in `users[uid].chore_data[cid] = {"state", "overdue_started_at",
  "last_overdue", "last_missed", "pending_claim_count", "periods"}`.
- Due dates are **per assignee** (`chore.per_assignee_due_dates`) except for
  shared/rotation criteria, which use the chore-level `due_date`
  (`ChoreEngine.uses_chore_level_due_date`).
- Overdue duration is measured from `overdue_started_at` and folded into
  `overdue_duration_total_seconds / overdue_duration_count / overdue_duration_max_seconds`
  on the `ChoreOverdueResolvedEvent` path.
- `notify_on_overdue` + `overdue_handling_type` decide whether overdue is *visible* and
  whether it stays claimable (`_RELAXED_OVERDUE_TYPES`);
  `at_due_date_mark_missed_and_lock` lands the assignee in `missed` (locked).
- Scanner idempotency guards in `ChoreManager._process_overdue`: already-`overdue`/`missed`
  entries are skipped; paused users (`chores_paused`, `chores_paused_until`,
  `chores_paused_unpause_action`) are skipped entirely.
- Manual repair path for overdue: service `choreops.reset_overdue_chores`
  (optional `chore_id`/`chore_name`/`user_name`) → `ChoreManager.reset_overdue_chores`
  (clears stale dates on non-recurring chores, reschedules per criteria type);
  related: `skip_chore_due_date`, `set_chore_due_date`, `reschedule_chores_after`,
  `pause_user_chores` (+ `unpause_action` resume intent, new in schema 160).

**The "repair" mechanism (the invariant pattern AP09 must mirror)** — `integrity/`:

```python
def run_boot_repairs(data: dict[str, Any]) -> dict[str, dict[str, int]]:
    """Run all modern boot repairs and return per-repair summaries."""
    return {
        "repair_impossible_due_state_residue": repair_impossible_due_state_residue(data),
        "repair_point_all_time_ledger": repair_point_all_time_ledger(data),
    }
```

Contract (verbatim docstring of `integrity/boot_repairs.py`):

```
These repairs are not schema migrations. They normalize impossible runtime
state that may enter storage through historic bugs, imports, or interrupted
write sequences. Repairs in this module must be:

- idempotent
- safe to run on every startup
- named by invariant, not by incident or ticket number
```

Invariant implemented (`repair_impossible_due_state_residue`, regression for **issue #248**):

```
Invariant: a per-assignee state of `overdue`/`missed` is only legitimate when
that assignee's applicable due date (chore-level or per-assignee) is in the
past. If the due date is absent or in the future, those states are impossible
residue (e.g. left over from a prior cycle after the due date was rescheduled
forward) and are normalized to `pending`. A global `overdue`/`missed` state is
normalized only when the chore cannot be past due for any assignee.
```

Mechanics: `_overdue_state_is_possible(due)` = "due date present and not strictly future"
(parse failure conservatively **keeps** the state — "never destroy data on parse failure");
per-assignee `state` is set to `pending` and `overdue_started_at` is popped; the global
`state` is recomputed via `compute_global_chore_state`. Return summary keys:
`chores_sanitized, stale_due_dates_cleared, assignee_states_normalized, global_states_normalized`.

Invocation site (after schema migrations, inside `SystemManager.async_setup()`, warning-logged
when non-zero):

```python
boot_repair_summaries = run_boot_repairs(self.coordinator._data)
due_state_repair_summary = boot_repair_summaries["repair_impossible_due_state_residue"]
if any(due_state_repair_summary.values()):
    const.LOGGER.warning("SystemManager: Applied due-state integrity repair chores=%d ...")
```

Second repair, `repair_point_all_time_ledger` (`integrity/_point_ledger.py`), reconciles the
per-user all-time ledger against category history using a carrier preference order and a
`_SIGN_FIX_TOLERANCE = 0.005`; summary keys
`assignees_repaired, ledger_gaps_folded, history_nets_folded, history_signs_fixed,
history_sign_fixes_deferred, highest_floored`.

There is also a **user-facing repair service** — `choreops.repair_badge_streak`
("Restore a broken streak … omit to use the highest value retained in history …
Fires a `choreops_badge_streak_repaired` event. This service is response-first") —
the UX half of the same "repair impossible state, keep history, log it" pattern.

**What `choreops_adapter.py` needs for AP09:**

1. Read the ChoreOps document shape (`meta`, `chores`, `users`, buckets keyed by UUID with
   `internal_id == key`), tolerate missing/older `schema_version` (accept `None`, `43..160`).
2. Map `ChoreData`/`AssigneeData` → LernTausch `Child` / `Task` / `Challenge` / `State`
   (privileges ↔ rewards, points ↔ privileges, due-date window ↔ `expiry_minutes`,
   approval workflow ↔ challenge approval); keep ChoreOps UUIDs as ids so a round-trip is lossless.
3. Carry the overdue facts LernTausch has no storage for today: `due_date` /
   `per_assignee_due_dates`, `overdue_started_at`, `overdue_handling_type`,
   `overdue_duration_*` period stats, `overdue_chores` list, `state`/`missed` per assignee.
4. Re-implement the *invariant* (not the code): a repair that normalises `overdue`/`missed`
   residue to `pending` when the applicable due date is absent/future, idempotent, run at
   load/boot, returning a machine-readable summary for logging + the LernTausch "repair issue"
   notification, and never destroying data on date-parse failure.
5. Expose the repair as an actionable surface in LernTausch terms (a service/helper plus a
   notification, mirroring `reset_overdue_chores` / `repair_badge_streak`).
6. Fix the `Store` argument order (§4) if the adapter writes through LernTausch's store.

## 6. Settled for AP09

- Repo: **`ccpk1/ChoreOps`**, release **`1.6.0`** (manifest `version: 1.6.0`, latest release
  2026-09-29), storage `SCHEMA_VERSION_CURRENT = 160`, HA ≥ **2025.6**, `STORAGE_KEY =
  choreops_data` in directory `choreops`, entry-scoped key `choreops_data_<entry_id>`.
  Adapter targets this schema-160 shape and ignores older payloads except by accepting
  missing `meta`.

## 7. The AP61 contract (LernTausch → Home Assistant)

AP61 is the **contract** of Q20: the general way to ask LernTausch for a reward
and to hear how the request was decided. It is what AP75–AP77 use internally and
what an automation of the house can use without knowing anything about
ChoreOps.

### 7.1 The request

```yaml
service: lerntausch.request_reward
data:
  child_id: sensor.anna_status   # the child's own status entity (or the plain child_id)
  privilege: garden               # a privilege a rule of the entry unlocks
  reason: "because the flowers bloom"   # optional, the only free text of the contract
  config_entry_id: <entry>        # optional, when several entries are set up
```

| Field | Meaning |
|-------|---------|
| `child_id` | The child the task is offered to. The action menu offers the child's own status sensor, so the user picks a name instead of typing an id; an automation may pass the plain `child_id`. |
| `privilege` | The privilege that is asked for. It must be a privilege one of the entry's rules unlocks -- otherwise the call is refused with the privileges the entry knows. |
| `reason` | Optional free text. It travels into the event, so the caller can tell *why* the reward was asked for. |
| `config_entry_id` | Optional target, as with every other LernTausch action. |

The action is **parent-only**: a reward is the parent's to give. A **system
context** (an automation, a script -- no `user_id` in the context) is let
through, like every other LernTausch action.

The action does **not** take the task, the source or the child id as free text:

* the **task** follows from the privilege (the rule's own task, chosen
  deterministically -- never at random), and
* the **source** is a fixed selection: `service` for this action and
  `choreops` for the internal path of the bridge of AP76. A caller cannot
  name a third source (**Q12** of §13.4).

### 7.2 The two events

```
event_type: lerntausch_reward_granted      (or lerntausch_reward_denied)
event_data:
  challenge_id: ch-c1-…      # the challenge the request created
  child_id: c1               # the child the reward was for
  privilege: garden          # the privilege that was asked for
  source: service            # or choreops
  reason: "because the flowers bloom"   # only when the parent gave one
```

The events fire on the **decision** -- `lerntausch_approve_answer` and
`lerntausch_deny_answer`, which the service path and the WebSocket path share.
Three rules shape them:

* they **answer a request**: a decision about a challenge that nobody requested
  fires no event, and
* they fire only when the decision **really concerns a reward**: the requested
  privilege has to have been really unlocked (grant) or really refused
  (denial). A rule of several tasks whose other tasks are still open unlocks
  nothing -- and then nothing is granted, so no event is fired, and
* they carry **handles only**: no answer, no task payload, no operands. A task
  id is a slug of its operands and would therefore *be* the answer.

The reason of a request reaches exactly one event: the request is taken off
the coordinator by the decision that answers it.

### 7.3 Why ChoreOps needs no events of its own

ChoreOps fires **no** Home Assistant bus events for its rewards -- its
reward signals are internal dispatcher signals (§2) -- and it has no WebSocket
API. The **reward-status sensor** per child and reward
(`unique_id = {entry_id}_{assignee_id}_{reward_id}_reward_status`, state
`locked|available|requested|approved`) is therefore the reliable channel, and
AP76 watches it with `async_track_state_change_event`:

| Step | What happens |
|------|--------------|
| ChoreOps reward goes to `requested` | the bridge asks LernTausch for the task (`source: choreops`, one open challenge per child and reward) |
| the parent approves the answer | the bridge calls `choreops.approve_reward` and the entity action of AP60 runs |
| the parent refuses / the window closes | the bridge calls `choreops.disapprove_reward` |

The bridge listens for `lerntausch_reward_granted` / `lerntausch_reward_denied`
and reads the `source` of the payload -- `choreops` is the only request it
answers. A request of the source `service` is none of its business.

Every call to ChoreOps carries the `config_entry_id` and the context of the
parent who decided, so ChoreOps' own rights check
(`is_user_authorized_for_action`) sees a real person. A failure -- a name that
was renamed, a deleted reward, an unloaded ChoreOps -- is a repair note
(`choreops_link_broken`), never a silent error: the LernTausch approval stays
as it is.

## 8. The ChoreOps mapping (AP75)

The bridge of AP76 needs to know **which** ChoreOps user is which LernTausch
child, **which** ChoreOps reward belongs to which privilege and **which**
ChoreOps approver may confirm it. AP75 records that mapping -- and only that:
the mapping is a **config subentry** (`choreops_link`), it reaches no stored
LernTausch state and it grants no right.

### 8.1 What a mapping holds

| Field | Meaning |
|-------|---------|
| `unique_id` | the **LernTausch child** -- one child has at most one mapping |
| `choreops_entry_id` | the ChoreOps config entry the mapping points into |
| `privilege` | the LernTausch privilege the ChoreOps reward stands for |
| `user_name` | the ChoreOps **user** the child is |
| `reward_name` | the ChoreOps **reward** the privilege stands for |
| `approver_name` | the ChoreOps **approver** (optional; empty = the default approver of the mapping) |
| `cost_override` | the points the reward costs (optional; `0` = a gifted reward) |
| `bonus_name` | the ChoreOps **bonus** a granted task without a reward relation awards (optional; empty = no bonus) -- **AP76** |
| `parent_approvers` | the ChoreOps approver **per LernTausch parent account**, as a mapping of the account id to the name (optional; the mapping's own `approver_name` is the default for every parent without an entry) -- **AP76**, editable on the rewards page since **AP100** |

The names are stored **verbatim**, because the ChoreOps services take them
verbatim (`approve_reward(approver_name, user_name, reward_name,
cost_override)`). An id would not work.

### 8.2 Where the names come from

Only from ChoreOps' **public surface** -- no import, no reading of its storage
at runtime (GPL-3.0, internal schema):

* the **entity registry** of the chosen ChoreOps entry
  (`entity_registry.async_get(hass).async_entries_for_config_entry(choreops_entry_id)`);
* the `unique_id` of every entity, which starts with `f"{entry_id}_"` and
  names the object: `{user_id}`, `{reward_id}_reward`, `{approver_id}_approver`
  and `{user_id}_{reward_id}_reward_status` (the pair of the status sensor of
  §7.3).

**The names of the user and of the reward come from the reward-status sensor
of the pair** -- ChoreOps has **no entity of its own for a reward**. That
sensor carries both names:

| Where | What | Beleg |
|-------|------|-------|
| state attribute `reward_name` | the **reward's** display name | `sensor.py`, `AssigneeRewardStatusSensor.extra_state_attributes`: `const.ATTR_REWARD_NAME: self._reward_name` (`const.ATTR_REWARD_NAME = "reward_name"`) |
| state attribute `user_name` | the **assignee's** display name | same method: `const.ATTR_USER_NAME: self._assignee_name` (`const.ATTR_USER_NAME = "user_name"`) |
| the device of the sensor | the assignee's display name | `create_assignee_device_info_from_coordinator(coordinator, assignee_id, assignee_name, entry)` -- the entities of an assignee live in a device named after them |
| the translated name, **behind the separator** | the reward's display name | the sensor's name is the template `"Reward status - {reward_name}"` (`en`) / `"Belohnungsstatus - {reward_name}"` (`de`), so the friendly name reads `Reward status - Bildschirmzeit` |

The **whole** friendly name is the name of the *sensor*, not of the reward:
`choreops.approve_reward` wants exactly `Bildschirmzeit`. Only the part
behind the separator (`" - "`) is the name -- and only as a fallback, when the
state carries no attribute.

What is **not** a name: the label of an entity of another kind. ChoreOps'
buttons carry *actions* ("Approve reward"), so only the **sensors** are read.
A label that still carries an unresolved placeholder is no name and is
skipped; an object whose name stays unknown is not offered at all -- a name
ChoreOps would not accept is worse than no option.

**This is the one part of AP75 that cannot be checked against the real ChoreOps
here**: a Home Assistant with ChoreOps 1.6.0 installed is not available in this
workspace. The reading is written to be tolerant (an entity of an unknown shape
is skipped, never guessed) and the fallback order is documented in
`custom_components/lerntausch/choreops_entities.py`.

### 8.3 The menu point

The `choreops_link` type is offered **only** when ChoreOps is installed --
`hass.config_entries.async_entries("choreops")` is core's own API and says
whether there is anything to map into. Without ChoreOps the menu point is
hidden and the entry loads exactly as before.

### 8.4 The live connection (AP76)

The **bridge** of AP76 watches the reward-status sensors of the mapped pairs and
reports the parents' decision back to ChoreOps. It speaks **only the public
surface** of ChoreOps -- its services, its entities and their states (§13.4's
last Leitplanke): no import out of `custom_components/choreops`, no reading of
its storage at runtime (GPL-3.0, internal schema). The whole live connection --
with the version floor and the two guards of AP77 -- is in §9.

#### 8.4.1 The sensors

The trigger is the **reward-status sensor** of a pair (user, reward):

| | |
|---|---|
| `unique_id` | `{entry_id}_{assignee_id}_{reward_id}_reward_status` |
| state | `locked` / `available` / **`requested`** / `approved` |
| attributes | `reward_name` (the reward's display name), `user_name` (the assignee's) |

ChoreOps fires **no** Home Assistant bus events for a reward and has no
WebSocket API, so the sensor is the only reliable channel. The bridge
registers `hass.async_track_state_change_event` on the sensors of the mapped
pairs and reacts to exactly one state: **`requested`** -- the child claimed the
reward. The other three states are nothing.

Because the mapping stores the **names** and not the ids, the sensor of a pair
is found through the entity registry of the same ChoreOps entry
(`entity_registry.async_get(hass).async_entries_for_config_entry(choreops_entry_id)`)
and recognised by its **attributes** (`user_name`/`reward_name`), with the
fallbacks of §8.2 (device name, the part behind the separator of the
translated sensor name).

#### 8.4.2 The services and their fields

Every call carries the `config_entry_id` of the ChoreOps instance and the
**context of the parent who decided**.

| Service | Fields |
|---------|--------|
| `choreops.approve_reward` | `approver_name` (required), `user_name` (required), `reward_name` (required), `cost_override` (optional number), `config_entry_id` (optional) |
| `choreops.disapprove_reward` | `approver_name` (required), `user_name` (required), `reward_name` (required), `config_entry_id` (optional) |
| `choreops.apply_bonus` | `approver_name` (required), `user_name` (required), `bonus_name` (required), `config_entry_id` (optional) |

`cost_override` is only sent when the mapping sets one (`0` is a real value: a
gifted reward).

#### 8.4.3 The name binding

The services take **names**, so the bridge sends the names of the mapping --
`user_name` and `reward_name` verbatim, and the **approver**:

1. the **own** approver of the releasing parent (`parent_approvers` in the
   data of the mapping), and
2. otherwise the **default approver of the mapping** (`approver_name`).

When neither is known the bridge calls **nothing** and reports
`choreops_link_broken`: a name is never guessed, and never taken from the list
of users. ChoreOps creates no entity for an approver at all, so its public
surface names none of them; the approver dropdown of the mapping form
therefore offers the **parents of this Home Assistant** (the same non-child
accounts the parent dialog offers), and the typed name stays possible. The
name is only the label ChoreOps writes into its log and notifications -- the
rights check runs on the deciding Home Assistant account.

#### 8.4.4 The rights

ChoreOps checks the rights of the acting account itself
(`is_user_authorized_for_action`), so every call carries

```python
hass.services.async_call("choreops", "approve_reward", data,
                         blocking=True, context=Context(user_id=<the parent>))
```

The account is the one that decided: the service path reads it from the
rights gate (`services_rights.CALLER_USER_ID_KEY`), the WebSocket path from
its connection. A decision that nobody made -- the window of a task closed --
carries the **system context** (no `user_id`).

#### 8.4.5 What a failure means

A call that fails (a name that was renamed, a reward that was deleted, an
unloaded ChoreOps) is the repair note **`choreops_link_broken`** on the
coordinator -- never a silent error and never a crash. The **LernTausch
approval stands**: the decision belongs to the parents, a ChoreOps problem may
not take it back. The entity action of AP60 runs behind the report (ChoreOps
first, the entity action second).

### 8.5 What is not here yet

The **bonus** ("Lernen bringt Punkte") reads the bonus names from the
**dashboard-helper sensor** of an instance (the attribute `bonuses`), which
only lists them when ChoreOps' gamification is on -- an instance without that
sensor offers no bonus. The **approver per parent** is stored in the mapping and
is edited on the **rewards page** of the panel: as soon as more than one Home
Assistant account can confirm, the page shows one approver field per parent
account (**AP100**). The form under *Configure* still offers only the one
approver of the mapping -- ChoreOps exposes no approver names at all, so both
forms suggest this Home Assistant's parent accounts instead. This is
documented in `docs/STATUS.md` (AP76, AP98, AP100).

## 9. Live-Anbindung (AP76, AP77)

The **live connection** is what the two integrations do to each other while
both are running. It speaks **only the public surface** of ChoreOps -- its
services, its entities and their states (§13.4's last Leitplanke): no import
out of `custom_components/choreops`, no reading of its storage at runtime
(GPL-3.0, internal schema).

Two directions and one map:

| Direction | What happens |
|-----------|--------------|
| **ChoreOps -> LernTausch** | The child claims a reward in ChoreOps, the reward-status sensor of the pair goes to `requested`, and LernTausch offers the task of the privilege -- over the AP61 path, source `choreops`, one open challenge per child and reward. |
| **LernTausch -> ChoreOps** | The parent decides. LernTausch calls `choreops.approve_reward` after an approval, `choreops.disapprove_reward` after a refusal and after the window closed, and `choreops.apply_bonus` for a granted task without a reward relation. |

The **map** between the two worlds is the mapping of §8: the config subentry
that says which ChoreOps user is which LernTausch child and which ChoreOps
reward stands for which privilege. Without a mapping there is no ChoreOps call
at all.

Two **guards** of AP77 keep the connection honest -- and both are **notes, not
errors**: the LernTausch entry keeps working, and the mapping stays as it is.

| Note | When it appears |
|------|-----------------|
| `kidschores_detected` | a config entry of the legacy domain `kidschores` is still loaded -- LernTausch does not connect to KidsChores any more (§9.7) |
| `choreops_version_unsupported` | the installed ChoreOps is older than 1.6.0 -- the connection needs the surface of 1.6.0 (§9.6) |

### 9.1 The sensors

The bridge watches **one sensor per pair** (user, reward) -- the reward-status
sensor ChoreOps creates for every user and reward:

| | |
|---|---|
| `unique_id` | `{entry_id}_{assignee_id}_{reward_id}_reward_status` |
| state | `locked` / `available` / **`requested`** / `approved` |
| attributes | `reward_name` (the reward's display name), `user_name` (the assignee's) |

ChoreOps fires **no** Home Assistant bus events for a reward and has **no**
WebSocket API (§2, §7.3), so the sensor state is the only reliable channel.
The bridge registers `hass.async_track_state_change_event` on the sensors of
the mapped pairs and reacts to exactly one state: **`requested`** -- the child
claimed the reward. The other three states are nothing.

Because the mapping stores the **names** and not the ids (§8.1), the sensor of
a pair is found through the entity registry of the same ChoreOps entry
(`entity_registry.async_get(hass).async_entries_for_config_entry(choreops_entry_id)`)
and recognised by its **attributes** (`user_name`/`reward_name`), with the
fallbacks of §8.2 (the device name, the part behind the separator of the
translated sensor name).

### 9.2 The services and their fields

Three ChoreOps services are called, and every call carries the
`config_entry_id` of the ChoreOps instance:

| Service | Fields |
|---------|--------|
| `choreops.approve_reward` | `approver_name` (required), `user_name` (required), `reward_name` (required), `cost_override` (optional number), `config_entry_id` (optional) |
| `choreops.disapprove_reward` | `approver_name` (required), `user_name` (required), `reward_name` (required), `config_entry_id` (optional) |
| `choreops.apply_bonus` | `approver_name` (required), `user_name` (required), `bonus_name` (required), `config_entry_id` (optional) |

`cost_override` is only sent when the mapping sets one (`0` is a real value: a
gifted reward).

### 9.3 The name binding

The services take **names**, not ids, so the bridge sends the names of the
mapping verbatim -- `user_name` and `reward_name` -- and the **approver**:

1. the **own** approver of the deciding parent (`parent_approvers` in the data
   of the mapping), and
2. otherwise the **default approver of the mapping** (`approver_name`).

When neither is known the bridge calls **nothing** and reports
`choreops_link_broken`: a name is never guessed, and never taken from the list
of users. ChoreOps creates no entity for an approver at all, so its public
surface names none of them; the approver dropdown of the mapping form
therefore offers the **parents of this Home Assistant** (the same non-child
accounts the parent dialog offers), and the typed name stays possible. The
name is only the label ChoreOps writes into its log and notifications -- the
rights check runs on the deciding Home Assistant account.

### 9.4 The rights

ChoreOps checks the rights of the acting account itself
(`is_user_authorized_for_action`, §2), so every call carries

```python
hass.services.async_call("choreops", "approve_reward", data,
                         blocking=True, context=Context(user_id=<the parent>))
```

The account is the one that decided: the service path reads it from the rights
gate (`services_rights.CALLER_USER_ID_KEY`), the WebSocket path from its
connection. A decision that nobody made -- the window of a task closed --
carries the **system context** (no `user_id`).

### 9.5 What a failure means

A call that fails -- a name that was renamed, a reward that was deleted, an
unloaded ChoreOps -- is the repair note **`choreops_link_broken`** on the
coordinator: never a silent error and never a crash. The **LernTausch approval
stands**: the decision belongs to the parents, a ChoreOps problem may not take
it back. The entity action of AP60 runs behind the report (ChoreOps first, the
entity action second).

### 9.6 The version floor: ChoreOps 1.6.0

LernTausch needs ChoreOps **1.6.0 or newer** -- the version of the current
release (§1: manifest `version` `1.6.0`, latest GitHub release `1.6.0`,
published 2026-09-29).

**1.6.0** is the release the bridge is written against and the release that
was read for this report (§1: manifest `version` `1.6.0`, latest GitHub release
`1.6.0`, published 2026-09-29). It carries the **reward-status sensor** per
(user, reward) pair and the three services `approve_reward`,
`disapprove_reward` and `apply_bonus`.

> **Verified against 1.5.2 (2026-12-10):** the release `1.5.2` already offers
> all three services **and** the `_reward_status` sensor with the same
> `unique_id` shape (§8.4.1). The surface LernTausch uses therefore does
> **not** distinguish 1.6.0 from 1.5.2 -- the floor is a **policy** ("the
> release this bridge was written and tested against"), not a capability the
> public surface can prove. The version is therefore read from the installed
> integration's own manifest, and the note says exactly that.

An older ChoreOps is reported as the note **`choreops_version_unsupported`**
on the coordinator's `repair_issues` -- a note, not an error. The fix is on the
ChoreOps side: update ChoreOps and reload the LernTausch entry.

### 9.7 KidsChores is not connected

LernTausch speaks **one** domain: `choreops`. There is no `kidschores` call,
no import of `custom_components/kidschores` and no reading of its storage --
**KidsChores is the predecessor and is not connected any more** (Q20 of
§13.4). ChoreOps is the official successor (§1: "ChoreOps is the official
evolution of **KidsChores**; original creator `@ad-ha`").

A config entry of the legacy domain `kidschores` that is still loaded is
reported as the note **`kidschores_detected`** on the coordinator's
`repair_issues`. The note is a note: LernTausch leaves that entry alone -- it
does not unload it, does not call it and reads nothing of it.

The way out is **ChoreOps' own migration**: when ChoreOps is set up, it
imports the legacy storage keys of KidsChores once (§2 -- the one-time import
from `LEGACY_STORAGE_KEY` / `LEGACY_STORAGE_KEY_TRANSITIONAL`). The order is
therefore: install and set up ChoreOps, let the migration run, create the
mapping (§8) -- and the old entry can be removed from Home Assistant
afterwards.

## 9.8 A reward of ChoreOps fulfils a privilege (AP79)

The mapping of §8 says which ChoreOps reward belongs to a privilege; the
**ChoreOps reward** of **AP79** says the other way round: *this* privilege is
fulfilled by *that* reward of ChoreOps. It is a second config subentry
(`choreops_reward`), one per privilege, and it is what lets LernTausch hand a
reward out **in ChoreOps** when a privilege is unlocked.

When the privilege is unlocked, LernTausch calls two services of ChoreOps, in
this order:

| Service | Fields |
|---------|--------|
| `choreops.redeem_reward` | `approver_name` (required), `user_name` (required), `reward_name` (required), `config_entry_id` (optional) |

**Since v0.15.0 LernTausch calls `approve_reward` alone** (one per solved task):
`redeem_reward` checks the reward's full cost against the child's points even
with `cost_override = 0`, while `approve_reward` without a pending claim is
ChoreOps' own grant path (`reward_manager.approve`, "Set to 0 for free grants",
checked against 1.6.0). Both check the HA user of the call context: an admin, or
an approver of that assignee in ChoreOps; a call without a user is not checked.

| `choreops.approve_reward` | `approver_name` (required), `user_name` (required), `reward_name` (required), `cost_override` (optional number), `config_entry_id` (optional) |

The **names** come from the mapping of §8 (`user_name`, the approver) and from
the reward subentry (`reward_name`); the `cost_override` is the one of the
reward subentry, and `0` is a real value (a gifted reward).

The rules around the calls:

* **The public surface only** -- the two services above, no import of
  `custom_components/choreops` and no reading of its storage (§13.4).
* **The mapping decides the instance.** The reward subentry and the mapping
  have to name the **same** ChoreOps instance; otherwise ChoreOps would not
  know the names, so LernTausch reports the note
  `choreops_reward_entry_mismatch` and calls nothing.
* **A missing mapping is a note**, not a crash: `choreops_reward_no_link`.
* **A failure never takes the approval back** -- the note is
  `choreops_link_broken`, the LernTausch privilege stays unlocked.
* **No double redemption.** A reward the child claimed **in ChoreOps** was
  already approved by the bridge of §8; that pair is skipped, so the child is
  not charged twice.

## 10. Citations (pages actually read)

Search / identity:

- https://github.com/search?q=choreops+home+assistant&type=repositories
- https://github.com/checkin/ChoreOps (attempted; HTTP 404 — repo does not exist)
- https://github.com/ccpk1/ChoreOps (README, topics, license, releases list)
- https://api.github.com/repos/ccpk1/ChoreOps
- https://api.github.com/repos/ccpk1/ChoreOps/git/trees/HEAD?recursive=1
- https://api.github.com/repos/ccpk1/ChoreOps/releases
- https://api.github.com/repos/ccpk1/ChoreOps/contributors

Source files (all fetched from `https://raw.githubusercontent.com/ccpk1/ChoreOps/main/custom_components/choreops/<path>`):
`manifest.json`, `hacs.json` (repo root), `__init__.py`, `config_flow.py`, `const.py`,
`type_defs.py`, `store.py`, `coordinator.py`, `entity.py`, `data_builders.py`,
`services.py`, `services.yaml`, `notification_action_handler.py`,
`engines/chore_engine.py`, `engines/schedule_engine.py`,
`managers/base_manager.py`, `managers/chore_manager.py`, `managers/system_manager.py`,
`helpers/entity_helpers.py`, `helpers/storage_helpers.py`,
`integrity/__init__.py`, `integrity/boot_repairs.py`, `integrity/_point_ledger.py`.

Wiki:

- https://github.com/ccpk1/ChoreOps/wiki/Technical:-Entities-States
- https://github.com/ccpk1/ChoreOps/wiki/Services:-Reference

Home Assistant core (for the `Store` signature used in §4):

- https://raw.githubusercontent.com/home-assistant/core/dev/homeassistant/helpers/storage.py

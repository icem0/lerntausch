# STATUS

Project state for the Coding Agent. Read alongside the Pflichtenheft.

## Convention

- Exactly one Arbeitspaket (AP) per session.
- Read only files listed in the AP + this file + the Pflichtenheft.
- After each AP: `pytest` green, `ruff check` green, `mypy --strict custom_components/lerntausch/logic` green, `docs/STATUS.md` updated, git commit `APxx: <summary>`.
- Python files ≤ 400 lines, TS files ≤ 500 lines. Split if bigger.

## Progress

| AP | Content | Status |
|----|---------|--------|
| AP01 | Repo skeleton, manifest.json, hacs.json, pyproject, CI, docs | done |
| AP02 | models.py + validation + roundtrip | done |
| AP03 | checkers.py (math, mc, vocab) | done |
| AP04 | generators.py (mathe) | done |
| AP05 | selector.py (allocation + adaptive) | done |
| AP06 | workflow.py (state machine) | done |
| AP07 | HA integration (init, config_flow, storage, coordinator) | done |
| AP08 | ChoreOps research -> docs/choreops_api.md | done |
| AP09 | choreops_adapter.py + repair issue | done |
| AP10 | services.py + services.yaml + translations | done |
| AP11 | websocket_api.py + rights + payload filter | done |
| AP12 | Glue onto the real 2026.x API (imports, `async_setup`+`CONFIG_SCHEMA`, `async_setup_services`, `entry.runtime_data`, `ServiceValidationError`) | done |
| AP13 | WS rights migration to `ActiveConnection.user` (`ha_user_id`, `is_admin`, no `PARENT_VIEWER`) | done |
| AP14 | Reconfigure flow + options flow (global knobs -> `entry.options`) + translations | done |
| AP15 | Child config subentries + child devices + subentry -> `State` derivation | done |
| AP16 | Task + rule config subentries + `services.yaml`/`icons.json` upgrade | done |
| AP17 | Entities per child (sensor/number/button) + actionable notifications (old AP12) | done |
| AP18 | Frontend build (Lit/TS) + resource registration (static path + `add_extra_js_url`) (old AP13) | done |
| AP19 | Child dashboard card (picker entry, `getConfigForm`) (old AP14) | done (v0.2.0) |
| AP20 | Parent dashboard card (approvals + statistics) (old AP15) -- the approvals came with AP62, the statistics are still open | done (via AP62) |
| AP21 | Config panel (`config_panel_domain`) task/rule editor + CSV + card features (old AP16) -- the **read-only panel** came with AP21; the **card features** (`window.customCardFeatures`) and the **CSV surface in the panel** are still open | done (the panel; the card features are still open) |
| AP22 | Import/export JSON + CSV backend (old AP17) | done |
| AP23 | Docs, README, samples, release `v0.1.0` (old AP18) -- the release is at v0.6.1, the docs came with AP63; the samples and the catalog PR checklist are still open | pending |
| AP62 | Parents see the waiting answers and decide them (approve/deny) | done |
| AP63 | The documentation and the release of v0.6.0 (docs + the version bump in all eight markers) | done |
| AP63a | Hotfix 0.6.1: the config flow imports `HomeAssistant` from `homeassistant.core`; a real-HA test (and a CI job) now catches a removed core API | done |
| AP77 | KidsChores retirement + ChoreOps version floor (two repair notes) | done |
| AP78 | selector_pool.py (one batch per class, one question per child) | done |
| AP79 | A reward defined in ChoreOps fulfils a privilege (`choreops_reward` subentry, redeem + approve) | done |
| AP80 | The config panel shows the whole configuration (`lerntausch/get_config`) and a read that cannot get stuck | done |
| AP81 | Task exchange format `lerntausch.tasks` (Anki-style notes incl. cloze, JSON + CSV with Anki headers), strict unambiguity rules, `lerntausch_export_tasks`/`lerntausch_import_tasks` (parent-only, `dry_run`) | done |

## Decisions

- Repo is a Marketplace/custom integration repository (integration + bundled card), version `0.10.0`; see `docs/marketplace.md`.
- Domain `lerntausch`; issue tracker key `lerntausch`.
- Storage key `lerntausch.data`, version `1`, migration hook reserved.
- Storage `Store` call fixed in AP09 to the HA core argument order `Store(hass, version, key)` (was swapped in AP07); the key/version semantics are unchanged, only the binding.
- iot_class: `local_push`.
- Manifest category: `productivity_information` (closest available Marketplace category; no education category).
- integration_type: `device` (single config entry per group; children/tasks/rules are **config subentries**, entities hang below them).
- Config-flow required (UI-only setup per overall Abnahme). Options flow + reconfigure flow + child/task/rule subentries per `docs/WORKINGPLAN.md` §3-§4.
- Options knobs (AP14, Q4/Q5 of `docs/WORKINGPLAN.md` §6 answered): `entry.options` carries only the global knobs of `const.py` (`challenge_expiry_minutes`, `max_attempts`, `lockout_minutes`, `history_max_days`, `color_palette`) and they are **defaults**, never caps -- a `Rule`/`Task` naming its own budget still wins. `MIN_GRADE`/`MAX_GRADE` (1..12) stay fixed in `const.py` and the logic validators, because changing the bounds would invalidate stored `State` documents.
- Dashboard strategy: one bundled JS module registered by the integration itself (`async_register_static_paths` + `add_extra_js_url`, dedicated prefix `/lerntausch/frontend/...`) + a config panel (`config_panel_domain`); Mushroom interop via card features + entities, not via nested cards. See `docs/WORKINGPLAN.md` §3 and `docs/dashboard_integration.md`.
- **Frontend build tool: tsup (esbuild plus Rollup bundling), chosen at AP18** -- `docs/WORKINGPLAN.md` §6's open item "Frontend build tool choice (Vite vs Rollup) -> AP18" is resolved. The artifact is one browser module with no dev server, no component framework and no HTML to compile, so the smallest config that still gets Rollup's single-file bundling and treeshaking (`treeshake: true`) is the one to keep; Vite would add a dev server and an HTML layer nothing here consumes. Named `entry` writes `lerntausch-cards.js` straight into `custom_components/lerntausch/frontend/` (`docs/dashboard_integration.md` §9 item 1).
- Marketplace-first distribution: single integration repository, bundled card/panel JS, static-path registration, and the release tag of the moment when AP23 is reached.
- WS rights (AP13): the authenticated user is read from the connection (`ActiveConnection.user`), never from `msg`; parent role = `is_admin` **or** an explicit approver-id list (Q6 answered: both supported), child role = `Child.ha_user_id` with a `child_id` fallback while no account link exists. The payload whitelist in `ws_payload_filter.py` stays the single filter for every frontend-visible path.
- Python 3.13 target (Marketplace v0.1.0 requires HA ≥ 2026.11; the code itself is written against HA 2025.1+ APIs); env here is 3.13/3.14 - tooling uses `py313` for ruff and `python_version = 3.13` for mypy so local dev matches CI.
- **The 400-line budget is now a test, not a convention** (`tests/test_line_budget.py`): no *production* module under `custom_components/lerntausch` may exceed 400 lines, and the test names the file and its size when one does. The two modules that had drifted over the limit are split again:
  - **The logic package's facade** (`logic/__init__.py`, was 408 lines) is now a thin collector over four topical modules that own the public API: `logic/api_state.py` (the document: the models, the validation, the workflow with its phases and the **AP59** approvals, the history, the progress and the school helpers), `logic/api_content.py` (the learning content: the **AP57** catalog, the checkers, the generators, the selector and the **AP58** filters), `logic/api_config.py` (the configuration: the **AP15**/**AP16** subentries, the **AP14** options and the **Q15** notification matrix) and `logic/api_rewards.py` (the **AP60** reward, its subentry, its transitions, the **AP61** requests and the **AP75**/**AP79** ChoreOps mapping). Every name the package exported before is exported still -- `from custom_components.lerntausch.logic import X` works for all of them, and `tests/logic/test_public_api.py` pins that set.
  - **The coordinator** (`coordinator.py`, was 407 lines) gave its challenge transitions to `coordinator_challenges.py` (`request_challenge`, `submit_answer`, `challenge_ids`) -- the third half next to `coordinator_config.py` and `coordinator_rewards.py`, and the same "the work lives in the module" shape as `_apply_parents` and `_apply_choreops` already had. The coordinator's own methods (`async_request_challenge`, `async_submit_answer`) stay and delegate, so the service and WebSocket paths are untouched.

## AP10 notes (services)

- Service surface is the coordinator's public API only (5 services), not the ChoreOps 27: `lerntausch_offer_challenge`, `lerntausch_submit_answer`, `lerntausch_set_child_grade`, `lerntausch_reset_lockout`, `lerntausch_repair_state` (each also accepts an optional `config_entry_id` targeting field; a single set-up entry is the implicit singleton).
- Schemas are plain callable validators (no `homeassistant`/`volupta` in the env), raising precise messages; errors surfaced as bare `ValueError` until AP12 replaced the user-facing ones with `ServiceValidationError` (see the AP12 notes below), while the `logic` validators underneath still raise `ValueError`.
- `register_services(hass)` performs the registrations; AP10 deliberately left the wiring out, and AP12 wired the `async_setup_services` core hook into `async_setup` (not `async_setup_entry`), so actions exist before an entry.
- `offer_challenge` drives the pure `Workflow.start_challenge` (not `coordinator.async_request_challenge`, which couples offer+first-grade); grading stays in `submit_answer`. It advances the coordinator's in-memory state and persists via `async_save`.

## AP11 notes (websocket surface)

- `websocket_api.py` is a transport over the `services.py` surface: command handlers reuse the `schema_*` validators and the `svc_*` handlers (plus the coordinator's `async_save`), so no state transition is duplicated. Public commands: `lerntausch/subscribe_state`, `lerntausch/offer_challenge`, `lerntausch/submit_answer`, `lerntausch/get_state`, `lerntausch/set_child_grade`, `lerntausch/reset_lockout`.
- `register_commands(hass)` is the single public hook; it is intentionally NOT wired into `async_setup_entry` (an AP07 file) -- the tests register it directly, mirroring `test_services.py` calling `register_services`. AP12 wires it in `async_setup`.
- Rights come from the authenticated `msg["user"]` context: the privilege-holder token `PARENT_VIEWER` (in `ws_payload_filter.py`) is the parent; any other enrolled `child_id` is a child. **(superseded by AP13 -- core puts the user on the connection, not in `msg`; see the AP13 notes below.)** The fake exception is `PermissionsRequiredError` exposed as `PermissionsRequired` on the shim's `homeassistant.websocket` module (ruff `N818` requires an `Error` suffix, so the shim class is suffixed and aliased).
- `ws_payload_filter.py` (split from `websocket_api.py` for the line budget) holds the rights gate and payload sanitizer. Child views are **whitelist-serialised** (only `challenge_id`, `Task.kind.value`, `payload["question"]`), so `target`/`expected`/`operands`/`operator`, `correct`/`options`, `answers` and `task_id` are never read and cannot leak; a math `challenge_id` value exposes operands/operator but those are already in the question text, and the target is never present. `get_state` and the event stream never serialize task payloads for a child.
- Subscriptions live in `hass.data[WS_REGISTRY_KEY]` (`"lerntausch.ws"`) -- a separate key from `DOMAIN` so it never disturbs `_resolve_coordinator`'s singleton/entry resolution. State-changing commands `diff`-emit `offered`/`graded`/`lockout` events to every subscribed connection; `visible_events` filters to the viewer (child: own only).
- Protocol documented in `docs/ws_api.md` (was a stub).

## AP12 notes (2026.x glue)

- Config flow: `config_flow.py` imports `ConfigFlow` from `homeassistant.config_entries` and `ConfigEntryAuthFailed` from its canonical home `homeassistant.exceptions`, and annotates steps with `ConfigFlowResult` (type-only, so ruff keeps it under `TYPE_CHECKING`). **Correction (v0.2.0):** the earlier code imported a nonexistent `ConfigAuthFailed` from `config_entries`; that `ImportError` made the whole integration unimportable, which is what the Marketplace "Configure" button surfaced. The shim now exposes only `ConfigEntryAuthFailed`, at both core paths. The invented `homeassistant.config` module (`InvalidAuth`, `ConfigResult`) is gone from `tests/ha/conftest.py`.
- `tests/ha/conftest.py` now mirrors real core paths: `homeassistant.config_entries` (`ConfigFlow`, `ConfigEntry`, `ConfigFlowResult` as a `TypedDict`, `ConfigEntryAuthFailed`), `homeassistant.exceptions` (`HomeAssistantError`, `ConfigEntryAuthFailed`, `ServiceValidationError`), `homeassistant.helpers.config_validation` (`config_entry_only_config_schema`), plus `HomeAssistant`/`ConfigEntry` on the root and `ConfigEntry.runtime_data`.
- `__init__.py`: `async_setup(hass, config)` calls `services.async_setup_services(hass)` and `websocket_api.register_commands(hass)`, so actions and WS commands are registered once per run and are validatable before any config entry exists; `async_setup_entry` no longer registers them. `CONFIG_SCHEMA = config_entry_only_config_schema(DOMAIN)` — the verified helper path is `homeassistant.helpers.config_validation` (core docs import it as `cv`), not `homeassistant.helpers.cv`.
- `entry.runtime_data` carries the coordinator (2026.x convention) and `hass.data[DOMAIN][entry_id]` **stays** as the bucket the AP10/AP11 services + WS handlers resolve through, so the singleton/entry resolution semantics are unchanged; `async_unload_entry` clears `runtime_data`.
- `services.py` raises `ServiceValidationError` (imported from `homeassistant.exceptions`) for user-facing failures: missing/bad call data (via the `_text`/`_grade` wrappers, which convert the `logic` validators' `ValueError`) and coordinator resolution (no entry, ambiguous singleton, unknown `config_entry_id`, entry without a coordinator) plus an unknown `child_id` looked up by `svc_set_child_grade`/`svc_reset_lockout`. Workflow rejections (offer for an unknown child, an offer that produced no new challenge) keep the logic layer's `ValueError`. `docs/ws_api.md` states the same split.
- Untested glue, honestly: the real probatio shape of `CONFIG_SCHEMA`, that core (not our tests) calls `async_setup`/`async_setup_services` and catches `ConfigEntryAuthFailed`/`ServiceValidationError`, and that `runtime_data` survives a core reload. Needs a run on a real HA ≥ 2026.11 instance.

## AP13 notes (WS rights via `ActiveConnection.user`)

- Rights come from the **connection**, not from `msg`: every `websocket_api.py`
  handler resolves `viewer_for_connection(connection, state, approver_ids)` from
  `connection.user` (core's `ActiveConnection.user`, a `User` with `id`, `name`,
  `is_admin`, `is_owner`, `active`) and `_call_data(msg)` now only strips `type`.
  The wire schema shapes stay `type` + call fields; no HA user field is required
  or read inside `msg`, so a real frontend (`hass.callWS({type: ...})`) works.
- `ws_payload_filter.py` is the rights/serialiser pair for a viewer derived from
  a core `User` plus the optional child config `Child.ha_user_id`: a frozen
  `Viewer(role, user_id, child_id)` with `ROLE_PARENT`/`ROLE_CHILD` replaces the
  magic token, and **`PARENT_VIEWER` no longer exists in the code or tests** (the test
  `test_no_magic_parent_token` asserts the module exports `ROLE_PARENT`, not the
  token). `require_role`/`require_challenge_owner`/`filter_payload`/`visible_events`
  all read that viewer instead of a token.
- Parent role: `connection.user.is_admin` **or** `user.id` in the entry's explicit
  approver ids (Q6 of `docs/WORKINGPLAN.md` §6 -> both supported). Until the config
  surface stores them (AP14 options/reconfigure, AP15 child subentries),
  `websocket_api.set_approvers(hass, ids)` writes the seam
  `hass.data[WS_REGISTRY_KEY]["approvers"]`; the default is the empty tuple, i.e.
  admins only. Subscriptions now live under `["connections"]` as
  `(connection, Viewer)` pairs.
- Child role: `user.id == child.ha_user_id` when the link is set, else the
  fallback token `child.child_id` while no account link exists -- that keeps the
  current single-child-token tests truthful; `test_child_without_ha_user_id_falls_back`
  pins the fallback, `test_child_get_state_leak_free` pins the linked path. A
  missing (`Connection.user is None`), inactive (`not user.active`) or unknown user
  raises `PermissionsRequired` -- no rights at all.
- `logic/models.py`: `Child.ha_user_id: str | None = None`, round-tripped
  deterministically in the field order. `json_helpers._expect_keys` gained an
  `optional` key tuple (used for `ha_user_id`) and `_as_optional_str` a `default`,
  so a stored document written before AP13 still decodes to `None` -- `STORAGE_VERSION`
  stays 1 and no migration hook is needed for that additive change.
  `validate_child` rejects a blank link, `validate_state` rejects two children
  sharing one link (`state.ha_user_id: duplicate entries`).
- Shim: `tests/ha/conftest.py` `Connection` carries a fake core `User` (`id`,
  `name`, `is_admin`, `is_owner`, `active`), and the module aliases the connection
  class as `ActiveConnection` on `homeassistant.websocket`. **UNVERIFIED**: where
  core keeps the `User` class in its module tree (only the attribute names are
  pinned, `docs/config_ui.md` §2.6) -- the shim puts it next to the connection.
- Still untested glue, honestly: that core really hands the handler an
  `ActiveConnection` with the browser session's user, that core's `require_admin`
  / `ws_require_user` decorators are the simple cases we replace
  (`docs/dashboard_integration.md` §5 quotes them), and that `PermissionsRequired`
  is our shim symbol rather than a core one (`docs/config_ui.md` §2.6 says it is
  **not** a core symbol; core closes the socket with `ERR_UNAUTHORIZED`/`ERR_NOT_ALLOWED`).
  `hass.auth.async_get_users()` is deliberately **not** used here -- the connection
  already carries the record, so no extra auth lookup is needed. Needs a run on a
  real HA >= 2026.11 instance.

## AP14 notes (reconfigure + options flow)

- **Reconfigure:** `async_step_reconfigure` reads the entry being edited through
  the documented `_get_reconfigure_entry()` helper and writes the new display title
  plus the child list through `async_update_reload_and_abort(entry, data=..., title=...)`
  (`docs/config_ui.md` §2, core 2024.2+), so the step **aborts with a reload** instead of
  creating a second entry. Omitting `children` keeps the entry's current list -- entry
  values are the defaults (Q4); a blank title still aborts with `ConfigEntryAuthFailed`.
- **Options:** `LernTauschConfigFlow.async_get_options_flow` (a plain `@staticmethod`:
  the `@callback` decorator shown in the docs snippet has no verified core module path
  in `docs/config_ui.md`, so it is deliberately not imported) returns
  `LernTauschOptionsFlow(OptionsFlowWithReload)`. `async_step_init` starts at
  `step_id="init"`, shows `self.add_suggested_values_to_schema(options_defaults(),
  options_suggestions(entry.options))` and returns `async_create_entry(data=...)`, which
  core stores in `entry.options`. Invalid knobs are surfaced as `async_show_form(errors=...)`
  so the user can fix them instead of aborting the entry.
- **No update listener anywhere:** `OptionsFlowWithReload` reloads the entry itself and
  core rejects the combination (`ValueError("Config entry update listeners should not be
  used with OptionsFlowWithReload")`). `test_integration.py` pins
  `entry.update_listeners == []` after `async_setup_entry` and
  `async_get_options_flow(entry).automatic_reload is True`; `async_setup_entry` still
  schedules no reload itself.
- **Shape in `logic/`** (rule 1): `logic/options.py` owns the options keys
  (`challenge_expiry_minutes`, `max_attempts`, `lockout_minutes`, `history_max_days`,
  `color_palette`), their `const.py` defaults and plain callable validators
  (`normalise_options`, `options_suggestions`, `validate_options`, `validate_history_days`,
  `validate_palette`); a palette is normalised to a tuple of `#rrggbb` strings. Rejected:
  unknown keys (which is how **Q5** is enforced -- `min_grade`/`max_grade` are not knobs),
  non-mappings, out-of-range numbers (`max_attempts` 0, `lockout_minutes` -5, ...) and an
  empty palette. Nothing clamps a value, which is what **Q4** means: a `Rule` with
  `max_attempts=40` is still valid next to an entry default of 2.
- `coordinator.py` re-reads and normalises `entry.options` in `async_new` (and in
  `async_update(entry)`, whose `entry` argument stays optional so the AP07 callers
  are untouched) into a new `self.options` field, initialised to `options_defaults()`.
  `entry.runtime_data` plus the `hass.data[DOMAIN][entry_id]` bucket keep their AP12
  semantics; the options live on the entry, the coordinator only mirrors them.
- Shim additions (`tests/ha/conftest.py`): `homeassistant.config_entries` also exports
  `OptionsFlow`/`OptionsFlowWithReload` (`automatic_reload`) over a shared
  `ConfigEntryBaseFlow`, `ConfigEntry` gained `options`, `title`, `update_listeners` and
  `add_update_listener`, `ConfigFlow` gained `_get_reconfigure_entry()` and
  `async_update_reload_and_abort()` driving a fake `hass.config_entries` manager
  (`async_update_entry`/`async_schedule_reload`, readable via `reloads()`), and
  `OptionsFlow` carries the `config_entry` slot plus `add_suggested_values_to_schema`.
  The tests set `_reconfigure_entry`/`config_entry` the way core's reconfigure and
  options managers do before the first step runs.
- Still untested glue, honestly: that core constructs `OptionsFlowWithReload()` without
  arguments and binds `config_entry` itself (the pattern pinned in `docs/config_ui.md`
  §2.1), that `add_suggested_values_to_schema` really rebuilds a **probatio** schema
  (ours is the repo's plain-mapping stand-in, no voluptuous/probatio in this env), the
  abort `reason` string, that `entry.options` persists as a JSON mapping and that core --
  not our tests -- raises the listener/reload `ValueError`. Needs a run on a real
  HA >= 2026.11 instance.
- `translations/{en,de}.json` gained `config.step.reconfigure` and `options.step.init`
  (labels per knob, no grade bounds), sections kept in the file's alphabetical order.

## AP15 notes (child config subentries + child devices)

- **Subentry flow:** `LernTauschConfigFlow.async_get_supported_subentry_types` is a
  `@classmethod` (core's declaration in `config_entries.py` @2026.11.3, `docs/config_ui.md`
  §2.2) returning `{CHILD_SUBENTRY_TYPE: LernTauschChildSubentryFlow}` with
  `CHILD_SUBENTRY_TYPE = "child"`. The flow is a plain `ConfigSubentryFlow`: its
  `async_step_user` validates the submitted form and finishes with
  `async_create_entry(title=<name>, data=<subentry data>, unique_id=<child_id>)`, which is
  how core's `ConfigSubentryFlowManager.async_finish_flow` reads the id and calls
  `hass.config_entries.async_add_subentry` -- **not** `async_set_unique_id`. Editing goes
  through the documented in-flow helpers `_get_entry()` and `_get_reconfigure_subentry()`
  (rule 4: public entry points only) plus
  `async_update_reload_and_abort(entry, subentry, data=...)`; there is **no** remove step,
  core drives `async_remove_subentry(entry, subentry_id)` -- keyed by the `subentry_id`,
  not by the record. Having an `async_step_reconfigure` is what makes core report
  `supports_reconfigure` for the subentry type. A malformed child form is surfaced as
  `async_show_form(errors=...)` (like the options flow of AP14), so the user can fix it.
- **Shape in `logic/`** (rule 1): the new `logic/children.py` owns the subentry keys
  (`name` required; `grade`, `privileges`, `ha_user_id`, `pin` optional), `child_id_from_name`
  / `child_id_for` (the `unique_id` is an explicit id or a slug of the name),
  `normalise_child_data` (complete data, unknown keys rejected, `None` grade means
  "not named by config"), `child_from_subentry` and `children_from_subentries` (duplicate
  child ids **and** duplicate account links rejected -- AP13 resolves a child role through
  a unique `Child.ha_user_id`), `child_to_subentry` and `reconcile_children`.
  Merge rules, pinned by `tests/logic/test_children.py`: an explicitly configured grade
  wins, an unnamed one keeps the stored grade (`lerntausch_set_child_grade` mutates it at
  runtime, and a brand-new child falls back to `MIN_GRADE`); privileges are the *union*
  configured-first-then-runtime-earned (`logic/workflow.py` appends unlocked privileges);
  `locked_until` is runtime-only and always kept; `pin` is a **config-only placeholder**
  that no rights code reads (**Q7** of `docs/WORKINGPLAN.md` §6: the PIN gates the card,
  never the WS identity).
- **Subentry = source of truth (Q3, rule 5):** `coordinator.py` derives `State.children`
  through `configured_children(entry, state)` -- `entry.get_subentries_of_type("child")`
  read via core's public `ConfigSubentry.unique_id`/`data` -- in `async_new` and in
  `async_update(entry)`. A stored `State` child with no subentry is **dropped**, together
  with its open challenges and results (which would otherwise reference an unknown child
  and fail `validate_state`), and the drop is recorded in the new
  `coordinator.repair_issues` as named notes (`state_children_without_subentry: [...]`,
  `pruned_runtime_of_dropped_children: n challenges, m results`) -- the same named-invariant
  summary shape `adapter_repair.py` reports for `lerntausch_repair_state`. An entry with
  **no** child subentries at all keeps the AP07/AP14 shape: `entry.data`'s `children` seed
  an empty document and never overwrite a populated one, so existing entries and the
  AP10/AP11 callers stay working.
- **Child devices:** the new `devices.py` seam registers one parent device per entry
  (`{DOMAIN, entry_id}`) and one child device per child subentry
  (`{DOMAIN, child_id}`) below it through `ChildDeviceInfo` +
  `async_get_or_create_child_from_info`, called from `async_setup_entry`. It obeys core's
  pinned rules (`docs/config_ui.md` §2.2: the parent must be registered first, by the same
  config entry, and the child must share the parent's config subentry -- neither device has
  one here, so `config_subentry_id` stays `UNDEFINED`, which core reads as `None`).
  **No entities**: those stay AP17's job, tied to the subentry through
  `config_subentry_id`; a child device is only the addressable slot one hangs below.
- **Shim additions** (`tests/ha/conftest.py`, rule 3): `homeassistant.config_entries` also
  exports `ConfigSubentry` (frozen: read-only `data` as a `MappingProxyType`, auto
  `subentry_id` -- a counter, core uses `ulid_util.ulid_now` -- plus
  `subentry_type`/`title`/`unique_id`), `SubentryFlowResult`, `UnknownEntry`/`UnknownSubEntry`
  (suffixed classes aliased to core's names, ruff `N818`) and `ConfigSubentryFlow`
  (`handler = (entry_id, subentry_type)`, `context["subentry_id"]`,
  `_get_entry()`/`_get_reconfigure_subentry()`); `ConfigEntry` gained `domain`,
  `subentries` and `get_subentries_of_type`, the fake `hass.config_entries` manager
  `async_add`/`async_get_entry`/`async_get_known_entry` and
  `async_add_subentry`/`async_update_subentry` (assigning through `object.__setattr__`, as
  core does) / `async_remove_subentry`. `homeassistant.helpers.device_registry` now provides
  `DeviceInfo`/`ChildDeviceInfo`, `DeviceEntry`/`ChildDeviceEntry`,
  `DeviceRegistry` (`async_get_or_create`,
  `async_get_or_create_child_from_info` with core's three rejections, `async_get`)
  and the module-level `async_get(hass)` + `async_child_entries_for_config_entry`.
  **Deviation from the line budget:** `tests/ha/conftest.py` is the single shim file the
  rules name (rule 3), and growing it is the cheapest honest way to keep the fake core
  surface coherent -- it was already over the 400-line convention since AP12 (505 lines),
  now 975. Splitting it would move the shim away from the file rule 3 names, so the
  deviation is recorded here instead.
- Still untested glue, honestly: that core (not our tests) runs
  `ConfigSubentryFlowManager`, sets `flow.handler`/`context["subentry_id"]` and drives
  `async_remove_subentry`, that `unique_id` must be a string (core's `HomeAssistantError`),
  that the duplicate-`unique_id` guard raises core's `data_entry_flow.AbortFlow` (the whole
  of `data_entry_flow` is not faked here, so the flow's own guard is what the tests see),
  that `entry.supported_subentry_types` reports the subentry type as editable, that the
  registry lives on `hass.data[DATA_REGISTRY]` (the fake keeps it on a `device_registry`
  slot, since the fake `hass.data` map is typed per domain), that child devices need core
  ≥ 2026.9 (**Q8**: `hacs.json` stays `2026.11.0`) and that subentry `data` persists as
  JSON. Needs a run on a real HA ≥ 2026.11 instance.
- `translations/{en,de}.json` gained a `config_subentries.child` section (`entry_type`,
  `initiate_flow.user`/`initiate_flow.reconfigure`, labels per child field in
  `step.user`/`step.reconfigure`) in the files' alphabetical section order.
- Tests: 160 -> 194 (new `tests/logic/test_children.py`, `tests/ha/test_devices.py`, plus
  subentry add/reconfigure/remove in `tests/ha/test_config_flow.py` and subentry
  derivation, runtime merge and orphan drop in `tests/ha/test_coordinator.py`).

## AP16 notes (task + rule config subentries + the declarative action menu)

- **Two more subentry flows:** `LernTauschConfigFlow.async_get_supported_subentry_types`
  returns `{child: …, task: LernTauschTaskSubentryFlow, rule: LernTauschRuleSubentryFlow}`
  with the type names owned by `logic/tasks.py`/`logic/rules.py` (`TASK_SUBENTRY_TYPE =
  "task"`, `RULE_SUBENTRY_TYPE = "rule"`, rule 1). Both keep AP15's contract verbatim --
  add through `async_create_entry(title=…, data=…, unique_id=…)`, edit through
  `async_update_reload_and_abort(entry, subentry, data=…)`, removal is core's own
  `async_remove_subentry(entry, subentry_id)` (**no** remove step), a malformed form
  returns `async_show_form(step_id, errors=…)` -- and add what AP16 needs: the
  **`unique_id` is the model id**, `task_id` (an omitted one is `task_id_for(...)`, the
  slug of kind + question, so a task is addressable without one) and `rule_id` (an
  omitted one is the privilege the rule unlocks, since one rule unlocks one privilege).
  A second subentry with the same id is refused with a form error, and for a rule a
  second rule unlocking one privilege is refused too -- `logic/workflow.py` collects
  unlocked privileges per privilege, so a duplicate would silently overwrite one.
- **Shape in `logic/`** (rule 1, rule 5): `logic/tasks.py` owns the task subentry keys
  (`kind` and `payload` required, `task_id` never a data key since it is the
  `unique_id`; the payload is validated per kind through AP02's `validate_task`, so an
  unknown kind or a payload without a question is a form error) and `logic/rules.py`
  owns the rule keys (`privilege` required, `task_ids` a unique **non-empty** tuple,
  the three budgets optional through AP02's `validate_max_attempts`/
  `validate_expiry_minutes`/`validate_lockout_minutes`, an unknown key rejected).
  `logic/rules.py` ends at exactly 400 lines, the file budget of §4 conventions.
- **Subentries are the source of truth for all three halves (Q3, rule 5):**
  `logic/rules.reconcile_tasks_and_rules(state, tasks, rules)` takes both halves at once,
  because a `Rule.task_ids` references a `Task`: it drops a stored task nobody configures
  -- but keeps one an open challenge or a result still references, so `validate_state`
  cannot be broken -- prunes the challenges/results of the tasks it did drop, repairs a
  rule whose `task_ids` name no longer configured tasks (and drops a rule that then names
  none), and keeps the AP07 shape when a half is `None` (= the entry names no such
  subentries, so a stored document stays runtime data). Every drop/repair is a named note
  in `coordinator.repair_issues` (`state_tasks_without_subentry`,
  `pruned_runtime_of_dropped_tasks`, `state_rules_without_subentry`,
  `rule_task_ids_without_task`, `dropped_rule_without_known_tasks`), the same summary
  shape AP15 introduced for children.
- **The declarative twin of the handlers:** `services.py` gains
  :data:`ACTION_FIELDS` -- service name -> the field names its schema reads -- and
  `services.yaml` declares exactly those, so `tests/ha/test_services_yaml.py` fails the
  moment the two drift. `services.yaml` now uses the real 2026.x surface: a
  `target:` with entity filters (`integration: lerntausch`, `domain: sensor`/`number`)
  on the four child-addressing services, a collapsible section
  (`section_challenge_run`, `collapsed: true`) holding `now`/`seed`, `advanced: true`
  on the expert knobs and `config_entry` selectors (`integration: lerntausch`)
  everywhere `config_entry_id` is offered, plus `number` selectors that are bounded
  (`grade` 1..12 per **Q5**, `seed` bounded, `mode: box`) instead of free text.
  `icons.json` ships here (**Q9** approved): one `mdi:` icon per service.
- **Deviations from the WORKINGPLAN row, recorded:** (a) the row said "entity/device
  filter", but hassfest rejects a `device` filter inside `target:`
  (`raise_on_target_device_filter`, "Services do not support device filters on target,
  use a device selector instead") -> entity filters only, whose keys are core's
  `ENTITY_FILTER_SELECTOR_CONFIG_SCHEMA`; (b) the row said `filters`, the YAML key is
  **singular** `filter` and it filters *entity-valued* fields, which none of ours is
  (ids, a grade, a seed) -> no `filter` key here at all; what has to be tolerated instead
  is the *resolved* target core merges into call data (`service_data.update(target)`,
  core `core.py`; the keys are `TargetKey` + `exclude` + `config_entry_id`), which
  :data:`TARGET_KEYS` documents and a test pins; (c) resolving an `entity_id` back to an
  entry is deliberately **not** done here -- that needs `async_get_config_entry` and the
  per-child entities of AP17, so `child_id` and `config_entry_id` stay the
  authoritative fields and `target:` only says *what the actions UI may offer*; (d) the
  row listed a `select` selector and a `selector` translations section: no LernTausch
  service field is a choice out of a *static* option list (a dropdown of the entry's
  tasks/children is not expressible in `services.yaml`, `docs/config_ui.md` §2.3), and
  adding a `task_kind` field would mean a field the handlers ignore -> no `select`
  selector and no `selector` section shipped; the kind dropdown belongs to the config
  panel (AP21) / an AP17 entity where real options exist.
- **Names and descriptions stay in the language files** (Q9): `services.yaml` is purely
  structural, although hassfest's `CUSTOM_INTEGRATION_EXTRA_SCHEMA_DICT` would allow an
  inline `name`/`description` for a custom integration -- one language file then stays
  the only place a label is written down. `translations/{en,de}.json` gained
  `config_subentries.task`/`config_subentries.rule` (`entry_type`,
  `initiate_flow.user`/`initiate_flow.reconfigure`, `step.user`/`step.reconfigure`
  labels) and moved the `now`/`seed` labels of `offer_challenge` under
  `services.…sections.section_challenge_run.fields`, the path hassfest itself looks a
  section name up in (`strings["services"][name]["sections"][section]["name"]`).
- **Still untested glue, honestly:** that core (not our tests) runs
  `async_get_supported_subentry_types` for the Settings > Devices & services menu and
  reads the `config_subentries`/`services`/`icons` files at all -- hassfest cannot run
  here (no `probatio`), so `tests/ha/test_services_yaml.py` validates the YAML
  *literally* against the shapes in `docs/config_ui.md` §2.3/§2.4, (d) above and
  `helpers/selector.py`; that the subentry forms really offer the labelled fields --
  they still pass `data_schema=None`, AP15's convention here, since the fake
  `data_entry_flow` has no `Form2`, so the `step.*.data` labels of the two new
  subentry types are unverified; and that `entry.get_subentries_of_type(...)` and
  `ConfigSubentry.unique_id`/`data` are the way core hands subentries to a coordinator.
  Needs a run on a real HA ≥ 2026.11 instance. `tests/ha/conftest.py` stays the one
  file above the ≤ 400-line budget (975 lines) -- AP15's recorded deviation.
- Tests: 194 -> 244 (new `tests/logic/test_tasks.py`, `tests/logic/test_rules.py`,
  `tests/ha/test_subentry_flows.py`, `tests/ha/test_coordinator_tasks.py`,
  `tests/ha/test_services_yaml.py`; `test_coordinator.py` was split at its 400-line
  budget rather than grown).

## AP17 notes (per-child entities + actionable notifications)

- **The forward and the unload pair:** `async_setup_entry` awaits
  `hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)` **after** the
  coordinator and AP15's child devices exist -- an entity resolves its coordinator
  from `entry.runtime_data` and hangs below the device of the same child subentry --
  and `async_unload_entry` awaits core's raising twin
  `async_unload_platforms_or_raise(entry, PLATFORMS)` **first** (`config_entries.py`:2977
  /`:2983`), so a failed unload never returns `True`.
  `const.PLATFORMS = ("sensor", "number", "button")` is both halves of one fact: the
  forward list *and* the module file names core's loader imports
  (`Integration.async_get_platforms` imports `f"{pkg_path}.{platform_name}"`), which is
  why `sensor.py`/`number.py`/`button.py` own the entity classes and `entities.py` --
  which can name no entity -- holds only the shared walk.
- **One entity per kind per child *config subentry*, not per child of the state**:
  `entities.child_subentries(entry)` returns `(child_id, subentry_id)` pairs from
  `entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE)` and each platform passes the
  second as `config_subentry_id=` to `async_add_entities` -- the fake
  `EntityPlatform` rejects an unknown one (`helpers/entity_platform.py`:752), so a test
  cannot fake the linkage: `test_an_entity_is_tied_to_its_subentry_and_device` reads
  `config_entry_id`, `config_subentry_id`, `device_id` and `translation_key` back from
  the entity registry. The child device is looked up, never re-declared:
  `entity.device_entry = DeviceRegistry.async_get_child_device_by_identifier((DOMAIN, child_id), entry_id)`,
  because a `device_info` would re-create -- and silently move -- AP15's device. An
  entry in the AP07 seeding shape (no child subentry) gets **no** entity at all.
- **`sensor.status`** writes only what `ws_payload_filter.entity_status_view` says
  (rule 2: that stays the one serialiser), `_attr_native_value` being the child's
  `ChallengePhase` and the extra state attributes the due-window facts
  (`challenge_issued_at`, `challenge_due_at`, `attempts_used`, `max_attempts`, `expired`)
  plus name/grade/lockout -- no `challenge_id`, no `task_id`, no answer, since an AP02
  math `task_id` *is* a slug of its operands (`docs/entities_notifications.md` §5).
  `_unrecorded_attributes` names exactly those fields, `_should_poll` is False and the
  sensor adds/removes its own listener (`async_added_to_hass`/`async_will_remove_from_hass`).
- **`number.grade`** is `EntityCategory.CONFIG` (`_whole_number`, bounds from
  `const.MIN_GRADE`/`MAX_GRADE`, Q5) and overrides only `async_set_native_value`
  -- core marks `set_value`/`async_set_value` `@final`. A turn goes to the
  `lerntausch_set_child_grade` *service*, never to a second grade rule and never by
  mutating the frozen `MappingProxyType` subentry; out-of-bounds or fractional values
  raise `ServiceValidationError` before a service is called (`logic/validation._as_int`
  rejects floats, which is why `_whole_number` is set).
- **`button.offer_challenge`** overrides only `async_press` -- core's
  `_async_press_action` is `@final` and records the press timestamp before awaiting it,
  which `test_press_offers_through_the_service` reads back -- and calls the
  `lerntausch_offer_challenge` service with `child_id`/`config_entry_id`, the same
  handler an action from the actions UI and a WS `challenge_offer` reach, so the three
  cannot drift apart.
  No `available` gate: what a press may do is decided once, in the workflow.
- **Notifications (`notify_helper.py`)**: tag namespace
  `lerntausch_<entry_id>_<kind>[_<child_id>]` (ChoreOps' replace-instead-of-grow handle,
  `docs/choreops_api.md` §2) and two delivery halves of `const.NOTIFICATION_KINDS`.
  The approver-facing ones (`lockout`, `result`, `repair`) are core
  `persistent_notification.async_create`/`async_dismiss` -- both a `@callback`, keyed by
  `notification_id`, so re-creating a tag is an update and a sidebar never grows -- and
  the child-facing ones (`offer`, `pending`) are `notify.<name>` *service* calls
  discovered through `async_services_for_domain(NOTIFY_DOMAIN)` with `blocking=True`
  and no `return_response` (core answers only a `SupportsResponse` service).
  `LernTauschNotifier` re-places the notes a state implies and dismisses the rest, and
  `_note` refuses a kind of the other half (`const.NOTIFICATION_KINDS_APPROVER` vs
  `notify_helper.CHILD_FACING_KINDS`).
- **The push seam (`coordinator.py`)**: `state` became a **property** --
  `property(_state_get, _state_set)`, the way core builds its `_attr_` ones
  (`helpers/entity.py`:359 `_make_attr_property`). A second plain `def state` (mypy's
  write-only idiom) would replace the getter at runtime, i.e. publish nothing and make
  every read return a method. The setter hands a *changed* assignment to every listener
  from `add_state_listener`, in core's `AsyncUpdateCoordinator.async_add_listener` shape
  -- a `@callback` that takes no argument and reads `state` after the assignment -- so
  every AP07-AP16 transition (the AP12 services and the AP13 WebSocket handlers) is
  seen and **neither file had to change**. `async_new`/`async_update` assign
  `repair_issues` *before* the state so a listener reports the notes of the same
  transition, and `clear_state_listeners()` runs on unload, where the entity platforms
  already removed their own listeners. Core's `helpers.dispatcher` is deliberately not
  used: it schedules tasks, which makes the tests nondeterministic; and nothing polls,
  since `manifest.json` says `iot_class: local_push`.
- **Deviations, recorded:** (a) `calendar.due_windows` is **omitted** -- the calendar
  platform's callback API was not read against core sources at this tag, so no fake is
  shipped (`docs/entities_notifications.md` §4); the due-window facts stay in the status
  snapshot and in the `pending` notification. (b) the asymmetry the two halves cannot
  escape: the approver half is synchronous and sees *every* transition, the child half
  needs a coroutine, so `push_child_notifications` is awaited only from
  `async_setup_entry`, `async_press` and `async_set_native_value` -- an answer
  submitted over the WebSocket refreshes the sensors and the approver notes, not the
  child-facing ones. (c) `const.py` now owns the service names
  (`SERVICE_OFFER_CHALLENGE`, …): `services.py` sits at the 400-line budget (399) and
  the entity modules needed a handle for two of them instead of a third copy of the
  literals. (d) `services.yaml`'s `target:` entity filters are untouched and now do
  resolve to the real per-child `sensor`/`number` entities; resolving an `entity_id`
  back to a config entry is still not done, so `child_id`/`config_entry_id` stay the
  authoritative fields (AP16's deviation (c)).
- **Translations:** `translations/{en,de}.json` gained an `entity` section
  (`sensor.status`, `number.grade`, `button.offer_challenge` names), because
  `_attr_has_entity_name` + `_attr_translation_key` are the only naming path a
  per-child entity has -- `hassfest/translations.py` requires one name per
  translation key. No `state`-value translations are shipped: the sensor's phase
  values are the workflow's, not labels for a user.
- **Still untested glue, honestly:** that core -- not our tests -- imports the three
  platform modules by file name and runs the forward/unload pair at all; that the
  shim's `suggested_object_id` stands in for core's `_async_get_full_entity_name`/
  `EntityNamePart`, i.e. that a real entity id is `sensor.<device-name>_status` -- the
  shim uses the *translation key* as the object-id base, adds entities synchronously
  instead of as tasks, and forgets an unloaded entry's entities rather than keeping
  them orphaned; that `entity.device_entry` is the non-deprecated path below an
  existing child device; that a real notify integration registers its services in the
  `notify` domain and accepts our `message`/`title`/`data` payload
  (`NOTIFY_SERVICE_SCHEMA` has no importance field, so none is sent); and that core
  shows a `persistent_notification` in the sidebar. Needs a run on a real HA >= 2026.11
  instance. `tests/ha/conftest.py` stays the one file above the <= 400-line budget
  (1989 lines) -- AP15's recorded deviation, grown again here for the entity chain
  (`Entity`/`SensorEntity`/`NumberEntity`/`ButtonEntity`, `EntityRegistry`,
  `EntityPlatform`, `EntityComponent`, `AddConfigEntryEntitiesCallback`,
  `PersistentNotification`, `DeviceRegistry.async_get_child_device_by_identifier`,
  `hass.config_entries.async_forward_entry_setups`/`async_unload_platforms_or_raise`
  and the fake `hass.states`); AP12's actions/services/WS registration stayed intact.
- Tests: 244 -> 287 (new `tests/ha/test_entities.py`, 351 lines, and
  `tests/ha/test_notifications.py`, 327 lines, split at the 400-line budget rather
  than grown; research notes added as `docs/entities_notifications.md`).

## AP16/AP17 CI fixes (translation schema + test tooling)

The GitHub Actions build for the AP16/AP17 commit was not green. Two hassfest rejections
in `translations/{en,de}.json` and one CI import are now fixed:

- **Section field labels live up top.** hassfest's `services` schema keeps a section as
  `{name, description}` only (`cv.schema_with_slug_keys` with no `fields`), so AP16's
  nesting of the `now`/`seed` labels under `services.offer_challenge.sections.section_challenge_run.fields`
  is invalid. Those labels moved into the service's top-level `fields` (hassfest
  collects a section's own fields from `services.yaml` and accepts them there), and the
  section keeps just its `name`/`description`.
- **Entity names are `entity.<platform>.<key> -> {name}`.** The `entity` translation
  schema keys each entity by platform then translation key with a `{name, …}` mapping, so
  AP17's bare strings (`entity.sensor.status: "Status"`) became
  `entity.sensor.status: { "name": "Status" }` for `status`/`grade`/`offer_challenge`.
- **Test dependency.** `tests/ha/test_services_yaml.py` parses `services.yaml` with
  `yaml.safe_load` (mirroring hassfest's `load_yaml_dict`), so CI `tests.yml` now installs
  PyYAML: `pytest pytest-asyncio ruff mypy pyyaml`. That test was updated to pin the
  corrected structure -- every menu field (section fields included) translated up top, and
  a section translating nothing itself.
- `pytest -q`, `ruff check custom_components tests` and `mypy --strict custom_components/lerntausch/logic`
  are green locally after these fixes.

## AP18 notes (frontend build + resource registration)

New modules and their budget:
`custom_components/lerntausch/frontend_resources.py` (228 lines) is the whole
registration half; `frontend/src/lerntausch-cards.ts` (66) and `frontend/src/index.ts`
(40) are the Lit/TS skeleton inside the 500-line TS budget; `frontend/tsup.config.ts`
(57), `frontend/package.json` and `frontend/tsconfig.json` are the real build
configuration (`npm run build` writes
`custom_components/lerntausch/frontend/lerntausch-cards.js`, 43 lines);
`tests/ha/test_frontend_registration.py` (12 tests, 339 lines) drives it, and
`custom_components/lerntausch/const.py` owns every name of the layer
(`FRONTEND_DIR`, `FRONTEND_MODULE_NAME`, `FRONTEND_URL_BASE`,
`FRONTEND_MODULE_URL_PATH`, `FRONTEND_ASSET_URL_PATHS`, `FRONTEND_VERSION`).
`__init__.py`'s reserved hook is gone: `async_setup_entry` awaits
`async_register_frontend(hass)` and `async_unload_entry` calls `remove_frontend(hass)`,
so the earlier `FRONTEND_REGISTERED`/`register_frontend` no-op and its test were
replaced by `test_setup_entry_registers_frontend`.

What is tested here (12 + 1 assertions sets):
- serving uses the dedicated `/lerntausch/frontend/` prefix, never `/local/...`, and
  every asset is served with `cache_headers=True`;
- the frontend loads exactly one module URL, `…/lerntausch-cards.js?v=0.1.0`, and the
  version -- the `manifest.json` version -- is the cache handle;
- the served file is the per-process `TemporaryDirectory` copy, not the shipped folder
  (`custom_components/…` appears in no served path), and a folder replaced in place
  afterwards does not change what the run serves -- the browser_mod lesson;
- a `.js.gz` sibling of the build travels with the snapshot;
- registration is once per run: a second call reuses one snapshot object, one static
  path and one module URL, and fires the frontend's reload point once;
- an unload takes the module URL off the frontend (twice-running unload stays clean),
  and re-adding the entry without a restart survives core's one-way static-path API --
  the `RuntimeError` of re-registering one URL path is modelled and caught, the
  snapshot still holds the file that serves;
- an integration folder without the built asset registers nothing and still sets up;
- firing `EVENT_HOMEASSISTANT_STOP` runs the listener the registration put on the bus
  and removes the snapshot.

Untested glue and deliberate deviations, honestly listed (`docs/WORKINGPLAN.md` §5 rule 3):
- **The JS is never executed here** (`docs/WORKINGPLAN.md` §7). The 43-line committed
  file is valid, registerable ES2017 ESM -- it parses (checked with esprima-4.0.1 in
  this session) -- but nothing in CI runs it. **Manual test plan** once Node exists:
  1. `cd frontend && npm i && npm run build`, then diff the produced
  `custom_components/lerntausch/frontend/lerntausch-cards.js` against the committed one;
  2. install the integration, open a dashboard: the picker must offer
  `custom:lerntausch-cards` and DevTools must show
  `GET /lerntausch/frontend/lerntausch-cards.js?v=0.1.0` with the long-lived
  `Cache-Control` of core's `CachingStaticResource`;
  3. a card **without** a child shows the empty state, not an error card: since
  **AP49** `setConfig` throws only on a broken configuration, never because the
  child is not (yet) known -- the card picks its child from an **entity
  dropdown** (AP48) and resolves it through the entity registry, so no id is
  typed;
  4. bump `FRONTEND_VERSION` and rebuild: the browser must fetch the new file at all,
  which is what the `?v=` query is for.
- **The committed JS is the build of the committed sources** -- the build runs
  here and in CI: `tests.yml` runs `npm ci`, `npm run check` (tsc), `npm test`
  (vitest) and `npm run build`, and then checks that the committed module is
  **unchanged** by that build (`git diff --exit-code`). A TypeScript error or a
  drift between the sources and the module therefore fails the CI instead of
  reaching a release. The tsup options (`name`, named `entry` mapping, `outDir`,
  `format: ["esm"]`, `bundle`/`splitting`, `treeshake`, `target`, `platform`,
  `minify`, `sourcemap`, `banner.js`) are executed, not just read.
  `.gitattributes` still marks `custom_components/lerntausch/frontend/**` as
  `linguist-generated`, so the committed output stays reviewable and out of the
  language stats.
- **No static-path removal exists in core** (`HomeAssistantHTTP` only adds routes), so an
  unload removes the module URL and keeps the snapshot for the rest of the run --
  browser_mod's exact shape, and the reason a re-add without a restart still serves. The
  `TemporaryDirectory` is dropped by the `EVENT_HOMEASSISTANT_STOP` listener instead.
- `hass.bus.async_listen_once`, `hass.async_add_executor_job` and `hass.config.path`
  are not in the two fact files and were verified in core sources instead
  (`core.py`: `async_listen_once` is a `@callback` that registers straight away and
  returns the unsubscribe handle, which is why the precedents do not await it;
  `async_add_executor_job` is a thread-pool future, the same one core's own
  `async_register_static_paths` wraps its `os.path.isdir` work in). `async_listen_once`
  being awaited -- as an `async def` -- would never register the listener at all, so the
  shim keeps it synchronous and models the unsubscribe handle too.
- aiohttp's duplicate-route failure is modelled, not executed (no aiohttp in CI):
  `Resource.add_route` raises `RuntimeError("Added route will never be executed, method
  GET is already registered")` when a route for that method on that path exists
  (`aiohttp/web_urldispatcher.py`), which is the failure the guard catches.
- `frontend/manifest.json` and the card's `window.customCards` entry are not consumed by
  anything here; `hacs.json` ships no version key, so `manifest.json`'s `version` is the
  only release-version source `FRONTEND_VERSION` mirrors.
- `tests/ha/conftest.py` grew to 2234 lines: the AP15 budget deviation continues (the
  shim now also models `hass.config`, `hass.bus`, `hass.http`, core's
  `StaticPathConfig`/`UrlManager` and the frontend `add_extra_js_url`/`remove_extra_js_url`
  pair plus the frontend integration's own `async_setup`, which is what puts the
  module-URL manager on `hass.data` before any custom integration runs).

## AP18 CI fix (hassfest: `http` dependency)

The hassfest build of the AP18 commit was red with one `[DEPENDENCIES]` error:
`Using component http but it's not in 'dependencies' or 'after_dependencies'`.

- **Why:** hassfest's `script/hassfest/dependencies.py` walks every `*.py` of the
  integration with an `ast` `ImportCollector` and collects each
  `from homeassistant.components.<domain> …` reference. A reference is only legal if
  `<domain>` is in `ALLOWED_USED_COMPONENTS` or in the manifest's `dependencies` /
  `after_dependencies`. AP18's `frontend_resources.py` imports
  `StaticPathConfig` from `homeassistant.components.http` at module level (line 56, a
  real runtime import, not a `TYPE_CHECKING` one), and `http` is in neither set: it is
  not a `Platform` value and not one of hassfest's internal integrations.
- **Fix:** `manifest.json` now declares `"after_dependencies": ["http"]`. `after_` and
  not `dependencies`: `http` is a core component that is always loaded, so all this
  import needs is a load-order statement. `dependencies` would satisfy
  `calc_allowed_references` too, but it states a requirement the user has to satisfy,
  and hassfest's `_validate_dependencies` keeps complaining about `dependencies` entries
  that name an unconditionally loaded core integration (`CORE_INTEGRATIONS`).
- **Not needed:** the other AP17/AP18 component imports are already whitelisted, so
  they need no manifest entry -- `frontend` (also imported in `frontend_resources.py`)
  and `persistent_notification` are in hassfest's internal/core lists
  (`CORE_INTEGRATIONS = {"homeassistant", "persistent_notification"}`), and
  `button`/`number`/`sensor` are `Platform` values. `homeassistant.websocket`,
  `homeassistant.const`, `homeassistant.helpers` and `homeassistant.exceptions` imports
  are not `homeassistant.components.*` at all and never enter the collector.
- **Key order:** hassfest's `sort_manifest` sorts `domain`, `name`, then every other
  key alphabetically, so `after_dependencies` sits directly after `name`.
- Re-checked locally against the plugin's own rule: a 1:1 reimplementation of that
  collector over `custom_components/lerntausch/**/*.py` with the new manifest reports
  no unresolved component. `pytest -q`, `ruff check custom_components tests` and
  `mypy --strict custom_components/lerntausch/logic` are green.

## v0.8.2 -- die ChoreOps-Hälfte kann den Dialog nicht mehr killen (2026-12-14)

Nach v0.8.1 bleibt eine **strukturelle** Lücke: `config_flow.py` importierte die beiden
ChoreOps-Formulare (`flow_choreops`, `flow_choreops_reward`) auf **Modulebene**. Konnte
eines dieser Module nicht geladen werden -- eine umbenannte Core-API, eine fehlende
Abhängigkeit --, lud der **ganze** Dialog nicht ("Der Konfigurationsfluss konnte nicht
geladen werden: 500 Internal Server Error"). Dieselbe Fehlerklasse wie 2022 in 0.6.0, nur
aus der ChoreOps-Ecke. ChoreOps ist aber ein **optionaler** Nachbar: es darf den Rest
nicht mitreißen.

- **Der Import passiert jetzt im Menüpunkt**, nicht auf Modulebene. Ein fehlschlagender
  Import kostet die zwei ChoreOps-Menüpunkte -- der Dialog lädt immer. Ein Mapping, das
  schon existiert, bleibt trotzdem editierbar (der Typ bleibt im Menü).
- **`async_get_supported_subentry_types` wirft nie mehr**: ein ChoreOps, das nicht
  gelesen werden kann, kostet die Menüpunkte, sonst nichts.
- **Core 2026.11+ liest den Erfolg aus Exceptions.** `async_setup_entry` und
  `async_unload_entry` geben nichts mehr zurück (`-> None`); Core meldet für Custom
  Integrationen sonst "returns a boolean from async_setup_entry".
- **Der echte-HA-Test öffnet jetzt alle Flows**: jeder Subentry-Flow und der
  Options-Flow werden gegen das **echte** Core geöffnet -- ein Flow, der dort eine
  Ausnahme wirft, ist ein 500 im Dialog. Grün gegen **2026.11.0** und **2026.12.2**.
- 3 neue Tests in `tests/ha/test_choreops_lazy_import.py`: der Dialog lädt ohne die
  ChoreOps-Module, die Erkennung darf fehlschlagen, und mit ChoreOps kommen beide
  Menüpunkte.

## v0.8.1 -- ChoreOps-Anbindung repariert und optional (2026-12-14)

- **500 beim ChoreOps-Konfigurationsfluss:** `choreops_entities.py`/`choreops_pairs.py`
  riefen `registry.async_entries_for_config_entry(...)` als Methode auf; Core kennt nur
  den Modul-Helper `entity_registry.async_entries_for_config_entry(registry, id)`. Der
  Shim bot die Methode an und verdeckte den Fehler; sie ist dort jetzt entfernt.
- **Zuordnung ließ sich nie speichern:** Core hält Subentry-`unique_id`s über **alle**
  Typen eindeutig. `choreops_link` (Kind-Id), `choreops_reward` und `reward` (Privileg)
  kollidierten mit Kind bzw. Regel (`already_configured`). Diese drei Typen speichern jetzt
  `"<typ>:<id>"` (`subentry_ids.py`); alte Ids ohne Präfix werden weiter gelesen. Der Shim
  prüft die Eindeutigkeit jetzt wie Core.
- **Robuste Flows:** `flow_choreops_guard.py` macht aus jedem unerwarteten Fehler den
  Abbruch `choreops_unavailable` und prüft vorab (ChoreOps fehlt/startet noch, kein Kind,
  kein Privileg, keine Belohnungen) mit verständlicher Meldung.
- **Optional:** Options-Schalter `choreops_enabled` (nur sichtbar, wenn ChoreOps da ist).
  Aus = keine Menüpunkte, keine Brücke, keine Meldungen. Ohne ChoreOps-Subentry gibt es
  keine Support-Hinweise mehr; die Brücke wird nur mit Zuordnung aufgesetzt und kann den
  Eintrag nicht mehr blockieren. Startet ChoreOps nach LernTausch, beobachtet die Brücke
  alle Belohnungs-Status-Sensoren und ordnet beim ersten Wechsel zu.
- Geprüft gegen echtes Home Assistant 2026.11.0 (`tests/realha`, plus manueller Lauf des
  Subentry-Flows bis `create_entry`).

## v0.8.0 -- Einstellungsseite mit Bereichen und Aufgabenverwaltung (2026-12-14)

- **Bug "nur ein Kind":** Core ruft beim Hinzufügen/Entfernen eines Subentries nur
  Update-Listener auf (`_async_save_and_notify`) und lädt den Eintrag nicht neu. Ein
  Update-Listener ist neben `OptionsFlowWithReload` und `async_update_reload_and_abort`
  verboten, deshalb hört `subentry_reload.py` auf `SIGNAL_CONFIG_ENTRY_CHANGED` und lädt
  den Eintrag einmal neu, sobald sich die Menge der Subentry-Ids ändert.
- **Panel mit Reitern** (Übersicht, Kinder, Aufgaben, Regeln, Prämien, ChoreOps, Eltern),
  Reiter im URL-Hash; das Panel liest beim erneuten Einhängen neu.
- **Aufgabenseite** (`panel-tasks.ts`, `panel-tasks-view.ts`): Suche, Filter nach Fach,
  Klasse, Art und Thema, Gruppierung, Paginierung. `get_config` liefert dafür je Aufgabe
  `subject` (Katalog-Fach) und `tags` (eigene + Katalog-Themen).

## v0.7.2 hotfix release (2026-12-11)

- **ChoreOps-Brücke lädt in echtem Home Assistant.** `choreops_bridge.py` rief
  `hass.async_track_state_change_event(...)` auf; diese Methode gibt es in Core
  nicht (die API ist die Funktion `homeassistant.helpers.event.async_track_state_change_event`,
  `helpers/event.py`:198 in 2026.11.0). Sobald eine ChoreOps-Zuordnung einen
  vorhandenen Sensor hatte, scheiterte `async_setup_entry` mit `AttributeError`
  und der ganze Eintrag lud nicht. Der Listener nimmt jetzt das `state_changed`-Event
  und ist ein `@callback`.
- **Shim ehrlich gemacht:** `tests/ha/conftest.py` bietet die erfundene Methode nicht
  mehr an, sondern das Modul `homeassistant.helpers.event` mit der Core-Signatur
  (Event-Objekt, `@callback` verlangt). Ein Test sichert das ab, und der
  `realha`-Job prüft gegen echtes Core, dass die Brücke Cores Funktion nutzt.

## AP54 -- das Notify-Ziel ist ein Dropdown (2026-12-09)

Der Nutzer hat das Freitextfeld im Kind-Formular zu Recht abgelehnt ("was soll
notify ziel, beim einrichten eines benutzes?"). Es war der letzte Rest des
Q12-Verstosses: ein Dienstname musste geraten werden.

- **Das Feld ist ein Dropdown** der real registrierten notify-Dienste
  (`hass.services.async_services_for_domain("notify")`), Wert ist der blanke
  Dienstname, Label `notify.<name>`. `custom_value` ist **aus**: kein Tippen.
- **Nicht angeboten** werden `persistent_notification` (jedes Konto liest den
  Store, AP35/F7) und `send_message` (Entity-Dienst ohne Entity, den diese
  Integration nicht hat). Beide koennen eine Kind-Notiz nicht zustellen.
- **Ein gespeichertes Ziel bleibt waehlbar**, auch wenn sein Dienst
  verschwunden ist, und wird auf den blanken Namen normalisiert.
- **Hilfetext** sagt jetzt, wofuer das Feld da ist und warum geteilte Dienste
  die Notizen der Geschwister zeigen wuerden.
- 4 neue Tests in `tests/ha/test_flow_selectors.py` (Optionen, Normalisierung,
  Filter, Flow-Formular).

Der Plan fuer die verbleibenden Produktluecken steht in
`docs/WORKINGPLAN.md` §13 (AP55-AP63: Eltern, Benachrichtigungs-Matrix,
Aufgabenkatalog, Whitelist/Blacklist, Freigabe, Reward-Entitaeten,
KidsChores-Trigger).

## v0.5.0 feature release (2026-12-09)

Die dritte Ausbaustufe: die **Produktluecken** aus §13 des Arbeitsplans, die
der Nutzer nach v0.4.0 benannt hat -- Eltern, Benachrichtigungen, Katalog,
Whitelist/Blacklist, Eltern-Freigabe und Entitaets-Praemien.

**Warum 0.5.0 und nicht 0.4.1:** die Arbeitspakete aendern die Bedienung
(Es kommen Subentry-Typen und Formularfelder dazu) und das Zustandsdokument
(der Freigabe-Marker `approval` kommt dazu, optional, damit alte Dokumente
weiter laden). Das ist eine Minor-Version.

- **AP54 -- das Notify-Ziel ist ein Dropdown.** Das Freitextfeld im
  Kind-Formular ist ersetzt: die Optionen sind die real registrierten
  Notify-Dienste, `persistent_notification` und der Entity-Dienst
  `send_message` werden nicht angeboten. Ein gespeichertes Ziel bleibt
  waehlbar, auch wenn sein Dienst verschwunden ist.
- **AP55 -- der Eltern-Subentry.** Ein `parent`-Subentry (Konto + eigenes
  Notify-Ziel + die Schalter `notify_enabled`/`own_view`) macht einen Elternteil
  sichtbar und erreichbar. Der **Approver-Listen** bleibt die einzige
  Rechtsquelle -- der Subentry gewaehrt nichts.
- **AP56 -- Benachrichtigungs-Matrix und Ruhezeiten.** Zwoelf Boolean-Schalter
  (`notify_offer_child` bis `notify_lockout_parent`) plus zwei Ruhefenster in
  `entry.options`; sie unterdruecken nur die Notiz, nie den Ablauf. Alle
  Schalter sind **an**, beide Fenster leer (= keine Unterdrueckung), damit ein
  frischer Eintrag sich wie vorher verhaelt.
- **AP57 -- der Aufgabenkatalog.** 23 Katalogaufgaben (Mathematik, Vokabeln,
  Erd- und Naturkunde, Grammatik, Geschichte) nach Fach, Thema, Klassenstufe
  und Schulart. Der Import ist eine **Action** (`lerntausch_import_catalog_tasks`,
  eltern-only) und legt gewoehnliche `task`-Subentries an -- die Subentry bleibt
  die Quelle der Wahrheit. Keine IDs werden getippt: die Filter sind
  Dropdowns.
- **AP58 -- Whitelist/Blacklist je Kind.** Vier optionale Felder
  (`allowed_task_ids`/`allowed_topics`/`blocked_task_ids`/`blocked_topics`) als
  Mehrfach-Dropdowns. **Whitelist zuerst**, Blacklist entfernt danach. Der
  Filter greift im Selektor, bevor die Aufgabe gewaehlt wird.
- **AP59 -- die Eltern-Freigabe.** `answered -> awaiting_approval -> granted|denied`:
  eine richtige Antwort einer Regel mit `require_approval` wartet auf die
  Freigabe und schaltet nichts frei. Der Marker ist ein Vier-Wert-Feld
  (`auto`/`pending`/`granted`/`denied`), damit "nicht gefragt" von "gefragt,
  noch nicht beantwortet" unterscheidbar bleibt. Zwei eltern-only Actions
  (`lerntausch_approve_answer`/`lerntausch_deny_answer`) und die
  WebSocket-Kommandos `lerntausch/approve_answer`/`lerntausch/deny_answer`
  entscheiden.
- **AP60 -- Entitaets-Praemien.** Eine Praemie ist eine **Entitaets-Aktion**
  (`Reward`-Subentry: Privileg, Entitaet, Aktion aus einer Allowlist von
  sechs, optionaler Wert und Gegenaktion). Die Aktion laeuft **erst nach der
  Freigabe**; `deny` und `expired` fuehren nur die Gegenaktion aus. Eine
  fehlende Entitaet ist ein Reparatur-Hinweis, kein stiller Fehler.

**Noch nicht drin (AP61-AP63):** der externe Ausloeser
(`lerntausch.request_reward`) mit den KidsChores-Events, die Eltern-Bedienung
der Karte (Freigabe-Buttons) und die restliche Doku.

## v0.4.0 feature release (2026-12-08)

Die zweite Ausbaustufe nach der Bestandsaufnahme: die Arbeitspakete, die
**Funktion** betreffen (die P1-Pakete waren in v0.3.1/v0.3.2).

**Warum 0.4.0 und nicht 0.3.3:** AP38 aendert das Zustandsdokument (am Kind
stehen jetzt ``streak`` und ``lockout_count``) und die interne Auswahl-API
(``next_grade`` rechnet aus dem persistenten Streak statt aus den letzten
zwei Ergebnissen). Alte Dokumente laden weiterhin -- die neuen Felder sind
optional --, aber die Aenderung an der internen Schnittstelle ist ein
Bruch, also eine Minor-Version.

- **AP36 -- die Elternrechte sind bedienbar.** Die Approver-Konten liegen in
  `entry.options['approvers']`; der Options-Dialog bietet sie als Mehrfachauswahl
  (nur Konten, die **kein** Kind sind), ein Kind-Konto wird abgelehnt, und der
  Coordinator uebernimmt die Liste beim Setup und beim Reload. Die Reihenfolge ist
  fail-safe: Admin -> Elternteil, Kind-Verknuepfung -> Kind, dann Approver-Liste.
- **AP37 -- die Aufgaben passen zum deutschen Lehrplan.** Das kleine Einmaleins
  ab Klasse 3 (vorher erst vollstaendig in Klasse 10), Division ab Klasse 4
  (vorher Klasse 7), negative Ergebnisse und Dezimalzahlen ab Klasse 8, Prozente
  ab Klasse 10. Eine geschriebene Antwort wird mit Dezimalkomma, Tausenderpunkt
  und Einheit gelesen ("2,5", "1.234,56", "12 kg"), `nan`/`inf` werden
  abgelehnt, und zwei Multiple-Choice-Optionen, die sich nur in der Schreibweise
  unterscheiden, machen die Aufgabe nicht mehr mehrdeutig.
- **AP34 -- die eingestellten Budgets wirken.** `history_max_days` wird benutzt
  (vorher ignoriert), der Auto-Miss beim Ablauf wird sauber gemeldet und
  gespeichert (vorher verworfen), eine abgelaufene Challenge hat die Phase
  `EXPIRED`, und die Phase `UNLOCKED` folgt aus dem Kind statt aus der Historie.
- **AP40 -- die Challenge-Id ist opak.** `ch-<kind>-<digest>-<index>` statt
  `ch-<kind>-<task_id>-<index>`: die Rechenaufgabe stand damit im Payload.
- **AP39 -- das Abonnement-Register waechst nicht mehr.** Geschlossene
  Connections werden verworfen, dieselbe Connection nicht zweimal registriert.
- **AP48-AP50 -- die Karte ist bedienbar.** Der Editor waehlt das Kind aus einem
  **Entity-Dropdown** (kein getipptes `child_id` mehr; die Zuordnung laeuft ueber
  die Entity-Registry, also exakt), `setConfig` wirft nicht mehr, wenn das Kind
  noch nicht gefunden wurde (das war ein Race und zeigte die Error-Card), der
  Fokus bleibt beim Tippen erhalten, die Bedienelemente sind 44px gross, das
  Ergebnis wird vorgelesen, und der PIN wird nicht nach jedem Reload neu
  gefragt. 64 vitest-Tests.
- **AP42 -- aufgeräumt.** Alle Produktionsmodule liegen unter der
  400-Zeilen-Grenze (waren bis 559 Zeilen).
- **AP41 -- die PIN schuetzt die Daten.** Sie war nur ein Render-Gate: die Karte
  las den Zustand immer, ein Kind sah alles in den Entwicklerwerkzeugen. Jetzt
  wird erst nach dem Unlock gelesen, und das Label sagt ehrlich "PIN (nur
  Anzeigeschutz)".
- **AP52 -- die Karte spricht die Home-Assistant-Sprache.** Die Karten-Texte liegen
  in den Backend-Uebersetzungen (`selector.card.options.*`, 24 Keys in DE und EN) und
  werden ueber `hass.loadBackendTranslation('selector', 'lerntausch')` geladen --
  asynchron, mit dem eingebauten Baum als Rueckfall. Das echte Core-Schema
  (`script/hassfest/translations.py`, 2026.11.3) wurde nachgebaut und gegen die
  Uebersetzungsdatei validiert: "hassfest would pass".
- **AP53 -- echte Frontend-Tests.** 81 vitest-Tests in 6 Dateien (Ausfuehrung
  statt Substring-Greps), `npm test` in der CI neben `npm run check`.
- **AP38 -- Sperren und Punkte.** Der Punktestand steht **am Kind**
  (`Child.streak`): zwei richtige Antworten in Folge heben die Klasse, zwei
  falsche senken sie, ein gemischtes Paar lässt sie stehen -- und der Stand
  ueberlebt das Pruning des Ergebnisverlaufs. Die **Sperre waechst** mit jedem
  Streich (die eingestellten Minuten verdoppelt, gedeckelt bei einem Tag), und
  das Zuruecksetzen durch die Eltern setzt auch die Striche zurueck. Der
  **Auto-Miss ist neutral** (das Kind war in der Schule): er zaehlt als "nicht
  geloest" fuer das Privileg, bewegt aber weder Klasse noch Streich. Und die
  zugeordneten Aufgaben bleiben erreichbar -- die Zuordnung akzeptiert eine
  Klassenstufe Abstand, sonst wuerde ein Kind, das zweimal richtig antwortet,
  die konfigurierten Aufgaben und damit die Privilegien verlieren.
  13 neue Tests in `tests/logic/test_progress.py`.
- **AP33/AP35/AP47** (in v0.3.1) und **AP24/AP43-AP46** (in v0.3.1/v0.3.2).

## v0.3.2 hassfest release (2026-12-07)

- **hassfest-Fix fuer v0.3.1**: das Manifest nannte `probatio>=0.13.0` als
  `requirements` -- probatio ist eine **Abhaengigkeit von Home Assistant selbst**
  und darf in einem Custom-Integration-Manifest nicht stehen ("Requirement
  probatio>=0.13.0 is a dependency of Home Assistant itself"). Der Import ist
  ueber den Core abgedeckt; der Eintrag ist entfernt.
- **Uebersetzungs-Fix**: der Hilfetext `data_description.grade` stand im
  Kind-Subentry, obwohl es dort kein Klassen-Feld gibt (die Klasse wird
  berechnet). Hassfest meldet: "data_description key grade is not in data".
  Der Hilfetext gehoert zum **Aufgaben**-Subentry und steht dort.
- Version bumped to `0.3.2`.

## v0.3.1 bugfix release (2026-12-07)

Die erste Ausbaustufe nach v0.3.0 -- die Ergebnisse einer Bestandsaufnahme über
das ganze Repository (Formulare, Frontend, Fachlogik, Rechte, Tests/CI/Doku).
Fuenf Analyselaeufe, daraus 31 Arbeitspakete; dieser Release enthaelt die
Pakete, die **kaputt** oder **blockierend** waren.

**Behoben (P1):**

- **Die WebSocket-API war in echtem HA tot.** Core ruft die Handler als
  `func(hass, connection, msg)` auf, LernTausch hatte `(hass, msg, connection)` --
  die Connection landete im `msg`, `connection.user` wurde `None`, **jeder** Befehl
  endete als *unauthorized*. Der Test-Shim rief die Handler in der
  LernTausch-Reihenfolge auf und verdeckte es.
- **Der Rechte-Gate warf fuer alle Benutzer** `AttributeError`: Core kennt
  `User.is_active`, der Code las `user.active`.
- **Alte Dokumente waren nicht ladbar** (`birth_year`/`school_type` Pflicht) --
  ein Upgrade von v0.2.x liess den Config-Entry **nicht aufsetzen**.
- **`challenge_id` wurde doppelt vergeben** (Index = Anzahl statt hoechster Index)
  -> nach dem Pruning ein doppelter Id -> `validate_state` schlug fehl -> der State
  war **nicht mehr ladbar**.
- **Die Services prueften keine Rechte.** Ein Kind konnte eigene Sperre loesen,
  Klasse setzen, fremde Challenges beantworten und mit `now` die Ablauffrist
  umgehen oder die Ergebnis-Historie loeschen. Neu: `services_rights.py` loest
  die Rolle aus `ServiceCall.context.user_id` -> `resolve_viewer` ->
  `require_role`; `now`/`seed` wirken nur im Systemkontext; `link_child` prueft
  die Eindeutigkeit vor dem Schreiben und rollt zurueck.
- **Das Geburtsjahr-Feld war nicht bedienbar.** `probatio.Any("", Coerce(int))`
  serialisiert zu `{"type": "constant"}` -- HA rendert das als **statischen
  Text** (ohne Eingabefeld), und als Pflichtfeld mit Default `""` blockiert es
  zusaetzlich das Absenden.
- **Der Regel-Subentry-Flow war tot.** `SelectSelectorMode.DROPDOWN_MULTIPLE`
  existiert in HA nicht (nur `LIST` und `DROPDOWN`) -> `AttributeError` bei
  jedem Aufruf. Der Test-Shim hatte den erfundenen Wert selbst angelegt und
  den Fehler damit versteckt.
- **Ein Privileg wurde nie freigeschaltet.** Der Aufgaben-Pool bestand nur aus
  *zufaellig generierten* Mathe-Aufgaben, deren Ids nie zu den `task_ids` einer
  Regel passten -- damit waren auch alle Budgets wirkungslos. Neu: der Pool
  besteht aus den **konfigurierten** Aufgaben (Klasse im Payload), der Generator
  ist der Fallback; die Budgets loesen Regel -> Entry-Knobs -> Defaults (Q4).
- **Zwischen Geschwistern flossen Daten.** Die Entity-Attribute (Klasse,
  Schulart, Name, Sperrzeitpunkt) sind fuer *jeden* Benutzer sichtbar; die
  Approver-Notizen (Ergebnis, Versuche, Sperre) lagen in der
  `persistent_notification`, die jedes Konto lesen darf; die Kind-Notizen gingen
  an *alle* `notify.*`-Dienste. Neu: Personendaten nur noch im rechtsgefilterten
  View, generischer Approver-Text, je Kind ein eigenes Notify-Ziel.
- **Die Karte zeigte die falschen Kind-Daten.** Die Kind-ID kam aus der
  Konfiguration statt aus der Autoritaet (`state.viewer`), und das
  "Aufgabe stellen"-Button-Flag haengt an "irgendein Kind existiert".
  Multiple-Choice-Aufgaben waren fuer ein Kind **nicht beantwortbar** (die
  Optionen fehlten in der Kind-Sicht).
- **Die Formularfehler waren rohe Python-Texte** (englisch, technisch). Neu:
  stabile Schluessel mit Uebersetzungen (`flow_errors.py`), der generische
  Fallback verhindert, dass je eine interne Meldung ins UI durchrutscht.

**Weiter:**

- Das Formular zeigt nur noch die Felder der **gewaehlten Aufgabenart**
  (Core's `data_entry_flow.Required`/`Optional` mit `visible=`).
- Das Konto-Dropdown **markiert Elternkonten** und der Flow lehnt sie ab.
- Jedes Feld hat einen **Hilfetext** (`data_description`) in DE und EN.
- `scripts/check_version.py` prueft alle **acht** Versions-Marker -- die
  Automatisierung, die den v0.2.8-Fehler (veraltetes Frontend im Release)
  verhindert.
- Der Release-ZIP traegt kein `__pycache__` mehr, das Frontend wird in der CI
  gebaut und das committete Modul muss dem Build der Quellen entsprechen.
- `mypy --strict` prueft die **ganze** Integration statt nur `logic/`.
- `docs/elternanleitung.md`: die Anleitung fuer Eltern (deutsch).

## v0.3.0 person-only child form release (2026-12-07)

- **The child form carries the person's data only** (**Q13** of
  `docs/WORKINGPLAN.md` §6). It has three inputs:
  - the **Home Assistant account** (dropdown of the accounts this HA knows,
    labelled with their names),
  - the **birth year**,
  - the **school type** (dropdown: Mittelschule / Realschule / Gymnasium).
- **The class (Jahrgangsstufe) is derived**, not asked for: a child enters
  school in the year they turn six and the school year starts on 1 August, so
  `class = school_year - birth_year - 5` (`logic/school.py`). A birth year that
  would place the child outside the classes 1..12 is refused with a message.
- **The name comes with the account** and the **child id is derived from that
  name** -- so neither a name nor an id is ever typed. The "Child ID" text field
  is gone from the form.
- **Everything else left the form**: the privileges are runtime data the
  workflow unlocks (the rules name them), the card PIN is gone (it is a
  frontend gate, not a right and not a model field), and the class is derived.
- `Child` gained `birth_year` and `school_type` (`logic/models.py`); the child
  subentry data keys are now `(name, ha_user_id, birth_year, school_type)`
  (`logic/children.py`). `validate_birth_year` and `validate_school_type` are
  the new scalar validators (`logic/validation.py`).
- **The card shows the class and the school type.** `ENTITY_STATUS_FIELDS`
  (`ws_payload_filter.py`) carries `school_type` next to `grade`, and
  `entity_status_view` fills it from the child -- both are facts about the
  person, not about the rotation, and neither carries an id or an answer
  (rule 2 stays intact). The frontend reads `attributes.school_type` and maps
  the key (`mittelschule` / `realschule` / `gymnasium`) to the name the user
  reads; an unknown key is shown as it is, like
  `logic/school.py::school_type_label` does.
- **The grade knob is a correction now.** `number.grade` still changes the class
  for the running school year (a change of school, a skipped year); saving the
  child's subentry derives the class from the birth year again
  (`number.py`'s module docstring says so).

## AP24 notes (die Formularfelder sind echte Selektoren)

- **Jedes Feld trägt einen echten Selektor.** `TextSelector` für Text,
  `NumberSelector` für Zahlen (mit `min`/`max`/`step`/`mode=BOX`),
  `SelectSelector` für die Auswahlen (`flow_selectors.py`,
  `flow_schemas.py`). Der Grund: das Frontend rendert ein Feld nach dem
  `type`-Schlüssel der Serialisierung, und `probatio.Any("", Coerce(int))`
  serialisiert zu `{"type": "constant"}` -- das Frontend zeichnet das als
  **statischen Text** (`ha-form-constant.ts`), also als Beschriftung **ohne**
  Eingabefeld. Genau das war der gemeldete Fehler "das Geburtsjahr lässt sich
  nicht eintragen".
- **`birth_year` ist ein `NumberSelector` mit dynamischen Grenzen**:
  `min = MIN_BIRTH_YEAR` (1900), `max = school_year_start(heute) - 6` -- das
  Geburtsjahr des jüngsten Kindes, das noch Klasse 1 sein kann
  (`logic/school.py`). Die alte Konstante `MAX_BIRTH_YEAR = 2024` in
  `logic/validation.py` ist damit **veraltet** (sie liegt in der Zukunft) und
  wird dort **nicht** geändert: `logic/` bleibt HA-frei, und die Grenze des
  Formulars ist dynamisch. Die Logik akzeptiert weiterhin bis 2024 -- wer das
  enger haben will, zieht die Konstante in einem eigenen AP nach.
- **Das Geburtsjahr ist im Schema optional** (ohne Default): ein
  Pflichtfeld mit leerem Default blockiert im Frontend das Absenden
  (`checkAllRequiredFields`), ohne dass der Wert eingetragen werden kann. Der
  Flow fragt die Zahl stattdessen selbst ab und meldet "a birth year is
  required" als Formularfehler (`flow_schemas.py::child_birth_year`).
- **Die Aufgaben einer Regel werden als Liste geführt.** Core validiert eine
  Mehrfachauswahl gegen eine **Liste** (`helpers/selector.py`:2020-2027); der
  kommagetrennte String wurde abgelehnt ("Value should be a list"), das
  Bearbeiten einer Regel mit Aufgaben scheiterte daran. `rule_form_values`
  liefert eine Liste, `rule_data_from_form` liest Liste und String.
- **`SelectSelectorMode.DROPDOWN_MULTIPLE` gibt es in HA nicht**
  (`helpers/selector.py`:1961-1965 kennt nur `LIST` und `DROPDOWN`). Der
  Aufruf warf einen `AttributeError` und **der komplette Regel-Subentry-Flow
  war tot** -- das Formular öffnete gar nicht. Der Test-Shim hatte den Wert
  **selbst erfunden** und den Fehler damit versteckt (Shim-Honesty, §5 Regel
  3). Behoben: `DROPDOWN` + `multiple=True`, und der Shim führt den erfundenen
  Wert nicht mehr (er spiegelt jetzt auch core's `StrEnum`-Modi und core's
  `NumberSelectorMode`).
- **Fehler ohne `base`-Feld werden jetzt angezeigt.** `errors={"task_id": ...}`
  und `errors={"rule_id": ...}` trafen Felder, die es seit **Q12** nicht mehr
  gibt -- der Nutzer sah gar nichts. Beide tragen jetzt `base`.
- **Zahlen kommen als `float` aus dem Selektor** (core's `NumberSelector`
  coerced zu `float`), die Logik will `int`: `optional_int` nimmt jetzt einen
  ganzen Float an und `number()` legt ihn als `int` ab.
- **Verifiziert gegen echtes HA 2026.12** (`helpers/selector.py`,
  `probatio.to_field_list`): kein Feld serialisiert zu `constant`, die
  Grenzen stehen im Selektor, eine Liste wird für `task_ids` verlangt und ein
  String abgelehnt.
- Tests: `tests/ha/test_flow_selectors.py` (die Modus-Prüfung, die
  Zahlenfelder mit ihren Grenzen, der Audit "kein Feld ist statischer Text",
  die Liste der Aufgaben), `tests/ha/test_child_flow.py` (das Formular ohne
  Geburtsjahr), `tests/ha/test_subentry_flows.py` (der Regel-Step zeigt sein
  Formular -- der Test, der den `AttributeError` gefangen hätte).

## v0.2.9 dropdown release (2026-12-07)

- **Keine ID mehr raten -- überall Auswahl.** **Q12** of `docs/WORKINGPLAN.md` §6
  ("no manual IDs anywhere") is implemented on both surfaces:
  - **Config-Flows** (`flow_selectors.py`, new): the forms are built **at runtime**
    so their options carry the real data. The child form offers the Home Assistant
    **accounts** as a dropdown, labelled with their names
    (`hass.auth.async_get_users()`, core `auth/__init__.py`:238); the task form
    offers the kinds with German labels ("Mathematik", "Multiple Choice",
    "Vokabeln"); the rule form offers the entry's **privileges** and its
    **tasks** (labelled with the question, which is what the user recognises).
    A stored value that is not on the list any more stays selectable, and
    `custom_value` lets a new value be typed in.
    Core renders those as dropdowns because a flow may put selector objects into
    a `probatio.Schema` -- core's own flows do (`components/anglian_water/config_flow.py`:37,
    `components/lastfm/config_flow.py`:114).
  - **Action menu** (`services.yaml`): the `child_id` field is an **entity
    selector** on the entry's own status sensors, so the user picks "Anna" from a
    dropdown of the real children. The handler resolves the entity id to the
    child id through the entity registry (unique id `{entry_id}-{child_id}-status`,
    `entities_lookup.py`).
- **The `user` selector does not exist in Home Assistant** (verified against core
  2026.11.3 and 2026.12.0: `helpers/selector.py` registers 46 selector types,
  none of them `user`). The `user: {}` selector of v0.2.6/v0.2.7/v0.2.8 therefore
  made **hassfest fail** ("Unknown selector type user") -- the CI of those three
  releases was red, and this release fixes it. The action menu takes the account
  as free text and `svc_link_child` checks it against the real account list
  (`user_id_is_known`), so a typo is refused instead of linking nothing.
- ruff D213 in `config_flow.py`/`services.py` fixed (the CI of v0.2.7/v0.2.8 was
  red on that too).
- New test files: `tests/ha/test_flow_selectors.py` (the dropdowns) and
  `tests/ha/selector_shim.py` (core's `helpers/selector.py` surface, mirroring
  core's API rather than hiding it).

## v0.2.8 benutzerfreundliche Texte release (2026-12-07)

- **Verständliche Anleitungen und Labels** für die Kind-Verknüpfung:
  - Child-Subentry-Formular: Klare Feldnamen ("Name des Kindes", "Klassenstufe", "Home Assistant-Benutzer des Kindes (auswählen)") und Beschreibung, wo die HA-Benutzer-ID zu finden ist (Einstellungen → Personen → [Name] → Benutzer-ID).
  - Service `lerntausch_link_child`: Umbenannt zu "Kind mit Home Assistant-Benutzer verknüpfen", Dropdown-Auswahl erklärt, Elternrechte (Admin) erwähnt.
- DE und EN Übersetzungen vollständig angepasst.
- Version bumped to `0.2.8` across manifest, const, pyproject, frontend; frontend module rebuilt (`lerntausch-cards.js?v=0.2.8`).

## v0.2.6 user-selector release (2026-12-07)

- **ha_user_id ist jetzt auswählbar.** Die `lerntausch_link_child`-Aktion nutzt
  einen HA `user` Selector statt eines freien Textfelds -- der Elternteil wählt
  das Kind-Konto aus einer Dropdown-Liste aller Home Assistant-Benutzer statt
  die ID mühsam abzutippen. `schema_link_child` verarbeitet sowohl das
  Selector-Objekt `{user_id: "..."}` als auch einen direkten String.
- `services.yaml`: `ha_user_id` Feld nutzt `user: {}` Selector.
- `services.py`: `schema_link_child` extrahiert `user_id` aus dem Selector-Dict.
- Version bumped to `0.2.6` across manifest, const, pyproject, frontend; frontend
  module rebuilt (`lerntausch-cards.js?v=0.2.6`).

## v0.2.5 children-as-subentries release (2026-12-07)

- **Kinder werden nicht mehr als kommagetrennter Text angelegt.** Der initiale
  Config-Flow fragt nur noch den Anzeigetitel ab. Jedes Kind wird danach als
  eigene ``child`` Config-Subentry hinzugefügt (über *Configieren → Kind
  hinzufügen*), wodurch jedem Kind eine eigene ``ha_user_id``-Verknüpfung zu
  einem Home Assistant-Benutzer gegeben werden kann.
- ``ENTRY_SCHEMA`` hat kein ``children``-Feld mehr; ``async_step_user`` und
  ``async_step_reconfigure`` verarbeiten nur noch den Titel.
- Translations (en/de): Config-Step-Beschreibung angepasst, ``children_invalid``
  Fehler entfernt.
- Bestehende Einträge mit ``entry.data["children"]`` bleiben funktionsfähig
  (Coordinator-Fallback via ``children_from_entry``).
- Version bumped to `0.2.5` across manifest, const, pyproject, frontend; frontend
  module rebuilt (`lerntausch-cards.js?v=0.2.5`).

## v0.2.4 kind/parent-as-HA-user release (2026-12-07)

- **Kinder und Eltern sind jeweils eigene Home Assistant-Benutzer.** Jeder Child trägt
  ein `ha_user_id` (seine eigene HA-User-ID, verknüpft über die neue
  `lerntausch_link_child`-Aktion). Eltern sind HA-Benutzer mit `is_admin` oder eine
  explizite approver-Liste in `entry.data`. Die WS-Rechte lösen
  `ActiveConnection.user` (`is_admin`, `id`) gegen diese IDs auf: Kinder lesen nur den
  eigenen Stand, Eltern lesen/genehmigen alles.
- **Neue Aktion `lerntausch_link_child`** (`services.py`, `services.yaml`,
  `icons.json`, Translations DE/EN): bindet ein eingeschriebenes Kind an eine HA-Benutzer-
  ID, indem die `child`-Config-Subentry aktualisiert und der Coordinator neu geladen
  wird. Damit kann ein Kind sich mit seinem eigenen HA-Konto anmelden und als eigener
  Nutzer handeln (Challenge annehmen, Antwort abgeben), ohne dass ein Elternteil die
  ID mühsam im Config-Flow-Subentry-Formular eintragen muss.
- `config_flow.py` Child-Subentry-Formular (`CHILD_SCHEMA`) enthält bereits das
  `ha_user_id`-Feld; die Subentry-Verarbeitung in `logic/children.py` prüft
  `ha_user_id` auf Eindeutigkeit.
- `ws_payload_filter.py` `resolve_viewer()` löst `user.id` zu einer Child-Rolle auf,
  wenn es einer Child-`ha_user_id` entspricht; sonst Parent-Rolle für Admins /
  approver-Liste. `websocket_api.py` nutzt `connection.user`, nie `msg["user"]`.
- Version bumped to `0.2.4` across manifest, const, pyproject, frontend; frontend
  module rebuilt (`lerntausch-cards.js?v=0.2.4`).

## v0.2.3 live-test release (2026-12-07)

- **The entry itself failed on real HA (verified on HA 2026.11.3).** With the flow
  fixed, a stock Home Assistant still refused to load the config entry:
  `Error setting up entry Familie Muster for lerntausch` ending in
  `probatio.error.MultipleInvalid: not a valid option at 'data'`. Cause:
  `push_child_notifications` called **every** discovered `notify.*` service with
  one payload, and core validates each call against the schema that service was
  registered with (`ServiceRegistry.async_call`, `core.py`:2994). A stock HA 2026.11
  has two notify services and they do **not** share a schema:
  `notify.persistent_notification` takes `message`/`title`/`data`
  (`NOTIFY_SERVICE_SCHEMA`), while `notify.send_message` is an *entity* service
  (`components/notify/services.py`:36) with `extra=PREVENT_EXTRA` plus an
  `AtLeastOne` over `entity_id`/`device_id`/... -- a LernTausch entry has no notify
  entity to name, so that service can never show the note. The shim registered
  schema-less handlers, which is why the suite stayed green.
- **Fix:** `_service_payload` fits the payload to the service about to be called
  (full note, then message+title, then skip) and core's own dedup key
  `data[ATTR_NOTIFICATION_ID]` carries the notification tag, the one key
  `notify.persistent_notification` reads back and hands to
  `persistent_notification.async_create` as the `notification_id`
  (`components/notify/services.py`:42) -- re-using an id is an `UPDATED`, not an
  `ADDED`, so a child's sidebar stays at one note per kind and child.
- **Config-flow loading no longer depends on the rest of the package.** `__init__.py`
  imported `coordinator`/`devices`/`frontend_resources`/`notify_helper`/`services`/
  `websocket_api` at module level; importing `config_flow.py` runs that first, so a
  failure anywhere in that graph turns into "Invalid handler specified" for the
  dialog. Those imports are now local to `async_setup`/`async_setup_entry`/
  `async_unload_entry`, so `config_flow` needs only `const`, `flow_schemas`,
  `flow_tasks`, `flow_values` and `logic`.
- **Shim made honest:** `_FakeServices` now keeps a `_FakeService` (handler **plus
  schema**) and `async_services_for_domain` returns those objects like core's
  `Service` (`core.py`:2554); new tests cover the rejecting-service skip and the
  "no service can show this note" case.
- **Verified against a real Home Assistant, not a harness:** core's own start-up
  (`bootstrap.async_setup_hass`) with the integration installed in a config dir
  gives: flow handler registered, setup form, `create_entry`, entry
  `ConfigEntryState.LOADED`, 5 services and 6 websocket commands. Same on HA 2026.12.0.
  HA 2026.9.4 is below the declared floor: there the loader reports
  `Cannot find integration lerntausch`, which is why `hacs.json` keeps
  `"homeassistant": "2026.11.0"`.
- Version bumped to `0.2.3` across `manifest.json`, `const.FRONTEND_VERSION`,
  `frontend/package.json`, the tsup banner, the rebuilt module and `pyproject.toml`.

## v0.2.2 live-test release (2026-12-06)

- **Blank input no longer crashes the setup/reconfigure dialog.** The setup and
  reconfigure steps raised `ConfigEntryAuthFailed` for a blank title or malformed
  child list. That exception is meant for `async_setup_entry` reauth, not for a
  config-flow step: on real HA it escapes the flow manager (verified: the flow's
  `async_configure` raises instead of returning a result). Both steps now re-show
  their form with `errors={"base": "title_required" | "children_invalid"}` and keep
  the submitted values as suggestions; `config.error.title_required` /
  `config.error.children_invalid` are translated in DE/EN. The manager validates
  the schema before the step, so the UI path always sends strings.
- Tests updated: blank title / malformed children assert a form + error instead of
  a raised exception. Real-HA reconfigure verified: blank title → form with
  `title_required`, then a valid submit → `reconfigure_successful`.
- Version bumped to `0.2.2` across `manifest.json`, `const.FRONTEND_VERSION`,
  `frontend/package.json`, the tsup banner, the rebuilt module and `pyproject.toml`.

## v0.2.1 live-test release (2026-12-06)

- **The real "Invalid handler specified" cause (verified on HA 2026.11.3).**
  v0.2.0 replaced the nonexistent `ConfigAuthFailed`, but the Configure button still
  failed because importing the package runs `__init__.py` → `notify_helper` →
  `ws_payload_filter.py`, which imported `from homeassistant.websocket import
  PermissionsRequired`. **Core has no `homeassistant.websocket` module** (the websocket
  API lives in `homeassistant.components.websocket_api`) and no `PermissionsRequired`
  symbol. Core's `_load_integration` catches the resulting `ModuleNotFoundError`, logs
  `Error occurred loading flow for integration lerntausch: ...`, and raises
  `UnknownHandler` — exactly the dialog the user saw. The voluptuous→probatio engine
  switch was *not* the cause: 2026.11.3 still installs `voluptuous==0.16.0` and aliases
  it in `homeassistant/__init__.py`.
- **WebSocket glue moved to the real core API.** `websocket_api.py` now imports
  `homeassistant.components.websocket_api`, registers with
  `async_register_command(hass, handler)`, uses `@websocket_command` +
  `@async_response`, and sends with `ActiveConnection.send_message(...)`.
  `ws_payload_filter.py` raises a local `PermissionsRequired(Unauthorized)`; core now
  reports it as `code: unauthorized` instead of crashing on an invented exception.
- **Probatio form schemas.** `flow_schemas.py` imports `probatio` directly
  (`Schema`/`Required`/`Optional`/`Any`/`All`/`Coerce`/`Range`/`In`), the engine core
  itself uses; the shim and tests follow. This modernises the AP14-AP16 schemas without
  being the load fix.
- **Read-only entry mappings (real-core bug found by verification).** Core stores
  `ConfigEntry.data`/`options` as `MappingProxyType`, never `dict`. The reconfigure flow
  guarded with `isinstance(entry.data, dict)`, so on real HA the form suggested empty
  title/children; `children_from_entry` dropped the setup form's child names for the
  same reason. Both now use `collections.abc.Mapping`, and the shim stores read-only
  mappings too so the suite catches this class of bug.
- **Blank subentry id fields (real-form bug).** An untouched child/task/rule `*_id`
  field submits `""`; the flows passed that to `child_id_for`/`task_id_for`/`rule_id_for`,
  which correctly reject a blank *explicit* id, so adding any subentry from the UI
  failed with "must not be empty". The flows now map `""` to "no explicit id" and derive
  the slug (child name, kind+question, privilege).
- **Independent real-HA verification.** A throwaway venv with
  `homeassistant==2026.11.3` on Python 3.14 loaded the package through core's own
  `_load_integration`, confirmed `HANDLERS["lerntausch"]`, started the setup form, and
  completed real setup, options, child, task, rule and reconfigure flows. The new
  `tests/ha/test_real_ha_import.py` re-runs that check in a subprocess when a real
  wheel is installed and skips in CI.
- Version bumped to `0.2.1` in `manifest.json`, `const.FRONTEND_VERSION`,
  `frontend/package.json`, the tsup banner, the rebuilt module and `pyproject.toml`.
  `pytest`, `ruff check` and `mypy --strict custom_components/lerntausch/logic` green.

## v0.2.0 live-test release (2026-12-05)

- **Fixed the Marketplace "Configure" crash.** `config_flow.py` imported
  `ConfigAuthFailed` from `homeassistant.config_entries`; that name never existed in
  core (the real error is `ConfigEntryAuthFailed` in `homeassistant.exceptions`), so the
  integration module failed to import and the Configure button surfaced the error.
- **Real config/options/subentry forms.** All flows passed `data_schema=None` (empty
  dialogs), and the options flow handed a plain dict to
  `add_suggested_values_to_schema` (core requires a schema object). `flow_schemas.py` now
  owns schemas for setup, reconfigure, options, child, task and rule, plus
  form->logic conversion (comma-separated lists, blank optional numbers). The setup
  dialog, *Configure*, *Add child/task/rule* and every reconfigure step render inputs
  and prefill current values.
- **Working child dashboard card (AP19).** `lerntausch-cards.js` (rebuilt with tsup)
  now renders a child's name, grade, phase, attempts and due window from the AP17
  `sensor.status` entity, subscribes once to `lerntausch/subscribe_state`, reads the
  open challenge via `lerntausch/get_state`, and offers/answers through the integration
  WebSocket commands. Includes the picker entry, `getConfigForm`, DE/EN strings and the
  card-level PIN gate. A parent view also gets the "offer challenge" action.
- `tests/ha/test_frontend_card.py` pins the built module's contract (element name,
  version, picker/editor hooks, one subscription, WS commands, no answer reads).
- Version bumped to `0.2.0` in `manifest.json`, `const.FRONTEND_VERSION`,
  `frontend/package.json`, the tsup banner, the built module and `pyproject.toml`.
  Published as a **normal** release so Marketplace/HACS offer the update
  (pre-releases are ignored by default). **Superseded by v0.2.1:** this release still
  imported the nonexistent `homeassistant.websocket`, so Configure kept failing.

## v0.1.0 live-test release (2026-12-05)

- Published `v0.1.0` as a **GitHub pre-release** from the AP18 commit so the repository can
  be installed and updated through **Settings > Marketplace** (custom repository by link)
  and HACS without waiting for AP23. `manifest.json` already carried `0.1.0`, so the
  release workflow's tag/version check passes unchanged; no code or version bump was
  needed.
- Consequence for the plan: AP23 can no longer publish `v0.1.0`. Its release step becomes
  the next version (`0.2.0`, or `0.1.1` if AP19-AP22 are shipped as patches) and the
  `manifest.json`/`const.FRONTEND_VERSION` pair moves together, as before.
- What is live-tested with this release: config flow (AP07/AP12/AP14), child/task/rule
  subentries and devices (AP15/AP16), per-child entities and notifications (AP17), and
  frontend resource registration (AP18). The dashboard cards themselves (AP19/AP20), the
  config panel (AP21) and import/export (AP22) are still pending, so the card picker only
  offers the AP18 skeleton.

## AP31 notes (rights in the service path)

- **The gap:** core checks **no** rights on a service call. The REST view
  (`homeassistant/components/api/__init__.py`: `APIDomainServicesView.post`) and the
  WebSocket command `call_service` hand the call to `ServiceRegistry.async_call`,
  which runs the handler without asking who the caller is -- so before AP31 every
  logged-in account could call every LernTausch action.
- **The caller:** the call's `context`. Core builds it with the id of the account the
  call was made for -- `ActiveConnection.context`
  (`components/websocket_api/connection.py`:124) for the WebSocket API and
  `HomeAssistantView.context` (`helpers/http.py`:144) for the REST view -- while an
  **automation** runs in the system context (`user_id` is `None`). The shim grew a
  `homeassistant.core.Context`/`ServiceCall` for that, and `_FakeServices.async_call`
  now hands the handler a `ServiceCall` the way core does (`core.py`:3011/3078)
  instead of the bare data mapping.
- **The role:** the *same* `resolve_viewer` the WebSocket path uses
  (`ws_payload_filter.py`), with the same approver list -- which moved to
  `ws_registry.py`, because `websocket_api` imports the service handlers and the
  service path may not import `websocket_api` back. An admin or an explicitly
  approved account is a parent, an enrolled child's account is a child; an account
  that does not exist any more, is inactive, or matches nobody is refused with a
  `ServiceValidationError` (the type the actions UI shows), never silently.
- **Parent-only:** `offer_challenge`, `set_child_grade`, `reset_lockout`,
  `repair_state`, `link_child`. **Child:** `submit_answer` -- and only for their own
  open challenge (`require_challenge_owner`). A **system** context (an automation) is
  let through: it is not a person, and a legitimate automation must not break.
- **`now`/`seed`:** accepted only in the system context. In a user context `now`
  becomes the coordinator's clock and `seed` is dropped -- a `now` in the past would
  walk around the expiry window and the lockout, a `now` in the future would move the
  lockout years away and prune the **whole result history**, and a `seed` would let
  the caller pick the easiest task. They are *ignored* rather than refused, so a
  stored automation or an action form that carries the field keeps working; the rule
  is the same for a parent, because the clock is not the caller's to choose.
- **`link_child`:** the account must exist and must not belong to another child (the
  rights model resolves a caller to the *first* matching child, so a shared account
  would leave the second child unreachable). The write into the `child` config
  subentry and the reload that follows it are one step: a failing reload rolls the
  subentry back and reports a `ServiceValidationError` instead of leaving an entry
  whose configuration and runtime disagree.
- **The split** (the file budget, 400 lines): `services.py` (336) holds the handlers
  and the registration; `services_schemas.py` (243) the call-data contract
  (`ACTION_FIELDS`, `TARGET_KEYS`, the `schema_*` validators); `services_rights.py`
  (270) the rights model and the guard; `services_target.py` (105) what a call
  addresses (entry, coordinator, child); `services_link.py` (159) the atomic account
  link; `ws_registry.py` (69) the registry the two rights paths share.
- **Still untested glue, honestly:** that core really hands a service handler a
  `ServiceCall` with the session's user in its context (the REST view and the
  WebSocket command are read from core 2026.12.0, the run on a real instance is
  still open), that `hass.auth.async_get_user` returns the same record the WebSocket
  connection carries, and that core shows a `ServiceValidationError` of a service
  call in the actions UI. Needs a run on a real HA >= 2026.11 instance.
- **Known gap, deliberately left to AP35/AP36:** the *entity* surface. A press of
  `button.offer_challenge` or a turn of `number.grade` runs in the system context
  (core does not hand the entity the context of the session that triggered it), so
  the parent-only rule does not fire there. The card offers both to a parent only.
- Tests: 13 new tests in `tests/ha/test_service_rights.py` (362 lines: the rights of
  every action, the clock, the account link and the system context); the suite has
  322 tests.

## Open

- **Plan approved: `docs/WORKINGPLAN.md`** (missing config surface in **Settings >
  Devices & services** + dashboard layer). Decisions on 2026-12-04: dashboard strategy
  **A + D** (own bundled JS module: dashboard cards + config panel via
  `config_panel_domain`, Mushroom-compatible through `window.customCardFeatures`
  + entities), **AP renumbering accepted** (AP12-AP23, old AP12 sensors -> AP17),
  **subentry = source of truth** for children/tasks/rules (`State` keeps runtime data).
  Research facts: `docs/config_ui.md`, `docs/dashboard_integration.md`. The AP table
  above was rewritten at the start of AP12 (D2 accepted). Q4 and Q5 were answered at
  AP14 (entry options are defaults, grade bounds stay fixed). **Q3 is fully implemented at AP16**
  for all three halves (`State.children`, `State.tasks` and `State.rules` are derived from
  the entry's config subentries on load, an orphan `State` task/rule is dropped with its
  open challenges and results and reported in `coordinator.repair_issues`): still open
  Q6-Q8 + Q11 in WORKINGPLAN §6 (**Q9 answered and shipped: `icons.json` came with AP16**).
- ChoreOps release/API surface: `ccpk1/ChoreOps` v1.6.0 (schema 160, HA ≥ 2025.6, domain `choreops`, storage key `choreops_data_<entry_id>`, no WebSocket; surface = HA services + dispatcher signals + entities) — resolved in `docs/choreops_api.md`.
- **Die `unique_id`-Formen der ChoreOps-Entitäten sind lokal nicht prüfbar** (kein Home Assistant mit ChoreOps in diesem Workspace). AP75 liest sie tolerant und überspringt, was es nicht kennt (`choreops_entities.py`); nach dem ersten Live-Test ist die Zuordnung gegen das echte ChoreOps nachzuprüfen (AP76/AP77).
- Do children get their own HA login or only PIN on shared tablet? Both supported.
- ~~Frontend build tool choice (Vite vs Rollup) -> AP18~~ -- answered at AP18: **tsup**
  (esbuild plus Rollup bundling), see the Decisions section.
- **`calendar.due_windows` was not shipped at AP17**: only `sensor`/`number`/`button`
  were verified against core @2026.11.3, so no calendar platform is faked
  (`docs/entities_notifications.md` §4). The due-window facts live in `sensor.status`
  and in the `pending` notification; a calendar surface belongs to a later AP once its
  callback API is read.
- Additional task types (fill-in-the-blank, photo) -> out of scope for v0.1.0.

## AP32 notes (the WebSocket wire protocol)

- **The gap:** core validates every websocket message **before** a handler sees it
  (`components/websocket_api/connection.py`:325 calls `schema(msg)`) and the schema
  **rejects unknown keys** -- `probatio`'s default `PREVENT_EXTRA`, which
  `BASE_COMMAND_MESSAGE_SCHEMA` (`components/websocket_api/messages.py`:31) does not
  override. The schemas of `websocket_api.py` declared only `type` plus the required
  fields, while `docs/ws_api.md` documented `now` and `config_entry_id` as well: every
  message that carried one of them was refused with core's `invalid_format`. The
  documented protocol simply did not exist.
- **The schemas now:** every command declares its fields with `probatio.Required` /
  `probatio.Optional` (the way core declares its own commands,
  `components/websocket_api/commands.py`:345) -- `config_entry_id` is **optional on
  every command**, `now` and `seed` are **gone from the wire protocol**. The handlers
  build the service call data from the named fields only, so the clock is the
  coordinator's and the task choice is not the caller's (the same rule the service
  path applies in a user context, see AP31).
- **The entry target:** `config_entry_id` names the entry a command works on. The
  **viewer is now resolved against that entry** -- the order was reversed: the viewer
  used to be resolved against the singleton (`resolve_coordinator(hass, {})`), so with
  two entries set up *every* command died with "multiple LernTausch entries are set
  up", even when the message named an entry. The ambiguous case now **names the
  entries to choose from** (title plus id) instead of only counting them
  (`services_target.resolve_entry` grew the `source` prefix, so the message says
  "websocket:" or "services:").
- **The role gate is fail-closed now:** `require_role(command, viewer)` is the first
  statement of **every** handler -- `submit_answer` had only the owner check, so the
  `CHILD_COMMANDS` list was never read (two lists with the same truth, one of them
  dead). `submit_answer` keeps `require_challenge_owner` on top.
- **The shim validates like core (shim honesty, WORKINGPLAN §5 rule 3):** the `cmd`
  decorator builds the command's schema the way core's `websocket_command` does
  (`BASE_COMMAND_MESSAGE_SCHEMA.extend(schema)`, which requires the message `id` and
  rejects unknown keys), and the dispatcher hands the handler the **validated**
  message. Before AP32 the shim only checked that the required keys were present, so
  the whole suite ran a protocol that real Home Assistant rejects. The shim invents
  no core function: the base schema and `cv.positive_int` are core's own definitions
  (`helpers/config_validation.py`:180), mirrored here.
- **Verified against real HA 2026.12.0**: the six commands register, every schema
  accepts the documented message and refuses `now`, `seed` and `user` with
  `probatio.Invalid` (core's `invalid_format`), and a message without `id` is refused.
- Tests: 8 new tests in `tests/ha/test_websocket_protocol.py` (the protocol itself:
  the refused unknown field, the refused `seed`, the refused missing `id`, the viewer
  against the targeted entry, the message that names the entries, the command that
  works with two entries, the coordinator's clock and the schema contract of every
  command); the existing websocket tests now send the `id` core requires and no
  `now`/`seed`.
- **Still untested glue, honestly:** that a *real* browser client sends the `id` and
  the declared fields only -- the bundled card does
  (`frontend/src/lerntausch-cards.ts`), but a third-party client is not proven. Needs
  a run on a real HA >= 2026.11 instance.

## AP35 notes (kein Datenleck zwischen Geschwistern)

- **Der gemeinsame Entity-Attribut trägt keine Personendaten mehr (F9).** Eine
  Entity-Attribute ist für **jeden** Browser-Benutzer sichtbar, also auch für
  das Geschwister. `ENTITY_STATUS_FIELDS` (`ws_payload_filter.py`) hält jetzt
  nur noch den Ablauf der Rotation: `phase`, `locked`, `challenge_issued_at`,
  `challenge_due_at`, `challenge_expiry_minutes`, `attempts_used`,
  `max_attempts`, `expired`. `child_id`, `child_name`, `grade`, `school_type`
  und `locked_until` sind raus -- sie stehen in der **rechtsgefilterten** Sicht
  (`status_views.child_status_view`), die einem Kind nur die *eigenen* Daten
  zeigt.
- **Die Statusansichten liegen jetzt in `status_views.py`** (die 400-Zeilen-
  Grenze): `entity_status_view` (das geteilte Attribut) und
  `child_status_view` (die eigene Sicht des Kindes mit Name, Klasse, Schulart
  und Sperrzeitpunkt). `ws_payload_filter.py` re-exportiert beide.
- **Der Kind-View kennt jetzt den Status und die MC-Optionen (F14).**
  `filter_payload` liefert `{"viewer", "status", "open_challenges"}`; die
  Optionen einer Multiple-Choice-Aufgabe stehen im Challenge-View -- **ohne**
  `correct`. `ANSWER_FIELDS` ist jetzt die Whitelist der *antworttragenden*
  Felder (`target`, `expected`, `operands`, `operator`, `correct`, `answers`,
  `word`); `options` steht **nicht** darin, weil die Optionstexte die Antwort
  nicht verraten -- nur `correct` tut das. `sanitize_task_payload` ist der
  lebende Filter, den `child_open_challenge` benutzt (vorher toter Code).
- **Die Approver-Notiz trägt nur noch einen generischen Text (F7).** Core
  registriert `persistent_notification/subscribe` **ohne** Admin-Gate, also
  liest jedes Konto die Notizen. Die Note nennt jetzt weder Kind noch Ergebnis
  noch Versuche noch Sperrzeitpunkt; die Details stehen auf der
  rechtsgefilterten WS-Oberfläche (der Elternview trägt den ganzen State plus
  `repair_issues`).
- **Jede Kind-Notiz geht nur an das Ziel des Kindes (F8).** Das Ziel steht als
  `notify_service` in der Kind-Subentry (`notify_targets.py`); ohne Ziel geht
  **keine** Kind-Notiz an die geteilten `notify.*`-Dienste. `notify_service` ist
  ein **Runtime-Key** der Subentry: die Logikschicht kennt nur die
  Personendaten und lehnt jeden anderen Key ab, deshalb strippen die beiden
  Nahtstellen (Coordinator und Config-Flow) ihn
  (`notify_targets.without_notify_service`). `notify.persistent_notification`
  ist **kein** Kind-Ziel: dessen Store liest jedes Konto -- die Notiz des einen
  Kindes wäre dort wieder das Leck des Geschwisters.
- **Nicht angefasst (bewusst):** `logic/` bleibt unverändert -- die
  Notify-Konfiguration liegt deshalb als HA-Schicht-Key der Subentry neben dem
  Modell und nicht im Modell.
- **Frontend:** ein anderer Agent arbeitet parallel an `frontend/` (AP47), also
  bleibt die Karte dort liegen. **Offen und zu melden:** die Karte muss Name,
  Klasse und Schulart aus dem WS-View lesen (`state.status` im Kind-View,
  `state.children[]` im Elternview) statt aus dem Entity-Attribut, und die
  MC-Optionen aus `open_challenges[].options` übernehmen (AP51).

## AP36 notes (die Elternrechte, die Q6 versprochen hat)

- **Die Approver-Liste ist jetzt eine Option des Eintrags.** `logic/options.py`
  kennt den neuen Schlüssel `approvers` (`OPTION_KEYS`, `options_defaults()`,
  `normalise_options()`); die Werte sind eine Liste von **User-IDs**, getrimmt,
  nicht leer und ohne Doppelung (`validate_approvers`). Der Default ist die
  leere Liste -- die sichere Richtung, in der nur Admins Elternrecht haben.
- **Der Options-Dialog wählt die Elternkonten aus.** Der neue Schalter
  `flow_approvers.py` baut das Dropdown: alle HA-Konten **außer** den
  Konten der Kind-Subentries (ein Kind ist nie ein Elternteil, **Q6**).
  Core kennt keinen `user`-Selector, und `homeassistant.data_entry_flow`
  bietet keine Mehrfachauswahl -- die Mehrfachauswahl ist Core's
  `SelectSelector(multiple=True)` auf dem Modus `DROPDOWN`
  (`helpers/selector.py`:1961-1965 kennt nur `LIST` und `DROPDOWN`), wie
  schon bei den `task_ids` einer Regel. Ein gespeichertes Konto, das nicht
  mehr auf der Liste steht, bleibt auswählbar.
- **Ein Kindkonto als Approver ist ein Formularfehler.** `flow_approvers
  .approver_conflict` prüft das beim Speichern; der Flow meldet
  `child_is_approver` (übersetzt in `translations/{en,de}.json` unter
  `options.error`). Zusätzlich ist die Reihenfolge im Rights-Modell die
  sichere: `ws_payload_filter.resolve_viewer` prüft **erst** die Kind-Verknüpfung
  und **danach** die Approver-Liste -- ein Kindkonto bleibt ein Kind, auch wenn
  es (fälschlich) in der Liste steht. Ein Admin bleibt Elternteil.
- **Der Coordinator übernimmt die Liste beim Setup und beim Reload.**
  `LernTauschCoordinator._apply_approvers` liest sie aus `entry.options` und
  ruft `ws_registry.set_approvers(hass, ids)` -- damit greift
  `resolve_viewer` und der zweite Elternteil darf. Die Liste ist damit im
  **Service-Pfad** genauso wirksam wie im WebSocket-Pfad (beide lesen
  `ws_registry.approver_ids`).
- **Der Eltern-View nennt die Approver.** `lerntausch/get_state` liefert im
  Elternview zusätzlich `approvers` (`{"viewer": <fragendes Konto>, "ids":
  [<Approver-IDs>]}`. Der Kind-View trägt das Feld **nicht** -- seine
  Schlüssel bleiben `viewer`, `status`, `open_challenges`.
- **Zwei neue Module, weil die Zeilengrenze gilt:** `flow_approvers.py` (die
  Approver-Oberfläche) und `flow_options.py` (der Options-Flow, der aus
  `config_flow.py` herausgewandert ist -- die Datei ist dadurch **nicht**
  gewachsen). `config_flow.py` re-exportiert `LernTauschOptionsFlow` weiter.
- **Der Shim Deckung:** `homeassistant.data_entry_flow` kennt keine
  Mehrfachauswahl; die kommt aus dem Selektor. `tests/ha/conftest.py` gibt
  dem Options-Flow jetzt ein `hass` (Core setzt es vor dem ersten Schritt),
  weil der Options-Flow die Kontenliste braucht.
- **Frontend:** ein anderer Agent arbeitet parallel an `frontend/` -- die
  Karte liest den neuen `approvers`-Block noch nicht.



- Local workspace uses Alpine Linux; tooling installed via apk (python3.14, pytest 9, ruff 0.15, mypy 1.19). CI uses Debian + pip installs.
- `hassfest` step in CI is best-effort and skipped if HA cannot be pip-installed; JSON key validation is authoritative.

## AP55 notes (der Eltern-Subentry)

- **`Parent` ist config, nie a model of the document (**Q3**).** `logic/parents.py`
  adds a frozen `Parent` (account, own notify target, two switches `notify_enabled`
  and `own_view`). It never joins the stored `State` and never reaches the rights
  registry -- `_apply_approvers` (AP36) stays the single rights path, so a
  `parent`-Subentry grants **no** right (**§13.4** "keine neue Rechtequelle", **Q14**).
- **The account is the handle.** The `unique_id` of the subentry **is** the account
  id (`parent_account_ids`, `parent_id_for`), so a parent is addressable without a
  typed id (**Q12**) and one account gets one subentry (`parents_from_subentries`
  refuses the same account twice).
- **The form offers only the accounts that can be a parent** (`flow_parents.py`):
  the same dropdown the Options dialog builds (`flow_approvers.approver_options`),
  i.e. every account **minus** the child accounts, and the notify dropdown of
  **AP54** is reused. A child account is additionally **refused** when it arrives
  by another route (import, an account that became a child's afterwards) --
  `parent_target_conflict` reruns `approver_conflict` and answers with the stable
  key `parent_is_child` (**Q6**), never with a raw Python message (**AP43**).
- **The switches are core's `boolean` selector type** (`BooleanSelector` /
  `BooleanSelectorConfig`, `docs/config_ui.md` §2.3). The shim gained both classes
  mirroring `helpers/selector.py` (:557 and :561, core coerces with
  `probatio.Coerce(bool)`), because the shim had only the number/select/entity
  selectors and must not hide a missing type.
- **The coordinator takes the subentries over** (`_apply_parents`): the kept parents
  end up in `coordinator.parents`, their deliverable targets in
  `coordinator.parent_targets` (a targetless or switched-off parent is **not** in the
  mapping -- §13.4's safe default). Inconsistencies are **notes** in
  `repair_issues`, never a crash and never a silent fix:
  `parent_account_is_child`, `parent_without_parent_rights` (the account is neither
  approver nor admin, so the user has to fix the Options dialog), and
  `parent_subentry_unreadable` counts the subentries the entry could not read.
- **Still not consumed:** `parents` and `parent_targets` are loaded and reported, but
  **nothing delivers a note to a parent target yet** and the parent's own view does
  not exist yet -- that is AP56 (notification matrix) and AP62 (parent UI). The
  switches are stored so those APs can read them, and they are tested as stored
  config only.
- **Tests:** 28 new tests -- `tests/ha/test_flow_parents.py` drives the real
  `LernTauschParentSubentryFlow` through the shim (dropdown contents, the refused
  child account and its error key, one account one subentry, reconfigure keeps the
  `unique_id`), `tests/ha/test_parent_takeover.py` runs the coordinator (takeover,
  the three repair notes, an unreadable document still loads, the subentry grants no
  right), `tests/logic/test_parents.py` pins the logic layer (defaults, round trip,
  duplicates refused).
- **Translations:** `config_subentries.parent` exists in `translations/{en,de}.json`
  with `entry_type`, `initiate_flow`, `step.{add,reconfigure}` data labels,
  `data_description` for all four fields, the seven `error` keys and
  `abort.reconfigure_successful`. The German texts were rewritten to proper German --
  the first draft of this AP had English sentence structure inside the German file,
  which is the same defect AP43 fixed for the other blocks.
- **Unverifiable here (needs a real HA ≥ 2026.11 run):** the `parent` subentry type is
  now offered by `async_get_supported_subentry_types` (`config_flow.py`), and the new
  translation keys must pass hassfest. Neither runs in this environment: the harness is
  our own shim, and hassfest is skipped in CI when HA cannot be pip-installed.

## AP56 -- Benachrichtigungs-Matrix und Ruhezeiten (done)

- Zwölf Boolean-Schatern (`notify_<event>_<role>`, `logic/notifications.py`) plus
  two Ruhefenster (`quiet_hours_child`/`quiet_hours_parent`) join `OPTION_KEYS`
  in `logic/options.py`; `notify_allowed(options, event, role, now)` is the
  layer's only delivery question. `flow_schemas.py` draws twelve `BooleanSelector`
  entries plus two `text_selector()` entries in `OPTIONS_SCHEMA`; the matrix
  survives a reload because the Options flow writes it into `entry.options`.
- `notify_helper.py` consults `notify_allowed` before every push (child-facing
  and parent-facing), and the `notify_enabled` switch of a parent subentry plus
  the per-child notify target stay the hard gates (AP35/F8). The matrix
  suppresses **only** the note, never the workflow.
- Default is **on** for every switch and **empty** for every window -- a fresh
  entry keeps behaving like before (AP17/AP35 always sent the child-facing note
  and the generic approver pointer).
- One flaky test fixed: `test_a_quiet_window_silences_the_delivery_only` ran at
  wall-clock time; it now pins `T0` (= 16:00, inside 15:00--17:00) so the
  suppression is deterministic regardless of CI time, and the wall-clock noise
  from the entry's own setup is cleared before the assertion.

## AP57 -- Aufgabenkatalog und Import-Action (done)

- `logic/catalog.py` owns the catalog as **23 frozen `CatalogTask` records** --
  10 math, 4 vocabulary, 3 geography, 2 science, 2 grammar, 2 history. The
  grouping keys are the catalog's own: six `subject` keys, 16 `topics`, a `grades`
  range per task and the `school_types` that offer it, so one entry is filterable
  by Fach, tag, Klassenstufe **and** Schulart at once (**Q16**).
- The catalog is validated **at import**: `_validate_catalog` runs while the
  module loads, so a payload that AP02's `validate_task` rejects or that the
  checker of its own `kind` does not accept (AP52's `answer_key`) breaks the
  import and can never reach a child. `task_from_catalog` hands out the plain
  AP02 `Task` model, `catalog_id` the stable slug -- **AP40** still holds: a math
  id names the operands, never the result.
- `catalog_for(grade=, school_type=, subject=, topic=, limit=)` is AND-combined,
  deterministic and tolerant of an empty selection; an unknown Fach, tag or
  Schulart, a grade outside `MIN_GRADE..MAX_GRADE` or a limit below 1 is a
  `ValueError` the action reports as :exc:`ServiceValidationError` (AP12).
- Seeding the entry stays an **action**, not a flow: `lerntausch_import_catalog_tasks`
  is **parent-only** (AP31), because it changes the configuration. `flow_catalog.py`
  skips ids that are already configured -- core itself refuses a second subentry
  with the same `unique_id` (AP22) -- adds one ordinary `task` config subentry per
  catalog entry through `hass.config_entries.async_add_subentry` and reloads once.
  A reload that fails rolls the written subentries back, so the entry never ends
  up with tasks the runtime has not seen (**Q3**: the subentries stay the source
  of truth, the coordinator derives `State.tasks` from them).
- The menu states the filters as **static dropdowns**: `select` selectors for
  subject, topic and Schulart -- a `translation_key` per dropdown, its labels only
  in `translations/{en,de}.json`, so the code keeps no user-visible string (**Q9**)
  -- plus bounded `number` selectors for grade and limit. **Q12** holds: no field
  names a task id, so a call cannot smuggle in a task the catalog does not have.
  `tests/ha/test_catalog_import.py` pins that the options of the dropdowns and the
  keys of the catalog are still one and the same list, in both languages.
- **Still open:** the import knows no child, so an imported task is offered to
  every child of the entry. Filtering per child is AP58's job (Whitelist/Blacklist).
- **Tests:** 19 new tests -- `tests/logic/test_catalog.py` pins the catalog
  (import-time validation, the filters and their errors, the round trip through
  `Task`, the AP40 rule) and `tests/ha/test_catalog_import.py` drives the service
  exactly as the actions UI does (the write and the reload, skipping an id that is
  already configured, the ids really written as return value, the rollback, the
  child refusal, the menu/catalog agreement). `tests/ha/test_services_yaml.py` and
  `tests/ha/test_config_flow.py` stayed green.

## AP58 -- Whitelist/Blacklist per Kind (done)

- Four **optional** `Child` fields -- `allowed_task_ids`, `allowed_topics`,
  `blocked_task_ids`, `blocked_topics`, all default `()` -- are the filter of one
  child. **Whitelist first** (a task matches when its **topic** is whitelisted
  **or** its **task id** is), **blacklist removes afterwards**, so a blacklisted
  task is out even when a whitelist just named it. The filter is applied in the
  **selector**, before a task is picked, never in a rule or a checker: the
  allocation of an unfiltered child is unchanged, which a fixed-seed test pins.
- A child whose filters leave **nothing** never gets an empty card: `allocate`
  reports the children whose filters "leave no candidate" and
  `generate_allocation` names the child that has "no task left to offer"
  together with its lists -- the parent can read which list did it.
- A **topic** is a fact of the catalog, so a topic name the catalog does not use
  is refused with the topics it does use (a filter that can never match would
  silently restrict nothing). A **task id** gets no such check: hand-made and
  generated tasks are legitimate and carry **no topic at all**, so they are only
  filterable by task id -- `catalog_topics_of` returns `()` for them and a
  topic whitelist never lets a generated task in.
- **Absent vs empty** is the subtle half: an **empty** list is a real answer
  ("this filter restricts nothing") and is stored, an **absent** key says nothing
  and keeps the stored list, so a document from before AP58 still loads and a
  reconfigured child can switch one filter off. `child_to_subentry` writes back
  only non-empty lists, which keeps the subentry shape of the older releases for
  an unfiltered child.
- The four lists are parsed and validated in one place
  (`logic/task_filters.py`: `parse_filter_list` trims entries, rejects a blank
  one and a duplicate; `task_allowed`, `filters_configured`, `filter_lists`), and
  the same helpers decide in `logic/selector.py`. The 400-line budget forced the
  split: catalog queries in `logic/catalog_query.py`, the German topic labels in
  `logic/catalog_topic_labels.py`, the four **multiple dropdowns** of the child
  form in `flow_filters.py`.
- The form follows **Q12**: whitelist and blacklist of tasks are dropdowns of the
  entry's task subentries **labelled with their question**, whitelist and blacklist
  of topics are dropdowns of the catalog's topics **labelled in German**
  (`catalog_topic_options()`), all four `SelectSelector(multiple=True, DROPDOWN)`.
  The stored lists stay selectable, so re-saving a form keeps a filter that names
  a deleted task. A rejection is a form error with a stable key
  (`invalid_task_filter`, `invalid_topic_filter` in `flow_errors.py` +
  `translations/{de,en}.json`), never a raw Python message.
- **Still open:** the child form shows the entry's tasks, so a parent filtering a
  child that has no task subentry yet has nothing to pick -- AP57's import action
  is the way to get tasks. Whitelist and blacklist are per child, not per grade.
- **Tests:** 20 new tests -- `tests/logic/test_task_filters.py` pins the data and
  the predicate (parse/roundtrip, absent vs empty, duplicates, blank entries,
  unknown topic, whitelist-before-blacklist, a tag reaching only catalog tasks),
  `tests/logic/test_selector.py` five allocation tests (whitelist, blacklist
  after whitelist, topic filter, the precise "nothing left" errors, an unfiltered
  child unchanged), `tests/ha/test_child_flow.py` five (stored, older shape,
  unknown topic as form error, reconfigure keeps and clears a filter) and
  `tests/ha/test_flow_selectors.py` two (four multiple dropdowns with German
  labels, stored filters stay selectable). `tests/logic/test_children.py` grew to
  the new key order (`CHILD_DATA_KEYS == (NAME, HA, BIRTH, SCHOOL, *FILTER_KEYS)`).
- **Cannot be verified locally:** Hassfest and the real frontend's rendering of a
  multiple dropdown (core requires the submitted value to be a **list**, which the
  form schema and `flow_schemas.py` now agree on) are checked only in HA.

## AP59 -- Freigabe-Lebenszyklus (done)

- A correct answer to a rule with `require_approval` no longer unlocks its
  privilege at once: `Workflow.submit_answer` records the result with
  `approval = pending`, `completed_privileges` counts only approved results and
  `child_phase`/`challenge_phase` report the new phases `awaiting_approval` and
  `denied`. `start_challenge` refuses a child whose answer still waits, so the
  same rule cannot be farmed for a second pending privilege.
- `Approval` is one marker with four values -- `auto` (every result written
  before AP59 and every rule without the switch), `pending`, `granted`,
  `denied` -- instead of a boolean, because a boolean cannot tell "not asked"
  from "asked, not answered yet" (`logic/approval.py`). `TaskResult.approved`
  derives `True`/`False` for a decision and `None` while it waits.
- `approve_result`/`deny_result` (`logic/approvals.py`) are the only way out of
  `pending`: grant adds the rule's privileges exactly as a plain answer did
  before AP59, refuse keeps the answer in the history without a privilege and
  nothing is reverted. A decided or wrong answer is a precise `ValueError`;
  `Workflow.approve`/`deny` prune the history window like every transition.
- The rule subentry carries `require_approval` (`RULE_DATA_KEYS` and the
  `require_approval` field of `rule_to_subentry`); an absent key keeps the
  stored rule's switch, a new rule without it never asks. The form
  (`flow_rule_schema.py`, split out of `flow_selectors.py` at the 400-line
  budget) suggests the switch **on** for a new rule and an existing rule's
  value when editing (`flow_schemas.rule_form_values`).
- Two parent-only actions `lerntausch_approve_answer` / `lerntausch_deny_answer`
  (`services_answers.py`, listed in `PARENT_ONLY_SERVICES`) and the WebSocket
  commands `lerntausch/approve_answer` / `lerntausch/deny_answer`
  (`websocket_answers.py`) decide about one `challenge_id` from the parent's
  card. A child's connection and a child's account are refused; the child sees
  the outcome as the new `approval` lifecycle event.
- **Still open:** the `Reward` model and the entity action of Q19 move to AP60
  (they run **after** the approval this AP introduced); `lerntausch.request_reward`
  and the KidsChores events stay AP61.
- **Tests:** 22 new tests -- `tests/logic/test_approvals.py` (markers,
  pending/granted/denied, a pending answer blocking the next challenge, the
  history window, old documents without the new keys, JSON roundtrip),
  `tests/logic/test_rules.py` three (switch roundtrip, fallback to the stored
  rule, non-boolean rejection), `tests/ha/test_flow_selectors.py` one (the
  boolean switch suggested on), `tests/ha/test_service_rights.py` two (a parent
  approves over the service, a child is refused), `tests/ha/test_websocket_api.py`
  two (parent-only decision with the unlocked privilege, the child's `approval`
  event). `tests/ha/test_services_yaml.py` pins the menu shape of both actions
  and `tests/logic/test_workflow.py` the nine phases.
- **Cannot be verified locally:** Hassfest and the real card's rendering of the
  new switch and the decision buttons are checked only in HA.

## AP60 -- Entitaets-Aktionen nach der Freigabe (done)

- A reward is an **entity action** (**Q19** of §13): the new model `Reward`
  (`privilege`, `entity_id`, `action`, optional `value` and `revert_action`) is a
  **config subentry** of its own, and its `unique_id` **is** the privilege --
  the same rule the `rule` subentry follows, so a reward is addressed by the
  name a rule unlocks and nothing is typed twice (**Q12**).
- The **allowlist** has exactly six actions (`turn_on`, `turn_off`, `set_value`,
  `select_option`, `scene_turn_on`, `script_turn_on`). Their values are
  **dot-free** on purpose: an option's value becomes a part of the translation
  path the frontend resolves (`selector.<key>.options.<value>`), and a dot would
  both fail Home Assistant's `hassfest` validator (a translation key may only
  hold `[a-z0-9-_]+`) and make the label unreachable. The **service** the action
  becomes keeps its own name (`scene.turn_on`), which `reward_service` resolves.
  `logic/rewards.py::reward_service` resolves them to the `(domain, service)`
  pair core documents and **refuses** an action the entity's domain cannot
  carry -- a `set_value` on a `switch` is a `ValueError`, never a silently wrong
  call. The value travels under the key the service expects (`value` for
  `set_value`, `option` for `select_option`).
- The **form** (`flow_rewards.py`) offers the privilege as a dropdown of the
  entry's rules, the entity as an **`EntitySelector`** whose domain filter is
  exactly the allowlisted domains (`switch`, `light`, `input_boolean`, `fan`,
  `input_number`, `number`, `input_select`, `select`, `scene`, `script`), the
  action as a dropdown of the six, the value as a text field and the counter
  action as a dropdown of the actions plus "none". A rejection is a form error
  with a stable key (`flow_errors.py` + `translations/{de,en}.json`).
- The dropdowns carry their **labels** through `translation_key`
  (`selector.reward_action` and `selector.reward_revert_action`), so the form
  itself holds no user-visible string (**Q9**) and the German names live only
  in `translations/{de,en}.json`. The option **values** are dot-free on
  purpose: an option's value becomes a part of the path the frontend resolves
  (`selector.<key>.options.<value>`), and a dot would both fail Home
  Assistant's `hassfest` validator (a translation key may only hold
  `[a-z0-9-_]+`) and make the label unreachable. The **service** the action
  becomes keeps its own name (`scene.turn_on`), which `reward_service` resolves.
  `tests/ha/test_translations.py` watches both rules, so the next translation
  cannot fail the same way.
- The action runs **after** the parent's approval (**Q19**): `svc_approve_answer`
  grants the answer first and only then runs the entity action; a `deny` and an
  `expired` challenge run the reward's optional `revert_action` and nothing
  else. The reward of a privilege the child already held runs **once** -- the
  transition is compared before and after, so a second approval cannot fire it
  twice.
- A **missing target** is a repair note (`reward_entity_missing`), never a
  silent error and never a crash; a reward whose privilege no rule unlocks is
  reported as `reward_privilege_unknown`, and an unreadable subentry as
  `reward_subentry_unreadable`. The entry always loads.
- The 400-line budget forced the split: `logic/rewards.py` (the model and the
  allowlist), `logic/reward_subentry.py` (the subentry data and its roundtrip),
  `logic/reward_transitions.py` (which reward a transition concerns),
  `reward_runner.py` (the execution), `coordinator_rewards.py` (reading the
  subentries), `flow_rewards.py` (the form) and `services_challenges.py` (the
  two challenge actions, which left `services.py`).
- **Still open:** the reward runs only on the **service and WebSocket** path of
  the approval -- the parent's **card** has no buttons for it yet (AP62), and
  `lerntausch.request_reward` with the KidsChores events is AP61.
- **Tests:** 22 new tests -- `tests/logic/test_rewards.py` pins the model, the
  allowlist, the service resolution, the payload, the subentry roundtrip and the
  "which reward does this transition concern" question; `tests/ha/test_flow_rewards.py`
  drives the real flow (the dropdowns, the entity selector, the stable error
  keys, the handle); `tests/ha/test_reward_execution.py` drives the real
  coordinator and the real service handlers (the action runs only after the
  approval, only once, the counter-action on a denial, the missing entity as a
  note).
- **Cannot be verified locally:** Hassfest and the real frontend's rendering of
  the entity picker and the action dropdown are checked only in HA.

## AP61 -- Externer Ausloeser und Vertrag (done)

- The new **action** is `lerntausch.request_reward` (`SERVICE_REQUEST_REWARD`):
  it names the **child** (the child's own status entity, or the plain
  `child_id` an automation passes), the **privilege** and -- as the only free
  text of the contract -- the **reason**. The action is **parent-only**
  (`services_rights.PARENT_ONLY_SERVICES`); a **system** context (an
  automation, no `user_id`) is let through, like every other action.
- The **source** of a request is a *fixed selection* -- `service` for the
  public action, `choreops` for the internal path the ChoreOps bridge of AP76
  uses (`logic/reward_requests.REWARD_SOURCES`). It is no field of the call:
  a caller cannot name a third source (**Q12**). The internal entry point is
  `services_reward.async_request_reward`, which both callers share.
- The **task** is no field either: it follows from the privilege, and the
  choice is **deterministic** -- the rule's own order, skipping the tasks the
  child already solved, the ones their own filters forbid (**AP58**/**Q17**)
  and the ones whose class does not fit them (`logic/reward_requests.request_task`,
  with the selector's own `grade_matches`). The workflow got one optional
  parameter (`Workflow.start_challenge(task=...)`), so the challenge is still
  built by the ordinary path -- same checks, same budgets, same window -- and
  there is no special path for a reward and no randomness.
- The **request** lives on the coordinator (`RewardRequests`, keyed by the
  challenge id). The **decision** -- `svc_approve_answer`/`svc_deny_answer`,
  the service path and the WebSocket path share them -- takes it, so the reason
  of one request reaches exactly one event and never the decision about another
  challenge. A decision that **failed** takes nothing: the request and its
  reason stay open, so the parent can decide again once the child has answered
  -- the contract names the source and the reason, and a call that never came
  to a decision may not throw them away.
- The two **events** are `lerntausch_reward_granted` and
  `lerntausch_reward_denied` (`const.EVENT_REWARD_*`). They fire **only** for a
  decision that really concerns a reward: the challenge has to carry a request
  **and** the requested privilege has to have been really unlocked (grant) or
  really refused (denial) -- `logic/reward_transitions.unlocked_privileges` /
  `denied_privileges` decide that. The payload names **handles only**:
  `challenge_id`, `child_id`, `privilege`, `source` and -- when the parent gave
  one -- `reason`. No answer and no task payload travel with it (the same rule
  as `ws_payload_filter.ANSWER_FIELDS`).
- The child gets **exactly one** note about the offer: the request creates the
  challenge and pushes through the ordinary notification seam, which builds
  the notes from the state -- the request raises no note of its own, which would
  be a second one.
- The 400-line budget forced the split: `logic/reward_requests.py` (the pure
  logic), `services_reward.py` (the action and the internal path),
  `reward_events.py` (the event), and the reward execution moved from
  `coordinator.py` to `coordinator_rewards.run_rewards`.
- **Still open:** the events answer a *decision* -- a rule that asks for no
  confirmation (`require_approval: false`) unlocks its privilege with the
  answer itself, and that path fires no event (the request stays open until
  the entry reloads). The **privilege** is a text field, because a static
  `services.yaml` cannot know the rules of an entry (Home Assistant's select
  selector needs its options in the file); the value is checked against the
  entry's own rules when the call runs, the way `link_child` checks the typed
  account against the real user list. The **ChoreOps bridge** itself is AP76.
  *Observed while AP61 was written (not part of it):* the allocation of AP05 can
  hand the same generated task to two children of the same class, and the
  second one then gets no task -- a rare flake in `tests/ha/test_sibling_leak.py`,
  in the untouched selector path.
- **Tests:** 29 new tests -- `tests/logic/test_reward_requests.py` (the
  privilege-to-rule lookup, the deterministic task choice, the solved/refused/
  filtered/other-class cases, the registry and the event payload),
  `tests/ha/test_request_reward.py` (the parent's right and the child's refusal,
  the automation, the deterministic offer, the three refusals, the single note,
  the granted and the denied event, the handles-only payload, the removed
  request, the WebSocket decision, the bridge's source). The bus of the test
  shim now has core's shape (`async_fire` is a `@callback` that runs the
  listeners right away), so the event is fired the way core fires it.
- **Cannot be verified locally:** Hassfest (the service name of the menu, the
  `text` selector of the privilege, the new icon and the translations), the
  real Home Assistant event bus and the actions UI are checked only in HA.

## AP75 -- ChoreOps-Zuordnung (done)

- Der neue **Config-Subentry** `choreops_link` ist die **Zuordnung** zwischen
  den zwei Welten (**Q20**): ein **LernTausch-Kind** <-> ein **ChoreOps-Nutzer**,
  ein **LernTausch-Privileg** <-> eine **ChoreOps-Belohnung** und (optional) ein
  **Elternteil** <-> ein **ChoreOps-Approver**. Sein `unique_id` **ist** das
  Kind: ein Kind hat hoechstens **eine** Zuordnung, und die Zuordnung ist
  adressierbar, ohne je eine ID zu tippen (**Q12**).
- **Gespeichert werden die Namen**, keine IDs -- die ChoreOps-Services
  (`approve_reward`, `disapprove_reward`, `apply_bonus`) nehmen `approver_name`,
  `user_name` und `reward_name` **woertlich**. Der Subentry traegt
  `choreops_entry_id`, `privilege`, `user_name`, `reward_name`, `approver_name`
  (optional) und `cost_override` (optional; `0` = geschenkte Belohnung, `None`
  = "nicht gesetzt" -- zwei verschiedene Sachen). Das **Privileg** ist die
  LernTausch-Seite des Paares (Privileg <-> Belohnung): ohne sie waere die
  Zuordnung bedeutungslos, weil die Bruecke von AP76 nicht wuesste, welche
  Aufgabe zu der Belohnung gehoert.
- **Alle Felder sind Dropdowns**, gespeist aus den **Entitaeten des gewaehlten
  ChoreOps-Eintrags** (`entity_registry.async_get(hass).async_entries_for_config_entry`).
  `custom_value` ist **aus**: kein Freitext (**Q12**). Das Privileg ist ein
  Dropdown der Regeln des Eintrags, das Kind ein Dropdown der Kinder. Bei
  **mehreren** ChoreOps-Instanzen ist der **Eintrag selbst** ein Dropdown, und
  die Nutzer-/Belohnungs-/Approver-Listen **folgen der Wahl** (das Formular
  erscheint erneut mit den Listen der gewaehlten Instanz).
- **Ein Name, den die gewaehlte Instanz nicht kennt, wird abgelehnt** -- mit
  einem **stabilen Formfehler-Key** (`unknown_choreops_user`,
  `unknown_choreops_reward`, `unknown_choreops_approver`,
  `unknown_choreops_entry`), nicht stillschweigend gespeichert. Die Labels der
  Dropdowns sind die ChoreOps-Namen selbst -- der Nutzer sieht in ChoreOps
  genau diese Namen („Anna" neben „30 Min Bildschirmzeit"); die Dropdowns
  tragen **kein** `translation_key`, weil ein Options-Wert dann Teil eines
  Translation-Pfads waere und ein Name mit einem Punkt darin den Pfad
  zerbrechen wuerde.
- **Die Namen kommen aus dem Paar-Sensor, nicht aus dem Entity-Namen des
  Sensors**: ChoreOps hat **keine** eigene Entitaet fuer eine Belohnung --
  der Reward-Status-Sensor des Paares traegt sie. Sein **Zustandsattribut**
  `reward_name` (und `user_name`) ist die Quelle; der Name des Sensors selbst
  ist nur der uebersetzte Text („Reward status - {reward_name}", resolves to
  „Reward status - Bildschirmzeit"), und **nur der Teil hinter dem
  Trennzeichen** ist der Reward-Name -- der ganze Text waere ein Name, den
  `choreops.approve_reward` nicht annimmt. Der Nutzername kommt aus dem
  Attribut `user_name` bzw. aus dem **Geraetenamen** des Sensors (ChoreOps
  gruppiert die Entitaeten eines Nutzers in einem Geraet, das nach ihm
  benannt ist). Bleibt alles leer, wird der Name **nicht angeboten** (Q12).
- **Ohne ChoreOps ist der Menuepunkt ausgeblendet**:
  `async_get_supported_subentry_types` liefert `choreops_link` nur, wenn
  `hass.config_entries.async_entries("choreops")` einen Eintrag findet -- core's
  eigene API, kein Import von ChoreOps, kein Lesen seines Speichers
  (**§13.4**'s letzte Leitplanke).
- Die Zuordnung ist **Config**, kein Teil des gespeicherten `State` (**Q3**)
  und gewaehrt **keine** Rechte (**§13.4**'s erste Leitplanke): der Coordinator
  haelt sie in `coordinator.choreops_links` und meldet nur, was nicht passt
  (`choreops_child_unknown`, `choreops_privilege_unknown`,
  `choreops_link_unreadable`).
- Die 400-Zeilen-Grenze erzwang die Spaltung: `logic/choreops_link.py` (Modell,
  Daten, Roundtrip, das Lesen der ChoreOps-`unique_id`s),
  `choreops_entities.py` (der Gang durch die Entity-Registry),
  `flow_choreops_schema.py` (das Formular) und `flow_choreops.py` (der Flow).
  `coordinator.py` (399 Zeilen) gab `_apply_parents` an `coordinator_config.py`
  ab, damit die Zuordnung Platz hat.
- **Tests:** 35 neue Tests -- `tests/logic/test_choreops_mapping.py` (die Daten,
  der Roundtrip, ein Kind/eine Zuordnung, das Lesen der Entitaets-Ids) und
  `tests/ha/test_choreops_link.py` (der Menuepunkt nur mit ChoreOps, die
  Dropdowns ohne Freitext, der Instanz-Dropdown und die Listen, die der Wahl
  folgen, die stabilen Fehler-Keys, der Roundtrip, die eine Zuordnung pro Kind,
  "kein State, keine Rechte", die dot-freien Options-Werte, das Neu-
  konfigurieren) -- und der **Paar-Sensor-Pfad**, der den echten Namen liefert
  (Attribut `reward_name`/`user_name`, sonst der Teil hinter dem Trennzeichen
  des uebersetzten Sensornamens; der Geraetename fuer den Nutzer).
- **Die Karte braucht die Zuordnung noch nicht**: sie zeigt den Stand des
  Kindes, nicht den von ChoreOps. Die Elternansicht, die den ChoreOps-Stand
  zeigt (offene Belohnungen, wartende Aufgaben), ist **AP62** -- und die
  Bruecke, die die Zuordnung benutzt, ist **AP76**.
- **Cannot be verified locally:** die **genauen** `unique_id`-Formen der
  ChoreOps-Entitaeten (1.6.0) sind in diesem Workspace nicht pruefbar -- es
  gibt kein Home Assistant mit ChoreOps. Die Heuristik ist dokumentiert
  (`choreops_entities.py`) und **tolerant**: eine Entitaet unbekannter Form wird
  uebersprungen, nie geraten. Ebenso ungeprueft: Hassfest (der neue
  Subentry-Block in den Uebersetzungen) und das echte Rendering der Dropdowns.

## AP76 -- ChoreOps-Bruecke (done)

- Die **Bruecke** macht aus der Zuordnung von AP75 eine lebende Verbindung
  (**Q20**): sie beobachtet die **Belohnungs-Status-Sensoren** der
  zugeordneten Paare und meldet die Elternentscheidung an ChoreOps zurueck.
  Sie spricht **nur die oeffentliche Oberflaeche** von ChoreOps -- Services,
  Entitaeten, Zustaende; kein Import aus `custom_components/choreops`, kein
  Lesen seines Speichers (**§13.4**'s letzte Leitplanke).
- **Beobachten:** der Coordinator haelt die Bruecke
  (`coordinator.choreops_bridge`), sie wird beim Setup des Eintrags
  aufgebaut und mit `entry.async_on_unload(...)` wieder abgemeldet -- ein
  entladener Eintrag haelt weder Listener noch Coordinator. Der Sensor des
  Paares wird ueber die **Entity-Registry derselben ChoreOps-Instanz**
  aufgeloest: die Zuordnung kennt die **Namen** (die Services nehmen Namen,
  keine Ids), also wird der Sensor an seinen **Attributen** `user_name` und
  `reward_name` erkannt (sonst der Geraetename und der Teil hinter dem
  Trennzeichen des uebersetzten Sensornamens -- die Faelle aus AP75).
- **Ausloesen:** ein Wechsel des Sensors auf **`requested`** stellt ueber den
  **AP61-Pfad** (`services_reward.async_request_reward`, Quelle `choreops`)
  die Aufgabe: das Kind bekommt die Aufgabe des Privilegs der Zuordnung, der
  Grund ist der Name der ChoreOps-Belohnung. **Idempotent**: eine offene
  Challenge pro Kind und Belohnung -- ein zweites `requested` erzeugt keine
  zweite Aufgabe (und ist kein Fehler, sondern ein Warten). Die anderen
  Zustaende (`locked`/`available`/`approved`) loesen nichts aus.
- **Zurueckmelden:** nach `approve` ruft die Bruecke
  `choreops.approve_reward`, nach `deny` und nach **`expired`**
  `choreops.disapprove_reward`. Die Aufrufe tragen die **Namen** der
  Zuordnung (`approver_name`, `user_name`, `reward_name`), die
  `config_entry_id` der ChoreOps-Instanz und den **Kontext des freigebenden
  Elternteils** (`Context(user_id=...)`), damit ChoreOps' eigene
  Rechtepruefung (`is_user_authorized_for_action`) einen echten Menschen
  sieht. `cost_override` geht nur mit, wenn die Zuordnung einen setzt (`0` =
  geschenkt). Das Konto des freigebenden Elternteils kommt aus dem
  Rechte-Gate (`services_rights.CALLER_USER_ID_KEY`) bzw. aus der
  WebSocket-Verbindung.
- **Die Reihenfolge: ChoreOps zuerst, die Entitaets-Aktion dahinter.** Der
  ChoreOps-Aufruf ist die *Meldung des Elternworts nach aussen* (dort werden
  die Punkte abgebucht), die Entitaets-Aktion von AP60 ist LernTauschs
  *eigener Nachschlag* (das Licht geht an). Deshalb meldet die Bruecke zuerst
  und die Entitaets-Aktion laeuft hinterher -- und ein ChoreOps, das den
  Aufruf ablehnt, **nimmt die LernTausch-Freigabe nicht zurueck**: die
  Entitaets-Aktion laeuft trotzdem, der Fehler wird ein Reparatur-Hinweis.
- **Kein Raten, kein stiller Fehler:** ein fehlgeschlagener Aufruf (Name
  umbenannt, Belohnung geloescht, ChoreOps entladen) ist der Hinweis
  `choreops_link_broken` auf dem Coordinator -- kein Absturz und kein
  verschwiegener Fehler. Findet die Bruecke **keinen** Approver, ruft sie
  ChoreOps **nicht** an und meldet ebenso `choreops_link_broken`: ein
  Approver-Name wird nie geraten (die ChoreOps-Instanz erzeugt fuer
  Approver ohnehin keine eigene Entitaet -- offene Punkt aus AP75).
- **Optional "Lernen bringt Punkte":** die Zuordnung traegt ein neues Feld
  `bonus_name` (Dropdown der ChoreOps-Boni, gelesen aus dem
  Dashboard-Helper-Sensor der Instanz). Eine **richtige, freigegebene**
  Aufgabe **ohne** Belohnungsbezug ruft dann `choreops.apply_bonus` mit dem
  gewaehlten Bonus. Ohne Bonus in der Zuordnung passiert nichts; eine Aufgabe
  **mit** Belohnungsbezug bekommt keinen Bonus (die ChoreOps-Belohnung ist
  schon die Belohnung).
- **Die 400-Zeilen-Grenze erzwang die Spaltung:** `choreops_bridge.py` (das
  Beobachten, das Anfordern, die Entscheidung), `choreops_report.py` (die drei
  ChoreOps-Services und die Namensbindung), `choreops_pairs.py` (die
  Paar-Sensoren und die Bonus-Namen) und `logic/choreops_ids.py` (die
  `unique_id`-Formen, aus `logic/choreops_link.py` heraus -- dort standen sie
  schon als eigene Logik). Der Coordinator blieb mit 399 Zeilen klein: die
  Bruecke haengt an ihm, die Arbeit liegt in den Modulen.
- **Tests:** 17 neue Tests -- `tests/ha/test_choreops_bridge.py`: der
  Trigger (`requested` stellt genau eine Aufgabe mit dem richtigen Kind und
  Privileg), die Quelle `choreops`, die Idempotenz (keine zweite Aufgabe und
  kein Fehler), die anderen Zustaende (nichts), `approve` mit den richtigen
  **Namen**, `config_entry_id` und dem **Kontext des Elternteils**,
  `cost_override` nur bei gesetztem Wert, `deny` und **`expired`**
  (`disapprove_reward`), der fehlgeschlagene Aufruf (Hinweis, kein Absturz,
  die Freigabe bleibt), der fehlende Approver (kein Aufruf, kein geratener
  Name), der Bonus (nur mit Bonus, nie bei einer Belohnungsaufgabe), die
  Zuordnung ohne Paar-Sensor (Hinweis) und das **Abmelden** des Listeners
  beim Entladen des Eintrags (ueber den echten `entry.async_on_unload`-Pfad).
  Der Test-Shim kennt jetzt `hass.async_track_state_change_event`,
  `hass.async_create_task` und `entry.async_on_unload` (core-APIs).
- **Offen (bewusst):** die Bruecke loest die **Paar-Sensoren beim Setup** des
  Eintrags auf. Legt ChoreOps seine Entitaeten spaeter an (die Reihenfolge
  der Setups ist nicht garantiert), meldet die Bruecke
  `choreops_link_broken` -- ein Neuladen des LernTausch-Eintrags loest sie.
  Der **Approver je Elternteil** (`parent_approvers` in den Daten der
  Zuordnung) ist gelesen, aber das Formular bietet ihn noch nicht an: die
  ChoreOps-Instanz liefert keine Approver-Namen, die Liste waere also leer.
  Die **Karte** weiss nichts von ChoreOps (das ist **AP62**), und der
  **KidsChores-Ablösung** ist **AP77**.
- **Cannot be verified locally:** Hassfest, die echten ChoreOps-Sensoren und
  -Services (1.6.0), die Rechtepruefung von ChoreOps
  (`is_user_authorized_for_action`) und das echte Timing eines
  `state_changed`-Ereignisses sind hier nicht pruefbar -- es gibt kein Home
  Assistant mit ChoreOps in diesem Workspace.

## AP78 -- The task pool: one question per child (done)

The allocation of AP05 could hand the **same** generated question to two
children of the same class. `generate_allocation()` drew one batch of
questions *per child*, and `generate_math_batch` guarantees distinct questions
only *within* one batch -- so two batches of the same class could contain the
very same sum. The selector's "used" set then skipped the duplicate, and the
second child of the class received **no task at all**: not a wrong answer but
an empty hand, which the workflow reported as "child produced no new
challenge". It surfaced as a rare flake in `tests/ha/test_sibling_leak.py`.

- **One batch per class, one question per child.** `logic/selector_pool.py`
  (new) draws the distinct questions of a class **once** and hands them out one
  by one (`class_batch`, `questions_for`), so two children of one class never
  receive the same sum. `build_pool` assembles the two halves: the tasks the
  entry configures, and the questions of the children no configured task
  reaches.
- **The class of a task is read in one place.** `task_grade` lives in
  `logic/selector_pool.py`; `logic/selector.py` re-exports it and
  `logic/progress.py` asks the selector, so the selector, the progress account
  and the reward request cannot disagree about the class of a task.
- **Three rules for the class, previously implicit.** A **configured** task
  (the entry names its class in the payload) keeps the tolerance of **one
  class** (AP38), so the streak of a child never locks it out of the tasks
  the entry configures -- and with them out of the privileges those rules
  unlock. A **generated** task (its class is encoded in its id,
  `math:g<N>:...`) belongs to **exactly** the class it was generated for. A
  task **without** any class marker is **grade-neutral** and stays offered to
  every child (AP33).
- **The capacity of a class is honest.** `generators.math_capacity(grade)`
  says how many distinct questions a grade can produce at all (81 in class 1
  up to 1929 in class 12). The batch is capped at it, so the generator's raw
  "offers only N distinct questions" error no longer reaches the user; the
  children who get nothing are named instead.
- **Tests:** 12 new tests in `tests/logic/test_selector_pool.py` pin the
  repaired chain: two children of one class get two different questions (300
  seeds), a whole class shares the batch without a duplicate, a generated task
  reaches only the child of its class, a configured task stays within reach of
  the streak, a grade-neutral task reaches every child, a configured task is
  reusable for several children, the filters still strike before the
  randomness picks one, a child without a task is named in the error, a class
  that runs out of questions says so, the batch is capped at the capacity, a
  fixed seed replays the same allocation, and the class of a task is read in
  one place. The fixtures of `tests/logic/test_progress.py` and
  `tests/logic/test_expiry_budgets.py` changed -- their math task now names
  its class in the payload, because a generated task belongs to exactly its
  class -- the assertions are unchanged.
- **Cannot be verified locally:** Home Assistant itself, hassfest and the real
  frontend rendering cannot be checked in this workspace. The fix sits in the
  pure logic layer, so what stays unverified is the flake's appearance in a
  real Home Assistant instance and the card's rendering of the question.

## AP79 -- A reward of ChoreOps fulfils a privilege (done)

A privilege could only be fulfilled by an **entity action** (AP60): LernTausch
switches something of this Home Assistant on. A family that already runs
**ChoreOps** has its own rewards there -- "Bildschirmzeit" for an hour of
screen time, points for a chore -- and until now LernTausch could not hand one
out: the privilege was unlocked in LernTausch and the reward had to be granted
in ChoreOps by hand.

- **A second kind of reward, as its own config subentry.** The new
  `choreops_reward` subentry (`logic/choreops_reward.py`) binds **one**
  privilege to **one** reward of **one** ChoreOps instance: the
  `unique_id` **is** the privilege (as with a rule), the form offers the
  privilege, the ChoreOps instance and the reward as **dropdowns** of what
  really exists (**Q12**), and an optional `cost_override` changes what the
  reward costs -- `0` is a real value (a gifted reward) and is not "not set".
  The existing `reward` subentry stays untouched and backward compatible.
- **Redeem, then approve.** When the privilege is unlocked, LernTausch calls
  `choreops.redeem_reward` and then `choreops.approve_reward`
  (`choreops_reward_runner.py`), with the **names** ChoreOps knows: the user
  and the approver come from the child's `choreops_link` mapping (AP75), the
  reward name from the subentry, the instance as `config_entry_id`, and the
  cost override when one is set. Only ChoreOps' **public surface** is used --
  no import of `custom_components/choreops`, no reading of its storage.
- **A failure is a note, the approval stays.** A child without a mapping
  (`choreops_reward_no_link`), a mapping of another ChoreOps instance
  (`choreops_reward_entry_mismatch`) and a ChoreOps that refuses the call
  (`choreops_link_broken`) are **repair notes**: the LernTausch approval
  stands, the privilege stays unlocked, and the note says what did not run.
- **No double redemption.** A challenge that came **from** ChoreOps has
  already had its reward approved by the bridge (AP76), so the answer path
  passes the pair (`skip_choreops`) and the reward is not redeemed twice.
- **Files:** `logic/choreops_reward.py` (new), `choreops_reward_runner.py`
  (new), `flow_choreops_reward.py` (new), `flow_choreops_reward_schema.py`
  (new), `coordinator_rewards.py`, `coordinator_config.py`, `coordinator.py`,
  `services_answers.py`, `config_flow.py`, `flow_errors.py`, `logic/__init__.py`,
  `translations/*`, `tests/logic/test_choreops_reward.py` (new),
  `tests/ha/test_flow_choreops_reward.py` (new),
  `tests/ha/test_choreops_reward_execution.py` (new).
- **Cannot be verified locally:** the real ChoreOps services and their rights
  check (`is_user_authorized_for_action`) are not reachable in this workspace;
  what stays unverified is ChoreOps' own reaction to the two calls.

## AP80 -- The config panel: the configuration and a read that cannot get stuck (done)

The page under **Settings > Devices & services** (`/lerntausch`) showed
nothing useful: it read the **runtime** document of `lerntausch/get_state`, so
it knew the children, the tasks and the rules -- and nothing about the
rewards, the ChoreOps mappings or the parents. And it could get **stuck**: a
read that starts before the frontend's websocket connection is up is never
answered, the panel kept its "Lade …" for ever, and the button that would
have read it again was **disabled** while the read was pending.

- **The panel reads the configuration, not the runtime.** The new command
  `lerntausch/get_config` (`ws_config.py`) answers with the document of
  `ws_config_view.py`: the children, the tasks, the rules, the entity rewards
  (AP60), the ChoreOps mappings (AP75), the ChoreOps rewards (AP79) and the
  parents (AP55) -- plus the approvers and the repair notes. It is
  **parent-only**, like every other parent command: a viewer without the
  parent's rights is refused, and the panel says so **in words** instead of
  showing an empty page. The document is a **whitelist**: the payload of a
  task travels without the key that names the right answer.
- **The page shows eight sections.** Kinder, Aufgaben, Regeln, Prämien,
  ChoreOps-Zuordnungen, ChoreOps-Prämien, Elternteile and the accounts that
  may approve -- plus the notes of the entry. An entry that configures
  nothing says so in one sentence instead of showing eight empty tables.
- **A read that cannot get stuck.** The panel waits for the connection
  (`hass.connected`), gives every read a deadline (10 s) and lets a new read
  supersede a pending one. The reload button is **always** usable. A read
  that is never answered ends in the translated timeout, not in a page that
  waits for ever.
- **Files:** `ws_config.py` (new), `ws_config_view.py` (new),
  `websocket_api.py`, `frontend/src/panel.ts`, `frontend/src/panel-model.ts`,
  `frontend/src/panel-strings.ts` (new), `frontend/src/panel-view.ts`,
  `frontend/src/panel-i18n.ts`, `frontend/src/panel-*.test.ts`,
  `custom_components/lerntausch/frontend/lerntausch-cards.js` (build output),
  `translations/*`, `tests/ha/test_ws_config.py` (new).
- **Cannot be verified locally:** the real browser rendering of the panel and
  core's websocket behaviour with a read that starts before the connection is
  up cannot be reproduced here; the frontend tests pin the behaviour of the
  element itself (wait, deadline, repeat, refusal).

## AP77 -- The KidsChores retirement and the version floor (done)

LernTausch speaks **one** domain: `choreops`. Two things can be wrong around
that, and both of them are **notes** on the coordinator (`repair_issues`) --
never errors and never a reason to keep the entry from loading: a config entry
of the legacy domain `kidschores` that is still set up
(`kidschores_detected`), and an installed ChoreOps below the version floor
1.6.0 (`choreops_version_unsupported`).

- **The version comes from the manifest of the *installed* integration**, read
  through core's loader (`homeassistant.loader.async_get_integration` ->
  `Integration.version`) -- the release the Home Assistant UI shows next to the
  integration. It is **not** read from `ConfigEntry.version`: in core that is
  an `int` and it is the **schema version of the entry**, not the release of
  the integration that created it, so a guard that read it would never fire
  in a real Home Assistant. The comparison is **by numbers** (`1.10.0` is
  newer than `1.6.0`; as text it would be the other way round), and a release
  that cannot be read is **reported**, never guessed.
- **The services cannot serve as the version signal.** Release **1.5.2**
  already offers `approve_reward`, `disapprove_reward` and `apply_bonus` **and**
  the same `_reward_status` sensor (verified against the real ChoreOps sources
  on 2026-12-10), so the public surface cannot tell 1.5.2 from 1.6.0. The
  floor of 1.6.0 is therefore a **policy** -- "the release the bridge was
  written and tested against" -- and the note says exactly that.
- **Both notes are notes.** The entry keeps loading and the mapping stays as
  it is. LernTausch neither calls KidsChores nor reads nor unloads it; the way
  out is ChoreOps' own migration, which imports the legacy storage keys when
  it is set up.
- **No ChoreOps, no note.** A Home Assistant without ChoreOps and without
  KidsChores gets nothing at all, and a ChoreOps that is installed but **not
  set up** is not judged either -- there is no link that could need a version.
- **Where the work lives:** the new `choreops_support.py` holds the two guards
  and the reading of the `choreops_link` subentries, so `coordinator.py` stays
  under its 400-line budget; the coordinator calls it in `_apply_choreops` and
  the notes land in `repair_issues` -- the path the other repair issues take,
  so they reach the parent's WebSocket document.
- **The docs half came with it:** `docs/choreops_api.md` carries the section
  "Live-Anbindung" (§9.6 the version floor, §9.7 the KidsChores retirement),
  and `docs/elternanleitung.md` and `README.md` explain the setup in three
  steps.
- **Tests:** 12 tests in `tests/ha/test_choreops_support.py` pin the guards:
  the KidsChores note appears and the entry keeps loading; a release below the
  floor is reported (1.5.3/1.0.0/0.9.0) and one at or above it is not
  (1.6.0/1.7.2/2.0.0); the regression **1.5.2** -- the release that offers the
  very services and the very sensor, and therefore cannot be told apart by the
  public surface -- is reported as well; the comparison is by numbers (1.10.0
  is newer than 1.6.0); a release that is unreadable, missing or gone is
  reported instead of crashing; a Home Assistant without ChoreOps and without
  KidsChores gets no note; a ChoreOps that is not set up is not judged; and
  the notes reach the parent's document. The shim grew core's `loader`
  (`LoaderError` and `IntegrationNotFound` -- suffixed with `Error`, as ruff
  asks -- plus `Integration.version`) and the map
  `hass.installed_integrations()`, in which a test states the release that is
  installed.
- **Cannot be verified locally:** Home Assistant itself, hassfest and the real
  frontend rendering cannot be checked in this workspace, and there is **no**
  Home Assistant with ChoreOps here -- so the release of a really installed
  ChoreOps, the manifest it ships and the real ChoreOps services and sensors
  are not readable here. The claim about 1.5.2 was verified against the real
  ChoreOps sources on 2026-12-10, outside this workspace.

## AP62 -- The parent's surface for the waiting answers (done)

AP59 gave a correct answer a lifecycle (`answered -> awaiting_approval ->
granted|denied`) and the two commands that decide about it. What was missing
was the **view** of the parents on those answers: the WebSocket document
carried the whole state, and a frontend had to dig through it to find the
answers that wait for a confirmation.

- **The parent's document gained the key `pending_approvals`** -- one record
  per waiting answer: `challenge_id` (the id the decision commands take),
  `child_id`, `child_name`, `kind`, `question`, `options` (only for a
  multiple-choice task, and **without** the key that names the right one),
  `given_answer`, `attempts` and `resolved_at`, oldest first. The records are
  built by construction -- a fresh mapping from a fixed set of fields -- so
  nothing else can travel with them.
- **The rights boundary is explicit:** the **child** document never carries
  the key. A child sees neither a sibling's waiting answer nor its own; its
  own fact is the lifecycle phase `awaiting_approval`. The new
  `ws_parent_view.py` holds the view, and `ws_payload_filter.py` adds the key
  on the parent branch only.
- **The card lists them, grouped per child** -- the question, the answer the
  child gave, the attempts and the moment -- and offers per answer an
  **approve** and a **deny** button. The buttons call the commands that exist
  already (`lerntausch/approve_answer` / `lerntausch/deny_answer`); the card
  adds no state transition of its own.
- **The frontend opt-in is off by default.** The new boolean `show_approvals`
  in the visual editor is **off**, so a child's card stays exactly as it was
  until a parent switches it on. Without the list the card renders nothing,
  so a child document and a card without the switch stay empty.
- **Accessibility:** the buttons are ordinary `<button>`s and inherit the
  shared 44-px rule of the card (WCAG 2.5.8); the outcome of a decision is
  announced in an element with `role="status"` and `aria-live="polite"`;
  while the decision runs the buttons are disabled; afterwards the card reads
  the state again, so the decided answer leaves the list.
- **The line budget forced the split** (500 lines per TS file):
  `card-approvals.ts` (the logic), `card-approvals-view.ts` (the markup),
  `card-binding.ts`, `card-pin.ts`, `card-school.ts` and `card-test-dom.ts`
  carry one concern each; `lerntausch-cards.ts` shrank from 505 to 487 lines.
- **Tests:** 9 tests in `tests/ha/test_parent_view.py` pin the backend: the
  parent sees the waiting answer, the record carries nothing but its fields, a
  multiple-choice record carries the options without the right one, a task of
  another kind has no options, only a waiting answer is listed, the records
  are ordered oldest first, the child document carries no `pending_approvals`
  at all (the string does not appear anywhere in it), the listed challenge id
  is the one the approve command accepts, and a parent without a waiting
  answer gets an empty list. 34 new vitest tests (115 in 9 files) pin the
  card: `card-approvals.test.ts` (the grouping per child, the wording of a
  multiple-choice option, the wording of a typed answer), the new
  `card-approvals-element.test.ts` (the two commands with the right challenge
  id, the re-read after the decision, the error display),
  `card-config.test.ts` (the switch in the visual editor, off by default) and
  `card-translations.test.ts` (the six new strings in both languages).
- **Cannot be verified locally:** Hassfest and the real card in a real Home
  Assistant cannot be checked here -- the frontend is tested with vitest
  against a stub DOM, not in a browser, so the rendering of the section, the
  44-px buttons and the announcement are unverified.

## AP22 -- The import and the export of the entry's configuration (done)

The configuration of an entry lives in **config subentries** (**Q3**: the
subentry is the source of truth), so it is portable -- but so far only by hand
and subentry for subentry. AP22 gives the entry a way out and a way in: two
**parent-only** actions, `lerntausch_export_config` and
`lerntausch_import_config`.

- **The document carries the configuration and nothing else.** The children
  (id, name, account, birth year, school type and the four filter lists of
  **AP58**), the tasks (id, kind, payload) and the rules (id, privilege, the
  task ids, the three budgets and `require_approval` of **AP59**) -- as the
  canonical **JSON** (`format: lerntausch.config`, `version: 1`) and as the
  flat **CSV** (one table, a `record` column that says child, task or rule).
  Both forms travel through the same import.
- **What the document does *not* carry:** the runtime data -- the open
  challenges, the recorded results, the unlocked privileges, the streaks and
  the lockouts. That is the child's progress, and a fresh entry must not
  inherit another family's progress. The **class** is not in it either: it is
  derived from the birth year, so exporting it would freeze a value that has
  to follow the calendar. The **parent**, **reward** and **ChoreOps**
  subentries and the **notify target** stay out as well -- they name
  accounts, entities and services of *this* installation.
- **The import goes through core's public subentry API**
  (`async_add_subentry` / `async_update_subentry`) and **merges**: a subentry
  the document names is updated, one it does not name stays as it is -- an
  import never deletes a configuration the document says nothing about. A
  rule that names an unknown task id is refused with a precise error, and so
  is a document that would let two children share an account or two rules
  unlock the same privilege: the merged configuration has to stay loadable.
- **The write and the reload are one step.** A failing reload takes the
  written subentries back off -- the added ones are removed, the changed ones
  get their old data back -- and reports the failure. An entry whose
  configuration and whose runtime disagree is worse than a refused import.
- **The export comes back as the response of the service call**, not as an
  event: an event is read by every account of the installation, and the whole
  configuration of a family must not reach a child's browser that way.
- **Tests:** 16 tests in `tests/logic/test_config_document.py` pin the
  document: it names its format and its version, it carries the three
  collections, it carries no runtime half, the class is derived, it round
  trips through the import, the JSON and the CSV form both round trip, a rule
  naming an unknown task is refused, a rule may name a task the entry already
  has, a malformed document is refused as a whole (a child without a name, a
  task with a broken payload), two children may not share an account, two
  rules may not unlock the same privilege, the import merges with what the
  entry has, and a rule without a known task is left out. 14 tests in
  `tests/ha/test_config_transfer.py` pin the HA layer: a parent may export,
  the export carries no runtime, the flat CSV is the same content, a child may
  neither export nor import, an automation may do both, the import creates
  real subentries, the coordinator sees them after the reload, a subentry that
  is already there is updated, an unknown task id and a malformed document
  are refused, a failing reload rolls the import back, the export and the
  import round trip, the CSV travels through the same import, and the notify
  target of a child is not exported. `tests/ha/test_services_yaml.py` pins the
  menu shape of both actions.
- **Cannot be verified locally:** Home Assistant itself and hassfest (the menu
  of the two actions, the new translations) cannot be checked in this
  workspace. The document is the **return value** of the service handler, and
  core hands a response to a caller only for a service registered with
  `supports_response` (`docs/config_ui.md` §2.3) -- the export is registered
  with `SupportsResponse.ONLY` (read-only: the document *is* the result, so the
  caller has to ask for it) and the import with `SupportsResponse.OPTIONAL`
  (it writes and answers with a summary besides). Whether real core delivers
  the document over REST and over the WebSocket still has to be checked on an
  instance before the release.

## AP63 -- The documentation and the release of v0.6.0 (done)

The release of **v0.6.0** is the documentation half of this round: the docs
that describe what the parents can now do, the **release notes** as a file,
and the **version bump in all eight markers**. The code of the round is
AP21, AP22, AP62, AP77 and AP78; this section is the paperwork around it.

- **The version moved to 0.6.0 in all eight places**
  (`scripts/check_version.py` is the definition of what a bump touches):
  `manifest.json`, `const.FRONTEND_VERSION`, `pyproject.toml`,
  `frontend/package.json`, `MODULE_VERSION`, the tsup banner, the README and
  this file. **0.6.0 and not 0.5.1**: the parent's document gains the key
  `pending_approvals` (AP62), the actions menu gains two actions (AP22) and
  the config panel is a new surface (AP21) -- but the **stored state document
  does not change shape**, so an old document keeps loading unchanged. That is
  a minor version, not a major one.
- **The banner carried a stale cache handle.** `frontend/tsup.config.ts`
  hard-coded the query as `?v=0.3.2` while the version was 0.5.0. The query
  the integration registers (`const.FRONTEND_VERSION`) **is** the cache handle,
  so the banner has to name the **current** version; it says `?v=0.6.0` now.
  The frontend module was rebuilt from the committed sources, because CI
  fails when the committed module is not the build of the committed sources.
- **The docs grew with the features.** `docs/elternanleitung.md` (German)
  describes the **waiting answers** of the card, the **config panel** under
  **Settings > Devices & services** and the **export and the import** --
  including what the document does *not* carry (the progress of the children,
  the class, the parent/reward/ChoreOps subentries). The README (English)
  names the three new surfaces in a short section and points at the docs.
- **The release notes are a file, not a tag.**
  `docs/RELEASE-v0.6.0.md` holds the text the supervisor publishes: the
  "Warum 0.6.0 und nicht 0.5.1" paragraph, the **Neu** list per AP, the
  **Behoben** list, the **Technisch** list and the installation line.
  The tag, the GitHub release and `lerntausch.zip` are the supervisor's step.
- **The work plan follows.** `docs/WORKINGPLAN.md` §13.2 carries the finished
  rows for AP21 and AP63 next to the ones of AP62, AP77 and AP78, and §13.3's
  ordering block ends with AP21 and AP63.
- **Tests:** the version chain is pinned by `tests/test_version_chain.py`
  (every marker agrees, a broken one is named) and by
  `scripts/check_version.py` itself. The suite is green: **746 passed, 1
  skipped** (pytest) and **147 tests in 13 files** (vitest).
- **Cannot be verified locally:** Home Assistant itself, hassfest and the real
  browser rendering cannot be checked in this workspace. The **release** is
  not verifiable here either: the tag, the GitHub release and the Marketplace
  listing happen outside this repository, and whether real core delivers the
  export document over REST and over the WebSocket (AP22's
  `SupportsResponse.ONLY`/`OPTIONAL`) still has to be seen on an instance
  before the release is announced.

## Next AP

**No package of `docs/WORKINGPLAN.md` §13 is open any more.** AP54-AP61,
AP62, AP63, AP75-AP80 are done, and the two legacy packages AP21 and AP22
are delivered as far as they go (see the Progress table above). What is left
is not a package but a list of ends -- none of them has an AP number yet:

- **The two questions `docs/WORKINGPLAN.md` §6 still carries.** **Q8** (may
  `hacs.json` stay at `2026.11.0`?) and **Q9** (`icons.json` in AP16 or in
  AP23?). Both carry their recorded default there, and both defaults are
  what the repository does -- `icons.json` came with AP16, and `hacs.json`
  still says `2026.11.0`. They are not blocking anything; they are the
  questions a future change has to answer.
- **The halves of the legacy rows that are still open.** The **card features**
  (`window.customCardFeatures`, the Mushroom-compatible features of the
  original AP21 row) and the **CSV surface in the panel** -- the export and
  the import of AP22 live in the actions menu, not in the panel. And the
  **statistics** of the old AP20 row (the parent card shows the approvals,
  not the statistics).
- **The open ends the sections above name.** The **ChoreOps source in the
  parent's view** (the mapping of AP75 is read by the coordinator, but the
  parent's document does not show which ChoreOps reward a waiting answer
  comes from). The **approver per parent** in the mapping form
  (`parent_approvers` is read, but the ChoreOps instance names no approvers,
  so the form does not offer the field yet). The **card features** again.
- **The checks that need a real instance.** Home Assistant itself, hassfest,
  the real browser rendering of the card and the panel, the real ChoreOps
  release and its entities, and whether core really hands the export
  document to a caller over REST and over the WebSocket.


## Hotfix 0.6.1 -- der Config-Flow laedt wieder (done)

0.6.0 war nicht einrichtbar: `config_flow.py` importierte `HomeAssistant` aus
dem Paketwurzel `homeassistant`, core exportiert die Klasse aber nur aus
`homeassistant.core`. Der `ImportError` auf Modulebene liess core den Flow
nicht laden -- im Dialog "Der Konfigurationsfluss konnte nicht geladen werden:
Invalid handler specified". Der Import stammt aus AP75 und kam mit 0.6.0.

**Fix:** `from homeassistant.core import HomeAssistant` (eine Zeile). Ausserdem
meldet `async_register_frontend` jetzt sauber, wenn kein HTTP-Server da ist,
statt den Eintrag scheitern zu lassen.

**Gegen den Fehler, nicht gegen den Shim:** der echte-HA-Test lag unter
`tests/ha`, wo `conftest.py` ein nachgebautes `homeassistant` installiert; er
lief deshalb nie gegen Core und war seit AP15 veraltet. Er liegt jetzt unter
`tests/realha` (ohne Shim): jedes Modul wird gegen den echten Core importiert,
der Handler registriert, das Formular geoeffnet, ein leerer Titel abgelehnt und
ein gueltiger Titel als Eintrag angelegt. Ein neuer CI-Job `realha` installiert
`homeassistant==2026.11.0` und fuehrt ihn aus. Mit dem alten Import schlaegt der
Test fehl (nachgewiesen); mit dem Fix ist er auf 2026.10.4 und 2026.11.0 gruen.

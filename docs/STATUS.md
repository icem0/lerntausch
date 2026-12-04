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
| AP13 | WS rights migration to `ActiveConnection.user` (`ha_user_id`, `is_admin`, no `PARENT_VIEWER`) | pending |
| AP14 | Reconfigure flow + options flow (global knobs -> `entry.options`) + translations | pending |
| AP15 | Child config subentries + child devices + subentry -> `State` derivation | pending |
| AP16 | Task + rule config subentries + `services.yaml`/`icons.json` upgrade | pending |
| AP17 | Entities per child (sensor/number/button) + actionable notifications (old AP12) | pending |
| AP18 | Frontend build (Lit/TS) + resource registration (static path + `add_extra_js_url`) (old AP13) | pending |
| AP19 | Child dashboard card (picker entry, `getConfigForm`) (old AP14) | pending |
| AP20 | Parent dashboard card (approvals + statistics) (old AP15) | pending |
| AP21 | Config panel (`config_panel_domain`) task/rule editor + CSV + card features (old AP16) | pending |
| AP22 | Import/export JSON + CSV backend (old AP17) | pending |
| AP23 | Docs, README, samples, release `v0.1.0` (old AP18) | pending |

## Decisions

- Repo is a Marketplace/custom integration repository (integration + bundled card), version `0.1.0`; see `docs/marketplace.md`.
- Domain `lerntausch`; issue tracker key `lerntausch`.
- Storage key `lerntausch.data`, version `1`, migration hook reserved.
- Storage `Store` call fixed in AP09 to the HA core argument order `Store(hass, version, key)` (was swapped in AP07); the key/version semantics are unchanged, only the binding.
- iot_class: `local_push`.
- Manifest category: `productivity_information` (closest available Marketplace category; no education category).
- integration_type: `device` (single config entry per group; children/tasks/rules are **config subentries**, entities hang below them).
- Config-flow required (UI-only setup per overall Abnahme). Options flow + reconfigure flow + child/task/rule subentries per `docs/WORKINGPLAN.md` §3-§4.
- Dashboard strategy: one bundled JS module registered by the integration itself (`async_register_static_paths` + `add_extra_js_url`, dedicated prefix `/lerntausch/frontend/...`) + a config panel (`config_panel_domain`); Mushroom interop via card features + entities, not via nested cards. See `docs/WORKINGPLAN.md` §3 and `docs/dashboard_integration.md`.
- Marketplace-first distribution: single integration repository, bundled card/panel JS, static-path registration, and release tag `v0.1.0` when AP23 is reached.
- Python 3.13 target (Marketplace v0.1.0 requires HA ≥ 2026.11; the code itself is written against HA 2025.1+ APIs); env here is 3.13/3.14 - tooling uses `py313` for ruff and `python_version = 3.13` for mypy so local dev matches CI.

## AP10 notes (services)

- Service surface is the coordinator's public API only (5 services), not the ChoreOps 27: `lerntausch_offer_challenge`, `lerntausch_submit_answer`, `lerntausch_set_child_grade`, `lerntausch_reset_lockout`, `lerntausch_repair_state` (each also accepts an optional `config_entry_id` targeting field; a single set-up entry is the implicit singleton).
- Schemas are plain callable validators (no `homeassistant`/`volupta` in the env), raising precise messages; errors surfaced as bare `ValueError` until AP12 replaced the user-facing ones with `ServiceValidationError` (see the AP12 notes below), while the `logic` validators underneath still raise `ValueError`.
- `register_services(hass)` performs the registrations; AP10 deliberately left the wiring out, and AP12 wired the `async_setup_services` core hook into `async_setup` (not `async_setup_entry`), so actions exist before an entry.
- `offer_challenge` drives the pure `Workflow.start_challenge` (not `coordinator.async_request_challenge`, which couples offer+first-grade); grading stays in `submit_answer`. It advances the coordinator's in-memory state and persists via `async_save`.

## AP11 notes (websocket surface)

- `websocket_api.py` is a transport over the `services.py` surface: command handlers reuse the `schema_*` validators and the `svc_*` handlers (plus the coordinator's `async_save`), so no state transition is duplicated. Public commands: `lerntausch/subscribe_state`, `lerntausch/offer_challenge`, `lerntausch/submit_answer`, `lerntausch/get_state`, `lerntausch/set_child_grade`, `lerntausch/reset_lockout`.
- `register_commands(hass)` is the single public hook; it is intentionally NOT wired into `async_setup_entry` (an AP07 file) -- the tests register it directly, mirroring `test_services.py` calling `register_services`. AP12 wires it in `async_setup`.
- Rights come from the authenticated `msg["user"]` context: the privilege-holder token `PARENT_VIEWER` (in `ws_payload_filter.py`) is the parent; any other enrolled `child_id` is a child. The fake exception is `PermissionsRequiredError` exposed as `PermissionsRequired` on the shim's `homeassistant.websocket` module (ruff `N818` requires an `Error` suffix, so the shim class is suffixed and aliased).
- `ws_payload_filter.py` (split from `websocket_api.py` for the line budget) holds the rights gate and payload sanitizer. Child views are **whitelist-serialised** (only `challenge_id`, `Task.kind.value`, `payload["question"]`), so `target`/`expected`/`operands`/`operator`, `correct`/`options`, `answers` and `task_id` are never read and cannot leak; a math `challenge_id` value exposes operands/operator but those are already in the question text, and the target is never present. `get_state` and the event stream never serialize task payloads for a child.
- Subscriptions live in `hass.data[WS_REGISTRY_KEY]` (`"lerntausch.ws"`) -- a separate key from `DOMAIN` so it never disturbs `_resolve_coordinator`'s singleton/entry resolution. State-changing commands `diff`-emit `offered`/`graded`/`lockout` events to every subscribed connection; `visible_events` filters to the viewer (child: own only).
- Protocol documented in `docs/ws_api.md` (was a stub).

## AP12 notes (2026.x glue)

- Config flow: `config_flow.py` imports `ConfigFlow`/`ConfigAuthFailed` from `homeassistant.config_entries` and annotates steps with `ConfigFlowResult` (type-only, so ruff keeps it under `TYPE_CHECKING`). `ConfigAuthFailed` is core's `homeassistant.exceptions` error re-exported by `config_entries`; the shim exposes it at **both** paths, and `test_config_flow.py` imports it from `exceptions` while the flow raises the `config_entries` name — that proves they are one class. The invented `homeassistant.config` module (`InvalidAuth`, `ConfigResult`) is gone from `tests/ha/conftest.py`.
- `tests/ha/conftest.py` now mirrors real core paths: `homeassistant.config_entries` (`ConfigFlow`, `ConfigEntry`, `ConfigFlowResult` as a `TypedDict`, `ConfigAuthFailed`), `homeassistant.exceptions` (`HomeAssistantError`, `ConfigAuthFailed`, `ServiceValidationError`), `homeassistant.helpers.config_validation` (`config_entry_only_config_schema`), plus `HomeAssistant`/`ConfigEntry` on the root and `ConfigEntry.runtime_data`.
- `__init__.py`: `async_setup(hass, config)` calls `services.async_setup_services(hass)` and `websocket_api.register_commands(hass)`, so actions and WS commands are registered once per run and are validatable before any config entry exists; `async_setup_entry` no longer registers them. `CONFIG_SCHEMA = config_entry_only_config_schema(DOMAIN)` — the verified helper path is `homeassistant.helpers.config_validation` (core docs import it as `cv`), not `homeassistant.helpers.cv`.
- `entry.runtime_data` carries the coordinator (2026.x convention) and `hass.data[DOMAIN][entry_id]` **stays** as the bucket the AP10/AP11 services + WS handlers resolve through, so the singleton/entry resolution semantics are unchanged; `async_unload_entry` clears `runtime_data`.
- `services.py` raises `ServiceValidationError` (imported from `homeassistant.exceptions`) for user-facing failures: missing/bad call data (via the `_text`/`_grade` wrappers, which convert the `logic` validators' `ValueError`) and coordinator resolution (no entry, ambiguous singleton, unknown `config_entry_id`, entry without a coordinator) plus an unknown `child_id` looked up by `svc_set_child_grade`/`svc_reset_lockout`. Workflow rejections (offer for an unknown child, an offer that produced no new challenge) keep the logic layer's `ValueError`. `docs/ws_api.md` states the same split.
- Untested glue, honestly: the real probatio shape of `CONFIG_SCHEMA`, that core (not our tests) calls `async_setup`/`async_setup_services` and catches `ConfigAuthFailed`/`ServiceValidationError`, and that `runtime_data` survives a core reload. Needs a run on a real HA ≥ 2026.11 instance.

## Open

- **Plan approved: `docs/WORKINGPLAN.md`** (missing config surface in **Settings >
  Devices & services** + dashboard layer). Decisions on 2026-12-04: dashboard strategy
  **A + D** (own bundled JS module: dashboard cards + config panel via
  `config_panel_domain`, Mushroom-compatible through `window.customCardFeatures`
  + entities), **AP renumbering accepted** (AP12-AP23, old AP12 sensors -> AP17),
  **subentry = source of truth** for children/tasks/rules (`State` keeps runtime data).
  Research facts: `docs/config_ui.md`, `docs/dashboard_integration.md`. The AP table
  above was rewritten at the start of AP12 (D2 accepted). Still open: Q4-Q9 + Q11 in WORKINGPLAN §6.
- ChoreOps release/API surface: `ccpk1/ChoreOps` v1.6.0 (schema 160, HA ≥ 2025.6, domain `choreops`, storage key `choreops_data_<entry_id>`, no WebSocket; surface = HA services + dispatcher signals + entities) — resolved in `docs/choreops_api.md`.
- Do children get their own HA login or only PIN on shared tablet? Both supported.
- Frontend build tool choice (Vite vs Rollup) -> AP18 (renumbered).
- Additional task types (fill-in-the-blank, photo) -> out of scope for v0.1.0.

## Environment notes

- Local workspace uses Alpine Linux; tooling installed via apk (python3.14, pytest 9, ruff 0.15, mypy 1.19). CI uses Debian + pip installs.
- `hassfest` step in CI is best-effort and skipped if HA cannot be pip-installed; JSON key validation is authoritative.

## Next AP

AP13: rights migration for the WS surface (`ActiveConnection.user` with `id`/`is_admin`,
`ha_user_id` per child, `ws_require_user`/`require_admin`, drop the `PARENT_VIEWER` token;
payload whitelist stays the single filter). Reads `custom_components/lerntausch/{websocket_api,ws_payload_filter}.py`,
`logic/models.py`, `docs/ws_api.md`, `tests/ha/test_websocket_api.py`, `tests/ha/conftest.py`,
plus `docs/WORKINGPLAN.md` §4 (AP13 row) and `docs/config_ui.md` §2.6 (verified WS surface) +
§5 (rights model). Deliverable per the AP13 row in the table above; no frontend, no entities yet.

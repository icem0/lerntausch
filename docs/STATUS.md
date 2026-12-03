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
| AP11 | websocket_api.py + rights + payload filter | pending |
| AP12 | sensors + actionable notifications | pending |
| AP13 | Frontend skeleton (Lit/TS, WS client) | pending |
| AP14 | child card | pending |
| AP15 | parent card pt. 1 (approvals + stats) | pending |
| AP16 | parent card pt. 2 (task/template/rule editor, CSV) | pending |
| AP17 | Import/export JSON + CSV backend | pending |
| AP18 | Docs, README, samples, release v0.1.0 | pending |

## Decisions

- Repo is a HACS Custom Repository (integration + card), version `0.1.0`.
- Domain `lerntausch`; issue tracker key `lerntausch`.
- Storage key `lerntausch.data`, version `1`, migration hook reserved.
- Storage `Store` call fixed in AP09 to the HA core argument order `Store(hass, version, key)` (was swapped in AP07); the key/version semantics are unchanged, only the binding.
- iot_class: `local_push`.
- integration_type: `device` (single config entry; children/tasks are internal entities).
- Config-flow required (UI-only setup per overall Abnahme).
- Frontend resource auto-registered from Python in AP13; JS build output lives in `custom_components/lerntausch/frontend/`.
- Python 3.13 target (HA ≥ 2025.1); env here is 3.14 - tooling uses `py313` for ruff and `python_version = 3.13` for mypy so local dev matches CI.

## AP10 notes (services)

- Service surface is the coordinator's public API only (5 services), not the ChoreOps 27: `lerntausch_offer_challenge`, `lerntausch_submit_answer`, `lerntausch_set_child_grade`, `lerntausch_reset_lockout`, `lerntausch_repair_state` (each also accepts an optional `config_entry_id` targeting field; a single set-up entry is the implicit singleton).
- Schemas are plain callable validators (no `homeassistant`/`volupta` in the env), raising `ValueError` with precise messages; errors surface as `ValueError` rather than `ServiceValidationError` (that core type is not installed here).
- `register_services(hass)` is the single public hook; wiring it into `async_setup_entry` (AP07 file) is left to the integration and is intentionally NOT edited here.
- `offer_challenge` drives the pure `Workflow.start_challenge` (not `coordinator.async_request_challenge`, which couples offer+first-grade); grading stays in `submit_answer`. It advances the coordinator's in-memory state and persists via `async_save`.

## Open

- ChoreOps release/API surface: `ccpk1/ChoreOps` v1.6.0 (schema 160, HA ≥ 2025.6, domain `choreops`, storage key `choreops_data_<entry_id>`, no WebSocket; surface = HA services + dispatcher signals + entities) — resolved in `docs/choreops_api.md`.
- Do children get their own HA login or only PIN on shared tablet? Both supported.
- Frontend build tool choice (Vite vs Rollup) -> AP13.
- Additional task types (fill-in-the-blank, photo) -> out of scope for v0.1.0.

## Environment notes

- Local workspace uses Alpine Linux; tooling installed via apk (python3.14, pytest 9, ruff 0.15, mypy 1.19). CI uses Debian + pip installs.
- `hassfest` step in CI is best-effort and skipped if HA cannot be pip-installed; JSON key validation is authoritative.

## Next AP

AP11: `websocket_api.py` + rights + payload filter. Reads `docs/ws_api.md` (stub, to
be documented here), the coordinator public API, `logic/models.py` + `const.py`. AP11
will DOCUMENT the WS protocol in `docs/ws_api.md`.

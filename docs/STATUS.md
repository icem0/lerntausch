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
| AP03 | checkers.py (math, mc, vocab) | pending |
| AP04 | generators.py (mathe) | pending |
| AP05 | selector.py (allocation + adaptive) | pending |
| AP06 | workflow.py (state machine) | pending |
| AP07 | HA integration (init, config_flow, storage, coordinator) | pending |
| AP08 | ChoreOps research -> docs/choreops_api.md | pending |
| AP09 | choreops_adapter.py + repair issue | pending |
| AP10 | services.py + services.yaml + translations | pending |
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
- iot_class: `local_push`.
- integration_type: `device` (single config entry; children/tasks are internal entities).
- Config-flow required (UI-only setup per overall Abnahme).
- Frontend resource auto-registered from Python in AP13; JS build output lives in `custom_components/lerntausch/frontend/`.
- Python 3.13 target (HA ≥ 2025.1); env here is 3.14 - tooling uses `py313` for ruff and `python_version = 3.13` for mypy so local dev matches CI.

## Open

- Which ChoreOps release/API surface -> AP08.
- Do children get their own HA login or only PIN on shared tablet? Both supported.
- Frontend build tool choice (Vite vs Rollup) -> AP13.
- Additional task types (fill-in-the-blank, photo) -> out of scope for v0.1.0.

## Environment notes

- Local workspace uses Alpine Linux; tooling installed via apk (python3.14, pytest 9, ruff 0.15, mypy 1.19). CI uses Debian + pip installs.
- `hassfest` step in CI is best-effort and skipped if HA cannot be pip-installed; JSON key validation is authoritative.

## Next AP

AP03: pure logic checkers in `custom_components/lerntausch/logic/checkers.py`: math, mc (multiple choice) and vocab (vocabulary) checkers that grade answers for `Task` instances (kind discriminator + payload) from `logic/models.py`. Files to read: this STATUS.md + `logic/models.py` (plus `logic/task_kinds.py`, `logic/validation.py` and `logic/json_helpers.py` as needed).

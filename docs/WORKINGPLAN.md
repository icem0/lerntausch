# WORKINGPLAN — Konfiguration-Surface und Dashboard-Layer

Status: **Plan only, nothing implemented** at the time of approval; AP12-AP14 have
since been built on it. Approved by decision round on 2026-12-04: **D1 = A + D +
Mushroom-compatible**, **D2 = renumbering accepted**, **Q3 = subentry is the source of
truth**, and in the AP14 round **Q4 = entry options are defaults** and **Q5 = grade bounds
stay fixed**. Remaining open items are Q6-Q9 and Q11 (§6). Fact sources are pinned to core
tag `2026.11.3` (our `hacs.json` minimum is HA 2026.11.0). Unverified items are marked
**UNVERIFIED**.
Basis: `docs/config_ui.md` (API-Facts), `docs/dashboard_integration.md`
(Frontend/Packaging), `docs/marketplace.md` (Distribution), `docs/ws_api.md`
(Rights-Model).

## 1. Problem

LernTausch currently has

1. **no configuration surface**: After the one `async_step_user` step, nothing can be
   changed in *Settings > Devices & services*. Children/tasks/rules are not UI objects,
   global knobs (`const.py`) are not configurable, the entry cannot be reconfigured.
2. **no dashboard integration**: `sensor.py` is a placeholder, no device/entity exists,
   `register_frontend()` is a no-op, `frontend/lerntausch-cards.js` is a stub. Therefore
   neither a custom card, nor Mushroom, nor an automation can see a LernTausch child.

Additionally two latent defects block the dashboard layer and must be repaired before it:

3. `config_flow.py` imports `homeassistant.config` and raises `InvalidAuth`;
   **neither exists in core** (real: `homeassistant.config_entries`,
   `ConfigFlowResult`, `ConfigEntryAuthFailed`). The names only exist in our test shim, so
   the glue has never been checked against the real API.
4. `websocket_api.py` derives rights from `msg["user"]` plus the magic token
   `PARENT_VIEWER`. Core puts the authenticated user on the **connection**
   (`ActiveConnection.user` with `id`, `is_admin`), never inside `msg`. A real
   frontend cannot authenticate as "parent" with the current model.

## 2. Research summary (facts, with source in the two notes files)

| Topic | Verdict |
|---|---|
| Options flow | `OptionsFlowWithReload` is the intended class since core 2025.8; stores `entry.options`, reloads the entry automatically. Must **not** be combined with an update listener (`ValueError`; listener+reload deprecated 2026.6, error 2026.12). |
| Reconfigure flow | `async_step_reconfigure` + `_get_reconfigure_entry()` + `async_update_reload_and_abort` — since 2024.2. |
| Children/tasks/rules as UI objects | **Config subentries** (`ConfigSubentry`, `ConfigSubentryFlow`, `async_get_supported_subentry_types`), core 2025.3+. They give add/change/delete per object, own `unique_id`, own translations (`config_subentries` block), and entities can be tied to a subentry (`config_subentry_id`). |
| Child as device | `ChildDeviceInfo` / `async_get_or_create_child` since core 2026.9 → each child becomes a real device with its own entities. |
| "Pick a child" in a form | `SelectSelector(options=<from state>, mode=DROPDOWN)` is legal. `services.yaml` cannot enumerate dynamic values → static `options` or `target`+entity/device filters. |
| No `companion` selector | Confirmed: 46 selector types in `helpers/selector.py`, none named `companion`. `services.yaml` gets validated by `selector.validate_selector` → an invented selector is a hassfest error. |
| Actions | Must be registered from `services.py::async_setup_services` called by `async_setup` (pylint + quality scale). `async_setup` requires a `CONFIG_SCHEMA` (`cv.config_entry_only_config_schema(DOMAIN)`). Errors: `ServiceValidationError`. |
| Validation engine | Probatio since 2026.9; `import voluptuous as vol` still works for custom integrations, and the 2026.11.3 wheel still installs voluptuous, so the engine switch was not the v0.2.0 load failure. Since v0.2.1 `flow_schemas.py` imports `probatio` directly for the real form schemas. |
| JS inside an integration folder | Precedents verified: `scene_presets`, `browser_mod`, `theme_studio`, core `dynalite/panel.py`. Mechanism: `hass.http.async_register_static_paths([StaticPathConfig(url, path, cache)])` + `frontend.add_extra_js_url(hass, url)` (+ `remove_extra_js_url`, `async_register_panel`/`async_remove_panel` for a panel). Use a **dedicated URL prefix** (`/lerntausch/frontend/...`), not `/local/...`, because core already registered `/local` for `www/`. |
| Dashboard plugin repos | Marketplace knows 4 types; "a repository holds one item of one type". A dashboard plugin needs `dist/<repo>.js` (or `filename`) from a release asset → installs to `www/community/<repo>/` as a module resource. **Panels cannot be installed as dashboard plugins.** |
| Card/panel data path | `hass.states`, `hass.entities`, `hass.devices`, `hass.callService(domain, action, …)`, `hass.callWS({type: …})`, `hass.callApi`, `hass.localize`, `formatEntity*`. Picker: `window.customCards` + `getStubConfig()` + `getConfigForm()`; features: `window.customCardFeatures` + `isSupported(hass, context)`. |
| Security-relevant | Dashboard resources load on **every** dashboard, `www/` and static files are served **without authentication**, `hass.states` exposes all entity **attributes** to every logged-in browser user, and HA "safe mode" loads no resources at all. → an entity must never carry a task answer, and our payload whitelist (`ws_payload_filter.py`) must also protect the entity/panel/WS paths. |
| Mushroom | v5.3.0 = 19 cards + 1 badge; **no list/grid container**, `chips-card` children are a **closed** union (`mushroom-<type>-chip`), so no third-party card can be nested; **no `customCardFeatures`** in Mushroom at all. Interop = our **card features** go into `features:` of `mushroom-template-card`/`hui-tile-card`, plus our entities. |

## 3. D1 — Dashboard-Strategie (**decided: A + D + Mushroom-compatible**)

| # | Strategy | How | Pros | Cons / Risks |
|---|----------|-----|------|--------------|
| **A** | **Own card(s) bundled in the integration repo** (recommended) | JS stays at `custom_components/lerntausch/frontend/*.js`; integration serves it via `async_register_static_paths` under `/lerntausch/frontend/` and registers it via `add_extra_js_url? v=<version>`; JS registers `window.customCards` (+ `customCardFeatures`) | one install, one version, one release; card works in the dashboard picker and in the visual editor; no second catalog PR; matches `docs/marketplace.md` | risk: static path points into a folder Marketplace/HACS replaces in place → copy browser_mod's snapshot approach; risk: `hass.data`-based registration must survive reload (remove+add idempotently); risk: not listed in the Marketplace "Dashboard" section |
| **B** | Separate **dashboard plugin** repo for the cards | second repo, `dist/lerntausch-cards.js` as release asset, `hacs.json filename` | visible in the Dashboard section, visual editor support comes free, independent updates | violates "one repo = one item": two installs, two catalog PRs, version coupling, card useless without the integration; rejected for v0.1.0 (kept in `docs/marketplace.md`) |
| **C** | **Mushroom-only**, no own JS | expose LernTausch as entities only; users build `mushroom-template-card`/`mushroom-chips-card` on top of our sensors/buttons/numbers | smallest frontend: zero JS, zero build chain, Mushroom gives the editor; users keep one known ecosystem | no parent/approvals/task-editor UI at all; nesting a `custom:` card in Mushroom is **impossible** (closed chip union, §8 in `docs/dashboard_integration.md`); answers/privileges can only be modeled as entities (risk of exposing attributes); rejected as primary, kept as a **fallback layer** |
| **D** | **Config panel** in addition to A | `panel_custom.async_register_panel(..., config_panel_domain=DOMAIN)` with JS from the same folder (Dynalite/scene_presets precedent) → a LernTausch page *opened from the config entry* in **Settings**, `require_admin` optional | the only sanctioned way to ship a panel; ideal for the task/rule editor and CSV import; gets full `hass` | Marketplace cannot install a panel alone (only via this integration route = A anyway); extra JS surface; panel is not a dashboard card → not usable on a wall-display |
| **E** | Core **built-in panel** (`async_register_built_in_panel`) instead of `panel_custom` | used by Lovelace dashboards; `component_name="custom"` + `_panel_custom.module_url` (scene_presets precedent) | no need to import `panel_custom` | works, but `panel_custom` is the documented integration route → prefer panel_custom |

**Decision (Q1):** **A** as the base, plus **D** for the parent/task/rule editor.
**Mushroom-compatible by design:** our module also registers **card features**
(`window.customCardFeatures` + `isSupported(hass, context)`), which users can put into
the `features:` option of `mushroom-template-card` and of HA's `hui-tile-card`; plus our
entities remain usable from Mushroom's entity-driven cards without our JS. Nesting our
card inside a Mushroom container is **not** possible (closed chip set), so our cards are
**top-level** dashboard cards and nest only under HA's built-in
`vertical-stack`/`horizontal-stack`/`grid`. B stays rejected, E is an implementation
detail of D.

Decided as well: **one** JS module for everything (`lerntausch-cards.js`), since
`docs/dashboard_integration.md` §2 confirms one module may register cards + features +
badges; built from TS sources under `frontend/src/` (≤ 500 lines per TS file).

## 4. D2 — New AP sequence (needs decision)

`docs/STATUS.md` currently has AP12 sensors … AP18 release. The new items must go
**before** sensors and frontend, because both consume the config surface and the
real API names. Proposal: rename the pending range, keep the content.

| New AP | Content | Reads (files) | Old AP | Risk |
|--------|---------|---------------|--------|------|
| AP12 | Glue onto the real 2026.x API: `config_flow.py` imports `homeassistant.config_entries` (`ConfigFlowResult`, `ConfigEntryAuthFailed`); `__init__.py` adds `async_setup` + `CONFIG_SCHEMA` and calls `async_setup_services(hass)` (moves service registration out of `async_setup_entry`), `entry.runtime_data`; `services.py` raises `ServiceValidationError` instead of bare `ValueError`; shim extended with the real module paths | `__init__.py`, `config_flow.py`, `services.py`, `coordinator.py`, `tests/ha/conftest.py`, `tests/ha/test_*.py` | new | glue unverifiable here |
| AP13 | Rights migration for the WS surface: `ActiveConnection.user` (`is_admin`, `id`), `hass.auth.async_get_users()`, `ha_user_id` per child, `ws_require_user`/`require_admin` semantics; drop `PARENT_VIEWER` token; payload whitelist stays the single filter | `websocket_api.py`, `ws_payload_filter.py`, `logic/models.py`, `docs/ws_api.md` | new | touches AP11 work; must keep `docs/ws_api.md` protocol truthful |
| AP14 | Config flow part 2: **reconfigure flow** (title, children list) + **options flow** with the global knobs from `const.py` (expiry, attempts, lockout, `history_max_days`, palette -- **no** grade bounds per Q5) → `entry.options`; coordinator re-reads options on load; `translations/{en,de}.json` `config`/`options` sections | `config_flow.py`, `const.py`, `coordinator.py`, `translations/*` | new | decided at AP14: options + `OptionsFlowWithReload`, **no** update listener; entry options are defaults, a rule/task value wins (Q4) |
| AP15 | **Child subentries**: `async_get_supported_subentry_types` → `child` flow (add / reconfigure / remove), `unique_id` = child id, data = name/grade/privileges/`ha_user_id`; subentries become the source of truth for children (`State` keeps runtime only, rule 5 in §5); child **devices** (`DeviceInfo`, `ChildDeviceInfo`) | `config_flow.py`, `logic/models.py`, `coordinator.py`, `storage.py`, `translations/*` | new | dual source of truth resolved by Q3: derive `State.children` from subentries on load |
| AP16 | **Task + rule subentries** (`task`: kind+payload incl. answer; `rule`: privilege/task_ids/max_attempts/expiry/lockout) + `services.yaml` upgrade: `target` with entity/device filter, collapsible sections, real selectors, names/descriptions in `translations/*` `services` + `selector` sections, `icons.json` | `config_flow.py`, `services.yaml`, `services.py`, `logic/models.py`, `translations/*` | new | `services.yaml` shapes untested here (no hassfest run possible) |
| AP17 | Entities per child: `sensor.status` (push, whitelist-safe), `number.grade` (`EntityCategory.CONFIG`), `button.offer_challenge`, optional `calendar.due_windows`; `async_forward_entry_setups` + `AddConfigEntryEntitiesCallback` + `config_subentry_id`; **actionable notifications** (old AP12 content) | `sensor.py`, `notify_helper.py`, `coordinator.py`, new `platform*.py` | old AP12 | entity attributes are visible to every browser user → no answer in attributes |
| AP18 | Frontend build (Lit/TS, WS client) + **resource registration**: static path `/lerntausch/frontend/...` + `add_extra_js_url` with `?v=` cache-bust, snapshot copy (browser_mod lesson), removal on unload, `frontend/package.json` build target | `__init__.py` (`register_frontend`), `frontend/*`, `docs/dashboard_integration.md` | old AP13 | JS never executed here → needs a manual test plan |
| AP19 | Child card (dashboard custom card): `setConfig`, `hass`-driven render from `hass.states`, `window.customCards` picker entry, `getStubConfig`, `getConfigForm`, translations via `hass.localize` | `frontend/*`, `docs/ws_api.md` | old AP14 | card must not fetch answers; render discipline §5 rule 6 |
| AP20 | ✅ Parent card: approvals (AP62, v0.6.0) + statistics (v0.13.0, `show_statistics`) (top-level dashboard card, `hass.user.is_admin` gate) | `frontend/*` | old AP15 | — |
| AP21 | **Config panel** instead of the second parent card: `panel_custom.async_register_panel(..., config_panel_domain=DOMAIN)`, JS for the panel from the same folder; task/template/rule editor + CSV surface; removal via `async_remove_panel` on unload; **card features** (`window.customCardFeatures` + `isSupported`) for progress/controls attachable to `mushroom-template-card`/`hui-tile-card` | `__init__.py`, `frontend/*`, `docs/dashboard_integration.md` §4 | old AP16 | panel cannot be installed as a plugin (fine: it ships inside the integration); extra JS asset budget |
| AP22 | Import/export JSON + CSV backend | `logic/*`, `storage.py`, `coordinator.py` | old AP17 | — |
| AP23 | ✅ Docs, README, samples (`docs/beispiele/dashboard-*.yaml`, v0.13.1), catalog checklist (`docs/marketplace.md`), release `v0.1.0` + catalog PR checklist | `README.md`, `docs/*`, `hacs.json` | old AP18 | — |

Kept: AP01–AP11 unchanged, AP12 (old sensors) renumbered to AP17.
Conventions stay: one AP per session, `pytest` + `ruff check` + `mypy --strict
custom_components/lerntausch/logic` green, STATUS update, commit `APxx: <summary>`,
Python ≤ 400 lines, TS ≤ 500 lines.

Alternative if renumbering must be avoided: keep AP12…AP18 as-is and add AP19–AP24
for the config surface + dashboard; downside: sensors/frontend get built against
an unfinished config surface and would be reworked once. **Not chosen (Q2 approved the
renumbering).**

## 5. Implementation rules the plan implies

1. **Shapes in `logic/`, glue in the integration.** Subentry-data builders, options
   normalisation, `ha_user_id` validation and subentry⇄`State` reconciliation get a
   `logic/` module each (unit-tested); only the thin flow/registry calls live in
   `config_flow.py`/`__init__.py`.
2. **One rights filter for every frontend-visible path.** `ws_payload_filter.py`
   remains the only serialiser for child views; entities, `get_state` and the panel
   reuse it, so a task answer can never reach `hass.states`.
3. **Shim honesty.** Extend `tests/ha/conftest.py` with real core module paths and
   class names; whatever glue stays untested is listed in `docs/STATUS.md` per AP
   (like AP10/AP11 do today). No invented symbols: anything not in the two fact
   files is forbidden.
4. **No core-private APIs.** Subentry/entity flows use only public documented entry
   points; `_get_entry()`/`_get_reconfigure_subentry()` are the documented helpers for
   subentry flows.
5. **Kinder und Eltern sind HA-Benutzer:** Jeder Child- und jeder Parent-Eintrag verweist auf einen echten Home Assistant-Benutzer (`ha_user_id` in den Subentry-Daten; Parent über `is_admin` oder eine explizite approver-Liste in `entry.data`). Die WS-Rechte prüfen `ActiveConnection.user` (`is_admin`, `id`) gegen diese IDs. Kinder lesen nur den eigenen Stand, Eltern lesen/genehmigen alles.
6. **Subentry = source of truth (Q3):** `State` only carries runtime data
   (open/closed challenges, history, lockouts). Import/export (AP22) therefore has to
   create/update **subentries**, and the coordinator must derive `State.children/tasks/rules`
   from `entry.subentries` on load. A `State` child without a matching subentry is
   dropped (or repaired as an issue) rather than kept alive.
7. **Frontend render discipline:** cards read `hass.states` or subscribe once
   (`hass.connection.subscribeMessage` + unsubscribe); a `callWS` per render is ruled out
   (see `docs/dashboard_integration.md` §5).

## 6. Decided and still open

**Decided on 2026-12-04:**

| Item | Decision | Consequence |
|------|----------|-------------|
| D1 / Q1 | **A + D + Mushroom-compatible** | AP18–AP21 build the bundled JS module; AP21 becomes the **config panel** (task/rule editor + CSV) rather than a second parent card; our module additionally registers `window.customCardFeatures` so users can attach progress/controls to `mushroom-template-card` and `hui-tile-card` via `features:` |
| D2 / Q2 | renumbering **accepted** | `docs/STATUS.md` AP table gets rewritten at the start of AP12 (the row content of old AP12–AP18 is preserved at AP17, AP18, AP19, AP20/21, AP22, AP23) |
| Q3 | **subentry is the source of truth** | rule 5 above; import/export creates subentries |
| Q4 | entry options are **defaults**, never caps | `logic/options.py` validates but never clamps; `logic/workflow_phases.rule_config_for` still returns a rule's own `max_attempts`/`expiry_minutes`/`lockout_minutes`, so the entry knobs only cover tasks no rule names (AP14 + AP16) |
| Q5 | `MIN_GRADE`/`MAX_GRADE` (1..12) stay **fixed** in `const.py` | the Options dialog exposes no grade bounds; `logic/options.py` rejects `min_grade`/`max_grade` as unknown keys, so an edited bound can never invalidate a stored `State` |

**Decided by implementation (status 2026-12-15):** Q6-Q13 were asked as open questions
and answered by the code with the recorded default -- `hacs.json` still names
`2026.11.0`, `icons.json` came with AP16, the config panel replaced the second parent
card, every reference is a dropdown, and the child form has the person fields --
since v0.27.0 the class among them (``docs/RELEASE-v0.27.0.md``).
The column "Decision" is what the repository does.

| Q | Question | Why it matters | Decision |
|---|----------|----------------|------------|
| Q6 ✅ | Parent identity: is the parent always the HA user with `is_admin`, or also an explicit approver list per config entry (stored in `entry.data`)? | AP13 rights migration | **Kinder und Eltern sind jeweils eigene HA-Benutzer.** Jeder Child trägt ein `ha_user_id` (seine eigene HA-User-ID). Eltern = HA-Benutzer mit `is_admin` ODER eine explizite approver-Liste in `entry.data`. Beides wird unterstützt. |
| Q7 ✅ | Shared tablet: does the PIN only unlock the *card* (frontend), never the WS identity? | AP13, AP19 | confirmed: card-level gate |
| Q8 ✅ | May `hacs.json` `homeassistant` stay `2026.11.0`? | AP23; child devices need ≥ 2026.9 (ok), ZIP/panel extras need 2026.12 | stay 2026.11.0, raise only when a feature needs it |
| Q9 ✅ | Do we ship `icons.json` (action icons) in AP16 or in AP23? | hassfest cleanliness | AP16 |
| Q11 ✅ | Where does the **config panel** live in the AP list: replace AP21 content (parent card pt.2) or add AP21b? | AP20/AP21 split | replace: parent editing = panel, one parent **card** (approvals + stats) remains in AP20 |
| Q12 ✅ | **No manual IDs anywhere** — every user/child reference must be a **dropdown selection**, never a typed ID. | All AP13-AP16 surfaces | Every `ha_user_id`, `child_id`, `task_id`, `rule_id` field that references an existing object becomes a selector/dropdown. `probatio`-based Config Subentry flows keep text fields (probatio limitation) but get clear helper text; all `services.yaml` actions use HA native selectors (`user`, `select` with dynamic options where possible). |
| Q13 ✅ | **The child form holds the person's data only.** Which fields belong to a child, and which are configured elsewhere? | AP24, v0.27.0 | The child subentry form has **three inputs**: the Home Assistant **account** (dropdown, the name comes with it), the **birth year** and the **school type** (dropdown: Grundschule / Mittelschule / Realschule / Gymnasium). The **class is derived** from the birth year (school year starts 1 August, entry at 6) -- no field for it. **Everything else leaves the form**: the privileges come from the rules (the workflow unlocks them, they are runtime data), the card PIN is gone, and the child id is derived from the account name, so no id is ever typed. **Since v0.27.0 the form has a fourth input, the class itself** (a number field 1..12): a parent names the class the child is in **now**, and it is stored with the school year it was set for, its **anchor**, so the class counts up every 1 September on its own (the school year moved from 1 August to 1 September). The birth year stays as the fallback for a child whose settings leave the class empty, which is what keeps an entry configured before v0.27.0 working. |

## 7. Risks to watch (research-side, not yet code)

- **Unverifiable glue**: the default test environment has no `homeassistant` wheel, so
  the config surface is normally smoke-tested through our own shim. Countermeasure:
  rule 1+3 above, `tests/ha/test_config_flow.py` for the real flow-step contract
  (form → create_entry → reconfigure → options → subentry add/update), and (v0.2.1)
  `tests/ha/test_real_ha_import.py`, which runs core's own `_load_integration` in a
  subprocess whenever a real HA wheel is installed. The v0.2.0/v0.2.1 cycle proved this
  matters: the shim had hidden both a nonexistent `homeassistant.websocket` import and
  read-only `MappingProxyType` entry data.
- **hassfest cannot validate** our `services.yaml`/selectors here (`hassfest` step is
  best-effort, skipped when HA cannot be pip-installed) → a wrong selector name only
  shows up as CI failure after the catalog PR. Countermeasure: copy only
  names verified in `helpers/selector.py`.
- **Frontend never runs in this env** → AP18–AP21 need a manual "test on a real HA
  2026.11 instance" checklist as part of AP23's docs, plus README screenshots
  (Marketplace catalog review requires README images).
- **Caching/asset replacement** (browser_mod lesson): Marketplace replaces the
  integration folder in place; aiohttp static resources may hold the replaced
  file → snapshot + cache-bust query + `.js.gz` sibling handling.
- **Answer leak** through `hass.states` (all entity attributes) and through
  unauthenticated static files → whitelist serialiser + attribute discipline.
- **Safe mode**: with no resources loaded, our cards disappear → the README must state
  that a dashboard card is not the primary safety net; the actions/entities remain.

## 8. What changes in the docs/decision base

- `docs/marketplace.md` stays valid; its loading plan (static path + module URL) is
  now backed by sources and gets the snapshot caveat added in
  `docs/dashboard_integration.md` §3.
- `docs/STATUS.md` "Decisions" gets a line for the chosen dashboard strategy (only
  after Q1), and "Next AP" points at the new AP12.
- `docs/ws_api.md` must be corrected where it documents `msg["user"]`/`PARENT_VIEWER`
  (AP13).

## 9. Arbeitsplan AP24-AP30 — die Formulare wirklich bedienbar

### 9.1 Auslöser

Nach v0.3.0 (Q13, nur Personendaten im Kind-Formular) meldete der Nutzer: **im
Formular steht „Geburtsjahr", aber es lässt sich nichts eintragen**. Die Ursache
ist ein **Serialisierungsmuster**, nicht das Geburtsjahr allein:

> Der Frontend-`ha-form` rendert ein Formularfeld nach dem `type`-Schlüssel der
> Schema-Serialisierung. `ha-form-string`, `ha-form-integer`, `ha-form-float` und
> `ha-form-select` sind **echte Eingabefelder** -- ein Validator-Feld wie
> `str` oder `All(Coerce(int), Range(min=...))` wird also genauso bedienbar
> gerendert. **Nur `type: "constant"` wird als statischer Text** dargestellt
> (`ha-form-constant.ts` -> `<span class="label">`), und genau das erzeugt
> `probatio.Any("", probatio.Coerce(int))`: die Serialisierung liefert
> `{"type": "constant", "value": ""}` -- eine Beschriftung ohne Eingabefeld.
> Ist das Feld zusätzlich `Required` mit `default: ""`, blockiert der Frontend
> (`checkAllRequiredFields`) gar das **Absenden**.

**Die erste Fassung dieses Plans behauptete, HA rendere nur Selektoren als
Eingabefelder.** Das war falsch -- die Analyse des Formular-Audits hat es
widerlegt. Richtig ist: **das `Any("", Coerce(int))`-Muster** erzeugt statischen
Text, und es ist an vier Stellen im Einsatz.

| Datei | Feld | heute | wird |
|---|---|---|---|
| `flow_selectors.py` | `birth_year` | `probatio.Any("", Coerce(int))` -> **statischer Text** | `NumberSelector` |
| `flow_selectors.py` | `max_attempts`, `expiry_minutes`, `lockout_minutes` | `probatio.Any("", Coerce(int))` -> **statischer Text** | `NumberSelector` |
| `flow_selectors.py` | `task_ids` (Mehrfachauswahl) | `mode=SelectSelectorMode.DROPDOWN_MULTIPLE` | `DROPDOWN` + `multiple=True` |
| `flow_selectors.py` | `question`, `target`, `operands`, ... | `str` -> **bedienbar** | `TextSelector` ( Politur, optional ) |
| `flow_schemas.py` | `title` | `str` -> **bedienbar** | `TextSelector` ( Politur, optional ) |
| `flow_schemas.py` | `challenge_expiry_minutes`, `max_attempts`, ... | `All(Coerce(int), Range(min=...))` -> **bedienbar** | `NumberSelector` mit `min` **und** `max` ( Politur ) |
| `flow_schemas.py` | `color_palette` | `str` -> **bedienbar** | `TextSelector` ( Politur, optional ) |

**Zusätzlich gefunden (derselbe Audit):**

- **`SelectSelectorMode.DROPDOWN_MULTIPLE` existiert in Home Assistant nicht**
  (`helpers/selector.py`:1961-1965 kennt nur `LIST` und `DROPDOWN`). Der
  Aufruf warf einen `AttributeError` und **der komplette Regel-Subentry-Flow
  war tot** -- das Formular öffnete gar nicht. Der Test-Shim hatte den Wert
  selbst erfunden und den Fehler damit **versteckt** (Shim-Honesty, §5
  Regel 3). Behoben: `DROPDOWN` + `multiple=True`, und der Shim führt den
  erfundenen Wert nicht mehr.
- **`task_ids` war beim Bearbeiten nicht speicherbar**: der Wert kam als
  kommagetrennter String, Core verlangt bei `multiple=True` aber eine Liste.
- **Fehler ohne `base`-Feld wurden nicht angezeigt** (`task_id`, `rule_id` --
  Felder, die es seit Q12 nicht mehr gibt): der Nutzer sah gar nichts.
- **Kein einziger `data_description`-Block** in beiden Sprachdateien: kein Feld
  hat einen Hilfetext.
- **Das Konto-Dropdown listete auch die Eltern-Admin-Konten** -- das realistischste
  Fehlbedienen des Formulars (ein Kind hiesse dann "Admin").
- **Alle Formularfehler waren rohe Python-Fehlermeldungen** (englisch, technisch)
  statt übersetzter Keys.

### 9.2 Die Arbeitspakete

| AP | Inhalt | Dateien | Risiko |
|----|--------|---------|--------|
| **AP24** | **Alle Formularfelder werden echte HA-Selektoren.** Jedes Feld bekommt den Selektor, der zu ihm passt: `TextSelector` für Text, `NumberSelector` für Zahlen (mit `min`/`max`/`step`/`mode=BOX`), `SelectSelector` für die Auswahlen. Die Zahlenfelder bekommen ihre Grenzen aus den Validatoren der Logik (`MIN_MAX_ATTEMPTS`, `MIN_EXPIRY_MINUTES`, `MIN_LOCKOUT_MINUTES`, `MIN_HISTORY_DAYS`, `MIN_BIRTH_YEAR`, `MAX_BIRTH_YEAR`), damit das Formular schon vor dem Speichern prüft. | `flow_schemas.py`, `flow_selectors.py`, `tests/ha/selector_shim.py` | Ein Selektor validiert den Wert beim Absenden; ein leeres Pflichtfeld (z.B. `birth_year`) muss der Flow als **Formularfehler** melden, nicht als kaputten Entry |
| **AP25** | **Das Geburtsjahr wird im Formular geprüft.** Der Flow berechnet die Klasse schon beim Absenden (`class_for_birth_year`) und meldet ein unbrauchbares Geburtsjahr **im Formular** („das wäre Klasse 15, das geht nicht") statt erst beim Speichern. Das Geburtsjahr bekommt zusätzlich einen Hilfetext, der die Regel nennt (Schuljahresbeginn 1. August, Einschulung mit 6). | `config_flow.py`, `flow_selectors.py`, `translations/{en,de}.json` | Die Meldung muss lesbar sein und die Klasse nennen |
| **AP26** | **Die abgeleitete Klasse ist überall sichtbar.** Die Karte zeigt sie (v0.3.0), jetzt auch: die Subentry-Liste (der Titel des Kind-Subentries), die Entität `sensor.status` (Attribut `grade`, schon da) und die Elternansicht. Ein Kind, dessen Klasse aus dem Geburtsjahr kommt, ist damit überall ablesbar, ohne das Formular zu öffnen. | `config_flow.py`, `ws_payload_filter.py`, `translations/*` | Der Subentry-Titel ist der Name; die Klasse kommt daneben in die Übersetzung |
| **AP27** | **Ein Kind anlegen ohne Formular-Fehler:** Der Account-Dropdown muss ein **Pflichtfeld** sein (heute ist er `Required` mit Default `""`), und ein leeres Konto darf nicht zu einem Kind ohne Konto führen. Der Flow meldet „bitte ein Konto wählen". | `config_flow.py`, `flow_selectors.py` | Ein Kind ohne Konto kann sich nicht anmelden -- das soll nicht stillschweigend passieren |
| **AP28** | **Formular-Audit als Test.** Ein Test liest alle Schemata der Integration und prüft, dass **jedes** Feld einen Selektor trägt (kein Validator, kein `str`) -- damit der Grundsatzfehler von v0.3.0 nicht zurückkommt. Der Test nennt das Selektor-Muster der Core-Referenz (`components/anglian_water/config_flow.py`). | `tests/ha/test_flow_selectors.py`, `tests/ha/selector_shim.py` | Der Shim muss die benutzten Selektoren vollständig spiegeln |
| **AP29** | **Fehlermeldungen lesbar.** Alle Formularfehler (leerer Titel, unbekanntes Konto, unbrauchbares Geburtsjahr, unbekannte Schulart) kommen als übersetzter Text im Feld, nicht als roher Python-Fehler. | `translations/{en,de}.json`, `config_flow.py` | Die Fehlertexte gehören in `config.error` |
| **AP30** | **Doku und Release.** README, `docs/STATUS.md`, `docs/config_ui.md` beschreiben die bedienbaren Formulare; Release **v0.3.1** mit den AP24-AP29. | `README.md`, `docs/*` | — |

### 9.3 Konventionen für die Umsetzung

- **Ein AP pro Subagent, nacheinander** (kein Parallel-Arbeitskonflikt auf denselben Dateien).
- `pytest -q tests`, `ruff check custom_components tests` und
  `mypy --strict custom_components/lerntausch/logic` müssen nach **jedem** AP grün sein.
- Python-Dateien ≤ 400 Zeilen, TS-Dateien ≤ 500 Zeilen.
- Docstring-Summary auf der **zweiten** Zeile (ruff D213).
- Der Shim (`tests/ha/selector_shim.py`) spiegelt **Core** (`helpers/selector.py`),
  er darf den Fehler nicht verstecken.

### 9.4 Reihenfolge

```
AP24 (Selektoren)  ->  AP25 (Geburtsjahr-Prüfung)  ->  AP27 (Konto Pflicht)
       ->  AP26 (Klasse sichtbar)  ->  AP28 (Audit-Test)  ->  AP29 (Fehlertexte)
       ->  AP30 (Doku + Release v0.3.1)
```

AP24 ist die Voraussetzung für alles andere: ohne echte Selektoren ist kein
Formular bedienbar. AP28 ist die Absicherung, dass AP24 nicht wieder
verloren geht.

## 10. Arbeitsplan AP31-AP42 — die Bestandsaufnahme (2026-12-07)

Eine Bestandsaufnahme über das ganze Repository (fünf Analyseläufe: Formulare,
Frontend, Fachlogik, Rechte/Sicherheit, Tests/CI/Doku) hat Befunde ergeben, die
über die Bedienbarkeit hinausgehen. Drei davon waren **sofort** kaputt und sind
bereits behoben (Commit `40050ee`):

| Befund | Wirkung | Stand |
|---|---|---|
| **WS-Handler-Parameter vertauscht** (Core ruft `func(hass, connection, msg)`, LernTausch hatte `(hass, msg, connection)`) | Die **gesamte** WebSocket-API wäre in echtem HA tot: die Connection landete im `msg`, `connection.user` wurde `None`, jeder Befehl endete als *unauthorized*. | ✅ behoben + Test |
| **`user.active` gibt es in Core nicht** (es heißt `is_active`) | Der Rechte-Gate warf einen `AttributeError` -- für **alle** Benutzer. | ✅ behoben |
| **Alte Dokumente nicht ladbar** (`birth_year`/`school_type` Pflicht) | Ein Upgrade von v0.2.x ließ den Config-Entry **nicht aufsetzen**. | ✅ behoben |
| **`challenge_id` doppelt vergeben** (Index = Anzahl statt höchster Index) | Nach dem Pruning ein doppelter Id -> `validate_state` schlug fehl -> der State war **nicht mehr ladbar**. | ✅ behoben |

Der Shim hatte den Signaturfehler verdeckt (er rief die Handler in der
LernTausch-Reihenfolge auf). Der Shim-Decorator gibt jetzt wie Core die
**Funktion** zurück, die Metadaten hängen daran.

### 10.1 Die offenen Arbeitspakete

| AP | Inhalt | Befunde | Aufwand |
|----|--------|---------|---------|
| **AP31** | **Rechte im Service-Pfad.** Ein angemeldeter Benutzer darf **jeden** Service aufrufen (Core prüft dort nichts). Ein Kind kann heute `reset_lockout` (eigene Sperre lösen), `set_child_grade` (Klasse selbst setzen -> leichtere Aufgaben), `offer_challenge` (Aufgaben mit `seed` wählen) und `submit_answer` (**fremde** Challenges beantworten). Die Service-Handler prüfen die Rolle über `context.user_id` -> `resolve_viewer` -> `require_role`; `submit_answer` bekommt den Besitzer-Check. `now`/`seed` werden nur im Systemkontext akzeptiert (sonst umgeht ein Kind Ablauffrist und Sperre und kann mit einem `now` in der Zukunft die **gesamte Ergebnis-Historie** löschen). `link_child` prüft die Eindeutigkeit **vor** dem Schreiben und rollt bei einem Fehler zurück. | F3, F5, F4, P3-20 | M |
| **AP32** | **Das WS-Protokoll stimmt nicht mit der Doku überein.** Core validiert jede Nachricht mit `PREVENT_EXTRA` -- die in `docs/ws_api.md` dokumentierten Felder (`now`, `config_entry_id`) werden **abgelehnt**. `config_entry_id` kommt in die Schemata (optional), `now`/`seed` fliegen aus dem Wire-Protokoll, `require_role` steht als erste Zeile in **jedem** Handler (fail-closed), und der Viewer wird gegen **denselben** Entry aufgelöst, den der Befehl bearbeitet (heute: gegen den Singleton -- bei zwei Entries ist die WS-API komplett kaputt). | F6, F10, F16 | M |
| **AP33** | **Privilegien und Budgets werden im Betrieb nie erreicht** -- das Kernversprechen der App. Der Aufgaben-Pool besteht ausschliesslich aus *zufällig generierten* Mathe-Aufgaben, deren Ids nie mit den `task_ids` einer Regel zusammenfallen: das Privileg wird nie freigeschaltet, und `max_attempts`/`expiry_minutes`/`lockout_minutes` aus Regel **und** Options sind wirkungslos (es greifen immer die `const.py`-Defaults). Der Pool wird aus `state.tasks` (die konfigurierten Aufgaben) **plus** Generator gebildet; eine von Hand angelegte Aufgabe bekommt ein eigenes `grade`-Feld (statt der Ids-Konvention), und die Task-Payload wird **beim Speichern** validiert, nicht erst beim Antworten. | P1-1, P2-9, P3-17 | M |
| **AP34** | **Die eingestellten Budgets wirken.** `history_max_days` wird validiert, gespeichert und dann ignoriert (die Historie nutzt die Konstante). Der Ablauf-Auto-Miss wird verworfen und als "already resolved" gemeldet. Eine abgelaufene Challenge bleibt unbegrenzt in der Phase "offered" (die Karte sagt "Aufgabe wartet", während sie tot ist). Die Phase `UNLOCKED` hängt an der Historie statt am Kind -- nach dem Pruning verliert das Kind den Status, obwohl es das Privileg hat. | P2-7, P2-4, P2-5, P3-14 | S |
| **AP35** | **Kein Datenleck zwischen Geschwistern.** Entity-Attribute sind für **jeden** Benutzer sichtbar: ein Kind sieht Name, Klasse, Schulart, Versuche und Sperrzeitpunkt des Geschwisters (das betrifft die in v0.3.0 ergänzten Felder `grade`/`school_type` direkt). Die Kind-Notifikationen gehen an **alle** `notify.*`-Dienste (das Tablet der Kinder bekommt die Notiz des Geschwisters). Die Approver-Notizen (Ergebnis, Sperre, Reparatur) liegen in `persistent_notification`, das **jedes** Konto lesen darf. Der Kind-View ist zu eng, sodass die Karte auf die sichtbaren Entity-Attribute ausweicht und Multiple-Choice-Optionen gar nicht anzeigen kann. | F7, F8, F9, F14 | M |
| **AP36** | **Die Elternrechte sind das, was Q6 versprochen hat.** `set_approvers` wird nirgends aufgerufen -- die Approver-Liste ist toter Code, real wirkt nur `is_admin`. Ein zweites Elternteil-Konto ohne Admin-Rechte kommt nicht in die Karte. Die Liste wird in den Einstellungen des Eintrags bedienbar; der Fallback "Kind ohne Konto" wird eine klare Meldung statt eines stillen Scheiterns. | F13, F12 | M |
| **AP37** | **Aufgaben-Inhalte, die ein Kind ab Klasse 5 braucht.** Die Schwierigkeitskurve folgt nicht dem Lehrplan (das kleine 1x1 wird erst in Klasse 10 erreicht, Division erst ab Klasse 7; Klasse 12 bekommt `28+28`, `42-42`). Es fehlen Dezimalzahlen, Brüche, negative Zahlen, Terme, Prozent und Sachaufgaben. Für `mc` und `vocab` gibt es **keinen** Generator (jede solche Aufgabe muss heute von Hand getippt werden). Eine Einheit oder ein deutscher Tausenderpunkt ("1.234,56") bricht die Abgabe mit einem rohen `ValueError` ab; zwei normalisierte MC-Optionen werden falsch bewertet. | P2-10, P2-13, P2-11, P2-12 | L |
| **AP38** | ✅ **Sperren und Punkte.** Der Punktestand steht jetzt **am Kind** (`Child.streak`, `Child.lockout_count`): zwei richtige Antworten in Folge heben die Klasse, zwei falsche senken sie, ein gemischtes Paar lässt sie stehen — und der Stand überlebt das Pruning des Ergebnisverlaufs. Die **Sperre wächst** mit jedem Streich (verdoppelt, gedeckelt bei einem Tag), das Eltern-Reset setzt auch die Striche zurück. Der **Auto-Miss ist neutral** (das Kind war in der Schule). Die Zuordnung akzeptiert **eine Klassenstufe Abstand**, damit die konfigurierten Aufgaben — und damit die Privilegien — erreichbar bleiben. | P2-6, P3-18, P2-8 | ✅ |
| **AP39** | **Zustandshygiene.** Das Abonnement-Register wächst unbegrenzt (geschlossene Sockets und veraltete Viewer-Snapshots bleiben), wiederholtes `subscribe_state` dupliziert den Eintrag. Generierte Aufgaben sammeln sich dauerhaft im gespeicherten Dokument (bis ~1900 Aufgaben je Klasse). | F11, P3-16, P3-15 | S |
| **AP40** | **Die Challenge-Id ist opak.** `ch-{kind}-{task_id}-{index}` steckt die `task_id` in die Id, und die `task_id` einer Matheaufgabe ist der Rechenausdruck ("math:g3:7-3") -- die Formel steht damit im Payload. Die Id wird auf einen Hash umgestellt, und die Invariante "eine `task_id` kodiert nie die Antwort" wird als Test festgeschrieben (die freie `task_id` im Config-Flow darf sie nicht verletzen). | F15 | M |
| **AP41** | **Die Karte ehrlich machen.** Die PIN ist ein reines Render-Gate und schützt nichts (sie steht im Dashboard-YAML im Klartext) -- das Label sagt das ("nur Anzeigeschutz"), und der State wird erst nach dem Unlock geladen. Der tote Code (`sanitize_task_payload`, `ANSWER_FIELDS`) und der alte `PIN_KEY`-Dokumentationssatz werden aufgeräumt. | F17, F19, F18 | S |
| **AP42** | **Aufräumen und Doku.** `config_flow.py` (554 Zeilen), `services.py` (529) und `notify_helper.py` (451) liegen über der 400-Zeilen-Grenze des Repos und werden geteilt. `docs/ws_api.md` beschreibt ein Protokoll, das es so nicht gibt (AP32 korrigiert das), `docs/config_ui.md` und `README.md` beschreiben die Kind-Konfiguration. Ein Test prüft die **Versionskette** (manifest ↔ const ↔ pyproject ↔ frontend), damit ein Release nie wieder an einem vergessenen Marker scheitert. | F20, Zeilengrenzen, Doku | M |

### 10.2 Reihenfolge

```
AP31 (Service-Rechte)  ->  AP32 (WS-Protokoll)  ->  AP36 (Elternrechte)
       ->  AP33 (Privilegien werden erreicht)  ->  AP34 (Budgets wirken)
       ->  AP35 (kein Geschwisterleck)  ->  AP40 (opake Challenge-Id)
       ->  AP38 (Sperren und Punkte)  ->  AP37 (Aufgaben-Inhalte)
       ->  AP39 (Zustandshygiene)  ->  AP41 (Karte ehrlich)  ->  AP42 (Aufräumen)
```

**AP31 und AP32 zuerst**: ohne sie ist die App nicht benutzbar (die Karten-
Interaktion und die Rechtegrenze). **AP33** folgt direkt: ohne den Aufgaben-Pool
aus den konfigurierten Aufgaben wird das Privileg nie freigeschaltet -- das ist
der Kern des Produkts. **AP35** ist sicherheitsrelevant (Geschwister sehen
einander Klasse und Sperre).

## 11. Arbeitsplan AP43-AP46 -- der Formular-Audit (2026-12-07)

Der Audit der Konfigurations-Oberfläche (§9.1 hat die Auslöser korrigiert) hat
weitere Befunde ergeben, die in AP24-AP30 noch nicht standen.

| AP | Inhalt | Befunde | Aufwand |
|----|--------|---------|---------|
| **AP43** | **Die Formularfehler werden übersetzte Keys.** Heute landen rohe Python-Fehlermeldungen im UI ("child: an account is required -- the name comes with it", "school: a child born in 2019 would be in class 7, which is above the highest class (12)"). Die Fehler werden auf stabile Keys umgestellt (`errors={"base": "account_required"}`) und in `translations/{en,de}.json` unter `config_subentries.<typ>.error.<key>` hinterlegt. Fehler **ohne** `base`-Feld (`task_id`, `rule_id` -- Felder, die es seit Q13 nicht mehr gibt) werden nie angezeigt; sie gehören auf `base`. | P2-1, P2-2 | M |
| **AP44** | **Jedes Feld bekommt einen Hilfetext.** In **keiner** der beiden Sprachdateien existiert ein `data_description`-Block -- kein Feld hat eine Erklärung. Besonders nötig: `birth_year` ("Einschulung mit 6, Schuljahr ab 1. August -- daraus wird die Klassenstufe berechnet"), `operands` ("kommagetrennt"), `correct` ("Index oder Text, 0-basiert"), `color_palette` ("Hex-Farben, kommagetrennt"), `expiry_minutes` ("was nach dem Ablauf passiert"). | P2-3, P2-4 | M |
| **AP45** | **Das Konto-Dropdown zeigt keine Elternkonten.** `hass.auth.async_get_users()` liefert **alle** Benutzer, auch die Admin-Konten der Eltern. Weil der Name daraus abgeleitet wird, hieße ein so verknüpftes Kind "Admin" -- und ein Elternteil kann sich versehentlich selbst als Kind anmelden. Die Konten der Eltern werden im Label kenntlich gemacht ("Ada (Elternkonto)") und im Flow abgelehnt. | P2-8 | M |
| **AP46** | **Das Aufgabenformular zeigt nur die Felder der gewählten Art.** Heute sieht man nach der Wahl "Mathematik" auch "Antwortmöglichkeiten", "Richtige Option", "Wort (Vokabel)" und "Akzeptierte Antworten". Core unterstützt **bedingte Sichtbarkeit** über `visible=` auf `homeassistant.data_entry_flow.Required/Optional` (`data_entry_flow.py`:64-101, `helpers/field_visibility.py`, Frontend `ha-form/conditions.ts`); die Marker werden darauf umgestellt. | P2-10 | M |

Kleine Begleitarbeiten aus demselben Audit (in AP43-AP46 hinein):

- `en.json` enthält noch deutsche Reste in Klammern ("Task (Aufgabe)", "Rule (Regel)",
  "Grade (Klassenstufe)", "Challenge (Herausforderung)", "Answer (Antwort)").
- `de.json` nennt den Zufallsgenerator "PRNG".
- Die `abort`-Texte der Subentry-Flows fehlen (`config_subentries.<typ>.abort.reconfigure_successful`).
- Die toten Strings `config.step.reconfigure.data.children` und der ungenutzte Code
  (`_GRADE_FIELD`, `_OPTIONAL_INT_FIELD`, `entry_children`, `CHILDREN_KEY`) werden entfernt.
- Das `title`-Feld ist mit "LernTausch" vorbelegt, obwohl es das einzige Eingabefeld
  des Setup-Formulars ist.
- Eine Regel ist ohne Aufgabe nicht anlegbar (`task_ids` ist `Required`) -- das Formular
  sagt dem Nutzer nicht, dass er zuerst Aufgaben anlegen muss.

## 12. Arbeitsplan AP47-AP50 -- die Dashboard-Karte (2026-12-07)

Der Audit der Frontend-Schicht hat drei Befunde gefunden, die die Karte -- die
**Hauptoberflaeche fuer das Kind** -- praktisch unbrauchbar machen.

| AP | Inhalt | Befunde | Aufwand |
|----|--------|---------|---------|
| **AP47** | **Die Karte zeigt die falschen Kind-Daten (Cross-Child-Leak).** Die Kind-ID wird aus dem **Konfigurationswert** oder dem geratenen `state.viewer` genommen; `state.viewer` existiert aber **nur in der Kind-Sicht** (`filter_payload`). Beim Eltern-Viewer ist es `undefined` -> die Challenge wird **gar nicht angezeigt**, obwohl `state.challenges` sie enthaelt (die Karte sagt "keine offene Aufgabe", waehrend das Kind eine offene hat). Und `_canOffer = Array.isArray(state.children)` ist fuer Eltern immer `true`, sobald *irgendein* Kind existiert -- der "Aufgabe stellen"-Button erscheint also auch fuer ein Kind, das es gar nicht gibt. Die Kind-ID wird **aus der Autoritaet** abgeleitet (`state.viewer` zuerst, dann die Konfiguration), und das Angebot-Button-Zurueck haengt an der Rolle, nicht an der Existenz. | B1 | S |
| **AP48** | **Die Kind-Auswahl ist ein Freitextfeld -- der Widerspruch zu Q12/Q13.** Die Karte verlangt `child_id` als getippte ID (`anna-mustermann`), obwohl das Projekt gerade **alle** manuellen IDs aus den Formularen entfernt hat. Der Slug kennt der Nutzer nicht. Die Auswahl wird eine **Entity-Auswahl** auf die eigenen Status-Sensoren (`sensor.<name>_status`), also eine Liste der echten Kindernamen; `getStubConfig` fuellt nur bei **genau einem** Kind automatisch. | B2 | M |
| **AP49** | **Die Karte findet ihr Kind nicht zuverlaessig.** `_resolveChild()` sucht ueber die **Geraete**-Registry statt ueber die Entity, und `hass.devices`/`hass.entities` sind im Frontend `null`, bis die Registries geladen sind. Dann ist `detectChildId()` `undefined`, `getStubConfig()` liefert `{}`, `setConfig` **wirft** -- und der Nutzer sieht eine **Error-Card** statt einer nutzbaren Karte. Das ist ein Race, der beim Oeffnen des Dashboards regelmaessig zuschlaegt. Die Aufloesung geht ueber den bekannten Entity-Namen bzw. die Entity-Auswahl aus AP48, nicht ueber Registry-Indizes. | B3 | M |
| **AP50** | **Die Karte ist bedienbar und ehrlich.** Der Render schreibt per `innerHTML` das **ganze** Shadow-DOM neu -- beim Tippen im Antwortfeld verlieren Eingabefeld und Cursor ihre Position (auf dem Tablet sehr spuerbar). Die Buttons sind mit ~38 px zu klein fuer Touch (WCAG empfiehlt 44 px), das Antwortfeld hat kein `inputmode="numeric"`, und das Richtig/Falsch-Ergebnis hat kein `role="status"`/`aria-live` -- ein Screenreader meldet es nicht. Dazu: der PIN-Schluessel nutzt die *geratene* statt der *konfigurierte* Kind-ID (der Unlock wird unter einem anderen Key gespeichert, als er gelesen wird -- der PIN wird nach jedem Reload erneut gefragt), die Schulart-Labels sind nur auf Deutsch vorhanden, und die Karten-Beschreibung im Picker ist hart englisch verdrahtet. | B6, B7, B8, B5, B13 | M |

Ergänzend aus demselben Audit, kleiner und mit aufgenommen:

- **AP51 -- Multiple Choice ist fuer ein Kind nicht beantwortbar.** Die Kind-Sicht
  (`child_open_challenge`) liefert **keine** `options`, `check_mc` verlangt aber einen
  Optionsindex oder -text. Die Karte faellt auf den Text-Input zurueck, und bei
  `correct` als Index kann das nie stimmen. Die Optionen gehoeren in die Kind-Sicht
  -- **ohne** `correct`, sonst waere es die Antwort. Das ist die Backend-Haelfte von
  B1 und gehoert zu AP35 (Kind-View) mit.
- **AP52 -- Die Karte spricht nur Deutsch und Englisch.** `hass.localize` bzw. die
  Backend-Uebersetzungen werden nicht genutzt; ein HA-Frontend auf Franzoesisch zeigt
  die Karte auf Englisch. Der Plan (AP19) verlangt "translations via `hass.localize`"
  ausdruecklich -- das ist nicht umgesetzt.
- **AP53 -- Das Frontend hat keinen Test-Runner.** Die ~500 Zeilen TS-Logik in
  `card-model.ts` (`stringsFor`, `escapeHtml`, `formatTime`, `schoolTypeLabel`,
  `detectChildId`) sind rein funktional und perfekt unit-testbar, werden aber nur
  per **Substring-Suche im gebauten JS** geprueft (`tests/ha/test_frontend_card.py`).
  Der B1-Leak, ein `escapeHtml`-Fehler oder ein fehlender String-Key fallen dadurch
  nie auf. `frontend/package.json` bekommt einen Test-Runner (`vitest`), `npm test`
  kommt in die CI neben `npm run check`.

### 12.1 Reihenfolge

```
AP47 (Cross-Child-Leak)  ->  AP48 (Kind-Auswahl)  ->  AP49 (Kind-Aufloesung)
       ->  AP50 (Bedienbarkeit)  ->  AP51 (MC-Optionen, mit AP35)
       ->  AP52 (Sprache)  ->  AP53 (Frontend-Tests)
```

**AP47 zuerst**: ein Kind, das die Daten eines anderen Kindes sieht oder seine
eigene Challenge nicht sieht, ist ein Datenleck und ein Totalausfall zugleich.
**AP48 und AP49 zusammen** machen die Karte ueberhaupt bedienbar (die ID ist ein
Slug, den der Nutzer nicht kennt).

### 12.2 Erledigt

| AP | Stand |
|----|-------|
| AP43 | ✅ `flow_errors.py` mit stabilen Schluesseln je Scope, der generische Fallback (`invalid_child` usw.) verhindert, dass je eine interne Meldung ins UI durchrutscht; 26 Fehler-Keys in DE und EN |
| AP44 | ✅ `data_description` fuer die Felder, die eine Erklaerung brauchen (Geburtsjahr, Klasse, Operanden, Optionen, richtige Option, akzeptierte Antworten, Budgets, Palette, Konto, Schulart) in DE und EN |
| AP45 | ✅ Das Konto-Dropdown markiert Elternkonten ("Ada (Elternkonto)"), und der Child-Flow **lehnt** ein Elternkonto ab (`is_parent_account`) |
| AP46 | ✅ Das Aufgabenformular zeigt nur die Felder der gewaehlten Art (Core's `data_entry_flow.Required`/`Optional` mit `visible=`); der Shim kennt `homeassistant.data_entry_flow` mit derselben `visible`-Semantik |
| AP47 | ✅ Die Kind-ID kommt aus der Autoritaet (`state.viewer` zuerst), das Angebot-Button-Flag haengt an Rolle **und** Existenz; 15 echte vitest-Tests in `frontend/src/card-state.test.ts` |
| AP48 | ✅ Der Karten-Editor waehlt das Kind aus einem **Entity-Dropdown** auf die eigenen Status-Sensoren; die Zuordnung laeuft ueber die Entity-Registry (das Kind-Device traegt den Identifier `(lerntausch, child_id)` -- exakt, kein Raten), dann ueber den View, dann die Alt-Konfiguration. `getStubConfig` fuellt nur bei genau einem Kind |
| AP49 | ✅ `setConfig` wirft nur noch bei kaputter Konfiguration, nie weil das Kind noch nicht gefunden wurde (das war ein Race: `hass.devices`/`hass.entities` sind im Frontend `null`, bis die Registries geladen sind -- es zeigte die Error-Card statt einer nutzbaren Karte) |
| AP50 | ✅ Der Render-Key enthaelt den Entwurf nicht mehr (der Fokus bleibt beim Tippen erhalten), Buttons und Felder sind 44px, das Antwortfeld hat `inputmode="numeric"`, das Ergebnis `role="status"`/`aria-live`, der PIN-Schluessel nutzt nur die konfigurierte Kind-ID, die Schulart-Labels haben zwei Sprachbaume. 64 vitest-Tests in 5 Dateien |
| AP35 | ✅ Personendaten nur noch im rechtsgefilterten View, MC-Optionen in der Kind-Sicht (ohne `correct`), generischer Approver-Text, je Kind ein eigenes Notify-Ziel |
| AP36 | ✅ Die Approver-Konten liegen in `entry.options['approvers']`, der Options-Dialog bietet sie als Mehrfachauswahl (nur Nicht-Kind-Konten), ein Kind-Konto wird abgelehnt, der Coordinator uebernimmt die Liste beim Setup und beim Reload, und die Rechte-Reihenfolge ist fail-safe (Admin -> Elternteil, Kind-Verknuepfung -> Kind, dann Approver-Liste) |
| AP37 | ✅ Die Stufen folgen dem deutschen Lehrplan (* ab Klasse 3, / ab Klasse 4), `MathDifficulty` kennt `negatives`/`decimals`/`percent`, die Subtraktion darf ab Klasse 8 negativ enden; ein geschriebener Antwortwert wird mit Dezimalkomma, Tausenderpunkt und Einheit gelesen, `nan`/`inf` werden abgelehnt, MC-Optionen, die sich nur in der Schreibweise unterscheiden, machen die Aufgabe nicht mehr mehrdeutig |
| AP39 | ✅ Das Abonnement-Register verwirft geschlossene Connections und registriert dieselbe Connection nicht zweimal (`ws_subscriptions.py`) |
| AP40 | ✅ Die Challenge-Id ist ein SHA-256-Digest (`logic/challenge_ids.py`); die Invariante "eine `task_id` kodiert nie die Antwort" ist als Test festgeschrieben |
| AP42 | ✅ Alle Produktionsmodule liegen unter der 400-Zeilen-Grenze: `config_flow.py` 559 -> 188, `flow_selectors.py` 406 -> 364, `websocket_api.py` 403 -> 354, `coordinator.py` 430 -> 334 (die Teile liegen jetzt in `flow_subentries.py`, `flow_task_rule.py`, `flow_accounts.py`, `ws_subscriptions.py`, `coordinator_config.py`) |
| AP41 | ✅ Die PIN war ein reines Render-Gate: die Karte las den Zustand immer, das Gate verblieb nur die Anzeige (ein Kind sah alles in den Entwicklerwerkzeugen). Jetzt liest die Karte **erst nach dem Unlock**; das Label sagt ehrlich "PIN (nur Anzeigeschutz)" |
| AP52 | ✅ Die Karten-Texte liegen in den Backend-Uebersetzungen (`selector.card.options.*`, 24 Keys in DE und EN) und werden ueber `hass.loadBackendTranslation('selector', 'lerntausch')` geladen -- asynchron, mit dem eingebauten Baum als Rueckfall. Der Agent hat das **echte Core-Schema** nachgebaut und validiert: "hassfest would pass" |
| AP53 | ✅ `vitest` laeuft in der CI neben `npm run check`; 81 Tests in 6 Dateien (echte Ausfuehrung statt Substring-Greps) |

## 13. Arbeitsplan AP54-AP63 -- die Produktluecken (2026-12-09)

Der Nutzer hat nach v0.4.0 die Stellen benannt, die der Plan zwar beruehrt, aber
nie zu Ende entschieden hat: Eltern, Benachrichtigungen, Aufgabenkatalog,
Whitelist/Blacklist, Eltern-Bestaetigung und die Entitaets-/Praemien-Anbindung.
Dieser Abschnitt entscheidet sie und schneidet die Arbeitspakete.

### 13.1 Entscheidungen

| Q | Frage | Entscheidung | Folge |
|---|-------|--------------|-------|
| Q14 | Was ist ein Elternteil? | **Ein Home-Assistant-Konto mit `is_admin` oder ein Konto aus `entry.options["approvers"]`** -- kein neuer Kontotyp. Fuer Benachrichtigungen und eigene Ansicht bekommt jedes Elternteil optional einen **`parent`-Subentry** (Konto + Notify-Ziel + Schalter). | Die Rechte-Reihenfolge bleibt Admin -> Eltern, Kind-Link -> Kind, dann Approver. Ein `parent`-Subentry ist Komfort, keine zweite Rechtequelle. |
| Q15 | Wer wird wann benachrichtigt? | **Ereignis x Empfaenger, pro Eintrag konfigurierbar.** Ereignisse: `offer` (Aufgabe gestellt), `pending` (Erinnerung), `answered` (richtig/falsch), `approval` (Elternteil muss bestaetigen), `expired`, `lockout`. Empfaenger: Kind (eigenes Ziel), Eltern (eigenes Ziel, sonst generische persistent_notification). **Ruhezeiten** pro Kind/Elternteil. | Ein Kind ohne Ziel bekommt keine Notiz; geteilte Dienste bleiben verboten (AP35/F8). Die Matrix ist eine Options-Seite, keine Freitext-Regel. |
| Q16 | Woher kommen Aufgaben? | **Eingebauter Katalog** in `logic/catalog.py`, gruppiert nach **Fach/Thema, Klassenstufe und Schulart**, plus die vorhandenen Generatoren. Der Katalog **seeds** nur: importierte Aufgaben werden normale Task-Subentries. | Ein Import-Dialog filtert nach Fach, Klasse und Schulart und legt die gewaehlten Aufgaben als Subentries an. IDs bleiben stabile Slugs, keine Antwort in der ID (AP40). |
| Q17 | Blacklist oder Whitelist? | **Beides, mit klarer Reihenfolge:** eine nicht-leere **Whitelist** (`allowed_topics`/`allowed_task_ids`) beschraenkt zuerst, danach entfernt die **Blacklist** (`blocked_topics`/`blocked_task_ids`). Beide Listen sind Dropdowns. | Der Selektor wendet die Filter **vor** der Aufgabenwahl an; eine Aufgabe, die beide Listen passiert, ist erlaubt. Kein Freitext, keine geratenen IDs. |
| Q18 | Muss ein Elternteil die erfolgreiche Aufgabe bestaetigen? | **Ja, standardmaessig.** Eine richtige Antwort geht in `awaiting_approval`, erst `approve` macht daraus `granted`. Pro Regel ist `require_approval: false` (Auto-Freigabe, z. B. Uebungsaufgaben) ausdruecklich waehlbar. | Der Lebenszyklus bekommt `answered -> awaiting_approval -> granted|denied`. `deny` schliesst die Challenge ohne Freigabe, die Antwort bleibt als Ergebnis mit `approved=False` erhalten. |
| Q19 | Was passiert bei Erfolg, welche Entitaet wird angesteuert? | **Eine Praemie ist eine Entitaets-Aktion.** Neues Modell `Reward`: `privilege`, `entity_id`, `action` (turn_on/turn_off/set_value/select_option/scene_turn_on/script_turn_on), optional `value` und `revert_action`. Die Aktion laeuft **erst nach der Eltern-Freigabe**. | Die Aktion wird ueber `hass.services.async_call` mit der Entitaet als Ziel ausgefuehrt; bei `deny`/`expired` passiert nichts, optional laeuft `revert_action`. Die Entitaet wird per `EntitySelector` gewaehlt, die Aktion per Dropdown (Q12). |
| Q20 | Was loest eine Aufgabe aus, und wie haengt ChoreOps daran? | **ChoreOps ist das Gegenueber, angebunden ueber seine oeffentliche Oberflaeche (Services + Entitaeten), ohne Import.** ChoreOps (`ccpk1/ChoreOps`, Domain `choreops`, ab 1.6.0) ist der offizielle Nachfolger von KidsChores; KidsChores wird nicht mehr angebunden. ChoreOps feuert **keine** HA-Bus-Events fuer Belohnungen (nur interne Dispatcher-Signale) und hat keine WebSocket-API; das verlaessliche Signal ist der **Belohnungs-Status-Sensor** je Kind und Belohnung (`locked`/`available`/`requested`/`approved`). Wechselt er auf `requested`, stellt LernTausch die Aufgabe; nach der Eltern-Freigabe ruft LernTausch `choreops.approve_reward`, bei Ablehnung/Ablauf `choreops.disapprove_reward`. Daneben bleibt `lerntausch.request_reward` (Kind-Entitaet, Privileg, Grund) mit den Events `lerntausch_reward_granted`/`lerntausch_reward_denied` als allgemeiner Vertrag fuer Automationen. | Der statische `choreops_adapter` (AP09) bleibt Importpfad; die Live-Anbindung ist eine **Zuordnung** (Kind <-> ChoreOps-Nutzer, Privileg <-> ChoreOps-Belohnung, Elternteil <-> ChoreOps-Approver) plus Service-Aufrufe. Weil ChoreOps-Services **Namen** statt IDs nehmen (`user_name`, `reward_name`, `approver_name`), werden die Namen aus den ChoreOps-Entitaeten als Dropdown angeboten (Q12) und bei jedem Aufruf gegen den aktuellen Stand geprueft. "30 min Bildschirmzeit" ist damit: Kind loest die Belohnung in ChoreOps ein -> Lernaufgabe -> Freigabe -> `approve_reward` (Punkte werden in ChoreOps abgebucht) -> Entitaets-Aktion (AP60). |

### 13.2 Die Arbeitspakete

| AP | Inhalt | Dateien | Aufwand |
|----|--------|---------|---------|
| **AP54** | ✅ **Das Notify-Ziel ist ein Dropdown.** Das Freitextfeld im Kind-Formular ist ersetzt: die Optionen sind die real registrierten notify-Dienste, `persistent_notification` und der Entity-Dienst `send_message` werden nicht angeboten. Ein gespeichertes Ziel bleibt waehlbar, auch wenn sein Dienst verschwunden ist. | `flow_notify.py`, `flow_selectors.py`, `flow_subentries.py`, `translations/*` | ✅ |
| **AP55** | ✅ **Eltern-Subentry und Eltern-Ziele.** A `parent`-Subentry (account + own notify target + the two switches `notify_enabled`/`own_view`) makes a parent visible and reachable; the account is the `unique_id`, the account dropdown is the Options dialog's approver list **minus** the child accounts, a child account is still refused with the key `parent_is_child`. The **approver list stays the only rights source** -- the subentry grants nothing. The coordinator keeps `parents` and `parent_targets` and reports `parent_account_is_child` / `parent_without_parent_rights` / `parent_subentry_unreadable` as `repair_issues`. 28 new tests. | `flow_parents.py`, `flow_subentries.py`, `logic/parents.py`, `coordinator.py`, `coordinator_config.py`, `config_flow.py`, `flow_errors.py`, `translations/*`, `tests/ha/selector_shim.py` | ✅ |
| **AP56** | ✅ **Benachrichtigungs-Matrix und Ruhezeiten.** Zwölf Boolean-Schaltern (`notify_offer_child` bis `notify_lockout_parent`) plus zwei Ruhefenster (`quiet_hours_child`/`quiet_hours_parent`) in `entry.options` sind die Matrix; die Matrix und die Fenster **only** suppress the note, never the workflow (§13.4's Leitplanken). A child-facing note is gated by the child's switch, its own notify target (AP35/F8) and the child's window; a parent-facing note by the parent's switch and window. `persistent_notification` remains the only generic approver pointer (AP35/F7) and is never sent to a child. All twelve switches default to **on**, both windows default to **empty** (= no suppression), so a fresh entry behaves like before. `logic/notifications.py` owns shape and validators; `logic/options.py` folds the twelve keys into `OPTION_KEYS` and exposes `notify_allowed`; `flow_schemas.py` draws them as `BooleanSelector`s plus two `text_selector()` fields. `notify_helper.py` calls `notify_allowed` before every push. The quiet-window test in `tests/ha/test_notifications.py` uses fixed `T0` (= 16:00, inside the 15:00–17:00 window) so it is deterministic regardless of wall-clock CI time. | `logic/notifications.py`, `logic/options.py`, `notify_helper.py`, `notify_notes.py`, `notify_targets.py`, `flow_options.py`, `flow_schemas.py`, `coordinator.py`, `translations/*`, `tests/ha/test_notifications.py` | ✅ |
| **AP57** | ✅ **Aufgabenkatalog und Import-Action.** `logic/catalog.py` owns the catalog: 23 frozen `CatalogTask` records (10 math, 4 vocabulary, 3 geography, 2 science, 2 grammar, 2 history) with six `subject` keys, 16 `topics`, the `grades` and the `school_types` that offer them; `_validate_catalog` runs at import, so every payload passes AP02's `validate_task` **and** the checker of its own kind accepts its own answer -- a broken catalog breaks the import and never reaches a child. `catalog_for(grade=, school_type=, subject=, topic=, limit=)` is AND-combined and deterministic, an unknown Fach, tag or Schulart is a `ValueError`. `task_from_catalog` yields the AP02 `Task` model, `catalog_id` the stable slug (**AP40**: a math id never carries the result). Seeding stays an action: `lerntausch_import_catalog_tasks` is **parent-only** (it changes the configuration), `flow_catalog.py` skips ids that are already configured, adds one `task` config subentry per catalog entry through `hass.config_entries.async_add_subentry` and reloads once -- a failing reload rolls the writes back and reports `ServiceValidationError`. The menu states the filters as **static dropdowns** (`select` selectors for subject/topic/Schulart, bounded `number` selectors for grade/limit 1..12); no field names a task id (Q12), and a test pins that the menu's options and the catalog's keys agree in both languages. The math generators stay untouched. 19 new tests. | `logic/catalog.py`, `logic/__init__.py`, `flow_catalog.py`, `const.py`, `services.py`, `services_schemas.py`, `services_rights.py`, `services.yaml`, `icons.json`, `translations/*`, `tests/logic/test_catalog.py`, `tests/ha/test_catalog_import.py` | ✅ |
| **AP58** | ✅ **Whitelist/Blacklist per Kind.** Vier optional `Child`-Fields (`allowed_task_ids`/`allowed_topics`/`blocked_task_ids`/`blocked_topics`, Default `()`) are the filter of one child: **Whitelist first** (Topics **OR** task ids), **Blacklist removes afterwards**, so `blocked` wins over `allowed`. Applied **before** the task is chosen, in the selector, never in a Rule or in the Checkers -- a Rule without a filter keeps its old behaviour. A **Hand-made** or **generated** task has no Topic and is only filterable by its task id; an unknown Topic is refused with the Topics the catalog does use, because a filter that can never match would silently strike everything out. If the filters leave **nothing**, the child is not offered an empty card but a precise error naming child and lists. The Kind-Form shows the four fields as **Mehrfach-Dropdowns** (tasks labelled with their question, Topics with their German catalog label, **Q12**); an empty selection is a real answer (= restricts nothing), a missing key keeps the stored list, so a document from before AP58 still works. The 400-line budget forced the split: predicate and list parsing in `logic/task_filters.py`, catalog queries in `logic/catalog_query.py`, German Topic labels in `logic/catalog_topic_labels.py`, the four dropdowns in `flow_filters.py`. 20 new tests. | `logic/task_filters.py`, `logic/catalog_query.py`, `logic/catalog_topic_labels.py`, `logic/children.py`, `logic/selector.py`, `logic/models.py`, `models_validation.py`, `json_helpers.py`, `flow_filters.py`, `flow_selectors.py`, `flow_subentries.py`, `flow_schemas.py`, `flow_errors.py`, `translations/*`, `tests/logic/test_task_filters.py`, `tests/logic/test_selector.py`, `tests/ha/test_child_flow.py`, `tests/ha/test_flow_selectors.py` | M |
| **AP59** | ✅ **Freigabe-Lebenszyklus.** `answered -> awaiting_approval -> granted|denied`: a correct answer to a `require_approval` rule records `approval = pending`, unlocks nothing and blocks the next challenge until a parent decides. `Approval` is one four-value marker (`auto`/`pending`/`granted`/`denied`, `auto` for every result before AP59 and every rule without the switch) instead of a boolean, because a boolean cannot tell "not asked" from "asked, not answered yet"; `TaskResult.approved` derives the decision. `approve_result`/`deny_result` (`logic/approvals.py`) are the only exit from `pending`: grant unlocks exactly as a plain answer did, refuse keeps the answer without a privilege, a decided/wrong answer is a precise error. `RULE_DATA_KEYS` and the rule form carry `require_approval` (new rule suggested **on**, a stored rule keeps its answer -- **Q18**). Two parent-only actions `lerntausch_approve_answer`/`lerntausch_deny_answer` and the WebSocket commands `lerntausch/approve_answer`/`lerntausch/deny_answer` decide about one `challenge_id`; the child sees the new `approval` event. The 400-line budget forced the split: `logic/approval.py` + `logic/approvals.py`, `flow_rule_schema.py`, `services_answers.py`, `websocket_answers.py`, `ws_commands.py`, `logic/rules_reconcile.py`. The `Reward` model moves to AP60, where the entity action runs after this approval. 22 new tests. | `logic/approval.py`, `logic/approvals.py`, `logic/models.py`, `logic/models_validation.py`, `logic/json_helpers.py`, `logic/workflow.py`, `logic/workflow_phases.py`, `logic/rules.py`, `logic/rules_reconcile.py`, `logic/__init__.py`, `flow_rule_schema.py`, `flow_selectors.py`, `flow_task_rule.py`, `flow_schemas.py`, `flow_errors.py`, `const.py`, `services.py`, `services_schemas.py`, `services_rights.py`, `services_answers.py`, `services.yaml`, `icons.json`, `websocket_api.py`, `websocket_answers.py`, `ws_commands.py`, `ws_payload_filter.py`, `translations/*`, Tests | L |
| **AP60** | ✅ **Entitaets-Aktionen nach der Freigabe.** Eine Praemie ist eine **Entitaets-Aktion**: das neue Modell `Reward` (`privilege`, `entity_id`, `action`, optional `value` und `revert_action`) liegt als **config subentry** vor -- der `unique_id` **ist** das Privileg, wie bei der Regel (**Q12**). Die **Allowlist** hat genau sechs Aktionen (`turn_on`, `turn_off`, `set_value`, `select_option`, `scene_turn_on`, `script_turn_on`); `reward_service` loest sie in das `(domain, service)`-Paar auf und weist eine Aktion ab, die die Domain der Entitaet nicht tragen kann (`set_value` auf einem `switch` -> `ValueError`, kein stiller Fehlaufruf). Das Formular (`flow_rewards.py`) bietet das Privileg als **Dropdown** der Regeln, die Entitaet als **`EntitySelector`** mit genau den erlaubten Domänen, die Aktion als Dropdown der Allowlist, den Wert als Textfeld und die Gegenaktion als Dropdown der Aktionen plus „keine". Die Dropdowns tragen ihre Labels ueber `translation_key` (`selector.reward_action`), und die Options-Werte sind **dot-frei** (`scene_turn_on`), weil ein Options-Wert Teil des Translation-Pfads wird und `hassfest` nur `[a-z0-9-_]+` erlaubt. Die Aktion laeuft **erst nach der Eltern-Freigabe** (**Q19**): `svc_approve_answer` schaltet das Privileg frei und ruft danach den Service; `deny` und `expired` fuehren nur die optionale `revert_action` aus. Eine **fehlende Entitaet** ist ein Reparatur-Hinweis (`reward_entity_missing`), kein stiller Fehler; ein Privileg ohne Regel ebenso (`reward_privilege_unknown`). Die 400-Zeilen-Grenze erzwang die Spaltung: `logic/rewards.py` (Modell + Allowlist), `logic/reward_subentry.py` (Subentry), `logic/reward_transitions.py` (welche Praemie eine Transition betrifft), `reward_runner.py` (Ausfuehrung), `coordinator_rewards.py` (Lesen der Subentries), `flow_rewards.py`, `services_challenges.py` (die zwei Challenge-Actions). 22 neue Tests. | `logic/rewards.py`, `logic/reward_subentry.py`, `logic/reward_transitions.py`, `logic/__init__.py`, `reward_runner.py`, `coordinator_rewards.py`, `coordinator_config.py`, `coordinator.py`, `flow_rewards.py`, `flow_errors.py`, `config_flow.py`, `services_answers.py`, `services_challenges.py`, `services.py`, `translations/*`, `tests/logic/test_rewards.py`, `tests/ha/test_flow_rewards.py`, `tests/ha/test_reward_execution.py` | M |
| **AP61** | ✅ **Externer Ausloeser und Vertrag.** Die Aktion `lerntausch.request_reward` (Kind-Entitaet, Privileg, Grund) stellt dem Kind die **Aufgabe des Privilegs** und legt den *Antrag* auf dem Coordinator ab. Die **Quelle** ist eine feste Auswahl -- `service` fuer diese Aktion, `choreops` fuer den internen Weg der ChoreOps-Bruecke (AP76); ein Aufrufer kann keine dritte Quelle nennen (**Q12**). Die Aufgabe folgt aus der Regel und ist **deterministisch**: die Reihenfolge der Regel, uebersprungene geloeste, gefilterte (**AP58**) und klassenfremde Aufgaben -- der Workflow bekommt sie als Parameter (`Workflow.start_challenge(task=...)`), es gibt keinen Zufall und keinen Sonderweg fuer Praemien. Das Kind bekommt **genau eine** Notiz (die des Notification-Layers, keine eigene). Die Entscheidung ueber die Antwort -- `lerntausch_approve_answer`/`lerntausch_deny_answer`, der Service- und der WebSocket-Weg -- feuert `lerntausch_reward_granted`/`lerntausch_reward_denied` mit `challenge_id`, Kind, Privileg, Quelle und (wenn genannt) dem Grund; **nur** wenn die Entscheidung wirklich eine Praemie betrifft (das Privileg wurde freigeschaltet bzw. verweigert), und **ohne** Antwort- oder Aufgaben-Inhalt (`ws_payload_filter.ANSWER_FIELDS`). Der Antrag wird bei der Entscheidung vom Coordinator **genommen**, damit der Grund eines Antrags nicht in die Entscheidung eines anderen wandert. Die Aktion ist **eltern-only**; ein Automations-Kontext (ohne `user_id`) darf. Der Vertrag steht in `docs/choreops_api.md` §7, die Elternansicht in `docs/elternanleitung.md` §7. 29 neue Tests. | `logic/reward_requests.py` (neu), `logic/selector.py`, `logic/workflow.py`, `logic/__init__.py`, `const.py`, `coordinator.py`, `coordinator_rewards.py`, `services_reward.py` (neu), `reward_events.py` (neu), `services_answers.py`, `services.py`, `services_schemas.py`, `services_rights.py`, `services.yaml`, `icons.json`, `translations/*`, `tests/logic/test_reward_requests.py`, `tests/ha/test_request_reward.py`, `docs/choreops_api.md`, `docs/elternanleitung.md` | M |
| **AP75** | ✅ **ChoreOps-Zuordnung.** Ein neuer `choreops_link`-Subentry ordnet zu: LernTausch-Kind <-> ChoreOps-Nutzer, Privileg <-> ChoreOps-Belohnung (optional `cost_override`, z. B. `0` fuer eine geschenkte Belohnung), Elternteil <-> ChoreOps-Approver. Der `unique_id` **ist** das Kind: ein Kind hat hoechstens **eine** Zuordnung. Gespeichert werden `choreops_entry_id` und die **Namen** (die ChoreOps-Services nehmen `user_name`, `reward_name`, `approver_name` woertlich), plus das Privileg als LernTausch-Seite des Paares. Alle Felder sind Dropdowns, gespeist aus den Entitaeten des gewaehlten ChoreOps-Eintrags (Entity-Registry nach `config_entry_id` der Domain `choreops`), nie Freitext (Q12); das Privileg ist ein Dropdown der Regeln, das Kind ein Dropdown der Kinder. Bei mehreren ChoreOps-Eintraegen ist der Eintrag ein eigenes Dropdown, und die Nutzer-/Belohnungs-/Approver-Listen folgen der Wahl. Ein Name, den die gewaehlte Instanz nicht kennt, wird mit einem **stabilen Formfehler-Key** abgelehnt, nicht stillschweigend gespeichert. Ist ChoreOps nicht installiert, ist der Menuepunkt ausgeblendet (`hass.config_entries.async_entries("choreops")` -- core-API, kein Import, kein Lesen seines Speichers, §13.4). Die Zuordnung ist **config** (Q3) und gewaehrt **keine** Rechte (Q14): der Coordinator haelt sie in `coordinator.choreops_links` und meldet `choreops_child_unknown`, `choreops_privilege_unknown`, `choreops_link_unreadable`. Die 400-Zeilen-Grenze erzwang die Spaltung: `logic/choreops_link.py` (Modell + Roundtrip + das Lesen der Entitaets-Ids), `choreops_entities.py` (Entity-Registry), `flow_choreops_schema.py` (Formular), `flow_choreops.py` (Flow); `coordinator.py` gab `_apply_parents` an `coordinator_config.py` ab. Die Namen kommen aus dem **Paar-Sensor** (ChoreOps hat keine eigene Reward-Entitaet): sein Attribut `reward_name`/`user_name` ist die Quelle, sonst der Teil hinter dem Trennzeichen des uebersetzten Sensornamens („Reward status - {reward_name}") -- nie der Entity-Name des Sensors, den kein Service annimmt. 35 neue Tests. | `logic/choreops_link.py` (neu), `choreops_entities.py` (neu), `flow_choreops.py` (neu), `flow_choreops_schema.py` (neu), `config_flow.py`, `coordinator_config.py`, `coordinator.py`, `flow_errors.py`, `logic/__init__.py`, `translations/*`, `tests/logic/test_choreops_mapping.py`, `tests/ha/test_choreops_link.py`, `tests/ha/conftest.py`, `tests/ha/test_services_yaml.py` | M |
| **AP76** | ✅ **ChoreOps-Bruecke.** Der Coordinator beobachtet per `async_track_state_change_event` die Belohnungs-Status-Sensoren der zugeordneten Paare (je Paar der Sensor aus AP75, dessen Entity-Id ueber die Entity-Registry derselben ChoreOps-Instanz aufgeloest -- die Zuordnung kennt die **Namen**, nicht die Ids); ein Wechsel nach `requested` stellt ueber den AP61-Pfad eine Aufgabe (Quelle `choreops`, idempotent: eine offene Challenge pro Kind und Belohnung). Nach `approve` ruft LernTausch `choreops.approve_reward` (`approver_name` = zugeordneter Approver des freigebenden Elternteils, sonst der Standard-Approver der Zuordnung; `cost_override` falls gesetzt), bei `deny`/`expired` `choreops.disapprove_reward`; danach laeuft wie bisher die Entitaets-Aktion (AP60). Jeder Aufruf traegt `config_entry_id` und den Kontext des freigebenden Elternteils, damit die Rechtepruefung von ChoreOps (`is_user_authorized_for_action`) greift. Ein Fehlschlag (Name umbenannt, Belohnung geloescht, ChoreOps entladen) ist ein Reparatur-Hinweis (`choreops_link_broken`), kein stiller Fehler; die LernTausch-Freigabe bleibt bestehen. Optional pro Zuordnung: **Lernen bringt Punkte** -- eine richtige, freigegebene Aufgabe ohne Belohnungsbezug ruft `choreops.apply_bonus` mit einem gewaehlten ChoreOps-Bonus (neues Feld `bonus_name`, ein Dropdown der ChoreOps-Boni). Die **Reihenfolge** ist ChoreOps zuerst, die Entitaets-Aktion dahinter: der ChoreOps-Aufruf ist die Meldung des Elternworts nach aussen, die Entitaets-Aktion ist LernTauschs eigener Nachschlag -- und ein ChoreOps-Fehler nimmt die Freigabe nicht zurueck (die Entitaets-Aktion laeuft trotzdem, der Fehler wird ein Reparatur-Hinweis). Der Listener wird mit `entry.async_on_unload(...)` wieder abgemeldet. Die 400-Zeilen-Grenze erzwang die Spaltung: `choreops_bridge.py` (beobachten, anfordern, entscheiden), `choreops_report.py` (die drei ChoreOps-Services und die Namensbindung), `choreops_pairs.py` (die Paar-Sensoren und die Bonus-Namen), `logic/choreops_ids.py` (die `unique_id`-Formen, aus `logic/choreops_link.py` heraus). 17 neue Tests. | `choreops_bridge.py` (neu), `choreops_report.py` (neu), `choreops_pairs.py` (neu), `logic/choreops_ids.py` (neu), `choreops_entities.py`, `coordinator.py`, `coordinator_rewards.py`, `services_answers.py`, `services_rights.py`, `websocket_answers.py`, `__init__.py`, `logic/choreops_link.py`, `logic/reward_requests.py`, `logic/reward_transitions.py`, `flow_choreops.py`, `flow_choreops_schema.py`, `translations/*`, `tests/ha/test_choreops_bridge.py` (neu), `tests/ha/conftest.py` | L |
| **AP77** | ✅ **Abloesung von KidsChores und Versions-Leitplanke.** LernTausch spricht nur noch die Domain `choreops` an. Ist noch ein Eintrag der Alt-Domain `kidschores` geladen, meldet ein Reparatur-Hinweis (`kidschores_detected`), dass KidsChores nicht angebunden wird, und verweist auf die eingebaute Migration von ChoreOps (Import der Alt-Speicherschluessel beim Einrichten); der alte Eintrag wird weder aufgerufen noch gelesen noch entladen. Ein ChoreOps unter 1.6.0 ist ebenfalls ein Hinweis (`choreops_version_unsupported`) — die Version kommt aus dem **Manifest der installierten Integration** (core's Loader), **nicht** aus `ConfigEntry.version` (das ist in core ein `int` und die *Schema-Version* des Eintrags) und wird **nach Zahlen** verglichen. Die **Services taugen nicht als Versionssignal**: 1.5.2 bietet `approve_reward`, `disapprove_reward`, `apply_bonus` und denselben `_reward_status`-Sensor schon — die Leitplanke 1.6.0 ist damit eine **Leitlinie** ("das Release, gegen das die Bruecke gebaut und geprueft ist"). Beides sind **Hinweise**, keine Fehler: der Eintrag laedt weiter, und ohne ChoreOps und ohne KidsChores gibt es ueberhaupt keinen Hinweis. `docs/choreops_api.md` bekommt den Abschnitt "Live-Anbindung" (Sensoren, Services, Namensbindung, Rechte, Versions-Leitplanke, KidsChores-Ablösung); Elternanleitung und README erklaeren die Einrichtung in drei Schritten. | `choreops_support.py` (neu), `coordinator.py` (`repair_issues`), `tests/ha/conftest.py` (`homeassistant.loader`), `docs/choreops_api.md`, `docs/elternanleitung.md`, `README.md`, Tests | S |
| **AP78** | ✅ **Der Aufgaben-Pool: eine Frage je Kind.** Die Zuteilung (AP05) zog **je Kind** ein eigenes Batch von Fragen, und `generate_math_batch` garantiert nur **innerhalb** eines Batches verschiedene Fragen -- zwei Batches derselben Klasse konnten dieselbe Frage enthalten. Der "used"-Satz von `allocate` uebersprang dann die Dublette, und das zweite Kind der Klasse bekam **gar nichts**: der seltene Flake "child produced no new challenge" in `tests/ha/test_sibling_leak.py` (zwei Kinder derselben Klasse). Neu ist **ein** Batch **je Klasse**, daraus **eine Frage je Kind** (`class_batch`, `questions_for`, `build_pool` in `logic/selector_pool.py`); die Kapazitaet der Klasse begrenzt den Batch ehrlich (`generators.math_capacity`, 81 Fragen in Klasse 1 bis 1929 in Klasse 12), eine ausgegangene Klasse meldet die Kinder ohne Frage, und der rohe Generator-Fehler "offers only N distinct questions" erreicht den Nutzer nicht mehr. Die **Klassen-Regel** steht jetzt explizit: eine **konfigurierte** Aufgabe (Klasse im Payload) behaelt die Toleranz von **einer** Klasse (AP38), damit der Streak des Kindes die Aufgaben des Eintrags -- und damit die Privilegien dahinter -- nicht wegsperrt; eine **generierte** Aufgabe (Klasse in der Id, `math:g<N>:...`) gehoert **genau** der Klasse, fuer die sie erzeugt wurde; eine Aufgabe **ohne** Klassenmerkmal bleibt klassenneutral und geht an jedes Kind (AP33). `task_grade` wird nur noch an **einer** Stelle gelesen (`logic/selector_pool.py`; `logic/selector.py` re-exportiert sie, `logic/progress.py` fragt sie dort), damit Selektor, Fortschritt und Belohnungs-Antrag nicht ueber die Klasse eines Kindes uneins sind. 12 neue Tests in `tests/logic/test_selector_pool.py`; 2000 Seeds: 14/2000 Kinder ohne Aufgabe -> 0/2000. | `logic/selector_pool.py` (neu), `logic/selector.py`, `logic/generators.py`, `logic/__init__.py`, `tests/logic/test_selector_pool.py` (neu), `tests/logic/test_progress.py`, `tests/logic/test_expiry_budgets.py` | M |
| **AP79** | ✅ **Eine ChoreOps-Belohnung erfuellt ein Privileg.** Ein zweiter Typ von Praemie: der neue `choreops_reward`-**Subentry** bindet **ein** Privileg an **eine** Belohnung **einer** ChoreOps-Instanz -- der `unique_id` **ist** das Privileg (wie bei der Regel), das Formular bietet Privileg, Instanz und Belohnung als **Dropdowns** des wirklichen Bestands (Q12), und ein optionales `cost_override` aendert den Preis (`0` ist ein echter Wert: eine geschenkte Belohnung). Der bestehende `reward`-Subentry bleibt unberuehrt und abwaertskompatibel. Wird das Privileg freigeschaltet, ruft LernTausch `choreops.approve_reward` (`choreops_reward_runner.py`) -- eine direkte Genehmigung, kein vorheriges `redeem_reward`, weil ChoreOps dort den vollen Preis vor dem `cost_override` prueft und eine geschenkte Belohnung sonst an fehlenden Punkten scheitert -- mit den **Namen**, die ChoreOps kennt: Nutzer und Approver aus der `choreops_link`-Zuordnung (AP75), der Belohnungsname aus dem Subentry, die Instanz als `config_entry_id`, der Kosten-Override, wenn einer gesetzt ist. Nur die **oeffentliche Flaeche** von ChoreOps wird benutzt (kein Import von `custom_components/choreops`, kein Lesen seines Speichers). Ein Fehlschlag ist ein **Hinweis**, die Freigabe bleibt: ohne Zuordnung (`choreops_reward_no_link`), bei einer anderen Instanz (`choreops_reward_entry_mismatch`), bei einem ChoreOps, das die Annahme verweigert (`choreops_link_broken`). Eine Aufgabe, die **aus** ChoreOps kam, ist bereits von der Bruecke genehmigt (AP76) und wird **nicht** zweimal genehmigt (`skip_choreops`). 3 neue Testdateien. | `logic/choreops_reward.py` (neu), `choreops_reward_runner.py` (neu), `flow_choreops_reward.py` (neu), `flow_choreops_reward_schema.py` (neu), `coordinator_rewards.py`, `coordinator_config.py`, `coordinator.py`, `services_answers.py`, `config_flow.py`, `flow_errors.py`, `logic/__init__.py`, `translations/*`, `tests/logic/test_choreops_reward.py` (neu), `tests/ha/test_flow_choreops_reward.py` (neu), `tests/ha/test_choreops_reward_execution.py` (neu) | M |
| **AP80** | ✅ **Das Config-Panel zeigt die ganze Konfiguration und ein Lesen, das nicht haengen bleibt.** Die Seite unter *Einstellungen → Geraete & Dienste* las vorher das **Laufzeit**-Dokument von `lerntausch/get_state` und kannte damit nur Kinder, Aufgaben und Regeln -- nichts von den Praemien, den ChoreOps-Zuordnungen oder den Eltern. Und sie konnte **haengen**: ein Lesen, das beginnt, bevor die WebSocket-Verbindung des Frontends steht, wird nie beantwortet, die Seite blieb fuer immer bei „Lade …", und der Knopf, der neu gelesen haette, war **deaktiviert**, solange das Lesen lief. Neu ist der eigene Befehl `lerntausch/get_config` (`ws_config.py`), der das **Konfigurationsdokument** liefert (`ws_config_view.py`): die Kinder, die Aufgaben, die Regeln, die Entitaets-Praemien (AP60), die ChoreOps-Zuordnungen (AP75), die ChoreOps-Praemien (AP79) und die Eltern (AP55), dazu die freigabeberechtigten Konten und die Hinweise. Der Befehl ist **eltern-only** wie jeder andere Elternbefehl: wer die Elternrechte nicht hat, wird abgewiesen, und das Panel sagt das **mit Worten** statt mit einer leeren Seite. Das Dokument ist eine **Whitelist**: der Payload einer Aufgabe reist ohne den Schluessel, der die richtige Antwort nennt. Die Seite zeigt **acht Abschnitte**; ein Eintrag ohne Konfiguration sagt das in einem Satz statt in acht leeren Tabellen. Und das Lesen kann **nicht haengen**: das Panel wartet auf die Verbindung (`hass.connected`), gibt jedem Lesen eine Frist (10 s) und laesst ein neues Lesen ein wartendes ueberholen; der Knopf „Neu laden" ist **immer** bedienbar. 6 neue Tests an der HA-Schicht, 43 neue vitest-Tests (161 in 13 Dateien). | `ws_config.py` (neu), `ws_config_view.py` (neu), `websocket_api.py`, `frontend/src/panel.ts`, `frontend/src/panel-model.ts`, `frontend/src/panel-strings.ts` (neu), `frontend/src/panel-view.ts`, `frontend/src/panel-i18n.ts`, `frontend/src/panel-*.test.ts`, `custom_components/lerntausch/frontend/lerntausch-cards.js` (Build), `translations/*`, `tests/ha/test_ws_config.py` (neu) | M |
| **AP62** | ✅ **Eltern-Bedienung: die offenen Freigaben auf der Karte.** Die Elternansicht (das WebSocket-Dokument des Elternteils) traegt den neuen Schluessel `pending_approvals` — je wartender Antwort die Challenge-Id, die Id und der Name des Kindes, die Art, die Frage, die **gegebene** Antwort, die Versuche und der Zeitpunkt; die Optionen einer Multiple-Choice-Aufgabe reisen **ohne** den Schluessel, der die richtige nennt. Die Datensaetze sind **Whitelists** (ein frisches Mapping aus einer festen Feldliste). Das **Kind-Dokument** traegt den Schluessel **nie** — ein Kind sieht weder die wartende Antwort eines Geschwisters noch seine eigene (dort ist die Phase `awaiting_approval` die Tatsache). Die Karte listet die Antworten **je Kind gruppiert** und bietet je Antwort **Freigeben** und **Ablehnen** (44-px-Knöpfe, das Ergebnis wird ueber `role="status"`/`aria-live` vorgelesen); die Befehle `lerntausch/approve_answer` und `lerntausch/deny_answer` existierten bereits (AP59). Der Schalter `show_approvals` im Karten-Editor ist **aus** (Vorgabe), damit die Karte eines Kindes unveraendert bleibt. Die 400-Zeilen-Grenze der TS-Dateien erzwang die Spaltung: `card-approvals.ts` (Logik), `card-approvals-view.ts` (Markup), `card-binding.ts`, `card-pin.ts`, `card-school.ts`, `card-test-dom.ts`; `lerntausch-cards.ts` sank von 505 auf 487 Zeilen. 9 neue Tests in `tests/ha/test_parent_view.py` und 34 neue vitest-Tests (115 in 9 Dateien). | `ws_parent_view.py` (neu), `ws_payload_filter.py`, `frontend/src/card-approvals.ts` (neu), `frontend/src/card-approvals-view.ts` (neu), `frontend/src/card-binding.ts` (neu), `frontend/src/card-pin.ts` (neu), `frontend/src/card-school.ts` (neu), `frontend/src/card-test-dom.ts` (neu), `frontend/src/lerntausch-cards.ts`, `frontend/src/card-config.ts`, `frontend/src/card-view.ts`, `frontend/src/card-model.ts`, `frontend/src/card-i18n.ts`, `frontend/src/index.ts`, `translations/*`, `tests/ha/test_parent_view.py` (neu) | M |
| **AP63** | ✅ **Doku und Release v0.6.0.** Elternanleitung, STATUS, README und Release-Text beschreiben die offenen Freigaben, das Config-Panel, den Export/Import der Konfiguration, die ChoreOps-Anbindung und die Klassen-Regel des Aufgaben-Pools; der Versionssprung auf **0.6.0** steht in **allen acht** Versionsträgern (`scripts/check_version.py` ist die Definition, was ein Sprung anfasst), und der Release bringt `lerntausch.zip`. **0.6.0 und nicht 0.5.1:** es kommen drei neue Flaechen dazu (die Freigaben auf der Karte, das Config-Panel, der Export/Import) und das Eltern-Dokument gewinnt **einen** Schluessel (`pending_approvals`) — das **gespeicherte Zustandsdokument** aendert seine Form **nicht**, alte Dokumente laden unveraendert weiter. Der Release-Text liegt als `docs/RELEASE-v0.6.0.md`; Tag und GitHub-Release macht die Projektleitung. | `docs/*`, `README.md`, `manifest.json`, `const.py`, `pyproject.toml`, `frontend/package.json`, `frontend/src/lerntausch-cards.ts`, `frontend/tsup.config.ts` | M |
| **AP21** | ✅ **Das Config-Panel unter den Einstellungen.** Unter *Einstellungen → Geraete & Dienste → LernTausch* zeigt eine eigene Seite die Kinder, die Aufgaben und die Regeln **auf einen Blick** — eine **nur lesende** Uebersicht, weil die Config-Subentries der Weg bleiben, etwas zu **aendern** (ein zweiter Editor wuerde von ihnen wegdriften). Die Daten kommen ueber **denselben rechtegefilterten Weg** wie die Karte (`lerntausch/get_state`): ein Kind-Dokument traegt kein `children`, also zeigt das Panel den leeren Zustand. Registriert mit `panel_custom.async_register_panel` und `config_panel_domain=DOMAIN` (das oeffnet die Seite aus dem Config-Eintrag), `require_admin=True`, abgebaut beim Entladen — und **ohne** Manifest-Eintrag fuer `panel_custom`: eine deklarierte Abhaengigkeit ist eine **Voraussetzung** (core wuerde die Integration scheitern lassen), und das Panel ist keine Voraussetzung; fehlt `panel_custom` oder das Frontend-Modul, wird das gemeldet und der Eintrag richtet sich trotzdem ein. **Ein Panel je Lauf:** core's Index-View kennt nur das *erste* Segment eines URL-Pfads (`IndexView.resolve`), also ist der Pfad `lerntausch` und nur der erste Eintrag registriert ihn; das Panel nennt seinen Eintrag in der `config`. 31 neue vitest-Tests (147 in 13 Dateien) und 8 neue Tests an der HA-Schicht. | `panel_registration.py` (neu), `__init__.py`, `frontend/src/panel-model.ts` (neu), `frontend/src/panel-i18n.ts` (neu), `frontend/src/panel-view.ts` (neu), `frontend/src/panel.ts` (neu), `frontend/src/card-test-dom.ts`, `frontend/src/index.ts`, `translations/*`, `tests/ha/test_config_panel.py` (neu) | M |
| **AP21 (Rest)** | ✅ **Die Karte als Feature.** Das Modul meldet ein **Card Feature** an (`window.customCardFeatures` + `isSupported`): `custom:lerntausch-progress` zeigt den Fortschritt des Kindes, dessen Status-Sensor die Kachel zeigt -- die Phase in Worten, die Versuche und das Ablauf-Fenster. Es liest **nur** `hass.states` (kein Rundlauf, keine WebSocket-Frage, keine Rechtefrage: die Attribute eines Status-Sensors sind die Whitelist von AP35) und zeigt fuer jede andere Entitaet nichts an. Damit ist D1/Q1 eingeloest: die Karte laeuft ohne Fremd-Code, und wer eine Mushroom-Karte baut, bekommt den Fortschritt ueber deren `features:`-Liste. 7 neue vitest-Tests und ein Vertragstest am gebauten Modul. | `frontend/src/card-feature.ts` (neu), `frontend/src/card-feature.test.ts` (neu), `frontend/src/index.ts`, `tests/ha/test_frontend_card.py` | M |
| **AP22** | ✅ **Konfiguration exportieren und importieren.** Zwei **eltern-only** Aktionen: `lerntausch_export_config` liefert die Konfiguration des Eintrags als **Dokument** (JSON kanonisch, CSV flach mit der Spalte `record`), `lerntausch_import_config` liest ein solches Dokument wieder ein. Das Dokument traegt die Kinder, die Aufgaben und die Regeln — **nicht** die Laufzeitdaten (offene Aufgaben, Ergebnisse, freigeschaltete Privilegien, Streaks, Sperren: das ist der *Fortschritt* des Kindes), **nicht** die Klassenstufe (sie folgt aus dem Geburtsjahr) und **nicht** die Eltern-, Praemien- und ChoreOps-Subentries (sie benennen Objekte *dieser* Installation). Der Import geht ueber core's oeffentliche Subentry-API, **mischt** (loescht nie), loest die Aufgaben-Ids der Regeln gegen die Aufgaben des Dokuments **und** die vorhandenen auf (eine unbekannte Id wird mit einem praezisen Fehler **abgelehnt**) und macht die Schreibvorgaenge bei einem fehlgeschlagenen Reload **rueckgaengig**. Der Export kommt als **Service-Antwort** zurueck (`SupportsResponse.ONLY`, nur lesend: das Dokument *ist* das Ergebnis) und **nicht** als Event — ein Event laesst jedes Konto der Installation mitlesen; der Import antwortet mit `SupportsResponse.OPTIONAL`. 16 neue Tests in `tests/logic/test_config_document.py` und 14 in `tests/ha/test_config_transfer.py`. | `logic/config_document.py` (neu), `logic/config_document_csv.py` (neu), `logic/config_document_import.py` (neu), `config_export.py` (neu), `config_import.py` (neu), `services_config.py` (neu), `services.py`, `services_schemas.py`, `services_rights.py`, `services.yaml`, `const.py`, `icons.json`, `translations/*` | M |
| **AP81** | ✅ **Aufgaben austauschen (Anki-Anleihe), jede Loesung eindeutig.** Ein eigenes, versioniertes Format `lerntausch.tasks` traegt **nur Aufgaben**: Notizen mit Notiztyp `number` (-> `math`), `choice` (-> `mc`, genau eine richtige Option), `text` (-> `vocab`, explizite Liste der Schreibweisen) und `cloze` (Anki-Syntax `{{cN::Antwort::Hinweis}}`, eine Aufgabe je Luecke, Id `<id>-cN`, Alternativen mit `\|`). Die CSV-Form liest Ankis Kopfzeilen (`#separator:`, `#deck:`, `#columns:`). **Harte Regel:** jede Aufgabe hat genau eine maschinell pruefbare Loesung -- abgelehnt werden Kurzantworten > 4 Woerter/50 Zeichen, reine Zahlen als Text, Schreibweisen, die der Pruefer nicht unterscheidet, mehrere richtige Optionen, die Antwort in Frage/Hinweis/Id, unbekannte Felder, `1.234` in der CSV, > 6 Nachkommastellen; danach muss der eigene Checker die hinterlegte Loesung akzeptieren. Ein Dokument mit einem Fehler wird **ganz** abgelehnt, alle Probleme werden genannt. Zwei **eltern-only** Aktionen `lerntausch_export_tasks` (Antwort: Dokument, optional CSV, `skipped` mit Grund) und `lerntausch_import_tasks` (`dry_run`, Merge, Rollback ueber den Writer von AP22). `.apkg` bewusst nicht (Freitext-Rueckseiten). **Seit 0.10.0** auch im Panel (Seite Aufgaben, Block „Aufgaben austauschen“) ueber die WS-Befehle `lerntausch/export_tasks`/`lerntausch/import_tasks` (`ws_tasks.py`, `frontend/src/panel-exchange.ts`). Format: `docs/aufgaben_austausch.md`, Beispiele in `docs/beispiele/`. | `logic/task_exchange.py`, `logic/task_exchange_rules.py`, `logic/task_exchange_cloze.py`, `logic/task_exchange_csv.py`, `logic/checkers.py`, `task_transfer.py`, `services_tasks.py`, `config_import.py`, `services.py`, `services_schemas.py`, `services_rights.py`, `services.yaml`, `const.py`, `icons.json`, `translations/*`, Tests, Doku | M |

### 13.3 Reihenfolge

```
AP54 (Notify-Dropdown)  ->  AP55 (Eltern)  ->  AP56 (Benachrichtigungen)
       ->  AP57 (Katalog)  ->  AP58 (Whitelist/Blacklist)
       ->  AP59 (Freigabe + Reward)  ->  AP60 (Entitaets-Aktionen)
       ->  AP61 (externer Trigger, Vertrag)
       ->  AP75 (ChoreOps-Zuordnung)  ->  AP76 (ChoreOps-Bruecke)  ->  AP78 (eine Frage je Kind)
       ->  AP77 (KidsChores-Abloesung)
       ->  AP62 (Eltern-UI)  ->  AP21 (Config-Panel)  ->  AP22 (Export/Import)
       ->  AP63 (Doku + Release v0.6.0)
```

AP59 ist der Kern: ohne den Freigabe-Zustand ist weder "muss bestaetigt werden"
noch "welche Praemie wird ausgeloest" beantwortbar. AP60 und AP61 bauen darauf
auf; AP57/AP58 liefern die Aufgaben, die freigegeben werden. AP75-AP77 sind die
ChoreOps-Anbindung (Stand: ChoreOps 1.6.0, Nachfolger von KidsChores); sie bekommen
Nummern nach AP74, damit sie mit Abschnitt 14 nicht kollidieren, laufen aber direkt
nach AP61, weil AP62 die ChoreOps-Quelle in der Elternansicht schon anzeigen soll.
AP78 ist die Korrektur der Zuteilung aus AP05 (der Flake fiel bei AP61 auf) und
traegt aus demselben Grund eine Nummer nach AP74; sie laeuft vor AP77, das die
ChoreOps-Anbindung abschliesst, und vor AP62, weil die Elternansicht die Aufgaben
der Kinder zeigt -- dort muss die Zuteilung also schon stimmen.

### 13.4 Leitplanken fuer die Umsetzung

- **Keine neue Rechtequelle.** Eltern bleiben `is_admin` oder Approver; der
  `parent`-Subentry ist nur Ziel und Darstellung.
- **Keine Entitaet ohne Allowlist.** Eine Praemie darf nur die Aktionen der
  Allowlist aufrufen, und die Entitaet muss existieren; sonst Reparatur-Hinweis.
- **Kein Freitext fuer Referenzen.** Konto, Kind, Aufgabe, Thema, Notify-Ziel und
  Entitaet sind Selektoren (Q12); die neue API nimmt die Kind-**Entitaet**, nicht
  die geratene `child_id`.
- **Sicherer Default.** Ohne Ziel keine Notiz, ohne Freigabe keine Praemie, ohne
  Regel keine Aufgabe.
- **ChoreOps nur ueber seine oeffentliche Oberflaeche.** Kein Import aus
  `custom_components/choreops`, kein Lesen seines Speichers zur Laufzeit (GPL-3.0,
  internes Schema); nur Services, Entitaeten und Zustaende. Ohne Zuordnung kein
  ChoreOps-Aufruf, ohne LernTausch-Freigabe kein `approve_reward`.

## 14. Arbeitsplan AP64-AP74 -- die zweite Bestandsaufnahme (2026-12-09)

Eine Analyse des ganzen Repositorys auf Stand v0.4.0 (Commit `367dfde`) hat
gezeigt: Tests (446 pytest, 81 vitest), `ruff`, `mypy --strict` und `tsc` sind
grün, die Rechte im Service- und WebSocket-Pfad stehen. Offen sind vier Befunde
mit echtem Risiko (Datenverlust, Rechte-Lücke, Zeitlogik) und eine Reihe von
Punkten zu Tests, CI und Wartbarkeit. Die Pakete AP20-AP22 (Eltern-Karte,
Config-Panel, Import/Export) bleiben offen und werden hier nicht wiederholt.

### 14.1 Die Arbeitspakete

| AP | Inhalt | Befunde | Aufwand |
|----|--------|---------|---------|
| **AP64** | ✅ **Ein Eintrag, ein Speicher.** Der Config-Flow erlaubt beliebig viele Einträge (kein `single_config_entry` im Manifest, kein Abbruch in `async_step_user`), alle teilen aber den Speicherschlüssel `lerntausch.data`. Ein zweiter Eintrag lädt das Dokument des ersten, verwirft beim Ableiten aus den eigenen Subentries die fremden Kinder/Aufgaben/Regeln und speichert zurück -- **Datenverlust**. Die Approver-Liste ist ebenfalls global ("der zuletzt geladene Eintrag gewinnt"). Lösung: `"single_config_entry": true` in `manifest.json` (passt zur Entscheidung "single device entry"); ein Test belegt, dass ein zweiter Flow abbricht. | `manifest.json`, `config_flow.py`, `const.py`, `storage.py`, `ws_registry.py` | S |
| **AP65** | ✅ **Die Entity-Oberfläche prüft die Rechte.** `number.py` (Klassen-Regler) und `button.py` (Aufgabe anbieten) rufen den Service **ohne Kontext** auf, der Aufruf läuft im Systemkontext und der Elternrechte-Check aus AP31 greift nicht. Ein Kind-Konto kann per `number.set_value` die eigene Klasse senken oder sich per `button.press` Aufgaben anbieten. Die Annahme im Docstring, Core reiche den Kontext nicht weiter, stimmt nicht: Core setzt bei Entity-Service-Aufrufen `entity.async_set_context(call.context)`. Lösung: `context=self._context` an `hass.services.async_call(...)`; Tests mit Kind- und Elternkontext. | `number.py`, `button.py`, `tests/ha/test_entities.py`, `tests/ha/test_service_rights.py` | S |
| **AP66** | ✅ **Ablauf und Sperr-Ende werden gepusht.** Es gibt keinen Timer (`async_track_point_in_time`/`async_call_later` kommt nicht vor). `phase`, `locked` und `expired` am Status-Sensor werden nur bei einer State-Änderung neu berechnet -- eine abgelaufene Challenge oder eine beendete Sperre bleibt sichtbar, bis zufällig etwas anderes passiert, und Automationen darauf feuern nie. Lösung: der Coordinator plant nach jeder Änderung einen Refresh zum frühesten `due_at`/`locked_until`, und hebt ihn beim Unload auf. | `coordinator.py`, `sensor.py`, `status_views.py`, `__init__.py` | M |
| **AP67** | ✅ **Zeitstempel mit Zeitzone.** `coordinator.clock()` nutzt `datetime.now()` ohne Zeitzone: die Systemzeit des Containers (oft UTC), nicht die HA-Zeitzone. Bei der Zeitumstellung verschieben sich Fristen und Sperren um eine Stunde. Lösung: `homeassistant.util.dt` (`dt_util.now()`), Zeitstempel mit Offset speichern; `logic/timestamps.py` liest alte naive Werte weiter (als lokale HA-Zeit). | `coordinator.py`, `logic/timestamps.py`, `status_views.py` | M |
| **AP68** | ✅ **Tests gegen echtes Home Assistant.** Die HA-Schicht wird nur gegen den eigenen Shim getestet (`tests/ha/conftest.py`, 2.612 Zeilen); `test_real_ha_import.py` wird übersprungen. Die schweren Fehler der Vergangenheit (WS-Handler-Signatur, `ConfigAuthFailed`, `user.active`) und AP65 lagen genau dort. Lösung: ein eigener CI-Job mit `pytest-homeassistant-custom-component` (HA 2026.11) und Smoke-Tests für Setup/Unload, Config-Flow, Subentries, WS-Befehle und Entity-Services; danach den Shim schrittweise zurückbauen. | `.github/workflows/tests.yml`, `tests/ha/` | L |
| **AP69** | ✅ **CI-Pflege.** Das Frontend baut mit Node 20 (seit April 2026 ohne Updates), `actions/setup-node@v4` hinkt den anderen Actions hinterher. `npm audit` meldet 4 Schwachstellen (2 kritisch, `tinypool`/`@vitest/mocker` über vitest 3.2.7, nur Dev-Werkzeuge). Die Dev-Abhängigkeiten stehen doppelt und uneinheitlich in README und CI (`probatio==0.13.0` fehlt im README). Lösung: Node 22/24 LTS, `setup-node` aktualisieren, vitest 5.x; eine `dev`-Abhängigkeitsgruppe in `pyproject.toml`, die CI und README gemeinsam nutzen. | `.github/workflows/tests.yml`, `frontend/package.json`, `frontend/package-lock.json`, `pyproject.toml`, `README.md`, `CONTRIBUTING.md` | S |
| **AP70** | ✅ **Release absichern.** `release.yml` veröffentlicht bei jedem `v*`-Tag ohne Tests und Build. `hacs/action@main` und `home-assistant/actions/hassfest@master` sind nicht gepinnt. Lösung: der Test-Workflow wird per `workflow_call` vorgeschaltet (`needs:`), Actions werden auf Tags/SHAs gepinnt. | `.github/workflows/release.yml`, `tests.yml`, `hacs.yml`, `hassfest.yml` | S |
| **AP71** | ✅ **Speichern bündeln.** Jede Transition schreibt das ganze Dokument sofort (`coordinator.async_save`, viermal in `services.py`). `Store.async_delay_save` bündelt Schreibvorgänge und schont SD-Karten; beim Unload und beim Stop wird sofort gespeichert. | `coordinator.py`, `storage.py`, `services.py`, `__init__.py` | M |
| **AP72** | ✅ **Zahlen so lesen, wie ein Kind sie schreibt.** `_numeric_text` liest "1.000" als 1,0 statt 1000 (ein Punkt ohne Komma bleibt Dezimalpunkt), "12kg" ohne Leerzeichen wird nicht erkannt. Lösung: ein Punkt mit genau drei Ziffern danach ist ein Tausendertrenner, Einheiten werden per Regex abgetrennt; Testfälle in `tests/logic/test_checkers.py`. | `logic/checkers.py`, `tests/logic/test_checkers.py` | S |
| **AP73** | ✅ (Teil 1: Klammer-Verweise und Vorspann-Marker entfernt, rund 500 Verweise im Fließtext bleiben, siehe `docs/STATUS.md`) **Docstrings entschlacken.** Rund 32 % der Python-Zeilen sind Docstrings oder Kommentare, mit 288 Verweisen auf Arbeitspakete ("AP31", "Q4", "§5 rule 3"). Viele erzählen die Entstehungsgeschichte statt das Verhalten (`__init__.py`, `coordinator.py`) -- und eine falsche Behauptung darin hat AP65 verdeckt. Lösung: Docstrings auf "was und warum" kürzen, Historie bleibt in Commits und im Changelog. Modulweise, ohne Verhaltensänderung. | `custom_components/lerntausch/**/*.py` | M |
| **AP74** | ✅ **Status und Changelog.** `docs/STATUS.md` hat 1.348 Zeilen, die Fortschrittstabelle endet bei AP23, "Next AP" nennt noch AP20, und die Konvention nennt noch `mypy --strict .../logic`. Lösung: ein `CHANGELOG.md` (Keep a Changelog) aus den Release-Abschnitten, `STATUS.md` auf aktuellen Stand und offene Punkte kürzen, die AP-Notizen archivieren. Die Elternanleitung rät klar zu eigenen HA-Konten pro Kind, weil die Karten-PIN im Dashboard-YAML im Klartext steht. | `docs/STATUS.md`, `CHANGELOG.md`, `docs/elternanleitung.md` | S |

### 14.2 Reihenfolge

```
AP64 (ein Speicher)  ->  AP65 (Entity-Rechte)
       ->  AP67 (Zeitzone)  ->  AP66 (Timer)
       ->  AP68 (echtes HA in der CI)
       ->  AP69 (CI-Pflege)  ->  AP70 (Release)
       ->  AP71 (Speichern bündeln)  ->  AP72 (Zahlen lesen)
       ->  AP73 (Docstrings)  ->  AP74 (Status und Changelog)
```

**AP64 und AP65 zuerst**: beide sind klein, und beide schließen einen echten
Schaden (Datenverlust, ein Kind ändert die eigene Klasse). **AP67 vor AP66**:
der Timer plant auf Zeitstempel, die dafür eine Zeitzone brauchen. **AP68**
sichert alles Weitere gegen das echte Core ab, bevor die Pakete der Eltern-Karte
(AP20) und des Config-Panels (AP21) beginnen.

## 15. Arbeitsplan AP82-AP84 -- die Aufgabenerstellung (2026-12-14)

Matthias' Wunsch: Aufgaben sollen ein Bild haben können, eine KI soll Aufgaben
vorschlagen (Ollama als AI Task in Home Assistant), und das Ganze soll
mehrsprachig sein. Leitplanke bleibt die harte Regel aus AP81: jede Aufgabe hat
genau eine maschinell prüfbare Lösung -- auch eine, die eine KI geschrieben hat.

### 15.1 Entscheidungen

* **KI nur über Home Assistant.** LernTausch spricht mit keinem Modell selbst,
  sondern ruft `ai_task.generate_data` auf. Jede Integration mit einer
  AI-Task-Entität funktioniert (Ollama lokal, OpenAI, Google ...). Die Entität
  wird im Generator gewählt; ohne Wahl nimmt Home Assistant seine bevorzugte.
  Keine neue Option im Optionsdialog.
* **Keine Live-Websuche.** Ein lokales Modell kann nicht im Netz suchen. Der
  Systemprompt bringt einen kompakten Rahmen je Fach und Klassenstufe mit
  (KMK-Bildungsstandards, `logic/ai_curriculum.py`); Land, Buchkapitel oder
  Thema der Woche kommen über den Freitext.
* **Der Harness prüft, nicht die KI.** Jede Notiz der KI läuft einzeln durch die
  Import-Regeln. Id, Klasse, Fach, Sprache und Tag `ki` setzt LernTausch selbst.
  Fehlen danach Aufgaben, bekommt die KI in einer zweiten Runde die Fehlerliste.
  Gespeichert wird erst, wenn der Elternteil übernimmt.
* **Bilder als Referenz.** Die Aufgabe speichert nur einen Pfad
  (`/lerntausch/media/<hash>.<ext>`, `/local/...` oder `https://...`), das Bild
  liegt unter `<config>/www/lerntausch/`. Im Austauschformat darf ein Bild als
  `data:`-URL eingebettet sein; der Import speichert es. Der Pfad darf die
  Lösung nicht verraten.
* **Mehrsprachig** heißt hier: eine Sprache pro Aufgabe (`lang`), Generierung in
  der gewählten Sprache, Filter im Panel, und saubere deutsche und englische
  Oberflächentexte. Weitere Oberflächensprachen sind ein eigenes Paket.

### 15.2 Die Arbeitspakete

| AP | Inhalt | Dateien | Aufwand |
|----|--------|---------|---------|
| **AP82** | ✅ **Bilder an Aufgaben.** Feld `image` im Format (JSON und CSV), Upload im Panel je Aufgabe (`lerntausch/set_task_image`, PNG/JPEG/WebP/GIF bis 2 MB, Typ aus den Bytes), Speicher `www/lerntausch` als eigener statischer Pfad, eingebettete Bilder beim Import, Anzeige über der Frage in der Kinder-Karte. Das Aufgabenformular verliert die Zusatzfelder beim Speichern nicht mehr. | `logic/task_extras.py`, `task_images.py`, `task_transfer.py`, `ws_tasks.py`, `ws_payload_filter.py`, `card-*.ts`, `panel-images.ts` | M |
| **AP83** | ✅ **Aufgaben mit KI generieren.** Generator im Panel-Reiter „Aufgaben“ (Entität, Fach, Klasse, Anzahl, Sprache, Aufgabenarten, Wunsch), `lerntausch/generate_tasks`, Harness mit Formatregeln und Lehrplan-Rahmen, Einzelprüfung, Dubletten-Schutz, zweite Runde mit Fehlerliste, Vorschau mit Abwählen, „Übernehmen“ über den Import. Feld `subject` im Format. | `logic/task_generation.py`, `logic/ai_curriculum.py`, `ai_generation.py`, `panel-generate.ts` | L |
| **AP84** | ✅ **Mehrsprachigkeit.** Feld `lang` je Aufgabe, Sprachfilter im Panel, Sprachnamen über `Intl.DisplayNames`, neue Fächer übersetzt (`selector.task_subject`), rund 60 kaputte deutsche Texte (Optionen, Elternteil, Katalog-Aktion) neu geschrieben. | `translations/*.json`, `panel-strings-tasks.ts`, `panel-labels.ts` | S |

### 15.3 Offen

* Weitere Oberflächensprachen (z. B. Französisch, Türkisch, Ukrainisch) brauchen
  je eine vollständige `translations/<sprache>.json` -- auf Wunsch.
* Bilder beim Export einbetten (heute exportiert LernTausch den Pfad; für den
  Austausch zwischen Familien wäre `data:` praktischer).
* Bilder für die KI (Anhänge an `ai_task.generate_data`, z. B. ein Foto einer
  Buchseite) -- die Aktion kann das, der Generator noch nicht.

## 16. Arbeitsplan AP85-AP96 -- das Dashboard wird neu gebaut (2026-12-15)

### 16.1 Ausloeser

Der Nutzer hat das Dashboard als "gewachsenes System" benannt, das "nicht gerade dem
aktuellen Plan der Umsetzung" folgt. Der Befund bestaetigt das -- die Karte ist ueber
zehn Arbeitspakete (AP19, AP41, AP47-AP53, AP62, AP82) organisch gewachsen:

| # | Befund | Fundstelle |
|---|--------|------------|
| B1 | **Ein Element, drei Rollen.** Kind, Eltern-Freigaben und Eltern-Statistik haengen an *einer* Karte ueber zwei Schalter (`show_approvals`, `show_statistics`). Die Elternansicht verlangt trotzdem eine Kind-Auswahl, obwohl sie alle Kinder zeigt. | `frontend/src/lerntausch-cards.ts`, `card-config.ts` |
| B2 | **Die Elternkarte laedt den kompletten State** inkl. Task-Payloads (mit `correct`/`target`) und der gesamten Historie -- ueber `lerntausch/get_state`. Davon braucht sie einen Bruchteil. | `ws_payload_filter.filter_payload` |
| B3 | **Zustaende fehlen in der Karte:** `awaiting_approval` und `denied` existieren im Backend, fehlen aber in `Strings.phases` **und** in den Backend-Uebersetzungen -- das Kind sieht den rohen Schluessel `awaiting_approval`. | `frontend/src/card-model.ts`, `logic/workflow_phases.py` |
| B4 | **"Gesamt" in der Statistik** ist nur das Verlaufsfenster (Standard 30 Tage) -- die Beschriftung verspricht mehr. | `frontend/src/card-statistics.ts` |
| B5 | **Keine Gamification.** `Child.streak` (punitiver Klassen-Streak) und `lockout_count` sind die einzigen Fortschrittsdaten -- und sie stehen nicht auf der Karte. Punkte, Level, Serie, Abzeichen: nicht vorhanden. | `logic/models.py` |
| B6 | **Uebungs-/Belohnungsfortschritt** ("Anna: 6 von 10 geschafft") existiert nur im Panel, nie beim Kind. | `frontend/src/panel-exercises-view.ts` |
| B7 | **`card-model.ts` hat 505 Zeilen** -- ueber dem 500er-Budget des Repos. | `tests/test_line_budget.py` |
| B8 | **Die Karten senden kein `config_entry_id`** -- bei mehreren Eintraegen waere die WS-API kaputt. | `docs/ws_api.md` |
| B9 | **Frontend-Tests laufen gegen eine handgebaute DOM-Attrappe**, kein echtes DOM -- Animationen, Layout und echte Interaktion sind ungetestet. | `frontend/src/card-test-dom.ts` |
| B10 | **Sprachreste:** `de.json` enthaelt englische Saetze, `en.json` deutsche. | `translations/*.json` |

### 16.2 Entscheidungen

| Q | Frage | Entscheidung | Folge |
|---|-------|-------------|--------|
| **Q21** | Wie ist das Dashboard geschnitten? | **Zwei getrennte Karten**: `custom:lerntausch-child-card` und `custom:lerntausch-parent-card`. `custom:lerntausch-cards` bleibt als **Alias** der Kindkarte, damit bestehende Dashboards nicht brechen. | Die Elternkarte braucht **keine** Kind-Auswahl mehr; die Schalter `show_approvals`/`show_statistics` entfallen (der Alias ignoriert sie mit einem Hinweis). Das entspricht dem urspruenglichen Plan (AP20: "eine Elternkarte"). |
| **Q22** | Welche Technik baut das Frontend? | **Lit** (`lit` aus npm, wie Mushroom). | Echte Animationen, `ha-card` als Lit-Element, kein `innerHTML`-Ersetzen des ganzen Shadow-Roots. Bundle +~15 KB. |
| **Q23** | Welche Gamification gibt es? | **Punkte + Level**, **Tages-Serie** und **Abzeichen**. | Braucht ein neues Datenmodell am Kind (`logic/points.py`, `logic/badges.py`). |
| **Q24** | Wann bekommt das Kind Punkte? | **Erst nach der Freigabe.** `auto` (ohne Bestaetigung) sofort, `pending` erst bei `granted`; `denied` nie. | Konsistent mit der Leitplanke "ohne Freigabe keine Belohnung" (§13.4). |
| **Q25** | Wo stehen die Punkte? | **Nur im WebSocket-View**, nie im Entity-Attribut. | Konsequent mit AP35 (Geschwister-Leak). Preis: Mushroom-Nutzer sehen keine Punkte -- bewusst so. |
| **Q26** | Rechnet LernTausch die Punkte der Vergangenheit nach? | **Nein.** | Ein Bestandskind startet bei 0 Punkten; die Eltern sehen das als "Startwert". Ein Rueckrechnen waere eine stille Falschangabe. |
| **Q27** | Ist die Gamification auch strafend? | **Nein.** Die Serie ist rein positiv; `Child.streak` (Klassen-Serie) und `lockout_count` (Striche) bleiben unberuehrt und ungetrennt. | Kein "Serie verloren"-Rot. |
| **Q28** | Wird das Panel mitgezogen? | **Ja**, aber als **eigener AP**. Das Panel wird auf die Lit-Basis gezogen und an die neue Datenbasis angeglichen. | Der Kern (Karten + Gamification) ist v0.18.0; ist der Panel-Umbau zu schwer, wird er als v0.19.0 nachgezogen. |

### 16.3 Die Arbeitspakete

| AP | Inhalt | Dateien | Groesse |
|----|---------|---------|---------|
| **AP85** | ✅ Dieser Planabschnitt; die Entscheidungen Q21-Q28 festgehalten. | `docs/WORKINGPLAN.md`, `docs/STATUS.md` | S |
| **AP86** | ✅ **Das Bewertungsmodell in `logic/`.** `logic/points.py` (Level-Schwellen, Punkte, Tagesserie), `logic/badges.py` (abgeleitete Abzeichen), die neuen Felder am Kind (`points`, `total_solved`, `total_correct`, `day_streak`, `last_active_day` -- alle optional, damit alte Dokumente laden). | `logic/points.py`, `logic/badges.py`, `logic/models.py`, `logic/models_validation.py`, `logic/json_helpers.py`, `logic/__init__.py`, Tests | M |
| **AP87** | ✅ **Die Punkte werden vergeben.** `logic/scoring.py`: Punkte bei richtiger Antwort (`auto` sofort, `pending` erst bei der Freigabe), die Tagesserie ueber die HA-Zeitzone, die Zaehler `total_solved`/`total_correct`. Events `lerntausch_points_earned` und `lerntausch_level_up`. | `logic/scoring.py`, `logic/workflow.py`, `services_answers.py`, `websocket_answers.py`, `reward_events.py`, Tests | M |
| **AP88** | ✅ **Die Dashboard-Ansichten.** `ws_dashboard_view.py`: `child_dashboard_view()` und `parent_dashboard_view()` als Whitelists; der Befehl `lerntausch/get_dashboard` liefert je nach Rolle das passende Dokument; die Karten senden `config_entry_id` mit. | `ws_dashboard_view.py`, `ws_dashboard.py`, `websocket_api.py`, `docs/ws_api.md`, Tests | M |
| **AP89** | ✅ **Das Frontend-Fundament.** `lit` als Abhaengigkeit, `ui/theme.ts` (Design-Tokens auf den HA-Theme-Variablen), `ui/base-element.ts` (Lit-Basisklasse: `hass`, `setConfig`, Fehlergrenze), `ui/i18n.ts` (ReactiveController fuer die Backend-Uebersetzungen); vitest auf `happy-dom` umgestellt, die DOM-Attrappe `card-test-dom.ts` entfaellt. | `frontend/package.json`, `frontend/src/ui/*`, `frontend/vitest.config.ts`, Tests | M |
| **AP90** | ✅ **Die Kindkarte neu.** Kopf mit Level und Serie, Fortschrittsbalken, Aufgabenblock (Multiple-Choice als Kacheln, Zahlenfeld mit Tastatur), **alle** Zustaende inkl. `awaiting_approval`/`denied`/`expired`, Belohnungszeile mit dem Uebungsstand, Abzeichenleiste, Erfolgs- und Level-up-Animation, Countdown bei Sperre und Ablauf. | `frontend/src/child-card/*`, `frontend/src/index.ts`, Tests | L |
| **AP91** | ✅ **Die Elternkarte neu.** Freigabe-Stack mit dem Kontext "was loest das aus?", Primaer- und Sekundaer-Buttons, Bulk-Freigabe, Kinder-Uebersicht mit Schnellaktionen, Wochenstatistik als Balken, ein Satz statt einer leeren Seite fuer Nicht-Elternkonten. | `frontend/src/parent-card/*`, `frontend/src/index.ts`, Tests | L |
| **AP92** | ✅ **Die alte Karte wird abgeloest.** `custom:lerntausch-cards` wird zum Alias der Kindkarte, die Schalter `show_approvals`/`show_statistics` entfallen mit einem Hinweis; zwei Picker-Eintraege ("LernTausch -- Kind", "LernTausch -- Eltern"); die Beispiel-Dashboards werden neu, `tests/test_examples.py` angepasst. | `frontend/src/legacy-card.ts`, `frontend/src/index.ts`, `docs/beispiele/*`, `tests/test_examples.py` | M |
| **AP93** | ✅ **Das Panel.** Die Design-Tokens der Karten (`panel-style.ts`), der Punktestand der Kinder in der Tabelle (`ws_config_view.py`) und das Panel-Element als **Lit-Element** (`panel.ts`): der Render-Key entfaellt, und die Teil-Render der Task-Seite schreiben nach dem Render von Lit, so dass das Suchfeld beim Tippen seinen Cursor behaelt. Die Tests des Panels laufen gegen ein echtes DOM. | `frontend/src/panel/*`, Tests | L |
| **AP94** | ✅ **Die Einstellungen.** Der Options-Dialog bekommt die Punkte-Regeln (Punkte je richtiger Antwort, Bonus im ersten Versuch, Serienbonus, Tagesziel) und den Abzeichen-Schalter; die vorhandene `color_palette` wird die Akzentfarbe der Karten. | `logic/options.py`, `flow_options.py`, `flow_schemas.py`, `translations/*`, Tests | M |
| **AP95** | ✅ **Absicherung.** vitest fuer die neuen Karten (Logik und Markup mit echtem DOM), pytest fuer Punkte, Abzeichen und die WS-Rechte, ein **Leak-Test** (keine Antwortfelder in den Dashboard-Ansichten), String-Vollstaendigkeit DE/EN, Zeilenbudget. | Tests | M |
| **AP96** | ✅ **Doku und Release v0.18.0.** README mit den neuen Karten, Elternanleitung (Freigabe, Punkte, Serie, Abzeichen), `docs/RELEASE-v0.18.0.md`, `CHANGELOG.md`, `docs/STATUS.md`, die Beispiel-Dashboards und der Migrationshinweis. | `README.md`, `docs/*`, `CHANGELOG.md` | M |

### 16.4 Reihenfolge

```
AP85 (Plan)  ->  AP86 (Punkte, Level, Abzeichen)  ->  AP87 (Punkte vergeben)
        ->  AP88 (Dashboard-Ansichten)  ->  AP89 (Lit-Fundament)
        ->  AP90 (Kindkarte)  ->  AP91 (Elternkarte)  ->  AP92 (Alias, Migration)
        ->  AP93 (Panel)  ->  AP94 (Einstellungen)  ->  AP95 (Tests)  ->  AP96 (Release)
```

### 16.5 Leitplanken

* **Keine Antwort in einer Karten-Ansicht.** Die Dashboard-Ansichten benutzen dieselbe
  Whitelist-Disziplin wie `ws_payload_filter`: `correct`, `target`, `expected`,
  `answers` und `word` kommen nie mit.
* **Keine Punkte im Entity-Attribut.** Entity-Attribute sind fuer jeden Benutzer
  sichtbar (Geschwister eingeschlossen) -- die Punkte bleiben im WebSocket-View.
* **Kein Rueckrechnen, kein Bestrafen.** Punkte zaehlen ab der Einfuehrung, die
  Serie ist positiv, und die Klasse senkt sich weiterhin nach zwei Fehlern.
* **Ein Render, eine Anmeldung.** Die Karten lesen `hass.states` oder genau eine
  WebSocket-Anmeldung; kein `callWS` je Render (WORKINGPLAN §5 Regel 6).
* **Die Rechte bleiben beim Backend.** Die Karten zeigen nur, was das Dokument
  traegt; ein Kind sieht nie ein Geschwister.

## 17. Arbeitsplan AP97 -- der Picker zeigt nur die aktuellen Karten (2026-12-15)

### 17.1 Ausloeser

Der Nutzer meldete: in der Karten-Auswahl stehen "viele veraltete Karten", und er
weiss nicht, welche davon er nehmen soll. Der Befund ist nicht die Auswahl selbst,
sondern das, was **in** ihr steht:

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | Die Auswahl des Dialogs "Zum Dashboard hinzufuegen" ist nach **Entitaet** oder **Karte** getrennt. Der Reiter "Nach Entitaet" listet die **Entitaeten** der Integration (`sensor.<kind>_status`, `number.<kind>_grade`, `button.<kind>_offer_challenge`) und die Update-Entitaet des Markplatzes -- **keine** Karte. Wer dort "LernTausch" sucht, findet Bausteine, keine fertigen Karten. | HA 2026.6+ (Dialog "Add to dashboard") |
| P2 | Ein **Modul einer aelteren Version** kann zur selben Zeit im Browser sein: die Assets werden einmal pro Prozess in einen Snapshot kopiert, ein Update ohne Neustart liefert weiter den alten Stand. Dessen Picker-Eintrag ("LernTausch", der Kartentyp von v0.17) steht dann neben den beiden neuen, ohne zu sagen, welcher der gueltige ist. | `frontend_resources.py` (`_create_asset_snapshot`), `frontend/src/index.ts` |
| P3 | Das Modul pusht seine Picker-Eintraege **ohne Duplikat-Schutz** und definiert seine Custom Elements **ohne Guard**. Ein zweites Laden (eine zweite Modul-URL, eine Dashboard-Ressource) laesst `customElements.define` mit `NotSupportedError` werfen -- das Modul stirbt, und **keine** Karte erscheint in der Auswahl. | `frontend/src/index.ts` |

### 17.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP97** | ✅ **Die Registrierung ist idempotent.** `frontend/src/registration.ts`: `defineOnce` (ein Element wird einmal definiert), `upsertEntry` (ein Eintrag desselben Typs wird **ersetzt**), `pruneEntries` (die Eintraege von LernTausch, die dieser Build nicht anbietet, werden **entfernt** -- die Karte selbst bleibt als Alias registriert). `index.ts` nutzt die drei Helfer und raeumt den Picker zusaetzlich beim `load` auf: ein aelteres Modul kann **nach** diesem geladen werden. Der Vertragstest pinnt das Verhalten am gebauten Modul, vitest die Helfer. | `frontend/src/registration.ts` (neu), `frontend/src/registration.test.ts` (neu), `frontend/src/index.ts`, `tests/ha/test_frontend_card.py`, `docs/STATUS.md`, `CHANGELOG.md` | S |

### 17.3 Leitplanken

* **Die Karten der Vergangenheit bleiben registriert.** `custom:lerntausch-cards`
  wird nur aus der **Auswahl** entfernt (AP92) -- ein Dashboard, das von Hand
  geschrieben wurde, laeuft weiter.
* **Nur eigene Eintraege werden angefasst.** `pruneEntries` filtert nach dem
  Praefix `custom:lerntausch-`; die Karten anderer Plugins bleiben unberuehrt.


## 18. Arbeitsplan AP98 -- der Genehmiger ist waehlbar (2026-12-16)

### 18.1 Ausloeser

Der Nutzer meldete: auf der Belohnungsseite des Panels laesst sich fuer ein Kind
kein Genehmiger waehlen („bitte waehlen", keine Eintraege), obwohl es Eltern in
ChoreOps und in LernTausch gibt.

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | ChoreOps legt fuer einen Genehmiger **keine Entitaet** an (nur Assignees bekommen Sensoren, siehe `sensor.py` der 1.6.0/HEAD-Quelle); die Entitaets-Registry kann Genehmiger-Namen daher nicht liefern. Die Liste `ChoreOpsCatalog.approvers` war im echten ChoreOps immer leer. | `choreops_entities.py` (`_named_objects`), ChoreOps `sensor.py` |
| P2 | Das Formular unter *Konfigurieren* und die Belohnungsseite des Panels speisen die Auswahl aus genau dieser leeren Liste. Ein gespeicherter oder eingetippter Name wurde zudem von `save_choreops_child` gegen die leere Liste geprueft. | `flow_choreops_schema.py`, `reward_links.py`, `panel-rewards-view.ts` |

### 18.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP98** | ✅ **Die Elternkonten sind die Genehmiger-Liste.** `flow_approvers.parent_names` liefert die Anzeigenamen der Konten, die nicht zu einem Kind des Eintrags gehoeren (dieselbe Liste wie der Eltern-Dialog, ohne „(Elternkonto)"-Zusatz). `choreops_catalog(..., extra_approvers=...)` haengt sie an die Namen, die ChoreOps selbst zeigt; `flow_choreops` und `reward_links.choreops_choices`/`save_choreops_child` reichen sie durch. `choreops_choices` ist dafuer `async` geworden. Der eintippbare Name bleibt. | `flow_approvers.py`, `choreops_entities.py`, `flow_choreops.py`, `reward_links.py`, `ws_config.py`, `flow_choreops_schema.py`, `frontend/src/panel-strings-rewards.ts`, `translations/*`, Tests, Doku | S |

### 18.3 Leitplanken

* **Der Name ist nur eine Beschriftung.** ChoreOps' `approve_reward` nimmt
  `approver_name` fuer Protokoll und Benachrichtigung; die Rechte prueft es am
  `context.user_id` des entscheidenden Kontos. Ein Elternname ist damit ein
  gueltiger Wert, auch wenn ChoreOps ihn nicht als eigenes Profil kennt.
* **Konten von Kindern bleiben draussen.** `parent_names` filtert ueber
  `child_account_ids` dieselben Konten heraus wie der Eltern-Dialog.
* **Nichts wird geraten.** Bleibt die Liste leer (kein Elternkonto), bleibt das
  Feld leer und ein Name kann weiterhin eingetippt werden.


## 19. Arbeitsplan AP99 -- „Jetzt verbinden" antwortet (2026-12-16)

### 19.1 Ausloeser

Der Nutzer meldete wörtlich: „ich klicke hier auf Jetzt verbinden .. aber es
passiert nichts !!!". Die Warnung der Belohnungsseite (v0.18.6) sagt, ein Kind
sei nicht mit ChoreOps verknüpft, und bietet den Knopf, der zum Formular
*Kinder mit ChoreOps verbinden* führt.

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | Der Knopf kann **nur scrollen**. Auf einem hohen Bildschirm (Desktop-Fenster, Tablet im Querformat) passt die ganze Seite in das Fenster: es gibt **null** Pixel zu scrollen, der Klick bleibt ohne jede Rückmeldung. Gemessen im echten Home Assistant: Viewport 1150 px -> scrollbarer Bereich 0 px, Bewegung 0 px; Viewport 760 px -> Bewegung 302 px. | `frontend/src/panel-rewards.ts` (`r-goto-children`), `frontend/src/panel-style.ts` |
| P2 | Das Sprungziel ist **nicht fokussierbar**: ohne `tabindex` bleibt der Fokus beim Knopf, ein Screenreader sagt nichts, und die Tastatur bleibt stehen. | `frontend/src/panel-rewards-view.ts` (`childrenBlock`) |
| P3 | Die Blockvariante „ChoreOps installiert, aber keine Instanz" hatte **keine** `id`, obwohl die Warnung auf dasselbe Formular zeigt. | `frontend/src/panel-rewards-view.ts` |

Nicht bestaetigt: „der Browser zeigt eine alte Fassung" -- das gebaute Modul von
v0.18.6 und v0.18.7 ist Byte für Byte die Quelle (bis auf die Kommentare der
`node_modules`-Pfade), und in einem echten Home Assistant (2026.11.0, Panel unter
`/lerntausch` und `/lerntausch?config_entry=…`) **ruft** der Klick die Funktion
auch auf; es fehlt nur die Sichtbarkeit.

### 19.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP99** | ✅ **Der Sprung zeigt eine Wirkung.** `mark(target)`: das Formular bekommt den Fokus (`tabindex="-1"`, `focus({ preventScroll: true })`) und für 1,6 s einen Rahmen (`@keyframes rw-jump`, `--accent-color`; `prefers-reduced-motion` laesst den Rahmen stehen). Das Ziel steht in beiden Varianten des Blocks die `id`, `scroll-margin-top` haelt Abstand zum Rand. Zwei Tests: einer an der Funktion, einer am echten Panel-Element (Klick im Shadow-Root -> Sprung + Rahmen). | `frontend/src/panel-rewards.ts`, `frontend/src/panel-rewards-view.ts`, `frontend/src/panel-style.ts`, `frontend/src/panel-rewards.test.ts`, `frontend/src/panel-element.test.ts`, `docs/STATUS.md`, `CHANGELOG.md` | S |

### 19.3 Leitplanken

* **Re-renderfaehig.** Das Panel schreibt seine Seite als String; die Klasse sitzt
  auf dem Element und nicht im Markup, weil der Sprung keine Zustandsaenderung
  ist -- der String bleibt identisch, Lit tauscht das DOM also nicht aus.
* **Ein Klick, keine Daten.** Der Knopf aendert nichts an der Konfiguration; er
  fuehrt nur hin. Das Speichern bleibt dem Formular vorbehalten.
* **Zweiter Klick startet erneut.** `classList.remove` + Reflow + `add` startet die
  Animation neu, sonst waere ein abermaliges Klicken schon wieder „nichts".

## 20. Arbeitsplan AP100 -- mehrere Genehmiger je Kind (2026-12-16)

### 20.1 Ausloeser

Der Nutzer fragte: „wir haben mehrere Eltern -- bei mir kann ich nur **einen**
Genehmiger eintragen". Die Zuordnung (`choreops_link`) kennt den Genehmiger pro
Elternteil seit AP76 (`parent_approvers`), aber keine Oberflaeche hat ihn je
geschrieben oder gezeigt: `docs/choreops_api.md` §8.5 hielt fest „the form does
not offer it yet".

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | Der Schreibweg der Belohnungsseite nahm `parent_approvers` **nicht** entgegen: das Schema von `lerntausch/save_choreops_child` kannte den Schluessel nicht, und `save_choreops_child` baute die Zuordnung ohne ihn. | `ws_rewards.py`, `reward_links.py` |
| P2 | Das Dokument der Panel-Seite zeigte die Tabelle **nicht**: `_link_view` gab Approver, Punkte und Bonus -- nicht die Genehmiger je Elternkonto. Eine gespeicherte Tabelle konnte die Seite also nicht anzeigen. | `ws_config_view.py` |
| P3 | Die Seite kannte die Eltern**konten** nicht: `choreops.approver_suggestions` liefert nur Anzeigenamen. Adressiert wird die Tabelle aber **nach Konto** (`approver_for_decision(link, ha_user_id)`), den Feldern fehlte also der Schluessel. | `choreops_approvers.py`, `ws_config.py` |
| P4 | Die normalisierten Daten einer Zuordnung hielten `parent_approvers` als **Tuple von Paaren**. Ein Subentry speichert, was es bekommt: daraus wird JSON-**Liste**, und `_parent_approvers` verlangt eine Zuordnung -- dieselbe Zuordnung war nach dem Speichern nicht mehr lesbar. | `logic/choreops_link.py` |

Nicht betroffen: die Genehmiger **pro Aufgabe** (`options["approvers"]` einer
Regel) -- die waren schon immer eine Liste.

### 20.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP100** | ✅ **Jeder Elternteil bestaetigt in seinem eigenen Namen.** Das Modell bleibt: `approver_name` ist der Genehmiger der Zuordnung, `parent_approvers` der Genehmiger **pro Elternkonto**. `normalise_choreops_link_data` haelt die Tabelle jetzt als **Zuordnung** (P4), `choreops_link_from_subentry` sortiert sie beim Lesen. Der Schreibweg nimmt `parent_approvers` entgegen: eine leere Zeile nimmt den eigenen Genehmiger dieses Kontos **weg**, ein Call **ohne** Schluessel laesst die gespeicherte Tabelle stehen (das Formular unter *Konfigurieren* kennt sie nicht), ein Umzug auf eine andere ChoreOps-Instanz laesst sie fallen -- die Namen gehoeren zur alten. Ein Kinderkonto als Elternkonto wird verweigert, ein Name ueber 80 Zeichen auch. `choreops_approvers.parent_account_choices` liefert die Konten **mit ihrer id** (derselbe Kreis wie die Vorschlaege: Administratoren und die Eltern des Eintrags, ohne Kinder- und Systemkonten), `_link_view` zeigt die Tabelle. Die Belohnungsseite zeichnet unter dem Genehmiger der Zuordnung **eine Zeile pro Elternkonto** -- und zwar nur, wenn mehr als eines bestaetigen kann; sonst ist das eine Feld alles. Der Knopf *entfernen* leert eine Zeile, das gebaute Panel schickt die Tabelle dann ohne diesen Eintrag. `reward_links.py` haette die 400 Zeilen gesprengt: der Kind-Teil lebt in `reward_children.py`. | `logic/choreops_link.py`, `reward_children.py`, `reward_links.py`, `ws_rewards.py`, `ws_config.py`, `ws_config_view.py`, `choreops_approvers.py`, `frontend/src/panel-rewards.ts`, `frontend/src/panel-rewards-view.ts`, `frontend/src/panel-model.ts`, `frontend/src/panel-pages.ts`, `frontend/src/panel-strings-rewards.ts`, `frontend/src/panel-style.ts`, `translations/de.json`, `translations/en.json`, Tests, Doku | M |

### 20.3 Leitplanken

* **Ein Modell, zwei Schreibwege.** Panel und das Formular unter *Konfigurieren*
  schreiben dieselbe Zuordnung; weil der Schluessel des Panels optional ist,
  kann das Formular von ausserhalb nichts kaputt machen.
* **Konto, nicht Name.** Die Tabelle adressiert das Home-Assistant-Konto des
  Elternteils, denn ChoreOps prueft die Rechte am Konto
  (`is_user_authorized_for_action`); der Name ist nur das, was in seinem
  Protokoll steht (`choreops_report.actor_name`).
* **Ein Kind ist kein Elternteil.** Das Konto eines Kindes wird in der Tabelle
  verweigert -- dasselbe Kriterium wie im Eltern-Dialog (`child_account_ids`).
* **JSON-sicher.** Was normalisiert wird, muss unveraendert zurueckzulesen sein;
  der Test dreht die Daten durch `json.loads(json.dumps(...))`.
* **Kein neuer Knopf.** Die Zeilen haengen am bestehenden *Speichern* des
  Kind-Formulars, und ohne mehrere Elternkonten ist die Seite genau wie vorher.


## 21. Arbeitsplan AP101 -- alle Eltern entscheiden (2026-12-17)

### 21.1 Ausloeser

Der Nutzer wollte die Genehmiger-Eingabe auf der Seite **Belohnungen** loswerden:
„bei uns entscheiden alle Eltern, jeder in seinem eigenen Namen". Bis v0.19.3
musste jede Familie pro Kind einen ChoreOps-Genehmiger und dazu eine Tabelle je
Elternkonto pflegen -- obwohl ChoreOps die Rechte ohnehin am Home-Assistant-
Konto des entscheidenden Elternteils prueft und der Genehmigername nur eine
Beschriftung fuer Protokoll und Benachrichtigung ist.

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | Die Belohnungsseite und das Formular unter *Konfigurieren* verlangten einen Genehmiger (`approver_name`) und boten je Elternkonto eine weitere Zeile (`parent_approvers`) an. | `frontend/src/panel-rewards.ts`, `panel-rewards-view.ts`, `panel-model.ts`, `panel-pages.ts`, `flow_choreops_schema.py`, `choreops_approvers.py` |
| P2 | `ChoreOpsLink` trug `approver_name` und `parent_approvers` und loeste den Namen ueber eine Kaskade auf; ein fehlender Name blockierte den Aufruf als `choreops_link_broken`, obwohl ChoreOps nur den Kontonamen braucht. | `logic/choreops_link.py`, `choreops_report.py`, `choreops_reward_runner.py` |
| P3 | Die Pending-Approval-Anfrage ging nur an die Eltern mit eigenem Benachrichtigungsziel; wer kein Ziel hatte, erreichte die Anfrage nicht. | `notify_helper.py`, `services_challenges.py` |
| P4 | Die `approval`-Note der Elternseite hiess „eine Antwort wartet", erschien aber schon fuer jedes beliebige Ergebnis und jeden Lockout -- auch wenn niemand zu bestaetigen hatte. | `notify_notes.py` |

### 21.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP101** | ✅ **Alle Eltern entscheiden in ihrem eigenen Namen.** Die Belohnungsseite hat nur noch die ChoreOps-Instanz und das ChoreOps-Konto des Kindes; `save_choreops_child` nimmt keinen Genehmiger und keine Tabelle mehr entgegen. `normalise_choreops_link_data` liest die alten Schluessel `approver_name` und `parent_approvers` als `LEGACY_APPROVER_KEYS` und verwirft sie, damit alte Zuordnungen ohne „unknown keys" laden; das Formular ignoriert eingereichte Altfelder. Der ChoreOps-Aufruf (`approve_reward`, `disapprove_reward`, `apply_bonus`) nennt den Anzeigenamen des entscheidenden Home-Assistant-Kontos (`choreops_report.actor_name`), beim Ablauf und in der Bruecke `"LernTausch"`; die Rechte prueft ChoreOps ueber `context.user_id`. Die Pending-Approval-Anfrage (`push_approval_notifications`) geht nach einer Antwort an **alle** Elternziele des Eintrags, `parent_facing_notes` zeigt die `approval`-Note nur noch bei tatsaechlich wartenden Antworten oder Reparatur-Hinweisen. Die Genehmiger-Vorschlaege und die Elternkonten-Liste verschwinden aus `get_config` (`ws_config.py`, `ws_config_view.py`); `ChoreOpsCatalog.approvers` bleibt als ChoreOps-Spiegelung. `choreops_approvers.py` wird geloescht, `flow_approvers.parent_names` und `choreops_catalog(..., extra_approvers=...)` fallen weg. | `logic/choreops_link.py`, `logic/api_rewards.py`, `choreops_report.py`, `choreops_reward_runner.py`, `reward_children.py`, `ws_rewards.py`, `ws_config.py`, `ws_config_view.py`, `flow_choreops_schema.py`, `flow_choreops.py`, `flow_approvers.py`, `flow_errors.py`, `choreops_entities.py`, `notify_notes.py`, `notify_helper.py`, `services_challenges.py`, `frontend/src/panel-rewards.ts`, `panel-rewards-view.ts`, `panel-model.ts`, `panel-pages.ts`, `panel-strings.ts`, `panel-strings-rewards.ts`, `panel-strings-notes.ts`, `panel-i18n.ts`, `panel-style.ts`, `translations/de.json`, `translations/en.json`, Tests, Doku | M |

### 21.3 Leitplanken

* **Das Konto entscheidet, nicht der Name.** Jedes Elternkonto darf bestaetigen
  und traegt dabei sein eigenes Konto in den Aufruf ein; der Name ist nur die
  Beschriftung fuer ChoreOps' Protokoll.
* **Alte Daten bleiben lesbar.** `LEGACY_APPROVER_KEYS` wird beim Lesen
  akzeptiert und verworfen; eine Zuordnung aus v0.19.x bricht nicht.
* **Keine erfundene Anfrage.** Die `approval`-Note erscheint nur, wenn wirklich
  eine Antwort auf eine Bestaetigung wartet -- oder ein Reparatur-Hinweis zu
  sehen ist.
* **Alle Eltern erreichen.** Die Anfrage geht an jedes Elternziel des Eintrags,
  nicht nur an das erste oder an ein fest eingetragenes Konto.

## 22. Arbeitsplan AP102 -- die Panel is easy to read (2026-12-17)

### 22.1 Ausloeser

Der Nutzer wanted the admin pages overhauled: "überarbeite das design der
adminseiten .. da sind checkboxen, die sind riesieg .. verbessere die
Bedienbarkeit durch klares intuitives design". Read together with
[dashboard_integration](dashboard_integration.md).

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | `.toolbar input` gaive every input a Width of 220px and a Height of 36px -- a Checkbox in a Toolbar was a Band across the Page. | `frontend/src/panel-style.ts`, `panel-sets.ts`, `panel-exercises-view.ts`, `panel-assignments-view.ts`, `panel-generate.ts` |
| P2 | Die Tables had no rhythm: no tinted Row, no highlight, and the Column of a Tick and of a Number stretched with the Text. | `frontend/src/panel-style.ts`, `panel-tasks-view.ts`, `panel-sets.ts`, `panel-pages.ts`, `panel-generate.ts` |
| P3 | The Panel gaive every rule its own Radius, Padding and Colour again -- the design tokens of the Cards (AP93) were named nowhere. | `frontend/src/panel-style.ts`, `frontend/src/ui/theme.ts` |
| P4 | The Picker of tasks forced one Line per Task with a `<br>`; the Form one was editing was a dashed Box, and a question before a Deleting only a Border. | `frontend/src/panel-exercises-view.ts`, `frontend/src/panel-style.ts` |

### 22.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP102** | ✅ **Die Panel is easy to read now.** `PANEL_STYLE` is reworked and names the **design tokens** of the Cards in `:host` -- same Radius, same touch targets, same Colours, so the Page under *Settings* looks like the Dashboard. A Checkbox is a **Tick Box of 20px** (`appearance: none`, outlined when off, filled in `--lt-primary` when on) with its Label beside it, and the Field of the Toolbar names itself `input:not([type="checkbox"])` out -- the Tick never gets a Width again; at `pointer: coarse` becomes the Box 26px big. Die Tables: every second Row is tinted, the Row under the Pointer is highlighted, and the Columns get their Marker class (`class="pick"`, `class="number"`, `class="center"`). The Toolbar is a row of Fields of one Height, the Label above its Field, a Number as wide as needed only. The Form you are filling in is a Card with an accent Border, the Question before a Deleting a Card with an error Border, and the Switches of the Parents Page are `class="flag yes\|no"`. The Picker of the Exercises Page wraps and drops its `<br>`. | `frontend/src/panel-style.ts`, `frontend/src/panel-tasks-view.ts`, `panel-sets.ts`, `panel-pages.ts`, `panel-generate.ts`, `panel-exercises-view.ts`, `panel-exercises.test.ts`, Doku | S |

### 22.3 Leitplanken

* **Behaves unchanged.** No Command, no Field and no Action changed: the Markup
  keeps its `data-*` everywhere, only Classes for the Stylesheet and one
  `<br>` went.
* **The Theme stays.** Every Colour comes from a Home-Assistant Theme variable
  with a fallback; a dark Theme stays dark and an accent Colour comes through.
* **A Tick stays a Tick.** A Checkbox is a Box, never a Field -- a Band across
  the Page is not possible again.
* **A touch gets its size.** At a Screen that gets touched grow the Tick and
  the Buttons of a Row to a touch target.

## 23. Arbeitsplan AP103 -- die Klassenstufe gets configured and counts itself up (2026-12-18)

### 23.1 Ausloeser

The user asked for the class of a child: "das Kind has eine Klassenstufe -- lets
a parent set the class in the settings of the child, it is raised automatically
every school year, and the manual adjustment still exists". Read together with
[dashboard_integration](dashboard_integration.md) and §6 Q13.

| # | Befund | Fundstelle |
|---|--------|------------|
| Q1 | The class was **not configurable**: the form asked for the **birth year** only, and the class followed from it. A child that changes school or enters school at another age had no way to say so. | `logic/school.py`, `flow_selectors.py`, §6 Q13 |
| Q2 | The school year started on **1 August**. German schools start in September, so die Klassenstufe moved one month too early. | `logic/school.py::SCHOOL_YEAR_START` |
| Q3 | `grade` was **state only**: `lerntausch_set_child_grade` wrote the class into the stored document, and saving the child subentry derived the class from the birth year again -- the correction was lost on the next save. | `logic/children.py`, `logic/config_document.py` |

### 23.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP103** | ✅ **The class is configured and counts up on its own.** `SCHOOL_YEAR_START` becomes `(9, 1)`. One child subentry stores the **class** the parent named together with the **school year it was anchored to**: the effective class is that class plus the school years that elapsed since the anchor, clamped to 1..12 (`logic/school.py::class_after_school_year_change`, `configured_class`, `effective_grade` -- one rule for class and birth year, so the birth year is the fallback of the class). The child form gains a `grade` **NumberSelector** (1..12, `flow_selectors.py`); its anchor is written by the flow (`flow_schemas.py::child_data_from_form`), never typed, and die suggestions show the **effective** class (`child_form_values`). The **add** step refuses a form that names neither class nor birth year (`flow_subentries.py`, `flow_errors.py::class_required`, `invalid_grade`). The birth year stays as the fallback of a child whose settings leave the class empty, so an entry configured before v0.27.0 reads unchanged. The config export writes both keys -- JSON (`config_document.py`) and CSV (`CSV_COLUMNS`, plus `CSV_LEGACY_COLUMNS` accepted when reading) -- and pairs the class of **today** with the anchor of the school year that runs **today**, so an import does not count the class up twice. `Child.grade_school_year` is a model field of its own (`logic/models_child.py`): config, never stored in the state document, so the count-up follows `date.today()` and needs no coordinator change. The knob `number.grade` and `lerntausch_set_child_grade` keep working as the correction of one school year. Frontend unchanged -- die card already showed the class; only rebuilt. | `logic/school.py`, `logic/children.py`, `logic/validation.py`, `logic/models_child.py`, `logic/api_state.py`, `logic/api_config.py`, `logic/config_document.py`, `logic/config_document_csv.py`, `flow_selectors.py`, `flow_schemas.py`, `flow_subentries.py`, `flow_errors.py`, `translations/{en,de}.json`, `number.py`, Tests, Doku | M |

### 23.3 Leitplanken

* **Alte Entries laden unchanged.** A child that names no class still gets it from the birth year; the two class keys stay out of the subentry, and `CONFIG_DOCUMENT_VERSION` stays 1. A CSV with the header of an older version (`CSV_LEGACY_COLUMNS`) is still read.
* **No double counting.** Every export pairs the class of **today** with the anchor of **today's** school year -- never the stale anchor the settings carried.
* **Manual adjustment stays.** The knob and the service write the class into the stored state and are read until the subentry is saved again; the wording of both says so.
* **The class stays in the school.** `class_after_school_year_change` clamps to `MIN_GRADE`..`MAX_GRADE`, and a class without an anchor -- the one a state document carries -- is kept.
* **The old error strings stay.** "below the lowest class"/"above the highest class" and the `class_out_of_range` key survive unchanged, so an older translation still reads.

## 24. Arbeitsplan AP104 -- Bedienung und Barrierefreiheit feiner (2026-12-20)

### 24.1 Ausloeser

Der Nutzer bat um einen Blick auf Design und Bedienfreundlichkeit und was man
daran verbessern kann. Die Pruefung fand mehrere Stellen, an denen die Karten
und das Panel unnötig umstaendlich oder fuer Screenreader/Touch schwach waren.

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | Das Antwortfeld der Kinderkarte hatte immer `inputmode="numeric"` -- auch bei Textaufgaben (`vocab`). | `frontend/src/child-card/child-card.ts` |
| P2 | Das Urteil stand unten hinter Noten und Abzeichen; Badges hatten nur einen `title`; neben einem echten Zustand stand zusaetzlich „Keine offene Aufgabe.". | `frontend/src/child-card/child-card.ts` |
| P3 | „Alle freigeben" der Elternkarte schrieb ohne Rueckfrage sofort alle Antworten; die Wochenbalken hatten nur Tooltips. | `frontend/src/parent-card/parent-card.ts` |
| P4 | Die Panel-Tabs waren nicht mit ihrer Seite verbunden und nicht per Pfeiltasten bedienbar; Generator, Tags und Austausch standen offen unter der Tabelle; „Neu laden" war der auffaelligste Knopf. | `frontend/src/panel-view.ts`, `panel.ts`, `panel-style.ts`, `panel-tasks-view.ts` |

### 24.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP104** | ✅ **Feinschliff an Karten und Panel.** Die Kinderkarte waehlt `inputmode` nach `challenge.kind` (`math` numerisch, sonst Text), zeigt das Urteil direkt unter der Aufgabe, benennt Abzeichen per `role="img"`/`aria-label` und laesst den doppelten Leerhinweis weg. Die Elternkarte fragt vor „Alle freigeben" mit der Zahl der wartenden Antworten nach und fasst die Wochenbalken in `aria-label` zusammen. Das Panel verbindet Tabs und Seite per `aria-controls`/`aria-labelledby`/`role="tabpanel"`, bedient die Tabs mit Pfeiltasten/Pos1/Ende, klappt die drei Werkzeuge der Aufgabenseite in `details` unter die Tabelle, macht „Neu laden" zum Sekundaerknopf, markiert den Reset-Link als Warnung, laesst die Tab-Leiste horizontal scrollen und vergroessert Tabellenknoepfe auf Touch-Geraeten auf 44 px. | `frontend/src/child-card/child-card.ts`, `frontend/src/parent-card/parent-card.ts`, `frontend/src/panel.ts`, `panel-view.ts`, `panel-style.ts`, `panel-tasks-view.ts`, `panel-generate.ts`, `panel-tags.ts`, `panel-exchange.ts`, `ui/i18n.ts`, `translations/{de,en}.json`, Tests, Doku | M |

### 24.3 Leitplanken

* **Keine neuen Befehle.** Markup, Daten und WebSocket-Vertrag bleiben; nur
  Darstellung, Tastaturfuehrung und Zugaenglichkeit aendern sich.
* **Die Tastatur passt zur Aufgabe.** Zahlen bleiben numerisch, Text bleibt
  Text -- `inputmode` folgt dem Aufgaben-Typ.
* **Destruktives und Massenhaftes fragt nach.** „Alle freigeben" und die
  Reset-Seite bleiben nicht versehentlich ausloesbar.
* **Die Tabelle bleibt zuerst sichtbar.** Werkzeuge stehen erreichbar, aber
  eingeklappt unter den Aufgaben.

## 25. Arbeitsplan AP105 -- Version 1.0.0 (2026-12-20)

### 25.1 Ausloeser

Der Nutzer bat darum, die Version auf v1.0.0 zu ziehen. Es ist ein reiner
Versionsschritt nach den Regeln des Repos: alle neun Versionsmarker, der
gebaute Frontend-Stand, Release-Notizen und Changelog.

| # | Befund | Fundstelle |
|---|--------|------------|
| P1 | Die Version stand auf 0.34.0; ein 1.0-Schnitt verlangt alle neun Marker und einen neuen Build. | `scripts/check_version.py`, `docs/STATUS.md` |

### 25.2 Das Arbeitspaket

| AP | Inhalt | Dateien | Groesse |
|----|--------|---------|---------|
| **AP105** | ✅ **Version 1.0.0.** Alle neun Versionsmarker nennen 1.0.0, der Frontend-Bundle wird mit der neuen Version neu gebaut, `docs/RELEASE-v1.0.0.md` und der Changelog-Abschnitt beschreiben den Schritt als stabile Freigabe des Stands von v0.34.0. Kein Verhalten aendert sich. | `manifest.json`, `const.py`, `pyproject.toml`, `frontend/package.json`, `frontend/src/card-model.ts`, `frontend/lerntausch-cards.js`, `README.md`, `docs/STATUS.md`, `docs/RELEASE-v1.0.0.md`, `CHANGELOG.md`, `docs/WORKINGPLAN.md` | S |

### 25.3 Leitplanken

* **Nur die Version.** Keine funktionalen Aenderungen an Karten, Panel oder
  Backend.
* **Alle neun Marker.** `scripts/check_version.py` prueft Manifest,
  Cache-Handle, Paketversionen, Modulversion, die zwei Bannerwerte im Build,
  README und STATUS.
* **Erst gruen, dann live.** Branch, PR, Checks, Merge; der Auto-Release-Workflow
  taggt und veroeffentlicht v1.0.0.

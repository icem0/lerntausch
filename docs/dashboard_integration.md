# Dashboard integration (Home Assistant frontend)

Research notes for the missing **dashboard/UI layer**. Read together with
[WORKINGPLAN](WORKINGPLAN.md) and [config_ui](config_ui.md). Facts were read from
current core sources (`home-assistant/core` @ tag `2026.11.3`, matching our pinned
`hacs.json` minimum) and from contributors.home-assistant.io. Items marked
**UNVERIFIED** were not confirmed in a source.

## 1. The four things "dashboard integration" can mean

| # | Surface | What the user sees | Install type | Verified |
|---|---------|--------------------|--------------|----------|
| 1 | **Custom card** (`type: custom:…`) on a **Dashboard** | card in the card picker, editable visually | Marketplace "Dashboard"/plugin repo, or loaded as resource by our own integration | yes |
| 2 | **Card features / badges / strategies** attached to other cards (incl. Mushroom) | extra buttons/labels on any entity card | same JS module | yes |
| 3 | **Custom panel** = a full page in the sidebar, optional **config panel** linked to the config entry ("Settings"-page) | own page, admin-gated, gets `hass` | only via a **custom integration** | yes |
| 4 | **Mushroom-based** cards (no own JS at all) | `type: custom:mushroom-*` in a dashboard | Mushroom is a separate plugin repo | yes |

Marketplace knows exactly four types: integrations, dashboard plugins
(catalog/`hacs.json` name `plugin`, label **Dashboard**), themes, templates.
Source: `contributors.home-assistant.io/marketplace/reference/repository-structure/`.
**"A repository holds one item of one type."**

## 2. Verified packaging constraints

- A **dashboard plugin** ships one JS file named after the repository
  (`<name>.js`, `<name>.umd.js`, `<name>-bundle.js`, or `filename` in `hacs.json`),
  taken from the assets of the latest GitHub release, else the repo root, else `dist`.
  Installed to `www/community/<repo>/` and added as a **dashboard resource**.
  ZIP shipping needs HA ≥ 2026.12.
- One module may register several building blocks at once:
  `customElements.define()` plus one entry per type in
  `window.customCards` / `window.customCardFeatures` / `window.customBadges` /
  `window.customStrategies`. There is no `hacs.json` key for what a file contains.
- **Panels are the exception**: "the Marketplace can't install one as a dashboard
  plugin." Panels inside an integration are the documented alternative (see §4).
- A repository is one item of one type → an integration repo is **not** listed in the
  Dashboard section, and our JS inside `custom_components/lerntausch/` is not
  auto-registered as a resource ("The Marketplace does not automatically register
  a bundled integration card"; that statement in `docs/marketplace.md` is consistent
  with the structure docs, which only register a resource for the **Dashboard** type).

## 3. Verified loading mechanism for JS that lives inside an integration folder

Core `components/frontend/__init__.py` @2026.11.3 exports
(`__all__` includes): `add_extra_js_url(hass, url, es5=False)`,
`remove_extra_js_url`, `async_register_built_in_panel(...)`, `async_panel_exists`,
`async_remove_panel`, `UrlManager`, `CONF_EXTRA_MODULE_URL`,
`DATA_PANELS = HassKey("frontend_panels")`,
`DATA_EXTRA_MODULE_URL = HassKey("frontend_extra_module_url")`.

```python
frontend.add_extra_js_url(hass, "/lerntausch/frontend/lerntausch-cards.js?v=0.1.0")
# UrlManager.add() -> frozenset + on_change("added", url) -> frontend reloads modules
```

The URL must be **served**. Serving options verified in core:

- `www/` → `/local/...` only, and only picked up at startup
  (`contributors.home-assistant.io/frontend/custom-ui/resources/`).
- `hass.http.async_register_static_paths([StaticPathConfig(url_path, path, cache_headers)])`
  (`homeassistant/components/http/server.py`; `StaticPathConfig` = `url_path`, `path`,
  `cache_headers=True`). Core itself uses this for `www/community`
  (`components/marketplace/__init__.py`) and for `/local`.
- **Do not reuse `/local/...` for an integration asset**: core registers `/local` as one
  aiohttp `StaticResource`; a later, more specific `/local/...` resource is added
  afterwards and aiohttp matches resources in registration order, so the file
  outside `www/` would be shadowed. Use a dedicated prefix. Verified usage in the wild:
  `scene_presets` serves `custom_components/scene_presets/frontend/*.js` under
  `/assets/<domain>/...`; browser_mod uses its own paths.

Real precedents (custom integrations shipping their own JS):

| Repo | Mechanism verified in source |
|------|------------------------------|
| `timmaurice/bergfex` `custom_components/bergfex/__init__.py` | the current, minimal form: `await hass.http.async_register_static_paths([StaticPathConfig(url_path=f"{CARD_URL_BASE}/{CARD_FILENAME}", path=hass.config.path(f"custom_components/{DOMAIN}/{CARD_FILENAME}"), cache_headers=True)])` — one JS file straight out of the integration folder |
| `Hypfer/hass-scene_presets` `custom_components/scene_presets/view.py` | same plus a panel: `add_extra_js_url(...)`, `async_register_built_in_panel(component_name="custom", config={"_panel_custom": {"name": …, "module_url": …}})`; data over an unauthenticated `HomeAssistantView` at `/assets/<domain>/…json` |
| `thomasloven/hass-browser_mod` `custom_components/browser_mod/mod_view.py` | same idea, modernised: the JS assets are copied into a `TemporaryDirectory` snapshot at setup (because HACS replaces the integration folder in place and aiohttp keeps the old path/inode), `.js.gz` siblings are kept, `StaticPathConfig` points at the snapshot, `add_extra_js_url`/`remove_extra_js_url` + `async_register_built_in_panel`/`async_remove_panel` |
| `Dinnsen/theme-studio` `custom_components/theme_studio/fonts_view.py` | a `HomeAssistantView` serving CSS, plus `frontend.add_extra_js_url` for a loader module |
| core `components/dynalite/panel.py` | documented built-in example of "panel inside an integration" (`async_register_panel`) |

`hass.http.register_view(...)` (`HomeAssistantView`, `requires_auth=False`) is a verified
way to expose JSON to the frontend (`scene_presets`, `theme_studio`). Not needed for
LernTausch: `hass.callWS` + `hass.callService` already reach core (see §5).

## 4. Panel route (verified)

- `from homeassistant.components.panel_custom import async_register_panel` with
  `frontend_url_path`, `webcomponent_name`, `js_url`/`module_url`, `sidebar_title`,
  `sidebar_icon`, `config`, `require_admin`, `config_panel_domain`,
  `handle_safe_area` (signature read in `components/panel_custom/__init__.py` @dev).
  `config_panel_domain` = "if your panel is used to configure an integration, needs the
  domain of the integration" → the panel is opened from the **config entry** in
  Settings. **This is the documented integration route.**
- Core route `frontend.async_register_built_in_panel(hass, component_name, ...)` also
  takes `config_panel_domain` and `update`; `component_name="custom"` is internal
  plumbing of `panel_custom` (lines 133–144 build `config["_panel_custom"]` with the
  keys `name`, `embed_iframe`, `trust_external`, `handle_safe_area`, `js_url`,
  `module_url` and then call the core function; it raises
  `ValueError("Either js_url, module_url or html_url is required.")` when both URLs
  are missing). **UNVERIFIED as documented**: no docs page shows calling
  `async_register_built_in_panel` directly from an integration → prefer
  `async_register_panel()`.
- Lovelace dashboards are themselves registered as frontend panels
  (`frontend.async_register_built_in_panel(hass, DOMAIN, **kwargs)` in
  `components/lovelace/__init__.py`), i.e. a dashboard is a panel with a card grid.
- Docs: `contributors.home-assistant.io/frontend/custom-ui/panel/` ("Share a panel" —
  "Inside a custom integration: serve the JavaScript file from its own folder with
  `hass.http.async_register_static_paths()`, register the panel with
  `async_register_panel()`, remove with `async_remove_panel()` from the frontend
  integration … the Dynalite integration registers its panel this way").

## 5. What a card/panel actually gets (verified)

`contributors.home-assistant.io/frontend/reference/hass-object/`:

- Properties: `states` (by entity_id), `entities` (entity registry), `devices`,
  `areas`, `floors`, `services` (available actions by domain), `config`, `user`
  (`name`, `is_admin`, `is_owner`), `language`, `locale`, `themes`, `panels`,
  `connection`, `connected`.
- Calling core: `hass.callService(domain, action, data, target?, {returnResponse})`,
  `hass.callWS({type: "…"}, …)`, `hass.callApi("GET", path, data)`,
  `hass.fetchWithAuth(url)`, `hass.hassUrl(path)`,
  `hass.connection.subscribeMessage(...)`.
- Text/formatting: `hass.localize`, `hass.loadBackendTranslation`,
  `formatEntityState`, `formatEntityAttributeValue`, `formatEntityAttributeName`,
  `formatEntityName`, `formatDate`/… (formatters use states).
- Card lifecycle: `setConfig(config)` (throws → error card), `set hass(hass)` on every
  change, `destroy()`/`remove()`; a new `hass` object per change, compare with `!==`
  to detect what changed. Custom cards live in `frontend/custom-ui/card/`, editor and
  picker in `frontend/custom-ui/card-editor/`.
- Picker registration: `window.customCards.push({type, name, description, preview,
  documentationURL, getEntitySuggestion})`; `static getStubConfig(hass, entities,
  entitiesFallback)`; visual editor via `static getConfigForm()`
  (`schema` with `name`/`required`/`selector`/`context`/`default`, `computeLabel`,
  `computeHelper`, `assertConfig`) or `getConfigElement()` for a custom editor.
- Card features: `window.customCardFeatures.push({type, name, isSupported(hass, context),
  configurable})`; the feature gets `setConfig(config)`, `hass`, `context`
  (`entity_id` / `area_id`); old names `window.customTileFeatures` and
  `supported(stateObj)` still work.
- Badges: `window.customBadges.push({type, name, description, preview, documentationURL})`.
- Safe mode: the frontend loads **no** dashboard resources → custom cards do not show.
- Panel: gets `hass` too; "leaf components use contexts"; a panel can be
  admin-only (`require_admin` / `hass.user.is_admin`).
- Core WS commands are callable **from cards and panels**:
  `contributors.home-assistant.io/frontend/extending/websocket-api/` says
  "Custom cards and panels can call your command the same way, with `hass.callWS()` or
  `hass.connection.subscribeMessage()`" and "Add `@websocket_api.require_admin` to a
  command that only administrators may use."
- Data layer rules (`contributors.home-assistant.io/frontend/architecture/data/`):
  one-shot = `hass.callWS()`; to stay in sync, **subscribe**
  (`hass.connection.subscribeMessage`) and always unsubscribe when the data is no
  longer needed ("or Core keeps sending updates to a component that is gone");
  collections share one subscription with a 5 s grace period.
  `frontend/architecture/hass-and-contexts/`: "a new `hass` arrives on every change
  in the home, so a component that takes `hass` checks or rerenders far more often
  than it needs to" → do not fire a `callWS` per render; subscribe once or read
  `hass.states`. (The explicit "never callWS per render" wording for cards is
  **UNVERIFIED**; it is derived from the quotes above.)
- Privileges of a card's `callWS` (verified in core `components/websocket_api/`):
  `auth.py` builds `ActiveConnection(..., refresh_token.user, ...)` → the connection
  user **is** the browser session's user; `decorators.py` `require_admin` raises
  `Unauthorized` when `not user.is_admin`, `ws_require_user(...)` gates on
  `is_owner`/`is_system_user`/active state; `connection.py` returns
  `Context(user_id=self.user.id)`. So our `connection.user`-based rights model is
  exactly what the dashboard sees.

## 6. Data path for our cards (decision input)

| Route | Cost | Rights | Notes |
|-------|------|--------|-------|
| a) entity states via `hass.states` | free, reactive, no extra round-trip | entities are visible to everyone by default | needs the entities of AP-sensors (`sensor`, `number`); only scalar per-child snapshots |
| b) `hass.callService("lerntausch", "…")` | one action call | core services; our actions are registered on the domain; `ServicesCall` from the frontend is verified available (`hass.callService`) | good for actions from a card (offer/submit), same validators as `services.py` |
| c) `hass.callWS({type:"lerntausch/get_state"})` | one WS command | core `websocket_api` privileges: `ActiveConnection.user` (`User` with `id`, `name`), `require_admin`, `ws_require_user` (`components/websocket_api/__init__.py` `__all__`) | full `State` view incl. history; **requires** the rights fix of §7 (our current `msg["user"]` model cannot work) |
| d) own `HomeAssistantView` JSON endpoint | extra HTTP view | must stay unauthenticated if used by the frontend (precedent: scene_presets) → **answer-leak risk**, do not use for payloads |

## 7. Rights model correction (blocks c) and the panel)

Core @2026.11.3 `components/websocket_api/`: `ActiveConnection` has slots
`hass`, `user`, `subscriptions`, `handlers`, `supported_features`, … and
`Context(user_id=self.user.id)`; `__all__` includes `require_admin`,
`ws_require_user`, `ActiveConnection`, `websocket_command`,
`AsyncWebSocketCommandHandler`, `async_register_command`, `result_message`,
`error_message`, `event_message`, `ERR_NOT_ALLOWED`, `ERR_UNAUTHORIZED`.
So the authenticated user is **on the connection**, never inside `msg`.
Our `websocket_api.py` + `ws_payload_filter.py` read `msg["user"]` and a magic
`PARENT_VIEWER` token — that cannot work against the real frontend
(which sends `{type: "lerntausch/get_state"}` only). Fixing this is a prerequisite
for any WS-driven card/panel. See [config_ui](config_ui.md) §4.

## 8. Mushroom (verified facts)

- Repo `piitaya/lovelace-mushroom` ("Mushroom – a collection of cards for Home
  Assistant Dashboard UI"). `hacs.json`: `{"name": "Mushroom", "filename":
  "mushroom.js", "homeassistant": "2025.10.0", "render_readme": true}`; no
  `custom_components/` in the repo → it is a **dashboard plugin** repository
  (root `hacs.json`, `src/` TS, `docs/`, JS as release asset).
- Installed as `www/community/lovelace-mushroom/…` as one dashboard module resource;
  manual route: `config/www/mushroom.js` + resource `type: module` at `/local/mushroom.js`.
- Cards are used as `type: custom:mushroom-*-card` inside a dashboard
  (`yaml` or the visual editor); Mushroom's own selling point: "Editor for all cards
  and all options (no need to edit yaml)".
- Mushroom explicitly says it is **not** for deep customisation and points users to
  other plugins for that — i.e. our own card is complementary, not a Mushroom fork.
- Current release **v5.3.0** (`src/mushroom.ts`): 19 cards + 1 badge
  (`alarm-control-panel, chips, climate, cover, empty, entity, fan, humidifier,
  legacy-template, light, lock, media-player, number, person, select, template,
  title, update, vacuum`). **No `mushroom-list-card` and no `mushroom-grid-card`
  exist in the current build** (0 occurrences of those names, and of `widgets`, in
  the 679 491-byte release asset `mushroom.js` @v5.3.0; also 0 in the v4.5.0 asset).
- The only nesting container is `mushroom-chips-card`, and its child set is **closed**:
  `src/utils/lovelace/chip/types.ts` defines `LovelaceChipConfig` as a union of
  `action, alarm-control-panel, back, conditional, entity, light, menu, quickbar,
  spacer, template, weather` (`CHIP_LIST` lines 114–139), and
  `src/cards/chips-card/chips-card.ts` builds the element name as
  `mushroom-<type>-chip` (`createChipElement`). **A third-party `type: custom:…`
  cannot be a chip child**; `conditional` nests one further chip only.
- Mushroom registers `window.customCards` and `window.customBadges` (3 occurrences
  each in the built JS) but **`customCardFeatures` 0, `customStrategies` 0,
  `customTileFeatures` 0** → Mushroom has **no card features of its own**; its
  editors are custom elements (`mushroom-template-card-editor`,
  `mushroom-chips-card-chips-editor`, `mushroom-chip-element-editor`,
  `mushroom-sub-element-editor`) and it reuses HA's built-in
  `hui-card-features-editor` and `hui-tile-card`.
- `mushroom-template-card` has **no `custom:` action/child escape hatch**. Its option
  table (`docs/cards/template.md`) includes `features` = "Card features to display
  (e.g., controls or extra info)", typed `LovelaceCardFeatureConfig`
  (`src/cards/template-card/template-card.ts` imports HA's card-features type,
  `const features = config.features || []`). `tap_action` vocabulary is HA's
  (`more-info`, `toggle`, `none`, …).
- **Interoperability conclusions (verified, replaces the earlier "Mushroom-first"
  premise):**
  1. our cards cannot be nested inside Mushroom containers → they must be
     **top-level dashboard cards**; nesting works only via HA's built-in
     `vertical-stack`/`horizontal-stack`/`grid`, which route children through the
     generic card factory (`frontend/src/panels/lovelace/cards/hui-stack-card.ts`
     `_createCardElement(cardConfig)`, `hui-card.ts` imports `tryCreateCardElement`)
     and therefore accept `custom:` types;
  2. our **card features** (`window.customCardFeatures` + `isSupported(hass, context)`)
     can be put into the `features:` option of `mushroom-template-card` and of
     HA's `hui-tile-card`, because that option is HA's card-feature config;
  3. Mushroom's entity-driven cards react to the **entities** we expose, so our
     sensors/numbers/buttons are usable through Mushroom without any of our JS.

## 9. Consequences for our repo

1. Our JS stays inside the integration folder; the **integration** serves it
   (`async_register_static_paths`, dedicated prefix `/lerntausch/frontend/...`) and
   registers it (`add_extra_js_url`, cache-busted `?v=`), removing it on unload.
   This matches `docs/marketplace.md` already.
2. Copy the **browser_mod snapshot** lesson: Marketplace/HACS replaces the integration
   folder in place, so register static paths against a path that does not change
   during an update (browser_mod: a `TemporaryDirectory` snapshot created at setup,
   cleaned up on `EVENT_HOMEASSISTANT_STOP`).
3. Cards must be **registered for the picker** (`window.customCards` +
   `getStubConfig` + `getConfigForm`) to be usable in the dashboard editor. They are
   **top-level** dashboard cards; nesting is only available through HA's built-in
   stack/grid cards, not through Mushroom containers (see §8).
4. A **config panel** (`config_panel_domain=DOMAIN`) is the documented way to get an
   integration-owned page out of **Settings > Devices & services**; it is optional
   because config subentries already give an editor for children/tasks/rules.
5. Nothing in this repo may assume the frontend can see task answers; the payload
   whitelist in `ws_payload_filter.py` must stay the single filter used by every
   frontend-visible data path (entities, WS views, panel).
6. "Mushroom-compatible" is delivered by **card features** (`window.customCardFeatures`)
   plus the **entities** we expose — not by shipping cards Mushroom can nest.
7. Dashboard data comes from `hass.states` or one `subscribeMessage` subscription;
   a `callWS` per render is ruled out by the rerender frequency of `hass`
   (see §5 and `docs/dashboard_integration.md` §5).

# Config UI (Home Assistant)

Research notes for the missing **configuration surface** in Home Assistant
(**Settings** > **Devices & services**). Read together with
[WORKINGPLAN](WORKINGPLAN.md) and [dashboard_integration](dashboard_integration.md).
Facts were read from core sources pinned at tag **`2026.11.3`** (our `hacs.json`
requires HA ≥ 2026.11) and from `contributors.home-assistant.io/core/...`.
Items marked **UNVERIFIED** were not confirmed in a source.

## 1. What exists today (gap analysis)

| Item | Today | Consequence |
|------|-------|-------------|
| Config flow | `config_flow.py`: one `async_step_user` (title + child names) | After setup nothing is editable |
| Import paths | `from homeassistant.config import ConfigFlow, InvalidAuth`, `ConfigResult` | **`homeassistant/config` does not exist** in core (404 at `dev` and `2026.11.3`); real: `homeassistant.config_entries` (`ConfigFlow`, `ConfigFlowResult`, `ConfigEntry`), errors `ConfigEntryAuthFailed`/`HomeAssistantError`. The name only exists in our test shim |
| Options flow | missing (`async_get_options_flow`) | No **Options** for the entry |
| Reconfigure flow | missing (`async_step_reconfigure`) | Title/children cannot be changed without deleting the entry |
| Subentries | missing (`async_get_supported_subentry_types`) | Children/tasks/rules are **not** UI objects; seeded as `c0…cN`, mutable only through actions |
| Update listener | missing in `__init__.py` | Options changes would never reach the coordinator |
| Device registry | no `DeviceInfo`, no `async_new_device`/`ChildDeviceInfo` | Nothing shows on a device page; children have no device |
| Entities | `sensor.py` placeholder, no `async_forward_entry_setups` | No entities → no dashboard/Mushroom/automation access |
| `runtime_data` | `hass.data[DOMAIN][entry.entry_id]` bucket | 2026.x convention is `entry.runtime_data` (core may stop calling `async_setup_entry` for some flows); still works, but the entry-typed pattern is what docs show |
| Actions | registered in `async_setup_entry` (`services.py:register_services`) | Violates the current rule: register from `services.py::async_setup_services` called by **`async_setup`**; automations cannot be validated before setup |
| Action errors | bare `ValueError` | UI shows an untranslated internal message, not `ServiceValidationError` |
| `services.yaml` | `selector: text/number` only, no `target` | Users type raw ids; no collapsible sections, no filters |
| WS rights | magic token `PARENT_VIEWER`, `msg["user"]` | Real HA puts the user on the **connection**, not in `msg` (see §6) |
| Constants | expiry/attempts/lockout/grade range/history window in `const.py` | Not configurable at all |
| Translations | `translations/{en,de}.json` with `config.step.user` only | No `options`, `config_subentries`, `selector`, `services`, `entity`, `device` sections |

## 2. Current core API (verified in `homeassistant/config_entries.py` @2026.11.3)

- Flows: `ConfigFlow(ConfigEntryBaseFlow)`, `ConfigFlowResult`, `ConfigEntryState`,
  `FlowType`, `ConfigFlow.async_on_create_entry` (override to attach options +
  subentry flows, **since 2026.5**), `async_abort_entries_match`,
  `async_set_unique_id`, `_abort_if_unique_id_configured()`.
- Options: `OptionsFlow(ConfigEntryBaseFlow)` (4211), `OptionsFlowWithReload`
  (4285, `automatic_reload: bool = True`), `OptionsFlowWithConfigEntry` (4261) is
  **deprecated** (`report_usage`; core=error, custom=ignored), `OptionsFlowManager`
  (4134) is core-internal. Support detection: `ConfigEntry.supports_options` /
  `handler.async_supports_options_flow`; the flow always starts at
  `async_step_init`, so `step_id="init"`.
- Storage of options (`OptionsFlowManager.async_finish_flow`):
  `hass.config_entries.async_update_entry(entry, options=result["data"])`, then
  `hass.config_entries.async_schedule_reload(entry.entry_id)` when changed and
  `automatic_reload`.
- Hard error: `ValueError("Config entry update listeners should not be used with
  OptionsFlowWithReload")` if the flow is `OptionsFlowWithReload` and the entry has
  `update_listeners`.
- Reconfigure: `async_step_reconfigure`, `self._get_reconfigure_entry()` (3864),
  `self._get_reauth_entry()` (3852), `async_update_and_abort` (3707),
  `async_update_reload_and_abort` (3753, also takes `subentry=`),
  `ConfigEntry.supports_reconfigure = hasattr(handler, "async_step_reconfigure")`.
- Update listener: `ConfigEntry.add_update_listener(listener)` (1342) returns the
  unlisten callback; register as
  `entry.async_on_unload(entry.add_update_listener(async_update_options))` in
  `async_setup_entry`; signature `async def async_update_options(hass, entry) -> None`.
  **Listener + reloading methods are deprecated since 2026.6 and raise from 2026.12**
  (`breaks_in_ha_version="2026.12.0"`, blog
  `contributors.home-assistant.io/blog/2026/05/07/config-entry-listener-together-with-reloading-methods/`).
- Subentries: `ConfigSubentry` frozen dataclass (415: `data`, `subentry_id` ULID,
  `subentry_type`, `title`, `unique_id`), `ConfigSubentryFlow` (3958, handler key
  `tuple[str, str]`), `ConfigSubentryFlowManager` (3881), `ConfigFlow.async_get_supported_subentry_types`
  (`@classmethod @callback` → `dict[str, type[ConfigSubentryFlow]]`) (3262),
  `entry.subentries`, `entry.get_subentries_of_type(...)`,
  `entry.supported_subentry_types`, in-flow `self._get_entry()`,
  `self._get_reconfigure_subentry()`, `SubentryFlowContext(entry_id, subentry_id)`,
  `hass.config_entries.async_add_subentry/update_subentry/remove_subentry`.
- Entities/devices: `async_forward_entry_setups`, `AddConfigEntryEntitiesCallback`
  (`helpers/entity_platform.py`), `entry.runtime_data`,
  `async_unload_platforms_or_raise`, entities carry `config_subentry_id`
  (`helpers/entity_registry.py`:276), devices too (`helpers/device_registry.py`:570).
- **Child devices since 2026.9**: `ChildDeviceInfo`, `async_get_or_create_child`,
  `async_get_or_create_child_from_info`, `async_update_child_device`,
  `dr.async_child_entries_for_config_entry`, `async_entries_for_parent_device`
  (`helpers/device_registry.py`; blog `.../blog/2026/10/22/child-devices/`).
- Device removal: `async_remove_config_entry_device(hass, entry, device_entry: DeviceEntry) -> bool`
  (`config_entries.py`:4414 detection → `supports_remove_device`/`supports_unload`).
- Errors: `ConfigError`, `UnknownEntry`, `UnknownSubEntry`, `OperationNotAllowed`,
  `ConfigEntryAuthFailed`, `HomeAssistantError` — and for services
  `ServiceValidationError` (`homeassistant/exceptions.py`).

Docs pages read: `core/integrations/{config-entries,config-flow,flow-steps,options-flow,
subentries,reauth-reconfigure,actions,translations,manifest,device-registry,entity-registry}`,
`core/entities/{registry,entity-class,naming,lifecycle}`, `core/quality-scale/`.

### 2.1 Options flow (recommended shape)

```python
class LernTauschConfigFlow(ConfigFlow, domain=DOMAIN):
    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> LernTauschOptionsFlow:
        return LernTauschOptionsFlow()

class LernTauschOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)   # -> entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, self.config_entry.options),
        )
```

`self.config_entry` is **not** available in the flow constructor. `OptionsFlowWithReload`
is the simple correct choice here (the coordinator re-reads `entry.options` on reload);
an update listener is only needed if options must apply **without** a reload — and the
two mechanisms are mutually exclusive.

### 2.2 Subentries = the modern answer for "children, tasks, rules"

A subentry is a named, editable, deletable object **inside** one config entry, with its
own `unique_id`, own flows (user-add + reconfigure) and its own entity grouping
(`config_subentry_id`). Translations live under `config_subentries` in `translations/en.json`:

```json
{ "config_subentries": { "child": {
    "entry_type": "Child",
    "initiate_flow": { "user": "Add child", "reconfigure": "Change child" },
    "step": { "user": { "title": "Add child", "data": { "name": "Name" } },
              "reconfigure": { "title": "Change child" } } } } }
```

Shipped from AP16: the entry answers `async_get_supported_subentry_types` with three types
-- `child` (AP15), `task` and `rule` -- and a subentry's `unique_id` **is** the model id
(`child_id`/`task_id`/`rule_id`), so that id is never repeated as a data key of the
subentry; `translations/{en,de}.json` carries one block per type in the shape above, with
the id offered as an optional field (`task_id` defaults to a slug of kind + question,
`rule_id` to the privilege the rule unlocks).

### 2.3 Selectors in flows and in `services.yaml` (core `helpers/selector.py` @2026.11.3)

Registered types (46): `action addon app area assist_pipeline attribute automation_behavior
backup_location boolean choose color_rgb color_temp condition config_entry constant
conversation_agent country date datetime device_class device duration entity file floor
icon label language location media number numeric_threshold object qr_code select
serial_port state_class state statistic target template text theme time trigger
unit_of_measurement`. **There is no `companion` selector.**

Config keys verified: `SelectSelectorConfig` = `options` (required), `multiple`,
`custom_value`, `mode` ∈ {`list`, `dropdown`}, `translation_key`, `sort`;
`NumberSelectorConfig` = `min`, `max`, `step`, `unit_of_measurement`,
`mode` ∈ {`box`, `slider`}, `translation_key`; `TextSelectorConfig` = `multiline`,
`prefix`, `suffix`, `type`, `autocomplete`, `multiple`; `EntitySelectorConfig` =
`include_entities`, `exclude_entities`, `multiple`, `reorder`, `filter`
(new) plus legacy top-level filters; `DeviceSelectorConfig` = `entity`, `filter`,
`multiple`; `ChooseSelectorConfig` = `choices` + `translation_key`.
`BaseSelectorConfig` adds only `read_only: bool`.

Re-verified at AP16 against `master`: `BaseSelectorConfig` is a `TypedDict, total=False`
with the single key `read_only`; `NumberSelector.CONFIG_SCHEMA` accepts `min`, `max`,
`step` (default 1), `unit_of_measurement`, `mode` (`box`|`slider`) and `translation_key`,
and `validate_slider` picks `slider` **when both `min` and `max` are given** -- so a
free-range number must say `mode: box` explicitly, a slider without bounds is rejected
("min and max are required in slider mode"). `ConfigEntrySelector` accepts only
`integration: str`. `TargetSelector.CONFIG_SCHEMA` = `entity` (a list of
`ENTITY_FILTER_SELECTOR_CONFIG_SCHEMA`: `integration` one str, `domain`/`device_class`/
`unit_of_measurement` each `EnsureList` of str, `supported_features` a list), `device`
and `primary_entities_only: bool`.

"Picking one of the currently enrolled children":

- In a **flow**, options may be computed from current state — `SelectSelector(SelectSelectorConfig(options=children, mode=SelectSelectorMode.DROPDOWN))` built in
  `async_step_*` (ChoreOps does this; `docs/choreops_api.md`).
- In **`services.yaml`**, `options` are static YAML: there is **no** construct that
  enumerates the children of a chosen config entry. Verified alternatives: `target:`
  + `entity`/`device` filters for our own integration, a `config_entry` selector
  (`homeassistant.const.ATTR_CONFIG_ENTRY_ID` + `service.async_get_config_entry`),
  or validate a free `text` field in code.
- Context-dependent selectors exist only via `Selector.allowed_context_keys`
  (`selector.py`:72): `attribute.filter_entity←entity`, `media.filter_entity←entity`,
  `state.filter_entity/filter_target/filter_attribute`, `unit_of_measurement.filter_device_class/filter_state_class`.

### 2.4 `services.yaml` in 2026.x (hassfest `script/hassfest/services.py` @2026.11.3)

- Custom integrations: service keys are `cv.slug` (**no dotted names**), a service has
  `target` (only for targeted services, must be `TargetSelector.CONFIG_SCHEMA`) and
  `fields`; a field has `example`, `default`, `required`, `advanced`, `selector` and,
  **for custom integrations only**, `description` and `name`; a section has `collapsed`
  + `fields`; a field `filter` (only with `target`) uses `attribute` **or**
  `supported_features`, not both.
- `service_type`, `write_sample`, `language`, `icon` are **not** in the schema → do not
  use them; icons belong in `icons.json` under `services`, names/descriptions in the
  `services` section of `translations/en.json`.
- hassfest rejects a `device` filter on `target`
  ("Services do not support device filters on target, use a device selector instead").
- A `select` selector's `translation_key` must exist in `translations/en.json` under
  `selector` (custom integrations) or `strings.json` (core).
- Registering services without a `services.yaml` file is a hassfest error.
- Pylint: `home-assistant-action-registered-outside-services-module`,
  `home-assistant-invalid-setup-services`; and an integration with `async_setup`
  needs a `CONFIG_SCHEMA` (`cv.config_entry_only_config_schema(DOMAIN)` when YAML config
  is not supported).
- `SupportsResponse` ∈ {`NONE`, `OPTIONAL`, `ONLY`} (`core.py`:2607) makes a **query**
  action; user errors must be raised as `ServiceValidationError`, others as
  `HomeAssistantError`, with `translation_domain`/`translation_key`.

Re-verified at AP16 against `master` (the file is small and current, ~330 lines):

- The schemas are *built* by `_field_schema(targeted, custom)` / `_section_schema` /
  `_service_schema`, so a field `filter` (`{attribute: {<name>: [...]}}` **XOR**
  `supported_features: [...]`, never both) only exists for **targeted** services and only
  a **service** may carry `target` -- a section may not. `sections` is not a key of its
  own: a section is a *sibling of `fields`* whose body has `fields` (plus optional
  `collapsed`, and for a custom integration `name`/`description`).
- `unique_field_validator` runs **per service** and puts section names and field names
  into one namespace, so a section may not be named like a field of the same service and
  a section's fields may not shadow its siblings.
- `CUSTOM_INTEGRATION_SERVICES_SCHEMA` is `Schema({cv.slug: …|None})` -- a service body
  may be `None` -- and unlike core's it has no `Remove(…starts_with_dot)` arm, so a dotted
  service name is simply invalid here.
- `validate_services` guards the name/description and the icon checks with
  `integration.core` and runs `check_extraneous_translation_fields` for core only: for a
  **custom** integration a missing service name, a missing field name or a missing icon
  does **not** fail CI. The lookup paths it uses are still the ones to fill in --
  `translations/en.json` at `services.<service>.name|description`,
  `services.<service>.fields.<field>.name`, `services.<service>.sections.<section>.name`
  -- and `icons.json` at `services.<service>`, which is what `icons.json` holds from AP16.
- A resolved target reaches the handler as **call data**, not as a new argument:
  `ServiceRegistry.async_call` does `service_data.update(target)` (`core.py`) and that
  mapping is `cv._TARGET_SERVICE_FIELDS_TEMPLATED`, whose keys are
  `homeassistant.const.TargetKey` (`entity_id`, `device_id`, `area_id`, `floor_id`,
  `label_id`) plus `exclude` -- next to the `config_entry_id` the `config_entry` selector
  fills in (`ATTR_CONFIG_ENTRY_ID`). So `integration`/`domain`/`device_class`/
  `supported_features`/`unit_of_measurement` are filter *declarations* in the YAML, never
  keys a handler sees, and a service schema has to tolerate the five `TargetKey` slots.

### 2.5 Validation engine

Since Core 2026.9 the engine is **probatio** (clean-room voluptuous replacement).
`import voluptuous as vol` still works for custom integrations (core aliases it in
`sys.modules` via `probatio.compat.install_as_voluptuous()` in `homeassistant/__init__.py`)
and the 2026.11.3 wheel still pulls `voluptuous==0.16.0`, so the engine switch alone did
**not** break the integration; the actual v0.2.0 failure was the nonexistent
`homeassistant.websocket` import below. Since v0.2.1 `flow_schemas.py` imports probatio
directly (`probatio.Schema`, `Required`, `Optional`, `Any`, `All`, `Coerce`, `Range`, `In`)
so the form schemas match the engine core itself uses. Error strings are reworded.
Consequence: our "plain callable validators" pattern stays valid; it is **not** a reason
to avoid schemas.

### 2.6 WebSocket API surface (verified @2026.11.3)

`homeassistant/components/websocket_api/__init__.py` `__all__`:
`ActiveConnection`, `AsyncWebSocketCommandHandler`, `WebSocketCommandHandler`,
`async_register_command`, `async_response`, `current_connection`, `error_message`,
`event_message`, `require_admin`, `result_message`, `websocket_command`,
`ws_require_user`, `BASE_COMMAND_MESSAGE_SCHEMA`, `TYPE_RESULT`, `ERR_*`
(`ERR_NOT_ALLOWED`, `ERR_UNAUTHORIZED`, `ERR_SERVICE_VALIDATION_ERROR`, ...).
`ActiveConnection` slots include `hass`, `user`, `subscriptions`, `handlers`,
`supported_features`; the user is the core `User` (`id`, `name`, `is_admin`,
`is_owner`) — never a field inside `msg`.
There is **no** `homeassistant.websocket` module: that import was the v0.2.0
`ModuleNotFoundError` which core's config-flow loader wrapped as `UnknownHandler`
("Invalid handler specified"). v0.2.1 imports the real path,
`from homeassistant.components import websocket_api`, registers with
`websocket_api.async_register_command(hass, handler)`, decorates handlers with
`@websocket_api.websocket_command(...)` + `@websocket_api.async_response`, and sends
with `ActiveConnection.send_message(...)` (not `send_json`). Rights failures use
`homeassistant.exceptions.Unauthorized`; there is no `PermissionsRequired` in core, so
the integration's `PermissionsRequired` is now a local subclass of `Unauthorized`
(core reports it as `code: unauthorized`).

## 3. Design decision (recommended surface)

```
Config entry  (device, title = "LernTausch", unique_id per group)
├── data          one-time: title, parent/child HA-user links
├── options       challenge_expiry_minutes, max_attempts, lockout_minutes,
│                 history_max_days, notification_service, notification_importance,
│                 persistent_parent_notifications, grade bounds, color_palette
├── subentries
│   ├── child     unique_id = child_id; data: name, ha_user_id, grade,
│                 grade_school_year, birth_year, school_type, notify_service
│                 (since v0.27.0 the class is config with the school year it
│                 was set for, its anchor, and counts up every 1 September;
│                 the anchor must name a school year that has already begun
│                 -- between January and August that is the school year of
│                 the year before; the birth year stays as the fallback --
│                 Q13; the privileges are runtime data, the PIN is gone;
│                 notify_service names the device the child's own notes go
│                 to -- AP35/F8)
│   ├── task      unique_id = task_id; data: kind, payload{}   (payload holds the answer)
│   └── rule      unique_id = rule_id; data: privilege, task_ids[], max_attempts,
│                 expiry_minutes, lockout_minutes
├── devices       parent device DeviceInfo(identifiers={(DOMAIN, entry_id)})
│                 └── child devices ChildDeviceInfo per child   (core ≥ 2026.9)
└── entities      per child: sensor.status (push), number.grade (EntityCategory.CONFIG),
                  button.offer_challenge, optional calendar.due_windows
                  each tied to the child subentry (config_subentry_id)
```

Storage: `entry.options` for global knobs; the `State` document stays the source of
truth for runtime data. Subentry `data` is *config*: the coordinator must reconcile
subentries → `State.children/tasks/rules` on load (open question Q3 in WORKINGPLAN.md).

Naming note: `EntityCategory.CONFIG` marks non-primary feature entities
(`core/integrations/entities/registry/`), which is what the grade knob needs.

## 4. Version constraints (bracketed by tag presence in `config_entries.py`)

| Feature | First core tag | Relevance |
|---|---|---|
| Options flow, `add_update_listener` | ≤ 2023.5 | fine |
| Reconfigure (`SOURCE_RECONFIGURE`, `async_update_reload_and_abort`) | **2024.2** | fine |
| Config subentries (`ConfigSubentryFlow`, `async_get_supported_subentry_types`) | **2025.3** | fine |
| `OptionsFlowWithReload` | **2025.8** | fine |
| `FlowType`, `next_flow` | 2026.1 | fine |
| `async_on_create_entry` override | 2026.5 | optional |
| Child devices (`ChildDeviceInfo`) | **2026.9** | optional |
| Listener + reloading methods | deprecated 2026.6, **error 2026.12** | avoid combining |
| `step_id=` required | deprecated now, removed 2027.5 | keep it (we pin 2026.11) |
| `show_advanced_options` | removed 2027.6 | do not use |

With `hacs.json` pinned at `2026.11.0` we may use everything above except the
2027.x removals. Anything newer than 2026.11 must be raised in `hacs.json` when used.

## 5. Rights model correction (blocks the dashboard layer)

Core passes the authenticated user on the **connection**: `ActiveConnection.user`, and
the core frontend itself uses `connection.user.is_admin` (`websocket_get_panels`).
Needed:

- parent = `connection.user.is_admin or connection.user.id in approver_ids`
  (the parent accounts are derived from the usable `parent` config subentries;
  every configured parent may approve, and the coordinator hands the accounts to
  the rights registry on setup/reload)
- child = `connection.user.id == child.ha_user_id` (ChoreOps precedent stores `ha_user_id`
  on the user record; read via `hass.auth.async_get_users()`)
- shared tablet: the child submits `challenge_id` only; the existing owner check already
  prevents cross-submission, so a PIN is a **card-level** gate, not a WS identity.
  UNVERIFIED: HA has no first-class PIN concept.
- `ws_require_user` / `require_admin` are core decorators for the simple cases.

## 6. Env constraints (this workspace)

The normal pytest run uses the fake shim in `tests/ha/conftest.py` (no real
`homeassistant` wheel). v0.2.1 additionally verifies the glue against a real
`homeassistant==2026.11.3` under Python 3.14 in `/tmp/opencode/ha-venv`:
`tests/ha/test_real_ha_import.py` skips when no real wheel is installed and otherwise
runs core's own `_load_integration` + setup form in a subprocess. The shim now mirrors the
real paths: `homeassistant.components.websocket_api`, `exceptions.Unauthorized`, and
read-only `MappingProxyType` entry data/options.

1. **Keep HA glue thin.** Anything that is *shape* (options schema dictionaries,
   subentry data builders, defaults/normalisation, subentry → `State` reconciliation,
   selector option lists) belongs in `logic/` and is unit-tested with real assertions.
2. **Grow the shim minimally per AP** and record in `docs/STATUS.md` which glue is
   intentionally untested (AP10/AP11 already do this for `register_services`/
   `register_commands`).

Shim additions required (minimal faithful subset, using **real core module paths**):
`homeassistant.config_entries` (`ConfigFlow`, `ConfigFlowResult`, `ConfigEntry`,
`OptionsFlow`, `OptionsFlowWithReload`, `ConfigSubentryFlow`, `ConfigSubentry`),
`homeassistant.exceptions` (`ConfigEntryAuthFailed`, `HomeAssistantError`,
`ServiceValidationError`), `homeassistant.helpers` (`device_registry.DeviceInfo`,
`entity_registry.EntityInfo`, `selector.SelectSelector`, `entity_platform.AddConfigEntryEntitiesCallback`),
`homeassistant.components.websocket_api` (`async_register_command`,
`AsyncWebSocketCommandHandler`, `ActiveConnection`), `Platform`,
`hass.config_entries.async_update_entry/async_schedule_reload/add_subentry`,
`entry.runtime_data`, `entry.subentries`, `hass.http.async_register_static_paths`,
`frontend.add_extra_js_url`.

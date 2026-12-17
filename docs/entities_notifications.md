# Entities and notifications (Home Assistant)

Research notes for the **entity surface** of a config entry (AP17) and for the
**actionable notifications** the same AP ships. Read together with
[config_ui](config_ui.md), [dashboard_integration](dashboard_integration.md) and
[choreops_api](choreops_api.md). Everything below was read from core sources
pinned at tag **`2026.11.3`** (our `hacs.json` requires HA ≥ 2026.11); anything
that was *not* confirmed is marked **UNVERIFIED** or **NOT FAKED HERE**.

## 1. How a config entry's entities get created

The chain `async_setup_entry` → entities, in module order (each step verified in
the named source):

1. `hass.config_entries.async_forward_entry_setups(entry, platforms) -> None`
   is a **coroutine and must be awaited** (`config_entries.py`:2977). Its
   sibling `async_unload_platforms(entry, platforms) -> bool` and
   `async_unload_platforms_or_raise(entry, platforms) -> None` (`:2983`/`:2983`)
   are the unload pair: the latter raises
   `ConfigEntryError(translation_domain=HOMEASSISTANT_DOMAIN,
   translation_key="unload_platforms_failed")` when a platform refused to unload.
2. `_async_forward_entry_setup(entry, domain, preload_platform)` (`:3033`) ends in
   `await entry.async_setup(self.hass, integration=integration)` (`:3060`), where
   the integration is the **target domain's** integration (`sensor`, not
   `lerntausch`).
3. `EntityComponent.async_setup_entry(config_entry)`
   (`helpers/entity_component.py`:165) resolves the *providing* integration through
   `homeassistant.setup.async_prepare_setup_platform(hass, config, domain,
   platform_type)` and then `EntityComponent._async_init_entity_platform(...)`
   (`:414`) builds `EntityPlatform(hass=..., domain=self.domain,
   platform_name=platform_type, platform=...)`, i.e. **`domain` is the component
   domain** (`sensor`) **and `platform_name` is `entry.domain`** (`lerntausch`).
4. `EntityPlatform.async_setup_entry(config_entry)`
   (`helpers/entity_platform.py`:458) stores `self.config_entry = config_entry`
   and calls the platform module as
   `platform.async_setup_entry(hass, config_entry,
   self._async_schedule_add_entities_for_entry)`.
5. The platform module is the integration's file **named after the platform
   domain**: `Integration.async_get_platforms` (`loader.py`:1271) imports
   `f"{self.pkg_path}.{platform_name}"`, i.e.
   `custom_components/lerntausch/sensor.py`. So the file name *is* the platform
   key, and `__init__.py` has to list the same names in `PLATFORMS`.
6. The callback the platform hands over is
   `AddConfigEntryEntitiesCallback` (`helpers/entity_platform.py`:146, a
   `Protocol`):

   ```python
   def __call__(
       self,
       new_entities: Iterable[Entity],
       update_before_add: bool = False,
       *,
       config_subentry_id: str | None = None,
   ) -> None: ...
   ```

   and `EntityPlatform.async_add_entities`
   (`:752`) has the identical shape; `config_subentry_id` is threaded down to
   `entity_registry.async_get_or_create(domain, platform_name, unique_id,
   config_entry=self.config_entry, config_subentry_id=config_subentry_id,
   entity_category=entity.entity_category, has_entity_name=...,
   translation_key=..., suggested_object_id=..., original_name=...,
   device_id=..., ...)` (`helpers/entity_platform.py`, `_async_add_entity_impl`).
   `RegistryEntry` carries both `config_entry_id` and `config_subentry_id`
   (`helpers/entity_registry.py`:276).
7. `EntityPlatform._async_get_entity_device(entity, config_entry_id,
   config_subentry_id)` decides the device of an entity:
   * `entity.device_info` is `None` (the `EntityBase` default) → `entity.device_entry`
     is used as it stands,
   * a `ChildDeviceInfo` → `dev_reg.async_get_or_create_child_from_info(...,
     config_subentry_id=config_subentry_id, ...)`,
   * a `DeviceInfo` → `dev_reg.async_get_or_create_from_info(..., ...)`.

   **Consequence for a subentry-tied entity:** `device_registry.py`:2744 warns —
   *"assigns an existing device to a different config subentry … this silently
   moves the device"*, `breaks_in_ha_version="2027.8.0"` — and
   `async_get_or_create_child_from_info` raises `DeviceInfoError` when the
   requested subentry differs from the parent's (`:3013`). AP15's parent device
   has **no** subentry (rule pinned in `ChildDeviceInfo`: a child device must
   share its parent's subentry), so an entity that also passed a `device_info`
   would move the child device out of the parent's shape. The entity therefore
   attaches the *existing* child device through `device_entry`, looked up with
   the non-deprecated
   `DeviceRegistry.async_get_child_device_by_identifier(identifier, config_entry_id)`
   (`device_registry.py`:2252). `async_get_device` is deprecated
   (`core_behavior=ReportBehavior.ERROR`, identifiers are no longer unique per
   config entry) and is not used here.

## 2. Entity attributes that are safe to write down

`EntityBase` (`helpers/entity.py`) declares the `_attr_*` slots and exposes them
through **cached properties**, so an integration writes the `_attr_` name and
never assigns the property (`unique_id`, `has_entity_name`, `entity_category`,
`name`, `extra_state_attributes`, `state`, `should_poll` are all
`@cached_property`, `helpers/entity.py`:661-990).

Used here: `_attr_unique_id`, `_attr_has_entity_name = True`, `_attr_translation_key`,
`_attr_entity_category`, `_attr_should_poll = False`, `_attr_state`,
`_attr_extra_state_attributes`. `EntityCategory` comes from `homeassistant.const`
(`const.py`:1026) and has **`CONFIG` and `DIAGNOSTIC`** only — the grade knob is
`CONFIG`, matching the naming note in `docs/config_ui.md` §3.
`async_write_ha_state()` is a `@callback` (`helpers/entity.py`:1093), so it is
**not awaited**.

Per platform (`components/<domain>/entity.py` @2026.11.3):

| Platform | Base class | What this integration implements |
|---|---|---|
| `sensor` | `SensorEntity` (`SensorEntity(Entity, ...)`:116) | pushes `_attr_state` + `_attr_extra_state_attributes`, no `async_update_*` |
| `number` | `NumberEntity` | `_attr_native_min_value`/`_attr_native_max_value`/`_attr_native_step`/`_attr_native_value`, `async_set_native_value(value)`; `set_value`/`async_set_value` are `@final` and **must not be overridden** (`components/number/entity.py`:383-392), overriding them was deprecated in 2022.10 |
| `button` | `ButtonEntity` | `async_press()` (`components/button/entity.py`:88) |

`SensorEntity`/`NumberEntity`/`ButtonEntity` are re-exported by the component
`__init__` (`from .entity import ...`), which is the import path an integration
uses: `from homeassistant.components.sensor import SensorEntity`.

## 3. Notifications

**Notify services.** The `notify` integration registers one legacy service per
target: `hass.services.async_register(DOMAIN, target_name, handler,
schema=NOTIFY_SERVICE_SCHEMA)` with `DOMAIN = "notify"` and
`NOTIFY_SERVICE_SCHEMA = {message: str (required), title?: str, target?: list,
data?: dict}` (`components/notify/const.py`:73, `components/notify/legacy.py`:296,
`async_register_services` also keeps `registered_targets` to replace a target
whose definition did not change). Calling one is
`hass.services.async_call(domain, service, service_data=None, blocking=False,
context=None, target=None, return_response=False)` (`core.py`:2923 — `blocking=True`
is what makes the call wait, `return_response=True` needs
`SupportsResponse`, so it is **not** usable with our own services). Discovery:
`hass.services.has_service(domain, service)` (`core.py`:2737) and
`async_services_for_domain(domain)` (`core.py`:2715).

**Persistent notifications** (approver-facing, no external integration needed):
`from homeassistant.components.persistent_notification import async_create,
async_dismiss` — both are `@callback` (not coroutines, `helpers.py`:53 and
`:89`):

```python
async_create(hass, message: str, title: str | None = None,
             notification_id: str | None = None) -> None
async_dismiss(hass, notification_id: str) -> None
```

`notification_id` is the idempotency handle: `_async_get_or_create_notifications`
keys a `dict[str, Notification]` by it and re-creating the same id emits
`UpdateType.UPDATED` instead of `ADDED` (`components/persistent_notification/
const.py`: `Notification = {created_at, message, notification_id, title}`).

**ChoreOps precedent** (`docs/choreops_api.md` §2 + §4): notify services are
addressed as `notify.<name>` resolved from the user record, a **tag namespace**
makes a notification replaceable (`NOTIFY_TAG_PREFIX = "choreops"` plus the types
`pending|rewards|system|status|overdue|due_window`), importance levels are
`min|low|default|high|max` (a stored-only `none` sentinel), and approvers get
**persistent notifications**. Re-implemented here in LernTausch shape: tag
`lerntausch_<entry_id>_<kind>[_<child_id>]` (the child part is left out for a
kind that names no child), kinds `offer|pending|approver` and
**no importance level** -- `logic/children.py`'s `CHILD_DATA_KEYS` has no such
key and core's `NOTIFY_SERVICE_SCHEMA` has no importance field, so nothing
would carry one. The child-facing kinds (`offer|pending`) go to the notify
service the **child's own** config subentry names (`notify_service`,
AP35/F8); the approver-facing kind (`approver`) becomes a persistent
notification -- with a **generic** text only, because core registers
`persistent_notification/subscribe` without an admin gate, so every account may
read it (AP35/F7).

`notify.persistent_notification` is **no** child's target: its store is read by
every account, so the note of one child would be the sibling's leak again. The
config flow refuses it, and the delivery skips it even for an old configuration.

## 3a. Exercises (v0.18.1)

* `exercise_sensors.py`: one sensor per child and **assignment** (unique id
  `<entry>-<child>-exercise-<exercise>`, name "<Übung> Fortschritt"), state = status of
  the newest run, attributes = `PROGRESS_FIELDS` (counts, the grade, the pass grade,
  the reward, the moments; no task id).
  Sensors of removed exercises are removed from the registry on setup.
* `exercise_events.py`: a state listener fires `lerntausch_exercise_started|passed|failed|expired`
  with the child id and the progress record (counts and names, no task id).
* `notify_exercises.py` (v0.18.3): the same changes become notes. The child's own target
  gets start, passed (with reward), failed (with the next try) and expired, naming the
  child and the exercise; the parents' targets get the outcome only, generic (no child).
  Matrix row `exercise` (`notify_exercise_child|parent`) and the quiet hours gate them.
  Texts: `translations/*.json`, `exceptions.notify_exercise_*`.

## 4. `calendar.due_windows` — verified, not shipped

`CalendarEntity` and `CalendarEvent` do exist at this tag
(`components/calendar/entity.py`:130 and `:64`) and an event needs
`start`/`end`/`summary` (+ optional `rrule`, `status`, `uid`), validated by
`CALENDAR_EVENT_SCHEMA` through the `helper` module's `has_same_type`,
`has_timezone`, `as_local_timezone` and `has_min_duration(MIN_EVENT_DURATION)`
validators. `CalendarEntity` additionally drives `async_get_events(hass, start,
end)` and its own event listeners (`async_track_point_in_time`,
`helpers/event` + `util.dt` + `helpers/template`). Faking that surface faithfully
in `tests/ha/conftest.py` costs more than the AP17 budget, so the platform is
**omitted** here; the due-window facts (`issued_at`, `expiry_minutes`,
`attempts_used`/`max_attempts`, `locked_until`) are carried by the status
snapshot and by the notifications instead, where they are testable.

## 5. Leak discipline (why the snapshot is a whitelist)

Entity attributes are visible to **every** browser user, so `status_views.py`
stays the one serialiser (WORKINGPLAN §5 rule 2) and its `entity_status_view`
never reads `challenge_id`, `task_id` or any key in `ANSWER_FIELDS`. Both matter:
`logic/challenge_ids.new_challenge_id` builds
`ch-<child_id>-<digest>-<index>`, where the digest is a one-way hash over the
domain, the child, the task and the index -- **AP40** replaced the older
`ch-<child_id>-<task_id>-<index>`, which put AP02's math `task_id` (a slug of
the operands, `math-7-3`) into the id and therefore the formula into the
payload. The invariant "a `task_id` never encodes the answer" is pinned by
`tests/logic/test_challenge_ids.py`.

**AP35 (F9)** added the second half of the discipline: an entity attribute is
not only visible to every user, it is visible to every *sibling*. The shared
snapshot therefore carries the **workflow** of the rotation only (the phase, the
lockout state, the due window of the open challenge) -- the name, the class, the
school type and the lockout *time* are facts about a person and live in the
rights-filtered view (`child_status_view`), which shows a child their own data
and nobody else's. The card reads the class and the school type from that view
now (the frontend part of AP35 is with the dashboard APs).

## 6. Citations (fetched at `2026.11.3`, raw.githubusercontent.com/home-assistant/core)

`homeassistant/config_entries.py`, `homeassistant/loader.py`,
`homeassistant/core.py`, `homeassistant/generated/entity_platforms.py`,
`homeassistant/const.py`, `homeassistant/helpers/entity_platform.py`,
`homeassistant/helpers/entity_registry.py`, `homeassistant/helpers/entity.py`,
`homeassistant/helpers/device_registry.py`, `homeassistant/helpers/entity_component.py`,
`homeassistant/helpers/translation.py`, `homeassistant/components/sensor/{__init__,entity}.py`,
`homeassistant/components/number/{__init__,entity}.py`,
`homeassistant/components/button/{__init__,entity}.py`,
`homeassistant/components/calendar/{__init__,entity}.py`,
`homeassistant/components/persistent_notification/{__init__,const,helpers}.py`,
`homeassistant/components/notify/{__init__,const,legacy,services}.py`,
`script/hassfest/translations.py`.

# WebSocket API

The LernTausch integration exposes a set of `lerntausch/...` WebSocket
commands. They are a thin transport on top of the `services.py` surface: each
command reuses the same schema validators and `svc_*` handlers (plus the
coordinator's `async_save`), so no state transition is duplicated in the wire
layer.

Implementation: `custom_components/lerntausch/websocket_api.py` (commands) and
`custom_components/lerntausch/ws_payload_filter.py` (rights + payload filter).
Registration happens through `register_commands(hass)`, which calls
`websocket_api.async_register_command(hass, command)` for every command (core
wires that from `async_setup` since AP12). The module path is the real one,
`homeassistant.components.websocket_api`; **there is no** `homeassistant.websocket`
module, and importing one was the v0.2.0 load failure behind "Invalid handler
specified".

> The normal pytest run exercises the commands through the fake
> `homeassistant.components.websocket_api` registry in `tests/ha/conftest.py`.
> v0.2.1 also verifies the import/registration path against a real
> `homeassistant==2026.11.3`. The wire shapes below match HA's websocket protocol
> (a JSON message with a `"type"` discriminator); the authenticated user comes
> from the **connection**, not from the message (see "Rights model"). Since AP32
> the shim **validates the message the way core does** -- unknown fields are
> refused -- so the suite cannot pass a protocol that real Home Assistant
> rejects.

## Transport

Every request is a JSON object with `"type"` naming the command and `"id"`
numbering it. Nothing in the message identifies the caller: core injects the
authenticated user on the connection — `ActiveConnection.user`, a `User` record
with `id`, `name`, `is_admin` and `is_owner` — and hands that connection to the
command handler (see `docs/config_ui.md` §2.6). A real frontend only ever sends
the fields listed below; there is no user/rights field to fill in.

The command acknowledgement is the object returned on the `result` field;
event subscriptions are pushed as separate JSON messages while subscribed.

### What core does with the message (AP32)

Core **validates** every message before a handler sees it
(`components/websocket_api/connection.py`:325 calls `schema(msg)`) and that
schema **rejects unknown fields**: `probatio`'s default `PREVENT_EXTRA`, which
`BASE_COMMAND_MESSAGE_SCHEMA` (`components/websocket_api/messages.py`:31) does
not override. Three consequences for a client:

* the fields listed per command are the **whole** protocol — a message with
  any other field (an old `now`, a `user`, a typo) is refused with core's
  `invalid_format` and never reaches the handler;
* every message needs an `"id"` (a positive integer) — core requires it and
  refuses a repeated one;
* `"config_entry_id"` is **optional** on every command and names the entry the
  command works on (see "Entry target").

Earlier revisions of this document listed `now` and `seed` as fields of
`offer_challenge` and `submit_answer`. They are **not** part of the protocol: a
message that carries one is refused. Neither the clock nor the task choice is
the caller's to make anyway (see "The clock").

## Commands

| Command (`type`)                | Rights            | Fields                                                       | Returns (ack)                                       |
|---------------------------------|-------------------|--------------------------------------------------------------|-----------------------------------------------------|
| `lerntausch/subscribe_state`    | parent, child     | `config_entry_id` (opt)                                      | `{"ack":"subscribed","events":[...]}`               |
| `lerntausch/offer_challenge`    | parent            | `child_id` (req), `config_entry_id` (opt)                    | `{"challenge_id": "<id>"}`                          |
| `lerntausch/submit_answer`      | parent, own-child | `challenge_id` (req), `answer` (req), `config_entry_id` (opt) | `{"ack":"submitted","challenge_id":"<id>"}`          |
| `lerntausch/get_state`          | parent, child     | `config_entry_id` (opt)                                      | the rights-filtered state view (see below)          |
| `lerntausch/get_dashboard`      | parent, child     | `config_entry_id` (opt)                                      | the dashboard document of the role (see below)       |
| `lerntausch/get_config`         | parent            | `config_entry_id` (opt)                                      | the configuration document of the entry (see below)  |
| `lerntausch/set_child_grade`    | parent            | `child_id` (req), `grade` (req), `config_entry_id` (opt)     | `{"child_id":"<id>","grade":<int>}`                 |
| `lerntausch/reset_lockout`      | parent            | `child_id` (req), `config_entry_id` (opt)                    | `{"child_id":"<id>","locked_until":<str|null>}`     |

Every message carries the `"id"` and the `"type"` on top of the fields above.

Bad call data and an unresolvable entry raise `ServiceValidationError` with the
same precise messages the service validators build (AP12); the prefix of the
message names the surface the call came from (`services:` or `websocket:`). A
workflow rejection such as an unknown child still surfaces the logic layer's
`ValueError`. An unauthenticated, inactive or unrecognised **connection user**,
and a rights violation, raise `PermissionsRequired`, a local subclass of core
`homeassistant.exceptions.Unauthorized`, so core reports `code: unauthorized`.

An entry that is **reloading** is answerable all the same. A write of the panel
reloads the entry (the progress sensor of a new exercise needs a new entity),
and the reload takes the entry out of `hass.data` for a moment: the coordinator
of the reloading entry waits in a stash (`const.RELOADING_KEY`) instead, and the
resolution finds it there (`services_target.resolve_entry`). The panel reads the
document right after a write -- that read landed in the gap and was refused with
"no LernTausch entry is set up on this Home Assistant".

### Example: child submits an answer

Send (over a connection whose `user.id` equals a child's `ha_user_id`):

```json
{ "id": 7,
  "type": "lerntausch/submit_answer",
  "challenge_id": "ch-c1-math:g3:11-6-0",
  "answer": 5 }
```

Receive ack:

```json
{ "ack": "submitted", "challenge_id": "ch-c1-math:g3:11-6-0" }
```

## Entry target

Every command works on **one** config entry. `config_entry_id` names it; with a
single entry set up that one is the implicit target. With **several** entries a
command without a target is refused with a `ServiceValidationError` that
**names the entries to choose from** (the title of the entry and its id):

```
websocket: multiple LernTausch entries are set up; a config_entry_id target is required (choose one of: Familie Ada (eid-a), Familie Cem (eid-b))
```

The **viewer** is resolved against that same entry: the children of the
targeted entry are the ones a caller may be, and the parent's view is the state
of that entry. A viewer resolved against another entry would be resolved
against the wrong children — before AP32 the viewer was resolved against the
singleton, which broke **every** command as soon as a second entry was set up.

A client that shows a specific child therefore has to name the entry too — the
bundled card does not yet (AP20).

## The clock

A command runs on the **coordinator's** clock — the wall clock of the machine
Home Assistant runs on. The protocol has no `now` and no `seed`: a message that
carries one is refused by core's schema validation.

That is not a formality. A caller that could set the clock would walk around
the expiry window (`now` in the past), move the lockout years away (`now` in
the future — the result history is pruned with it) and pick the easiest task
(`seed`). The **service** path has the same rule: `now` and `seed` count only
in the system context, i.e. for an automation
(`custom_components/lerntausch/services_rights.py`).

## Rights model

The viewer is resolved from the connection's authenticated `User`
(`ws_payload_filter.resolve_viewer` / `viewer_for_connection`) and the optional
child config `Child.ha_user_id`. A `Viewer` is either the `ROLE_PARENT` role or
the `ROLE_CHILD` role, which carries the enrolled `child_id`:

* **parent** — `connection.user.is_admin` is true, or `connection.user.id` is
  the account of a usable `parent` config subentry. Every configured parent may
  approve; the coordinator derives the parent accounts from those subentries and
  hands them to the registry (`ws_registry.set_approvers`) on every setup and
  every reload. Admins stay parents even without a parent subentry; without any
  parent subentry only the admins hold the parent role;
* **child** — `connection.user.id` equals a child's `Child.ha_user_id` when that
  account link is set, otherwise the child's `child_id` (the token the current
  single-entry setup produces before any account link exists);
* missing / inactive / unknown connection user — `PermissionsRequired`
  (a subclass of core `Unauthorized`).

The order of the three is the safe one: an **admin** stays a parent even when
the account is linked to a child, and a **child's** account stays a child even
when its id is (wrongly) listed as a parent account — a child is never a parent,
and the parent form refuses such an account.

Core's own decorators are only the simple cases: `require_admin` refuses a
command when `not user.is_admin` and `ws_require_user` refuses until the user is
active/owner/system user. Neither can express "admin **or** a configured parent
account", which is why the gate here reads the resolved viewer instead.

| Role   | May call                                                          | May see                                                       |
|--------|-------------------------------------------------------------------|---------------------------------------------------------------|
| parent | every command                                                     | whole state (answers, targets, history, rules, all children)  |
| child  | `subscribe_state`, `get_state`, `submit_answer` (own challenge)   | their own **status** and their own **open** challenge         |

`lerntausch/get_config` is a **parent** command: it hands out the
configuration of the entry, which is what the config panel reads (**AP80**).

A child calling a parent-only command (offer, grade, reset) is rejected, and so
is a child submitting to a challenge they do not own (`challenge_id` owner check).
A `user` key inside `msg` is never read: rights come from the connection only.

**Every** handler runs the role check before it does anything at all (AP32):
`require_role(command, viewer)` is the first statement of each handler, after
the entry and the viewer are resolved. `submit_answer` runs the owner check on
top of it. The gate is therefore *fail-closed*: a command that is not listed as
a child command is a parent command, whatever the handler forgets to say.

The **service** path (`lerntausch.*`) has its own gate since AP31, because core
checks no rights on a service call: the caller is read from the call's
`context` — the account the call was made for, which core fills in for the UI
and the WebSocket API — and the same viewer is resolved with the same rules (see
`custom_components/lerntausch/services_rights.py`). A call **without** a user in
its context is a *system* call (an automation) and is let through; a call from a
user context keeps neither its `now` nor its `seed`, because the clock is not
the caller's to choose.

## Event stream (`subscribe_state`)

While subscribed, every state-changing command pushes lifecycle events. The
event payload itself is leak-free (never carries task payloads). Events:

```json
{ "type": "lerntausch/state", "event": "offered",  "challenge_id": "<id>", "child_id": "<id>", "kind": "math" }
{ "type": "lerntausch/state", "event": "graded",   "challenge_id": "<id>", "child_id": "<id>", "correct": true }
{ "type": "lerntausch/state", "event": "lockout",  "child_id": "<id>", "locked_until": "<iso>" }
```

A parent receives all events; a child receives only events whose `child_id`
equals their own. The snapshot at subscribe time is emitted as events derived
from an empty document to the current one.

## `get_state` payload

Parent (`filter_payload(Viewer(ROLE_PARENT, ...), state, now, repair_issues)`) ->
the full `state_to_json` document (children — incl. their `ha_user_id` link —, tasks with
payloads, rules, challenges, results) plus the `repair_issues` of the entry:
the parent-facing information lives on this rights-filtered surface and **not**
in a `persistent_notification`, which every account may read (AP35/F7).

Child (`filter_payload(Viewer(ROLE_CHILD, ...), state, now)`); `viewer` is always the
enrolled `child_id`, never the HA user id:

```json
{ "viewer": "c1",
  "status": { "phase": "offered", "locked": false, "locked_until": null,
              "attempts_used": 0, "max_attempts": 2,
              "challenge_issued_at": "2026-12-08T10:00:00",
              "challenge_due_at": "2026-12-08T10:30:00",
              "challenge_expiry_minutes": 30, "expired": false,
              "child_name": "Anna", "grade": 3, "school_type": "mittelschule" },
  "open_challenges": [ { "challenge_id": "<id>", "kind": "mc", "question": "Which one is red?",
                         "options": ["red", "blue"] } ] }
```

The **status** block is the child's own view (AP35/F14): the workflow facts of
`ws_payload_filter.entity_status_view` plus the data about the *person* — the
child may know their own name, their own class and their own school type. The
entity attribute does **not** carry them: an entity attribute is visible to
every browser user, so a sibling would read the class of the other child
(AP35/F9).

The **options** of a multiple-choice task are part of the child view, because
without them the task cannot be answered at all (`logic/checkers.check_mc`
wants an option index or an option text). The key that names the right option
(`correct`) is not part of the view.

## `get_dashboard` payload (**AP88**)

The command the **two cards of the dashboard** read (`lerntausch-child-card`
and `lerntausch-parent-card`). It answers with the document that fits the
**role** of the caller, so the parent card no longer pulls the whole state
over the wire.

**A child** gets its own card:

```json
{ "role": "child",
  "child_id": "anna",
  "name": "Anna",
  "grade": 5,
  "school_type": "mittelschule",
  "phase": "awaiting_approval",
  "locked": false,
  "locked_until": null,
  "attempts_used": 1,
  "max_attempts": 3,
  "due_at": "2026-12-15T16:30:00+01:00",
  "expired": false,
  "challenge": { "id": "ch-…", "kind": "math", "question": "7 × 8 = ?" },
  "points": 120,
  "level": 3,
  "level_into": 20,
  "level_needed": 100,
  "level_progress": 0.2,
  "day_streak": 3,
  "badges": [{ "id": "first_task", "icon": "mdi:rocket-launch" }],
  "today": 2,
  "goal": 3,
  "privileges": ["garden"],
  "exercise": { "exercise_id": "…", "assignment_id": "…", "name": "Mathe-Woche",
                "count": 10, "right": 6, "wrong": 1, "reward": "Tablet",
                "grade": null, "pass_grade": 3, "status": "open" },
  "subjects": { "math": { "grade": 2.5, "last_grade": 2, "previous_grade": 3,
                          "improved": true, "run_id": "uebung-mathe:ada:2" } } }
```

**A parent** gets the parent card:

```json
{ "role": "parent",
  "children": [ { "…": "the child document of above" } ],
  "pending_approvals": [ { "challenge_id": "ch-…", "child_id": "anna",
                           "child_name": "Anna", "kind": "math",
                           "question": "7 × 8 = ?", "given_answer": 56,
                           "attempts": 1, "resolved_at": "2026-12-15T16:01:00+01:00",
                           "reward": "Tablet" } ],
  "week": { "anna": [1, 0, 2, 1, 3, 0, 2] } }
```

Three rules shape both documents:

* **no answer travels** -- the payload of a task is filtered by
  `sanitize_task_payload`, so `correct`, `target`, `expected`, `answers` and
  `word` never come with (the options of a multiple-choice task do, without
  the key that names the right one);
* **no data of a sibling travels** to a child -- the child document is built
  for one child and names nobody else;
* **the points travel in the view, not in an entity** -- an entity attribute
  is visible to every browser user (AP35), the score of a child does not go
  there (WORKINGPLAN §16.2, Q25).

## `get_config` payload (**AP80**)

The **config panel** (`/lerntausch`, under *Settings > Devices & services*)
reads the **configuration** of the entry, not its runtime state. The command
answers with the document of `ws_config_view.py` -- one whitelist record per
configured object:

```json
{ "children":   [ {"child_id": "c1", "name": "Ada", "ha_user_id": "u-c1",
                   "grade": 3, "birth_year": 2017, "school_type": "mittelschule"} ],
  "tasks":      [ {"task_id": "math:g3:11-6-0", "kind": "math",
                   "question": "11 - 6 = ?", "grade": 3} ],
  "rules":      [ {"rule_id": "r1", "privilege": "garden", "task_ids": ["math:g3:11-6-0"],
                   "max_attempts": 2, "expiry_minutes": 30, "lockout_minutes": 15,
                   "require_approval": true} ],
  "rewards":    [ {"privilege": "garden", "entity_id": "switch.greenhouse",
                   "action": "turn_on", "value": null, "revert_action": "turn_off"} ],
  "choreops_links":   [ {"child_id": "c1", "choreops_entry_id": "choreops-1",
                          "privilege": "garden", "user_name": "Ada",
                          "reward_name": "Bildschirmzeit",
                          "cost_override": 0, "bonus_name": null} ],
  "choreops_rewards": [ {"privilege": "garden", "choreops_entry_id": "choreops-1",
                          "reward_name": "Garten", "cost_override": 10} ],
  "parents":    [ {"parent_id": "u-mama", "ha_user_id": "u-mama",
                   "notify_service": "notify.mobile_app_mama",
                   "notify_enabled": true, "notify_active": true,
                   "own_view": false} ],
  "repair_issues": ["choreops_link_broken: Ada"] }
```

The command is **parent-only**: a viewer without the parent's rights is
refused with `unauthorized`, and the panel says so in words instead of showing
an empty page. The **task payload** does not travel -- only the **question**
(and the class it is meant for), through the same whitelist the other frontend
surfaces use, so the key that names the right answer cannot leak. The
**runtime data** (open challenges, results, unlocked privileges) is not part of
the document either: the panel is a picture of what the entry is set up to do.

A parent carries its **switch** (`notify_enabled`) and the **effect** it has
(`notify_active`): a switch on a parent without a target delivers nothing
(§13.4), so the panel shows what really happens -- and not a switch that says
"on" while no note can reach that parent. `notify_service` is `null` when the
parent has no target of its own.

## `export_tasks` / `import_tasks` (**AP81**)

The task exchange of the config panel's task page. Both commands are
**parent-only** and answer exactly what the actions
`lerntausch_export_tasks`/`lerntausch_import_tasks` answer
(`docs/task-format.md`).

| Command | Fields | Answer |
| --- | --- | --- |
| `lerntausch/export_tasks` | `format` (`json`/`csv`, optional), `deck` (optional), `set_id` (optional: only that task set, its name as deck), `config_entry_id` | `document`, `skipped`, `csv` for the table form |
| `lerntausch/import_tasks` | `document` (text, JSON or CSV), `format` (optional, guessed), `dry_run` (optional), `set_id` / `set_name` (optional: the task set the tasks join; without them a document's `deck` names the set), `config_entry_id` | `tasks`, `created`, `updated`, `dry_run`, `set_id` when a set was filled |

A document that breaks a rule is refused as a whole; the error message lists
every problem.

## `set_task_image` / `generate_tasks` (**AP82**, **AP83**)

Both are **parent-only**.

| Command | Fields | Answer |
| --- | --- | --- |
| `lerntausch/set_task_image` | `task_id`, `image` (`data:image/...;base64,...` or `null` to remove), `config_entry_id` | `task_id`, `image` (the stored path `/lerntausch/media/<hash>.<ext>` or `null`) |
| `lerntausch/generate_tasks` | `subject`, `grade`, `count` (1-20, default 5), `language` (default `de`), `prompt` (≤ 500 chars), `kinds` (`number`/`choice`/`text`/`cloze`), `entity_id` (an `ai_task.*` entity, optional), `config_entry_id` | `document` (a `lerntausch.tasks` preview, nothing saved), `problems`, `rounds` |

A child view carries the `image` and the `solution_hint` of an open challenge next to its question, and `has_tip: true` when the task has a tip.

| Command | Fields | Result |
| --- | --- | --- |
| `lerntausch/get_tip` | `challenge_id`, `config_entry_id` | `challenge_id`, `tip` (empty text when the task has none). A child may ask for their own open challenge only; the tip never travels with the challenge itself. |

## `delete_tasks` / `save_task_set` / `delete_task_set` (v0.14.0)

The task management of the panel; all three are **parent-only**.

| Command | Fields | Answer |
| --- | --- | --- |
| `lerntausch/delete_tasks` | `task_ids` (one or more), `config_entry_id` | `deleted`, `rules_updated`, `rules_removed` (privileges of rules left without a task), `exercises_updated` (v0.19.3: the exercises that lost a task) |
| `lerntausch/save_task_set` | `set_id` (absent: a new set), `name`, `enabled`, `all_children` (v0.16.0), `child_ids`, `match_grade` (v0.16.0), `task_ids` (replace), `add_task_ids`, `remove_task_ids`, `config_entry_id` | `set_id`, `name`, `enabled`, `all_children`, `child_ids`, `match_grade`, `task_ids` |
| `lerntausch/delete_task_set` | `set_id`, `config_entry_id` | `set_id` |
| `lerntausch/save_child_plan` (v0.16.0) | `child_id`, `hide_task_ids`, `show_task_ids`, `generate_math`, `config_entry_id` | `child_id`, `exceptions`, `generate_math` |

Deleting a task also drops it from every rule, task set and child filter --
and since **v0.19.3** from every exercise: an exercise of fixed tasks keeps the
tasks that are there, an exercise left without any task switches to the filter
source (it keeps its name, its quota and its reward). Since
v0.14.1 `delete_tasks` also takes a task the entry holds outside any subentry
(a calculation the generator built, `math:g…`): it leaves the stored state with
its open challenges and results. A task of kind `math` carries the `subject`
`math` in `get_config` even without one of its own. A
task set is a `task_set` config subentry. **Who gets a task (v0.16.0):** a child
gets exactly the tasks of the **enabled** sets that tick it (`all_children` or
`child_ids`), minus its exceptions (`blocked_task_ids` of the child); with
`match_grade` only the tasks that fit its class (+-1). A task in no set goes to
nobody (an entry without any set keeps the old rule: every task by class).
`get_config` carries `task_sets`, the `sets` of each task and, per child, the
`task_ids` the rotation may offer it, the `set_task_ids` of its sets whatever
the class, its `exceptions` and `generate_math`. A one-time migration
(`entry.data.assignment_version = 2`) puts tasks in no set into "Allgemein"
(all children) and turns the old child filters into exceptions.

## `manage_tags` (v0.26.0)

The tag management of the panel; **parent-only**.

| Command | Fields | Answer |
| --- | --- | --- |
| `lerntausch/manage_tags` | `action` (`rename`, `merge` or `delete`), `tags` (the tags to change; exactly one for `rename`), `target` (the new or the merged-into tag, not for `delete`), `config_entry_id` | `action`, `target`, `tasks_updated`, `exercises_updated` |

The tags are rewritten in every task subentry that carries them; duplicates
that a merge creates are dropped. The `filter_tags` of exercises follow a rename
or merge. A `delete` of a tag an exercise still filters by is refused, as is a
request no task carries the tag for. `get_config` carries per task `title`,
`school_type`, the merged `tags` and `own_tags` (only the stored ones, the ones
`manage_tags` changes).

## `save_reward` / `delete_reward` / `save_choreops_child` (v0.15.0)

The rewards page of the panel; all three are **parent-only**.

| Command | Fields | Answer |
| --- | --- | --- |
| `lerntausch/save_reward` | `privilege` (the name), `choreops_reward` (empty: none), `choreops_entry_id` (only with several instances), `cost_override` (`null` = ChoreOps price, `0` = free), `config_entry_id`; `task_ids` is accepted and ignored since v0.17.0 | `privilege`, `choreops_reward` |
| `lerntausch/delete_reward` | `privilege`, `config_entry_id` | `privilege` |
| `lerntausch/save_choreops_child` | `child_id`, `user_name` (empty: disconnect), `choreops_entry_id`, `config_entry_id` | `child_id`, `connected` (and `user_name` when connected) |

Since v0.17.0 `save_reward` writes a `reward_def` subentry (unique id
`belohnung:<name>`) and the `choreops_reward` subentry of the privilege;
`delete_reward` removes the reward, a legacy rule of the same name, the entity
reward and the ChoreOps reward, and clears the `reward` of every exercise that
named it. `get_config` lists the rewards as `reward_defs` (names). Every ChoreOps name is
checked against the names ChoreOps exposes; `get_config` carries them as
`choreops: {installed, entries: [{entry_id, title, users, rewards, approvers}]}`
-- `approvers` is the ChoreOps mirror only and the page reads no approver from
it any more. Since **v0.20.0** (AP101) there is no approver in the mapping and
no per-parent table: every parent account may confirm and confirms in its own
name. Old `approver_name`/`parent_approvers` keys still load and are dropped;
the command ignores them if sent.
Since v0.17.0 a reward is given for every **passed exercise** (below).

## Exercises (v0.17.0) and assignments (v0.20.0)

An **exercise** (`exercise` subentry, unique id `uebung-<slug>`) is the task
definition: it draws `count` (X) tasks per run. An **assignment**
(`assignment` subentry, unique id `zuteilung-<slug>`) says who gets which
exercise, when, what for and which grade passes. Once an entry has at least one
assignment, a child is only offered tasks of its open run.

| Command | Fields | Answer |
| --- | --- | --- |
| `lerntausch/save_exercise` | `exercise_id` (none: new), `name`, `source` (`filter` or `tasks`), `task_ids`, `filter_subject`, `filter_grade` (`null`: any), `filter_tags`, `filter_set_ids`, `filter_lang`, `count` (1..50), `repeat` (`once`, `again`, `daily`, `weekly`, `monthly`), `retry_minutes` (0..10080), `require_approval`, `max_attempts`, `expiry_minutes`, `period_weekday` (0 = Monday), `period_day` (1..28), `period_time` (`HH:MM`, local), `config_entry_id` | `exercise_id` and the stored fields |
| `lerntausch/delete_exercise` | `exercise_id`, `config_entry_id` | `exercise_id` |
| `lerntausch/preview_exercise` | the fields of `save_exercise` | `count`, `children: {child_id: matching tasks}` |
| `lerntausch/reset_exercise_run` | `exercise_id`, `child_id`, `config_entry_id` | `exercise_id`, `child_id`, `removed` |
| `lerntausch/reset_values` | `scope` (`subject` or `child`), `child_id`, `subject` (for `subject`), `config_entry_id` | `scope`, `child_id`, `subject`, `removed` (rounds) |
| `lerntausch/save_assignment` | `assignment_id` (none: new), `exercise_id`, `child_id`, `reward` (a new name creates the reward), `pass_grade` (1..6), `start_date`/`end_date` (`YYYY-MM-DD`, empty: open), `enabled`, `config_entry_id` | `assignment_id` and the stored fields |
| `lerntausch/delete_assignment` | `assignment_id`, `config_entry_id` | `assignment_id` |
| `lerntausch/save_child` (**admin**) | `child_id` (none: new), `ha_user_id`, `grade`, `birth_year`, `school_type`, `notify_service` (`null`: none), `config_entry_id` | `child_id`, `name` |
| `lerntausch/save_parent` (**admin**) | `parent_id` (none: new), `ha_user_id`, `notify_service`, `own_view`, `config_entry_id` | `parent_id`, `name` |

`save_child` and `save_parent` (v1.4.0) refuse what the subentry forms refuse, with the
message `<key>: <detail>` (keys of `flow_errors.py`). For an admin `get_config` carries
`people`: `accounts` (`id`, `name`, `admin`), `notify_services` (`id`, `name`) and
`child_notify` (child id to notify service).

Candidates are the tasks that match the filter, or the fixed `task_ids`, minus the
child's exceptions. Since v1.3.0 the assignment alone says who practises; the
children ticked on a task set only count in an entry without exercises and for an
exercise with `legacy_sets: true` (read-only in `get_config`): a filter stored
before v1.3.0 whose tasks would change for an assigned child. Saving `source`,
`task_ids` or a `filter_*` field ends it. Once there is an exercise, `task_ids` and
`set_task_ids` of a child are the tasks its assigned exercises may draw. The tasks are drawn
**live**: the next one is picked at random from the pool when the child needs
it. Only the first try of a task counts; an expired task without an attempt is
not counted and comes again. A run ends when all `count` tasks are answered; it
then gets a **grade** 1..6 (>= 90 % right is 1, >= 70 % 2, >= 50 % 3, >= 40 % 4,
>= 20 % 5, below that 6) and **passes** when the grade is equal or better than
the assignment's `pass_grade` -- then the assignment's reward is granted once.
A failed run starts anew after `retry_minutes` (with `once` and `0`: never)
and prefers tasks the last run did not use. Since v0.17.1 `daily`/`weekly`/`monthly`
allow one pass per period (it begins at `period_time` every day, on
`period_weekday`, or on `period_day`; Home Assistant's time zone); an open run
whose period or the assignment's dates ran out gets the status `expired`
(neither passed nor failed). The last 30 finished runs per child and exercise
are kept.

**Pausing (v1.3.2):** only an assignment is paused (`enabled: false`): it starts no
run for its child, and an open run gets the status `expired`. The `enabled` of an
exercise is gone; `save_exercise` still accepts it and ignores it.

**The subject grade (v0.20.0):** the grade of a child in a subject is the
average of the last finished runs in it. The entry option `grade_window` says
how many runs count (default 10; an empty field means all runs). A child
without a finished run has no subject grade.

**The tasks of an exercise (v0.19.3, v0.19.4):** `save_exercise` refuses a
`task_ids` the entry does not know. Known is a task the entry **configures** or
the **state** holds — the state is the list the page offers in its picker (a
task the entry only holds in its state, because a child answered it, is a task
the page offers), the configuration covers a task the coordinator has not
derived yet. The runtime copy of an exercise is
cleaned up like the one of a task set: it names only the tasks the entry knows,
and an exercise left without any task switches to the filter source.

`get_config` carries `exercises` (the fields above plus `available: {child_id:
matching tasks}`), `assignments` (`assignment_id` and the fields above) and per
child `runs` (newest first: `run_id`, `exercise_id`, `assignment_id`, `name`,
`status` `open`/`passed`/`failed`/`expired`, `current`, `count`, `right`, `wrong`,
`grade`, `pass_grade`, `subject`, `started_at`, `finished_at`, `reward`) plus
`subject_grades` (the average per subject). The runs live in the store
(`exercise_runs`). A one-time migration (`entry.data.reward_version = 3`)
turns every legacy `rule` into a `reward_def` plus an exercise with exactly its
tasks (`repeat: again`) and an assignment per child; a legacy exercise that
still carries `required`, `reward`, `all_children`, `child_ids`, `start_date`
or `end_date` loses those fields and gets the matching assignments.

## Why child payloads cannot leak answers

`ws_payload_filter.py` serialises a child view **only** by reading a fixed
whitelist of scalar fields (`challenge_id`, `Task.kind.value`,
`payload["question"]`, `payload["options"]`). Every answer-carrying key —
`target`, `expected`, `operands`, `operator` (math), `correct` (multiple
choice), `word` and `answers` (vocabulary) — plus `task_id` (which encodes
operands/operator) are never read, so they are structurally impossible to
include: the child document is built as a new mapping from those fields and
nothing else. The child document also omits the other children, the
`tasks`/`rules` catalogues and the `results` history, which are never iterated.
Tests assert none of those key names appear anywhere in the JSON text of a
child view.

## Child account links

`Child.ha_user_id` (logic model, AP13) is the Home Assistant user id that speaks
for that child; `docs/choreops_api.md` shows the same precedent (ChoreOps stores
`ha_user_id` on its user records). It is optional: `null` or an absent key means
"no link yet", it must not be blank when present, and two children may not share
one link (`docs/STATUS.md` AP13 notes). A shared tablet stays a **card-level**
gate: the child sends only `challenge_id`, and the owner check above already
prevents cross-submission.

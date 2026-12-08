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
> from the **connection**, not from the message (see "Rights model").

## Transport

Every request is a JSON object with `"type"` naming the command. Nothing in the
message identifies the caller: core injects the authenticated user on the
connection — `ActiveConnection.user`, a `User` record with `id`, `name`, `is_admin`
and `is_owner` — and hands that connection to the command handler (see
`docs/config_ui.md` §2.6). A real frontend only ever sends the fields listed
below; there is no user/rights field to fill in.

The command acknowledgement is the object returned on the `result` field;
event subscriptions are pushed as separate JSON messages while subscribed.

## Commands

| Command (`type`)                | Rights            | Fields                                                     | Returns (ack)                                       |
|---------------------------------|-------------------|------------------------------------------------------------|-----------------------------------------------------|
| `lerntausch/subscribe_state`    | parent, child     | —                                                          | `{"ack":"subscribed","events":[...]}`               |
| `lerntausch/offer_challenge`    | parent            | `child_id` (req), `now`, `seed`, `config_entry_id`         | `{"challenge_id": "<id>"}`                          |
| `lerntausch/submit_answer`      | parent, own-child | `challenge_id` (req), `answer` (req), `now`, `config_entry_id` | `{"ack":"submitted","challenge_id":"<id>"}`          |
| `lerntausch/get_state`          | parent, child     | —                                                          | the rights-filtered state view (see below)          |
| `lerntausch/set_child_grade`    | parent            | `child_id` (req), `grade` (req), `config_entry_id`        | `{"child_id":"<id>","grade":<int>}`                 |
| `lerntausch/reset_lockout`      | parent            | `child_id` (req), `config_entry_id`                       | `{"child_id":"<id>","locked_until":<str|null>}`     |

Bad call data and an unresolvable entry raise `ServiceValidationError` with the
same precise messages the service validators build (AP12); a workflow rejection
such as an unknown child still surfaces the logic layer's `ValueError`. An
unauthenticated, inactive or unrecognised **connection user**, and a rights
violation, raise `PermissionsRequired`, a local subclass of core
`homeassistant.exceptions.Unauthorized`, so core reports `code: unauthorized`.

### Example: child submits an answer

Send (over a connection whose `user.id` equals a child's `ha_user_id`):

```json
{ "type": "lerntausch/submit_answer",
  "challenge_id": "ch-c1-math:g3:11-6-0", "answer": 5, "now": "2026-12-03T16:01:00" }
```

Receive ack:

```json
{ "ack": "submitted", "challenge_id": "ch-c1-math:g3:11-6-0" }
```

## Rights model

The viewer is resolved from the connection's authenticated `User`
(`ws_payload_filter.resolve_viewer` / `viewer_for_connection`) and the optional
child config `Child.ha_user_id`. A `Viewer` is either the `ROLE_PARENT` role or
the `ROLE_CHILD` role, which carries the enrolled `child_id`:

* **parent** — `connection.user.is_admin` is true, or `connection.user.id` is in
  the entry's explicit approver ids (`websocket_api.set_approvers(hass, ids)`;
  the config surface that stores those ids lands in AP14/AP15, until then the
  registry entry under `WS_REGISTRY_KEY` is the seam and the default is empty,
  i.e. admins only);
* **child** — `connection.user.id` equals a child's `Child.ha_user_id` when that
  account link is set, otherwise the child's `child_id` (the token the current
  single-entry setup produces before any account link exists);
* missing / inactive / unknown connection user — `PermissionsRequired`
  (a subclass of core `Unauthorized`).

Core's own decorators are only the simple cases: `require_admin` refuses a
command when `not user.is_admin` and `ws_require_user` refuses until the user is
active/owner/system user. Neither can express "admin **or** an explicit approver
list", which is why the gate here reads the resolved viewer instead.

| Role   | May call                                                          | May see                                                       |
|--------|-------------------------------------------------------------------|---------------------------------------------------------------|
| parent | every command                                                     | whole state (answers, targets, history, rules, all children)  |
| child  | `subscribe_state`, `get_state`, `submit_answer` (own challenge)   | only their own **open** challenge: id, `kind`, `question`     |

A child calling a parent-only command (offer, grade, reset) is rejected, and so
is a child submitting to a challenge they do not own (`challenge_id` owner check).
A `user` key inside `msg` is never read: rights come from the connection only.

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

Parent (`filter_payload(Viewer(ROLE_PARENT, ...), state)`) -> the full
`state_to_json` document (children — incl. their `ha_user_id` link —, tasks with
payloads, rules, challenges, results).

Child (`filter_payload(Viewer(ROLE_CHILD, ...), state)`); `viewer` is always the
enrolled `child_id`, never the HA user id:

```json
{ "viewer": "c1",
  "open_challenges": [ { "challenge_id": "<id>", "kind": "math", "question": "11 - 6 = ?" } ] }
```

## Why child payloads cannot leak answers

`ws_payload_filter.py` serialises a child view **only** by reading a fixed
whitelist of scalar fields (`challenge_id`, `Task.kind.value`,
`payload["question"]`). Every answer-carrying key — `target`, `expected`,
`operands`, `operator` (math), `correct` and `options` (multiple choice),
`answers` (vocabulary) — plus `task_id` (which encodes operands/operator) are
never read, so they are structurally impossible to include: the child document
is built as a new mapping from those three fields and nothing else. The child
document also omits the other children, the `tasks`/`rules` catalogues and the
`results` history, which are never iterated. Tests assert none of those key
names appear anywhere in the JSON text of a child view.

## Child account links

`Child.ha_user_id` (logic model, AP13) is the Home Assistant user id that speaks
for that child; `docs/choreops_api.md` shows the same precedent (ChoreOps stores
`ha_user_id` on its user records). It is optional: `null` or an absent key means
"no link yet", it must not be blank when present, and two children may not share
one link (`docs/STATUS.md` AP13 notes). A shared tablet stays a **card-level**
gate: the child sends only `challenge_id`, and the owner check above already
prevents cross-submission.

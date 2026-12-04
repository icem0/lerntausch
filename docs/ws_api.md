# WebSocket API

The LernTausch integration exposes a set of `lerntausch/...` WebSocket
commands. They are a thin transport on top of the `services.py` surface: each
command reuses the same schema validators and `svc_*` handlers and persists
through the coordinator, so no state transition is duplicated in the wire layer.

Implementation: `custom_components/lerntausch/websocket_api.py` (commands) and
`custom_components/lerntausch/ws_payload_filter.py` (rights + payload filter).
Registration happens through `register_commands(hass)` which calls
`hass.websocket.async_register_command(command)` for every command.

> This environment ships neither Home Assistant nor `websocket_server`, so the
> commands are exercised through a fake `homeassistant.websocket` registry in
> `tests/ha/conftest.py`. The wire shapes below match HA's websocket protocol
> (a JSON message with a `"type"` discriminator and a `"user"` user context).

## Transport

Every request is a JSON object with `"type"` naming the command. HA injects the
authenticated `"user"` on the message; that value is the rights token (see
rights table). The command acknowledgement is the object returned on the
`result` field; event subscriptions are pushed as separate JSON messages while
subscribed.

## Commands

| Command (`type`)                | Rights  | Fields                                                    | Returns (ack)                                            |
|---------------------------------|---------|-----------------------------------------------------------|----------------------------------------------------------|
| `lerntausch/subscribe_state`    | parent, child | —                                                        | `{"ack":"subscribed","events":[...]}`                    |
| `lerntausch/offer_challenge`    | parent  | `child_id` (req), `now`, `seed`, `config_entry_id`        | `{"challenge_id": "<id>"}`                               |
| `lerntausch/submit_answer`      | parent, own-child | `challenge_id` (req), `answer` (req), `now`, `config_entry_id` | `{"ack":"submitted","challenge_id":"<id>"}` |
| `lerntausch/get_state`          | parent, child | —                                                        | the rights-filtered state view (see below)               |
| `lerntausch/set_child_grade`    | parent  | `child_id` (req), `grade` (req), `config_entry_id`       | `{"child_id":"<id>","grade":<int>}`                      |
| `lerntausch/reset_lockout`      | parent  | `child_id` (req), `config_entry_id`                      | `{"child_id":"<id>","locked_until":<str|null>}`          |

Bad call data and an unresolvable entry raise `ServiceValidationError` with the
same precise messages the service validators build (AP12); a workflow rejection
such as an unknown child still surfaces the logic layer's `ValueError`. A
missing/unknown `"user"` or a rights violation raises `PermissionsRequired`
(`PermissionsRequiredError` in the shim) instead.

### Example: child submits an answer

Send:

```json
{ "type": "lerntausch/submit_answer", "user": "c1",
  "challenge_id": "ch-c1-math:g3:11-6-0", "answer": 5, "now": "2026-12-03T16:01:00" }
```

Receive ack:

```json
{ "ack": "submitted", "challenge_id": "ch-c1-math:g3:11-6-0" }
```

## Rights model

The viewer token is the authenticated `"user"`:

* the privilege-holder token `PARENT_VIEWER` (`"parent"`) -> **parent** role;
* otherwise a token equal to an enrolled child's `child_id` -> that **child**;
* unknown token -> `PermissionsRequired`.

| Role   | May call                                                          | May see                                                        |
|--------|-------------------------------------------------------------------|---------------------------------------------------------------|
| parent | every command                                                     | whole state (answers, targets, history, rules, all children)  |
| child  | `subscribe_state`, `get_state`, `submit_answer` (own challenge)   | only their own **open** challenge: id, `kind`, `question`     |

A child calling a parent-only command (offer, grade, reset) is rejected. A
child submitting to a challenge not owned by them is rejected (`challenge_id`
owner check).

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

Parent (`filter_payload(PARENT_VIEWER, state)`) -> the full `state_to_json`
document (children, tasks with payloads, rules, challenges, results).

Child (`filter_payload(Child, state)`):

```json
{ "viewer": "c1",
  "open_challenges": [ { "challenge_id": "<id>", "kind": "math", "question": "11 - 6 = ?" } ] }
```

## Why child payloads cannot leak answers

`ws_payload_filter.py` serialises a child view **only** by reading a fixed
whitelist of scalar fields (`challenge_id`, `Task.kind.value`,
`payload["question"]`). Every answer-carrying key -- `target`, `expected`,
`operands`, `operator` (math), `correct` and `options` (multiple choice),
`answers` (vocabulary) -- plus `task_id` (which encodes operands/operator) are
never read, so they are structurally impossible to include: the child document
is built as a new mapping from those three fields and nothing else. The child
document also omits the other children, the `tasks`/`rules` catalogues and the
`results` history, which are never iterated. Tests assert none of those key
names appear anywhere in the JSON text of a child view.

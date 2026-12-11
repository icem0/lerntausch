"""
The rights model of the LernTausch **service** path (AP31).

Core checks no rights on a service call: the REST view
(:class:`homeassistant.components.api.APIDomainServicesView`) and the WebSocket
command ``call_service`` both hand the call to
:meth:`homeassistant.core.ServiceRegistry.async_call`, which runs the handler
without asking who the caller is. Whoever is logged in may therefore call every
action -- a child could clear their own lockout, set their own class, offer
themselves a hand-picked task or answer another child's challenge.

The service path closes that gap the way the WebSocket path already does
(:mod:`custom_components.lerntausch.ws_payload_filter`): the **caller** is read
from the call's ``context``, the role is derived with
:func:`custom_components.lerntausch.ws_payload_filter.resolve_viewer` (an admin
or an explicitly approved account is a parent, an enrolled child's account is a
child), and the role is checked **before** the handler changes anything.

Three rules, all of them implemented where they are documented:

* **A user context means a real person.** ``context.user_id`` is set when the
  call comes from the UI or the WebSocket API -- core builds that context in
  ``ActiveConnection.context`` (``components/websocket_api/connection.py``:124)
  and in ``HomeAssistantView.context`` (``helpers/http.py``:144) -- while an
  **automation** runs in the system context (``user_id`` is ``None``). A system
  context is allowed through, because a legitimate automation must not break;
  every action it triggers is therefore a documented system action.
* **A user context must not move the clock.** ``now`` and ``seed`` exist for
  tests and for automations that reason about a fixed point in time. A child
  could use them to walk around the expiry window (``now`` in the past), to
  lock themselves out for years (``now`` in the future -- ``prune_history``
  drops the whole result history and ``lockout_until`` moves the penalty far
  away) or to pick the easiest task (``seed`` makes the choice deterministic).
  In a user context both are therefore **ignored**: ``now`` becomes the
  coordinator's clock and ``seed`` is dropped. They are ignored rather than
  refused, because a stored automation or an action form that carries the
  field keeps working -- only the *effect* of the field is dropped -- while a
  refusal would break a working setup over a field that only ever mattered in
  the system context. The rule is deliberately the same for a parent: the
  rights of a child are not the point, the *clock* is not the caller's to
  choose.
* **A child may only answer their own challenge.** ``submit_answer`` is the
  one action a child may call, and only for a challenge of their own
  (:func:`custom_components.lerntausch.ws_payload_filter.require_challenge_owner`).

The errors are :exc:`homeassistant.exceptions.ServiceValidationError`, the type
the actions UI shows the user -- not the ``Unauthorized`` of the WebSocket
path, which core reports as a generic "unauthorized" without a reason.

The WebSocket path keeps its own gate (``require_role`` and
``require_challenge_owner`` in :mod:`custom_components.lerntausch.websocket_api`):
it knows the authenticated user from the **connection**, and its wire protocol
does not carry ``now``/``seed`` at all (core validates every message and
rejects unknown fields).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .const import (
    SERVICE_APPROVE_ANSWER,
    SERVICE_DENY_ANSWER,
    SERVICE_EXPORT_CONFIG,
    SERVICE_EXPORT_TASKS,
    SERVICE_IMPORT_CATALOG_TASKS,
    SERVICE_IMPORT_CONFIG,
    SERVICE_IMPORT_TASKS,
    SERVICE_LINK_CHILD,
    SERVICE_OFFER_CHALLENGE,
    SERVICE_REPAIR_STATE,
    SERVICE_REQUEST_REWARD,
    SERVICE_RESET_LOCKOUT,
    SERVICE_SET_CHILD_GRADE,
    SERVICE_SUBMIT_ANSWER,
)
from .services_target import resolve_coordinator
from .ws_payload_filter import (
    PermissionsRequired,
    Viewer,
    is_parent,
    require_challenge_owner,
    resolve_viewer,
)
from .ws_registry import approver_ids

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable
    from typing import Any

    from homeassistant import HomeAssistant
    from homeassistant.core import ServiceCall

    from .logic import State

__all__ = [
    "PARENT_ONLY_SERVICES",
    "caller_user_id",
    "effective_now_and_seed",
    "guard_service_call",
    "require_parent_role",
    "require_service_challenge_owner",
    "resolve_caller",
]

# The actions only a parent (privilege holder) may call. A child may call
# ``submit_answer`` -- for their own challenge -- and nothing else. Since **AP57**
# seeding the entry with tasks from the catalog is one of them: it changes the
# configuration, not one child's runtime.
PARENT_ONLY_SERVICES: frozenset[str] = frozenset(
    {
        # **AP59**: an approval is the parent's word, never the child's.
        SERVICE_APPROVE_ANSWER,
        SERVICE_DENY_ANSWER,
        # **AP22**: the configuration of the entry is the parents' business --
        # a child may neither read the whole of it nor rewrite it.
        SERVICE_EXPORT_CONFIG,
        SERVICE_IMPORT_CATALOG_TASKS,
        SERVICE_IMPORT_CONFIG,
        # **AP81**: the tasks carry their solutions.
        SERVICE_EXPORT_TASKS,
        SERVICE_IMPORT_TASKS,
        SERVICE_LINK_CHILD,
        SERVICE_OFFER_CHALLENGE,
        SERVICE_REPAIR_STATE,
        # **AP61** (**Q20**): a reward is the parent's to give -- a child may
        # not ask for one for themselves.
        SERVICE_REQUEST_REWARD,
        SERVICE_RESET_LOCKOUT,
        SERVICE_SET_CHILD_GRADE,
    }
)


#: The key under which the gate hands the **caller's account** to a handler.
#: It is not a menu field: the gate writes it into the validated call data,
#: so a caller cannot name another account (**Q12**). Since **AP76** the
#: approval handlers read it -- the account that decided travels into the
#: context of the ChoreOps call.
CALLER_USER_ID_KEY = "caller_user_id"


def caller_user_id(call: object) -> str | None:
    """
    Return the Home Assistant user id behind a service call, if there is one.

    Core's :class:`homeassistant.core.ServiceCall` carries the
    :class:`homeassistant.core.Context` of the call, and that context carries the
    id of the account the call was made for (``Context.user_id``). A call
    without a user is a **system** call -- an automation, a script, or core
    itself -- and is told apart from a call of a person by exactly this.
    """
    context = getattr(call, "context", None)
    user_id = getattr(context, "user_id", None)
    if isinstance(user_id, str) and user_id:
        return user_id
    return None


async def resolve_caller(
    hass: HomeAssistant,
    call: object,
    state: State,
) -> Viewer | None:
    """
    Return the rights viewer behind a service call, or ``None`` for the system.

    ``None`` means *system context*: nobody is behind the call, so no person is
    refused -- an automation may call every action. A call that names an
    account is resolved against the entry's state exactly as the WebSocket path
    resolves the connection's user: an admin or an explicitly approved account
    is a parent, an enrolled child's account is a child.

    An account that no longer exists (deleted while the browser was open) and
    an account that is not active any more have **no** rights: both are a
    :exc:`homeassistant.exceptions.ServiceValidationError` with a message that
    names the reason, because a silent no-op would leave the caller wondering.
    """
    user_id = caller_user_id(call)
    if user_id is None:
        return None
    user = await hass.auth.async_get_user(user_id)
    if user is None:
        msg = (
            f"services: the Home Assistant account {user_id!r} of this call "
            "no longer exists"
        )
        raise ServiceValidationError(msg)
    try:
        return resolve_viewer(state, user, approver_ids(hass))
    except PermissionsRequired as err:
        raise ServiceValidationError(_as_service_reason(str(err))) from err


def require_parent_role(service: str, viewer: Viewer | None) -> None:
    """
    Refuse a parent-only action to a child.

    A system context (an automation) is let through: it is not a person, and a
    legitimate automation must not break because of a rights check.
    """
    if viewer is None or is_parent(viewer):
        return
    msg = f"services: {service} requires the parent (privilege-holder) role"
    raise ServiceValidationError(msg)


def require_service_challenge_owner(
    state: State,
    challenge_id: str,
    viewer: Viewer | None,
) -> None:
    """
    Refuse a child the right to answer a challenge that is not their own.

    A parent may answer any challenge (the WebSocket path allows that too) and
    a system context may answer any challenge (an automation submits on behalf
    of whoever it serves).
    """
    if viewer is None:
        return
    try:
        require_challenge_owner(state, challenge_id, viewer)
    except PermissionsRequired as err:
        raise ServiceValidationError(_as_service_reason(str(err))) from err


def effective_now_and_seed(
    data: Mapping[str, object],
    viewer: Viewer | None,
    clock: str,
) -> tuple[str, int | None]:
    """
    Return the ``(now, seed)`` a call runs with.

    A call from a **user context** gets neither: ``now`` becomes the
    coordinator's clock and ``seed`` is dropped. The reason is in the module
    docstring -- a child must not be able to move the clock (which would walk
    around the expiry window, the lockout and the history pruning) or to pick
    the task (which would let them choose the easiest one).

    A call from the **system context** keeps both: ``now`` is the timestamp the
    caller named (an automation that reasons about a fixed point in time, a
    test), and ``seed`` makes the task choice reproducible. A call that names no
    ``now`` at all runs on the coordinator's clock.
    """
    if viewer is not None:
        return clock, None
    now = data.get("now")
    seed = data.get("seed")
    return (
        str(now) if now else clock,
        seed if isinstance(seed, int) and not isinstance(seed, bool) else None,
    )


def _as_service_reason(reason: str) -> str:
    """Return a rights refusal in the wording of the service path."""
    return f"services: {reason.removeprefix('websocket: ')}"


def _call_data(call: ServiceCall) -> Mapping[str, object]:
    """Return the validated call data of a service call."""
    data = getattr(call, "data", None)
    if not isinstance(data, Mapping):
        msg = "services: the service call carries no data"
        raise ServiceValidationError(msg)
    return data


async def guard_service_call(
    hass: HomeAssistant,
    handler: Callable[[HomeAssistant, Mapping[str, object]], Awaitable[Any]],
    service: str,
    call: ServiceCall,
) -> Any:
    """
    Run one service handler behind the rights gate of the service path (AP31).

    The caller is the account the call was made for -- core puts it into the
    call's ``context``; a call without one is a system call (an automation),
    which is let through. A parent-only action is refused to a child, and
    ``submit_answer`` is refused to a child that does not own the challenge.

    A call from a user context also loses its ``now`` and its ``seed``: the
    clock is the coordinator's, not the caller's (see the module docstring).

    The **caller's account** is written into the validated data under
    :data:`CALLER_USER_ID_KEY` -- the gate knows it and the caller cannot
    name another one, since the key is written **after** the schema
    validated the call. Since **AP76** the approval handlers read it: the
    account that decided travels into the context of the ChoreOps call, so
    ChoreOps' own rights check sees a real person.
    """
    data = _call_data(call)
    coordinator = resolve_coordinator(hass, data)
    viewer = await resolve_caller(hass, call, coordinator.state)
    if service in PARENT_ONLY_SERVICES:
        require_parent_role(service, viewer)
    if service == SERVICE_SUBMIT_ANSWER:
        require_service_challenge_owner(coordinator.state, str(data["challenge_id"]), viewer)
    payload = dict(data)
    now, seed = effective_now_and_seed(data, viewer, coordinator.clock())
    payload["now"] = now
    payload["seed"] = seed
    payload[CALLER_USER_ID_KEY] = caller_user_id(call)
    return await handler(hass, payload)

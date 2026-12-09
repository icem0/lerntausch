"""
The **reward** model and its entity action (**AP60**, **Q19** of §13).

**Q19** of ``docs/WORKINGPLAN.md`` §13 decides what happens when a child solved
a task: a reward is an **entity action**, not a free text and not a hard-coded
switch. One reward belongs to exactly one **privilege** -- the subentry's
``unique_id`` *is* the privilege, so a reward is addressable by the same name a
``rule`` unlocks (**Q12**: nothing is typed twice) -- and it names

* ``entity_id`` -- the entity to act on (picked with an ``EntitySelector``),
* ``action`` -- one of the six actions of the allowlist below,
* ``value`` -- the argument of ``set_value``/``select_option``,
* ``revert_action`` -- the optional counter-action of a denied or expired
  challenge.

The allowlist is the first **Leitplanke** of §13.4: *keine Entitaet ohne
Allowlist*. :func:`reward_service` is the only place that decides which Home
Assistant service an action becomes, and it refuses an action for an entity
whose domain cannot carry it -- a ``set_value`` on a ``switch`` is a
``ValueError``, never a silently wrong call. ``turn_on``/``turn_off`` are
``homeassistant.turn_on``/``turn_off``, which core routes to the entity's own
domain; the others are the domain's own service.

The module is Home-Assistant-free (rule 1 of §5): it names the ``(domain,
service)`` pair and the payload, while
:meth:`custom_components.lerntausch.coordinator.LernTauschCoordinator.async_apply_rewards`
performs the call. The pure helpers of
:mod:`custom_components.lerntausch.logic.reward_transitions` answer *which*
reward an approval, a refusal or an expiry concerns, so the service handlers
stay thin.

The **subentry** half -- the keys, the normalisation and the roundtrip -- is in
:mod:`custom_components.lerntausch.logic.reward_subentry`, so both modules stay
under the repository's 400-line budget.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .rules import PRIVILEGE_KEY
from .validation import validate_text

ACTION_KEY = "action"
ENTITY_ID_KEY = "entity_id"
VALUE_KEY = "value"
REVERT_ACTION_KEY = "revert_action"
#: The sentinel a dropdown uses for "no revert action"; it never enters the data.
NO_REVERT_ACTION = "none"

__all__ = [
    "ACTION_KEY",
    "ENTITY_ID_KEY",
    "NO_REVERT_ACTION",
    "REVERT_ACTION_KEY",
    "REWARD_ACTIONS",
    "REWARD_ENTITY_DOMAINS",
    "Reward",
    "RewardAction",
    "VALUE_KEY",
    "entity_domain",
    "entity_parts",
    "reward_payload",
    "reward_service",
    "validate_reward",
]


class RewardAction(StrEnum):
    """
    The six entity actions a reward may run (**Q19**'s allowlist).

    The values are **dot-free** on purpose: an option's value becomes a part
    of the translation path the frontend resolves (``selector.<key>.options.
    <value>``), and Home Assistant's translation keys may only hold
    ``[a-z0-9-_]+`` -- a dot would make the path nested and the label would
    never be found. The **service** the action becomes keeps its own name
    (``scene.turn_on``), which :func:`reward_service` resolves.
    """

    TURN_ON = "turn_on"
    TURN_OFF = "turn_off"
    SET_VALUE = "set_value"
    SELECT_OPTION = "select_option"
    SCENE_TURN_ON = "scene_turn_on"
    SCRIPT_TURN_ON = "script_turn_on"


#: The allowlist in the order the form offers it.
REWARD_ACTIONS: tuple[RewardAction, ...] = tuple(RewardAction)

#: The entity domains each action may address. ``turn_on``/``turn_off`` use the
#: generic ``homeassistant`` service and therefore accept the on/off domains;
#: ``set_value``/``select_option`` have two domain-specific variants.
_ACTION_DOMAINS: dict[RewardAction, frozenset[str]] = {
    RewardAction.TURN_ON: frozenset({"switch", "light", "input_boolean", "fan"}),
    RewardAction.TURN_OFF: frozenset({"switch", "light", "input_boolean", "fan"}),
    RewardAction.SET_VALUE: frozenset({"input_number", "number"}),
    RewardAction.SELECT_OPTION: frozenset({"input_select", "select"}),
    RewardAction.SCENE_TURN_ON: frozenset({"scene"}),
    RewardAction.SCRIPT_TURN_ON: frozenset({"script"}),
}

#: Every domain the ``EntitySelector`` of the reward form offers.
REWARD_ENTITY_DOMAINS: tuple[str, ...] = tuple(
    sorted({domain for domains in _ACTION_DOMAINS.values() for domain in domains})
)

#: The actions whose service takes a value.
_VALUE_ACTIONS: frozenset[RewardAction] = frozenset(
    {RewardAction.SET_VALUE, RewardAction.SELECT_OPTION}
)


@dataclass(frozen=True)
class Reward:
    """
    One configured reward: a privilege and the entity action that fulfils it.

    ``action`` and ``revert_action`` are :class:`RewardAction` values, so the
    model cannot carry an action outside **Q19**'s allowlist. ``value`` is the
    optional argument of ``set_value``/``select_option``; the model stores it
    for every action, :func:`validate_reward` refuses it elsewhere.
    """

    privilege: str
    entity_id: str
    action: RewardAction
    value: str | None = None
    revert_action: RewardAction | None = None


def _entity_parts(entity_id: object, label: str = ENTITY_ID_KEY) -> tuple[str, str]:
    """Return ``(domain, object_id)`` of an entity id, refusing a malformed one."""
    text = validate_text(entity_id, label).strip()
    if text.count(".") != 1:
        msg = f"{label}: expected an entity id of the form domain.object_id, got {text!r}"
        raise ValueError(msg)
    domain, object_id = text.split(".")
    if not domain or not object_id or any(char.isspace() for char in text):
        msg = f"{label}: expected an entity id of the form domain.object_id, got {text!r}"
        raise ValueError(msg)
    return domain, object_id


def entity_parts(entity_id: object, label: str = ENTITY_ID_KEY) -> tuple[str, str]:
    """
    Return the ``(domain, object_id)`` of an entity id, refusing a malformed one.

    The public face of :func:`_entity_parts`: the subentry layer needs the
    normalised id back, not only its domain.
    """
    return _entity_parts(entity_id, label)


def entity_domain(entity_id: object) -> str:
    """Return the domain of an entity id, refusing a malformed one."""
    return _entity_parts(entity_id)[0]


def validate_reward(reward: Reward) -> Reward:
    """
    Check one reward and return it.

    The allowlist is checked twice: the action must be one of the six, **and**
    it must be able to address the entity's domain -- a ``set_value`` on a
    ``switch`` is refused here rather than at the call, where the failure would
    be a broken service call.
    """
    validate_text(reward.privilege, PRIVILEGE_KEY)
    _entity_parts(reward.entity_id)
    if not isinstance(reward.action, RewardAction):
        msg = f"{ACTION_KEY}: expected one of the allowlisted reward actions"
        raise ValueError(msg)
    if reward.revert_action is not None and not isinstance(reward.revert_action, RewardAction):
        msg = f"{REVERT_ACTION_KEY}: expected one of the allowlisted reward actions"
        raise ValueError(msg)
    if reward.value is not None and reward.action not in _VALUE_ACTIONS:
        msg = f"{VALUE_KEY}: the action {reward.action.value!r} takes no value"
        raise ValueError(msg)
    if reward.value is None and reward.action in _VALUE_ACTIONS:
        msg = f"{VALUE_KEY}: the action {reward.action.value!r} needs a value"
        raise ValueError(msg)
    if reward.action is RewardAction.SET_VALUE and reward.value is not None:
        # A number entity takes a number; a non-numeric value would only fail
        # in the service call, where nobody could do anything about it.
        try:
            float(reward.value)
        except ValueError as err:
            msg = f"{VALUE_KEY}: expected a number for set_value, got {reward.value!r}"
            raise ValueError(msg) from err
    if reward.revert_action in _VALUE_ACTIONS:
        # **Q19**'s model carries **one** value -- the reward's. A revert that
        # needs a value of its own ("30 minutes" granted, "0 minutes" revoked)
        # has no place to put it, so it is refused here rather than sending the
        # reward's value a second time.
        msg = (
            f"{REVERT_ACTION_KEY}: the action {reward.revert_action.value!r} needs a "
            "value of its own, which a reward does not carry"
        )
        raise ValueError(msg)
    reward_service(reward.entity_id, reward.action)
    if reward.revert_action is not None:
        reward_service(reward.entity_id, reward.revert_action)
    return reward


def reward_service(entity_id: object, action: object) -> tuple[str, str]:
    """
    Return the ``(domain, service)`` pair one reward action runs.

    ``turn_on``/``turn_off`` are core's generic ``homeassistant`` services, so
    they work for every on/off domain; the others are the owning domain's own
    service. An action the entity's domain cannot carry -- ``set_value`` on a
    ``switch``, ``scene.turn_on`` on a ``light`` -- is a ``ValueError``, because
    calling it anyway would silently do the wrong thing (§13.4's first
    Leitplanke: no entity without an allowlist).
    """
    reward_action = action if isinstance(action, RewardAction) else _action(action)
    domain = entity_domain(entity_id)
    allowed = _ACTION_DOMAINS[reward_action]
    if domain not in allowed:
        msg = (
            f"{ENTITY_ID_KEY}: the action {reward_action.value!r} cannot address "
            f"the domain {domain!r}; expected one of {sorted(allowed)}"
        )
        raise ValueError(msg)
    if reward_action is RewardAction.TURN_ON:
        return "homeassistant", "turn_on"
    if reward_action is RewardAction.TURN_OFF:
        return "homeassistant", "turn_off"
    if reward_action is RewardAction.SET_VALUE:
        return domain, "set_value"
    if reward_action is RewardAction.SELECT_OPTION:
        return domain, "select_option"
    if reward_action is RewardAction.SCENE_TURN_ON:
        return "scene", "turn_on"
    return "script", "turn_on"


def _action(value: object, label: str = ACTION_KEY) -> RewardAction:
    """Return one allowlisted action, refusing anything else."""
    text = validate_text(value, label).strip()
    try:
        return RewardAction(text)
    except ValueError as err:
        allowed = ", ".join(action.value for action in REWARD_ACTIONS)
        msg = f"{label}: unknown reward action {text!r}, expected one of {allowed}"
        raise ValueError(msg) from err


def reward_payload(reward: Reward, action: RewardAction | None = None) -> dict[str, object]:
    """
    Return the service data of one reward action.

    The entity is always the target. The **value** travels under the key the
    service of the action expects -- ``value`` for ``set_value`` and ``option``
    for ``select_option`` (``input_select.select_option`` takes an *option*,
    not a value) -- and only for the two actions that take one at all.
    """
    chosen = reward.action if action is None else action
    payload: dict[str, object] = {"entity_id": reward.entity_id}
    if chosen in _VALUE_ACTIONS and reward.value is not None:
        payload[_payload_key(chosen)] = reward.value
    return payload


def _payload_key(action: RewardAction) -> str:
    """Return the service-data key the action's own service expects."""
    if action is RewardAction.SELECT_OPTION:
        return "option"
    return VALUE_KEY

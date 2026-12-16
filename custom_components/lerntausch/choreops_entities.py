"""
The ChoreOps entities as LernTausch reads them.

ChoreOps is reached **only through its public surface** -- its services, its
entities and their states (**§13.4**'s last Leitplanke): no import out of
``custom_components/choreops``, no reading of its storage at runtime (its
licence is GPL-3.0 and its schema is internal). What this module does is
therefore nothing but read the **entity registry** of the ChoreOps config
entry the user picked and turn it into the **names** the dropdowns of the
``choreops_link`` form offer.

Three names are needed, and ChoreOps' services take them verbatim
(``approve_reward`` takes ``approver_name``, ``user_name`` and ``reward_name``):

* the **users** -- the assignees of the ChoreOps instance,
* the **rewards** -- the rewards it knows,
* the **approvers** -- the accounts that may approve a reward.

How the name of an object is found
---------------------------------

ChoreOps namespaces its entities by its config entry: every ``unique_id``
starts with ``f"{entry_id}_"``, and what follows says what the entity stands
for (see :func:`custom_components.lerntausch.logic.choreops_ids.parse_choreops_entity`).

The names of the **user** and of the **reward** come from the **reward-status
sensor** of the pair -- ChoreOps has no entity of its own for either of them.
That sensor is named after its *reward* and carries both names:

* its **state attributes** hold them: ``reward_name`` is the reward's display
  name and ``user_name`` the assignee's (``const.ATTR_REWARD_NAME`` /
  ``const.ATTR_USER_NAME`` of ChoreOps, and the ``state_attributes`` of its
  ``entity.sensor.assignee_reward_status_sensor`` translation). These are the
  names the services take, so they are the first source.
* its **translated name** is a template: ``"Reward status - {reward_name}"``
  (German: ``"Belohnungsstatus - {reward_name}"``). Home Assistant resolves the
  placeholder, so the friendly name is ``"Reward status - Bildschirmzeit"``
  (with the device name in front of it) -- the **name** is the part behind the
  separator, never the whole text. This is the fallback for a sensor whose
  state carries no attribute.

The name of an **entity of its own** -- the label of the entity -- is the
fallback of the fallback: the registry's ``original_name``, then the state's
``friendly_name``, then the registry's ``name``. A label that still carries an
unresolved placeholder (``{reward_name}``) is no name and is skipped: a
dropdown must not offer a template as a value.

Two more rules keep the lists free of names no service would accept:

* only the **sensors** are read -- ChoreOps' buttons carry *actions* ("Approve
  reward"), and such a text is not a name,
* the **device** of an entity carries the name of its user (ChoreOps groups
  the entities of an assignee in a device named after them), so the name of a
  user is the device name before it is the label of an entity.

An object whose name stays unknown is not offered at all: a name ChoreOps
would not accept is worse than no option.

**This is the one place of AP75 that cannot be checked against the real
ChoreOps here**: the shapes above come from the ChoreOps sources of release
1.6.0 (``docs/choreops_api.md`` §2 and §7.3, and the ``sensor.py`` of the
release), but a Home Assistant with ChoreOps installed is not available in this
workspace. The reading is therefore written to be tolerant -- an entity of an
unknown shape is skipped, never guessed -- and the fallback order is documented
above.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .choreops_names import choreops_user_name
from .logic.choreops_ids import (
    CHOREOPS_APPROVER,
    CHOREOPS_REWARD,
    CHOREOPS_REWARD_STATUS,
    CHOREOPS_USER,
    parse_choreops_entity,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import HomeAssistant
    from homeassistant.helpers.entity_registry import RegistryEntry

_LOGGER = logging.getLogger(__name__)

#: The domain of the ChoreOps integration (the only one LernTausch speaks to).
CHOREOPS_DOMAIN = "choreops"

#: The domain of the ChoreOps entities the names are read from: the
#: **sensors**. ChoreOps' buttons carry *actions* ("Approve reward"), and such
#: a text is no name -- a service would not accept it.
CHOREOPS_NAME_DOMAIN = "sensor"

#: The state attribute of the reward-status sensor that holds the **reward's**
#: display name (ChoreOps' ``const.ATTR_REWARD_NAME``).
ATTR_REWARD_NAME = "reward_name"

#: The state attribute of the reward-status sensor that holds the **user's**
#: display name (ChoreOps' ``const.ATTR_USER_NAME``).
ATTR_USER_NAME = "user_name"

#: The separator in the translated name of the reward-status sensor:
#: ``"Reward status - {reward_name}"`` (English) and
#: ``"Belohnungsstatus - {reward_name}"`` (German). Only a fallback -- the
#: attribute above is the exact source.
REWARD_STATUS_SEPARATOR = " - "

__all__ = [
    "CHOREOPS_DOMAIN",
    "ChoreOpsCatalog",
    "ChoreOpsEntry",
    "attribute_text",
    "choreops_catalog",
    "choreops_entries",
    "choreops_installed",
    "choreops_loaded",
    "choreops_registry_entries",
    "device_name",
    "entity_label",
    "name_part",
    "state_attributes",
]


@dataclass(frozen=True)
class ChoreOpsEntry:
    """One ChoreOps config entry: its id and the title it carries."""

    entry_id: str
    title: str


@dataclass(frozen=True)
class ChoreOpsCatalog:
    """
    The names of one ChoreOps entry: its users, rewards and approvers.

    The three lists are what the dropdowns of the ``choreops_link`` form offer.
    They are empty when ChoreOps exposes nothing LernTausch can name -- then
    the form simply offers nothing, and the user knows that the mapping cannot
    be made (yet).
    """

    users: tuple[str, ...] = ()
    rewards: tuple[str, ...] = ()
    approvers: tuple[str, ...] = ()


def choreops_installed(hass: HomeAssistant) -> bool:
    """
    Say whether ChoreOps is installed in this Home Assistant.

    "Installed" means: there is a config entry of the domain ``choreops``.
    Only then may the ``choreops_link`` menu point be offered at all,
    because without ChoreOps there is nothing to map.
    """
    return bool(hass.config_entries.async_entries(CHOREOPS_DOMAIN))


def choreops_loaded(hass: HomeAssistant, entry_id: str) -> bool:
    """
    Say whether one ChoreOps config entry is set up (``LOADED``) right now.

    An entry that is not loaded has no states, so its names cannot be read:
    this tells "ChoreOps is not ready" apart from "ChoreOps has no such name".
    """
    for entry in hass.config_entries.async_entries(CHOREOPS_DOMAIN):
        if str(entry.entry_id) != str(entry_id):
            continue
        state = getattr(entry, "state", None)
        return str(getattr(state, "value", state) or "") == "loaded"
    return False


def choreops_registry_entries(hass: HomeAssistant, entry_id: str) -> list[RegistryEntry]:
    """
    Return the registered entities of one ChoreOps config entry.

    Core offers this as the **module-level** helper
    ``entity_registry.async_entries_for_config_entry(registry, entry_id)`` --
    the registry object itself has **no** method of that name (calling one was
    the 500 of the ChoreOps flow in v0.8.0). An unreadable registry is an
    empty list: ChoreOps is optional and may never break LernTausch.
    """
    from homeassistant.helpers import entity_registry

    try:
        registry = entity_registry.async_get(hass)
        return list(entity_registry.async_entries_for_config_entry(registry, entry_id))
    except Exception:  # noqa: BLE001 - an optional neighbour never breaks LernTausch
        _LOGGER.debug("ChoreOps: entity registry of %s not readable", entry_id, exc_info=True)
        return []


def choreops_entries(hass: HomeAssistant) -> tuple[ChoreOpsEntry, ...]:
    """Return the ChoreOps config entries of this Home Assistant, in order."""
    entries = hass.config_entries.async_entries(CHOREOPS_DOMAIN)
    return tuple(
        ChoreOpsEntry(entry_id=entry.entry_id, title=entry.title or entry.entry_id)
        for entry in entries
    )


def device_name(hass: HomeAssistant, entry: RegistryEntry) -> str | None:
    """Return the name of the device the entity belongs to, if it has one."""
    device_id = getattr(entry, "device_id", None)
    if not device_id:
        return None
    from homeassistant.helpers import device_registry

    device = device_registry.async_get(hass).async_get(device_id)
    if device is None:
        return None
    name = getattr(device, "name_by_user", None) or getattr(device, "name", None)
    text = str(name).strip() if name else ""
    return text or None


def entity_label(hass: HomeAssistant, entry: RegistryEntry) -> str | None:
    """
    Return the readable name of a ChoreOps entity, ``None`` when it has none.

    A label that still carries an unresolved translation placeholder is no name:
    ChoreOps fills its placeholders when Home Assistant writes the state, so
    the resolved ``friendly_name`` is the one that carries no template any more.

    The label is the name of the **entity** -- for the reward-status sensor
    that is the name of the sensor ("Reward status - Bildschirmzeit"), not the
    name of the reward; :func:`name_part` cuts the name of the reward out of
    it.
    """
    candidates: list[str] = []
    original = getattr(entry, "original_name", None)
    if original:
        candidates.append(str(original))
    entity_id = getattr(entry, "entity_id", "")
    if entity_id:
        state = hass.states.get(entity_id)
        if state is not None:
            friendly = state.attributes.get("friendly_name")
            if friendly:
                candidates.append(str(friendly))
    name = getattr(entry, "name", None)
    if name:
        candidates.append(str(name))
    for text in candidates:
        cleaned = text.strip()
        if cleaned and "{" not in cleaned:
            return cleaned
    return None


def state_attributes(hass: HomeAssistant, entry: RegistryEntry) -> dict[str, object]:
    """Return the attributes of the entity's state, empty when it has no state."""
    entity_id = getattr(entry, "entity_id", "")
    if not entity_id:
        return {}
    state = hass.states.get(entity_id)
    if state is None:
        return {}
    return dict(state.attributes)


def attribute_text(attributes: Mapping[str, object], key: str) -> str | None:
    """Return the text of one state attribute, ``None`` when it carries none."""
    value = attributes.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def name_part(text: str | None) -> str | None:
    """
    Return the name behind the translated name of the reward-status sensor.

    ChoreOps names that sensor ``"Reward status - {reward_name}"`` and Home
    Assistant resolves the placeholder, so its friendly name reads
    ``"Reward status - Bildschirmzeit"`` (with the device name in front of
    it). The **name** is the part behind the separator -- the whole text is the
    name of the *sensor*, and no ChoreOps service accepts it.

    A text that still carries a placeholder is no name at all.
    """
    if not text or "{" in text:
        return None
    _, separator, part = text.partition(REWARD_STATUS_SEPARATOR)
    if not separator:
        return None
    cleaned = part.strip()
    return cleaned or None


def _named_objects(
    hass: HomeAssistant,
    entry_id: str,
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """
    Return the users, rewards and approvers of one ChoreOps entry, by id.

    Only the **sensors** are read: ChoreOps' buttons carry *actions* ("Approve
    reward"), and such a text is no name -- a service would not accept it.

    The name of a **user** is the name of the **device** its entities belong
    to (ChoreOps groups the entities of an assignee in a device named after
    them); the label of the entity itself is the fallback of the fallback.
    An entity of an unknown shape is skipped, never guessed.
    """
    users: dict[str, str] = {}
    rewards: dict[str, str] = {}
    approvers: dict[str, str] = {}
    for entry in choreops_registry_entries(hass, entry_id):
        if getattr(entry, "domain", "") != CHOREOPS_NAME_DOMAIN:
            continue
        unique_id = getattr(entry, "unique_id", "") or ""
        entity = parse_choreops_entity(entry_id, unique_id)
        if entity is None:
            continue
        label = entity_label(hass, entry)
        if entity.kind == CHOREOPS_USER:
            name = choreops_user_name(hass, entry, entry_id, label)
            if name:
                users.setdefault(entity.object_id, name)
        elif entity.kind == CHOREOPS_REWARD and label:
            rewards.setdefault(entity.object_id, label)
        elif entity.kind == CHOREOPS_APPROVER and label:
            approvers.setdefault(entity.object_id, label)
    return users, rewards, approvers


def _named_pairs(
    hass: HomeAssistant,
    entry_id: str,
) -> tuple[dict[str, str], dict[str, str]]:
    """
    Return the users and rewards the reward-status sensors name.

    ChoreOps has no entity of its own for a reward: the **reward-status
    sensor** of the pair carries the name of the reward -- as the state
    attribute ``reward_name``, and, as a fallback, as the part behind the
    separator of its translated name (``"Reward status - {reward_name}"``).
    The name of the user comes from the attribute ``user_name`` and from the
    device of the sensor.

    A name that stays unknown is not offered at all: a name ChoreOps would
    not accept is worse than no option.
    """
    users: dict[str, str] = {}
    rewards: dict[str, str] = {}
    for entry in choreops_registry_entries(hass, entry_id):
        unique_id = getattr(entry, "unique_id", "") or ""
        entity = parse_choreops_entity(entry_id, unique_id)
        if entity is None or entity.kind != CHOREOPS_REWARD_STATUS:
            continue
        attributes = state_attributes(hass, entry)
        user_id = entity.user_id or ""
        reward_id = entity.reward_id or ""
        if user_id:
            name = choreops_user_name(hass, entry, entry_id)
            if name:
                users.setdefault(user_id, name)
        if reward_id:
            name = attribute_text(attributes, ATTR_REWARD_NAME) or name_part(
                entity_label(hass, entry)
            )
            if name:
                rewards.setdefault(reward_id, name)
    return users, rewards


def choreops_catalog(
    hass: HomeAssistant, entry_id: str, extra_approvers: tuple[str, ...] = ()
) -> ChoreOpsCatalog:
    """
    Return the names of the users, rewards and approvers of one ChoreOps entry.

    The walk is over the **entity registry** of that entry
    (``entity_registry.async_entries_for_config_entry(registry, entry_id)``),
    the public way to learn what ChoreOps exposes -- its entities and states.

    The names of the **reward-status sensors** win: they carry the exact
    display names, while an entity label is only the name of that entity.
    ``extra_approvers`` are this Home Assistant's parents
    (``flow_approvers.parent_names``): ChoreOps creates no approver entity, so
    its surface names none of them, and the name is only the label ChoreOps
    writes into its log. A name that stays unknown is not offered.
    """
    users, rewards, approvers = _named_objects(hass, entry_id)
    pair_users, pair_rewards = _named_pairs(hass, entry_id)
    users.update(pair_users)
    rewards.update(pair_rewards)
    return ChoreOpsCatalog(
        users=tuple(dict.fromkeys(users.values())),
        rewards=tuple(dict.fromkeys(rewards.values())),
        approvers=tuple(dict.fromkeys((*approvers.values(), *extra_approvers))),
    )

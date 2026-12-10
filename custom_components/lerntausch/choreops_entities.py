"""
The ChoreOps entities as LernTausch reads them (**AP75**, **Q20** of §13).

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
for (see :func:`custom_components.lerntausch.logic.choreops_link.parse_choreops_entity`).
The **name** of an object is the **label** of its entity, and a label is
resolved in this order:

1. the registry's ``original_name`` -- the name the entity was registered
   with,
2. the state's ``friendly_name`` -- the name Home Assistant resolved (the
   translation placeholders of ChoreOps are filled in there),
3. the registry's ``name`` -- which adds the device the entity belongs to.

A label that still carries an unresolved placeholder (``{reward_name}``) is no
name and is skipped: a dropdown must not offer a template as a value.

Where ChoreOps has no entity of its own for an object -- it groups the
entities of a user in a device named after the user, for instance -- the name
is taken from there: the **device name** for a user, the name of the
reward-status sensor for a reward. An object whose name stays unknown is not
offered at all: a name ChoreOps would not accept is worse than no option
(**Q12**).

**This is the one place of AP75 that cannot be checked against the real
ChoreOps here**: the shapes above come from the ChoreOps sources of release
1.6.0 (``docs/choreops_api.md`` §2 and §7.3), but a Home Assistant with
ChoreOps installed is not available in this workspace. The reading is
therefore written to be tolerant -- an entity of an unknown shape is skipped,
never guessed -- and the fallback order is documented above.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .logic.choreops_link import (
    CHOREOPS_APPROVER,
    CHOREOPS_REWARD,
    CHOREOPS_REWARD_STATUS,
    CHOREOPS_USER,
    parse_choreops_entity,
)

if TYPE_CHECKING:
    from homeassistant import HomeAssistant
    from homeassistant.helpers.entity_registry import RegistryEntry

#: The domain of the ChoreOps integration (the only one LernTausch speaks to).
CHOREOPS_DOMAIN = "choreops"

__all__ = [
    "CHOREOPS_DOMAIN",
    "ChoreOpsCatalog",
    "ChoreOpsEntry",
    "choreops_catalog",
    "choreops_entries",
    "choreops_installed",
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
    Only then may the ``choreops_link`` menu point be offered at all
    (**AP75**), because without ChoreOps there is nothing to map.
    """
    return bool(hass.config_entries.async_entries(CHOREOPS_DOMAIN))


def choreops_entries(hass: HomeAssistant) -> tuple[ChoreOpsEntry, ...]:
    """Return the ChoreOps config entries of this Home Assistant, in order."""
    entries = hass.config_entries.async_entries(CHOREOPS_DOMAIN)
    return tuple(
        ChoreOpsEntry(entry_id=entry.entry_id, title=entry.title or entry.entry_id)
        for entry in entries
    )


def _device_name(hass: HomeAssistant, entry: RegistryEntry) -> str | None:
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


def _label(hass: HomeAssistant, entry: RegistryEntry) -> str | None:
    """
    Return the readable name of a ChoreOps entity, ``None`` when it has none.

    A label that still carries an unresolved translation placeholder is no name:
    ChoreOps fills its placeholders (``assignee_name``, ``reward_name``) when
    Home Assistant writes the state, so the resolved ``friendly_name`` is the
    one that carries the real names.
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


def _named_objects(
    hass: HomeAssistant,
    entry_id: str,
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """
    Return the users, rewards and approvers of one ChoreOps entry, by id.

    Every object is named by the label of the entity that stands for it; an
    entity of an unknown shape is skipped, never guessed.
    """
    from homeassistant.helpers import entity_registry

    registry = entity_registry.async_get(hass)
    users: dict[str, str] = {}
    rewards: dict[str, str] = {}
    approvers: dict[str, str] = {}
    for entry in registry.async_entries_for_config_entry(entry_id):
        unique_id = getattr(entry, "unique_id", "") or ""
        entity = parse_choreops_entity(entry_id, unique_id)
        if entity is None:
            continue
        label = _label(hass, entry)
        if entity.kind == CHOREOPS_USER and label:
            users.setdefault(entity.object_id, label)
        elif entity.kind == CHOREOPS_REWARD and label:
            rewards.setdefault(entity.object_id, label)
        elif entity.kind == CHOREOPS_APPROVER and label:
            approvers.setdefault(entity.object_id, label)
    return users, rewards, approvers


def _named_pairs(
    hass: HomeAssistant,
    entry_id: str,
) -> tuple[dict[str, str | None], dict[str, str | None]]:
    """
    Return the users and rewards the reward-status sensors name.

    A reward-status sensor stands for a **pair** (user, reward). The names of
    the pair come from the entities of the two objects themselves; where
    ChoreOps has none, the device of the sensor carries the name of the user
    and the name of the sensor carries the name of the reward.
    """
    from homeassistant.helpers import entity_registry

    registry = entity_registry.async_get(hass)
    users: dict[str, str | None] = {}
    rewards: dict[str, str | None] = {}
    for entry in registry.async_entries_for_config_entry(entry_id):
        unique_id = getattr(entry, "unique_id", "") or ""
        entity = parse_choreops_entity(entry_id, unique_id)
        if entity is None or entity.kind != CHOREOPS_REWARD_STATUS:
            continue
        user_id = entity.user_id or ""
        reward_id = entity.reward_id or ""
        if user_id:
            users.setdefault(user_id, _device_name(hass, entry))
        if reward_id:
            rewards.setdefault(reward_id, _label(hass, entry))
    return users, rewards


def choreops_catalog(hass: HomeAssistant, entry_id: str) -> ChoreOpsCatalog:
    """
    Return the names of the users, rewards and approvers of one ChoreOps entry.

    The walk is over the **entity registry** of that entry
    (``entity_registry.async_get(hass).async_entries_for_config_entry``), which
    is the public way to learn what ChoreOps exposes -- its services, its
    entities and their states (**§13.4**).

    A name that stays unknown is not offered: a name ChoreOps would not
    accept is worse than no option (**Q12**).
    """
    users, rewards, approvers = _named_objects(hass, entry_id)
    pair_users, pair_rewards = _named_pairs(hass, entry_id)
    for user_id, device in pair_users.items():
        if user_id not in users and device:
            users[user_id] = device
    for reward_id, label in pair_rewards.items():
        if reward_id not in rewards and label:
            rewards[reward_id] = label
    return ChoreOpsCatalog(
        users=tuple(dict.fromkeys(users.values())),
        rewards=tuple(dict.fromkeys(rewards.values())),
        approvers=tuple(dict.fromkeys(approvers.values())),
    )

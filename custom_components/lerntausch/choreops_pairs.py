"""
The **ChoreOps pair sensors** and bonus names, read from the public surface.

**AP76** and **Q20** of ``docs/WORKINGPLAN.md`` §13.

The bridge of AP76 watches one entity per **pair**: the reward-status sensor
of a (user, reward) pair. Its state is the only reliable channel ChoreOps
offers for a reward -- it fires no Home Assistant bus events for them and has
no WebSocket API (``docs/choreops_api.md`` §7.3) -- and the state
``requested`` is what tells LernTausch that the child claimed the reward.

The mapping of AP75 knows the **names** of the pair (the ChoreOps services
take names, not ids), so the sensor of a pair is found by its **names**: the
state attributes ``user_name`` and ``reward_name`` of the sensor, and -- as
the fallback of AP75 -- the device of the sensor (the assignee's name) and
the part behind the separator of its translated name (the reward's name).

The **bonuses** of an instance are read the same way: the dashboard-helper
sensor of an assignee carries them as the attribute ``bonuses``, a list of
entries whose ``name`` is the bonus name -- the name ``choreops.apply_bonus``
takes.

Nothing here imports ChoreOps and nothing reads its storage: only its
**entities and their states** are read (**§13.4**'s last Leitplanke).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .choreops_entities import (
    ATTR_REWARD_NAME,
    ATTR_USER_NAME,
    attribute_text,
    choreops_entries,
    choreops_loaded,
    choreops_registry_entries,
    device_name,
    entity_label,
    name_part,
    state_attributes,
)
from .logic.choreops_ids import CHOREOPS_REWARD_STATUS, parse_choreops_entity

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "choreops_bonus_names",
    "choreops_pair_sensors",
    "choreops_reward_status_entities",
    "choreops_starting",
]

#: The suffix of the unique id of the dashboard-helper sensor -- the one per
#: assignee that carries the lists of the dashboard (the bonuses among them).
DASHBOARD_HELPER_SUFFIX = "_dashboard_helper"

#: The state attribute of the dashboard helper that carries the bonuses.
ATTR_BONUSES = "bonuses"

#: The key of the bonus name inside one entry of that attribute.
ATTR_NAME = "name"


def _pairs_of(hass: HomeAssistant, entry_id: str) -> dict[tuple[str, str], str]:
    """
    Return the reward-status sensors of one ChoreOps entry, by their pair.

    The key is the ``(user name, reward name)`` of the pair -- the names the
    mapping of AP75 stores -- and the value the entity id of the sensor. A
    sensor whose names stay unknown is skipped: a pair nobody can name is a
    pair nobody can watch.
    """
    sensors: dict[tuple[str, str], str] = {}
    for entry in choreops_registry_entries(hass, entry_id):
        unique_id = getattr(entry, "unique_id", "") or ""
        entity = parse_choreops_entity(entry_id, unique_id)
        if entity is None or entity.kind != CHOREOPS_REWARD_STATUS:
            continue
        attributes = state_attributes(hass, entry)
        user = attribute_text(attributes, ATTR_USER_NAME) or device_name(hass, entry)
        reward = attribute_text(attributes, ATTR_REWARD_NAME) or name_part(
            entity_label(hass, entry),
        )
        entity_id = str(getattr(entry, "entity_id", "") or "")
        if not user or not reward or not entity_id:
            continue
        sensors.setdefault((user, reward), entity_id)
    return sensors


def choreops_pair_sensors(hass: HomeAssistant, entry_id: str) -> dict[tuple[str, str], str]:
    """
    Return the reward-status sensors of one ChoreOps entry, by their pair.

    The key is the ``(user name, reward name)`` of the pair and the value the
    entity id of the sensor that watches it. An entry without a pair sensor
    yields nothing: the bridge then reports ``choreops_link_broken`` instead of
    watching nothing quietly.
    """
    return _pairs_of(hass, entry_id)


def choreops_starting(hass: HomeAssistant, entry_id: str) -> bool:
    """Say whether that ChoreOps entry exists but is not loaded (yet)."""
    known = {item.entry_id for item in choreops_entries(hass)}
    return entry_id in known and not choreops_loaded(hass, entry_id)


def choreops_reward_status_entities(hass: HomeAssistant, entry_id: str) -> tuple[str, ...]:
    """
    Return the entity ids of **every** reward-status sensor of one ChoreOps entry.

    Unlike :func:`choreops_pair_sensors` this needs no state: the registry
    knows the sensors even while ChoreOps is still starting, so the bridge can
    watch them before their names are readable.
    """
    return tuple(
        str(entry.entity_id)
        for entry in choreops_registry_entries(hass, entry_id)
        if getattr(entry, "entity_id", "")
        and (entity := parse_choreops_entity(entry_id, getattr(entry, "unique_id", "") or ""))
        is not None
        and entity.kind == CHOREOPS_REWARD_STATUS
    )


def choreops_bonus_names(hass: HomeAssistant, entry_id: str) -> tuple[str, ...]:
    """
    Return the names of the bonuses one ChoreOps instance offers.

    The names come from the **dashboard-helper sensor** of the instance: it
    carries them as the attribute ``bonuses``, and they are the names
    ``choreops.apply_bonus`` takes. An instance that shows no dashboard
    helper offers no bonus -- the list is then empty, and the mapping simply
    has no bonus to award.
    """
    names: list[str] = []
    for entry in choreops_registry_entries(hass, entry_id):
        unique_id = getattr(entry, "unique_id", "") or ""
        if not unique_id.endswith(DASHBOARD_HELPER_SUFFIX):
            continue
        bonuses = state_attributes(hass, entry).get(ATTR_BONUSES)
        if not isinstance(bonuses, list):
            continue
        for bonus in bonuses:
            if not isinstance(bonus, Mapping):
                continue
            name = attribute_text(bonus, ATTR_NAME)
            if name and name not in names:
                names.append(name)
    return tuple(names)

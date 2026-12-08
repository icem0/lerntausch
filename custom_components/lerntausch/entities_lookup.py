"""
Resolution of the dropdown values the action menu offers (AP17/AP24).

The action menu (``services.yaml``) is a **static** file: core reads it once, so a
``select`` selector there cannot know which children an entry has. What it *can*
offer is the entity selector, and LernTausch creates one status sensor per child
(:mod:`custom_components.lerntausch.sensor`) whose registry entry names the child
in its ``unique_id`` (``{entry_id}-{child_id}-status``). The action menu therefore
offers the user a **dropdown of the real children** -- with their names, not their
ids -- and this module maps the chosen entity back to the ``child_id`` the
handlers work with.

The same file resolves the other direction for the WebSocket surface: the parent
card knows a child's entity, the payload filter knows the child's ``child_id``.

Home Assistant has **no** ``user`` selector (verified against core 2026.11.3 and
2026.12.0: ``helpers/selector.py`` registers 46 selector types, none of them
``user``), so an action cannot offer a dropdown of the Home Assistant accounts.
The config flow builds its own dropdown for that -- a ``SelectSelector`` whose
options come from ``hass.auth.async_get_users()`` -- while the action menu takes
the account as free text (``custom_value``) and this module validates it against
the real user list, so a typo is reported instead of silently linking nothing.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant import HomeAssistant
    from homeassistant.helpers.entity_registry import RegistryEntry

__all__ = [
    "child_id_of_entity",
    "entity_of_child",
    "user_id_is_known",
]


def _registry(hass: HomeAssistant) -> object:
    """Return the entity registry of ``hass`` (core's public accessor)."""
    from homeassistant.helpers import entity_registry

    return entity_registry.async_get(hass)


def child_id_of_entity(
    hass: HomeAssistant,
    entity_id: str,
) -> str | None:
    """
    Return the ``child_id`` the given LernTausch entity belongs to.

    The status sensor of a child carries the unique id
    ``{entry_id}-{child_id}-status`` (:mod:`custom_components.lerntausch.sensor`),
    so the child id is what sits between the entry id and the ``-status``
    suffix. An entity of another integration (or one without such a unique id)
    yields ``None`` -- the caller then reports it as an unusable target.
    """
    from homeassistant.helpers import entity_registry

    entry: RegistryEntry | None = entity_registry.async_get(hass).async_get(entity_id)
    if entry is None or not entry.unique_id:
        return None
    prefix = f"{entry.config_entry_id or ''}-"
    suffix = "-status"
    if not entry.unique_id.startswith(prefix) or not entry.unique_id.endswith(suffix):
        return None
    child_id = entry.unique_id[len(prefix) : len(entry.unique_id) - len(suffix)]
    return child_id or None


def entity_of_child(
    hass: HomeAssistant,
    entry_id: str,
    child_id: str,
) -> str | None:
    """
    Return the entity id of the status sensor of ``child_id``, if it is registered.

    The reverse of :func:`child_id_of_entity`: the parent card and the panel
    address a child by its entity, and the unique id the sensor was registered
    with is ``{entry_id}-{child_id}-status``.
    """
    from homeassistant.helpers import entity_registry

    registry = entity_registry.async_get(hass)
    for entry in registry.entities.values():
        if entry.unique_id == f"{entry_id}-{child_id}-status":
            entity_id: str = entry.entity_id
            return entity_id
    return None


async def user_id_is_known(hass: HomeAssistant, user_id: str) -> bool:
    """
    Report whether ``user_id`` names an existing Home Assistant account.

    The action menu has no user dropdown (core registers no ``user`` selector),
    so the account is typed -- and a typo would link the child to nothing. This
    checks the id against the real user list, so the handler can refuse it with
    a message naming the account that does not exist.
    """
    users = await hass.auth.async_get_users()
    return any(user.id == user_id for user in users)

"""
The account link of a child, written atomically.

``lerntausch_link_child`` binds a child to a Home Assistant account -- the link
the rights model of both paths resolves a caller through
(:attr:`custom_components.lerntausch.logic.models.Child.ha_user_id`). Two things
make that write dangerous, and both are handled here:

* **The account may already belong to another child.** The rights model
  resolves a caller to *the first* child whose link matches, so two children
  sharing one account would leave the second one unreachable and the first one
  answering for both. The duplicate is therefore refused **before** anything is
  written.
* **The write and the reload are one step.** ``async_update_subentry`` changes
  the configuration, and the coordinator reloads so the change is live at once.
  If the reload fails, the configuration is rolled back to the state it had --
  an entry whose configuration and whose runtime disagree is worse than a
  refused link -- and the failure is reported as a
  :exc:`homeassistant.exceptions.ServiceValidationError`.

The module is the *pure* half of the action: it takes the entry, the coordinator
and the two ids and does the write. The resolution of the entry and of the
child lives in :mod:`custom_components.lerntausch.services`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .const import DOMAIN
from .content_store import subentries_of
from .entities_lookup import user_id_is_known
from .logic import CHILD_SUBENTRY_TYPE, HA_USER_ID_KEY

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.config_entries import ConfigSubentry

    from .coordinator import LernTauschCoordinator

__all__ = [
    "link_child_account",
]


async def link_child_account(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    child_id: str,
    ha_user_id: str,
) -> None:
    """
    Bind one child to a Home Assistant account, atomically.

    The account must exist (a typo would link the child to nothing) and must
    not already belong to another child (the rights model resolves a caller to
    the first matching child). The link is written into the child's ``child``
    config subentry -- the source of truth -- and the coordinator reloads
    so the change is live immediately. A failing reload rolls the
    configuration back and is reported as a
    :exc:`homeassistant.exceptions.ServiceValidationError`.
    """
    if not await user_id_is_known(hass, ha_user_id):
        msg = (
            f"services: {ha_user_id!r} is not a Home Assistant account; "
            "copy the user id from Settings > People > [name] > ID"
        )
        raise ServiceValidationError(msg)

    target = _child_subentry(entry, child_id)
    if target is None:
        msg = f"services: unknown child_id {child_id!r}"
        raise ServiceValidationError(msg)

    holder = _holder_of_account(hass, entry, ha_user_id, child_id)
    if holder is not None:
        msg = (
            f"services: the account {ha_user_id!r} is already linked to the child "
            f"{holder!r}; a Home Assistant account belongs to exactly one child"
        )
        raise ServiceValidationError(msg)

    old_data = dict(target.data)
    new_data = {**old_data, HA_USER_ID_KEY: ha_user_id}
    if new_data == old_data:
        return
    hass.config_entries.async_update_subentry(entry, target, data=new_data)
    try:
        await coordinator.async_update(entry)
    except Exception as err:
        await _rollback(hass, entry, target, old_data, coordinator)
        msg = (
            f"services: linking {child_id!r} to {ha_user_id!r} failed and was "
            f"rolled back: {err}"
        )
        raise ServiceValidationError(msg) from err


def _child_subentry(entry: ConfigEntry, child_id: str) -> ConfigSubentry | None:
    """Return the ``child`` config subentry of ``child_id``, or ``None``."""
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        if subentry.unique_id == child_id:
            return subentry
    return None


def _holder_of_account(
    hass: HomeAssistant,
    entry: ConfigEntry,
    ha_user_id: str,
    child_id: str,
) -> str | None:
    """
    Return the child that already holds ``ha_user_id``, or ``None``.

    Both sources are asked: the ``child`` config subentries of the entry (the
    source of truth) and the children of every set-up entry's state (the
    runtime view, which may still carry a link of a child whose subentry is
    gone). The child that is being linked is skipped -- linking it to the
    account it already holds is a no-op, not a duplicate.
    """
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        if subentry.unique_id == child_id:
            continue
        if subentry.data.get(HA_USER_ID_KEY) == ha_user_id:
            return str(subentry.unique_id)
    bucket = hass.data.get(DOMAIN)
    if not isinstance(bucket, dict):
        return None
    for coordinator in bucket.values():
        state = getattr(coordinator, "state", None)
        if state is None:
            continue
        for child in state.children:
            if child.child_id == child_id:
                continue
            if child.ha_user_id == ha_user_id:
                return child.child_id
    return None


async def _rollback(
    hass: HomeAssistant,
    entry: ConfigEntry,
    target: ConfigSubentry,
    old_data: dict[str, object],
    coordinator: LernTauschCoordinator,
) -> None:
    """
    Put the subentry back the way it was and reload the entry.

    The reload is best effort: a configuration that failed to load once may
    fail again, and a failing rollback must not mask the reason of the first
    failure.
    """
    hass.config_entries.async_update_subentry(entry, target, data=old_data)
    try:
        await coordinator.async_update(entry)
    except Exception:
        # The rollback must not raise: it would mask the reason of the first failure.
        return

"""
Children and parents on the config panel: add one, change one (v1.4.0).

Until v1.4.0 the panel only listed them and sent the parent to the
integration's settings page. The panel's forms write the same ``child`` and
``parent`` config subentries as the subentry flows and use the same converters
and validators, so both ways accept and refuse the same data.

A rejection is ``"<key>: <detail>"``: the key is one of ``flow_errors.py``, and
the panel shows its own sentence for it. Removing a child or a parent stays on
the settings page.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError

from .config_import import SubentryWriter
from .const import NOTIFY_SERVICE_KEY
from .content_store import subentries_of
from .flow_errors import CHILD_SCOPE, PARENT_SCOPE, FormError, error_key
from .flow_parent_accounts import child_account_ids
from .flow_parents import parent_data_from_form
from .flow_schemas import child_data_from_form, split_notify_target
from .logic import (
    BIRTH_YEAR_KEY,
    CHILD_SUBENTRY_TYPE,
    GRADE_KEY,
    HA_USER_ID_KEY,
    NAME_KEY,
    OWN_VIEW_KEY,
    PARENT_SUBENTRY_TYPE,
    SCHOOL_TYPE_KEY,
    child_from_subentry,
    child_id_for,
    normalise_child_data,
    normalise_parent_data,
    parent_from_subentry,
)
from .notify.flow import notify_service_options
from .notify.targets import (
    notify_service_name,
    notify_target_error,
    notify_target_owner,
    usable_notify_service,
)
from .subentry_reload import reload_entry_soon
from .task_admin import commit_writes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant import ConfigEntry, HomeAssistant

    from .coordinator import LernTauschCoordinator

__all__ = ["CHILD_FIELDS", "PARENT_FIELDS", "people_choices", "save_child", "save_parent"]

#: The fields of the two forms.
CHILD_FIELDS = (HA_USER_ID_KEY, GRADE_KEY, BIRTH_YEAR_KEY, SCHOOL_TYPE_KEY, NOTIFY_SERVICE_KEY)
PARENT_FIELDS = (HA_USER_ID_KEY, NOTIFY_SERVICE_KEY, OWN_VIEW_KEY)


async def _users(hass: HomeAssistant) -> dict[str, Any]:
    """Return the accounts a person logs in with, by id (no system accounts)."""
    return {
        user.id: user
        for user in await hass.auth.async_get_users()
        if not getattr(user, "system_generated", False)
    }


async def people_choices(hass: HomeAssistant, entry: ConfigEntry | None) -> dict[str, object]:
    """Return what the two forms offer, and the notify target every child has now."""
    return {
        "accounts": [
            {
                "id": user.id,
                "name": user.name or user.id,
                "admin": bool(getattr(user, "is_admin", False)),
            }
            for user in (await _users(hass)).values()
            if getattr(user, "is_active", True)
        ],
        "notify_services": [
            {"id": name, "name": label} for name, label in await notify_service_options(hass)
        ],
        "child_notify": {
            str(one.unique_id): usable_notify_service(one.data.get(NOTIFY_SERVICE_KEY)) or ""
            for one in (subentries_of(entry, CHILD_SUBENTRY_TYPE) if entry is not None else ())
        },
    }


def _stored(entry: ConfigEntry, kind: str, unique_id: str) -> dict[str, Any]:
    for one in subentries_of(entry, kind):
        if str(one.unique_id) == unique_id:
            return dict(one.data)
    raise FormError("unknown_person", f"the entry {entry.title!r} has no {kind} {unique_id!r}")


def _accounts(entry: ConfigEntry, kind: str, excluding: str) -> set[str]:
    """Return the accounts the other subentries of ``kind`` are linked to."""
    return {
        str(one.data.get(HA_USER_ID_KEY) or "")
        for one in subentries_of(entry, kind)
        if str(one.unique_id) != excluding
    }


def _check_child_account(entry: ConfigEntry, account: str, user: Any, child_id: str) -> None:
    """Refuse an account that is a parent's or another child's."""
    if user is None:
        raise FormError("invalid_account", f"no account {account!r}")
    if getattr(user, "is_admin", False) or account in _accounts(entry, PARENT_SUBENTRY_TYPE, ""):
        raise FormError("child_is_parent", f"the account {account} is a parent account")
    if account in _accounts(entry, CHILD_SUBENTRY_TYPE, child_id):
        raise FormError("already_enrolled", f"the account {account} has a child already")


async def _child_data(
    hass: HomeAssistant, entry: ConfigEntry, child_id: str, fields: Mapping[str, object]
) -> tuple[str, dict[str, object]]:
    """Return the id and the validated data of the submitted child."""
    current = _stored(entry, CHILD_SUBENTRY_TYPE, child_id) if child_id else {}
    merged = {**current, **child_data_from_form(fields)}
    if merged.get(GRADE_KEY) is None and merged.get(BIRTH_YEAR_KEY) is None:
        raise FormError("class_required", "a class or a birth year is required")
    account = str(merged.get(HA_USER_ID_KEY) or "")
    if not account:
        raise FormError("invalid_account", "an account is required")
    user = (await _users(hass)).get(account)
    if account != current.get(HA_USER_ID_KEY):
        _check_child_account(entry, account, user, child_id)
    name = str((user.name if user else current.get(NAME_KEY)) or account)
    person, target = split_notify_target(merged)
    if (problem := notify_target_error(target)) is not None:
        raise FormError("invalid_notify_target", problem)
    before = split_notify_target(current)[1]
    if (
        notify_service_name(target) != notify_service_name(before)
        and (owner := notify_target_owner(entry, target, excluding=child_id or None)) is not None
    ):
        raise FormError("notify_target_taken", f"{target!r} is already used by {owner!r}")
    data = normalise_child_data({**person, NAME_KEY: name})
    if not child_id:
        child_id = child_id_for(None, name)
        if child_id in {str(one.unique_id) for one in subentries_of(entry, CHILD_SUBENTRY_TYPE)}:
            raise FormError("already_enrolled", f"the child {child_id!r} exists already")
    child_from_subentry(child_id, data)
    return child_id, {**data, NOTIFY_SERVICE_KEY: target}


async def _parent_data(
    hass: HomeAssistant, entry: ConfigEntry, parent_id: str, fields: Mapping[str, object]
) -> tuple[str, str, dict[str, object]]:
    """Return the id, the title and the validated data of the submitted parent."""
    current = _stored(entry, PARENT_SUBENTRY_TYPE, parent_id) if parent_id else {}
    merged = {**current, **parent_data_from_form(fields)}
    account = str(merged.get(HA_USER_ID_KEY) or "")
    if not account:
        raise FormError("invalid_account", "an account is required")
    user = (await _users(hass)).get(account)
    if account != current.get(HA_USER_ID_KEY):
        if user is None:
            raise FormError("invalid_account", f"no account {account!r}")
        taken = _accounts(entry, PARENT_SUBENTRY_TYPE, parent_id)
        # The id is the account of the moment the parent was added.
        taken |= {str(one.unique_id) for one in subentries_of(entry, PARENT_SUBENTRY_TYPE)
                  if str(one.unique_id) != parent_id}
        if account in taken:
            raise FormError("already_configured", f"the account {account} is a parent already")
    if account in child_account_ids(entry):
        raise FormError("parent_is_child", f"the account {account} belongs to a child")
    data = normalise_parent_data(merged)
    parent_id = parent_id or account
    parent_from_subentry(parent_id, data)
    return parent_id, str((user.name if user else "") or account), data


def _refusal(scope: str, err: ValueError) -> ServiceValidationError:
    return ServiceValidationError(f"{error_key(scope, err)}: {err}")


async def _write(  # noqa: PLR0913 -- one argument per part of the subentry
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    kind: str,
    unique_id: str,
    data: dict[str, object],
    title: str,
    *,
    changed: bool,
) -> None:
    writer = SubentryWriter(hass, entry)
    writer.write(kind, unique_id, data, title)
    await commit_writes(writer, entry, coordinator, f"saving the {kind}")
    if changed:
        # An added subentry reloads the entry by itself (``subentry_reload.py``);
        # a changed one needs it for the names of its device and entities.
        reload_entry_soon(hass, entry.entry_id)


async def save_child(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
    child_id: str = "",
) -> dict[str, object]:
    """Add a child (no ``child_id``) or change one; its id, tasks and progress stay."""
    try:
        saved_id, data = await _child_data(hass, entry, child_id, fields)
    except ValueError as err:
        raise _refusal(CHILD_SCOPE, err) from err
    name = str(data[NAME_KEY])
    await _write(
        hass, entry, coordinator, CHILD_SUBENTRY_TYPE, saved_id, data, name, changed=bool(child_id)
    )
    return {"child_id": saved_id, "name": name}


async def save_parent(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    fields: Mapping[str, object],
    parent_id: str = "",
) -> dict[str, object]:
    """Add a parent (no ``parent_id``) or change one."""
    try:
        saved_id, name, data = await _parent_data(hass, entry, parent_id, fields)
    except ValueError as err:
        raise _refusal(PARENT_SCOPE, err) from err
    await _write(
        hass, entry, coordinator, PARENT_SUBENTRY_TYPE, saved_id, data, name,
        changed=bool(parent_id),
    )
    return {"parent_id": saved_id, "name": name}

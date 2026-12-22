"""
Shape, validation and consistency of the ``parent`` config subentries.

A configured ``parent`` subentry names a Home Assistant account that holds the
**parent** (privilege-holder) role: every parent account may approve. There is
no separate approver list any more -- the subentry is the configuration of a
parent, and the coordinator derives the rights registry from its accounts.
Admins stay parents as before, and a child's account is never a parent.

What one parent subentry configures:

* ``ha_user_id`` -- required, trimmed, non-empty: the account.
* ``notify_service`` -- optional name of a service of the notify domain;
  ``None`` means "no own target", which is the safe default. A parent without
  a target gets no notification -- there is no separate switch for that.
* ``own_view`` -- whether the parent gets their own view (default on).

The subentry's ``unique_id`` is the account id, so a parent is addressable
without ever typing an id; two subentries for one account are refused.

The module is Home-Assistant-free (**rule 1** of ``docs/WORKINGPLAN.md`` §5): a
subentry is handled as the ``(unique_id, data)`` pair the flow and the
coordinator read through core's public ``ConfigSubentry`` attributes
(``docs/config_ui.md`` §2), and the consistency questions take the child
accounts as plain arguments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..const import (
    NOTIFY_DOMAIN,
    NOTIFY_SERVICE_KEY,
    NOTIFY_TARGET_NONE,
    SHARED_NOTIFY_SERVICES,
)
from .children import HA_USER_ID_KEY
from .json_helpers import _as_mapping, _require_unique
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

PARENT_SUBENTRY_TYPE = "parent"
OWN_VIEW_KEY = "own_view"
#: The notification switch older parent subentries carry; v1.0.2 removed it and
#: told existing entries it would simply be ignored. Unknown keys are refused,
#: so it stays known here -- read and dropped, never stored or honoured.
_LEGACY_PARENT_KEYS: frozenset[str] = frozenset({"notify_enabled"})

# The keys of one parent subentry -- the target included, see the module
# docstring. ``NOTIFY_SERVICE_KEY`` is the same key the child form uses, so the
# dropdown of AP54 is the dropdown the parent form reuses.
PARENT_DATA_KEYS: tuple[str, ...] = (
    HA_USER_ID_KEY,
    NOTIFY_SERVICE_KEY,
    OWN_VIEW_KEY,
)
PARENT_REQUIRED_KEYS: tuple[str, ...] = (HA_USER_ID_KEY,)

__all__ = [
    "OWN_VIEW_KEY",
    "PARENT_DATA_KEYS",
    "PARENT_REQUIRED_KEYS",
    "PARENT_SUBENTRY_TYPE",
    "Parent",
    "parent_account_ids",
    "normalise_parent_data",
    "parent_conflicts",
    "parent_from_subentry",
    "parent_id_for",
    "parent_notify_targets",
    "parent_to_subentry",
    "parent_receives_notes",
    "parent_shared_target_notes",
    "parents_from_subentries",
    "parents_without_child_accounts",
    "usable_parents_from_subentries",
]


@dataclass(frozen=True)
class Parent:
    """
    One configured parent: its account, its own target and its switches.

    This is **config**, not a model of the stored document -- the ``State``
    knows the children only, so a ``Parent`` is never part of it. The
    coordinator derives the rights registry from the parent accounts.
    """

    parent_id: str
    ha_user_id: str
    notify_service: str | None
    own_view: bool


def _flag(value: object, label: str) -> bool:
    """Return a submitted switch as a ``bool``, refusing anything else."""
    if isinstance(value, bool):
        return value
    msg = f"{label}: expected a switch (on or off), got {type(value).__name__}"
    raise ValueError(msg)


def parent_id_for(ha_user_id: object) -> str:
    """
    Return the ``unique_id`` a parent subentry gets: its trimmed account id.

    The account **is** the handle of a parent -- the same rule the child's
    ``unique_id`` follows (**Q3**: the id is the model id) -- so a parent is
    addressed without ever typing an id and one account gets one
    subentry.
    """
    account = validate_text(ha_user_id, HA_USER_ID_KEY).strip()
    if not account:
        msg = f"{HA_USER_ID_KEY}: an account is required -- the parent is named by it"
        raise ValueError(msg)
    return account


def _parent_config(value: object) -> tuple[str, str | None, bool]:
    """
    Return the validated ``(ha_user_id, notify_service, switches)`` of a subentry.

    A missing key is rejected, and so is an unknown one -- a typo in the parent
    form must not invent config the coordinator does not know about. A parent
    without a notify target gets no notification: that is the safe default --
    there is no separate switch for it.

    The **notify target** is the name of a service of the notify domain -- or
    nothing. The dropdown's empty choice carries the sentinel
    (:data:`NOTIFY_TARGET_NONE`), which is *not* a service name: it is read as
    **no target**, so a parent who picked it is not treated as reachable.
    """
    mapping = _as_mapping(value, "parent subentry")
    missing = [key for key in PARENT_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"parent subentry: missing keys {missing}"
        raise ValueError(msg)
    known = set(PARENT_DATA_KEYS) | _LEGACY_PARENT_KEYS
    unknown = sorted(key for key in mapping if key not in known)
    if unknown:
        msg = f"parent subentry: unknown keys {unknown}"
        raise ValueError(msg)
    account = validate_text(mapping[HA_USER_ID_KEY], HA_USER_ID_KEY).strip()
    if not account:
        msg = f"{HA_USER_ID_KEY}: an account is required -- the parent is named by it"
        raise ValueError(msg)
    return (
        account,
        _parent_target(mapping.get(NOTIFY_SERVICE_KEY)),
        _flag(mapping.get(OWN_VIEW_KEY, True), OWN_VIEW_KEY),
    )


def _parent_target(value: object) -> str | None:
    """
    Return the notify target of a parent subentry, or ``None`` for *no target*.

    The empty choice of the dropdown carries the sentinel
    (:data:`NOTIFY_TARGET_NONE`), which names no service: it is read as no
    target at all, so the parent is not counted as reachable. A blank string
    says the same thing -- an entry configured before the dropdown existed may
    carry one.

    The name is **normalised**: the prefix ``notify.`` is optional, so
    ``notify.mobile_app_ada`` and ``mobile_app_ada`` name the same service.
    The normalisation is not cosmetic: the name is compared with
    :data:`SHARED_NOTIFY_SERVICES` further down (:func:`parent_receives_notes`),
    and a name that kept its prefix slipped past that comparison -- while the
    delivery called the **normalised** name. The store of
    ``persistent_notification`` is read by **every** account of the Home
    Assistant, so a note there reached the neighbours and every other account
    that has nothing to do with LernTausch.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        msg = f"{NOTIFY_SERVICE_KEY}: expected a string, got {type(value).__name__}"
        raise ValueError(msg)
    text = value.strip()
    if not text or text == NOTIFY_TARGET_NONE:
        return None
    prefix = f"{NOTIFY_DOMAIN}."
    if text.startswith(prefix):
        text = text[len(prefix) :].strip()
    return text or None


def normalise_parent_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one parent subentry.

    Every key is present, so what the form leaves out carries its default: the
    switch on, the target ``None`` -- "no own target", which means no
    notification is delivered for this parent.
    """
    account, target, own_view = _parent_config(value)
    return {
        HA_USER_ID_KEY: account,
        NOTIFY_SERVICE_KEY: target,
        OWN_VIEW_KEY: own_view,
    }


def parent_from_subentry(
    parent_id: object,
    data: object,
) -> Parent:
    """
    Build one validated ``Parent`` from a subentry's ``(unique_id, data)`` pair.

    The ``unique_id`` is the account id of the moment the subentry was added;
    reconfiguring the account keeps the ``unique_id`` (core's reconfigure
    contract), so only the account id of the *data* has to be a usable one.
    """
    identifier = validate_text(parent_id, "parent subentry unique_id")
    account, target, own_view = _parent_config(data)
    return Parent(
        parent_id=identifier,
        ha_user_id=account,
        notify_service=target,
        own_view=own_view,
    )


def parents_from_subentries(pairs: Iterable[tuple[object, object]]) -> tuple[Parent, ...]:
    """
    Build every configured parent from ``(unique_id, data)`` pairs, in order.

    Duplicate accounts are rejected here rather than in the flow: one account is
    one parent, so a second subentry for it would decide the target twice.
    """
    parents = tuple(parent_from_subentry(parent_id, data) for parent_id, data in pairs)
    _require_unique(
        "parent subentry unique_id",
        tuple(parent.parent_id for parent in parents),
    )
    _require_unique(
        "parent subentry ha_user_id",
        tuple(parent.ha_user_id for parent in parents),
    )
    return parents


def usable_parents_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[Parent, ...]:
    """
    Return every *usable* parent of ``(unique_id, data)`` pairs, in order.

    This is the coordinator's reading, and it is deliberately tolerant: a home
    Assistant loads an entry, so a subentry the entry cannot make sense of -- a
    document that names an unknown key, an empty account, two subentries for one
    account -- must not break the setup: the first subentry of an account wins
    and the rest are dropped. The caller compares this against its
    subentries and reports the difference as a ``repair_issues`` note; the
    strict :func:`parents_from_subentries` is what the flow and the tests use,
    because there a rejection is answerable as a form error.
    """
    kept: list[Parent] = []
    accounts: set[str] = set()
    for parent_id, data in pairs:
        try:
            parent = parent_from_subentry(parent_id, data)
        except ValueError:
            continue
        if parent.ha_user_id in accounts:
            continue
        accounts.add(parent.ha_user_id)
        kept.append(parent)
    return tuple(kept)


def parent_to_subentry(parent: Parent) -> dict[str, object]:
    """
    Return the config data the subentry of ``parent`` should carry.

    The reverse of :func:`parent_from_subentry`, so re-reading what the
    coordinator took over yields the same parent again. The ``unique_id`` stays
    out: it is the subentry's handle, never a data key.
    """
    return {
        HA_USER_ID_KEY: parent.ha_user_id,
        NOTIFY_SERVICE_KEY: parent.notify_service,
        OWN_VIEW_KEY: parent.own_view,
    }


def parent_account_ids(parents: Iterable[Parent]) -> tuple[str, ...]:
    """Return the account ids the parent subentries name, in subentry order."""
    return tuple(parent.ha_user_id for parent in parents)


def parents_without_child_accounts(
    parents: Sequence[Parent],
    child_accounts: Sequence[str],
) -> tuple[Parent, ...]:
    """
    Return the parent subentries the coordinator may take over.

    A child is **never** a parent, so a subentry naming an account that
    belongs to one of the entry's children is dropped -- dropping it also drops
    its target, which is the safe direction: a child's device must not receive
    the notes of a parent. :func:`parent_conflicts` names the drop.
    """
    children = {account for account in child_accounts if account}
    return tuple(parent for parent in parents if parent.ha_user_id not in children)


def _parent_service(parent: Parent) -> str | None:
    """Return the usable service of ``parent``, or ``None`` for no target."""
    target = _parent_target(parent.notify_service)
    if target is None or target in SHARED_NOTIFY_SERVICES:
        return None
    return target


def parent_receives_notes(parent: Parent) -> bool:
    """
    Say whether a note can reach this parent at all.

    One thing is needed: a **target** of its own. A parent without a target is
    not reachable -- the notify services of the house are shared, so the note
    of one parent must never land on the device of another (§13.4's safe
    default). There is no separate switch: no target, no notification.
    """
    return _parent_service(parent) is not None


def parent_shared_target_notes(parents: Sequence[Parent]) -> tuple[str, ...]:
    """
    Return the named notes about parents whose target every account reads.

    A target in :data:`SHARED_NOTIFY_SERVICES` -- the store of
    ``persistent_notification`` is read by **every** account of the Home
    Assistant, the neighbour and the guest included -- is no target at all:
    the parent gets no note (see :func:`parent_receives_notes`), and the entry
    says why. The note names the service, not the account: it is read by the
    parents of the entry.
    """
    return tuple(
        f"notify_target_shared_service: {target}"
        for parent in parents
        if (target := _parent_target(parent.notify_service)) in SHARED_NOTIFY_SERVICES
    )


def parent_notify_targets(parents: Sequence[Parent]) -> dict[str, str]:
    """
    Return the notify target of every parent that configures one.

    The key is the ``unique_id`` of the subentry, so a caller can address the
    target of the parent it belongs to -- the same handle shape
    :func:`custom_components.lerntausch.notify.targets.notify_targets` gives the
    children. A parent without a target is **not** in the mapping: without a
    target no note, which is §13.4's safe default.
    """
    targets: dict[str, str] = {}
    for parent in parents:
        service = _parent_service(parent)
        if service is not None:
            targets[parent.parent_id] = service
    return targets


def parent_conflicts(
    parents: Sequence[Parent],
    child_accounts: Sequence[str],
) -> tuple[str, ...]:
    """
    Return the named notes about one entry's parent subentries.

    The only contradiction is a subentry naming an account that belongs to one
    of the entry's children: a child is never a parent, and
    :func:`parents_without_child_accounts` drops the subentry, so its target is
    ignored. The note is **reported**, never a crash -- an entry has to load.
    """
    issues: list[str] = []
    children = {account for account in child_accounts if account}
    dropped = sorted(parent.ha_user_id for parent in parents if parent.ha_user_id in children)
    if dropped:
        issues.append(f"parent_account_is_child: {dropped}")
    return tuple(issues)

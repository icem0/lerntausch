"""
Shape, validation and consistency of the ``parent`` config subentries (AP55).

**Q14** of ``docs/WORKINGPLAN.md`` §13 decides what a parent is: a Home Assistant
account with ``is_admin`` **or** an account the entry names in
``entry.options["approvers"]`` -- **no new account type**. The approver list
therefore stays the *only* rights source, and the ``parent`` subentry adds what
Q14 calls comfort: the parent's own notify **target** plus two **switches**
(whether the parent gets notes at all, and whether the parent gets their own
view). A subentry grants no right and never reaches the rights registry
(:func:`custom_components.lerntausch.ws_registry.set_approvers`), so it cannot
turn an account into a parent -- the first Leitplanken of §13.4.

Unlike the child subentry, a parent subentry is **not** a ``State`` model: no
parent is stored in the document, the rights come from the account list and the
entry's options. The child's split into "the person's data" and one *runtime*
notify key (**Q13**, AP35/F8) therefore has nothing to protect here -- the whole
subentry is the parent's own config, its target included. What makes a target
*deliverable* stays the flow's decision (``flow_notify.py``); this module checks
its shape only.

What one parent subentry configures:

* ``ha_user_id`` -- required, trimmed, non-empty: the account.
* ``notify_service`` -- optional name of a service of the notify domain;
  ``None`` means "no own target", which is the safe default of §13.4.
* ``notify_enabled`` -- whether the parent gets notes at all (default on).
* ``own_view`` -- whether the parent gets their own view (default on).

The subentry's ``unique_id`` is the account id, so a parent is addressable
without ever typing an id (**Q12**); two subentries for one account are refused.

The module is Home-Assistant-free (**rule 1** of ``docs/WORKINGPLAN.md`` §5): a
subentry is handled as the ``(unique_id, data)`` pair the flow and the
coordinator read through core's public ``ConfigSubentry`` attributes
(``docs/config_ui.md`` §2), and the consistency questions take the child
accounts, the approver ids and the admin accounts as plain arguments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..const import NOTIFY_SERVICE_KEY
from .children import HA_USER_ID_KEY
from .json_helpers import _as_mapping, _require_unique
from .validation import validate_optional_text, validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

PARENT_SUBENTRY_TYPE = "parent"
NOTIFY_ENABLED_KEY = "notify_enabled"
OWN_VIEW_KEY = "own_view"

# The keys of one parent subentry -- the target included, see the module
# docstring. ``NOTIFY_SERVICE_KEY`` is the same key the child form uses, so the
# dropdown of AP54 is the dropdown the parent form reuses.
PARENT_DATA_KEYS: tuple[str, ...] = (
    HA_USER_ID_KEY,
    NOTIFY_SERVICE_KEY,
    NOTIFY_ENABLED_KEY,
    OWN_VIEW_KEY,
)
PARENT_REQUIRED_KEYS: tuple[str, ...] = (HA_USER_ID_KEY,)

__all__ = [
    "NOTIFY_ENABLED_KEY",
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
    "parents_from_subentries",
    "parents_without_child_accounts",
    "usable_parents_from_subentries",
]


@dataclass(frozen=True)
class Parent:
    """
    One configured parent: its account, its own target and its switches.

    This is **config**, not a model of the stored document -- the ``State``
    knows the children only (**Q3**), so a ``Parent`` is never part of it and
    never reaches the rights registry (**Q14**).
    """

    parent_id: str
    ha_user_id: str
    notify_service: str | None
    notify_enabled: bool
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
    addressed without ever typing an id (**Q12**) and one account gets one
    subentry.
    """
    account = validate_text(ha_user_id, HA_USER_ID_KEY).strip()
    if not account:
        msg = f"{HA_USER_ID_KEY}: an account is required -- the parent is named by it"
        raise ValueError(msg)
    return account


def _parent_config(value: object) -> tuple[str, str | None, bool, bool]:
    """
    Return the validated ``(ha_user_id, notify_service, switches)`` of a subentry.

    A missing key is rejected, and so is an unknown one -- a typo in the parent
    form must not invent config the coordinator does not know about. The
    switches default to on: the subentry *is* the opt-in, and a parent without a
    target gets no note, which is the safe direction of §13.4.
    """
    mapping = _as_mapping(value, "parent subentry")
    missing = [key for key in PARENT_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"parent subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in PARENT_DATA_KEYS)
    if unknown:
        msg = f"parent subentry: unknown keys {unknown}"
        raise ValueError(msg)
    account = validate_text(mapping[HA_USER_ID_KEY], HA_USER_ID_KEY).strip()
    if not account:
        msg = f"{HA_USER_ID_KEY}: an account is required -- the parent is named by it"
        raise ValueError(msg)
    target = mapping.get(NOTIFY_SERVICE_KEY)
    return (
        account,
        validate_optional_text(target, NOTIFY_SERVICE_KEY) if target is not None else None,
        _flag(mapping.get(NOTIFY_ENABLED_KEY, True), NOTIFY_ENABLED_KEY),
        _flag(mapping.get(OWN_VIEW_KEY, True), OWN_VIEW_KEY),
    )


def normalise_parent_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one parent subentry.

    Every key is present, so what the form leaves out carries its default: the
    switches on, the target ``None`` -- "no own target", which is the safe
    default of §13.4 (without a target no note is delivered).
    """
    account, target, notify_enabled, own_view = _parent_config(value)
    return {
        HA_USER_ID_KEY: account,
        NOTIFY_SERVICE_KEY: target,
        NOTIFY_ENABLED_KEY: notify_enabled,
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
    account, target, notify_enabled, own_view = _parent_config(data)
    return Parent(
        parent_id=identifier,
        ha_user_id=account,
        notify_service=target,
        notify_enabled=notify_enabled,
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
    account -- must not break the setup: the first subentry of an account wins and
    the rest are dropped. The caller compares this against its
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
        NOTIFY_ENABLED_KEY: parent.notify_enabled,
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

    A child is **never** a parent (**Q6**), so a subentry naming an account that
    belongs to one of the entry's children is dropped -- dropping it also drops
    its target, which is the safe direction: a child's device must not receive
    the notes of a parent. :func:`parent_conflicts` names the drop.
    """
    children = {account for account in child_accounts if account}
    return tuple(parent for parent in parents if parent.ha_user_id not in children)


def parent_notify_targets(parents: Sequence[Parent]) -> dict[str, str]:
    """
    Return the notify target of every parent that configures one.

    The key is the ``unique_id`` of the subentry, so a caller can address the
    target of the parent it belongs to -- the same handle shape
    :func:`custom_components.lerntausch.notify_targets.notify_targets` gives the
    children. A parent without a target, or with the switches off, is **not** in
    the mapping: without a target no note, which is §13.4's safe default.
    """
    return {
        parent.parent_id: parent.notify_service
        for parent in parents
        if parent.notify_service is not None and parent.notify_enabled
    }


def parent_conflicts(
    parents: Sequence[Parent],
    child_accounts: Sequence[str],
    approvers: Sequence[str],
    admins: Sequence[str],
) -> tuple[str, ...]:
    """
    Return the named notes about one entry's parent subentries.

    Two questions matter, and both are **notes**, never a crash: the entry has to
    load, so an inconsistency is reported the way
    :func:`logic/children.reconcile_children` reports the drops of rule 5.

    * ``parent_account_is_child`` -- a subentry names an account that belongs to
      one of the entry's children. A child is never a parent (**Q6**), and
      :func:`parents_without_child_accounts` drops the subentry, so its target
      is ignored.
    * ``parent_without_parent_rights`` -- the account is neither an approver
      (``entry.options["approvers"]``, **Q14**'s rights source) nor an admin.
      The subentry is kept, because the parent *role* is the account's and the
      Options dialog is where the user grants it, and the note names the account
      so the user can fix the rights side instead of wondering why a note never
      arrives.
    """
    issues: list[str] = []
    children = {account for account in child_accounts if account}
    dropped = sorted(parent.ha_user_id for parent in parents if parent.ha_user_id in children)
    if dropped:
        issues.append(f"parent_account_is_child: {dropped}")
    known = {account for account in approvers if account}
    known |= {account for account in admins if account}
    parentless = sorted(
        parent.ha_user_id for parent in parents if parent.ha_user_id not in known
    )
    if parentless:
        issues.append(f"parent_without_parent_rights: {parentless}")
    return tuple(issues)

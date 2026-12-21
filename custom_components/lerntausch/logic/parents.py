"""
Shape, validation and consistency of the ``parent`` config subentries.

A configured ``parent`` subentry names a Home Assistant account that holds the
**parent** (privilege-holder) role: every parent account may approve. There is
no separate approver list any more -- the subentry is the configuration of a
parent, and the coordinator derives the rights registry from its accounts.
Admins stay parents as before, and a child's account is never a parent.

What one parent subentry configures (v1.1.0):

* ``ha_user_id`` -- required, trimmed, non-empty: the account.
* ``own_view`` -- whether the parent gets their own view (default on).

**Notifications are no longer configured per parent.** v1.1.0 separates the
notify target from the parent subentry -- the new ``notify_targets`` table
(:mod:`custom_components.lerntausch.notify.notify_targets`) is its own
configuration, and a parent without a target there gets no notification.
Keeping the key off this subentry means a stored ``notify_service`` value
from an older version is dropped on the next save, and the new module
starts from a clean slate.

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

from .children import HA_USER_ID_KEY
from .json_helpers import _as_mapping, _require_unique
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

PARENT_SUBENTRY_TYPE = "parent"
OWN_VIEW_KEY = "own_view"

# The keys of one parent subentry -- v1.1.0 has **no** notify key any more.
# The notify target moved to the new ``notify_targets`` table, which is its
# own configuration (one entry per child, one per parent, none forced).
PARENT_DATA_KEYS: tuple[str, ...] = (
    HA_USER_ID_KEY,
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
    "parent_to_subentry",
    "parents_from_subentries",
    "parents_without_child_accounts",
    "usable_parents_from_subentries",
]


@dataclass(frozen=True)
class Parent:
    """
    One configured parent: its account and its switches.

    This is **config**, not a model of the stored document -- the ``State``
    knows the children only, so a ``Parent`` is never part of it. The
    coordinator derives the rights registry from the parent accounts.
    """

    parent_id: str
    ha_user_id: str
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


def _parent_config(value: object) -> tuple[str, bool]:
    """
    Return the validated ``(ha_user_id, switches)`` of a parent subentry.

    A missing key is rejected, and so is an unknown one -- a typo in the parent
    form must not invent config the coordinator does not know about. v1.1.0
    drops ``notify_service`` here on purpose: an older subentry that still
    carries the key would be rejected otherwise, and the new module must start
    from a clean slate (:mod:`custom_components.lerntausch.notify`).
    """
    mapping = _as_mapping(value, "parent subentry")
    missing = [key for key in PARENT_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"parent subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in PARENT_DATA_KEYS)
    if unknown:
        # v1.1.0: a ``notify_service`` key from older subentries is the
        # single most common reason this list is non-empty. The note in
        # the error tells the user where to look; the form does the same.
        msg = f"parent subentry: unknown keys {unknown}"
        raise ValueError(msg)
    account = validate_text(mapping[HA_USER_ID_KEY], HA_USER_ID_KEY).strip()
    if not account:
        msg = f"{HA_USER_ID_KEY}: an account is required -- the parent is named by it"
        raise ValueError(msg)
    return (
        account,
        _flag(mapping.get(OWN_VIEW_KEY, True), OWN_VIEW_KEY),
    )


def normalise_parent_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one parent subentry.

    Every key is present, so what the form leaves out carries its default:
    the switch on, no notify key. The notify target moved to the
    ``notify_targets`` table (:mod:`custom_components.lerntausch.notify`).
    """
    account, own_view = _parent_config(value)
    return {
        HA_USER_ID_KEY: account,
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
    account, own_view = _parent_config(data)
    return Parent(
        parent_id=identifier,
        ha_user_id=account,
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
    belongs to one of the entry's children is dropped. :func:`parent_conflicts`
    names the drop.
    """
    children = {account for account in child_accounts if account}
    return tuple(parent for parent in parents if parent.ha_user_id not in children)


def parent_conflicts(
    parents: Sequence[Parent],
    child_accounts: Sequence[str],
) -> tuple[str, ...]:
    """
    Return the named notes about one entry's parent subentries.

    The only contradiction is a subentry naming an account that belongs to one
    of the entry's children: a child is never a parent, and
    :func:`parents_without_child_accounts` drops the subentry. The note is
    **reported**, never a crash -- an entry has to load.
    """
    issues: list[str] = []
    children = {account for account in child_accounts if account}
    dropped = sorted(parent.ha_user_id for parent in parents if parent.ha_user_id in children)
    if dropped:
        issues.append(f"parent_account_is_child: {dropped}")
    return tuple(issues)

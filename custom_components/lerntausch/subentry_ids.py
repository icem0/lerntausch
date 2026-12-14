"""
The ``unique_id`` of the subentries that are **named by another object** (v0.8.1).

Core refuses a second subentry with the same ``unique_id`` **across all types**
of one entry (``config_entries.py``: ``_raise_if_subentry_unique_id_exists``
compares the id alone, not the type). Three subentry types are named by an
object another subentry already carries as its own id:

=========================  =====================  ===========================
type                       named by               collides with
=========================  =====================  ===========================
``reward``                 the privilege          the ``rule`` (its id is
                                                  the privilege by default)
``choreops_reward``        the privilege          the ``rule`` and ``reward``
``choreops_link``          the child id           the ``child``
=========================  =====================  ===========================

Core answered every such add with ``already_configured`` -- the ChoreOps
mapping could never be saved. These types therefore store a **prefixed** id
(``"choreops_link:c1"``), and :func:`subentry_key` reads the object back. An id
stored without the prefix (an entry written before 0.8.1) is read unchanged.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .logic import (
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["PREFIXED_TYPES", "subentry_key", "subentry_keys", "subentry_unique_id"]

#: The subentry types whose ``unique_id`` carries the type as a prefix.
PREFIXED_TYPES: frozenset[str] = frozenset(
    {REWARD_SUBENTRY_TYPE, CHOREOPS_REWARD_SUBENTRY_TYPE, CHOREOPS_SUBENTRY_TYPE},
)

_SEPARATOR = ":"


def subentry_unique_id(subentry_type: str, key: str) -> str:
    """Return the ``unique_id`` a subentry of that type named by ``key`` gets."""
    if subentry_type not in PREFIXED_TYPES:
        return key
    return f"{subentry_type}{_SEPARATOR}{key}"


def subentry_key(subentry_type: str, unique_id: object) -> str:
    """Return the object a subentry is named by: its ``unique_id`` without the prefix."""
    text = str(unique_id or "")
    prefix = f"{subentry_type}{_SEPARATOR}"
    if subentry_type in PREFIXED_TYPES and text.startswith(prefix):
        return text[len(prefix) :]
    return text


def subentry_keys(subentry_type: str, subentries: Iterable[object]) -> set[str]:
    """Return the objects a list of subentries of one type is named by."""
    return {
        subentry_key(subentry_type, getattr(subentry, "unique_id", None))
        for subentry in subentries
    }

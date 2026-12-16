"""
The **ChoreOps link** config subentry: its data and its roundtrip.

**Q20** of ``docs/WORKINGPLAN.md`` §13 makes ChoreOps the counterpart of
LernTausch, and the link between the two is a **mapping**:

* a **LernTausch child** <-> a **ChoreOps user**,
* a **LernTausch privilege** <-> a **ChoreOps reward**,
* a **parent** <-> a **ChoreOps approver** (optional).

The ChoreOps services take **names**, not ids (``approve_reward`` takes
``approver_name``, ``user_name`` and ``reward_name``), so the subentry stores
the *names* and never an id. A name ChoreOps does not know is
refused by the flow with a stable error key instead of being stored silently.

The link is **config**, like a parent: it never reaches the stored
``State`` and it grants no right (**§13.4**'s first Leitplanke). The
``unique_id`` of the subentry **is** the LernTausch child, so one child has at
most one link and a link is addressable without ever typing an id.

What one link subentry configures:

* ``choreops_entry_id`` -- required: the config entry of ChoreOps the mapping
  belongs to. Several ChoreOps instances are possible, and their users and
  rewards are different ones.
* ``privilege`` -- optional since December 2026: the LernTausch privilege the
  ChoreOps reward stands for. It is the LernTausch half of the ``reward_name``
  pair, and the bridge of AP76 needs it to know which task to set.
* ``user_name`` -- required: the ChoreOps user the LernTausch child is.
* ``reward_name`` -- optional since December 2026: the ChoreOps reward the
  LernTausch privilege stands for. A link without the pair only says who the
  child is in ChoreOps and who approves -- the panel's "connect a child" writes
  such a link -- and the bridge simply watches nothing for it.
* ``approver_name`` -- optional: the ChoreOps approver the mapping uses.
  ``None`` means "the default approver of the mapping", which is what AP76
  falls back to. A mapping without one is still a working mapping: the
  report falls back to the name of the deciding account, because the approver
  name is only the label ChoreOps writes into its log.
* ``cost_override`` -- optional number: the points the reward costs, when it
  should differ from the one ChoreOps knows. ``0`` is a real value -- a gifted
  reward -- so "not set" (``None``) and "free" (``0``) are different things.
* ``bonus_name`` -- optional: the ChoreOps bonus a granted task **without** a
  reward relation awards ("Lernen bringt Punkte", **AP76**). Without it the
  bridge awards no bonus at all.
* ``parent_approvers`` -- optional mapping of a LernTausch parent account to the
  ChoreOps approver that may confirm **for that parent**. The
  mapping's own ``approver_name`` is the default that stands for every parent
  without an entry of its own.

This module is Home-Assistant-free (rule 1 of ``docs/WORKINGPLAN.md`` §5): it
knows the shape of the data, and nothing else. The reading of the
``unique_id`` of a ChoreOps entity lives in
:mod:`custom_components.lerntausch.logic.choreops_ids`, and the walk over the
entity registry that turns ChoreOps' entities into the names of the dropdowns
lives in :mod:`custom_components.lerntausch.choreops_entities`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from .json_helpers import _as_mapping, _require_unique
from .rules import PRIVILEGE_KEY
from .validation import validate_optional_text, validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable

#: The subentry type of the mapping.
CHOREOPS_SUBENTRY_TYPE = "choreops_link"

#: The config entry of ChoreOps the mapping belongs to.
CHOREOPS_ENTRY_ID_KEY = "choreops_entry_id"
#: The ChoreOps user the LernTausch child is.
USER_NAME_KEY = "user_name"
#: The ChoreOps reward the LernTausch privilege stands for.
REWARD_NAME_KEY = "reward_name"
#: The ChoreOps approver the mapping uses (optional).
APPROVER_NAME_KEY = "approver_name"
#: The points the reward costs, when it should differ from ChoreOps' own.
COST_OVERRIDE_KEY = "cost_override"
#: The ChoreOps bonus a granted task without a reward relation awards.
BONUS_NAME_KEY = "bonus_name"
#: The ChoreOps approvers of the mapping, per LernTausch parent account
#:: the account of the parent that decides names its own approver.
PARENT_APPROVERS_KEY = "parent_approvers"

#: The keys of one link subentry.
CHOREOPS_DATA_KEYS: tuple[str, ...] = (
    CHOREOPS_ENTRY_ID_KEY,
    PRIVILEGE_KEY,
    USER_NAME_KEY,
    REWARD_NAME_KEY,
    APPROVER_NAME_KEY,
    COST_OVERRIDE_KEY,
    BONUS_NAME_KEY,
    PARENT_APPROVERS_KEY,
)
#: The keys a link subentry cannot do without.
CHOREOPS_REQUIRED_KEYS: tuple[str, ...] = (
    CHOREOPS_ENTRY_ID_KEY,
    USER_NAME_KEY,
)

__all__ = [
    "APPROVER_NAME_KEY",
    "BONUS_NAME_KEY",
    "CHOREOPS_DATA_KEYS",
    "CHOREOPS_ENTRY_ID_KEY",
    "CHOREOPS_REQUIRED_KEYS",
    "CHOREOPS_SUBENTRY_TYPE",
    "COST_OVERRIDE_KEY",
    "ChoreOpsLink",
    "PARENT_APPROVERS_KEY",
    "USER_NAME_KEY",
    "approver_for_decision",
    "choreops_link_from_subentry",
    "choreops_link_to_subentry",
    "choreops_links_from_subentries",
    "normalise_choreops_link_data",
    "usable_choreops_links_from_subentries",
]


@dataclass(frozen=True)
class ChoreOpsLink:
    """
    One configured mapping: a child, a privilege and their ChoreOps names.

    ``privilege`` and ``reward_name`` are ``""`` for a link that only names the
    child's ChoreOps user and approver (no pair for the bridge).

    This is **config**, not a model of the stored document -- the ``State``
    knows the children only, so a ``ChoreOpsLink`` is never part of it
    and it grants no right.

    ``parent_approvers`` holds the approver **per parent account**:
    the account of the parent that decides may have an approver of its own,
    and the mapping's ``approver_name`` is the default for everyone else.
    """

    child_id: str
    choreops_entry_id: str
    privilege: str
    user_name: str
    reward_name: str
    approver_name: str | None
    cost_override: float | None
    bonus_name: str | None = None
    parent_approvers: tuple[tuple[str, str], ...] = ()

    def approver_for(self, account: str | None) -> str | None:
        """
        Return the ChoreOps approver of one parent account, if it has one.

        The mapping's own ``approver_name`` is the default of the mapping and
        stands for every parent without an entry of its own; a name that is
        not configured is no name at all -- it is never guessed.
        """
        if account:
            for known, approver in self.parent_approvers:
                if known == account:
                    return approver
        return self.approver_name


def approver_for_decision(link: ChoreOpsLink, account: str | None) -> str | None:
    """
    Return the ChoreOps approver that may confirm the reward of ``link``.

    The **own** approver of the releasing parent wins -- ChoreOps checks the
    account that confirms (``is_user_authorized_for_action``) -- and the
    **default approver of the mapping** is the fallback. When neither is
    known the answer is ``None``: the caller reports ``choreops_link_broken``
    instead of calling ChoreOps with a name nobody chose.
    """
    return link.approver_for(account)


def _cost(value: object) -> float | None:
    """
    Return the cost override as a number, ``None`` when it is not set.

    ``0`` is a real value -- a gifted reward costs nothing -- so "not set" and
    "free" are two different things and only ``None``/``""`` mean "not set". A
    negative cost is refused: it would *give* points instead of charging them,
    which is not what an override is for.
    """
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        msg = f"{COST_OVERRIDE_KEY}: expected a number, got bool"
        raise ValueError(msg)
    if isinstance(value, int):
        number = float(value)
    elif isinstance(value, float):
        number = value
    else:
        msg = f"{COST_OVERRIDE_KEY}: expected a number, got {type(value).__name__}"
        raise ValueError(msg)
    if number < 0:
        msg = f"{COST_OVERRIDE_KEY}: a cost may not be negative, got {number}"
        raise ValueError(msg)
    return number


def _optional_name(value: object, label: str) -> str | None:
    """
    Return an optional name, ``None`` when it is not set.

    An empty string means "not set" -- the form leaves an untouched dropdown
    empty -- while a name that is set is taken verbatim, because the ChoreOps
    services take the names verbatim.
    """
    if value is None or value == "":
        return None
    name = validate_optional_text(value, label)
    if name is None:
        return None
    return name.strip() or None


def _parent_approvers(value: object) -> tuple[tuple[str, str], ...]:
    """
    Return the per-parent approvers of a mapping, sorted by the account.

    The table is optional and may be empty: a mapping without one uses its
    own ``approver_name`` for every parent. An account without a
    name is skipped -- an empty approver is no approver. Several parents are
    the normal case: every one of them may name the ChoreOps approver that
    stands in its name.
    """
    if not value:
        return ()
    if not isinstance(value, Mapping):
        msg = f"{PARENT_APPROVERS_KEY}: expected a mapping, got {type(value).__name__}"
        raise ValueError(msg)
    pairs: list[tuple[str, str]] = []
    for account, name in value.items():
        key = validate_text(account, PARENT_APPROVERS_KEY).strip()
        approver = _optional_name(name, PARENT_APPROVERS_KEY)
        if not key or approver is None:
            continue
        pairs.append((key, approver))
    return tuple(sorted(pairs))


def _link_config(value: object) -> dict[str, object]:
    """
    Return the validated fields of one link subentry.

    A missing key is rejected and so is an unknown one -- a typo in the link
    form must not invent config the coordinator does not know about.
    """
    mapping = _as_mapping(value, "choreops_link subentry")
    missing = [key for key in CHOREOPS_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"choreops_link subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in CHOREOPS_DATA_KEYS)
    if unknown:
        msg = f"choreops_link subentry: unknown keys {unknown}"
        raise ValueError(msg)
    entry_id = validate_text(mapping[CHOREOPS_ENTRY_ID_KEY], CHOREOPS_ENTRY_ID_KEY).strip()
    privilege = _optional_name(mapping.get(PRIVILEGE_KEY), PRIVILEGE_KEY)
    user_name = validate_text(mapping[USER_NAME_KEY], USER_NAME_KEY).strip()
    reward_name = _optional_name(mapping.get(REWARD_NAME_KEY), REWARD_NAME_KEY)
    if not user_name:
        msg = f"{USER_NAME_KEY}: expected a name"
        raise ValueError(msg)
    if (privilege is None) != (reward_name is None):
        msg = "choreops_link subentry: the privilege and the reward come as a pair"
        raise ValueError(msg)
    return {
        CHOREOPS_ENTRY_ID_KEY: entry_id,
        PRIVILEGE_KEY: privilege,
        USER_NAME_KEY: user_name,
        REWARD_NAME_KEY: reward_name,
        APPROVER_NAME_KEY: _optional_name(mapping.get(APPROVER_NAME_KEY), APPROVER_NAME_KEY),
        COST_OVERRIDE_KEY: _cost(mapping.get(COST_OVERRIDE_KEY)),
        BONUS_NAME_KEY: _optional_name(mapping.get(BONUS_NAME_KEY), BONUS_NAME_KEY),
        # A **mapping**, not a list of pairs: the subentry data goes to storage as
        # it is, and a stored list could never be read back as a mapping.
        PARENT_APPROVERS_KEY: dict(_parent_approvers(mapping.get(PARENT_APPROVERS_KEY))),
    }


def normalise_choreops_link_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one link subentry.

    Every key is present: the approver, the cost and the bonus stay ``None``
    when the form leaves them out. The names are stored as they are --
    ChoreOps takes them verbatim -- so a subentry written today reads back
    unchanged.
    """
    return _link_config(value)


def choreops_link_from_subentry(link_id: object, data: object) -> ChoreOpsLink:
    """
    Build one validated ``ChoreOpsLink`` from a subentry's ``(unique_id, data)``.

    The ``unique_id`` **is** the LernTausch child: one child has at most one
    mapping, and the handle of the subentry is the child it belongs to.
    """
    child_id = validate_text(link_id, "choreops_link subentry unique_id").strip()
    config = _link_config(data)
    approvers: dict[str, str] = cast("dict[str, str]", config[PARENT_APPROVERS_KEY])
    return ChoreOpsLink(
        child_id=child_id,
        choreops_entry_id=str(config[CHOREOPS_ENTRY_ID_KEY]),
        privilege=str(config[PRIVILEGE_KEY] or ""),
        user_name=str(config[USER_NAME_KEY]),
        reward_name=str(config[REWARD_NAME_KEY] or ""),
        approver_name=cast("str | None", config[APPROVER_NAME_KEY]),
        cost_override=cast("float | None", config[COST_OVERRIDE_KEY]),
        bonus_name=cast("str | None", config[BONUS_NAME_KEY]),
        parent_approvers=tuple(sorted(approvers.items())),
    )


def choreops_links_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[ChoreOpsLink, ...]:
    """
    Build every configured link from ``(unique_id, data)`` pairs, in order.

    One child is one mapping, so a second subentry for a child is refused --
    the same rule the rule subentries follow for a duplicate privilege.
    """
    links = tuple(choreops_link_from_subentry(link_id, data) for link_id, data in pairs)
    _require_unique(
        "choreops_link subentry unique_id",
        tuple(link.child_id for link in links),
    )
    return links


def usable_choreops_links_from_subentries(
    pairs: Iterable[tuple[object, object]],
) -> tuple[ChoreOpsLink, ...]:
    """
    Return every *usable* link of ``(unique_id, data)`` pairs, in order.

    This is the coordinator's reading: an entry has to load, so a subentry it
    cannot make sense of is dropped and reported as a repair note, and the first
    subentry of a child wins. The strict :func:`choreops_links_from_subentries`
    is what the flow uses, where a rejection is answerable as a form error.
    """
    kept: list[ChoreOpsLink] = []
    children: set[str] = set()
    for link_id, data in pairs:
        try:
            link = choreops_link_from_subentry(link_id, data)
        except ValueError:
            continue
        if link.child_id in children:
            continue
        children.add(link.child_id)
        kept.append(link)
    return tuple(kept)


def choreops_link_to_subentry(link: ChoreOpsLink) -> dict[str, object]:
    """
    Return the config data the subentry of ``link`` should carry.

    The reverse of :func:`choreops_link_from_subentry`, so re-reading what the
    coordinator took over yields the same mapping again. The ``unique_id``
    stays out: it is the subentry's handle, never a data key.
    """
    return {
        CHOREOPS_ENTRY_ID_KEY: link.choreops_entry_id,
        PRIVILEGE_KEY: link.privilege or None,
        USER_NAME_KEY: link.user_name,
        REWARD_NAME_KEY: link.reward_name or None,
        APPROVER_NAME_KEY: link.approver_name,
        COST_OVERRIDE_KEY: link.cost_override,
        BONUS_NAME_KEY: link.bonus_name,
        PARENT_APPROVERS_KEY: dict(link.parent_approvers),
    }

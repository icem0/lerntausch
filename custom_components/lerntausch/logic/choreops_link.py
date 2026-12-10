"""
The **ChoreOps link** config subentry: its data and its roundtrip (**AP75**).

**Q20** of ``docs/WORKINGPLAN.md`` §13 makes ChoreOps the counterpart of
LernTausch, and the link between the two is a **mapping**:

* a **LernTausch child** <-> a **ChoreOps user**,
* a **LernTausch privilege** <-> a **ChoreOps reward**,
* a **parent** <-> a **ChoreOps approver** (optional).

The ChoreOps services take **names**, not ids (``approve_reward`` takes
``approver_name``, ``user_name`` and ``reward_name``), so the subentry stores
the *names* and never an id (**Q12**). A name ChoreOps does not know is
refused by the flow with a stable error key instead of being stored silently.

The link is **config**, like a parent (**Q3**): it never reaches the stored
``State`` and it grants no right (**§13.4**'s first Leitplanke). The
``unique_id`` of the subentry **is** the LernTausch child, so one child has at
most one link and a link is addressable without ever typing an id.

What one link subentry configures:

* ``choreops_entry_id`` -- required: the config entry of ChoreOps the mapping
  belongs to. Several ChoreOps instances are possible, and their users and
  rewards are different ones.
* ``privilege`` -- required: the LernTausch privilege the ChoreOps reward
  stands for. It is the LernTausch half of the ``reward_name`` pair, and the
  bridge of AP76 needs it to know which task to set.
* ``user_name`` -- required: the ChoreOps user the LernTausch child is.
* ``reward_name`` -- required: the ChoreOps reward the LernTausch privilege
  stands for.
* ``approver_name`` -- optional: the ChoreOps approver the mapping uses.
  ``None`` means "the default approver of the mapping", which is what AP76
  falls back to.
* ``cost_override`` -- optional number: the points the reward costs, when it
  should differ from the one ChoreOps knows. ``0`` is a real value -- a gifted
  reward -- so "not set" (``None``) and "free" (``0``) are different things.

This module is Home-Assistant-free (rule 1 of ``docs/WORKINGPLAN.md`` §5): it
knows the shape of the data and how the ``unique_id`` of a ChoreOps entity
names its object, and nothing else. The walk over the entity registry that
turns ChoreOps' entities into the names of the dropdowns lives in
:mod:`custom_components.lerntausch.choreops_entities`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .json_helpers import _as_mapping, _require_unique
from .rules import PRIVILEGE_KEY
from .validation import validate_optional_text, validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable

#: The subentry type of the mapping (**AP75**).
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

#: The keys of one link subentry.
CHOREOPS_DATA_KEYS: tuple[str, ...] = (
    CHOREOPS_ENTRY_ID_KEY,
    PRIVILEGE_KEY,
    USER_NAME_KEY,
    REWARD_NAME_KEY,
    APPROVER_NAME_KEY,
    COST_OVERRIDE_KEY,
)
#: The keys a link subentry cannot do without.
CHOREOPS_REQUIRED_KEYS: tuple[str, ...] = (
    CHOREOPS_ENTRY_ID_KEY,
    PRIVILEGE_KEY,
    USER_NAME_KEY,
    REWARD_NAME_KEY,
)

#: The kinds of ChoreOps object a registry entry can name.
CHOREOPS_USER = "user"
CHOREOPS_REWARD = "reward"
CHOREOPS_APPROVER = "approver"
CHOREOPS_REWARD_STATUS = "reward_status"

#: The suffix of the unique id of a ChoreOps reward-status sensor -- the one
#: per (user, reward) that the bridge of AP76 watches.
REWARD_STATUS_SUFFIX = "_reward_status"

__all__ = [
    "APPROVER_NAME_KEY",
    "CHOREOPS_APPROVER",
    "CHOREOPS_DATA_KEYS",
    "CHOREOPS_ENTRY_ID_KEY",
    "CHOREOPS_REWARD",
    "CHOREOPS_REWARD_STATUS",
    "CHOREOPS_REQUIRED_KEYS",
    "CHOREOPS_SUBENTRY_TYPE",
    "CHOREOPS_USER",
    "COST_OVERRIDE_KEY",
    "ChoreOpsEntity",
    "ChoreOpsLink",
    "REWARD_STATUS_SUFFIX",
    "USER_NAME_KEY",
    "choreops_link_from_subentry",
    "choreops_link_to_subentry",
    "choreops_links_from_subentries",
    "normalise_choreops_link_data",
    "parse_choreops_entity",
    "usable_choreops_links_from_subentries",
]


@dataclass(frozen=True)
class ChoreOpsLink:
    """
    One configured mapping: a child, a privilege and their ChoreOps names.

    This is **config**, not a model of the stored document -- the ``State``
    knows the children only (**Q3**), so a ``ChoreOpsLink`` is never part of it
    and it grants no right (**§13.4**).
    """

    child_id: str
    choreops_entry_id: str
    privilege: str
    user_name: str
    reward_name: str
    approver_name: str | None
    cost_override: float | None


@dataclass(frozen=True)
class ChoreOpsEntity:
    """
    One ChoreOps entity, read from the entity registry.

    ``kind`` says what the entity stands for, ``object_id`` is the id ChoreOps
    gave that object, and the two ids of a reward-status entity name the pair
    (user, reward) the sensor watches.
    """

    kind: str
    object_id: str
    user_id: str | None = None
    reward_id: str | None = None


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


def _link_config(value: object) -> tuple[str, str, str, str, str | None, float | None]:
    """
    Return the validated ``(entry id, privilege, user, reward, approver, cost)``.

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
    privilege = validate_text(mapping[PRIVILEGE_KEY], PRIVILEGE_KEY).strip()
    user_name = validate_text(mapping[USER_NAME_KEY], USER_NAME_KEY).strip()
    reward_name = validate_text(mapping[REWARD_NAME_KEY], REWARD_NAME_KEY).strip()
    approver = mapping.get(APPROVER_NAME_KEY)
    approver_name = validate_optional_text(approver, APPROVER_NAME_KEY) if approver else None
    if approver_name is not None:
        approver_name = approver_name.strip() or None
    return entry_id, privilege, user_name, reward_name, approver_name, _cost(
        mapping.get(COST_OVERRIDE_KEY),
    )


def normalise_choreops_link_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one link subentry.

    Every key is present: the approver and the cost stay ``None`` when the form
    leaves them out. The names are stored as they are -- ChoreOps takes them
    verbatim -- so a subentry written today reads back unchanged.
    """
    entry_id, privilege, user_name, reward_name, approver_name, cost = _link_config(value)
    return {
        CHOREOPS_ENTRY_ID_KEY: entry_id,
        PRIVILEGE_KEY: privilege,
        USER_NAME_KEY: user_name,
        REWARD_NAME_KEY: reward_name,
        APPROVER_NAME_KEY: approver_name,
        COST_OVERRIDE_KEY: cost,
    }


def choreops_link_from_subentry(link_id: object, data: object) -> ChoreOpsLink:
    """
    Build one validated ``ChoreOpsLink`` from a subentry's ``(unique_id, data)``.

    The ``unique_id`` **is** the LernTausch child: one child has at most one
    mapping, and the handle of the subentry is the child it belongs to.
    """
    child_id = validate_text(link_id, "choreops_link subentry unique_id").strip()
    entry_id, privilege, user_name, reward_name, approver_name, cost = _link_config(data)
    return ChoreOpsLink(
        child_id=child_id,
        choreops_entry_id=entry_id,
        privilege=privilege,
        user_name=user_name,
        reward_name=reward_name,
        approver_name=approver_name,
        cost_override=cost,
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
        PRIVILEGE_KEY: link.privilege,
        USER_NAME_KEY: link.user_name,
        REWARD_NAME_KEY: link.reward_name,
        APPROVER_NAME_KEY: link.approver_name,
        COST_OVERRIDE_KEY: link.cost_override,
    }


def parse_choreops_entity(entry_id: str, unique_id: str) -> ChoreOpsEntity | None:
    """
    Return what the ChoreOps entity with this ``unique_id`` stands for.

    ChoreOps namespaces its entities by its config entry: every ``unique_id``
    starts with ``f"{entry_id}_"``. What follows names the object:

    ==============================  =========================================
    the rest of the unique id       the object
    ==============================  =========================================
    ``{user_id}``                  a user
    ``{reward_id}_reward``         a reward
    ``{approver_id}_approver``     an approver
    ``{user_id}_{reward_id}_reward_status``  the pair (user, reward)
    ==============================  =========================================

    The ids are ChoreOps' own, and they are only used to tell the objects
    apart -- the services take the **names**, which the caller reads from the
    entity's label. An entity of another entry, or one whose shape is unknown,
    yields ``None``: it belongs to no list of the form.
    """
    prefix = f"{entry_id}_"
    if not unique_id.startswith(prefix):
        return None
    rest = unique_id[len(prefix) :]
    parts = rest.split("_")
    if not parts or not parts[0]:
        return None
    object_id = parts[0]
    if rest.endswith(REWARD_STATUS_SUFFIX) and len(parts) >= 4:
        return ChoreOpsEntity(
            kind=CHOREOPS_REWARD_STATUS,
            object_id=object_id,
            user_id=parts[-4],
            reward_id=parts[-3],
        )
    if "reward" in parts:
        return ChoreOpsEntity(kind=CHOREOPS_REWARD, object_id=object_id)
    if "approver" in parts:
        return ChoreOpsEntity(kind=CHOREOPS_APPROVER, object_id=object_id)
    return ChoreOpsEntity(kind=CHOREOPS_USER, object_id=object_id)

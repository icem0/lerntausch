"""
The **ChoreOps entity ids** and what they name (**AP75**, **AP76**).

ChoreOps namespaces its entities by its config entry: every ``unique_id``
starts with ``f"{entry_id}_"``, and what follows names the object the entity
stands for. Reading that shape is the one pure part of the ChoreOps
integration -- it needs neither Home Assistant nor ChoreOps itself, only the
convention of the ``unique_id``.

The reading matters twice:

* **AP75** builds the dropdowns of the ``choreops_link`` form out of the
  entities of the chosen ChoreOps entry, and
* **AP76** watches the **reward-status sensor** of a pair -- the one whose
  state changes to ``requested`` when a child claims a reward. The pair is
  named by two ids, and the bridge needs the sensor's entity id to watch it.

This module is Home-Assistant-free (rule 1 of ``docs/WORKINGPLAN.md`` §5): it
knows the shape of the ids and nothing else. The walk over the entity registry
that turns ChoreOps' entities into names lives in
:mod:`custom_components.lerntausch.choreops_entities`.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "CHOREOPS_APPROVER",
    "CHOREOPS_REWARD",
    "CHOREOPS_REWARD_STATUS",
    "CHOREOPS_USER",
    "ChoreOpsEntity",
    "REWARD_STATUS_SUFFIX",
    "parse_choreops_entity",
]

#: The kinds of ChoreOps object a registry entry can name.
CHOREOPS_USER = "user"
CHOREOPS_REWARD = "reward"
CHOREOPS_APPROVER = "approver"
CHOREOPS_REWARD_STATUS = "reward_status"

#: The suffix of the unique id of a ChoreOps reward-status sensor -- the one
#: per (user, reward) that the bridge of AP76 watches.
REWARD_STATUS_SUFFIX = "_reward_status"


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

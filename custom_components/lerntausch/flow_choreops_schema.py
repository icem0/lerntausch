"""
The **form** of the ChoreOps mapping.

The form is what the browser draws, so its helpers live here and the flow
itself lives in :mod:`custom_components.lerntausch.flow_choreops` -- the same
split the rule form uses (``flow_rule_schema.py``).

What the form offers:

* **the child** -- a dropdown of the entry's children. The child is the handle
  of the mapping (its ``unique_id``), so it is picked, never typed.
* **the privilege** -- a dropdown of the privileges the entry's rules unlock:
  the LernTausch half of the ``reward_name`` pair, and what AP76 needs to know
  which task to set.
* **the ChoreOps entry** -- a dropdown of the ChoreOps config entries, but only
  when this Home Assistant has more than one: with a single instance there is
  nothing to choose, and the flow fills its id in. The names of the users,
  rewards and approvers follow the choice.
* **the user** and **the reward** -- dropdowns of the **entities of the
  chosen ChoreOps entry**, read from the entity registry
  (:mod:`custom_components.lerntausch.choreops_entities`). Never free text.
* **the approver** -- a dropdown of the family's parents (the accounts of
  this Home Assistant that are not children) that also accepts a typed name:
  ChoreOps creates no entity for an approver, so its own surface names none.
  The name is only the label ChoreOps writes into its log and notifications
  (the rights check runs on the deciding parent's Home Assistant account), and
  without one the deciding account's name is used.
* **the cost override** -- an optional number, for a reward that should cost
  something else in ChoreOps (``0`` for a gifted reward).
* the **bonus** -- an optional dropdown of the ChoreOps bonuses ("Lernen
  bringt Punkte", **AP76**): a granted task without a reward relation awards
  it. Without a choice the bridge awards no bonus.

None of the dropdowns carries a ``translation_key``: their values are the
**names ChoreOps owns**, not translation keys. A translation path built from a
name would break on the first name with a dot in it -- and the names are
taken verbatim, because the ChoreOps services take them verbatim.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.helpers import selector

from .choreops_entities import ChoreOpsCatalog
from .content_store import subentries_of
from .flow_selectors import number_selector
from .flow_values import optional_text
from .logic import (
    APPROVER_NAME_KEY,
    BONUS_NAME_KEY,
    CHILD_ID_KEY,
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_ENTRY_ID_KEY,
    COST_OVERRIDE_KEY,
    NAME_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    RULE_SUBENTRY_TYPE,
    USER_NAME_KEY,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from homeassistant.config_entries import ConfigEntry

__all__ = [
    "MAX_COST_OVERRIDE",
    "choreops_link_data_from_form",
    "choreops_link_form_values",
    "choreops_link_schema",
    "child_options",
    "entry_options",
    "privilege_options",
]

#: The upper bound the cost override offers. It is a **form guard**, not a cap
#: on the stored value: the points a reward costs are ChoreOps' business.
MAX_COST_OVERRIDE = 100000


def _dropdown(
    values: Sequence[tuple[str, str]],
    current: str | None = None,
    *,
    custom_value: bool = False,
) -> selector.SelectSelector:
    """
    Return a dropdown of ``values``, keeping ``current`` selectable.

    ``custom_value`` stays off unless a caller asks for it: the names are
    picked from the list, never typed. The approver is the one exception --
    ChoreOps exposes no approver entities, so the list holds the family's
    parent accounts and a typed name has to be possible.
    A stored value that ChoreOps does not offer any more stays selectable, so
    re-saving a form does not silently drop it -- the coordinator reports such
    a mapping as broken.
    """
    options: list[selector.SelectOptionDict] = [
        {"value": value, "label": label} for value, label in values
    ]
    known = {option["value"] for option in options}
    if current and current not in known:
        options.append({"value": current, "label": current})
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            mode=selector.SelectSelectorMode.DROPDOWN,
            custom_value=custom_value,
        )
    )


def child_options(entry: ConfigEntry) -> list[tuple[str, str]]:
    """Return the ``(child id, name)`` pairs of the entry's children."""
    return [
        (
            str(subentry.unique_id),
            str(subentry.data.get(NAME_KEY) or subentry.unique_id),
        )
        for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE)
    ]


def privilege_options(entry: ConfigEntry) -> list[tuple[str, str]]:
    """Return the ``(privilege, privilege)`` pairs the entry's rules unlock."""
    privileges = dict.fromkeys(
        str(subentry.data.get(PRIVILEGE_KEY, ""))
        for subentry in subentries_of(entry, RULE_SUBENTRY_TYPE)
    )
    return [(privilege, privilege) for privilege in privileges if privilege]


def entry_options(entries: Sequence[Any]) -> list[tuple[str, str]]:
    """Return the ``(entry id, title)`` pairs of the ChoreOps entries."""
    return [(str(entry.entry_id), str(entry.title)) for entry in entries]


def choreops_link_schema(
    children: Sequence[tuple[str, str]] = (),
    privileges: Sequence[tuple[str, str]] = (),
    entries: Sequence[tuple[str, str]] = (),
    catalog: ChoreOpsCatalog | None = None,
    current_child: str | None = None,
    current_privilege: str | None = None,
    current_user: str | None = None,
    current_reward: str | None = None,
    current_approver: str | None = None,
    current_bonus: str | None = None,
    bonuses: Sequence[str] = (),
) -> probatio.Schema:
    """
    Return the form of one mapping: child, privilege, entry, names, cost.

    ``catalog`` carries the names of the **chosen** ChoreOps entry -- its
    users, rewards and approvers. The dropdown of the ChoreOps entry itself
    appears only when this Home Assistant has more than one instance: with a
    single one there is nothing to choose, and the flow fills its id in.
    ``bonuses`` are the bonuses the chosen instance offers.
    """
    names = catalog if catalog is not None else ChoreOpsCatalog()
    schema: dict[object, object] = {
        probatio.Required(CHILD_ID_KEY, default=""): _dropdown(children, current_child),
        probatio.Required(PRIVILEGE_KEY, default=""): _dropdown(privileges, current_privilege),
    }
    if len(entries) > 1:
        schema[probatio.Required(CHOREOPS_ENTRY_ID_KEY, default="")] = _dropdown(entries)
    schema[probatio.Required(USER_NAME_KEY, default="")] = _dropdown(
        [(name, name) for name in names.users],
        current_user,
    )
    schema[probatio.Required(REWARD_NAME_KEY, default="")] = _dropdown(
        [(name, name) for name in names.rewards],
        current_reward,
    )
    # The approver is optional and accepts a typed name: ChoreOps builds no
    # approver entity, so the list is empty in the real integration. An
    # untouched field falls back to the deciding parent's account name.
    schema[probatio.Optional(APPROVER_NAME_KEY)] = _dropdown(
        [(name, name) for name in names.approvers],
        current_approver,
        custom_value=True,
    )
    schema[probatio.Optional(COST_OVERRIDE_KEY)] = number_selector(0, MAX_COST_OVERRIDE)
    # The bonus is optional too: without it "Lernen bringt Punkte" stays off.
    schema[probatio.Optional(BONUS_NAME_KEY)] = _dropdown(
        [(name, name) for name in bonuses],
        current_bonus,
    )
    return probatio.Schema(schema)


def choreops_link_data_from_form(
    user_input: Mapping[str, Any],
    choreops_entry_id: str,
) -> dict[str, object]:
    """
    Convert one submitted mapping form (or subentry mapping) to logic data.

    The child is **not** part of the data: it is the ``unique_id`` of the
    subentry, its handle. The ChoreOps entry is taken from the flow -- the id
    the user picked, checked against the entries that exist -- and never from
    the raw input. The approver and the cost become ``None`` when the form
    leaves them out, which is what the logic layer reads as "not set".
    """
    data: dict[str, object] = {CHOREOPS_ENTRY_ID_KEY: choreops_entry_id}
    for key, value in user_input.items():
        if key == CHILD_ID_KEY:
            continue
        if key == CHOREOPS_ENTRY_ID_KEY:
            continue
        if key == APPROVER_NAME_KEY:
            data[key] = optional_text(value)
        elif key == BONUS_NAME_KEY:
            data[key] = optional_text(value)
        elif key == COST_OVERRIDE_KEY:
            data[key] = None if value in ("", None) else value
        else:
            data[key] = value
    return data


def choreops_link_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored mapping subentry."""
    approver = data.get(APPROVER_NAME_KEY)
    cost = data.get(COST_OVERRIDE_KEY)
    bonus = data.get(BONUS_NAME_KEY)
    return {
        CHOREOPS_ENTRY_ID_KEY: str(data.get(CHOREOPS_ENTRY_ID_KEY) or ""),
        PRIVILEGE_KEY: str(data.get(PRIVILEGE_KEY) or ""),
        USER_NAME_KEY: str(data.get(USER_NAME_KEY) or ""),
        REWARD_NAME_KEY: str(data.get(REWARD_NAME_KEY) or ""),
        APPROVER_NAME_KEY: str(approver) if approver else "",
        COST_OVERRIDE_KEY: cost if isinstance(cost, (int, float)) else "",
        BONUS_NAME_KEY: str(bonus) if bonus else "",
    }

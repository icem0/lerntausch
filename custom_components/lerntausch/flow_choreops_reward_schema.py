"""
The **form** of a reward that is defined in ChoreOps (**AP79**, **Q20** of §13).

The form is what the browser draws, so its helpers live here and the flow
itself lives in :mod:`custom_components.lerntausch.flow_choreops_reward` -- the
same split the ChoreOps mapping uses (``flow_choreops_schema.py``).

What the form offers:

* **the privilege** -- a dropdown of the privileges the entry's rules unlock.
  The privilege is the handle of the reward (its ``unique_id``), so it is
  picked, never typed (**Q12**).
* **the ChoreOps entry** -- a dropdown of the ChoreOps config entries, but only
  when this Home Assistant has more than one: with a single instance there is
  nothing to choose, and the flow fills its id in. The reward list follows the
  choice.
* **the reward** -- a dropdown of the rewards the **chosen ChoreOps entry**
  offers, read from the entity registry
  (:mod:`custom_components.lerntausch.choreops_entities`). Never free text
  (**Q12**).
* **the cost override** -- an optional number, for a reward that should cost
  something else in ChoreOps (``0`` for a gifted reward).

None of the dropdowns carries a ``translation_key``: their values are the
**names ChoreOps owns**, not translation keys. A translation path built from a
name would break on the first name with a dot in it -- and the names are taken
verbatim, because the ChoreOps services take them verbatim.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.helpers import selector

from .choreops_entities import ChoreOpsCatalog
from .flow_choreops_schema import MAX_COST_OVERRIDE
from .flow_selectors import number_selector
from .logic import (
    CHOREOPS_ENTRY_ID_KEY,
    COST_OVERRIDE_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = [
    "choreops_reward_data_from_form",
    "choreops_reward_form_values",
    "choreops_reward_schema",
]


def _dropdown(
    values: Sequence[tuple[str, str]],
    current: str | None = None,
) -> selector.SelectSelector:
    """
    Return a dropdown of ``values``, keeping ``current`` selectable.

    ``custom_value`` is **not** set: the names are picked from the list, never
    typed (**Q12**). A stored value that ChoreOps does not offer any more stays
    selectable, so re-saving a form does not silently drop it -- the
    coordinator reports such a reward as a repair note.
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
        )
    )


def choreops_reward_schema(
    privileges: Sequence[tuple[str, str]] = (),
    entries: Sequence[tuple[str, str]] = (),
    catalog: ChoreOpsCatalog | None = None,
    current_privilege: str | None = None,
    current_reward: str | None = None,
) -> probatio.Schema:
    """
    Return the form of one ChoreOps reward: privilege, instance, reward, cost.

    ``catalog`` carries the recipe names of the **chosen** ChoreOps entry. The
    dropdown of the ChoreOps entry itself appears only when this Home Assistant
    has more than one instance: with a single one there is nothing to choose,
    and the flow fills its id in.
    """
    names = catalog if catalog is not None else ChoreOpsCatalog()
    schema: dict[object, object] = {
        probatio.Required(PRIVILEGE_KEY, default=""): _dropdown(
            privileges,
            current_privilege,
        ),
    }
    if len(entries) > 1:
        schema[probatio.Required(CHOREOPS_ENTRY_ID_KEY, default="")] = _dropdown(entries)
    schema[probatio.Required(REWARD_NAME_KEY, default="")] = _dropdown(
        [(name, name) for name in names.rewards],
        current_reward,
    )
    schema[probatio.Optional(COST_OVERRIDE_KEY)] = number_selector(0, MAX_COST_OVERRIDE)
    return probatio.Schema(schema)


def choreops_reward_data_from_form(
    user_input: Mapping[str, Any],
    choreops_entry_id: str,
) -> dict[str, object]:
    """
    Convert one submitted ChoreOps-reward form to logic data.

    The ChoreOps entry is taken from the flow -- the id the user picked, checked
    against the entries that exist -- and never from the raw input. The cost
    becomes ``None`` when the form leaves it out, which is what the logic layer
    reads as "not set".
    """
    data: dict[str, object] = {CHOREOPS_ENTRY_ID_KEY: choreops_entry_id}
    for key, value in user_input.items():
        if key == CHOREOPS_ENTRY_ID_KEY:
            continue
        if key == COST_OVERRIDE_KEY:
            data[key] = None if value in ("", None) else value
        else:
            data[key] = value
    return data


def choreops_reward_form_values(data: Mapping[str, Any]) -> dict[str, object]:
    """Return the form values that suggest one stored ChoreOps-reward subentry."""
    cost = data.get(COST_OVERRIDE_KEY)
    return {
        CHOREOPS_ENTRY_ID_KEY: str(data.get(CHOREOPS_ENTRY_ID_KEY) or ""),
        PRIVILEGE_KEY: str(data.get(PRIVILEGE_KEY) or ""),
        REWARD_NAME_KEY: str(data.get(REWARD_NAME_KEY) or ""),
        COST_OVERRIDE_KEY: cost if isinstance(cost, (int, float)) else "",
    }

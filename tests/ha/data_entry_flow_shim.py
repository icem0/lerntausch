"""
The conditional-visibility markers of ``homeassistant.data_entry_flow`` (AP46).

Core's ``data_entry_flow.py`` (2026.11) defines ``Required`` and ``Optional``
as subclasses of the schema markers that accept a **``visible`` condition**
(``data_entry_flow.py``:64-101): a field whose condition does not match the
other fields of the form is not rendered, is treated as optional, and its value
is omitted from the submitted data. The condition itself is validated against
``homeassistant.helpers.field_visibility.VISIBLE_SCHEMA``.

The shim mirrors that surface, because the LernTausch task form uses it
(AP46). It mirrors core's *behaviour*, not its intent:

* the condition is validated against the same shape core uses -- a boolean, or
  a mapping with ``field`` and ``value`` (and an optional ``operator``), or a
  list of such mappings;
* the validated condition is stored on the marker as ``visible``, which is
  where core's ``add_visible_conditions_to_serialized_schema`` reads it from
  (``homeassistant/helpers/data_entry_flow.py``) and where the frontend's
  ``ha-form/conditions.ts`` gets it from.

Only the markers the integration uses are mirrored -- the same rule the
selector shim follows (``tests/ha/selector_shim.py``).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

import probatio

__all__ = [
    "ConditionOperator",
    "Optional",
    "Required",
    "VISIBLE_SCHEMA",
]


class ConditionOperator(StrEnum):
    """Operator comparing a field with the condition value (core's enum)."""

    EQ = "eq"
    NOT_EQ = "not_eq"
    IN = "in"
    NOT_IN = "not_in"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"


_VALUE_SCHEMA = probatio.Any(str, int, float, bool)

#: The condition schema of core's ``helpers/field_visibility.py``.
CONDITION_SCHEMA = probatio.Any(
    probatio.Schema(
        {
            probatio.Required("field"): str,
            probatio.Optional("operator"): probatio.In(
                [ConditionOperator.EQ, ConditionOperator.NOT_EQ]
            ),
            probatio.Required("value"): _VALUE_SCHEMA,
        }
    ),
    probatio.Schema(
        {
            probatio.Required("field"): str,
            probatio.Required("operator"): probatio.In(
                [ConditionOperator.IN, ConditionOperator.NOT_IN]
            ),
            probatio.Required("value"): [_VALUE_SCHEMA],
        }
    ),
    probatio.Schema(
        {
            probatio.Required("field"): str,
            probatio.Required("operator"): probatio.In(
                [ConditionOperator.EXISTS, ConditionOperator.NOT_EXISTS]
            ),
        }
    ),
)

#: What core validates a ``visible`` condition against.
VISIBLE_SCHEMA = probatio.Any(bool, CONDITION_SCHEMA, [CONDITION_SCHEMA])


class Required(probatio.Required):
    """Core's ``data_entry_flow.Required``: a marker that may carry a condition."""

    def __init__(
        self,
        *args: Any,
        visible: bool | dict[str, Any] | list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Bind the marker and validate its visibility condition."""
        super().__init__(*args, **kwargs)
        self.visible = None if visible is None else VISIBLE_SCHEMA(visible)


class Optional(probatio.Optional):
    """Core's ``data_entry_flow.Optional``: a marker that may carry a condition."""

    def __init__(
        self,
        *args: Any,
        visible: bool | dict[str, Any] | list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Bind the marker and validate its visibility condition."""
        super().__init__(*args, **kwargs)
        self.visible = None if visible is None else VISIBLE_SCHEMA(visible)

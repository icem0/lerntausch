"""
The ChoreOps half may never take the config dialog with it (v0.8.2).

Matthias' report: "Der Konfigurationsfluss konnte nicht geladen werden: 500
Internal Server Error". v0.8.1 fixed the two shim-only bugs behind it. What is
left is the **structure**: the two ChoreOps flows were imported on module level
by ``config_flow.py``, so a ChoreOps module that cannot be loaded -- a renamed
core API, a missing dependency -- kept the **whole** dialog from loading.

These tests pin the rule that follows from ChoreOps being an **optional**
neighbour:

* the import of the ChoreOps flows happens in the menu point, not at module
  level: a failing import costs the two ChoreOps menu points and nothing else;
* the menu point itself never raises -- the dialog loads whatever ChoreOps
  does;
* a mapping that already exists stays editable, even when ChoreOps is gone.
"""

from __future__ import annotations

import sys
from typing import Any
from unittest import mock

from homeassistant import HomeAssistant
from test_choreops_link import choreops_entry, family_entry

from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
)

#: The two ChoreOps flow modules -- imported by the config flow lazily.
CHOREOPS_MODULES = (
    "custom_components.lerntausch.flow_choreops",
    "custom_components.lerntausch.flow_choreops_reward",
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _entry_with_choreops(hass: HomeAssistant) -> Any:
    """Return a loaded entry next to a loaded ChoreOps instance."""
    entry = family_entry(hass)
    choreops_entry(hass, "choreops-1", "ChoreOps")
    entry.runtime_data = LernTauschCoordinator(hass)
    return entry


def test_the_config_flow_loads_without_the_choreops_modules() -> None:
    """
    A ChoreOps module that cannot be imported costs the ChoreOps menu points.

    The import happens in the menu point and not at module level -- so a
    broken ChoreOps part cannot keep the dialog from loading. That was the
    difference between "the dialog does not load" and "the ChoreOps menu
    points are missing".
    """
    hass = HomeAssistant()
    entry = _entry_with_choreops(hass)
    broken = dict.fromkeys(CHOREOPS_MODULES)
    with mock.patch.dict(sys.modules, broken):
        flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(
        CHOREOPS_SUBENTRY_TYPE not in flows,
        "the mapping is not offered when its module cannot be loaded",
    )
    expect(
        CHOREOPS_REWARD_SUBENTRY_TYPE not in flows,
        "the ChoreOps reward is not offered when its module cannot be loaded",
    )
    expect(
        CHILD_SUBENTRY_TYPE in flows,
        "the other subentry types are still offered",
    )


def test_the_config_flow_loads_when_the_choreops_check_fails() -> None:
    """A ChoreOps check that raises costs the menu points -- and nothing else."""
    hass = HomeAssistant()
    entry = _entry_with_choreops(hass)
    with mock.patch(
        "custom_components.lerntausch.choreops_entities.choreops_installed",
        side_effect=RuntimeError("no ChoreOps here"),
    ):
        flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(
        CHOREOPS_SUBENTRY_TYPE not in flows,
        "the mapping is not offered when the check fails",
    )
    expect(
        CHILD_SUBENTRY_TYPE in flows,
        "the other subentry types are still offered",
    )


def test_the_choreops_menu_points_stay_on_the_panel() -> None:
    """Even with ChoreOps the integration page offers no ChoreOps menu point (v0.18.6)."""
    hass = HomeAssistant()
    entry = _entry_with_choreops(hass)
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(CHOREOPS_SUBENTRY_TYPE not in flows, "the mapping is made on the panel")
    expect(CHOREOPS_REWARD_SUBENTRY_TYPE not in flows, "the ChoreOps reward is made on the panel")

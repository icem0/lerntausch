"""
The ChoreOps link is **optional** and its flows never fail with a 500 (v0.8.1).

Matthias' report: "Der Konfigurationsfluss konnte nicht geladen werden: 500
Internal Server Error". Two shim-only behaviours hid two bugs, and these tests
pin both fixes plus the switch that makes the link optional:

* the flow read the entity registry through a ``registry.async_entries_for_config_entry()``
  **method** -- core has only the module-level helper, so the first step raised
  ``AttributeError`` (the 500). The shim no longer offers the method;
* core keeps subentry ``unique_id`` values unique **across all types**, so a
  mapping named by the child id collided with the child itself and could never
  be saved (``already_configured``). The ids are prefixed now;
* an unexpected error inside a ChoreOps step is an abort with a readable reason;
* a missing precondition (no child, no privilege, ChoreOps still starting) is an
  abort that says what to do, never an empty form;
* the options switch ``choreops_enabled`` turns the whole link off.
"""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant import HomeAssistant
from homeassistant.config_entries import ConfigEntryState, ConfigSubentry
from homeassistant.helpers import entity_registry
from test_choreops_link import (
    choreops_entry,
    choreops_pair_sensor,
    family_entry,
    link_flow,
)

from custom_components.lerntausch import flow_choreops
from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.flow_options import LernTauschOptionsFlow
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_ENABLED_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
)
from custom_components.lerntausch.subentry_ids import subentry_key, subentry_unique_id


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _with_pair(hass: HomeAssistant) -> Any:
    """Return a family entry next to a loaded ChoreOps with one named pair."""
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_pair_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Reward status - Bildschirmzeit",
        {"user_name": "Anna", "reward_name": "Bildschirmzeit"},
    )
    return entry, choreops


def test_the_registry_has_no_method_of_the_helper() -> None:
    """Core's registry has no ``async_entries_for_config_entry`` method -- the shim neither."""
    hass = HomeAssistant()
    expect(
        not hasattr(entity_registry.async_get(hass), "async_entries_for_config_entry"),
        "only the module-level helper exists, like in core",
    )


def test_the_first_step_shows_the_form_with_choreops_names() -> None:
    """The regression of the 500: the first step draws the form from the registry."""
    hass = HomeAssistant()
    entry, _ = _with_pair(hass)
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(step["type"] == "form", f"the form is shown, got {step}")


def test_the_mapping_is_saved_next_to_its_child() -> None:
    """Core's ids are unique per entry: the mapping must not collide with the child."""
    hass = HomeAssistant()
    entry, _ = _with_pair(hass)
    result = asyncio.run(
        link_flow(hass, entry).async_step_user(
            {
                "child_id": "c1",
                "privilege": "garden",
                "user_name": "Anna",
                "reward_name": "Bildschirmzeit",
            },
        ),
    )
    expect(result["type"] == "create_entry", f"the mapping is created, got {result}")
    expect(result["unique_id"] != "c1", "the id is not the child's own id")
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data=result["data"],
            subentry_type=CHOREOPS_SUBENTRY_TYPE,
            title=result["title"],
            unique_id=result["unique_id"],
        ),
    )
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        [link.child_id for link in coordinator.choreops_links] == ["c1"],
        "and it is read back as the mapping of the child",
    )


def test_the_ids_are_prefixed_and_old_ids_still_read() -> None:
    """The three named-by-another-object types get a prefix; an old id reads unchanged."""
    for kind in (REWARD_SUBENTRY_TYPE, CHOREOPS_REWARD_SUBENTRY_TYPE, CHOREOPS_SUBENTRY_TYPE):
        stored = subentry_unique_id(kind, "garden")
        expect(stored == f"{kind}:garden", f"{kind} is prefixed")
        expect(subentry_key(kind, stored) == "garden", f"{kind} reads back")
        expect(subentry_key(kind, "garden") == "garden", f"an old {kind} id reads unchanged")
    expect(subentry_unique_id(CHILD_SUBENTRY_TYPE, "c1") == "c1", "a child keeps its id")


def test_an_unexpected_error_is_an_abort_not_a_500(monkeypatch: Any) -> None:
    """Whatever ChoreOps does, the dialog gets a readable abort."""
    hass = HomeAssistant()
    entry, _ = _with_pair(hass)

    def broken(*_args: object) -> object:
        raise RuntimeError("ChoreOps changed its shape")

    monkeypatch.setattr(flow_choreops, "choreops_catalog", broken)
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(step["type"] == "abort", "the step aborts")
    expect(step["reason"] == "choreops_unavailable", "with a reason the user can read")


def test_without_a_child_the_flow_says_so() -> None:
    """No child, no mapping: the abort says what to add first."""
    hass = HomeAssistant()
    entry, _ = _with_pair(hass)
    for subentry in subentries_of(entry, CHILD_SUBENTRY_TYPE):
        hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(step == {**step, "type": "abort", "reason": "no_children"}, f"got {step}")


def test_a_starting_choreops_is_not_ready() -> None:
    """A ChoreOps that is still starting has no names yet -- "try later", not empty dropdowns."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops.state = ConfigEntryState.SETUP_IN_PROGRESS
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(step == {**step, "type": "abort", "reason": "choreops_not_ready"}, f"got {step}")


def test_the_switch_hides_the_menu_points_and_the_mappings() -> None:
    """Switched off, LernTausch offers nothing of ChoreOps and holds no mapping."""
    hass = HomeAssistant()
    entry, _ = _with_pair(hass)
    entry.options = {CHOREOPS_ENABLED_KEY: False}
    entry.runtime_data = LernTauschCoordinator(hass)
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(CHOREOPS_SUBENTRY_TYPE not in flows, "no mapping menu point")
    expect(CHOREOPS_REWARD_SUBENTRY_TYPE not in flows, "no ChoreOps reward menu point")
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(step == {**step, "type": "abort", "reason": "choreops_disabled"}, f"got {step}")


def _options_flow(hass: HomeAssistant, entry: Any) -> LernTauschOptionsFlow:
    """Return an options flow bound the way core binds it."""
    flow = LernTauschOptionsFlow()
    flow.config_entry = entry
    flow.hass = hass
    return flow


def test_the_options_offer_the_switch_only_with_choreops() -> None:
    """Without ChoreOps the options page stays as it was; with it, the switch appears."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    step = asyncio.run(_options_flow(hass, entry).async_step_init(None))
    keys = {getattr(key, "schema", key) for key in step["data_schema"].schema}
    expect(CHOREOPS_ENABLED_KEY not in keys, "no switch without ChoreOps")
    choreops_entry(hass, "choreops-1", "ChoreOps")
    step = asyncio.run(_options_flow(hass, entry).async_step_init(None))
    keys = {getattr(key, "schema", key) for key in step["data_schema"].schema}
    expect(CHOREOPS_ENABLED_KEY in keys, "the switch with ChoreOps")
    stored = asyncio.run(
        _options_flow(hass, entry).async_step_init({CHOREOPS_ENABLED_KEY: False}),
    )
    expect(stored["data"][CHOREOPS_ENABLED_KEY] is False, "the switch is stored")

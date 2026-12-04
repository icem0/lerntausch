"""
Tests for the LernTausch config flow (AP07, real 2026.x glue AP12, AP14).

The flow raises ``ConfigAuthFailed``, which production code imports from
``homeassistant.config_entries``; these tests import it from its canonical home
``homeassistant.exceptions``, so they also prove both paths resolve to one class.

Since AP14 the entry is editable after setup: ``async_step_reconfigure`` reads the
entry through ``_get_reconfigure_entry()`` and writes it back through
``async_update_reload_and_abort``, which the fake ``hass.config_entries`` manager
from ``conftest.py`` applies (data/title) and records as a scheduled reload. The
options flow starts at ``async_step_init``, suggests the entry's current knobs and
returns them as ``async_create_entry(data=...)`` -> ``entry.options``.
"""

from __future__ import annotations

import asyncio

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.exceptions import ConfigAuthFailed

from custom_components.lerntausch.config_flow import (
    LernTauschConfigFlow,
    LernTauschOptionsFlow,
)
from custom_components.lerntausch.logic import options_defaults

DEFAULTS = options_defaults()


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def reconfigure_flow(hass: HomeAssistant, entry: ConfigEntry) -> LernTauschConfigFlow:
    """Create a reconfigure flow the way core's manager hands it the entry."""
    flow = LernTauschConfigFlow(hass)
    flow._reconfigure_entry = entry  # core's reconfigure manager fills this slot
    return flow


def options_flow(entry: ConfigEntry) -> LernTauschOptionsFlow:
    """Create an options flow the way core binds it to the entry."""
    flow = LernTauschOptionsFlow()
    flow.config_entry = entry  # assigned by core's options manager
    return flow


def test_user_step_shows_form() -> None:
    """With no input yet the user step asks for the form."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(flow.async_step_user(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "user", "the step id is user")


def test_user_step_creates_entry() -> None:
    """A display title plus child names produce the entry data."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(
        flow.async_step_user({"title": "Family", "children": ["Ada", " Bo "]})
    )
    expect(step["type"] == "create_entry", "the entry is created")
    expect(step["title"] == "Family", "the entry title is the display title")
    expect(step["data"] == {"title": "Family", "children": ["Ada", "Bo"]}, "entry data built")


def test_blank_title_is_rejected() -> None:
    """A missing or blank display title aborts with ``ConfigAuthFailed``."""
    flow = LernTauschConfigFlow(HomeAssistant())
    with pytest.raises(ConfigAuthFailed, match="display title"):
        asyncio.run(flow.async_step_user({}))
    with pytest.raises(ConfigAuthFailed, match="display title"):
        asyncio.run(flow.async_step_user({"title": "   "}))


def test_non_list_children_is_rejected() -> None:
    """Malformed child names abort with ``ConfigAuthFailed``."""
    flow = LernTauschConfigFlow(HomeAssistant())
    with pytest.raises(ConfigAuthFailed, match="list"):
        asyncio.run(flow.async_step_user({"title": "X", "children": "Ada"}))


def test_reconfigure_shows_form() -> None:
    """The reconfigure step of an existing entry asks for its own form."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada"]})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "reconfigure", "the step id is reconfigure")


def test_reconfigure_updates_and_aborts() -> None:
    """A reconfigure writes the entry and aborts with a reload, never a new entry."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada"]})
    flow = reconfigure_flow(hass, entry)
    edited = {"title": " Classroom ", "children": ["Ada", "Bo"]}
    step = asyncio.run(flow.async_step_reconfigure(edited))
    expect(step["type"] == "abort", "the flow aborts instead of creating an entry")
    expect(entry.data == {"title": "Classroom", "children": ["Ada", "Bo"]}, "entry data rewritten")
    expect(entry.title == "Classroom", "the entry title follows the display title")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")


def test_reconfigure_keeps_children_by_default() -> None:
    """Omitting the children keeps the entry's current list (entry values are defaults)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada", "Bo"]})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure({"title": "New"}))
    expect(step["type"] == "abort", "the entry is updated")
    expect(entry.data["children"] == ["Ada", "Bo"], "the child list was left alone")


def test_reconfigure_rejects_blank_title() -> None:
    """An unusable title aborts the reconfigure with the core config error."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada"]})
    flow = reconfigure_flow(hass, entry)
    with pytest.raises(ConfigAuthFailed, match="display title"):
        asyncio.run(flow.async_step_reconfigure({"title": "  "}))


def test_options_flow_suggests_current_values() -> None:
    """The init step shows every knob, suggested by the entry's current options."""
    entry = ConfigEntry("eid", {"title": "Family"}, options={"max_attempts": 5})
    step = asyncio.run(options_flow(entry).async_step_init(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "init", "the options flow starts at init")
    schema = step["data_schema"]
    expect(schema == DEFAULTS | {"max_attempts": 5}, "defaults plus the entry's own value")


def test_options_flow_without_options_suggests_defaults() -> None:
    """An entry created without options suggests the ``const.py`` defaults."""
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(options_flow(entry).async_step_init(None))
    expect(step["data_schema"] == DEFAULTS, "the defaults are suggested")


def test_options_flow_creates_options() -> None:
    """Submitted knobs return as complete entry data -> ``entry.options``."""
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(
        options_flow(entry).async_step_init({"max_attempts": 4, "history_max_days": 30})
    )
    expect(step["type"] == "create_entry", "the options flow finishes with an entry dict")
    expect(set(step["data"]) == set(DEFAULTS), "every knob is stored")
    expect(step["data"]["max_attempts"] == 4, "the edited budget is stored")
    expect(step["data"]["history_max_days"] == 30, "the edited window is stored")
    expect(
        step["data"]["challenge_expiry_minutes"] == DEFAULTS["challenge_expiry_minutes"],
        "an untouched knob keeps its default",
    )


def test_options_flow_rejects_invalid_knobs() -> None:
    """An out-of-range or unknown knob is surfaced as a form error, not stored."""
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(options_flow(entry).async_step_init({"max_attempts": 0}))
    expect(step["type"] == "form", "the form is shown again")
    expect(bool(step["errors"]), "the rejection is reported")
    expect("attempts" in step["errors"]["options"], "the message names the offending knob")
    bad = asyncio.run(options_flow(entry).async_step_init({"grade_min": 2}))
    expect(bad["type"] == "form", "an unknown key does not create options")
    expect("grade_min" in bad["errors"]["options"], "the unknown key is named")


def test_options_flow_without_update_listener() -> None:
    """``OptionsFlowWithReload`` reloads the entry itself, so no listener is used."""
    expect(LernTauschOptionsFlow.automatic_reload is True, "the options flow reloads")
    entry = ConfigEntry("eid", {"title": "Family"})
    expect(entry.update_listeners == [], "the entry carries no update listener")

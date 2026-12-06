"""
Tests for the LernTausch config flow (AP07, real 2026.x glue AP12, AP14).

The flow raises ``ConfigEntryAuthFailed``, which production code imports from
``homeassistant.config_entries``; these tests import it from its canonical home
``homeassistant.exceptions``, so they also prove both paths resolve to one class.

Since AP14 the entry is editable after setup: ``async_step_reconfigure`` reads the
entry through ``_get_reconfigure_entry()`` and writes it back through
``async_update_reload_and_abort``, which the fake ``hass.config_entries`` manager
from ``conftest.py`` applies (data/title) and records as a scheduled reload. The
options flow starts at ``async_step_init``, suggests the entry's current knobs and
returns them as ``async_create_entry(data=...)`` -> ``entry.options``.

Since AP15 the child half of the entry is editable per child, as a config
**subentry**: the ``child`` subentry flow's ``async_step_user`` returns a ``unique_id``
(the child id) that the test hands to ``hass.config_entries.async_add_subentry``
next to a :class:`ConfigSubentry`, which is what core's subentry flow manager does
in its ``async_finish_flow``. Editing goes through
``async_update_reload_and_abort(entry, subentry, ...)`` and removal is core's own
``async_remove_subentry``, keyed by the ``subentry_id`` -- there is no remove step
to implement, and an id the entry does not hold is core's ``UnknownSubEntry``.
"""

from __future__ import annotations

import asyncio

import probatio
import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import (
    ConfigSubentry,
    ConfigSubentryFlow,
    UnknownSubEntry,
)
from homeassistant.exceptions import ConfigEntryAuthFailed

from custom_components.lerntausch.config_flow import (
    LernTauschChildSubentryFlow,
    LernTauschConfigFlow,
    LernTauschOptionsFlow,
)
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    options_defaults,
)

DEFAULTS = options_defaults()


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def form_defaults(schema: object) -> dict[str, object]:
    """Return the values the browser would display for a probatio form schema."""
    if not isinstance(schema, probatio.Schema):
        msg = f"expected a probatio schema, got {type(schema).__name__}"
        raise AssertionError(msg)
    values: dict[str, object] = {}
    for key in schema.schema:
        if not isinstance(key, probatio.Marker):
            values[key] = None
            continue
        description = key.description
        if isinstance(description, dict) and "suggested_value" in description:
            values[key.schema] = description["suggested_value"]
            continue
        default = key.default
        if default is probatio.UNDEFINED:
            values[key.schema] = None
        else:
            values[key.schema] = default() if callable(default) else default
    return values


def suggested_defaults(values: dict[str, object]) -> dict[str, object]:
    """Return the form-default mapping the options dialog should show."""
    return {
        **values,
        "color_palette": ", ".join(str(colour) for colour in values["color_palette"]),
    }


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
    expect(isinstance(step["data_schema"], probatio.Schema), "the form has a real schema")
    expect("title" in form_defaults(step["data_schema"]), "the title field is offered")


def test_user_step_accepts_comma_separated_children() -> None:
    """The browser submits one text field, so commas split the child names."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(
        flow.async_step_user({"title": "Family", "children": "Ada, Bo"})
    )
    expect(step["data"] == {"title": "Family", "children": ["Ada", "Bo"]}, "names split")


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
    """A missing or blank display title aborts with ``ConfigEntryAuthFailed``."""
    flow = LernTauschConfigFlow(HomeAssistant())
    with pytest.raises(ConfigEntryAuthFailed, match="display title"):
        asyncio.run(flow.async_step_user({}))
    with pytest.raises(ConfigEntryAuthFailed, match="display title"):
        asyncio.run(flow.async_step_user({"title": "   "}))


def test_non_list_children_is_rejected() -> None:
    """Malformed child names abort with ``ConfigEntryAuthFailed``."""
    flow = LernTauschConfigFlow(HomeAssistant())
    with pytest.raises(ConfigEntryAuthFailed, match="list"):
        asyncio.run(flow.async_step_user({"title": "X", "children": 42}))


def test_reconfigure_shows_form() -> None:
    """The reconfigure step of an existing entry asks for its own form."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada"]})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "reconfigure", "the step id is reconfigure")


def test_reconfigure_suggests_the_entry_values() -> None:
    """The form is prefilled from ``entry.data`` (a read-only mapping in core)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family", "children": ["Ada", "Bo"]})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure(None))
    expect(
        form_defaults(step["data_schema"]) == {"title": "Family", "children": "Ada, Bo"},
        "the current title and children are suggested",
    )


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
    with pytest.raises(ConfigEntryAuthFailed, match="display title"):
        asyncio.run(flow.async_step_reconfigure({"title": "  "}))


def test_options_flow_suggests_current_values() -> None:
    """The init step shows every knob, suggested by the entry's current options."""
    entry = ConfigEntry("eid", {"title": "Family"}, options={"max_attempts": 5})
    step = asyncio.run(options_flow(entry).async_step_init(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "init", "the options flow starts at init")
    schema = step["data_schema"]
    expect(isinstance(schema, probatio.Schema), "the options form is a real probatio schema")
    expect(
        form_defaults(schema) == suggested_defaults(DEFAULTS | {"max_attempts": 5}),
        "defaults plus the entry's own value",
    )


def test_options_flow_without_options_suggests_defaults() -> None:
    """An entry created without options suggests the ``const.py`` defaults."""
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(options_flow(entry).async_step_init(None))
    expect(
        form_defaults(step["data_schema"]) == suggested_defaults(DEFAULTS),
        "the defaults are suggested",
    )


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
    expect("attempts" in step["errors"]["base"], "the message names the offending knob")
    bad = asyncio.run(options_flow(entry).async_step_init({"grade_min": 2}))
    expect(bad["type"] == "form", "an unknown key does not create options")
    expect("grade_min" in bad["errors"]["base"], "the unknown key is named")


def test_options_flow_without_update_listener() -> None:
    """``OptionsFlowWithReload`` reloads the entry itself, so no listener is used."""
    expect(LernTauschOptionsFlow.automatic_reload is True, "the options flow reloads")
    entry = ConfigEntry("eid", {"title": "Family"})
    expect(entry.update_listeners == [], "the entry carries no update listener")


# --- AP15: the child config subentries ---------------------------------------


def enrolled_entry(
    subentry_data: dict[str, object],
) -> tuple[HomeAssistant, ConfigEntry, ConfigSubentry]:
    """Return an entry that already carries one child subentry, added the core way."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = subentry_flow(hass, entry)
    step = asyncio.run(flow.async_step_user(subentry_data))
    subentry = ConfigSubentry(
        data=step["data"],
        subentry_type=flow.handler[1],
        title=step["title"],
        unique_id=step["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return hass, entry, subentry


def subentry_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Create a child subentry flow the way core's subentry manager binds it."""
    flow = LernTauschChildSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHILD_SUBENTRY_TYPE)  # core's manager fills this slot
    return flow


def test_entry_supports_three_subentry_types() -> None:
    """The flow offers child, task and rule subentry types, keyed by their type."""
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(ConfigEntry("eid"))
    expect(
        set(flows) == {CHILD_SUBENTRY_TYPE, TASK_SUBENTRY_TYPE, RULE_SUBENTRY_TYPE},
        "three subentry types are offered: child, task, rule",
    )
    expect(flows[CHILD_SUBENTRY_TYPE] is LernTauschChildSubentryFlow, "it is the child flow")
    expect(
        all(hasattr(flow, "async_step_reconfigure") for flow in flows.values()),
        "core derives supports_reconfigure from that step",
    )


def test_subentry_step_shows_form() -> None:
    """With no input yet the child step asks for its own form."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(subentry_flow(hass, entry).async_step_user(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "user", "the child flow starts at user")


def test_subentry_user_step_adds_one_child() -> None:
    """A name gives a complete subentry whose ``unique_id`` is the child id."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = subentry_flow(hass, entry)
    step = asyncio.run(flow.async_step_user({"name": " Ada ", "grade": 3}))
    expect(step["type"] == "create_entry", "the subentry flow finishes")
    expect(step["unique_id"] == "ada", "the child id becomes the subentry's unique_id")
    expect(step["title"] == "Ada", "the subentry is titled by the child's name")
    expect(step["data"]["privileges"] == (), "an unnamed list of privileges is complete")
    expect(step["data"]["pin"] is None, "the PIN placeholder is stored, unset")
    subentry = ConfigSubentry(
        data=step["data"],
        subentry_type=flow.handler[1],
        title=step["title"],
        unique_id=step["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    expect(entry.subentries == {subentry.subentry_id: subentry}, "core holds the subentry")
    expect(
        entry.get_subentries_of_type(CHILD_SUBENTRY_TYPE) == [subentry],
        "it is a child subentry",
    )


def test_subentry_is_read_only() -> None:
    """A stored subentry cannot be mutated in place, core's record is frozen."""
    _, _, subentry = enrolled_entry({"name": "Ada"})
    expect(subentry.data["name"] == "Ada", "the data is readable")
    with pytest.raises(AttributeError, match="immutable"):
        subentry.data = {"name": "Bo"}


def test_subentry_blank_child_id_falls_back_to_the_name() -> None:
    """The untouched id field submits ``""``; that means "derive it", not "blank id"."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(
        subentry_flow(hass, entry).async_step_user({"name": " Ada ", "child_id": ""})
    )
    expect(step["type"] == "create_entry", "the child is enrolled")
    expect(step["unique_id"] == "ada", "an empty id falls back to the name slug")


def test_subentry_rejects_a_duplicate_child_id() -> None:
    """Enrolling an id that is already configured is surfaced as a form error."""
    hass, entry, _ = enrolled_entry({"name": "Ada"})
    step = asyncio.run(
        subentry_flow(hass, entry).async_step_user({"name": "Ada Bo", "child_id": "ada"})
    )
    expect(step["type"] == "form", "no second subentry is created")
    expect("already enrolled" in step["errors"]["child_id"], "the enrolled id is reported")


def test_subentry_rejects_a_malformed_form() -> None:
    """A blank or invalid child form is a form error, never a lost entry."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = subentry_flow(hass, entry)
    malformed = ({"name": "  "}, {"name": "Ada", "grade": 99}, {"name": "Ada", "color": "red"})
    for submitted in malformed:
        step = asyncio.run(flow.async_step_user(submitted))
        expect(step["type"] == "form", "the form is shown again")
        expect(bool(step["errors"]), "the rejection is reported")
    expect(entry.subentries == {}, "nothing was enrolled")


def test_subentry_reconfigure_edits_one_child() -> None:
    """Editing a child keeps its ``unique_id`` and its untouched fields, then reloads."""
    hass, entry, subentry = enrolled_entry({"name": "Ada", "grade": 3})
    flow = subentry_flow(hass, entry)
    flow.context = {"subentry_id": subentry.subentry_id}  # core's reconfigure manager fills it
    step = asyncio.run(flow.async_step_reconfigure({"name": " Ada Bo "}))
    edited = entry.subentries[subentry.subentry_id]
    expect(step["type"] == "abort", "the flow aborts instead of adding a subentry")
    expect(edited is subentry, "the same subentry was edited, not replaced")
    expect(edited.data["name"] == "Ada Bo", "the submitted name is stored")
    expect(edited.data["grade"] == 3, "an untouched field keeps its configured value")
    expect(edited.unique_id == "ada", "the child id of the subentry is kept")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")


def test_subentry_reconfigure_rejects_invalid_input() -> None:
    """An unusable child form leaves the subentry untouched."""
    hass, entry, subentry = enrolled_entry({"name": "Ada", "grade": 3})
    flow = subentry_flow(hass, entry)
    flow.context = {"subentry_id": subentry.subentry_id}
    step = asyncio.run(flow.async_step_reconfigure({"grade": 99}))
    expect(step["type"] == "form", "the form is shown again")
    expect(bool(step["errors"]), "the rejection is reported")
    expect(entry.subentries[subentry.subentry_id].data["grade"] == 3, "the subentry is untouched")
    expect(hass.config_entries.reloads() == [], "no reload was scheduled")


def test_subentry_removal_is_cores_own() -> None:
    """Removing a child goes through the manager; there is no remove step."""
    hass, entry, subentry = enrolled_entry({"name": "Ada"})
    expect(not hasattr(LernTauschChildSubentryFlow, "async_step_remove"), "core drives removal")
    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    expect(entry.subentries == {}, "the child is no longer configured")
    with pytest.raises(UnknownSubEntry):
        hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)

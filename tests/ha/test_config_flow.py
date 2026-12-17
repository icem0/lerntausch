"""
Tests for the LernTausch config flow (AP07, real 2026.x glue AP12, AP14).

Bad input is surfaced as a form error (never as an exception escaping the flow
manager), so the user can correct it and the dialog stays alive.

Since AP14 the entry is editable after setup: ``async_step_reconfigure`` reads the
entry through ``_get_reconfigure_entry()`` and writes it back through
``async_update_reload_and_abort``, which the fake ``hass.config_entries`` manager
from ``conftest.py`` applies (data/title) and records as a scheduled reload. The
options flow starts at ``async_step_init``, suggests the entry's current knobs and
returns them as ``async_create_entry(data=...)`` -> ``entry.options``.

The **child** half of the entry is editable per child, as a config **subentry**;
its flow has its own file (``test_child_flow.py``), which pins the person-only
form of **Q13**: the account, the birth year and the school type, with the name
and the child id derived from the account.
"""

from __future__ import annotations

import asyncio

import probatio
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.helpers import selector

from custom_components.lerntausch.config_flow import (
    LernTauschChildSubentryFlow,
    LernTauschConfigFlow,
    LernTauschOptionsFlow,
)
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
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
    """
    Return the form-default mapping the options dialog should show.

    The ChoreOps switch is only on the page where ChoreOps exists (v0.8.1),
    and these tests run without it.
    """
    values = {key: value for key, value in values.items() if key != "choreops_enabled"}
    return {
        **values,
        "color_palette": ", ".join(str(colour) for colour in values["color_palette"]),
        # A multiple selection is suggested as a **list** (core refuses a
        # string for it).
        "approvers": list(values["approvers"]),  # type: ignore[arg-type]
        # The grade window is a **text** field: 0 ("all runs") is an empty one.
        "grade_window": "" if values["grade_window"] == 0 else str(values["grade_window"]),
    }


def reconfigure_flow(hass: HomeAssistant, entry: ConfigEntry) -> LernTauschConfigFlow:
    """Create a reconfigure flow the way core's manager hands it the entry."""
    flow = LernTauschConfigFlow(hass)
    flow._reconfigure_entry = entry  # core's reconfigure manager fills this slot
    return flow


def options_flow(hass: HomeAssistant, entry: ConfigEntry) -> LernTauschOptionsFlow:
    """Create an options flow the way core binds it to the entry."""
    flow = LernTauschOptionsFlow()
    flow.config_entry = entry  # assigned by core's options manager
    flow.hass = hass  # assigned by core's flow manager before the first step
    return flow


def child_subentry(account: str, name: str = "Ada") -> ConfigSubentry:
    """Return a child subentry linked to ``account`` (the way core stores it)."""
    return ConfigSubentry(
        data={
            "name": name,
            "ha_user_id": account,
            "birth_year": 2016,
            "school_type": None,
        },
        subentry_type=CHILD_SUBENTRY_TYPE,
        title=name,
        unique_id=name.lower(),
    )


def select_of(schema: object, key: str) -> selector.SelectSelector:
    """Return the select selector a schema holds for ``key``."""
    for marker, value in schema.schema.items():  # type: ignore[attr-defined]
        if getattr(marker, "schema", None) == key:
            expect(isinstance(value, selector.SelectSelector), f"{key} is a select selector")
            return value
    msg = f"{key} is not in the schema"
    raise AssertionError(msg)


def test_user_step_shows_form() -> None:
    """With no input yet the user step asks for the form."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(flow.async_step_user(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "user", "the step id is user")
    expect(isinstance(step["data_schema"], probatio.Schema), "the form has a real schema")
    expect("title" in form_defaults(step["data_schema"]), "the title field is offered")


def test_user_step_creates_entry() -> None:
    """A display title produces the entry data (no children here -- they are subentries)."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(flow.async_step_user({"title": "Family"}))
    expect(step["type"] == "create_entry", "the entry is created")
    expect(step["title"] == "Family", "the entry title is the display title")
    expect(step["data"] == {"title": "Family"}, "entry data holds only the title")


def test_blank_title_is_a_form_error() -> None:
    """A blank display title re-shows the form with an error."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(flow.async_step_user({"title": "   "}))
    expect(step["type"] == "form", "the dialog stays open")
    expect(step["errors"] == {"base": "title_required"}, "the reason is shown")


def test_reconfigure_shows_form() -> None:
    """The reconfigure step of an existing entry asks for its own form."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "reconfigure", "the step id is reconfigure")


def test_reconfigure_suggests_the_entry_values() -> None:
    """The form is prefilled from ``entry.data`` (a read-only mapping in core)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure(None))
    expect(
        form_defaults(step["data_schema"]) == {"title": "Family"},
        "the current title is suggested",
    )


def test_reconfigure_updates_and_aborts() -> None:
    """A reconfigure writes the entry and aborts with a reload, never a new entry."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    flow = reconfigure_flow(hass, entry)
    edited = {"title": " Classroom "}
    step = asyncio.run(flow.async_step_reconfigure(edited))
    expect(step["type"] == "abort", "the flow aborts instead of creating an entry")
    expect(entry.data == {"title": "Classroom"}, "entry data rewritten")
    expect(entry.title == "Classroom", "the entry title follows the display title")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")


def test_reconfigure_keeps_title_by_default() -> None:
    """Omitting the title keeps the entry's current value (entry values are defaults)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure({"title": "New"}))
    expect(step["type"] == "abort", "the entry is updated")
    expect(entry.data == {"title": "New"}, "the title was updated")


def test_reconfigure_rejects_blank_title() -> None:
    """An unusable title aborts the reconfigure with the core config error."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    flow = reconfigure_flow(hass, entry)
    step = asyncio.run(flow.async_step_reconfigure({"title": "  "}))
    expect(step["type"] == "form", "the dialog stays open")
    expect(step["errors"] == {"base": "title_required"}, "the reason is shown")


def test_options_flow_suggests_current_values() -> None:
    """The init step shows every knob, suggested by the entry's current options."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"}, options={"max_attempts": 5})
    step = asyncio.run(options_flow(hass, entry).async_step_init(None))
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
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(options_flow(hass, entry).async_step_init(None))
    expect(
        form_defaults(step["data_schema"]) == suggested_defaults(DEFAULTS),
        "the defaults are suggested",
    )


def test_options_flow_creates_options() -> None:
    """Submitted knobs return as complete entry data -> ``entry.options``."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(
        options_flow(hass, entry).async_step_init(
            {"max_attempts": 4, "history_max_days": 30}
        )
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
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(options_flow(hass, entry).async_step_init({"max_attempts": 0}))
    expect(step["type"] == "form", "the form is shown again")
    expect(bool(step["errors"]), "the rejection is reported")
    expect(
        step["errors"]["base"] == "invalid_budget",
        "the message names the offending knob",
    )
    bad = asyncio.run(options_flow(hass, entry).async_step_init({"grade_min": 2}))
    expect(bad["type"] == "form", "an unknown key does not create options")
    expect(
        bad["errors"]["base"] == "invalid_options",
        "the unknown key is reported",
    )


def test_options_flow_without_update_listener() -> None:
    """``OptionsFlowWithReload`` reloads the entry itself, so no listener is used."""
    expect(LernTauschOptionsFlow.automatic_reload is True, "the options flow reloads")
    entry = ConfigEntry("eid", {"title": "Family"})
    expect(entry.update_listeners == [], "the entry carries no update listener")


# --- AP36: the approver list of the Options dialog ----------------------------


def test_the_options_dialog_offers_the_parent_accounts() -> None:
    """
    The approver dropdown lists the accounts that are **not** a child (AP36).

    A child's own account is the account the child logs in with -- it belongs
    to the child subentry, and a child is never a parent (**Q6**). The dialog
    therefore offers the other accounts, and the selection is a **multiple**
    one (core's ``DROPDOWN`` plus ``multiple=True``).
    """
    hass = HomeAssistant()
    hass.auth.async_add_user(User("u-ada", name="Ada"))
    hass.auth.async_add_user(User("u-cem", name="Cem"))
    entry = ConfigEntry("eid", {"title": "Family"})
    hass.config_entries.async_add_subentry(entry, child_subentry("u-ada"))
    step = asyncio.run(options_flow(hass, entry).async_step_init(None))
    dropdown = select_of(step["data_schema"], "approvers")
    values = [option["value"] for option in dropdown.config["options"]]
    expect(values == ["u-cem"], "the child's own account is not offered")
    expect(dropdown.config["multiple"] is True, "several accounts can be picked")
    expect(
        dropdown.config["mode"] == selector.SelectSelectorMode.DROPDOWN,
        "the mode is one core knows",
    )


def test_the_options_dialog_keeps_a_stored_approver_selectable() -> None:
    """An approver that is not on the list any more stays selectable."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"}, options={"approvers": ["u-gone"]})
    step = asyncio.run(options_flow(hass, entry).async_step_init(None))
    dropdown = select_of(step["data_schema"], "approvers")
    values = [option["value"] for option in dropdown.config["options"]]
    expect("u-gone" in values, "the stored account is still selectable")


def test_the_options_flow_stores_the_approvers() -> None:
    """The picked accounts are stored in the entry's options (AP36)."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    step = asyncio.run(
        options_flow(hass, entry).async_step_init({"approvers": ["u-cem"]})
    )
    expect(step["type"] == "create_entry", "the options are stored")
    expect(step["data"]["approvers"] == ("u-cem",), "the account is stored")


def test_the_options_flow_refuses_a_child_account_as_approver() -> None:
    """
    A child's account may not be named as an approver (AP36).

    A child is never a parent (**Q6**), so the form refuses the account and
    names the reason -- the options are not stored.
    """
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    hass.config_entries.async_add_subentry(entry, child_subentry("u-ada"))
    step = asyncio.run(
        options_flow(hass, entry).async_step_init({"approvers": ["u-ada"]})
    )
    expect(step["type"] == "form", "the form is shown again")
    expect(step["errors"]["base"] == "child_is_approver", "the reason is named")


def test_entry_supports_two_subentry_types() -> None:
    """The integration page offers children and parents only (v0.19.0)."""
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(ConfigEntry("eid"))
    expect(
        set(flows) == {CHILD_SUBENTRY_TYPE, PARENT_SUBENTRY_TYPE},
        "two subentry types are offered: child, parent",
    )
    expect(TASK_SUBENTRY_TYPE not in flows, "tasks are made on the panel")
    expect(RULE_SUBENTRY_TYPE not in flows, "rules are made on the panel as exercises")
    expect(REWARD_SUBENTRY_TYPE not in flows, "no new device action is offered")
    expect(flows[CHILD_SUBENTRY_TYPE] is LernTauschChildSubentryFlow, "it is the child flow")
    expect(
        all(hasattr(flow, "async_step_reconfigure") for flow in flows.values()),
        "core derives supports_reconfigure from that step",
    )


def test_an_old_device_action_is_not_offered_any_more() -> None:
    """An old device action is stored content, not a subentry of the page (v0.19.0)."""
    entry = ConfigEntry("eid")
    entry.subentries = {
        "s1": ConfigSubentry(
            data={"privilege": "TV", "entity_id": "switch.tv", "action": "turn_on"},
            subentry_type=REWARD_SUBENTRY_TYPE,
            title="TV",
            unique_id="TV",
        ),
    }
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(REWARD_SUBENTRY_TYPE not in flows, "the page offers no device action")

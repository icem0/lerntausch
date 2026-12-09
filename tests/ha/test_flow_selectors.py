"""
The dropdown schemas of the config subentry flows (AP24).

**Q12** of ``docs/WORKINGPLAN.md`` §6 says: no reference to an existing object
is typed by hand any more. These tests pin that the forms of the child, task
and rule subentries carry **selectors** whose options hold the real data -- the
accounts this Home Assistant knows, the task kinds, the privileges and the
tasks of the entry -- so the frontend draws a dropdown instead of a text field.

The selectors are core's own objects (``homeassistant.helpers.selector``), the
same way core's flows use them (``components/anglian_water/config_flow.py``:
37, ``components/lastfm/config_flow.py``:114).

**AP24** adds the two repairs the form audit found:

* the fields that were ``probatio.Any("", probatio.Coerce(int))`` are drawn by
  the frontend as **static text** -- a label without an input field -- so they
  carry a ``NumberSelector`` now (with their bounds);
* the multiple selection of the tasks uses ``DROPDOWN`` plus ``multiple=True``,
  because core's ``SelectSelectorMode`` knows ``LIST`` and ``DROPDOWN`` **only**
  (``helpers/selector.py``:1961-1965). The invented ``DROPDOWN_MULTIPLE`` of an
  earlier draft raised an ``AttributeError`` in real Home Assistant and killed
  the whole rule flow -- and the shim had invented the value, so the tests
  stayed green (shim honesty, rule 3 of §5).
"""

from __future__ import annotations

import asyncio
from datetime import date

import probatio
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.helpers import selector

from custom_components.lerntausch.flow_accounts import (
    account_options,
)
from custom_components.lerntausch.flow_notify import (
    UNUSABLE_NOTIFY_SERVICES,
    notify_service_options,
)
from custom_components.lerntausch.flow_rule_schema import (
    rule_schema,
)
from custom_components.lerntausch.flow_schemas import (
    ENTRY_SCHEMA,
    OPTIONS_SCHEMA,
    rule_data_from_form,
    rule_form_values,
)
from custom_components.lerntausch.flow_selectors import (
    KIND_LABELS,
    MAX_EXPIRY_MINUTES,
    MAX_LOCKOUT_MINUTES,
    MAX_MAX_ATTEMPTS,
    birth_year_bounds,
    child_schema,
    task_schema,
)
from custom_components.lerntausch.logic import (
    MIN_BIRTH_YEAR,
    MIN_EXPIRY_MINUTES,
    MIN_LOCKOUT_MINUTES,
    MIN_MAX_ATTEMPTS,
    REQUIRE_APPROVAL_KEY,
    school_year_start,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _selector_of(schema: object, key: str) -> selector.SelectSelector:
    """Return the selector a schema holds for ``key``."""
    for marker, value in schema.schema.items():  # type: ignore[attr-defined]
        if getattr(marker, "schema", None) == key:
            expect(
                isinstance(value, selector.SelectSelector),
                f"{key} is a select selector",
            )
            return value
    msg = f"{key} is not in the schema"
    raise AssertionError(msg)


def _field_of(schema: object, key: str) -> object:
    """Return the value a schema holds for ``key``, whatever it is."""
    for marker, value in schema.schema.items():  # type: ignore[attr-defined]
        if getattr(marker, "schema", None) == key:
            return value
    msg = f"{key} is not in the schema"
    raise AssertionError(msg)


def _custom_serializer(schema: object) -> object:
    """Serialize a selector the way core's ``cv.custom_serializer`` does."""
    if isinstance(schema, selector.Selector):
        return schema.serialize()
    return probatio.UNSUPPORTED


def test_child_form_offers_the_accounts_as_a_dropdown() -> None:
    """The child's account field is a dropdown listing the accounts by name."""
    schema = child_schema([("user-ada", "Ada"), ("user-ben", "Ben")])
    dropdown = _selector_of(schema, "ha_user_id")
    expect(
        dropdown.config["options"]
        == [
            {"value": "user-ada", "label": "Ada"},
            {"value": "user-ben", "label": "Ben"},
        ],
        "both accounts are offered with their names",
    )
    expect(dropdown.config["custom_value"] is True, "a new account may be typed in")


def test_child_form_keeps_the_stored_account_selectable() -> None:
    """An account that is not on the list any more stays selectable."""
    schema = child_schema([("user-ada", "Ada")], current_account="user-gone")
    dropdown = _selector_of(schema, "ha_user_id")
    values = [option["value"] for option in dropdown.config["options"]]
    expect("user-gone" in values, "the stored account is still selectable")


def test_task_form_offers_the_kinds_in_german() -> None:
    """The task kind is a dropdown with the German labels."""
    schema = task_schema()
    dropdown = _selector_of(schema, "kind")
    labels = [option["label"] for option in dropdown.config["options"]]
    expect("Mathematik" in labels, "the math kind is called Mathematik")
    expect("Vokabeln" in labels, "the vocabulary kind is called Vokabeln")
    expect("Multiple Choice" in labels, "the multiple choice kind is labelled")
    expect(
        set(labels) == set(KIND_LABELS.values()),
        "every kind carries a label",
    )


def test_rule_form_offers_the_privileges_and_the_tasks() -> None:
    """The rule form lists the entry's privileges and its tasks."""
    schema = rule_schema(
        privileges=[("garden", "garden")],
        tasks=[("t1", "Was ist 2 + 2?")],
    )
    privilege = _selector_of(schema, "privilege")
    tasks = _selector_of(schema, "task_ids")
    expect(
        privilege.config["options"] == [{"value": "garden", "label": "garden"}],
        "the privilege is offered",
    )
    expect(
        tasks.config["options"] == [{"value": "t1", "label": "Was ist 2 + 2?"}],
        "the task is offered with its question as the label",
    )
    expect(tasks.config["multiple"] is True, "several tasks can be picked")


def test_the_rule_form_offers_the_approval_switch() -> None:
    """AP59: the rule form has the switch, suggested on (Q18)."""
    schema = rule_schema(tasks=[("t1", "Was ist 2 + 2?")])
    marker = next(
        item
        for item in schema.schema
        if getattr(item, "schema", None) == REQUIRE_APPROVAL_KEY
    )
    value = schema.schema[marker]
    expect(isinstance(value, selector.BooleanSelector), "a boolean switch")
    expect(marker.default() is True, "a new rule asks for approval by default")


def test_the_task_selection_uses_a_mode_core_knows() -> None:
    """
    The multiple selection uses ``DROPDOWN`` -- core knows no other mode.

    Core's ``SelectSelectorMode`` has ``LIST`` and ``DROPDOWN`` only
    (``helpers/selector.py``:1961-1965); the invented ``DROPDOWN_MULTIPLE``
    raised an ``AttributeError`` and killed the whole rule subentry flow.
    """
    schema = rule_schema(tasks=[("t1", "Was ist 2 + 2?")])
    tasks = _selector_of(schema, "task_ids")
    expect(
        tasks.config["mode"] == selector.SelectSelectorMode.DROPDOWN,
        "the tasks are a dropdown of several values",
    )
    expect(
        set(selector.SelectSelectorMode.__members__) == {"LIST", "DROPDOWN"},
        "the shim knows no mode core does not know (shim honesty)",
    )


def test_the_birth_year_is_a_number_field_with_its_bounds() -> None:
    """
    The birth year is a number field, not a label without an input field.

    ``probatio.Any("", probatio.Coerce(int))`` serialises to
    ``{"type": "constant"}`` and the frontend draws that as *static text* --
    the reason the birth year could not be entered at all.
    """
    schema = child_schema()
    field = _field_of(schema, "birth_year")
    expect(
        isinstance(field, selector.NumberSelector),
        "the birth year is a number selector",
    )
    oldest, youngest = birth_year_bounds()
    expect(field.config["min"] == MIN_BIRTH_YEAR, "the oldest year is the logic bound")
    expect(field.config["max"] == youngest, "the youngest year is the dynamic bound")
    expect(
        youngest == school_year_start(date.today()) - 6,
        "the youngest child that can be in class 1 sets the bound",
    )
    expect(
        youngest == date.today().year - 6 or youngest == date.today().year - 7,
        "the bound follows the current year",
    )


def test_the_rule_budgets_are_number_fields_with_their_bounds() -> None:
    """The three budgets of a rule are number fields with min and max."""
    schema = rule_schema()
    budgets = {
        "max_attempts": (MIN_MAX_ATTEMPTS, MAX_MAX_ATTEMPTS),
        "expiry_minutes": (MIN_EXPIRY_MINUTES, MAX_EXPIRY_MINUTES),
        "lockout_minutes": (MIN_LOCKOUT_MINUTES, MAX_LOCKOUT_MINUTES),
    }
    for key, (lowest, highest) in budgets.items():
        field = _field_of(schema, key)
        expect(isinstance(field, selector.NumberSelector), f"{key} is a number selector")
        expect(field.config["min"] == lowest, f"{key} knows its lower bound")
        expect(field.config["max"] == highest, f"{key} knows its upper bound")
        expect(
            field.config["mode"] == selector.NumberSelectorMode.BOX,
            f"{key} is a box, not a slider",
        )


def test_no_field_of_any_form_is_drawn_as_static_text() -> None:
    """
    No field of any form serialises to a ``constant`` -- the bug of v0.3.0.

    The frontend renders ``{"type": "constant"}`` as a label without an input
    field (``ha-form-constant.ts``), which is exactly what the reported
    symptom "the birth year cannot be entered" was.
    """
    forms = {
        "entry": ENTRY_SCHEMA,
        "options": OPTIONS_SCHEMA,
        "child": child_schema(),
        "task": task_schema(),
        "rule": rule_schema(),
    }
    for name, schema in forms.items():
        fields = probatio.to_field_list(schema, custom_serializer=_custom_serializer)
        expect(bool(fields), f"the {name} form has fields")
        for field in fields:
            expect(
                field.get("type") != "constant",
                f"the {name} field {field.get('name')} is an input field",
            )


def test_the_task_ids_are_suggested_and_read_as_a_list() -> None:
    """
    The tasks of a rule travel as a **list** -- core refuses a string for them.

    Core validates a multiple selection against a list
    (``helpers/selector.py``:2020-2027), so a comma-separated string made the
    rule impossible to save.
    """
    values = rule_form_values({"privilege": "garden", "task_ids": ("t1", "t2")})
    expect(values["task_ids"] == ["t1", "t2"], "the tasks are suggested as a list")
    data = rule_data_from_form({"privilege": "garden", "task_ids": ["t1", "t2"]})
    expect(data["task_ids"] == ["t1", "t2"], "a submitted list stays a list")
    imported = rule_data_from_form({"privilege": "garden", "task_ids": "t1, t2"})
    expect(imported["task_ids"] == ["t1", "t2"], "a comma-separated string is read as one")


def test_account_options_read_the_real_account_list() -> None:
    """The account list comes from Home Assistant, labelled with the names."""
    hass = HomeAssistant()
    hass.auth.async_add_user(User("user-ada", name="Ada"))
    hass.auth.async_add_user(User("user-ben", name=""))
    options = asyncio.run(account_options(hass))
    expect(
        options == [("user-ada", "Ada"), ("user-ben", "user-ben")],
        "the accounts are listed with their names, an unnamed one with its id",
    )


def test_child_flow_form_carries_the_account_dropdown() -> None:
    """
    The child form the flow shows lists the accounts of this Home Assistant.

    This is the end the user sees: the flow builds its schema with the real
    accounts, so the dialog draws a dropdown of names instead of a field that
    asks for an id.
    """
    from custom_components.lerntausch.config_flow import LernTauschChildSubentryFlow
    from custom_components.lerntausch.logic import CHILD_SUBENTRY_TYPE

    hass = HomeAssistant()
    hass.auth.async_add_user(User("user-ada", name="Ada"))
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = LernTauschChildSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHILD_SUBENTRY_TYPE)
    step = asyncio.run(flow.async_step_user(None))
    dropdown = _selector_of(step["data_schema"], "ha_user_id")
    expect(
        dropdown.config["options"] == [{"value": "user-ada", "label": "Ada"}],
        "the form lists the account by its name",
    )


def test_the_task_form_hides_the_fields_of_the_other_kinds() -> None:
    """
    Only the fields of the chosen kind are shown (AP46).

    Core's ``homeassistant.data_entry_flow.Required``/``Optional`` carry a
    ``visible`` condition (``data_entry-flow.py``:64-99); the frontend evaluates
    it. A parent who picks "Mathematik" must not see the fields of the other
    kinds.
    """
    from custom_components.lerntausch.flow_selectors import task_schema

    schema = task_schema()
    visible = {
        getattr(marker, "schema", None): getattr(marker, "visible", None)
        for marker in schema.schema
        if getattr(marker, "schema", None)
    }
    expect(visible.get("target") == {"field": "kind", "operator": "eq", "value": "math"},
           "the answer belongs to the math kind")
    expect(visible.get("options") == {"field": "kind", "operator": "eq", "value": "mc"},
           "the options belong to the multiple choice kind")
    expect(visible.get("correct") == {"field": "kind", "operator": "eq", "value": "mc"},
           "the correct option belongs to the multiple choice kind")
    expect(visible.get("word") == {"field": "kind", "operator": "eq", "value": "vocab"},
           "the word belongs to the vocabulary kind")
    expect(visible.get("answers") == {"field": "kind", "operator": "eq", "value": "vocab"},
           "the answers belong to the vocabulary kind")
    expect(visible.get("question") is None, "the question is always shown")
    expect(visible.get("kind") is None, "the kind is always shown")


def test_child_form_offers_the_notify_services_as_a_dropdown() -> None:
    """
    The notify target is a dropdown of real services, not a typed name (AP54).

    It was the last field that asked the user to guess a service name -- the
    very field the user rejected ("was soll notify ziel ... entweder du machst
    es richtig, oder du lässt es weg"). The options are the services this Home
    Assistant knows, the value is the bare service name.
    """
    schema = child_schema(
        notify_services=[("mobile_app_ada", "notify.mobile_app_ada")],
    )
    dropdown = _selector_of(schema, "notify_service")
    expect(
        dropdown.config["options"]
        == [{"value": "mobile_app_ada", "label": "notify.mobile_app_ada"}],
        "the notify service is offered by its call name",
    )
    expect(
        dropdown.config.get("custom_value") is not True,
        "no service name is typed by hand",
    )
    expect(
        dropdown.config["mode"] == selector.SelectSelectorMode.DROPDOWN,
        "the target is a dropdown",
    )


def test_child_form_keeps_a_stored_notify_target_selectable() -> None:
    """A stored target whose service vanished stays selectable, without a prefix."""
    schema = child_schema(
        notify_services=[("mobile_app_ada", "notify.mobile_app_ada")],
        current_notify="notify.mobile_app_gone",
    )
    dropdown = _selector_of(schema, "notify_service")
    values = [option["value"] for option in dropdown.config["options"]]
    expect("mobile_app_gone" in values, "the stored target is still selectable")
    expect(
        "notify.mobile_app_gone" not in values,
        "the stored target is normalised to the bare service name",
    )


def test_notify_service_options_read_and_filter_the_real_services() -> None:
    """
    The list comes from Home Assistant, minus the services a note cannot use.

    ``persistent_notification`` is read by every account (AP35/F7) and
    ``send_message`` is an entity service that needs an entity this integration
    does not have, so neither is offered.
    """
    hass = HomeAssistant()
    for name in ("mobile_app_ada", "persistent_notification", "send_message"):
        hass.services.async_register("notify", name, lambda call: None, None)
    options = asyncio.run(notify_service_options(hass))
    expect(
        options == [("mobile_app_ada", "notify.mobile_app_ada")],
        "only the deliverable service is offered",
    )
    expect(
        UNUSABLE_NOTIFY_SERVICES == {"persistent_notification", "send_message"},
        "the excluded services are named once",
    )


def test_child_flow_form_carries_the_notify_dropdown() -> None:
    """The child form the flow shows lists the notify services of this Home Assistant."""
    from custom_components.lerntausch.config_flow import LernTauschChildSubentryFlow
    from custom_components.lerntausch.logic import CHILD_SUBENTRY_TYPE

    hass = HomeAssistant()
    hass.auth.async_add_user(User("user-ada", name="Ada"))
    hass.services.async_register("notify", "mobile_app_ada", lambda call: None, None)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = LernTauschChildSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHILD_SUBENTRY_TYPE)
    step = asyncio.run(flow.async_step_user(None))
    dropdown = _selector_of(step["data_schema"], "notify_service")
    expect(
        dropdown.config["options"]
        == [{"value": "mobile_app_ada", "label": "notify.mobile_app_ada"}],
        "the form lists the notify service by its call name",
    )


def test_a_parent_account_is_marked_in_the_dropdown() -> None:
    """
    A parent account is labelled as such in the child's account dropdown.

    The child's name comes from the account (AP45), so a parent account chosen
    by mistake would name the child "Admin" -- and a parent could end up
    enrolled as a child. The dropdown therefore says which accounts are parent
    ones.
    """
    import asyncio

    from custom_components.lerntausch.flow_accounts import account_options

    hass = HomeAssistant()
    hass.auth.async_add_user(User("user-ada", name="Ada"))
    hass.auth.async_add_user(User("user-parent", name="Cem", is_admin=True))
    options = asyncio.run(account_options(hass))
    labels = dict(options)
    expect(labels["user-ada"] == "Ada", "a child account shows its name")
    expect(
        "Elternkonto" in labels["user-parent"],
        "a parent account is marked as one",
    )


def test_child_form_offers_the_task_filters_as_multiple_dropdowns() -> None:
    """**AP58**: the four filter fields are multiple dropdowns of tasks and tags."""
    schema = child_schema(
        [("user-ada", "Ada")],
        tasks=[("math-7-4", "2 + 2 = ?")],
    )
    for key in ("allowed_task_ids", "blocked_task_ids"):
        dropdown = _selector_of(schema, key)
        expect(dropdown.config["multiple"] is True, "a filter is selectable several times")
        expect(
            dropdown.config["options"][0] == {"value": "math-7-4", "label": "2 + 2 = ?"},
            "the task is offered by its id and labelled with its question",
        )
    for key in ("allowed_topics", "blocked_topics"):
        dropdown = _selector_of(schema, key)
        expect(dropdown.config["multiple"] is True, "a filter is selectable several times")
        labels = {option["label"] for option in dropdown.config["options"]}
        expect({"Addition", "Subtraktion"} <= labels, "the tags carry their German labels")
        values = {option["value"] for option in dropdown.config["options"]}
        expect({"plus", "minus"} <= values, "the tags are the catalog's technical keys")


def test_a_reconfigure_keeps_the_stored_filters_selectable() -> None:
    """**AP58**: a filter naming a task or a tag that is gone stays selectable."""
    schema = child_schema(
        [("user-ada", "Ada")],
        tasks=[("math-7-4", "2 + 2 = ?")],
        current_allowed_ids=("math-gone",),
        current_blocked_topics=("gone-tag",),
    )
    allowed = _selector_of(schema, "allowed_task_ids")
    values = [option["value"] for option in allowed.config["options"]]
    expect("math-gone" in values, "a whitelisted task that was deleted stays selectable")
    blocked = _selector_of(schema, "blocked_topics")
    tags = [option["value"] for option in blocked.config["options"]]
    expect("gone-tag" in tags, "a blacklisted tag the catalog dropped stays selectable")

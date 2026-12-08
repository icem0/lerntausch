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
"""

from __future__ import annotations

import asyncio

from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.helpers import selector

from custom_components.lerntausch.flow_selectors import (
    KIND_LABELS,
    account_options,
    child_schema,
    rule_schema,
    task_schema,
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

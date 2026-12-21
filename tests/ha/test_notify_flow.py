"""
The notify target of a child: the dropdown and what it means (AP35/F8, v0.18.0).

The **real Home Assistant** found the bug this file pins: a fresh
installation has no notify service at all, and core validates the selected
value against the list of the options -- an **empty** list refuses even the
empty value, so the child form could not be submitted at all. The dropdown
therefore always carries the entry *„kein Notify-Ziel"* (the sentinel
``notify.flow.NO_TARGET``), and the flow maps it back to *no target*.

The tests use the real core selector, so the validation of core runs here too.
"""

from __future__ import annotations

import pytest
from homeassistant.helpers import selector

from custom_components.lerntausch.flow_schemas import split_notify_target
from custom_components.lerntausch.flow_selectors import child_schema
from custom_components.lerntausch.notify.flow import (
    NO_TARGET,
    notify_service_selector,
)

pytest.importorskip("homeassistant")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def test_the_dropdown_always_offers_the_empty_choice() -> None:
    """Without it the form is dead on an installation without a notify service."""
    options = notify_service_selector().config["options"]
    values = [option["value"] for option in options]
    expect(NO_TARGET in values, "the empty choice is offered")
    expect(len(values) == 1, "and it is the only one without a service")


def test_the_empty_choice_is_valid_for_core() -> None:
    """Core validates the selected value against the options -- it must pass."""
    dropdown = notify_service_selector()
    schema = selector.SelectSelector(dropdown.config)
    expect(
        schema(NO_TARGET) == NO_TARGET,
        "core accepts the empty choice",
    )


def test_the_empty_choice_comes_first() -> None:
    """No target is the default of the dropdown, so adding a child needs none."""
    services = [("mobile_app_ada", "notify.mobile_app_ada")]
    options = notify_service_selector(services).config["options"]
    expect(options[0]["value"] == NO_TARGET, "the empty choice comes first")
    expect(options[-1]["value"] == "mobile_app_ada", "the service follows")


def test_the_child_form_defaults_to_no_target() -> None:
    """An untouched child form submits no target, never the first service."""
    schema = child_schema(notify_services=[("mobile_app_ada", "notify.mobile_app_ada")])
    markers = {
        getattr(marker, "schema", None): marker for marker in schema.schema
    }
    marker = markers["notify_service"]
    expect(marker.default() == NO_TARGET, "the default is the empty choice")


def test_the_sentinel_means_no_target() -> None:
    """The flow maps the sentinel back to *no target* (the empty string)."""
    rest, target = split_notify_target({"ha_user_id": "u1", "notify_service": NO_TARGET})
    expect(target is None, "no target")
    expect("notify_service" not in rest, "the runtime key is taken out")
    rest, target = split_notify_target({"ha_user_id": "u1", "notify_service": ""})
    expect(target is None, "an empty value is no target either")
    rest, target = split_notify_target(
        {"ha_user_id": "u1", "notify_service": "mobile_app_ada"}
    )
    expect(target == "mobile_app_ada", "a real service is kept")

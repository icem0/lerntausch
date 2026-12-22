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

from custom_components.lerntausch.const import NOTIFY_SERVICE_KEY
from custom_components.lerntausch.flow_parents import parent_form_values, parent_schema
from custom_components.lerntausch.flow_schemas import child_form_values, split_notify_target
from custom_components.lerntausch.flow_selectors import child_schema
from custom_components.lerntausch.notify.flow import (
    NO_TARGET,
    notify_service_selector,
)
from custom_components.lerntausch.notify.targets import (
    notify_service_name,
    usable_notify_service,
)

pytest.importorskip("homeassistant")

SERVICES = [("mobile_app_ada", "notify.mobile_app_ada")]


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _choices(dropdown: object) -> list[object]:
    """Return the values a dropdown offers."""
    return [option["value"] for option in dropdown.config["options"]]  # type: ignore[attr-defined]


def _dropdown(schema: object, key: str) -> object:
    """Return the select selector a schema holds for ``key``."""
    for marker, value in schema.schema.items():  # type: ignore[attr-defined]
        if getattr(marker, "schema", None) == key:
            return value
    raise AssertionError(f"{key} is not in the schema")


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


def test_the_form_shows_the_target_the_delivery_uses() -> None:
    """
    Show a stored target as selected, with or without the ``notify.`` prefix.

    A dropdown shows a value only when it is one of its choices. A stored
    ``notify.mobile_app_ada`` was suggested to the form as it is stored, which is
    no choice of the dropdown: the field looked unselected while LernTausch
    delivered to that very service.
    """
    for stored in ("mobile_app_ada", "notify.mobile_app_ada"):
        data = {"name": "Ada", NOTIFY_SERVICE_KEY: stored}
        shown = child_form_values(data)[NOTIFY_SERVICE_KEY]
        choices = _choices(
            _dropdown(
                child_schema(notify_services=SERVICES, current_notify=stored), "notify_service"
            )
        )
        expect(shown in choices, f"the child form shows {stored!r} as selected, got {shown!r}")
        expect(
            usable_notify_service(stored) == "mobile_app_ada",
            "the delivery uses the service the form shows",
        )


def test_the_forms_show_no_target_when_none_is_stored() -> None:
    """Without a stored target both forms show the empty choice, not a blank field."""
    child_choices = _choices(_dropdown(child_schema(notify_services=SERVICES), "notify_service"))
    child_shown = child_form_values({"name": "Ada"})[NOTIFY_SERVICE_KEY]
    expect(
        child_shown in child_choices,
        f"the child form shows the empty choice, got {child_shown!r}",
    )
    parent_choices = _choices(_dropdown(parent_schema(notify_services=SERVICES), "notify_service"))
    parent_shown = parent_form_values({"ha_user_id": "u1"})[NOTIFY_SERVICE_KEY]
    expect(
        parent_shown in parent_choices,
        f"the parent form shows the empty choice, got {parent_shown!r}",
    )


def test_the_parent_form_shows_the_target_the_delivery_uses() -> None:
    """A stored target of a parent is shown as selected, with or without the prefix."""
    from custom_components.lerntausch.logic import Parent
    from custom_components.lerntausch.logic.parents import parent_receives_notes

    for stored in ("mobile_app_ada", "notify.mobile_app_ada"):
        shown = parent_form_values({"ha_user_id": "u1", NOTIFY_SERVICE_KEY: stored})[
            NOTIFY_SERVICE_KEY
        ]
        schema = parent_schema(notify_services=SERVICES, current_notify=stored)
        choices = _choices(_dropdown(schema, "notify_service"))
        expect(shown in choices, f"the parent form shows {stored!r} as selected, got {shown!r}")
        parent = Parent(parent_id="u1", ha_user_id="u1", notify_service=stored, own_view=True)
        expect(parent_receives_notes(parent), "the delivery uses the service the form shows")


def test_the_generic_broadcast_service_is_never_a_target() -> None:
    """``notify.notify`` reaches every device when called without a target."""
    for stored in ("notify", "notify.notify"):
        expect(
            notify_service_name(stored) == "notify",
            f"{stored!r} is the generic notify service",
        )
        expect(
            usable_notify_service(stored) is None,
            f"the broadcast service {stored!r} is no personal target",
        )
        data = {"name": "Ada", NOTIFY_SERVICE_KEY: stored}
        shown = child_form_values(data)[NOTIFY_SERVICE_KEY]
        expect(shown == NO_TARGET, f"the child form shows no target for {stored!r}")
        parent_shown = parent_form_values({"ha_user_id": "u1", NOTIFY_SERVICE_KEY: stored})[
            NOTIFY_SERVICE_KEY
        ]
        expect(parent_shown == NO_TARGET, f"the parent form shows no target for {stored!r}")
        choices = _choices(
            _dropdown(
                child_schema(notify_services=SERVICES, current_notify=stored),
                "notify_service",
            )
        )
        expect("notify" not in choices, f"the broadcast service {stored!r} is not offered")
        parent_choices = _choices(
            _dropdown(
                parent_schema(notify_services=SERVICES, current_notify=stored),
                "notify_service",
            )
        )
        expect(
            "notify" not in parent_choices,
            f"the parent form does not keep {stored!r} selectable",
        )

"""
Contract tests for the built dashboard module (AP19).

The JavaScript is never executed in this environment (`docs/WORKINGPLAN.md` §7),
so these tests pin the parts of the build artifact the integration and the
dashboard depend on: the element name, the picker/editor hooks, the single
subscription and the WebSocket commands. The version check is the one that
catches the classic mistake of bumping ``const.FRONTEND_VERSION`` without
rebuilding ``lerntausch-cards.js`` -- the module URL's ``?v=`` handle would
then point at a stale file.

The **class** (Jahrgangsstufe) and the **school type** of a child are part of
that contract (AP24): the card reads them from the status entity's attributes,
so the entity's whitelist (`ws_payload_filter.ENTITY_STATUS_FIELDS`) has to
carry them and the built module has to render them.
"""

from __future__ import annotations

from pathlib import Path

from custom_components.lerntausch.const import (
    DOMAIN,
    FRONTEND_MODULE_NAME,
    FRONTEND_VERSION,
)
from custom_components.lerntausch.logic import Child, State
from custom_components.lerntausch.ws_payload_filter import (
    ENTITY_STATUS_FIELDS,
    entity_status_view,
)

NOW = "2026-12-08T10:00:00"


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def module_text() -> str:
    """Return the committed build output the integration ships."""
    module = f"custom_components/{DOMAIN}/frontend/{FRONTEND_MODULE_NAME}.js"
    path = Path(__file__).parents[2] / module
    return path.read_text(encoding="utf-8")


def test_module_is_the_built_card() -> None:
    """The file is a browser module that registers the custom element."""
    text = module_text()
    expect('var CARD_TYPE = "lerntausch-cards"' in text, "the element name is built in")
    expect("customElements.define(CARD_TYPE, LernTauschCardsCard)" in text, "element defined")
    expect("browserWindow.customCards" in text, "the picker entry is registered")


def test_module_version_matches_the_integration() -> None:
    """The cache-busting version of the file is the release version."""
    expect(
        f'var MODULE_VERSION = "{FRONTEND_VERSION}"' in module_text(),
        "rebuild the frontend after bumping FRONTEND_VERSION",
    )


def test_card_exposes_picker_and_editor_hooks() -> None:
    """The dashboard can suggest a child and render a visual editor."""
    text = module_text()
    expect("static getStubConfig(hass)" in text, "getStubConfig is part of the card")
    expect("static getConfigForm()" in text, "getConfigForm is part of the card")


def test_card_subscribes_once_and_uses_the_ws_commands() -> None:
    """One subscription, and state changes go through the integration commands."""
    text = module_text()
    expect(text.count("subscribeMessage(") == 1, "one subscribeMessage call")
    expect("lerntausch/subscribe_state" in text, "the event stream is subscribed")
    expect("lerntausch/get_state" in text, "the open challenge is read once")
    expect("lerntausch/offer_challenge" in text, "offers use the WS command")
    expect("lerntausch/submit_answer" in text, "answers use the WS command")


def test_card_does_not_read_task_answers_from_entities() -> None:
    """The card never asks an entity for a target/expected/answers payload key."""
    text = module_text()
    for forbidden in ('attributes["target"]', "attributes.target", 'payload["answers"]'):
        expect(forbidden not in text, f"the card must not read {forbidden}")


def test_the_status_whitelist_carries_the_class_and_the_school_type() -> None:
    """The entity hands the card the class and the school type of the child."""
    expect("grade" in ENTITY_STATUS_FIELDS, "the class is a whitelisted attribute")
    expect("school_type" in ENTITY_STATUS_FIELDS, "the school type is a whitelisted attribute")
    child = Child(
        child_id="ada",
        name="Ada",
        grade=5,
        birth_year=2016,
        school_type="gymnasium",
    )
    view = entity_status_view(State(children=(child,)), child, NOW)
    expect(view["grade"] == 5, "the class is in the snapshot")
    expect(view["school_type"] == "gymnasium", "the school type is in the snapshot")
    expect(
        set(view) <= set(ENTITY_STATUS_FIELDS),
        "the snapshot stays inside the whitelist",
    )


def test_the_card_renders_the_class_and_the_school_type() -> None:
    """The built module reads both attributes and shows their labels."""
    text = module_text()
    expect("attributes.grade" in text, "the card reads the class attribute")
    expect("attributes.school_type" in text, "the card reads the school type attribute")
    expect('grade: "Klasse"' in text, "the German class label is built in")
    expect('grade: "Class"' in text, "the English class label is built in")
    expect('schoolType: "Schulart"' in text, "the German school-type label is built in")
    expect('schoolType: "School type"' in text, "the English school-type label is built in")
    expect('<span class="grade">' in text, "the class is rendered next to the name")
    expect('<span class="school">' in text, "the school type is rendered next to the name")
    expect("${school}" in text, "the school type chip is in the card markup")


def test_the_card_translates_the_school_type_keys() -> None:
    """The three school types are mapped to the names the user reads."""
    text = module_text()
    for key, label in (
        ("mittelschule", "Mittelschule"),
        ("realschule", "Realschule"),
        ("gymnasium", "Gymnasium"),
    ):
        expect(f'{key}: "{label}"' in text, f"{key} resolves to {label}")
    expect("function schoolTypeLabel(key)" in text, "the label helper is built in")

"""
Contract tests for the built dashboard module (AP19).

The JavaScript is never executed in this environment (`docs/WORKINGPLAN.md` §7),
so these tests pin the parts of the build artifact the integration and the
dashboard depend on: the element name, the picker/editor hooks, the single
subscription and the WebSocket commands. The version check is the one that
catches the classic mistake of bumping ``const.FRONTEND_VERSION`` without
rebuilding ``lerntausch-cards.js`` -- the module URL's ``?v=`` handle would
then point at a stale file.
"""

from __future__ import annotations

from pathlib import Path

from custom_components.lerntausch.const import (
    DOMAIN,
    FRONTEND_MODULE_NAME,
    FRONTEND_VERSION,
)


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

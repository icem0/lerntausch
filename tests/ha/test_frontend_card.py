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
that contract (AP24): the card renders both. Since AP35 (F9) they no longer
come from the entity attribute -- an entity attribute is visible to every
browser user, so a sibling would read the class of the other child -- but from
the rights-filtered WebSocket view (``ws_payload_filter.child_status_view``).
The built module therefore has to render them, whichever source it reads.
"""

from __future__ import annotations

import json
from pathlib import Path

from custom_components.lerntausch.const import (
    DOMAIN,
    FRONTEND_MODULE_NAME,
    FRONTEND_VERSION,
)
from custom_components.lerntausch.logic import Child, State
from custom_components.lerntausch.ws_payload_filter import (
    CHILD_STATUS_FIELDS,
    ENTITY_STATUS_FIELDS,
    child_status_view,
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


def test_the_status_whitelist_carries_no_person_data() -> None:
    """The shared entity attribute names no child, no class and no school."""
    expect("grade" not in ENTITY_STATUS_FIELDS, "the class is not a shared attribute")
    expect("school_type" not in ENTITY_STATUS_FIELDS, "the school type is not a shared one")
    expect("child_name" not in ENTITY_STATUS_FIELDS, "nor the name of the child")
    expect("child_id" not in ENTITY_STATUS_FIELDS, "nor its id")
    expect("locked_until" not in ENTITY_STATUS_FIELDS, "nor the lockout time")
    child = Child(
        child_id="ada",
        name="Ada",
        grade=5,
        birth_year=2016,
        school_type="gymnasium",
    )
    view = entity_status_view(State(children=(child,)), child, NOW)
    expect("grade" not in view, "the snapshot carries no class")
    expect("school_type" not in view, "nor the school type")
    expect(
        set(view) <= set(ENTITY_STATUS_FIELDS),
        "the snapshot stays inside the whitelist",
    )


def test_the_person_data_is_in_the_rights_filtered_view() -> None:
    """The class and the school type live in the view of the child itself."""
    child = Child(
        child_id="ada",
        name="Ada",
        grade=5,
        birth_year=2016,
        school_type="gymnasium",
    )
    view = child_status_view(State(children=(child,)), child, NOW)
    expect(view["child_name"] == "Ada", "the child sees their own name")
    expect(view["grade"] == 5, "and their own class")
    expect(view["school_type"] == "gymnasium", "and their own school type")
    expect(
        set(view) <= set(CHILD_STATUS_FIELDS),
        "the view stays inside its own whitelist",
    )


def test_the_card_renders_the_class_and_the_school_type() -> None:
    """The built module shows both and labels them."""
    text = module_text()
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
    for key, german, english in (
        ("mittelschule", "Mittelschule", "Secondary school"),
        ("realschule", "Realschule", "Realschule"),
        ("gymnasium", "Gymnasium", "Gymnasium"),
    ):
        expect(
            f'{key}: {{ de: "{german}", en: "{english}" }}' in text,
            f"{key} resolves to {german} and {english}",
        )
    expect("function schoolTypeLabel(key, language)" in text, "the label helper is built in")


def test_the_card_speaks_for_the_child_of_the_authority() -> None:
    """The viewer of a child view wins over the card's configuration (AP47)."""
    text = module_text()
    expect("resolveCardState" in text, "the card resolves its child from the document")
    expect(
        "this._canOffer = Array.isArray(state.children)" not in text,
        "the offer button may not hang on the existence of some child",
    )


def test_the_card_reads_the_person_data_from_the_view() -> None:
    """Name, class and school type come from the rights-filtered view (AP35)."""
    text = module_text()
    expect("child_name" in text, "the child view carries the name of the child")
    expect("school_type" in text, "and their school type")
    expect("attributes.child_name" not in text, "the name is not read from the attribute")
    expect("attributes.grade" not in text, "the class is not read from the attribute")
    expect("attributes.school_type" not in text, "the school type is not read either")


def test_the_card_never_shows_a_vocabulary_answer() -> None:
    """The vocabulary answer is the answer -- it may not travel to the card."""
    text = module_text()
    for forbidden in ('payload["word"]', "payload.word", 'payload["answers"]'):
        expect(forbidden not in text, f"the card must not read {forbidden}")


def test_the_card_offers_a_dropdown_of_the_own_sensors() -> None:
    """The child is chosen from the integration's own sensors (AP48)."""
    text = module_text()
    expect(
        'entity: { filter: { integration: DOMAIN, domain: "sensor" } }' in text,
        "the editor offers an entity dropdown on the own sensors",
    )
    expect('name: "child_entity"' in text, "the dropdown is the child field")
    expect(
        'name: "child_id", required: true, selector: { text: {} }' not in text,
        "no typed child id any more",
    )


def test_the_card_resolves_the_child_of_the_picked_sensor() -> None:
    """The sensor is mapped to the child id the card needs (AP48)."""
    text = module_text()
    expect("resolveConfiguredChild" in text, "the card resolves its child")
    expect("childIdOfEntity" in text, "the entity registry names the child")
    expect("childIdFromView" in text, "the rights-filtered view names it too")
    expect(
        "hass.devices[status.device_id]" not in text,
        "the resolution does not start at the device registry any more",
    )


def test_the_card_does_not_throw_for_a_missing_child() -> None:
    """A card without a child is a valid card (AP49)."""
    text = module_text()
    expect(
        "child_id is required" not in text,
        "the card may not refuse a configuration without a child",
    )
    expect(
        "a configuration object is required" in text,
        "a broken configuration is still refused",
    )


def test_the_card_keeps_the_answer_field_usable() -> None:
    """The render does not throw away the cursor of the child (AP50)."""
    text = module_text()
    expect("function renderKey(view)" in text, "the render key is computed")
    expect("setSelectionRange" in text, "the cursor position is restored")
    expect("input.focus()" in text, "the focus is restored")
    key_body = text.split("function renderKey(view)")[1][:600]
    expect(
        "draft" not in key_body,
        "the draft is not part of the render key",
    )


def test_the_card_is_accessible() -> None:
    """Touch targets, labels and the announced verdict (AP50)."""
    text = module_text()
    expect("min-height: 44px" in text, "the touch targets are 44px tall")
    expect('inputmode="numeric"' in text, "the answer field is a numeric field")
    expect('aria-label="' in text, "the fields are labelled")
    expect('role="status"' in text, "the verdict is announced")
    expect('aria-live="polite"' in text, "the verdict is announced politely")
    expect('autocomplete="off"' in text, "the fields do not autofill")


def test_the_pin_is_stored_under_the_configured_child() -> None:
    """The unlock is written and read under the same key (AP50)."""
    text = module_text()
    expect("function pinKey(config)" in text, "the key is a function of the configuration")
    expect("`lerntausch-pin-${scope}`" in text, "the key names the configured child")
    expect(
        "lerntausch-pin-${this._childId" not in text,
        "the guessed child may not be part of the key",
    )


def test_the_picker_description_follows_the_language() -> None:
    """The picker entry is not hard-wired English (AP50)."""
    text = module_text()
    expect("pickerDescription" in text, "the description follows the language")
    expect(
        "description: pickerDescription(navigator.language)" in text,
        "the picker asks for the description of the browser's language",
    )
    expect(
        "de: \"Status, Klasse, Schulart und die offene Aufgabe eines LernTausch-Kindes\"" in text,
        "the German description is built in",
    )


def test_the_card_asks_home_assistant_for_its_translations() -> None:
    """The card strings come from the backend translations of the integration (AP52)."""
    text = module_text()
    expect("loadBackendTranslation" in text, "the card uses the core translation API")
    expect("loadCardStrings" in text, "the card loads its strings through it")
    # The category is the second level of the translation file; the core
    # backend reads it as ``component_strings.get(category)``
    # (homeassistant/helpers/translation.py) and flattens the block to
    # ``component.<domain>.<category>.<block>.options.<name>``.
    expect('CARD_CATEGORY = "selector"' in text, "the category is the selector block")
    expect('CARD_DOMAIN = "lerntausch"' in text, "the domain is the integration")
    expect('CARD_BLOCK = "card"' in text, "the block of the category is the card")
    expect(
        "component.${CARD_DOMAIN}.${CARD_CATEGORY}.${CARD_BLOCK}.options.${name}" in text,
        "the key of a string is built from the domain, the category and the block",
    )


def test_the_card_falls_back_while_the_translations_are_loading() -> None:
    """The load is asynchronous: the fallback answers until it has arrived (AP52)."""
    text = module_text()
    expect(
        "loadBackendTranslation" in text and "await load(" in text,
        "the card waits for the promise of the core API",
    )
    expect(
        "this._overrides = overrides" in text,
        "the loaded strings are kept for the next render",
    )
    expect(
        "stringsFor(this._language(), this._strings.overrides)" in text,
        "the render uses the loaded strings over the fallback",
    )


def test_the_backend_translations_carry_the_card_strings() -> None:
    """The card strings live in the backend translations of the integration (AP52)."""
    for language in ("en", "de"):
        path = (
            Path(__file__).parents[2]
            / "custom_components"
            / DOMAIN
            / "translations"
            / f"{language}.json"
        )
        data = json.loads(path.read_text(encoding="utf-8"))
        options = data.get("selector", {}).get("card", {}).get("options")
        expect(isinstance(options, dict), f"{language} carries the card options")
        expect(len(options) > 0, f"{language} carries the card options")
        for key in ("offer", "submit", "answer", "no_child", "school_type"):
            expect(key in options, f"{language} translates {key}")
        for phase in ("idle", "offered", "answered", "unlocked", "graded", "locked_out", "expired"):
            expect(f"phases_{phase}" in options, f"{language} translates the phase {phase}")
        # The core schema accepts translation keys only in lower case
        # (``RE_TRANSLATION_KEY`` in script/hassfest/translations.py).
        for key in options:
            expect(
                key == key.lower() and " " not in key,
                f"{language} has a valid translation key: {key}",
            )


def test_both_languages_translate_the_same_card_strings() -> None:
    """A string that exists in one language exists in the other (AP52)."""
    root = Path(__file__).parents[2] / "custom_components" / DOMAIN / "translations"
    english = json.loads((root / "en.json").read_text(encoding="utf-8"))
    german = json.loads((root / "de.json").read_text(encoding="utf-8"))
    en_options = english["selector"]["card"]["options"]
    de_options = german["selector"]["card"]["options"]
    expect(
        set(en_options) == set(de_options),
        "both languages translate the same card strings",
    )
    # A few strings are the same in both languages by nature ("PIN" is an
    # abbreviation); the rest has to differ -- otherwise the German file is
    # a copy of the English one and nobody translated anything.
    identical = {"pin"}
    for key, value in en_options.items():
        if key in identical:
            continue
        expect(value != de_options[key], f"the string {key} is really translated")


def test_the_card_reads_nothing_while_the_pin_gate_is_closed() -> None:
    """
    The PIN gate hides the data, not only the rendering (AP41).

    Before, the card subscribed and read the state in any case and the gate only
    hid the result -- a child with the dashboard open saw everything in the
    developer tools. The card now reads nothing until the gate is open.
    """
    text = (
        Path(__file__).parents[2]
        / "custom_components"
        / DOMAIN
        / "frontend"
        / "lerntausch-cards.js"
    ).read_text()
    expect("pinUnlocked" in text, "the card asks the gate before it reads")


def test_module_registers_the_card_feature() -> None:
    """The built module offers the card feature of AP21."""
    text = module_text()
    expect(
        'var FEATURE_TYPE = "lerntausch-progress"' in text,
        "the feature type is built in",
    )
    expect(
        "customElements.define(FEATURE_TYPE, LernTauschProgressFeature)" in text,
        "the feature element is defined",
    )
    expect(
        "browserWindow.customCardFeatures" in text,
        "the feature picker entry is registered",
    )
    expect("isSupported: isProgressSupported" in text, "the feature says where it works")

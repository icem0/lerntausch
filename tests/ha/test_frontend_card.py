"""
Contract tests for the built dashboard module (AP19/AP89-AP92).

The JavaScript is never executed in this environment (``docs/WORKINGPLAN.md`` §7),
so these tests pin the parts of the build artifact the integration and the
dashboard depend on: the elements, the picker/editor hooks, the single
subscription and the WebSocket commands. The version check is the one that
catches the classic mistake of bumping ``const.FRONTEND_VERSION`` without
rebuilding ``lerntausch-cards.js`` -- the module URL's ``?v=`` handle would
then point at a stale file.

Since **AP90/AP91** the dashboard has **two** cards: the card of the child and
the card of the parent. The old type (``custom:lerntausch-cards``) stays
registered as an alias, so a dashboard that was written by hand keeps working
(**AP92**).

The **class** (Jahrgangsstufe) and the **school type** of a child are part of
that contract (AP24): the card renders both. Since AP35 (F9) they no longer
come from the entity attribute -- an entity attribute is visible to every
browser user, so a sibling would read the class of the other child -- but from
the rights-filtered WebSocket view (``ws_payload_filter.child_status_view``).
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
    """The file is a browser module that registers the custom elements."""
    text = module_text()
    expect('CHILD_CARD_TYPE = "lerntausch-child-card"' in text, "the child card is built in")
    expect('PARENT_CARD_TYPE = "lerntausch-parent-card"' in text, "the parent card is built in")
    expect(
        "customElements.define(CHILD_CARD_TYPE, LernTauschChildCard)" in text,
        "the child card is defined",
    )
    expect(
        "customElements.define(PARENT_CARD_TYPE, LernTauschParentCard)" in text,
        "the parent card is defined",
    )
    expect("browserWindow.customCards" in text, "the picker entry is registered")


def test_the_old_card_stays_registered_as_an_alias() -> None:
    """A dashboard that was written by hand keeps working (AP92)."""
    text = module_text()
    expect('CARD_TYPE = "lerntausch-cards"' in text, "the old type is built in")
    expect(
        "customElements.define(CARD_TYPE, LernTauschLegacyCard)" in text,
        "the old type is an alias of the child card",
    )


def test_module_version_matches_the_integration() -> None:
    """The cache-busting version of the file is the release version."""
    expect(
        f'MODULE_VERSION = "{FRONTEND_VERSION}"' in module_text(),
        "rebuild the frontend after bumping FRONTEND_VERSION",
    )


def test_the_cards_expose_picker_and_editor_hooks() -> None:
    """The dashboard can suggest a child and render a visual editor."""
    text = module_text()
    expect("static getConfigForm()" in text, "getConfigForm is part of the card")
    expect("parentCardForm" in text, "the parent card has its own form")
    # The child card lists the children by name, which a static form cannot do.
    expect("static getConfigElement()" in text, "the child card has its own editor")
    expect("lerntausch-child-card-editor" in text, "the editor element is registered")
    expect("static getStubConfig(" in text, "a new child card starts with the only child")


def test_the_cards_subscribe_once_and_use_the_ws_commands() -> None:
    """One subscription, and state changes go through the integration commands."""
    text = module_text()
    expect(text.count("subscribeMessage(") == 1, "one subscribeMessage call")
    expect("lerntausch/subscribe_state" in text, "the event stream is subscribed")
    expect("lerntausch/get_dashboard" in text, "the document is read once")
    expect("lerntausch/offer_challenge" in text, "offers use the WS command")
    expect("lerntausch/submit_answer" in text, "answers use the WS command")
    expect("lerntausch/approve_answer" in text, "the decisions use the WS command")
    expect("lerntausch/deny_answer" in text, "and the refusals too")


def test_the_card_does_not_read_task_answers_from_entities() -> None:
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
    expect('class: "Klasse"' in text, "the German class label is built in")
    expect('class: "Class"' in text, "the English class label is built in")
    expect('schoolType: "Schulart"' in text, "the German school-type label is built in")
    expect('schoolType: "School type"' in text, "the English school-type label is built in")
    expect("function schoolTypeLabel(" in text, "the label helper is built in")


def test_the_card_translates_the_school_type_keys() -> None:
    """The four school types are mapped to the names the user reads."""
    text = module_text()
    for key, german, english in (
        ("grundschule", "Grundschule", "Primary school"),
        ("mittelschule", "Mittelschule", "Secondary school"),
        ("realschule", "Realschule", "Realschule"),
        ("gymnasium", "Gymnasium", "Gymnasium"),
    ):
        expect(
            f'{key}: {{ de: "{german}", en: "{english}" }}' in text,
            f"{key} resolves to {german} and {english}",
        )


def test_the_card_never_shows_a_vocabulary_answer() -> None:
    """The vocabulary answer is the answer -- it may not travel to the card."""
    text = module_text()
    for forbidden in ('payload["word"]', "payload.word", 'payload["answers"]'):
        expect(forbidden not in text, f"the card must not read {forbidden}")


def test_the_card_offers_a_dropdown_of_the_own_sensors() -> None:
    """The child is chosen by name from the integration's status sensors (AP48)."""
    text = module_text()
    expect("function childChoices(" in text, "the editor lists the children by name")
    expect('data-field="child_entity"' in text, "the list writes child_entity")
    expect(
        'name: "child_id", required: true, selector: { text: {} }' not in text,
        "no typed child id any more",
    )


def test_the_card_resolves_the_child_of_the_picked_sensor() -> None:
    """The sensor is mapped to the child id the card needs (AP48)."""
    text = module_text()
    expect("childIdOfEntity" in text, "the entity registry names the child")
    expect(
        "hass.devices[status.device_id]" not in text,
        "the resolution does not start at the device registry any more",
    )


def test_the_card_keeps_the_answer_field_usable() -> None:
    """The render does not throw away the cursor of the child (AP50)."""
    text = module_text()
    # The card is a Lit element (AP89): the render is reactive, so the field
    # keeps its focus without a hand-written "render key".
    expect("LernTauschElement = class extends" in text, "the base element is a class")
    expect(
        "LernTauschChildCard = class extends LernTauschElement" in text,
        "the card is built on it",
    )
    expect("LernTauschElement = class extends i4" in text, "the base element is Lit")
    expect(
        "await card.updateComplete" not in text,
        "the card does not wait for its own render by hand",
    )


def test_the_card_is_accessible() -> None:
    """Touch targets, labels and the announced verdict (AP50)."""
    text = module_text()
    expect("min-height: var(--lt-touch)" in text, "the touch targets are 48px tall")
    expect('inputmode="numeric"' in text, "the answer field is a numeric field")
    expect("aria-label=" in text, "the fields are labelled")
    expect('role="status"' in text, "the verdict is announced")
    expect('aria-live="polite"' in text, "the verdict is announced politely")
    expect('autocomplete="off"' in text, "the fields do not autofill")


def test_the_pin_is_stored_under_the_configured_child() -> None:
    """The unlock is written and read under the same key (AP50)."""
    text = module_text()
    expect("function pinKey(config)" in text, "the key is a function of the configuration")
    expect("`lerntausch-pin-${scope}`" in text, "the key names the configured child")


def test_the_picker_description_follows_the_language() -> None:
    """The picker entry is not hard-wired English (AP50)."""
    text = module_text()
    expect("pickerDescription" in text, "the description follows the language")
    expect(
        "Level, Punkte, Serie und die offene Aufgabe eines LernTausch-Kindes" in text,
        "the German description is built in",
    )
    expect(
        "LernTausch \\u2013 Eltern" in text,
        "the parent card is in the picker too",
    )


def test_the_card_asks_home_assistant_for_its_translations() -> None:
    """The card strings come from the backend translations of the integration (AP52)."""
    text = module_text()
    expect("loadBackendTranslation" in text, "the card uses the core translation API")
    expect("loadDashboardText" in text, "the card loads its strings through it")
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
        for key in ("offer", "submit", "answer", "no_challenge", "school_type"):
            expect(key in options, f"{language} translates {key}")
        for phase in (
            "idle",
            "offered",
            "answered",
            "unlocked",
            "graded",
            "locked_out",
            "expired",
            "awaiting_approval",
            "denied",
        ):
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
    identical = {"pin", "level"}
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
    text = module_text()
    expect("pinUnlocked" in text, "the card asks the gate before it reads")


def test_the_module_keeps_the_picker_clean() -> None:
    """
    The picker shows only the cards of the current build (AP97).

    A module of an older release can be in the browser at the same time: the
    assets are copied into a snapshot once per process
    (``custom_components/lerntausch/frontend_resources.py``), so an update
    without a restart keeps serving the old build. Its card of the past would
    then sit in the picker next to the two current ones -- and the user cannot
    tell which of the many entries to use.
    """
    text = module_text()
    expect("upsertEntry(" in text, "an entry of the same type is replaced")
    expect("pruneEntries(" in text, "the entries of the past are removed")
    expect("defineOnce(" in text, "an element is defined only once")
    expect(
        "customElements.define(CHILD_CARD_TYPE, LernTauschChildCard)" in text,
        "the child card is still defined",
    )


def test_module_registers_the_card_feature() -> None:
    """The built module offers the card feature of AP21."""
    text = module_text()
    expect(
        'FEATURE_TYPE = "lerntausch-progress"' in text,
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


def test_the_module_bundles_lit() -> None:
    """
    The browser loads one module from the integration's folder -- it cannot fetch npm.

    ``lit`` is a runtime dependency of the package, but the built module has to
    carry it: Home Assistant serves the file ``/lerntausch/frontend/...`` and
    nothing else. A module that imports ``lit`` would fail in the browser with
    a bare "Failed to resolve module specifier".
    """
    text = module_text()
    expect('from "lit"' not in text, "the module does not import lit")
    expect('require("lit")' not in text, "and does not require it either")
    expect("litElement" in text or "ReactiveElement" in text, "lit is bundled")


def test_the_module_carries_the_gamification() -> None:
    """The cards show the points, the level, the streak and the badges (AP87/AP90)."""
    text = module_text()
    for marker in ("level", "points", "day_streak", "badges"):
        expect(marker in text, f"the card shows {marker}")
    # The icons of the badges come from the backend (the document names them),
    # so the frontend does not know any of them.
    expect('"badges"' in text, "the card reads the badges of the document")

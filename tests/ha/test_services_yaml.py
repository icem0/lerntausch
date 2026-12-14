"""
Tests for the declarative action menu: ``services.yaml``, ``icons.json``, translations/*.

AP10 shipped the *handlers* and the schemas that validate a call; AP16 ships the
menu the Home Assistant actions UI offers above them and pins that the two cannot
drift apart: :data:`ACTION_FIELDS` in ``services.py`` is the single map both
halves are checked against. Neither ``probatio`` nor ``voluptuous`` is installed
here, so hassfest cannot run (rule 3 of ``docs/WORKINGPLAN.md`` 5); instead this
file reads the YAML literally -- the way hassfest's ``load_yaml_dict`` does -- and
asserts its shape against the facts in ``docs/config_ui.md`` 2.3 and 2.4, which
were verified against core's ``script/hassfest/services.py`` and
``helpers/selector.py``:

* service names are ``cv.slug`` (no dotted names) and are exactly the registered
  ones; ``service_type``/``write_sample``/``language``/``icon`` are not in the
  schema at all,
* a collapsible section is a sibling of ``fields`` holding ``collapsed`` +
  ``fields``, and ``unique_field_validator`` keeps section and field names apart,
* ``target`` is ``TargetSelector.CONFIG_SCHEMA`` and hassfest rejects a ``device``
  filter inside it ("Services do not support device filters on target, use a
  device selector instead") -> entity filters only, naming our own integration,
* a field-level ``filter`` (singular) filters *entity-valued* fields and is only
  legal next to a ``target`` -> none of our id/number fields uses one,
* every selector is one registered type whose config keys that type's
  ``CONFIG_SCHEMA`` accepts, a number's ``mode`` is ``box``/``slider``,
* the names and descriptions of the menu live in ``translations/{en,de}.json``
  under ``services`` and its icons in ``icons.json`` (Q9).

The last test pins the other half of (Q1) in ``docs/WORKINGPLAN.md`` 7: core
merges a resolved target into the call data (``ServiceRegistry.async_call`` does
``service_data.update(target)``, core ``core.py``), so the schemas in
``services.py`` must tolerate :data:`TARGET_KEYS` on top of what the user filled
in -- and must still act on the entry ``config_entry_id`` named.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import yaml
from homeassistant import HomeAssistant

from custom_components.lerntausch import const
from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    PARENT_SUBENTRY_TYPE,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Child,
    State,
)
from custom_components.lerntausch.services import (
    ACTION_FIELDS,
    SERVICE_NAMES,
    TARGET_KEYS,
    register_services,
)
from custom_components.lerntausch.storage import async_save_state

PACKAGE_DIR = Path(const.__file__).parent
T0 = "2026-12-03T16:00:00"

# helpers/selector.py: the keys of each selector's CONFIG_SCHEMA, plus the one
# key of BaseSelectorConfig.
SELECTOR_KEYS: dict[str, set[str]] = {
    "text": {"multiline", "prefix", "suffix", "type", "autocomplete", "multiple", "read_only"},
    "number": {"min", "max", "step", "unit_of_measurement", "mode", "read_only"},
    # helpers/selector.py: SelectSelectorConfig plus BaseSelectorConfig's one key.
    "select": {
        "options",
        "multiple",
        "custom_value",
        "mode",
        "translation_key",
        "sort",
        "read_only",
    },
    "config_entry": {"integration", "read_only"},
    "user": set(),
    # helpers/selector.py: BooleanSelectorConfig has only BaseSelectorConfig's key.
    "boolean": {"read_only"},
    "entity": {
        "exclude_entities",
        "include_entities",
        "multiple",
        "reorder",
        "filter",
        "integration",
        "domain",
        "device_class",
        "supported_features",
        "unit_of_measurement",
        "read_only",
    },
}
NUMBER_MODES = frozenset({"box", "slider"})
SELECT_MODES = frozenset({"list", "dropdown"})
# ENTITY_FILTER_SELECTOR_CONFIG_SCHEMA and TargetSelector.CONFIG_SCHEMA.
ENTITY_FILTER_KEYS = frozenset(
    {"integration", "domain", "device_class", "supported_features", "unit_of_measurement"}
)
TARGET_SLOTS = frozenset({"entity", "device", "primary_entities_only"})
# What the schemas in services.py ask for (``_require``) and hide (``advanced``).
REQUIRED_FIELDS: dict[str, set[str]] = {
    "lerntausch_offer_challenge": {"child_id"},
    "lerntausch_submit_answer": {"challenge_id", "answer"},
    "lerntausch_set_child_grade": {"child_id", "grade"},
    "lerntausch_reset_lockout": {"child_id"},
    "lerntausch_repair_state": set(),
    "lerntausch_link_child": {"child_id", "ha_user_id"},
    # **AP57**: every filter is optional -- an import without one is the whole
    # catalog -- and only the entry picker is hidden as an expert knob.
    "lerntausch_import_catalog_tasks": set(),
    # **AP59**: the parent names the waiting challenge; the entry picker is the
    # only expert knob.
    "lerntausch_approve_answer": {"challenge_id"},
    "lerntausch_deny_answer": {"challenge_id"},
    # **AP61**: the request names the child and the privilege; the reason is
    # the only free text of the contract and is optional.
    "request_reward": {"child_id", "privilege"},
    # **AP22**: the export names the form of the document it returns; the
    # import names the document itself. The entry picker is the expert knob.
    "lerntausch_export_config": set(),
    "lerntausch_import_config": {"document"},
    "lerntausch_export_tasks": set(),
    "lerntausch_import_tasks": {"document"},
}
ADVANCED_FIELDS: dict[str, set[str]] = {
    "lerntausch_offer_challenge": {"config_entry_id", "now", "seed"},
    "lerntausch_submit_answer": {"config_entry_id", "now"},
    "lerntausch_set_child_grade": {"config_entry_id"},
    "lerntausch_reset_lockout": {"config_entry_id"},
    "lerntausch_repair_state": {"config_entry_id"},
    "lerntausch_link_child": {"config_entry_id"},
    "lerntausch_import_catalog_tasks": {"config_entry_id"},
    "lerntausch_approve_answer": {"config_entry_id"},
    "lerntausch_deny_answer": {"config_entry_id"},
    "request_reward": {"config_entry_id"},
    "lerntausch_export_config": {"config_entry_id"},
    "lerntausch_import_config": {"config_entry_id"},
    "lerntausch_export_tasks": {"config_entry_id"},
    "lerntausch_import_tasks": {"config_entry_id"},
}


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def menu() -> dict[str, dict[str, object]]:
    """Parse ``services.yaml`` literally, the way hassfest's ``load_yaml_dict`` does."""
    return yaml.safe_load((PACKAGE_DIR / "services.yaml").read_text())


def language(name: str) -> dict[str, object]:
    """Return one ``translations/<lang>.json`` document."""
    return json.loads((PACKAGE_DIR / "translations" / f"{name}.json").read_text())


def plain_fields(fields: dict[str, object]) -> dict[str, dict[str, object]]:
    """Return the entries that are fields, i.e. carry no nested ``fields``."""
    return {
        name: body
        for name, body in fields.items()
        if not (isinstance(body, dict) and "fields" in body)
    }


def nested_sections(fields: dict[str, object]) -> dict[str, dict[str, object]]:
    """Return the entries that are collapsible sections, i.e. carry nested fields."""
    return {
        name: body
        for name, body in fields.items()
        if isinstance(body, dict) and "fields" in body
    }


def all_fields(service: dict[str, object]) -> dict[str, dict[str, object]]:
    """Return every field of one service, including the ones a section holds."""
    fields = service["fields"]
    flat = dict(plain_fields(fields))
    for section in nested_sections(fields).values():
        flat.update(plain_fields(section["fields"]))
    return flat


# --- services.yaml against services.py ---------------------------------------


def test_yaml_names_exactly_the_registered_services() -> None:
    """One menu block per registered service, each name a ``cv.slug``."""
    expect(set(menu()) == set(SERVICE_NAMES), "same services as services.py")
    for name in menu():
        expect(name == name.lower() and "." not in name, f"{name} is a slug")


def test_yaml_fields_match_the_handler_schemas() -> None:
    """Every menu offers exactly the fields its handler's schema reads."""
    for name, service in menu().items():
        expected = set(ACTION_FIELDS[name])
        expect(set(all_fields(service)) == expected, f"{name} matches ACTION_FIELDS")


def test_field_and_section_names_stay_apart() -> None:
    """Hassfest's ``unique_field_validator``: one name per service, sections included."""
    for name, service in menu().items():
        declared = service["fields"]
        expect(isinstance(declared, dict) and bool(declared), f"{name} declares fields")
        expect(
            len({*plain_fields(declared), *nested_sections(declared)}) == len(declared),
            f"{name} has unique field and section names",
        )
        for section in nested_sections(declared).values():
            inner = set(plain_fields(section["fields"]))
            expect(inner.isdisjoint(plain_fields(declared)), "a section shadows no field")


def test_one_collapsible_section_carries_the_expert_knobs() -> None:
    """``offer_challenge`` folds its run knobs; the other services stay flat."""
    for name, service in menu().items():
        sections = nested_sections(service["fields"])
        if name != "lerntausch_offer_challenge":
            expect(sections == {}, f"{name} stays flat")
            continue
        expect(set(sections) == {"section_challenge_run"}, "exactly one section")
        run = sections["section_challenge_run"]
        expect(run["collapsed"] is True, "it is collapsed")
        expect(set(plain_fields(run["fields"])) == {"now", "seed"}, "the section's fields")


def test_target_uses_entity_filters_only() -> None:
    """``target`` holds entity filters of our own integration; no ``device`` filter."""
    targeted = {name for name, service in menu().items() if "target" in service}
    expect(
        targeted
        == set(SERVICE_NAMES)
        - {
            "lerntausch_repair_state",
            "lerntausch_link_child",
            "lerntausch_import_catalog_tasks",
            "lerntausch_approve_answer",
            "lerntausch_deny_answer",
            # **AP22**: the configuration document addresses the entry, not a
            # child -- there is no entity of the entry to point at.
            "lerntausch_export_config",
            "lerntausch_import_config",
            # **AP81**: the task document addresses the entry as well.
            "lerntausch_export_tasks",
            "lerntausch_import_tasks",
        },
        "the child-addressing services are targeted, the others are not",
    )
    for name, service in menu().items():
        if "target" not in service:
            bodies = all_fields(service).values()
            expect(all("filter" not in body for body in bodies), f"{name} declares no filter")
            continue
        target = service["target"]
        expect(isinstance(target, dict), "target is a mapping")
        expect(set(target) <= TARGET_SLOTS, "only target slots")
        expect("device" not in target, "hassfest rejects a device filter on a target")
        filters = target["entity"]
        expect(isinstance(filters, list) and bool(filters), "at least one entity filter")
        for one in filters:
            expect(isinstance(one, dict), "an entity filter is a mapping")
            expect(set(one) <= ENTITY_FILTER_KEYS, "entity filter keys are core's")
            expect(one.get("integration") == DOMAIN, "only our own entities")


def test_selectors_are_registered_with_legal_config() -> None:
    """Every field's selector is a registered type with keys core accepts."""
    used: set[str] = set()
    for service in menu().values():
        for body in all_fields(service).values():
            selector = body["selector"]
            expect(isinstance(selector, dict) and len(selector) == 1, "one selector type")
            kind, config = next(iter(selector.items()))
            expect(isinstance(config, dict), "its config is a mapping")
            expect(kind in SELECTOR_KEYS, f"{kind} is a registered selector")
            expect(set(config) <= SELECTOR_KEYS[kind], f"{kind} config keys are core's")
            used.add(kind)
            if kind == "number":
                expect({"min", "max"} <= set(config), "a number selector is bounded")
                expect(str(config.get("mode")) in NUMBER_MODES, "box or slider")
            if kind == "select":
                # **AP57**: the filters of the catalog import name *categories*, so
                # they are static dropdowns of the catalog's own keys -- never a
                # task id (Q12: no free text for references).
                options = config.get("options")
                expect(isinstance(options, list) and bool(options), "a select names options")
                expect(
                    str(config.get("mode")) in SELECT_MODES,
                    "a select is a list or a dropdown",
                )
                # Q9: the labels of the options live in the language files only, and
                # core resolves a select's option under ``selector.<key>.options``.
                translated_key = config.get("translation_key")
                expect(isinstance(translated_key, str), "a select names a translation key")
                for name in ("en", "de"):
                    labels = language(name)["selector"][translated_key]["options"]
                    expect(
                        set(labels) == set(options),
                        "every option of the dropdown is labelled in both languages",
                    )
            if kind == "entity":
                # The child dropdown names our own status sensors, so the user
                # picks "Anna" instead of typing her child id.
                filters = config.get("filter")
                expect(isinstance(filters, list) and bool(filters), "an entity filter list")
                for one in filters:
                    expect(set(one) <= ENTITY_FILTER_KEYS, "entity filter keys are core's")
                    expect(one.get("integration") == DOMAIN, "only our own entities")
                    expect(one.get("domain") == "sensor", "our status sensors")
    expect(
        used == {"text", "number", "config_entry", "entity", "select", "boolean"},
        "the menu uses selector types",
    )


def test_required_and_advanced_flags_match_the_handlers() -> None:
    """``required``/``advanced`` say exactly what the schemas in services.py do."""
    for name, service in menu().items():
        fields = all_fields(service)
        required = {key for key, body in fields.items() if body.get("required") is True}
        expect(required == REQUIRED_FIELDS[name], f"{name} requires what the handler requires")
        advanced = {key for key, body in fields.items() if body.get("advanced") is True}
        expect(advanced == ADVANCED_FIELDS[name], f"{name} marks the expert knobs advanced")


# --- icons.json and the language files ---------------------------------------


def test_icons_json_names_every_service() -> None:
    """One Material icon per action, and nothing else in ``icons.json``."""
    icons = json.loads((PACKAGE_DIR / "icons.json").read_text())
    expect(set(icons) == {"services"}, "only the services block")
    services = icons["services"]
    expect(set(services) == set(SERVICE_NAMES), "one icon per service")
    expect(all(str(icon).startswith("mdi:") for icon in services.values()), "Material icons")


def test_names_and_descriptions_live_in_the_language_files() -> None:
    """Q9: the menu's strings are in ``translations/*``, per field and section."""
    for name in ("en", "de"):
        translated = language(name)["services"]
        expect(set(translated) == set(menu()), "one block per service")
        for service_name, service in menu().items():
            block = translated[service_name]
            expect(isinstance(block.get("name"), str), f"{service_name} is named")
            expect(isinstance(block.get("description"), str), f"{service_name} is described")
            fields = all_fields(service)
            expect(
                set(block["fields"]) == set(fields),
                "every field of the menu is translated up top",
            )
            for field in block["fields"].values():
                expect(isinstance(field.get("name"), str), "a field has a name")
                expect(isinstance(field.get("description"), str), "a field is described")
            sections = nested_sections(service["fields"])
            expect(set(block.get("sections", {})) == set(sections), "the sections match")
            for section_name, section in sections.items():
                labels = block["sections"][section_name]
                expect(isinstance(labels.get("name"), str), f"section {section_name} is named")
                expect(
                    isinstance(labels.get("description"), str),
                    f"section {section_name} is described",
                )
                # hassfest keeps `sections` as {name, description} only; the section's
                # own fields are translated up top, together with the service's.
                expect("fields" not in labels, "a section names only; its fields live up top")
                for field_name in plain_fields(section["fields"]):
                    expect(
                        field_name in block["fields"],
                        f"section field {field_name} is translated up top",
                    )


def test_every_subentry_type_is_translated() -> None:
    """Every subentry flow has a block: the three of AP15/AP16, parent, reward, mapping."""
    supported = {
        CHILD_SUBENTRY_TYPE,
        CHOREOPS_REWARD_SUBENTRY_TYPE,
        CHOREOPS_SUBENTRY_TYPE,
        PARENT_SUBENTRY_TYPE,
        REWARD_SUBENTRY_TYPE,
        TASK_SUBENTRY_TYPE,
        RULE_SUBENTRY_TYPE,
    }
    for name in ("en", "de"):
        subentries = language(name)["config_subentries"]
        expect(
            set(subentries) == supported,
            "child, choreops_link, choreops_reward, parent, reward, task and rule",
        )
        for kind in supported:
            block = subentries[kind]
            expect(isinstance(block.get("entry_type"), str), f"{kind} has an entry type")
            expect(set(block["initiate_flow"]) == {"user", "reconfigure"}, f"{kind} has flows")
            expect(set(block["step"]) == {"user", "reconfigure"}, f"{kind} has both steps")
            # Die Fehler-Keys (AP43) gehoeren zum Block: das Frontend loest
            # sie unter config_subentries.<typ>.error.<key> auf.
            expect(isinstance(block.get("error"), dict), f"{kind} has error keys")
            expect(bool(block["error"]), f"{kind} names its rejections")
            for step in block["step"].values():
                expect(isinstance(step.get("title"), str), f"{kind} step is titled")
                expect(isinstance(step.get("data"), dict), f"{kind} step labels its fields")
        for key in ("task", "rule"):
            data = subentries[key]["step"]["user"]["data"]
            expect(f"{key}_id" in data, f"a {key} subentry can name its id")
        task_data = subentries["task"]["step"]["user"]["data"]
        expect(
            {"kind", "question", "target"} <= set(task_data),
            "a task form names its kind, question and answer",
        )
        rule_data = subentries["rule"]["step"]["user"]["data"]
        expect({"privilege", "task_ids"} <= set(rule_data), "a rule names its privilege and tasks")
        reward_data = subentries["reward"]["step"]["user"]["data"]
        expect(
            {"privilege", "entity_id", "action"} <= set(reward_data),
            "a reward names its privilege, entity and action",
        )


# --- the target core merges into call data -----------------------------------


def test_resolved_target_keys_are_tolerated() -> None:
    """Core's target keys come along; the call still acts on the named entry."""
    hass = HomeAssistant()
    stored = State(children=(Child(child_id="c1", name="Ada", grade=3),))
    asyncio.run(async_save_state(hass, stored))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    register_services(hass)
    merged = dict.fromkeys(TARGET_KEYS, ["unresolved"])
    call_data = {"child_id": "c1", "now": T0, "config_entry_id": " eid ", **merged}
    challenge_id = asyncio.run(hass.services.async_call(DOMAIN, SERVICE_NAMES[0], call_data))
    expect(isinstance(challenge_id, str), "the call still works")
    expect(
        any(challenge.challenge_id == challenge_id for challenge in coordinator.state.challenges),
        "the entry config_entry_id named got the challenge",
    )

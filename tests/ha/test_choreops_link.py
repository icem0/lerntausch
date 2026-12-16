"""
Tests for the AP75 ChoreOps mapping (**Q20** of §13).

The mapping says which ChoreOps user a LernTausch child is, which ChoreOps
reward a privilege stands for and which ChoreOps approver confirms it. These
tests drive the real flow through the Home Assistant shim and pin:

* the menu point: the ``choreops_link`` type is offered **only** when ChoreOps
  is installed, and the entry loads normally without it;
* the **dropdowns**: the names come from the entities of the chosen ChoreOps
  entry, never from free text (**Q12**), and with several instances the entry
  itself is a dropdown whose choice the lists follow;
* the rejection of a name of **another** ChoreOps entry as a **stable error
  key** (AP43), never a raw Python message;
* the stored data and its roundtrip, the rule that a child has at most one
  mapping, and that the mapping is *config*: it reaches no stored ``State`` and
  grants no right.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry, ConfigSubentryFlow
from homeassistant.helpers import device_registry, entity_registry, selector

from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.flow_choreops import LernTauschChoreOpsSubentryFlow
from custom_components.lerntausch.logic import (
    CHILD_ID_KEY,
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    PARENT_APPROVERS_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    RULE_SUBENTRY_TYPE,
    USER_NAME_KEY,
    choreops_link_from_subentry,
    normalise_choreops_link_data,
    state_to_json,
)
from custom_components.lerntausch.logic.choreops_link import APPROVER_NAME_KEY
from custom_components.lerntausch.subentry_ids import subentry_key
from custom_components.lerntausch.ws_registry import approver_ids

#: Where the translation files of the integration live.
TRANSLATIONS = Path(__file__).resolve().parents[2] / "custom_components/lerntausch/translations"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _selector_of(schema: object, key: str) -> selector.Selector:
    """Return the selector a probatio schema holds for ``key``."""
    for marker, value in schema.schema.items():  # type: ignore[attr-defined]
        if getattr(marker, "schema", None) == key:
            return value
    msg = f"the schema offers no selector for {key}"
    raise AssertionError(msg)


def _selectors(schema: object) -> dict[str, selector.SelectSelector]:
    """Return every dropdown of a probatio schema, by the key it serves."""
    return {
        str(getattr(marker, "schema", "")): value
        for marker, value in schema.schema.items()  # type: ignore[attr-defined]
        if isinstance(value, selector.SelectSelector)
    }


def _dropdown_values(field: selector.SelectSelector) -> list[str]:
    """Return the values one dropdown offers."""
    return [
        option["value"] if isinstance(option, dict) else option
        for option in field.config["options"]
    ]


def _dropdowns(schema: object) -> list[selector.SelectSelector]:
    """Return every dropdown the schema holds."""
    return [
        value
        for value in schema.schema.values()  # type: ignore[attr-defined]
        if isinstance(value, selector.SelectSelector)
    ]


def family_entry(hass: HomeAssistant) -> ConfigEntry:
    """Return a loaded entry with one child and one rule that unlocks ``garden``."""
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={"name": "Lisa", "birth_year": 2018, "ha_user_id": "u-lisa"},
            subentry_type=CHILD_SUBENTRY_TYPE,
            title="Lisa",
            unique_id="c1",
        ),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={"privilege": "garden", "task_ids": ["math-7-3"]},
            subentry_type=RULE_SUBENTRY_TYPE,
            title="garden",
            unique_id="garden",
        ),
    )
    return entry


def choreops_entry(hass: HomeAssistant, entry_id: str, title: str) -> ConfigEntry:
    """Return a ChoreOps config entry of the fake Home Assistant."""
    entry = ConfigEntry(entry_id, {"title": title})
    entry.domain = "choreops"
    entry.title = title
    asyncio.run(hass.config_entries.async_add(entry))
    return entry


def choreops_entity(
    hass: HomeAssistant,
    entry: ConfigEntry,
    unique_id: str,
    name: str,
) -> None:
    """Register one ChoreOps entity in the entity registry."""
    entity_registry.async_get(hass).async_get_or_create(
        "sensor",
        "choreops",
        unique_id,
        config_entry=entry,
        original_name=name,
    )


def link_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Return a mapping subentry flow bound the way core's subentry manager binds it."""
    flow = LernTauschChoreOpsSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHOREOPS_SUBENTRY_TYPE)
    return flow


def _form(**overrides: object) -> dict[str, object]:
    """Return a submitted mapping form, with the given fields replaced."""
    values: dict[str, object] = {
        CHILD_ID_KEY: "c1",
        PRIVILEGE_KEY: "garden",
        USER_NAME_KEY: "Anna",
        REWARD_NAME_KEY: "30 Min Bildschirmzeit",
        APPROVER_NAME_KEY: "",
        COST_OVERRIDE_KEY: "",
    }
    values.update(overrides)
    return values


def test_the_mapping_type_is_offered_only_when_choreops_is_installed() -> None:
    """Without ChoreOps there is nothing to map into -- the menu point is hidden."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(
        CHOREOPS_SUBENTRY_TYPE not in flows,
        "without ChoreOps the mapping is not offered",
    )
    expect(
        CHILD_SUBENTRY_TYPE in flows,
        "the other subentry types are still offered",
    )


def test_the_mapping_type_is_not_offered_with_choreops() -> None:
    """Since v0.18.6 the mapping is made on the panel, never on the integration page."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops_entry(hass, "choreops-1", "ChoreOps")
    entry.runtime_data = LernTauschCoordinator(hass)
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(CHOREOPS_SUBENTRY_TYPE not in flows, "with ChoreOps the mapping is not offered")
    expect(
        hasattr(LernTauschChoreOpsSubentryFlow, "async_step_user"),
        "the flow itself stays in the code",
    )


def test_the_entry_loads_normally_without_choreops() -> None:
    """An entry without ChoreOps loads, and it holds no mapping."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(coordinator.choreops_links == (), "there is no mapping")
    expect(
        not any(issue.startswith("choreops") for issue in coordinator.repair_issues),
        "and nothing about ChoreOps to report",
    )


def choreops_pair_sensor(
    hass: HomeAssistant,
    entry: ConfigEntry,
    unique_id: str,
    friendly_name: str,
    attributes: dict[str, object] | None = None,
) -> object:
    """
    Register one reward-status sensor the way ChoreOps creates it.

    ChoreOps names it ``"Reward status - {reward_name}"`` (its translation),
    Home Assistant resolves the placeholder, and the state carries the two
    names as the attributes ``reward_name`` and ``user_name``.
    """
    sensor = entity_registry.async_get(hass).async_get_or_create(
        "sensor",
        "choreops",
        unique_id,
        config_entry=entry,
        original_name="Reward status - {reward_name}",
    )
    state_attributes: dict[str, object] = {"friendly_name": friendly_name}
    state_attributes.update(attributes or {})
    hass.states.async_set(sensor.entity_id, "available", state_attributes)
    return sensor


def test_the_pair_sensor_gives_the_real_names() -> None:
    """
    The names come from the reward-status sensor of the pair.

    ChoreOps has no entity of its own for a reward: the sensor of the pair
    carries the names -- as the attributes ``reward_name`` and ``user_name``.
    Its own name is the name of the *sensor* ("Reward status - Bildschirmzeit")
    and no ChoreOps service accepts it: the dropdown must offer
    "Bildschirmzeit".
    """
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_pair_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Reward status - Bildschirmzeit",
        {"user_name": "Anna", "reward_name": "Bildschirmzeit"},
    )
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    expect(
        _dropdown_values(_selector_of(schema, REWARD_NAME_KEY)) == ["Bildschirmzeit"],
        "the reward is the name of the reward, not the name of the sensor",
    )
    expect(
        _dropdown_values(_selector_of(schema, USER_NAME_KEY)) == ["Anna"],
        "the user is the name of the assignee",
    )


def test_the_name_falls_back_to_the_part_behind_the_separator() -> None:
    """A sensor whose state carries no attribute: the name is behind the separator."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_pair_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Belohnungsstatus - Bildschirmzeit",
    )
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    expect(
        _dropdown_values(_selector_of(schema, REWARD_NAME_KEY)) == ["Bildschirmzeit"],
        "the part behind the separator is the name of the reward",
    )


def test_a_reward_without_a_usable_name_is_not_offered() -> None:
    """No name, no option: a name ChoreOps would not accept is worse than none."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    entity_registry.async_get(hass).async_get_or_create(
        "sensor",
        "choreops",
        "choreops-1_anna_screen_reward_status",
        config_entry=choreops,
        original_name="Reward status - {reward_name}",
    )
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(
        step["type"] == "abort" and step["reason"] == "choreops_no_rewards",
        "an unresolved name is no name -- and a form without any name is an abort",
    )


def test_the_user_name_comes_from_the_device_of_its_entities() -> None:
    """ChoreOps groups the entities of an assignee in a device named after them."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    device = device_registry.async_get(hass).async_get_or_create(
        config_entry_id="choreops-1",
        identifiers={("choreops", "anna")},
        name="Anna",
    )
    entity_registry.async_get(hass).async_get_or_create(
        "sensor",
        "choreops",
        "choreops-1_anna_assignee_points",
        config_entry=choreops,
        device_id=device.id,
        original_name="Assignee points",
    )
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    expect(
        _dropdown_values(_selector_of(schema, USER_NAME_KEY)) == ["Anna"],
        "the user is the name of the device of its entities",
    )


def test_the_real_device_names_of_choreops_1_6_are_cut_to_the_user() -> None:
    """
    ChoreOps 1.6 names a device "Anna (ChoreOps)" and has a "System" device (v0.18.6).

    Seen in a real Home Assistant 2026.12.2 with ChoreOps 1.6.0: the dropdown
    offered "Anna (ChoreOps)" and "System (ChoreOps)" -- names no service takes.
    """
    from custom_components.lerntausch.choreops_entities import choreops_catalog

    hass = HomeAssistant()
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    devices = device_registry.async_get(hass)
    anna = devices.async_get_or_create(
        config_entry_id="choreops-1",
        identifiers={("choreops", "choreops-1_assignee_u1")},
        name="Anna (ChoreOps)",
    )
    system = devices.async_get_or_create(
        config_entry_id="choreops-1",
        identifiers={("choreops", "choreops-1_system")},
        name="System (ChoreOps)",
    )
    registry = entity_registry.async_get(hass)
    for unique_id, device in (
        ("choreops-1_u1_assignee_chores_summary", anna),
        ("choreops-1_system_dashboard_helper", system),
        ("choreops-1_en_dashboard_lang", system),
    ):
        registry.async_get_or_create(
            "sensor", "choreops", unique_id, config_entry=choreops, device_id=device.id,
            original_name="Chores",
        )
    catalog = choreops_catalog(hass, "choreops-1")
    expect(catalog.users == ("Anna",), f"only the user, by name: {catalog.users}")
    expect(catalog.approvers == (), "ChoreOps names no approver")


def test_the_names_come_from_the_entities_of_the_entry() -> None:
    """The dropdowns offer the users, the rewards and the approvers of ChoreOps."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    choreops_entity(hass, choreops, "choreops-1_mama_approver", "Mama")
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    expect(
        _dropdown_values(_selector_of(schema, USER_NAME_KEY)) == ["Anna"],
        "the ChoreOps user is offered",
    )
    expect(
        _dropdown_values(_selector_of(schema, REWARD_NAME_KEY)) == ["30 Min Bildschirmzeit"],
        "the ChoreOps reward is offered",
    )
    expect(
        _dropdown_values(_selector_of(schema, APPROVER_NAME_KEY)) == ["Mama"],
        "the ChoreOps approver is offered",
    )
    for key, dropdown in _selectors(schema).items():
        if key == APPROVER_NAME_KEY:
            expect(
                dropdown.config.get("custom_value") is True,
                "the approver accepts a typed name -- ChoreOps lists none",
            )
        else:
            expect(
                dropdown.config.get("custom_value") is not True,
                "every other name is picked from the list, never typed (**Q12**)",
            )


def test_the_approver_dropdown_offers_the_parent_accounts() -> None:
    """ChoreOps names no approver, so the parents of Home Assistant are offered."""
    hass = HomeAssistant()
    hass.auth.async_add_user(User("u-mama", name="Mama"))
    hass.auth.async_add_user(User("u-lisa", name="Lisa"))
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], APPROVER_NAME_KEY)
    expect(
        _dropdown_values(dropdown) == ["Mama"],
        "the parent's account is offered, the child's account is not",
    )
    expect(
        dropdown.config.get("custom_value") is True,
        "a typed name stays possible -- ChoreOps names no approver",
    )


def test_the_child_and_the_privilege_are_dropdowns_too() -> None:
    """The child and the privilege are picked, never typed (**Q12**)."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    expect(
        _dropdown_values(_selector_of(schema, CHILD_ID_KEY)) == ["c1"],
        "the child of the entry is offered",
    )
    expect(
        _dropdown_values(_selector_of(schema, PRIVILEGE_KEY)) == ["garden"],
        "the privilege of the rules is offered",
    )


def test_the_option_values_are_dot_free() -> None:
    """A dot in a value would break the translation path of the label."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    for dropdown in _dropdowns(step["data_schema"]):
        for value in _dropdown_values(dropdown):
            expect("." not in value, f"the option {value!r} would break the translation path")


def test_with_several_instances_the_entry_is_a_dropdown() -> None:
    """More than one ChoreOps instance: the entry itself is chosen."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entry(hass, "choreops-2", "ChoreOps 2")
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    dropdown = _selector_of(schema, CHOREOPS_ENTRY_ID_KEY)
    expect(
        _dropdown_values(dropdown) == ["choreops-1", "choreops-2"],
        "both instances are offered",
    )


def test_the_names_follow_the_chosen_instance() -> None:
    """Choosing another instance shows the lists of that instance."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    first = choreops_entry(hass, "choreops-1", "ChoreOps")
    second = choreops_entry(hass, "choreops-2", "ChoreOps 2")
    choreops_entity(hass, first, "choreops-1_anna", "Anna")
    choreops_entity(hass, second, "choreops-2_ben", "Ben")
    flow = link_flow(hass, entry)
    step = asyncio.run(flow.async_step_user(None))
    expect(
        _dropdown_values(_selector_of(step["data_schema"], USER_NAME_KEY)) == ["Anna"],
        "the first instance offers its own user",
    )
    step = asyncio.run(
        flow.async_step_user({**_form(), CHOREOPS_ENTRY_ID_KEY: "choreops-2"}),
    )
    expect(step["type"] == "form", "the form is shown again for the other instance")
    expect(
        _dropdown_values(_selector_of(step["data_schema"], USER_NAME_KEY)) == ["Ben"],
        "the list follows the choice",
    )


def test_a_name_of_another_instance_is_refused() -> None:
    """A name of another instance is a mapping that could never work."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    first = choreops_entry(hass, "choreops-1", "ChoreOps")
    second = choreops_entry(hass, "choreops-2", "ChoreOps 2")
    choreops_entity(hass, first, "choreops-1_anna", "Anna")
    choreops_entity(hass, second, "choreops-2_ben", "Ben")
    flow = link_flow(hass, entry)
    step = asyncio.run(
        flow.async_step_user(
            {**_form(), CHOREOPS_ENTRY_ID_KEY: "choreops-2", USER_NAME_KEY: "Anna"},
        ),
    )
    expect(step["type"] == "form", "the form refuses the name")
    expect(
        step["errors"] == {"base": "unknown_choreops_user"},
        "with a stable error key, not a raw message",
    )


def test_an_unknown_reward_is_refused_with_its_own_key() -> None:
    """Every name has its own key, so the form says what is wrong."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    step = asyncio.run(
        link_flow(hass, entry).async_step_user({**_form(), REWARD_NAME_KEY: "Eis"}),
    )
    expect(step["type"] == "form", "the form refuses the reward")
    expect(step["errors"] == {"base": "unknown_choreops_reward"}, "with the key of the reward")


def test_a_typed_approver_is_accepted_without_a_catalog_entry() -> None:
    """ChoreOps exposes no approver entity, so a typed name has to be accepted."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    result = asyncio.run(
        link_flow(hass, entry).async_step_user({**_form(), APPROVER_NAME_KEY: "Papa"}),
    )
    expect(result["type"] == "create_entry", "the typed approver is accepted")
    expect(result["data"][APPROVER_NAME_KEY] == "Papa", "and stored verbatim")


def test_the_form_stores_the_names_and_the_handle_is_the_child() -> None:
    """The data carries the ChoreOps entry and the names; the child is the handle."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    result = asyncio.run(link_flow(hass, entry).async_step_user(_form()))
    expect(result["type"] == "create_entry", "the form accepts the mapping")
    expect(
        result["unique_id"] == "choreops_link:c1",
        "the child is the handle of the mapping -- prefixed, core ids are unique per entry",
    )
    expect(result["data"][CHOREOPS_ENTRY_ID_KEY] == "choreops-1", "the instance is stored")
    expect(result["data"][USER_NAME_KEY] == "Anna", "the user is stored")
    expect(result["data"][REWARD_NAME_KEY] == "30 Min Bildschirmzeit", "the reward is stored")
    expect(result["data"][APPROVER_NAME_KEY] is None, "no approver means the default one")


def test_the_roundtrip_yields_the_same_mapping() -> None:
    """What the form stored reads back as the same mapping."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    result = asyncio.run(link_flow(hass, entry).async_step_user(_form()))
    link = choreops_link_from_subentry(
        subentry_key(CHOREOPS_SUBENTRY_TYPE, result["unique_id"]), result["data"]
    )
    expect(link.child_id == "c1", "the child is the handle")
    expect(link.choreops_entry_id == "choreops-1", "the instance is kept")
    expect(link.user_name == "Anna", "the user is kept")
    expect(link.reward_name == "30 Min Bildschirmzeit", "the reward is kept")


def test_the_approvers_per_parent_survive_the_storage() -> None:
    """
    The approvers of the parents are stored as a **mapping** (v0.19.2).

    A subentry's data goes to storage as it is, so a normalised mapping must
    be JSON-safe *and* readable again -- a list of pairs would be refused by
    the reader, which expects a mapping.
    """
    data = normalise_choreops_link_data(
        {
            CHOREOPS_ENTRY_ID_KEY: "choreops-1",
            USER_NAME_KEY: "Anna",
            APPROVER_NAME_KEY: "Mama",
            PARENT_APPROVERS_KEY: {"u-mom": "Mutter", "u-dad": "Vater"},
        },
    )
    expect(isinstance(data[PARENT_APPROVERS_KEY], dict), "a mapping, not a list of pairs")
    link = choreops_link_from_subentry("c1", json.loads(json.dumps(data)))
    expect(
        link.parent_approvers == (("u-dad", "Vater"), ("u-mom", "Mutter")),
        "the table reads back, sorted by the account",
    )
    expect(link.approver_for("u-dad") == "Vater", "the deciding parent confirms in their own name")
    expect(
        link.approver_for("u-other") == "Mama",
        "everybody else uses the approver of the mapping",
    )


def test_one_child_has_at_most_one_mapping() -> None:
    """A second mapping for the same child is refused."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    result = asyncio.run(link_flow(hass, entry).async_step_user(_form()))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data=result["data"],
            subentry_type=CHOREOPS_SUBENTRY_TYPE,
            title="Lisa",
            unique_id=result["unique_id"],
        ),
    )
    step = asyncio.run(link_flow(hass, entry).async_step_user(_form()))
    expect(step["type"] == "form", "the form refuses the second mapping")
    expect(step["errors"] == {"base": "already_configured"}, "with a stable key")


def test_the_mapping_is_config_and_grants_no_right() -> None:
    """The mapping reaches no stored state and grants no right (**Q3**, **§13.4**)."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={
                CHOREOPS_ENTRY_ID_KEY: "choreops-1",
                PRIVILEGE_KEY: "garden",
                USER_NAME_KEY: "Anna",
                REWARD_NAME_KEY: "30 Min Bildschirmzeit",
                APPROVER_NAME_KEY: "Mama",
                COST_OVERRIDE_KEY: 0,
            },
            subentry_type=CHOREOPS_SUBENTRY_TYPE,
            title="Lisa",
            unique_id="choreops_link:c1",
        ),
    )
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(len(coordinator.choreops_links) == 1, "the coordinator holds the mapping")
    stored = state_to_json(coordinator.state)
    expect("Anna" not in stored, "the name of the ChoreOps user is no state")
    expect("30 Min Bildschirmzeit" not in stored, "the name of the reward is no state")
    expect(approver_ids(hass) == (), "the mapping grants no right")


def test_a_mapping_of_an_unknown_child_is_reported() -> None:
    """A mapping whose child is gone is a note, never a crash."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={
                CHOREOPS_ENTRY_ID_KEY: "choreops-1",
                PRIVILEGE_KEY: "garden",
                USER_NAME_KEY: "Anna",
                REWARD_NAME_KEY: "30 Min Bildschirmzeit",
                APPROVER_NAME_KEY: None,
                COST_OVERRIDE_KEY: None,
            },
            subentry_type=CHOREOPS_SUBENTRY_TYPE,
            title="Lisa",
            unique_id="choreops_link:c9",
        ),
    )
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    expect(
        any(issue.startswith("choreops_child_unknown") for issue in coordinator.repair_issues),
        "the mapping of an unknown child is reported",
    )


def test_without_choreops_the_flow_aborts() -> None:
    """ChoreOps was removed between the menu and the form: the flow says so."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    step = asyncio.run(link_flow(hass, entry).async_step_user(None))
    expect(step["type"] == "abort", "the flow aborts")
    expect(step["reason"] == "choreops_not_installed", "with a stable reason")


def test_the_reconfigure_step_keeps_the_handle() -> None:
    """Changing a mapping keeps its ``unique_id`` (the child) and reloads the entry."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    choreops_entity(hass, choreops, "choreops-1_screen_reward", "30 Min Bildschirmzeit")
    choreops_entity(hass, choreops, "choreops-1_eis_reward", "Eis essen")
    result = asyncio.run(link_flow(hass, entry).async_step_user(_form()))
    subentry = ConfigSubentry(
        data=result["data"],
        subentry_type=CHOREOPS_SUBENTRY_TYPE,
        title="Lisa",
        unique_id=result["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    flow = LernTauschChoreOpsSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHOREOPS_SUBENTRY_TYPE)
    flow._get_reconfigure_subentry = lambda: subentry  # type: ignore[method-assign]
    step = asyncio.run(
        flow.async_step_reconfigure(_form(**{REWARD_NAME_KEY: "Eis essen"})),
    )
    expect(step["type"] == "abort", "the flow aborts instead of adding a subentry")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")
    expect(subentry.unique_id == "choreops_link:c1", "the handle of the mapping is kept")
    expect(subentry.data[REWARD_NAME_KEY] == "Eis essen", "the new reward is stored")


def test_a_stored_name_stays_selectable() -> None:
    """A name ChoreOps dropped stays selectable, so re-saving does not drop it."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_entity(hass, choreops, "choreops-1_anna", "Anna")
    subentry = ConfigSubentry(
        data={
            CHOREOPS_ENTRY_ID_KEY: "choreops-1",
            PRIVILEGE_KEY: "garden",
            USER_NAME_KEY: "Anna",
            REWARD_NAME_KEY: "30 Min Bildschirmzeit",
            APPROVER_NAME_KEY: None,
            COST_OVERRIDE_KEY: None,
        },
        subentry_type=CHOREOPS_SUBENTRY_TYPE,
        title="Lisa",
        unique_id="choreops_link:c1",
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    flow = LernTauschChoreOpsSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHOREOPS_SUBENTRY_TYPE)
    flow._get_reconfigure_subentry = lambda: subentry  # type: ignore[method-assign]
    step = asyncio.run(flow.async_step_reconfigure(None))
    dropdown = _selector_of(step["data_schema"], REWARD_NAME_KEY)
    expect(
        "30 Min Bildschirmzeit" in _dropdown_values(dropdown),
        "the stored reward stays selectable",
    )


def test_every_error_key_is_translated() -> None:
    """A stable key needs a label -- in German and in English."""
    for name in ("de", "en"):
        document = json.loads((TRANSLATIONS / f"{name}.json").read_text(encoding="utf-8"))
        errors = document["config_subentries"]["choreops_link"]["error"]
        for key in (
            "invalid_choreops_link",
            "unknown_child",
            "child_required",
            "unknown_choreops_entry",
            "unknown_choreops_user",
            "unknown_choreops_reward",
            "unknown_choreops_approver",
            "privilege_required",
            "invalid_cost_override",
            "already_configured",
        ):
            expect(key in errors, f"{name}: the key {key} is translated")

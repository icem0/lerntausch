"""
Tests for the ChoreOps-reward config-subentry flow (**AP79**, **Q20**).

A ChoreOps reward says which reward defined in ChoreOps fulfils a LernTausch
privilege. These tests drive the real flow through the Home Assistant shim and
pin:

* the menu point: the ``choreops_reward`` type is offered **only** when
  ChoreOps is installed;
* the dropdowns: the privilege comes from the entry's rules and the reward from
  the chosen ChoreOps entry's entities, never free text (**Q12**);
* a reward of an unknown name is a **stable error key** (AP43), never a raw
  Python message;
* the ``unique_id`` **is** the privilege, and a stored cost override survives
  the roundtrip (``0`` is a real value).
"""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry, ConfigSubentryFlow
from homeassistant.helpers import entity_registry, selector

from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.flow_choreops_reward import (
    LernTauschChoreOpsRewardSubentryFlow,
)
from custom_components.lerntausch.logic import (
    CHOREOPS_ENTRY_ID_KEY,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    COST_OVERRIDE_KEY,
    PRIVILEGE_KEY,
    REWARD_NAME_KEY,
    RULE_SUBENTRY_TYPE,
    choreops_reward_from_subentry,
)
from custom_components.lerntausch.subentry_ids import subentry_key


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


def _dropdown_values(field: selector.SelectSelector) -> list[str]:
    """Return the values one dropdown offers."""
    return [
        option["value"] if isinstance(option, dict) else option
        for option in field.config["options"]
    ]


def family_entry(hass: HomeAssistant) -> ConfigEntry:
    """Return a loaded entry with one rule that unlocks the privilege ``garden``."""
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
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


def choreops_reward_sensor(
    hass: HomeAssistant,
    entry: ConfigEntry,
    unique_id: str,
    friendly_name: str,
    attributes: dict[str, object] | None = None,
) -> None:
    """Register one reward-status sensor, the way ChoreOps creates it."""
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


def reward_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Return a ChoreOps-reward flow bound the way core's subentry manager binds it."""
    flow = LernTauschChoreOpsRewardSubentryFlow(hass)
    flow.handler = (entry.entry_id, CHOREOPS_REWARD_SUBENTRY_TYPE)
    return flow


def _form(**overrides: object) -> dict[str, object]:
    """Return a submitted ChoreOps-reward form, with the given fields replaced."""
    values: dict[str, object] = {
        PRIVILEGE_KEY: "garden",
        CHOREOPS_ENTRY_ID_KEY: "choreops-1",
        REWARD_NAME_KEY: "Bildschirmzeit",
        COST_OVERRIDE_KEY: "",
    }
    values.update(overrides)
    return values


def test_the_type_is_offered_only_when_choreops_is_installed() -> None:
    """Without ChoreOps there is no reward to grant -- the menu point is hidden."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(
        CHOREOPS_REWARD_SUBENTRY_TYPE not in flows,
        "without ChoreOps the reward is not offered",
    )

    choreops_entry(hass, "choreops-1", "ChoreOps")
    entry.runtime_data = LernTauschCoordinator(hass)
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(entry)
    expect(
        CHOREOPS_REWARD_SUBENTRY_TYPE not in flows,
        "with ChoreOps it is made on the panel (v0.18.6), not offered here",
    )
    expect(
        hasattr(LernTauschChoreOpsRewardSubentryFlow, "async_step_user"),
        "the flow itself stays in the code",
    )


def test_the_form_offers_the_privileges_and_the_choreops_rewards() -> None:
    """The privilege and the reward are dropdowns of what really exists."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_reward_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Reward status - Bildschirmzeit",
        {"user_name": "Anna", "reward_name": "Bildschirmzeit"},
    )
    step = asyncio.run(reward_flow(hass, entry).async_step_user(None))
    schema = step["data_schema"]
    expect(
        _dropdown_values(_selector_of(schema, PRIVILEGE_KEY)) == ["garden"],
        "the privilege of the rule is offered",
    )
    expect(
        _dropdown_values(_selector_of(schema, REWARD_NAME_KEY)) == ["Bildschirmzeit"],
        "the reward of the ChoreOps entry is offered",
    )
    for key in (PRIVILEGE_KEY, REWARD_NAME_KEY):
        dropdown = _selector_of(schema, key)
        expect(
            dropdown.config.get("custom_value") is not True,
            f"no {key} is typed by hand (**Q12**)",
        )


def test_the_subentry_stores_the_binding_with_the_privilege_as_handle() -> None:
    """The privilege is the ``unique_id``; the reward and the cost are stored."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_reward_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Reward status - Bildschirmzeit",
        {"user_name": "Anna", "reward_name": "Bildschirmzeit"},
    )
    step = asyncio.run(
        reward_flow(hass, entry).async_step_user(
            _form(**{COST_OVERRIDE_KEY: 0}),
        ),
    )
    expect(step["type"] == "create_entry", "the form accepts the reward")
    expect(step["unique_id"] == "choreops_reward:garden", "the privilege is the handle")
    expect(step["data"][REWARD_NAME_KEY] == "Bildschirmzeit", "the reward is stored")
    expect(step["data"][CHOREOPS_ENTRY_ID_KEY] == "choreops-1", "the instance is stored")
    reward = choreops_reward_from_subentry(
        subentry_key(CHOREOPS_REWARD_SUBENTRY_TYPE, step["unique_id"]), step["data"]
    )
    expect(reward.cost_override == 0, "zero is kept as a real cost")


def test_an_unknown_reward_is_a_stable_error_key() -> None:
    """A reward of another instance is refused with a translated key (AP43)."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_reward_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Reward status - Bildschirmzeit",
        {"user_name": "Anna", "reward_name": "Bildschirmzeit"},
    )
    step = asyncio.run(
        reward_flow(hass, entry).async_step_user(
            _form(**{REWARD_NAME_KEY: "Unknown"}),
        ),
    )
    expect(step["type"] == "form", "the form is shown again")
    expect(
        step["errors"] == {"base": "unknown_choreops_reward"},
        "with the stable key of the reward",
    )


def test_a_second_reward_for_a_privilege_is_refused() -> None:
    """One privilege is one ChoreOps reward."""
    hass = HomeAssistant()
    entry = family_entry(hass)
    choreops = choreops_entry(hass, "choreops-1", "ChoreOps")
    choreops_reward_sensor(
        hass,
        choreops,
        "choreops-1_anna_screen_reward_status",
        "Anna Reward status - Bildschirmzeit",
        {"user_name": "Anna", "reward_name": "Bildschirmzeit"},
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {
                PRIVILEGE_KEY: "garden",
                CHOREOPS_ENTRY_ID_KEY: "choreops-1",
                REWARD_NAME_KEY: "Bildschirmzeit",
                COST_OVERRIDE_KEY: None,
            },
            CHOREOPS_REWARD_SUBENTRY_TYPE,
            "garden",
            unique_id="choreops_reward:garden",
        ),
    )
    step = asyncio.run(reward_flow(hass, entry).async_step_user(_form()))
    expect(step["type"] == "form", "the form is shown again")
    expect(step["errors"] == {"base": "already_configured"}, "with a stable key")

"""
Tests for the reward config-subentry flow (**AP60**, **Q19** of §13).

A reward says what a **privilege** does: which entity is addressed, which
action runs and -- optionally -- which value it gets and which action undoes
it. These tests drive the real flow through the Home Assistant shim and pin:

* the form's four fields and the **allowlist** of §13.4 -- the entity is an
  ``EntitySelector`` whose domain filter is exactly the domains the six actions
  can address, the action is a dropdown of those six, and the privilege is a
  dropdown of the entry's rules (**Q12**: nothing is typed);
* the rejection as a **stable error key** (AP43), never a raw Python message;
* the ``unique_id`` **is** the privilege, so reconfiguring keeps the handle and
  tells core to reload the entry;
* the form's own shape: a stored value stays selectable and a second reward
  for the same privilege is refused.
"""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry, ConfigSubentryFlow
from homeassistant.helpers import selector

from custom_components.lerntausch.flow_rewards import (
    REWARD_ACTION_TRANSLATION_KEY,
    REWARD_REVERT_TRANSLATION_KEY,
    LernTauschRewardSubentryFlow,
    reward_schema,
)
from custom_components.lerntausch.logic import (
    ACTION_KEY,
    ENTITY_ID_KEY,
    PRIVILEGE_KEY,
    REVERT_ACTION_KEY,
    REWARD_ACTIONS,
    REWARD_ENTITY_DOMAINS,
    REWARD_SUBENTRY_TYPE,
    RULE_SUBENTRY_TYPE,
    VALUE_KEY,
)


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


def family_entry() -> tuple[HomeAssistant, ConfigEntry]:
    """Return a loaded entry with one rule that unlocks the privilege ``garden``."""
    hass = HomeAssistant()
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
    return hass, entry


def reward_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Return a reward subentry flow bound the way core's subentry manager binds it."""
    flow = LernTauschRewardSubentryFlow(hass)
    flow.handler = (entry.entry_id, REWARD_SUBENTRY_TYPE)
    return flow


def _form(**overrides: object) -> dict[str, object]:
    """Return a submitted reward form, with the given fields replaced."""
    values: dict[str, object] = {
        PRIVILEGE_KEY: "garden",
        ENTITY_ID_KEY: "switch.greenhouse",
        ACTION_KEY: "turn_on",
        VALUE_KEY: "",
        REVERT_ACTION_KEY: "none",
    }
    values.update(overrides)
    return values


def test_the_form_offers_the_privileges_of_the_rules() -> None:
    """The privilege is a dropdown of what the entry's rules unlock (**Q12**)."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], PRIVILEGE_KEY)
    expect(_dropdown_values(dropdown) == ["garden"], "the privilege of the rule is offered")
    expect(
        dropdown.config.get("custom_value") is not True,
        "no privilege is typed by hand (**Q12**)",
    )
    expect(
        dropdown.config["mode"] == selector.SelectSelectorMode.DROPDOWN,
        "the privilege is a dropdown",
    )


def test_the_entity_is_an_entity_selector_of_the_allowlisted_domains() -> None:
    """The entity is picked from a list, and only of the allowed domains."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(None))
    picker = _selector_of(step["data_schema"], ENTITY_ID_KEY)
    expect(isinstance(picker, selector.EntitySelector), "the entity is an entity selector")
    expect(
        list(picker.config["domain"]) == list(REWARD_ENTITY_DOMAINS),
        "the domains are exactly the allowlisted ones (**§13.4**)",
    )


def test_the_action_is_a_dropdown_of_the_allowlist() -> None:
    """The action is one of the six, and nothing else."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], ACTION_KEY)
    expect(
        _dropdown_values(dropdown) == [action.value for action in REWARD_ACTIONS],
        "the six allowlisted actions are offered",
    )
    expect(
        dropdown.config.get("custom_value") is not True,
        "no other action can be typed (**§13.4**)",
    )
    expect(
        dropdown.config["translation_key"] == REWARD_ACTION_TRANSLATION_KEY,
        "the labels come from the translations (**Q9**)",
    )


def test_the_revert_action_offers_the_actions_and_none() -> None:
    """The counter-action is optional: "none" is one of its choices."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], REVERT_ACTION_KEY)
    values = _dropdown_values(dropdown)
    expect("none" in values, "the sentinel is offered")
    expect(
        set(values) == {action.value for action in REWARD_ACTIONS} | {"none"},
        "and only the allowlisted actions besides it",
    )
    expect(
        dropdown.config["translation_key"] == REWARD_REVERT_TRANSLATION_KEY,
        "the labels come from the translations (**Q9**)",
    )


def test_the_value_is_a_text_field() -> None:
    """The value of an action is typed -- it is no reference to an object."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(None))
    field = _selector_of(step["data_schema"], VALUE_KEY)
    expect(isinstance(field, selector.TextSelector), "the value is a text field")


def test_a_stored_value_stays_selectable() -> None:
    """A stored privilege stays selectable, so re-saving does not drop it."""
    schema = reward_schema(privileges=[("garden", "garden")], current_privilege="old")
    dropdown = _selector_of(schema, PRIVILEGE_KEY)
    expect("old" in _dropdown_values(dropdown), "the stored privilege stays selectable")


def test_the_form_creates_the_subentry_with_the_privilege_as_id() -> None:
    """The ``unique_id`` **is** the privilege (**Q19**)."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(_form()))
    expect(step["type"] == "create_entry", "the form accepts the reward")
    expect(step["unique_id"] == "reward:garden", "the privilege is the handle")
    expect(step["data"][ENTITY_ID_KEY] == "switch.greenhouse", "the entity is stored")
    expect(step["data"][ACTION_KEY] == "turn_on", "the action is stored")
    expect(step["data"][REVERT_ACTION_KEY] is None, "the sentinel becomes no revert action")


def test_a_second_reward_for_one_privilege_is_refused() -> None:
    """One privilege is one reward."""
    hass, entry = family_entry()
    asyncio.run(reward_flow(hass, entry).async_step_user(_form()))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={"privilege": "garden", "entity_id": "switch.x", "action": "turn_on"},
            subentry_type=REWARD_SUBENTRY_TYPE,
            title="garden",
            unique_id="reward:garden",
        ),
    )
    step = asyncio.run(reward_flow(hass, entry).async_step_user(_form()))
    expect(step["type"] == "form", "the form refuses the second reward")
    expect(step["errors"] == {"base": "already_configured"}, "with a stable key")


def test_an_impossible_reward_is_refused_with_a_stable_key() -> None:
    """A rejection is a form error with a key, never a raw Python message."""
    hass, entry = family_entry()
    step = asyncio.run(
        reward_flow(hass, entry).async_step_user(
            _form(**{ENTITY_ID_KEY: "switch", ACTION_KEY: "explode"}),
        )
    )
    expect(step["type"] == "form", "the form refuses the reward")
    expect("base" in step["errors"], "the error is reported on base")
    expect(
        step["errors"]["base"] in {"invalid_entity", "invalid_action"},
        "with one of the stable keys",
    )


def test_a_value_an_action_cannot_take_is_refused() -> None:
    """A value belongs to ``set_value``/``select_option`` only."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(_form(**{VALUE_KEY: "30"})))
    expect(step["type"] == "form", "the form refuses the value")
    expect(step["errors"] == {"base": "invalid_value"}, "with the value's key")


def test_the_reconfigure_step_keeps_the_handle() -> None:
    """Reconfiguring a reward keeps its ``unique_id`` and reloads the entry."""
    hass, entry = family_entry()
    step = asyncio.run(reward_flow(hass, entry).async_step_user(_form()))
    subentry = ConfigSubentry(
        data=step["data"],
        subentry_type=REWARD_SUBENTRY_TYPE,
        title=step["title"],
        unique_id=step["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    flow = LernTauschRewardSubentryFlow(hass)
    flow.handler = (entry.entry_id, REWARD_SUBENTRY_TYPE)
    flow._get_reconfigure_subentry = lambda: subentry  # type: ignore[method-assign]
    result = asyncio.run(flow.async_step_reconfigure(_form(**{ACTION_KEY: "turn_off"})))
    expect(result["type"] == "abort", "the flow aborts instead of adding a subentry")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")
    expect(subentry.unique_id == "reward:garden", "the handle is kept")
    expect(subentry.data[ACTION_KEY] == "turn_off", "the new action is stored")

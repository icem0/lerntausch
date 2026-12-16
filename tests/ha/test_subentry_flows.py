"""
Tests for the task and rule config-subentry flows (AP16).

AP15 already pinned the mechanics on the ``child`` flow (see
``test_config_flow.py``), so this file pins what AP16 adds on top of it: the
``unique_id`` of a ``task`` subentry **is** the ``task_id`` (an omitted one is the
slug of kind + question, so the subentry is addressable without one) and the
``unique_id`` of a ``rule`` subentry **is** the ``rule_id`` (defaulting to the
privilege it unlocks, since one rule unlocks one privilege).

The contract every flow keeps is core's: add through
``async_create_entry(title=..., data=..., unique_id=...)``, edit through
``async_update_reload_and_abort(entry, subentry, data=...)``, removal driven by
core's ``async_remove_subentry``, and a malformed form surfaced as
``async_show_form(errors=...)``. The budgets of a rule stay *unnamed* (``None``)
in the subentry when the form leaves them out -- **Q4** of
``docs/WORKINGPLAN.md`` §6 makes them defaults the coordinator resolves
(subentry -> stored rule -> entry options -> ``const.py``), never caps -- and a
rule naming 40 attempts is stored as 40 next to an entry default of 2.
"""

from __future__ import annotations

import asyncio

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import (
    ConfigSubentry,
    ConfigSubentryFlow,
    UnknownSubEntry,
)

from custom_components.lerntausch.config_flow import (
    LernTauschRuleSubentryFlow,
    LernTauschTaskSubentryFlow,
)
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.logic import (
    EXPIRY_MINUTES_KEY,
    KIND_KEY,
    MAX_ATTEMPTS_KEY,
    PAYLOAD_KEY,
    PRIVILEGE_KEY,
    RULE_ID_KEY,
    RULE_SUBENTRY_TYPE,
    TASK_ID_KEY,
    TASK_IDS_KEY,
    TASK_SUBENTRY_TYPE,
)

MATH_FORM = {KIND_KEY: "math", PAYLOAD_KEY: {"question": "7 - 3 = ?", "target": 4}}


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def task_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Create a task subentry flow the way core's subentry manager binds it."""
    flow = LernTauschTaskSubentryFlow(hass)
    flow.handler = (entry.entry_id, TASK_SUBENTRY_TYPE)  # core's manager fills this slot
    return flow


def rule_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Create a rule subentry flow the way core's subentry manager binds it."""
    flow = LernTauschRuleSubentryFlow(hass)
    flow.handler = (entry.entry_id, RULE_SUBENTRY_TYPE)  # core's manager fills this slot
    return flow


def enrolled(
    flow_for: object,
    submitted: dict[str, object],
) -> tuple[HomeAssistant, ConfigEntry, ConfigSubentry]:
    """Return an entry that already carries one subentry, added the core way."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = flow_for(hass, entry)
    step = asyncio.run(flow.async_step_user(submitted))
    subentry = ConfigSubentry(
        data=step["data"],
        subentry_type=flow.handler[1],
        title=step["title"],
        unique_id=step["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return hass, entry, subentry


def test_task_step_shows_form() -> None:
    """With no input yet the task step asks for its own form."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(task_flow(hass, entry).async_step_user(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "user", "the task flow starts at user")


def test_task_user_step_adds_one_task() -> None:
    """Kind plus payload gives a subentry whose ``unique_id`` is the task id."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(task_flow(hass, entry).async_step_user(MATH_FORM))
    expect(step["type"] == "create_entry", "the subentry flow finishes")
    expect(step["unique_id"] == "math-7-3", "an omitted task id is derived as a slug")
    expect(step["title"] == "7 - 3 = ?", "the question labels the subentry")
    expect(step["data"][KIND_KEY] == "math", "the discriminator is stored as plain JSON")
    expect(TASK_ID_KEY not in step["data"], "the task id is the unique_id, not a data key")
    subentry = ConfigSubentry(
        data=step["data"],
        subentry_type=TASK_SUBENTRY_TYPE,
        title=step["title"],
        unique_id=step["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    expect(
        subentries_of(entry, TASK_SUBENTRY_TYPE) == [subentry],
        "core holds a task subentry",
    )


def test_task_named_id_addresses_the_subentry() -> None:
    """An explicit task id wins over the derived slug."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(
        task_flow(hass, entry).async_step_user({TASK_ID_KEY: " t1 ", **MATH_FORM})
    )
    expect(step["unique_id"] == "t1", "the submitted id is trimmed and used")
    expect(step["data"][KIND_KEY] == "math", "the payload is not affected by the id")


def test_task_blank_id_falls_back_to_the_payload_slug() -> None:
    """The untouched id field submits ``""``; that means "derive it"."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(
        task_flow(hass, entry).async_step_user({**MATH_FORM, TASK_ID_KEY: ""})
    )
    expect(step["type"] == "create_entry", "the task is added")
    expect(step["unique_id"] == "math-7-3", "an empty id falls back to the payload slug")


def test_task_rejects_a_duplicate_task_id() -> None:
    """Two subentries naming one task id are refused, the form asks again."""
    hass, entry, _ = enrolled(task_flow, MATH_FORM)
    step = asyncio.run(
        task_flow(hass, entry).async_step_user({TASK_ID_KEY: "math-7-3", **MATH_FORM})
    )
    expect(step["type"] == "form", "no second subentry is created")
    expect(
        step["errors"]["base"] == "already_configured", "the configured id is reported"
    )
    expect(len(subentries_of(entry, TASK_SUBENTRY_TYPE)) == 1, "still one task")


def test_task_rejects_a_malformed_form() -> None:
    """A missing key, a typo key, an unknown kind or a bad payload is a form error."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = task_flow(hass, entry)
    malformed = (
        {KIND_KEY: "math"},
        {PAYLOAD_KEY: {"question": "2 + 2 = ?"}},
        {KIND_KEY: "riddle", PAYLOAD_KEY: {"question": "2 + 2 = ?"}},
        {KIND_KEY: "math", PAYLOAD_KEY: {"target": 4}},
        {KIND_KEY: "math", PAYLOAD_KEY: "2 + 2 = ?", "answer": 4},
    )
    for submitted in malformed:
        step = asyncio.run(flow.async_step_user(submitted))
        expect(step["type"] == "form", "the form is shown again")
        expect(bool(step["errors"]), "the rejection is reported")
    expect(entry.subentries == {}, "nothing was enrolled")


def test_task_reconfigure_edits_one_task() -> None:
    """Editing a task keeps its ``unique_id`` and reloads the entry."""
    hass, entry, subentry = enrolled(task_flow, MATH_FORM)
    flow = task_flow(hass, entry)
    flow.context = {"subentry_id": subentry.subentry_id}  # core's reconfigure manager
    asyncio.run(
        flow.async_step_reconfigure({PAYLOAD_KEY: {"question": "9 - 4 = ?", "target": 5}})
    )
    edited = entry.subentries[subentry.subentry_id]
    expect(edited is subentry, "the same subentry was edited, not replaced")
    expect(edited.data[PAYLOAD_KEY]["target"] == 5, "the new answer is stored")
    expect(edited.data[KIND_KEY] == "math", "an untouched key keeps its value")
    expect(edited.unique_id == "math-7-3", "the task id of the subentry is kept")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")


def test_task_removal_is_cores_own() -> None:
    """Removing a task goes through the manager; there is no remove step."""
    hass, entry, subentry = enrolled(task_flow, MATH_FORM)
    expect(
        not hasattr(LernTauschTaskSubentryFlow, "async_step_remove"),
        "core drives removal of a subentry",
    )
    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    expect(subentries_of(entry, TASK_SUBENTRY_TYPE) == [], "the task is gone")
    with pytest.raises(UnknownSubEntry):
        hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)


def test_rule_step_shows_form() -> None:
    """
    With no input yet the rule step asks for its own form.

    Building the rule form is where the invented ``DROPDOWN_MULTIPLE`` mode
    died: core knows no such mode, so the schema could not even be built and
    the whole rule flow was dead. The shim no longer offers the mode either
    (shim honesty), so this test fails loudly if it comes back.
    """
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(rule_flow(hass, entry).async_step_user(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "user", "the rule flow starts at user")


def test_rule_user_step_adds_one_rule() -> None:
    """Privilege plus task ids gives a subentry whose ``unique_id`` is the rule id."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(
        rule_flow(hass, entry).async_step_user({PRIVILEGE_KEY: " garden ", TASK_IDS_KEY: ["t1"]})
    )
    expect(step["type"] == "create_entry", "the subentry flow finishes")
    expect(step["unique_id"] == "garden", "the privilege the rule unlocks is its id")
    expect(step["title"] == "garden", "the privilege labels the subentry")
    expect(step["data"][TASK_IDS_KEY] == ("t1",), "the task ids are kept in order")
    expect(
        step["data"][MAX_ATTEMPTS_KEY] is None and step["data"][EXPIRY_MINUTES_KEY] is None,
        "an unnamed budget stays a default, filled where the rule is read",
    )
    expect(RULE_ID_KEY not in step["data"], "the rule id is the unique_id, not a data key")


def test_rule_blank_id_falls_back_to_the_privilege() -> None:
    """The untouched id field submits ``""``; the privilege becomes the id."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(
        rule_flow(hass, entry).async_step_user(
            {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: "math-7-3", RULE_ID_KEY: ""}
        )
    )
    expect(step["type"] == "create_entry", "the rule is added")
    expect(step["unique_id"] == "garden", "an empty id falls back to the privilege")


def test_rule_rejects_an_unusable_form() -> None:
    """No privilege, no task ids, a duplicate id or a bad budget is a form error."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    flow = rule_flow(hass, entry)
    malformed = (
        {TASK_IDS_KEY: ["t1"]},
        {PRIVILEGE_KEY: "garden"},
        {PRIVILEGE_KEY: " ", TASK_IDS_KEY: ["t1"]},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1", "t1"]},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: [], MAX_ATTEMPTS_KEY: 3},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1"], MAX_ATTEMPTS_KEY: 0},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1"], EXPIRY_MINUTES_KEY: -5},
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1"], "reward": "star"},
    )
    for submitted in malformed:
        step = asyncio.run(flow.async_step_user(submitted))
        expect(step["type"] == "form", "the form is shown again")
        expect(bool(step["errors"]), "the rejection is reported")
    expect(entry.subentries == {}, "nothing was enrolled")


def test_rule_rejects_a_second_rule_for_one_privilege() -> None:
    """One privilege is unlocked by one rule, so a second one is refused."""
    hass, entry, _ = enrolled(rule_flow, {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1"]})
    step = asyncio.run(
        rule_flow(hass, entry).async_step_user(
            {RULE_ID_KEY: "other", PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t2"]}
        )
    )
    expect(step["type"] == "form", "no second rule is configured")
    expect(
        step["errors"]["base"] == "privilege_taken",
        "the privilege one rule already unlocks is reported",
    )
    expect(len(subentries_of(entry, RULE_SUBENTRY_TYPE)) == 1, "still one rule")


def test_rule_budgets_are_not_capped() -> None:
    """**Q4**: a rule naming 40 attempts is stored as 40, next to an entry default of 2."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Family"})
    asyncio.run(hass.config_entries.async_add(entry))
    step = asyncio.run(
        rule_flow(hass, entry).async_step_user(
            {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1"], MAX_ATTEMPTS_KEY: 40}
        )
    )
    expect(step["type"] == "create_entry", "the rule is configured")
    expect(step["data"][MAX_ATTEMPTS_KEY] == 40, "the budget is stored as it was submitted")


def test_rule_reconfigure_edits_one_rule() -> None:
    """Editing a rule keeps its ``unique_id`` and the fields it does not name."""
    hass, entry, subentry = enrolled(
        rule_flow,
        {PRIVILEGE_KEY: "garden", TASK_IDS_KEY: ["t1"], MAX_ATTEMPTS_KEY: 3},
    )
    flow = rule_flow(hass, entry)
    flow.context = {"subentry_id": subentry.subentry_id}
    asyncio.run(
        flow.async_step_reconfigure({MAX_ATTEMPTS_KEY: 40, EXPIRY_MINUTES_KEY: 90})
    )
    edited = entry.subentries[subentry.subentry_id]
    expect(edited is subentry, "the same subentry was edited, not replaced")
    expect(edited.data[MAX_ATTEMPTS_KEY] == 40, "the submitted budget is stored as it is")
    expect(edited.data[PRIVILEGE_KEY] == "garden", "the privilege is untouched")
    expect(edited.unique_id == "garden", "the rule id of the subentry is kept")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")


def test_rule_removal_is_cores_own() -> None:
    """Removing a rule goes through the manager; there is no remove step."""
    hass, entry, subentry = enrolled(rule_flow, {PRIVILEGE_KEY: "bed", TASK_IDS_KEY: ["t1"]})
    expect(not hasattr(LernTauschRuleSubentryFlow, "async_step_remove"), "core drives removal")
    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    expect(subentries_of(entry, RULE_SUBENTRY_TYPE) == [], "the rule is gone")
    with pytest.raises(UnknownSubEntry):
        hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)

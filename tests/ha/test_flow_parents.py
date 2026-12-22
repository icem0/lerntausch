"""
Tests for the parent config-subentry flow (AP55).

**Q14** of ``docs/WORKINGPLAN.md`` §13 gives every parent a ``parent``
**config subentry**: its account, its own notify target and one switch (whether
the parent gets their own view). Every configured parent account holds the
parent role and may approve. These tests drive the real flow through the Home
Assistant shim and pin what the form offers and refuses:

* the account dropdown is the one the Options dialog offers (**Q12**: no id is
  typed, so ``custom_value`` stays unset), and a child's account is **not offered**
  -- still refused when it arrives by another route (**Q6**). The refusal is
  answered with a **stable error key** (AP43) that the translations resolve, never
  with the raw Python message of the validation (:func:`flow_errors.form_errors`
  logs the detail instead);
* the notify target is the dropdown of AP54, the deliverable services of the
  notify domain this Home Assistant has registered -- ``persistent_notification``
  is not one of them;
* the switch is core's ``boolean`` selector type (``docs/config_ui.md`` §2.3);
* there is **no separate switch for notifications**: no notify target, no
  notification;
* the ``unique_id`` of the subentry **is** the account id, so reconfiguring keeps
  the handle and tells core to reload the entry.

The flow only configures the subentry; the coordinator derives the rights
registry from the subentries on setup and reload, which
:mod:`test_parent_takeover` checks on the coordinator's side.
"""

from __future__ import annotations

import asyncio

from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry, ConfigSubentryFlow
from homeassistant.helpers import selector

from custom_components.lerntausch.config_flow import LernTauschConfigFlow
from custom_components.lerntausch.const import NOTIFY_SERVICE_KEY
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.flow_parent_accounts import parent_account_options
from custom_components.lerntausch.flow_parents import (
    LernTauschParentSubentryFlow,
    parent_schema,
)
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    HA_USER_ID_KEY,
    OWN_VIEW_KEY,
    PARENT_DATA_KEYS,
    PARENT_SUBENTRY_TYPE,
)
from custom_components.lerntausch.notify.flow import (
    NO_TARGET,
    NO_TARGET_LABEL,
    notify_service_options,
)
from custom_components.lerntausch.ws_registry import approver_ids

#: The account the parent picks, and the account one of the entry's children has.
CEM = User("u-cem", name="Cem")
ADA = User("u-ada", name="Ada")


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
    return [option["value"] for option in field.config["options"]]


def enrolled_child(hass: HomeAssistant, entry: ConfigEntry, account: User) -> None:
    """Add a ``child`` subentry that is linked to ``account``."""
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={
                "name": account.name,
                HA_USER_ID_KEY: account.id,
                "birth_year": 2016,
                "school_type": None,
            },
            subentry_type=CHILD_SUBENTRY_TYPE,
            title=account.name,
            unique_id=account.name.lower(),
        ),
    )


def family_entry(
    options: dict[str, object] | None = None,
) -> tuple[HomeAssistant, ConfigEntry]:
    """
    Return a loaded entry of a family with one child and two accounts.

    Cem is the account a parent subentry may name, Ada's account belongs to the
    entry's child -- so it must not be offered as a parent. Cem's notify service
    is registered and ``persistent_notification`` is, too, but must not be
    offered. Every configured parent subentry grants the parent role.
    """
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Familie"}, options=options)
    asyncio.run(hass.config_entries.async_add(entry))
    hass.auth.async_add_user(CEM)
    hass.auth.async_add_user(ADA)
    enrolled_child(hass, entry, ADA)
    hass.services.async_register("notify", "mobile_app_cem", lambda call: None, None)
    hass.services.async_register("notify", "persistent_notification", lambda call: None, None)
    hass.services.async_register("notify", "notify", lambda call: None, None)
    return hass, entry


def parent_flow(hass: HomeAssistant, entry: ConfigEntry) -> ConfigSubentryFlow:
    """Return a parent subentry flow bound the way core's subentry manager binds it."""
    flow = LernTauschParentSubentryFlow(hass)
    flow.handler = (entry.entry_id, PARENT_SUBENTRY_TYPE)
    return flow


def configure_parent(
    hass: HomeAssistant,
    entry: ConfigEntry,
    form: dict[str, object],
) -> ConfigSubentry:
    """Run the parent form, add the subentry it created and return it."""
    step = asyncio.run(parent_flow(hass, entry).async_step_user(form))
    if step["type"] != "create_entry":
        msg = f"the parent form was rejected: {step}"
        raise AssertionError(msg)
    subentry = ConfigSubentry(
        data=step["data"],
        subentry_type=PARENT_SUBENTRY_TYPE,
        title=step["title"],
        unique_id=step["unique_id"],
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return subentry


def test_the_parent_form_offers_the_non_child_accounts_only() -> None:
    """
    The account dropdown is the Options dialog's, so a child is not offered.

    **Q6**: a child is never a parent, and the parent form reuses
    :func:`custom_components.lerntausch.flow_parent_accounts.parent_account_options`
    -- the accounts this Home Assistant knows minus the accounts of the entry's
    children.
    """
    hass, entry = family_entry()
    step = asyncio.run(parent_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], HA_USER_ID_KEY)
    expect(
        _dropdown_values(dropdown)
        == [account for account, _label in asyncio.run(parent_account_options(hass, entry))],
        "the non-child accounts of this Home Assistant are offered here",
    )
    expect(
        dropdown.config.get("custom_value") is not True,
        "no account id is typed by hand (**Q12**)",
    )
    expect(
        dropdown.config["mode"] == selector.SelectSelectorMode.DROPDOWN,
        "the account is a dropdown",
    )


def test_the_dropdown_does_not_off_a_child_account() -> None:
    """Ada's account belongs to a child, so it is not in the parent dropdown."""
    hass, entry = family_entry()
    step = asyncio.run(parent_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], HA_USER_ID_KEY)
    expect(
        ADA.id not in _dropdown_values(dropdown),
        f"the child's account {ADA.id} is not offered",
    )
    expect(_dropdown_values(dropdown) == [CEM.id], "only the parent's own account is offered")
    labels = {option["value"]: option["label"] for option in dropdown.config["options"]}
    expect(labels[CEM.id] == CEM.name, "the account is labelled by its name")


def test_the_notify_dropdown_lists_the_registered_services() -> None:
    """The target dropdown reuses AP54: the deliverable services of the domain."""
    hass, entry = family_entry()
    step = asyncio.run(parent_flow(hass, entry).async_step_user(None))
    dropdown = _selector_of(step["data_schema"], NOTIFY_SERVICE_KEY)
    expect(
        dropdown.config["options"]
        == [{"value": NO_TARGET, "label": NO_TARGET_LABEL}]
        + [
            {"value": name, "label": label}
            for name, label in asyncio.run(notify_service_options(hass))
        ],
        "the empty choice comes first, then the registered notify services "
        "by their call name",
    )
    expect(
        _dropdown_values(dropdown) == [NO_TARGET, "mobile_app_cem"],
        "persistent_notification is not offered, and the empty choice is",
    )


def test_the_switch_is_cores_boolean_selector() -> None:
    """A switch is the selector type core registers as ``boolean`` (§2.3)."""
    schema = parent_schema()
    field = _selector_of(schema, OWN_VIEW_KEY)
    expect(field.selector_type == "boolean", f"{OWN_VIEW_KEY} is core's boolean selector")
    expect(field.config == {}, "a switch has nothing to configure beyond itself")


def test_the_parent_form_stores_one_subentry_named_by_its_account() -> None:
    """The submitted form becomes a ``parent`` subentry whose id is the account."""
    hass, entry = family_entry()
    step = asyncio.run(
        parent_flow(hass, entry).async_step_user(
            {
                HA_USER_ID_KEY: " u-cem ",
                NOTIFY_SERVICE_KEY: "notify.mobile_app_cem",
                OWN_VIEW_KEY: False,
            }
        )
    )
    expect(step["type"] == "create_entry", "the subentry flow finished")
    expect(step["unique_id"] == "u-cem", "the account **is** the handle of the parent")
    expect(step["title"] == "Cem", "the subentry is titled by the account's name")
    expect(
        step["data"][NOTIFY_SERVICE_KEY] == "mobile_app_cem",
        "the target is stored as the bare service name",
    )
    expect(step["data"][OWN_VIEW_KEY] is False, "the switch is stored as a boolean")
    expect(
        set(step["data"]) == set(PARENT_DATA_KEYS),
        "the subentry carries the account, the target and the switch",
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data=step["data"],
            subentry_type=PARENT_SUBENTRY_TYPE,
            title=step["title"],
            unique_id=step["unique_id"],
        ),
    )
    expect(
        len(subentries_of(entry, PARENT_SUBENTRY_TYPE)) == 1,
        "the entry holds one parent",
    )


def test_a_child_account_is_refused_as_a_parent() -> None:
    """A child's account is not offered and still refused -- with a translated key."""
    hass, entry = family_entry()
    step = asyncio.run(
        parent_flow(hass, entry).async_step_user(
            {HA_USER_ID_KEY: ADA.id, OWN_VIEW_KEY: True}
        )
    )
    expect(step["type"] == "form", "no subentry is created")
    expect(
        step["errors"]["base"] == "parent_is_child",
        "the reason is a stable key the translations resolve",
    )
    expect(subentries_of(entry, PARENT_SUBENTRY_TYPE) == [], "nothing was configured")


def test_an_account_that_is_required_must_be_chosen() -> None:
    """Without an account there is nothing to name the parent by."""
    hass, entry = family_entry()
    step = asyncio.run(parent_flow(hass, entry).async_step_user({HA_USER_ID_KEY: "  "}))
    expect(step["type"] == "form", "the form is shown again")
    expect(step["errors"]["base"] == "parent_account_required", "the account is asked for")


def test_one_account_gives_one_parent_subentry() -> None:
    """A second subentry for an account that has one is a form error."""
    hass, entry = family_entry()
    form = {HA_USER_ID_KEY: CEM.id, OWN_VIEW_KEY: True}
    configure_parent(hass, entry, form)
    step = asyncio.run(parent_flow(hass, entry).async_step_user(form))
    expect(step["type"] == "form", "no second subentry is created")
    expect(step["errors"]["base"] == "already_configured", "the account already has one")
    expect(
        len(subentries_of(entry, PARENT_SUBENTRY_TYPE)) == 1,
        "one parent subentry for one account",
    )


def test_the_parent_form_stores_no_target_for_the_empty_choice() -> None:
    """The dropdown's empty choice means *no target* -- not a service named "none"."""
    hass, entry = family_entry()
    step = asyncio.run(
        parent_flow(hass, entry).async_step_user(
            {
                HA_USER_ID_KEY: CEM.id,
                NOTIFY_SERVICE_KEY: NO_TARGET,
                OWN_VIEW_KEY: True,
            }
        )
    )
    expect(step["type"] == "create_entry", "the form was accepted")
    expect(
        step["data"][NOTIFY_SERVICE_KEY] is None,
        f"no target is stored, not the sentinel: {step['data'][NOTIFY_SERVICE_KEY]!r}",
    )


def test_the_parent_form_refuses_a_shared_service() -> None:
    """``persistent_notification`` is read by every account: it is no target."""
    hass, entry = family_entry()
    step = asyncio.run(
        parent_flow(hass, entry).async_step_user(
            {
                HA_USER_ID_KEY: CEM.id,
                NOTIFY_SERVICE_KEY: "notify.persistent_notification",
                OWN_VIEW_KEY: True,
            }
        )
    )
    expect(step["type"] == "form", "the form was rejected")
    expect(
        step["errors"]["base"] == "invalid_notify_target",
        f"and the reason is shown: {step.get('errors')}",
    )


def test_the_parent_form_refuses_the_generic_broadcast_service() -> None:
    """``notify.notify`` reaches every device, so it is no parent target."""
    for target in ("notify", "notify.notify"):
        hass, entry = family_entry()
        step = asyncio.run(
            parent_flow(hass, entry).async_step_user(
                {
                    HA_USER_ID_KEY: CEM.id,
                    NOTIFY_SERVICE_KEY: target,
                    OWN_VIEW_KEY: True,
                }
            )
        )
        expect(step["type"] == "form", f"the form is rejected for {target!r}")
        expect(
            step["errors"]["base"] == "invalid_notify_target",
            f"and the reason is shown for {target!r}: {step.get('errors')}",
        )
        expect(
            subentries_of(entry, PARENT_SUBENTRY_TYPE) == [],
            f"nothing was configured for {target!r}",
        )


def test_the_parent_form_only_configures_the_subentry() -> None:
    """The form writes no rights registry; the coordinator applies it on reload."""
    hass, entry = family_entry()
    before = approver_ids(hass)
    step = asyncio.run(
        parent_flow(hass, entry).async_step_user(
            {HA_USER_ID_KEY: CEM.id, OWN_VIEW_KEY: True}
        )
    )
    if step["type"] != "create_entry":
        msg = f"the parent form was rejected: {step}"
        raise AssertionError(msg)
    expect(approver_ids(hass) == before, "the flow itself does not touch the registry")
    expect(CEM.id not in approver_ids(hass), "the coordinator hands out the right on reload")


def test_reconfigure_edits_one_parent() -> None:
    """Editing a parent keeps its handle, reloads the entry and stores the form."""
    hass, entry = family_entry()
    subentry = configure_parent(
        hass,
        entry,
        {
            HA_USER_ID_KEY: CEM.id,
            NOTIFY_SERVICE_KEY: "",
            OWN_VIEW_KEY: True,
        },
    )
    flow = parent_flow(hass, entry)
    flow.context = {"subentry_id": subentry.subentry_id}
    step = asyncio.run(
        flow.async_step_reconfigure(
            {NOTIFY_SERVICE_KEY: "notify.mobile_app_cem"}
        )
    )
    edited = entry.subentries[subentry.subentry_id]
    expect(step["type"] == "abort", "the flow aborts instead of adding a subentry")
    expect(edited.unique_id == "u-cem", "the handle of the parent is kept")
    expect(edited.data[NOTIFY_SERVICE_KEY] == "mobile_app_cem", "the target is stored")
    expect(edited.data[OWN_VIEW_KEY] is True, "the untouched switch stays")
    expect(hass.config_entries.reloads() == ["eid"], "core is told to reload the entry")


def test_the_entry_offers_the_parent_subentry_type() -> None:
    """Core is offered the parent next to the child type, nothing else (v0.19.0)."""
    flows = LernTauschConfigFlow.async_get_supported_subentry_types(ConfigEntry("eid"))
    expect(
        set(flows) == {CHILD_SUBENTRY_TYPE, PARENT_SUBENTRY_TYPE},
        "two subentry types are offered (v0.19.0)",
    )
    expect(
        flows[PARENT_SUBENTRY_TYPE] is LernTauschParentSubentryFlow,
        "the parent is backed by the parent flow",
    )
    expect(
        hasattr(LernTauschParentSubentryFlow, "async_step_reconfigure"),
        "core derives supports_reconfigure from that step",
    )
    expect(
        not hasattr(LernTauschParentSubentryFlow, "async_step_remove"),
        "removal is core's own, the flow has no remove step",
    )

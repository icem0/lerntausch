"""
Tests for the **response** of a LernTausch action (the plumbing of **AP22**).

Core hands a response to a caller only for a service that was registered with
``supports_response`` (``ServiceRegistry.async_register``, ``core.py``:2782),
and such a response is a JSON object (``ServiceResponse``). The export of the
configuration answers with the document, the import with a summary -- and a
caller that asks a service for a response it does not have is refused, the way
core refuses it.

These tests drive the registered services through the fake ``hass.services``
registry of ``conftest.py``, which models core's rules: an action registered
with ``SupportsResponse.ONLY`` refuses a call that does not ask for its
response, an action registered with ``SupportsResponse.NONE`` refuses a call
that asks for one, and the response of an action is a JSON object.

What they pin:

* the **flags**: the export is registered as a read-only response, the import as
  an action that may answer with its summary,
* the **export**: the caller that asks for the response gets the document as a
  JSON object, and a caller that does not ask is refused,
* the **import**: the caller that asks for the response gets the summary, and a
  caller that does not ask still gets the configuration written -- and nothing
  else,
* the **older actions**: they have no response at all, and the request for one
  is refused -- that pins the shim, not just this integration.
"""

from __future__ import annotations

import asyncio
import json

import pytest
from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Context, SupportsResponse
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    TASK_SUBENTRY_TYPE,
    Child,
    State,
)
from custom_components.lerntausch.services import (
    SERVICE_EXPORT_CONFIG,
    SERVICE_IMPORT_CONFIG,
    SERVICE_SET_CHILD_GRADE,
    register_services,
)
from custom_components.lerntausch.storage import async_save_state

STATE = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
CHILD_DATA = {"name": "Ada", "ha_user_id": "u-c1", "birth_year": 2015, "school_type": "gymnasium"}
TASK_DATA = {"kind": "math", "payload": {"question": "7 + 4 = ?", "target": 11}}
DOCUMENT = {
    "format": "lerntausch.config",
    "version": 1,
    "children": [
        {
            "child_id": "c1",
            "name": "Ada",
            "ha_user_id": "u-c1",
            "birth_year": 2015,
            "school_type": "gymnasium",
        },
    ],
    "tasks": [{"task_id": "math-7-4", "kind": "math", "payload": TASK_DATA["payload"]}],
    "rules": [],
}


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _setup(hass: HomeAssistant) -> ConfigEntry:
    """Store the state, register the account, one entry with a child and a task."""
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    hass.auth.async_add_user(User("u-admin", name="Parent", is_admin=True))
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(CHILD_DATA, CHILD_SUBENTRY_TYPE, "Ada", unique_id="c1"),
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(TASK_DATA, TASK_SUBENTRY_TYPE, "7 + 4 = ?", unique_id="math-7-4"),
    )
    register_services(hass)
    return entry


def _call(
    hass: HomeAssistant,
    name: str,
    payload: dict[str, object],
    response: bool = False,
) -> object:
    """
    Run an action as the parent and ask it for its response if ``response`` is set.

    Core hands a response only to a caller that asks for it, and only when the
    call waits for the handler (``blocking=True``).
    """
    return asyncio.run(
        hass.services.async_call(
            DOMAIN,
            name,
            payload,
            blocking=True,
            context=Context(user_id="u-admin"),
            return_response=response,
        )
    )


def test_the_export_is_registered_as_a_read_only_response() -> None:
    """The export answers with the document; the import answers with a summary."""
    hass = HomeAssistant()
    _setup(hass)
    expect(
        hass.services.supports_response(DOMAIN, SERVICE_EXPORT_CONFIG) is SupportsResponse.ONLY,
        "the export is registered to answer when the caller asks for it",
    )
    expect(
        hass.services.supports_response(DOMAIN, SERVICE_IMPORT_CONFIG)
        is SupportsResponse.OPTIONAL,
        "the import may answer with its summary",
    )


def test_the_export_answers_with_the_document() -> None:
    """The caller that asks for the response gets the document as a JSON object."""
    hass = HomeAssistant()
    _setup(hass)
    document = _call(hass, SERVICE_EXPORT_CONFIG, {}, response=True)
    expect(isinstance(document, dict), "the export answers with a JSON object")
    expect(json.loads(json.dumps(document)) == document, "the document is plain JSON")
    expect(document["format"] == "lerntausch.config", "the document names its format")


def test_the_export_without_a_response_request_is_refused() -> None:
    """A read-only action refuses a call that does not ask for its response."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="service_lacks_response_request"):
        _call(hass, SERVICE_EXPORT_CONFIG, {})


def test_the_import_answers_with_a_summary_and_may_be_called_without_one() -> None:
    """The import writes the configuration; its summary is optional."""
    hass = HomeAssistant()
    _setup(hass)
    summary = _call(
        hass,
        SERVICE_IMPORT_CONFIG,
        {"document": json.dumps(DOCUMENT)},
        response=True,
    )
    expect(isinstance(summary, dict), "the import answers with a summary")
    expect(summary["tasks"] == 1, "the summary names the task it wrote")
    without = _call(hass, SERVICE_IMPORT_CONFIG, {"document": json.dumps(DOCUMENT)})
    expect(without is None, "a call without a response request answers nothing")


def test_an_action_without_a_response_is_refused_when_one_is_asked_for() -> None:
    """Core refuses the response of an action that has none."""
    hass = HomeAssistant()
    _setup(hass)
    with pytest.raises(ServiceValidationError, match="service_does_not_support_response"):
        _call(hass, SERVICE_SET_CHILD_GRADE, {"child_id": "c1", "grade": 7}, response=True)


def test_a_document_that_is_no_plain_json_is_refused() -> None:
    """A payload JSON cannot carry is refused instead of breaking the caller."""
    hass = HomeAssistant()
    entry = _setup(hass)
    hass.config_entries.async_update_subentry(
        entry,
        subentries_of(entry, TASK_SUBENTRY_TYPE)[0],
        data={"kind": "math", "payload": {"question": "7 + 4 = ?", "operands": (7, 4)}},
    )
    with pytest.raises(ServiceValidationError, match="plain JSON"):
        _call(hass, SERVICE_EXPORT_CONFIG, {}, response=True)

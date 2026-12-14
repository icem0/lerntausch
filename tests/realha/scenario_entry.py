"""
One whole entry on a **real** Home Assistant (run by ``test_real_ha_entry.py``).

Not a test module itself: ``tests/ha/conftest.py`` installs the fake core into
``sys.modules`` of the pytest process, so the scenario runs in a subprocess
with a fresh config directory. It drives what the shim used to hide:

* the user flow creates the entry, a second flow aborts (``single_config_entry``);
* a child subentry reloads the entry and creates its three entities;
* ``number.set_value``/``button.press`` from a child account are refused, from a
  parent they work (core hands the entity the caller's context);
* the clock carries the offset of the Home Assistant zone, the offer plans the
  timer for its deadline;
* a transition's bundled write is still read back before it hit the disk;
* the WebSocket commands and services are registered; the entry unloads cleanly.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import UTC, datetime, timedelta
from types import MappingProxyType

from homeassistant import auth, bootstrap, config_entries, core, loader
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState, ConfigSubentry
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component


def check(condition: object, message: str) -> None:
    """Fail the scenario with ``message`` unless ``condition`` holds."""
    if not condition:
        raise AssertionError(message)


async def _hass(config_dir: str) -> HomeAssistant:
    """Start a minimal real core: registries, config entries, accounts."""
    hass = HomeAssistant(config_dir)
    loader.async_setup(hass)
    hass.config.components = set()
    hass.config.skip_pip = True
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    check(await bootstrap.async_load_base_functionality(hass), "base functionality")
    hass.auth = await auth.auth_manager_from_config(hass, [], [])
    hass.set_state(core.CoreState.running)
    return hass


async def _refused(hass: HomeAssistant, domain: str, service: str, data: dict, user: str) -> bool:
    """Return whether the call as ``user`` is refused for the parent-only rule."""
    try:
        await hass.services.async_call(
            domain, service, data, blocking=True, context=Context(user_id=user)
        )
    except ServiceValidationError as err:
        return "parent" in str(err)
    return False


async def main(config_dir: str) -> None:
    """Run the scenario."""
    hass = await _hass(config_dir)
    parent = await hass.auth.async_create_user("Parent", group_ids=["system-admin"])
    kid = await hass.auth.async_create_user("Ada", group_ids=["system-users"])
    check(await async_setup_component(hass, "lerntausch", {}), "component set up")
    services = hass.services.async_services().get("lerntausch", {})
    check("lerntausch_offer_challenge" in services, f"services: {sorted(services)}")
    commands = hass.data.get("websocket_api", {})
    for command in ("lerntausch/get_state", "lerntausch/export_tasks", "lerntausch/import_tasks"):
        check(command in commands, f"WS command {command}")

    flow = await hass.config_entries.flow.async_init("lerntausch", context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"title": "Fam"})
    check(result["type"] == "create_entry", result)
    entry = result["result"]
    await hass.async_block_till_done()
    check(entry.state is ConfigEntryState.LOADED, entry.state)

    second = await hass.config_entries.flow.async_init(
        "lerntausch", context={"source": SOURCE_USER}
    )
    check(second["type"] == "abort", second)
    check(second["reason"] == "single_instance_allowed", second)

    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data=MappingProxyType({"name": "Ada", "ha_user_id": kid.id}),
            subentry_type="child",
            title="Ada",
            unique_id="ada",
        ),
    )
    await hass.async_block_till_done()
    check(entry.state is ConfigEntryState.LOADED, f"reloaded: {entry.state}")
    registry = er.async_get(hass)
    ids = [e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)]
    check(len(ids) == 3, ids)
    number = next(i for i in ids if i.startswith("number."))
    button = next(i for i in ids if i.startswith("button."))
    sensor = next(i for i in ids if i.startswith("sensor."))

    check(
        await _refused(hass, "number", "set_value", {"entity_id": number, "value": 1}, kid.id),
        "a child may not set the own grade",
    )
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": number, "value": 4},
        blocking=True,
        context=Context(user_id=parent.id),
    )
    check(hass.states.get(number).state == "4", hass.states.get(number))
    check(
        await _refused(hass, "button", "press", {"entity_id": button}, kid.id),
        "a child may not offer itself a task",
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": button}, blocking=True, context=Context(user_id=parent.id)
    )
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    # The offer waits for its bundled write; a reload from the store must
    # still see it (core answers with the pending document).
    await coordinator.async_update(entry)
    check(len(coordinator.state.challenges) == 1, coordinator.state.challenges)
    clock = coordinator.clock()
    check(clock.endswith(("+01:00", "+02:00")), f"the clock has the Berlin offset: {clock}")
    due = hass.states.get(sensor).attributes.get("challenge_due_at")
    check(isinstance(due, str), hass.states.get(sensor))
    planned = coordinator.wakeup_timer.planned
    expected = datetime.fromisoformat(due).astimezone(UTC) + timedelta(seconds=1)
    check(planned == expected, f"timer {planned} for the deadline {due}")

    check(await hass.config_entries.async_unload(entry.entry_id), "unloaded")
    check(entry.state is ConfigEntryState.NOT_LOADED, entry.state)
    check(coordinator.wakeup_timer.planned is None, "the timer is cancelled")
    await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))

"""
A shared child notify target must not stop the entry from loading (v0.33.1).

v0.32.0 refused a duplicate notify target with a ``ValueError`` while the
coordinator derived the child subentries from the entry. An existing pair of
children with the same target (for example the old ``notify`` service) then
failed the whole config-entry setup, so neither child worked at all.

The entry now loads: the first child in subentry order keeps the target, the
other children get no note, and a repair note names the shared target. The
child form refuses a duplicate as a form error instead of writing it.
"""

from __future__ import annotations

import asyncio

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import async_setup, async_setup_entry
from custom_components.lerntausch.const import DOMAIN, NOTIFY_DOMAIN
from custom_components.lerntausch.logic import (
    Child,
    Rule,
    State,
    generate_math_task,
)
from custom_components.lerntausch.notify.notes import notification_tag
from custom_components.lerntausch.notify.targets import (
    child_notify_targets,
    notify_targets,
)
from custom_components.lerntausch.storage import async_save_state

T0 = "2026-12-03T16:00:00"
TASK = generate_math_task(3, seed=17)
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=(TASK.task_id,),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
STATE = State(
    children=(
        Child(child_id="ada", name="Ada", grade=3),
        Child(child_id="bo", name="Bo", grade=5),
    ),
    tasks=(TASK,),
    rules=(RULE,),
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def with_shared_target(target: str = "mobile_app_tablet") -> ConfigEntry:
    """Return an entry whose two children both name the same notify target."""
    entry = ConfigEntry("eid", {"title": "Family"})
    entry.domain = DOMAIN
    for child_id in ("ada", "bo"):
        subentry = ConfigSubentry(
            data={
                "name": child_id.title(),
                "ha_user_id": None,
                "birth_year": None,
                "school_type": None,
                "notify_service": target,
            },
            subentry_type="child",
            title=child_id.title(),
            unique_id=child_id,
        )
        entry.subentries[subentry.subentry_id] = subentry
    return entry


def test_a_duplicate_notify_target_does_not_break_entry_setup() -> None:
    """The reported entry loads again, with both children and a repair note."""
    hass = HomeAssistant()
    entry = with_shared_target()
    asyncio.run(hass.config_entries.async_add(entry))
    asyncio.run(async_save_state(hass, STATE))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    coordinator = hass.data[DOMAIN][entry.entry_id]
    expect(
        {child.child_id for child in coordinator.state.children} == {"ada", "bo"},
        "both children are derived despite the shared target",
    )
    expect(
        any(
            issue.startswith("child_notify_target_shared: mobile_app_tablet (ada, bo)")
            for issue in coordinator.repair_issues
        ),
        f"the shared target is reported: {coordinator.repair_issues}",
    )


def test_only_the_first_child_keeps_a_shared_notify_target() -> None:
    """One target never delivers the notes of two children."""
    entry = with_shared_target("notify.mobile_app_tablet")
    targets, issues = child_notify_targets(entry)
    expect(
        targets == {"ada": "mobile_app_tablet"},
        "the first child keeps the service, normalized to its bare name",
    )
    expect(notify_targets(entry) == targets, "delivery uses the same safe mapping")
    expect(
        issues == ("child_notify_target_shared: mobile_app_tablet (ada, bo)",),
        f"the duplicate is reported once: {issues}",
    )


def test_a_shared_target_receives_only_the_first_childs_note() -> None:
    """The second child's note stays away from the device of the first."""
    hass = HomeAssistant()
    delivered: list[dict[str, object]] = []

    def deliver(call_data: dict[str, object]) -> None:
        """Record one notification the shared target received."""
        delivered.append(call_data)

    hass.services.async_register(NOTIFY_DOMAIN, "mobile_app_tablet", deliver)
    entry = with_shared_target()
    asyncio.run(hass.config_entries.async_add(entry))
    asyncio.run(async_save_state(hass, STATE))
    asyncio.run(async_setup(hass, {}))
    asyncio.run(async_setup_entry(hass, entry))
    pushed = [
        data for data in delivered
        if isinstance(data.get("data"), dict)
        and str(data["data"].get("tag", "")).startswith(f"lerntausch_{entry.entry_id}_")
    ]
    expect(len(pushed) == 1, f"one note reached the shared target, got {len(pushed)}")
    expect(
        pushed[0]["data"]["tag"] == notification_tag(entry.entry_id, "offer", "ada"),
        "and it is the first child's note",
    )

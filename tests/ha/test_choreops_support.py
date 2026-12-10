"""
Tests for the AP77 guards: KidsChores and the ChoreOps version floor.

LernTausch speaks **one** domain: ``choreops``. Two things can be wrong around
that, and both of them must be **notes** on the coordinator -- never errors and
never a reason to keep the entry from loading:

* a config entry of the legacy domain ``kidschores`` is still set up
  (``kidschores_detected``);
* the installed ChoreOps is older than **1.6.0**
  (``choreops_version_unsupported``).

These tests drive the real coordinator and the real WebSocket surface and pin:

* the **KidsChores** note appears and the entry keeps loading;
* the **version** note appears for a release below the floor and not for one at
  or above it -- and the comparison is by numbers, not by strings;
* a version that cannot be read is **reported**, never a crash;
* a Home Assistant with **neither** ChoreOps nor KidsChores gets **no** note at
  all -- a user who does not want ChoreOps must not be nagged;
* the notes reach the parent's WebSocket document, the path the other repair
  issues take.
"""

from __future__ import annotations

import asyncio

from conftest import User
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection
from homeassistant.config_entries import ConfigSubentry

from custom_components.lerntausch import async_setup, async_setup_entry
from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import CHILD_SUBENTRY_TYPE
from custom_components.lerntausch.websocket_api import CMD_GET_STATE, register_commands

#: The domain of the legacy integration LernTausch does not connect to any more.
KIDSCHORES_DOMAIN = "kidschores"

#: The domain of the integration LernTausch speaks to.
CHOREOPS_DOMAIN = "choreops"

#: The release of ChoreOps the bridge is written against.
FLOOR = "1.6.0"

ADMIN = User("u-admin", name="Parent", is_admin=True)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _entry(hass: HomeAssistant) -> ConfigEntry:
    """Return a LernTausch entry with one child, as the setup would create it."""
    entry = ConfigEntry("eid", {"title": "Familie"})
    entry.domain = DOMAIN
    asyncio.run(hass.config_entries.async_add(entry))
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            {"name": "Ada", "ha_user_id": None},
            CHILD_SUBENTRY_TYPE,
            "Ada",
            unique_id="c1",
        ),
    )
    return entry


def _other_entry(hass: HomeAssistant, domain: str, version: str = "") -> ConfigEntry:
    """Return a config entry of another domain, as core would hold it."""
    entry = ConfigEntry(f"{domain}-1", {"title": domain})
    entry.domain = domain
    entry.version = version
    asyncio.run(hass.config_entries.async_add(entry))
    return entry


def _coordinator(hass: HomeAssistant, entry: ConfigEntry) -> LernTauschCoordinator:
    """Return the coordinator of an entry, loaded the way the setup loads it."""
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_new(entry))
    return coordinator


def _notes(coordinator: LernTauschCoordinator, key: str) -> list[str]:
    """Return the repair notes of the coordinator that carry ``key``."""
    return [note for note in coordinator.repair_issues if note.startswith(f"{key}:")]


def test_a_kidschores_entry_is_reported() -> None:
    """A loaded KidsChores entry is a note -- and the entry keeps loading."""
    hass = HomeAssistant()
    _other_entry(hass, KIDSCHORES_DOMAIN)
    entry = _entry(hass)
    asyncio.run(async_setup(hass, {}))
    expect(asyncio.run(async_setup_entry(hass, entry)) is True, "the entry loads")
    coordinator = hass.data[DOMAIN][entry.entry_id]
    notes = _notes(coordinator, "kidschores_detected")
    expect(len(notes) == 1, "the legacy entry is reported")
    expect("kidschores" in notes[0], "the note names the legacy domain")


def test_a_kidschores_entry_does_not_stop_the_entry() -> None:
    """The note is a note: the coordinator still holds its state."""
    hass = HomeAssistant()
    _other_entry(hass, KIDSCHORES_DOMAIN)
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    expect(len(coordinator.state.children) == 1, "the child is still there")
    expect(len(_notes(coordinator, "kidschores_detected")) == 1, "and the note is there")


def test_a_supported_version_is_not_reported() -> None:
    """A ChoreOps at or above the floor is not reported."""
    for version in ("1.6.0", "1.7.2", "2.0.0"):
        hass = HomeAssistant()
        _other_entry(hass, CHOREOPS_DOMAIN, version)
        entry = _entry(hass)
        coordinator = _coordinator(hass, entry)
        expect(
            not _notes(coordinator, "choreops_version_unsupported"),
            f"ChoreOps {version} is supported",
        )


def test_an_older_version_is_reported() -> None:
    """A ChoreOps below the floor is reported -- as a note."""
    # **1.5.2** is the release that proves the floor is not a capability: it
    # already offers `approve_reward`, `disapprove_reward` and `apply_bonus`
    # **and** the `_reward_status` sensor (checked against the real sources on
    # 2026-12-10). A version check that only looked at the services would miss
    # it -- so the version itself decides.
    for version in ("1.5.3", "1.5.2", "1.0.0", "0.9.0"):
        hass = HomeAssistant()
        _other_entry(hass, CHOREOPS_DOMAIN, version)
        entry = _entry(hass)
        coordinator = _coordinator(hass, entry)
        notes = _notes(coordinator, "choreops_version_unsupported")
        expect(len(notes) == 1, f"ChoreOps {version} is reported")
        expect(version in notes[0], "the note names the version it found")


def test_the_versions_are_compared_as_numbers() -> None:
    """``1.10.0`` is newer than ``1.6.0`` -- a string comparison says otherwise."""
    hass = HomeAssistant()
    _other_entry(hass, CHOREOPS_DOMAIN, "1.10.0")
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    expect(
        not _notes(coordinator, "choreops_version_unsupported"),
        "1.10.0 is newer than the floor",
    )


def test_an_unreadable_version_is_reported() -> None:
    """A version nobody can read is reported -- never a crash."""
    for version in ("unknown", ""):
        hass = HomeAssistant()
        _other_entry(hass, CHOREOPS_DOMAIN, version)
        entry = _entry(hass)
        coordinator = _coordinator(hass, entry)
        notes = _notes(coordinator, "choreops_version_unsupported")
        expect(len(notes) == 1, f"the version {version!r} is reported")


def test_without_choreops_there_is_no_note() -> None:
    """A Home Assistant without ChoreOps and without KidsChores gets no note."""
    hass = HomeAssistant()
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    expect(coordinator.repair_issues == (), "nothing is reported")


def test_the_notes_reach_the_parent_view() -> None:
    """The notes travel to the parent over the WebSocket, like the other ones."""
    hass = HomeAssistant()
    _other_entry(hass, KIDSCHORES_DOMAIN)
    _other_entry(hass, CHOREOPS_DOMAIN, "1.5.3")
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    register_commands(hass)
    payload = asyncio.run(
        hass.websocket.async_handle_message(
            hass,
            {"id": 1, "type": CMD_GET_STATE},
            Connection(ADMIN),
        ),
    )
    issues = payload["repair_issues"]  # type: ignore[index]
    expect(
        any(note.startswith("kidschores_detected:") for note in issues),
        "the KidsChores note is in the parent's view",
    )
    expect(
        any(note.startswith("choreops_version_unsupported:") for note in issues),
        "the version note is in the parent's view",
    )

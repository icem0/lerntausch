"""
Tests for the AP77 guards: KidsChores and the ChoreOps version floor.

LernTausch speaks **one** domain: ``choreops``. Two things can be wrong around
that, and both of them must be **notes** on the coordinator -- never errors and
never a reason to keep the entry from loading:

* a config entry of the legacy domain ``kidschores`` is still set up
  (``kidschores_detected``);
* the installed ChoreOps is older than **1.6.0**
  (``choreops_version_unsupported``).

The version is read the way core reads it: out of the **manifest of the
installed integration**, through core's loader
(``homeassistant.loader.async_get_integration``) -- not out of the config
entry, whose ``version`` is the schema version of the *entry*. The release is
therefore **registered** per domain in the shim's loader map, exactly the way
a test registers a service or an entity.

These tests drive the real coordinator and the real WebSocket surface and pin:

* the **KidsChores** note appears and the entry keeps loading;
* the **version** note appears for a release below the floor and not for one at
  or above it -- and the comparison is by numbers, not by strings;
* the release **1.5.2** -- which offers the very services and the very sensor
  the bridge uses, and therefore cannot be told apart by the public surface --
  is reported as well: the floor is driven by the manifest, not by a probe;
* a version that cannot be read is **reported**, never a crash;
* a ChoreOps that is **not set up** gets no note at all -- a user who does not
  want ChoreOps must not be nagged;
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
from custom_components.lerntausch.logic import (
    CHILD_SUBENTRY_TYPE,
    CHOREOPS_REWARD_SUBENTRY_TYPE,
)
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


def _entry(hass: HomeAssistant, *, uses_choreops: bool = True) -> ConfigEntry:
    """
    Return a LernTausch entry with one child, as the setup would create it.

    By default the entry **uses** ChoreOps (it holds a ChoreOps reward): the
    support notes are only for an entry that uses the optional link (v0.8.1).
    """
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
    if uses_choreops:
        hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                {"choreops_entry_id": "choreops-1", "reward_name": "Eis"},
                CHOREOPS_REWARD_SUBENTRY_TYPE,
                "Eis",
                unique_id="choreops_reward:garden",
            ),
        )
    return entry


def _kidschores_entry(hass: HomeAssistant) -> ConfigEntry:
    """Return a config entry of the legacy domain, as core would hold it."""
    entry = ConfigEntry("kidschores-1", {"title": "KidsChores"})
    entry.domain = KIDSCHORES_DOMAIN
    entry.title = "KidsChores"
    asyncio.run(hass.config_entries.async_add(entry))
    return entry


def _choreops(hass: HomeAssistant, release: str | None) -> ConfigEntry:
    """
    Set ChoreOps up with the given release installed (the shim's loader map).

    Core reads the release out of the ``manifest.json`` of the installed
    custom component; the shim cannot read a manifest that is not in this
    repository, so the test states it. ``None`` is a manifest that names no
    version at all.
    """
    entry = ConfigEntry("choreops-1", {"title": "ChoreOps"})
    entry.domain = CHOREOPS_DOMAIN
    entry.title = "ChoreOps"
    asyncio.run(hass.config_entries.async_add(entry))
    hass.installed_integrations()[CHOREOPS_DOMAIN] = release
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
    _kidschores_entry(hass)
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
    _kidschores_entry(hass)
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    expect(len(coordinator.state.children) == 1, "the child is still there")
    expect(len(_notes(coordinator, "kidschores_detected")) == 1, "and the note is there")


def test_a_supported_version_is_not_reported() -> None:
    """A ChoreOps at or above the floor is not reported."""
    for release in ("1.6.0", "1.7.2", "2.0.0"):
        hass = HomeAssistant()
        _choreops(hass, release)
        entry = _entry(hass)
        coordinator = _coordinator(hass, entry)
        expect(
            not _notes(coordinator, "choreops_version_unsupported"),
            f"ChoreOps {release} is supported",
        )


def test_an_older_version_is_reported() -> None:
    """A ChoreOps below the floor is reported -- as a note."""
    for release in ("1.5.3", "1.0.0", "0.9.0"):
        hass = HomeAssistant()
        _choreops(hass, release)
        entry = _entry(hass)
        coordinator = _coordinator(hass, entry)
        notes = _notes(coordinator, "choreops_version_unsupported")
        expect(len(notes) == 1, f"ChoreOps {release} is reported")
        expect(release in notes[0], "the note names the version it found")


def test_the_release_1_5_2_is_reported() -> None:
    """
    The release **1.5.2** is reported too.

    1.5.2 offers the very services and the very reward-status sensor the
    bridge uses, so the public surface cannot tell it apart from 1.6.0. The
    floor is therefore driven by the **manifest** -- and the manifest of 1.5.2
    says 1.5.2.
    """
    hass = HomeAssistant()
    _choreops(hass, "1.5.2")
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    notes = _notes(coordinator, "choreops_version_unsupported")
    expect(len(notes) == 1, "ChoreOps 1.5.2 is reported")
    expect("1.5.2" in notes[0], "the note names the release it found")


def test_the_versions_are_compared_as_numbers() -> None:
    """``1.10.0`` is newer than ``1.6.0`` -- a string comparison says otherwise."""
    hass = HomeAssistant()
    _choreops(hass, "1.10.0")
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    expect(
        not _notes(coordinator, "choreops_version_unsupported"),
        "1.10.0 is newer than the floor",
    )


def test_an_unreadable_version_is_reported() -> None:
    """A version nobody can read is reported -- never a crash."""
    for release in ("unknown", ""):
        hass = HomeAssistant()
        _choreops(hass, release)
        entry = _entry(hass)
        coordinator = _coordinator(hass, entry)
        notes = _notes(coordinator, "choreops_version_unsupported")
        expect(len(notes) == 1, f"the version {release!r} is reported")


def test_a_missing_version_is_reported() -> None:
    """A manifest that names no version is reported -- never a crash."""
    hass = HomeAssistant()
    _choreops(hass, None)
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    notes = _notes(coordinator, "choreops_version_unsupported")
    expect(len(notes) == 1, "the missing version is reported")


def test_an_integration_that_is_gone_is_reported() -> None:
    """A ChoreOps entry whose integration is gone is reported -- never a crash."""
    hass = HomeAssistant()
    entry = ConfigEntry("choreops-1", {"title": "ChoreOps"})
    entry.domain = CHOREOPS_DOMAIN
    entry.title = "ChoreOps"
    asyncio.run(hass.config_entries.async_add(entry))
    lerntausch = _entry(hass)
    coordinator = _coordinator(hass, lerntausch)
    notes = _notes(coordinator, "choreops_version_unsupported")
    expect(len(notes) == 1, "the missing integration is reported")


def test_without_choreops_there_is_no_note() -> None:
    """A Home Assistant without ChoreOps and without KidsChores gets no note."""
    hass = HomeAssistant()
    entry = _entry(hass, uses_choreops=False)
    coordinator = _coordinator(hass, entry)
    expect(coordinator.repair_issues == (), "nothing is reported")


def test_a_choreops_that_is_not_set_up_is_not_reported() -> None:
    """An installed ChoreOps nobody configured is not judged -- there is no link."""
    hass = HomeAssistant()
    hass.installed_integrations()[CHOREOPS_DOMAIN] = "1.5.2"
    entry = _entry(hass)
    coordinator = _coordinator(hass, entry)
    expect(
        not _notes(coordinator, "choreops_version_unsupported"),
        "a ChoreOps that is not set up is not reported",
    )


def test_the_notes_reach_the_parent_view() -> None:
    """The notes travel to the parent over the WebSocket, like the other ones."""
    hass = HomeAssistant()
    _kidschores_entry(hass)
    _choreops(hass, "1.5.3")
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


def test_an_entry_without_choreops_hears_nothing_about_it() -> None:
    """The link is optional: without a ChoreOps subentry there is no support note."""
    hass = HomeAssistant()
    _kidschores_entry(hass)
    _choreops(hass, "1.5.3")
    entry = _entry(hass, uses_choreops=False)
    coordinator = _coordinator(hass, entry)
    expect(
        not any(note.startswith(("kidschores", "choreops")) for note in coordinator.repair_issues),
        "an entry that does not use ChoreOps gets no ChoreOps note",
    )

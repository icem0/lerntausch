"""
The two guards of the ChoreOps support.

LernTausch speaks **one** domain: ``choreops``. Two things can be wrong
around that, and both of them are **notes** on the coordinator
(``repair_issues``) -- never errors and never a reason to keep the entry from
loading:

* a config entry of the legacy domain ``kidschores`` is still set up.
  LernTausch does not connect to KidsChores any more; the way out is the
  migration ChoreOps brings with it (it imports the legacy storage keys when
  it is set up). The note is ``kidschores_detected``.
* the installed ChoreOps is older than **1.6.0** -- the release the
  ChoreOps connection was written and tested against. The note is
  ``choreops_version_unsupported``.

Both are read through the **public surface** of the running Home Assistant
(§13.4's last Leitplanke): the config entries core knows about
(``hass.config_entries.async_entries``) and the manifest of the installed
ChoreOps, which is public metadata -- the release the Home Assistant UI shows
next to the integration. Nothing is imported out of
``custom_components/choreops`` and nothing of its storage is read.

**The version.** The release of the installed ChoreOps is read through core's
loader (``homeassistant.loader.async_get_integration``), which resolves the
integration and hands out its manifest. The release is compared as **numbers**:
``1.10.0`` is newer than ``1.6.0``, which a string comparison gets wrong. A
version that cannot be read is reported rather than guessed -- the connection
needs the floor, and an unreadable version does not show that the floor is
met.

A ChoreOps that is **not set up** is not reported at all: nobody configured
it, so there is no release to judge and no connection that could need one.
A broken instance -- set up, but not answering -- is not this guard's business
either; it surfaces as the note ``choreops_link_broken`` when the bridge calls
it.

The floor is a **policy**, not a capability the public surface can prove: the
release 1.5.2 already offers ``approve_reward``, ``disapprove_reward`` and
``apply_bonus`` and the reward-status sensor with the same shape. So the
**services** of ChoreOps are *not* a version signal -- a missing service is a
broken instance, not an old one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.loader import IntegrationNotFound, async_get_integration

from .choreops_report import CHOREOPS_DOMAIN
from .content_store import subentries_of
from .coordinator_config import apply_choreops_links
from .coordinator_rewards import known_privileges
from .logic import (
    CHOREOPS_REWARD_SUBENTRY_TYPE,
    CHOREOPS_SUBENTRY_TYPE,
    choreops_enabled_from_options,
)

if TYPE_CHECKING:
    from homeassistant import HomeAssistant
    from homeassistant.config_entries import ConfigEntry

    from .coordinator import LernTauschCoordinator
    from .logic import ChoreOpsLink

__all__ = [
    "CHOREOPS_MIN_VERSION",
    "KIDSCHORES_DOMAIN",
    "NOTE_KIDSCHORES",
    "NOTE_VERSION",
    "apply_choreops",
    "choreops_in_use",
    "choreops_version_notes",
    "kidschores_notes",
    "parse_version",
    "support_notes",
    "version_at_least",
]

#: The domain of the legacy integration LernTausch does not connect to any more.
KIDSCHORES_DOMAIN = "kidschores"

#: The oldest ChoreOps release LernTausch can be connected to.
CHOREOPS_MIN_VERSION: tuple[int, ...] = (1, 6, 0)

#: The repair note of a legacy KidsChores entry that is still set up.
NOTE_KIDSCHORES = "kidschores_detected"

#: The repair note of a ChoreOps that is older than the version floor.
NOTE_VERSION = "choreops_version_unsupported"

#: The version floor as it is written in a note.
MIN_VERSION_TEXT = ".".join(str(part) for part in CHOREOPS_MIN_VERSION)

#: What the floor means, as a note reads it.
_FLOOR_HINT = (
    "the release the ChoreOps connection was written and tested against "
    "(update ChoreOps and reload the LernTausch entry)"
)


def parse_version(text: str) -> tuple[int, ...] | None:
    """
    Return the dotted version as numbers, or ``None`` when it is not one.

    ``"1.6.0"`` becomes ``(1, 6, 0)``; ``"unknown"`` and ``""`` are no
    version at all. Nothing is guessed: a text that does not parse is
    reported as unreadable rather than read as some version.
    """
    parts = text.strip().split(".")
    if not parts or any(not part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


def version_at_least(
    version: tuple[int, ...],
    floor: tuple[int, ...],
) -> bool:
    """
    Say whether the version reaches the floor -- as numbers, not as strings.

    The shorter tuple is padded with zeros, so ``1.6`` and ``1.6.0`` are the
    same release, and ``1.10.0`` is newer than ``1.6.0`` (a string comparison
    would say the opposite).
    """
    length = max(len(version), len(floor))
    padded = version + (0,) * (length - len(version))
    base = floor + (0,) * (length - len(floor))
    return padded >= base


def kidschores_notes(hass: HomeAssistant) -> tuple[str, ...]:
    """
    Return the note about a legacy KidsChores entry, if one is set up.

    The entry itself is left alone: LernTausch neither calls it nor reads
    anything of it. The note only says that the way out is the migration
    ChoreOps brings with it.
    """
    entries = hass.config_entries.async_entries(KIDSCHORES_DOMAIN)
    if not entries:
        return ()
    titles = ", ".join(entry.title or entry.entry_id for entry in entries)
    return (
        f"{NOTE_KIDSCHORES}: a config entry of the legacy domain "
        f"'{KIDSCHORES_DOMAIN}' is set up ({titles}); LernTausch does not "
        "connect to KidsChores -- ChoreOps imports the legacy storage keys "
        "when it is set up",
    )


async def choreops_version_notes(hass: HomeAssistant) -> tuple[str, ...]:
    """
    Return the note about an installed ChoreOps that is older than the floor.

    Two things have to hold before the release is judged at all:

    * a ChoreOps **instance** exists -- the same notion the rest of the
      integration uses (:func:`custom_components.lerntausch.choreops_entities.choreops_installed`):
      without a ChoreOps there is nothing to connect to, and a user who does
      not want ChoreOps must not be nagged about a version;
    * the release is read from the **manifest of the installed integration**,
      the way the Home Assistant UI reads it -- *not* from the config entry,
      which carries the schema version of the entry and not the release of
      the integration that created it. An update of ChoreOps keeps the entry
      and changes the manifest, and only the manifest tells the truth.
    """
    if not hass.config_entries.async_entries(CHOREOPS_DOMAIN):
        return ()
    try:
        integration = await async_get_integration(hass, CHOREOPS_DOMAIN)
    except IntegrationNotFound:
        # The instance is set up, but the integration behind it is gone: its
        # release cannot be read, and an unreadable release is reported
        # rather than guessed.
        return (
            f"{NOTE_VERSION}: the ChoreOps entry is set up, but its "
            f"integration cannot be found, so its release cannot be read -- "
            f"LernTausch needs {MIN_VERSION_TEXT} or newer",
        )
    except Exception as err:  # noqa: BLE001 -- a broken loader must not break the entry
        return (
            f"{NOTE_VERSION}: the release of the installed ChoreOps cannot "
            f"be read ({err}) -- LernTausch needs {MIN_VERSION_TEXT} or newer",
        )
    release = _release_of(integration)
    if release is None:
        return (
            f"{NOTE_VERSION}: the installed ChoreOps names no version -- "
            f"LernTausch needs {MIN_VERSION_TEXT} or newer",
        )
    parsed = parse_version(release)
    if parsed is None:
        return (
            f"{NOTE_VERSION}: the installed ChoreOps reports the version "
            f"{release!r}, which cannot be read -- LernTausch needs "
            f"{MIN_VERSION_TEXT} or newer",
        )
    if not version_at_least(parsed, CHOREOPS_MIN_VERSION):
        return (
            f"{NOTE_VERSION}: the installed ChoreOps is {release}; LernTausch "
            f"needs {MIN_VERSION_TEXT} or newer -- {_FLOOR_HINT}",
        )
    return ()


def _release_of(integration: object) -> str | None:
    """
    Return the version the integration's manifest names, if it names one.

    Core's ``Integration.version`` is the manifest's ``version`` key, parsed as
    an ``AwesomeVersion`` -- which is a ``str``, so the plain text of it is the
    version to read.
    """
    version = getattr(integration, "version", None)
    if version is None:
        return None
    return str(version)


async def support_notes(hass: HomeAssistant) -> tuple[str, ...]:
    """
    Return the notes of the two guards of the ChoreOps support.

    Both are notes on the entry, not errors: the entry keeps loading and the
    mapping stays as it is.
    """
    notes = list(kidschores_notes(hass))
    notes.extend(await choreops_version_notes(hass))
    return tuple(notes)


async def apply_choreops(
    coordinator: LernTauschCoordinator,
    entry: ConfigEntry,
) -> tuple[str, ...]:
    """
    Take the ChoreOps half of the entry over and return the notes on it.

    The ``choreops_link`` subentries are *config*, like a
    parent and a reward: they never reach the stored ``State`` and
    they grant no right. The reading is in
    :func:`custom_components.lerntausch.coordinator_config.apply_choreops_links`.

    Since **AP77** the notes also carry the two guards of the support: a legacy
    ``kidschores`` entry and an installed ChoreOps below the version floor
    1.6.0.

    The work lives here so that ``coordinator.py`` stays under the
    repository's 400-line budget.

    The link is **optional** (v0.8.1): switched off in the options, the
    entry holds no mapping and says nothing about ChoreOps; an entry without
    any ChoreOps subentry gets no support notes either -- whoever does not
    use ChoreOps hears nothing about it.
    """
    links: tuple[ChoreOpsLink, ...] = ()
    if not choreops_enabled_from_options(entry.options):
        coordinator.choreops_links = links
        return ()
    links, issues = apply_choreops_links(
        entry,
        [child.child_id for child in coordinator.state.children],
        sorted(known_privileges(coordinator.state, entry)),
    )
    coordinator.choreops_links = links
    if not choreops_in_use(entry):
        return issues
    return issues + await support_notes(coordinator.hass)


def choreops_in_use(entry: ConfigEntry) -> bool:
    """Say whether the entry holds any ChoreOps subentry (mapping or reward)."""
    return any(
        subentries_of(entry, kind)
        for kind in (CHOREOPS_SUBENTRY_TYPE, CHOREOPS_REWARD_SUBENTRY_TYPE)
    )

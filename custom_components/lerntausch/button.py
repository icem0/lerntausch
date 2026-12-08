"""
Offer button per child (AP17).

One ``button.offer_challenge`` per **child config subentry**, registered with that
subentry's ``config_subentry_id`` below the child device AP15 created -- pressing
it asks the child's rotation for a new challenge. The press does not implement a
challenge rule a second time: it calls the ``lerntausch_offer_challenge`` *service*
AP12 registered (:data:`custom_components.lerntausch.const.SERVICE_OFFER_CHALLENGE`),
which owns the validation, the workflow transition and the save, so an action from
the actions UI, a WebSocket command from a child's browser and this button all
land in the same handler and cannot drift apart (``docs/entities_notifications.md``
§2 gives the entity surface, WORKINGPLAN §5 rule 4 keeps it to public entry points).

``ButtonEntity`` marks ``_async_press_action`` ``@final`` and has it record the
press timestamp as the button's state before awaiting :meth:`async_press`
(``components/button/entity.py``:88), so a subclass overrides ``async_press``
only -- and nothing else here, since this button has no count, duration or
brightness knob to model. There is no ``available`` rule either: what a press may
do is decided once, in the workflow, so a press that is not allowed now fails the
same way a WebSocket ``challenge_offer`` does (``services.py`` keeps that
``ValueError`` of the layer boundary visible).

A child-facing notification follows the press, and only the press: pushing one
needs a coroutine, while the coordinator's push seam is a ``@callback``
(:func:`custom_components.lerntausch.notify_helper.push_child_notifications` is
``async`` because core's notify services are -- ``docs/entities_notifications.md``
§3). That asymmetry is a documented caveat, not a silent one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import ConfigEntryError

from .const import (
    DOMAIN,
    SERVICE_OFFER_CHALLENGE,
)
from .coordinator import LernTauschCoordinator
from .entities import child_device_entry, child_subentries
from .notify_helper import push_child_notifications

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

__all__ = [
    "CHILD_KEY",
    "CONFIG_ENTRY_KEY",
    "LerntauschOfferEntity",
    "async_setup_entry",
    "async_unload_entry",
]

# The two keys the handler of ``lerntausch_offer_challenge`` addresses a call by;
# ``services.py`` ACTION_FIELDS has the same pair, and a test checks that they
# cannot drift apart.
CHILD_KEY = "child_id"
CONFIG_ENTRY_KEY = "config_entry_id"


class LerntauschOfferEntity(ButtonEntity):
    """One child's offer button, below that child's device."""

    _attr_has_entity_name = True
    _attr_translation_key = "offer_challenge"
    # No entity_category: a press is an action the user is meant to take, while
    # core keeps CONFIG and DIAGNOSTIC for what an integration configures or
    # reports (homeassistant/const.py:1026), which the grade knob is.
    _attr_should_poll = False

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: LernTauschCoordinator,
        entry_id: str,
        child_id: str,
    ) -> None:
        """Bind the button to one child of one config entry."""
        self._coordinator = coordinator
        self._child_id = child_id
        self._entry_id = entry_id
        self._attr_unique_id = f"{entry_id}-{child_id}-offer_challenge"
        # The child device already exists (AP15's seam); an entity that passed a
        # device_info instead would re-create -- and silently move -- it, which
        # core reports as deprecated (§1 step 7 of the research notes).
        self.device_entry = child_device_entry(hass, entry_id, child_id)

    async def async_press(self) -> None:
        """
        Offer this child a challenge through the ``lerntausch_offer_challenge`` service.

        ``now`` stays out of the payload: the service handler is this integration's
        only wall clock and fills the timestamp itself, so a button cannot freeze
        a stale one in. ``config_entry_id`` is passed explicitly rather than left
        to the implicit singleton, which is what makes the button work with more
        than one entry.

        The press runs in the **system context**: core does not hand the press
        the context of the browser session that triggered it, so the service sees
        no account and the parent-only rule of AP31 does not fire here. That is a
        known gap of the *entity* surface (AP35/AP36 own it), and it is why the
        card offers this button to a parent only.
        """
        await self.hass.services.async_call(
            DOMAIN,
            SERVICE_OFFER_CHALLENGE,
            {CHILD_KEY: self._child_id, CONFIG_ENTRY_KEY: self._entry_id},
            blocking=True,
        )
        await push_child_notifications(
            self.hass,
            self._entry_id,
            self._coordinator.state,
            self._coordinator.clock(),
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one offer button per child config subentry of this entry."""
    coordinator = entry.runtime_data
    if not isinstance(coordinator, LernTauschCoordinator):
        msg = f"{entry.entry_id}: no LernTausch coordinator to press through"
        raise ConfigEntryError(msg)
    for child_id, subentry_id in child_subentries(entry):
        async_add_entities(
            [LerntauschOfferEntity(hass, coordinator, entry.entry_id, child_id)],
            config_subentry_id=subentry_id,
        )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Let core remove the entities; there is nothing per platform to clean up."""
    return True

"""
The config panel of the integration (**AP21**).

A **config panel** is the documented way to get an integration-owned page out of
**Settings > Devices & services** (``docs/dashboard_integration.md`` §4): the
frontend integration registers a panel with ``config_panel_domain``, the domain
of the integration, and the settings page then offers the panel at the config
entry.

The panel is a **read-only overview**: it shows the children, the tasks and the
rules of the entry at once, because the config subentries of AP15/AP16 -- one
little form per object -- make a parent open every single one to see what is
configured here. The subentries stay the way the configuration is **changed**:
a second editor in the panel could drift away from them, and the panel would
then write something the forms do not know.

**The panel is optional.** The frontend module is the same one the cards use
(``frontend_resources.py``), the panel's web component is a part of it, and
``panel_custom`` is a *core* integration that a Home Assistant without it does
not have -- so every failure on the way to the registration is reported and the
entry still sets up. A LernTausch that cannot show its own overview is still a
working LernTausch; one that refuses to set up is not.

The removal on unload is core's own: ``frontend.async_remove_panel`` takes the
panel off the frontend again (``docs/dashboard_integration.md`` §4).

**No manifest entry for ``panel_custom``.** A declared dependency is a
*requirement*: core sets it up before this integration and fails this
integration when it does not come up (``homeassistant/setup.py``,
``_async_process_dependencies``) -- and the panel is not a requirement. The
reference is legal all the same: ``panel_custom`` is one of core's allowed
components (``script/hassfest/dependencies.py``, ``ALLOWED_USED_COMPONENTS``),
so ``hassfest`` accepts the import without a manifest entry. The registration
needs nothing but the module: ``panel_custom.async_register_panel`` hands the
panel to the frontend integration and nothing else.

**One panel per run.** The url path is unique -- core's index view only knows
the *first* segment of a path (``components/frontend/__init__.py``,
``IndexView.resolve``), so a two-segment path would not be served at all -- and
therefore only the first entry of a run registers it. The panel's own config
names the entry it belongs to, so it reads that entry's document and not the
one of another family.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.frontend import async_panel_exists, async_remove_panel

from .const import DOMAIN
from .frontend_resources import async_get_frontend_assets, module_url

if TYPE_CHECKING:
    from homeassistant import ConfigEntry, HomeAssistant

__all__ = [
    "PANEL_ICON",
    "PANEL_OWNER_KEY",
    "PANEL_TITLE",
    "PANEL_URL_PATH",
    "PANEL_WEB_COMPONENT",
    "async_register_config_panel",
    "remove_config_panel",
]

_LOGGER = logging.getLogger(__name__)

#: The url path of the panel -- **one** segment, as core's index view needs.
PANEL_URL_PATH = DOMAIN
#: The web component the frontend creates for the panel.
PANEL_WEB_COMPONENT = "lerntausch-panel"
#: The title of the panel in the sidebar.
PANEL_TITLE = "LernTausch"
#: The icon of the panel in the sidebar.
PANEL_ICON = "mdi:school-outline"
#: The key on ``hass.data`` that names the entry the panel belongs to.
PANEL_OWNER_KEY = f"{DOMAIN}.panel"


async def async_register_config_panel(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Register the config panel of the entry and report whether it worked.

    The panel is registered with the **module the integration already serves**
    (``frontend_resources.py``): one bundled module carries the cards and the
    panel's web component (``docs/dashboard_integration.md`` §2), so the panel
    needs no second asset and no second registration.

    Every failure on the way is reported and swallowed: the panel is optional,
    and an integration must not fail to set up because an optional page could
    not be registered.
    """
    assets = await async_get_frontend_assets(hass)
    if assets is None:
        _LOGGER.warning(
            "lerntausch: this installation ships no frontend module, "
            "the config panel is not registered",
        )
        return False
    try:
        from homeassistant.components.panel_custom import async_register_panel
    except ImportError:
        _LOGGER.warning(
            "lerntausch: this Home Assistant has no panel_custom integration, "
            "the config panel is not registered",
        )
        return False
    if async_panel_exists(hass, PANEL_URL_PATH):
        # The path is unique, so another entry of this run owns the panel.
        _LOGGER.debug(
            "lerntausch: the config panel is already registered, "
            "the entry %s does not get one",
            entry.entry_id,
        )
        return False
    try:
        await async_register_panel(
            hass=hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_WEB_COMPONENT,
            module_url=module_url(assets),
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            # The panel lives in the settings: only an admin opens it.
            require_admin=True,
            # This is what makes the panel open from the config entry.
            config_panel_domain=DOMAIN,
            # The panel is an ordinary page and does not draw into the safe
            # area itself, so core keeps its padding around it.
            handle_safe_area=False,
            # The panel reads the document of the entry it belongs to.
            config={"config_entry_id": entry.entry_id},
        )
    except ValueError as err:
        _LOGGER.warning("lerntausch: the config panel was not registered: %s", err)
        return False
    hass.data[PANEL_OWNER_KEY] = entry.entry_id
    return True


def remove_config_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """
    Take the config panel off the frontend when its entry unloads.

    Only the entry that registered the panel removes it -- the path is unique,
    so a second entry of the same run never owns it. An unload that runs twice
    stays clean.
    """
    if hass.data.get(PANEL_OWNER_KEY) != entry.entry_id:
        return
    async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    hass.data.pop(PANEL_OWNER_KEY, None)

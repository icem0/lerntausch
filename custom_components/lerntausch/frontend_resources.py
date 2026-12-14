"""
Frontend resource registration: serving the bundled dashboard module (AP18).

The built module lives **inside** the integration folder,
``custom_components/lerntausch/frontend/lerntausch-cards.js``, and Marketplace
replaces that folder in place while Home Assistant keeps running. So a running
process must not serve the folder itself: the browser_mod lesson
(``docs/dashboard_integration.md`` §3 precedent table, §9 item 2) copies the
shipped assets into a ``TemporaryDirectory`` snapshot once per process, keeps a
``.js.gz`` sibling with them (a pre-compressed asset of the same build), and
registers the static paths against the snapshot. The snapshot is also what
makes the removal mean anything: core has no static-path removal --
:meth:`HomeAssistantHTTP.async_register_static_paths` is one-way -- so the
unload removes the module URL from the frontend, which is what takes the card
away from every dashboard, and the snapshot keeps serving until a stop-event
listener cleans it -- browser_mod's exact shape, and what makes re-adding the
entry without a restart work (``docs/dashboard_integration.md`` §9 item 2).

The verified surface (``docs/dashboard_integration.md`` §3, core
``components/frontend/__init__.py`` and ``components/http/server.py``
@2026.11.3):

* ``hass.http.async_register_static_paths([StaticPathConfig(...)])``, where
  ``StaticPathConfig`` is core's ``url_path``/``path``/``cache_headers``
  record. A dedicated prefix -- ``/lerntausch/frontend/`` -- is mandatory,
  because core registered ``/local`` as one ``StaticResource`` for ``www/``
  and aiohttp matches resources in registration order.
* ``frontend.add_extra_js_url(hass, url)`` / ``frontend.remove_extra_js_url``,
  i.e. ``UrlManager.add``/``remove`` over a frozenset keyed by
  :data:`DATA_EXTRA_MODULE_URL`, each with an ``on_change`` call that reloads
  the frontend's modules. A repeated ``add`` would keep the set but fire that
  reload pointlessly, so this module registers once per run and reads the
  manager back before it adds.

Cache safety: the URL carries ``?v=<version>`` (:data:`const.FRONTEND_VERSION`,
the release version ``manifest.json`` carries) and the asset is
served with ``cache_headers=True``, so that query is the handle that makes a
new build reach a browser at all.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from homeassistant.components.frontend import (
    DATA_EXTRA_MODULE_URL,
    UrlManager,
    add_extra_js_url,
    remove_extra_js_url,
)
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import EVENT_HOMEASSISTANT_STOP

from .const import (
    DOMAIN,
    FRONTEND_ASSET_URL_PATHS,
    FRONTEND_DIR,
    FRONTEND_MODULE_URL_PATH,
    FRONTEND_URL_BASE,
    FRONTEND_VERSION,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from typing import Any

    from homeassistant import HomeAssistant

__all__ = [
    "FrontendAssets",
    "FRONTEND_SNAPSHOT_KEY",
    "async_get_frontend_assets",
    "async_register_frontend",
    "module_url",
    "remove_frontend",
]

FRONTEND_SNAPSHOT_KEY = f"{DOMAIN}.frontend"

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class FrontendAssets:
    """
    The frontend assets of one Home Assistant process.

    ``paths`` maps a served URL path to the file in the snapshot, so the
    registration and the removal talk about the same files the copy produced.
    """

    directory: TemporaryDirectory[str]
    version: str
    paths: dict[str, str]

    def cleanup(self) -> None:
        """Remove the snapshot directory, which takes the served files away."""
        self.directory.cleanup()


def _create_asset_snapshot(hass: HomeAssistant) -> FrontendAssets | None:
    """
    Copy the shipped frontend assets into a fresh temporary directory.

    Runs in a thread through :meth:`HomeAssistant.async_add_executor_job`,
    the way core's own :meth:`async_register_static_paths` does its
    file-system work. A folder without the built module -- an integration
    installed without its frontend -- returns ``None`` and logs the reason:
    the cards are the optional half of this integration, so a missing asset
    must not fail the entry's setup (a deviation from browser_mod, which
    re-raises because its panel is the whole point of the integration).
    """
    directory = TemporaryDirectory(prefix=f"{DOMAIN}-frontend-")
    source_dir = Path(hass.config.path(f"custom_components/{DOMAIN}/{FRONTEND_DIR}"))
    paths: dict[str, str] = {}
    try:
        for url_path in FRONTEND_ASSET_URL_PATHS:
            # The URL base mirrors the asset folder, so what is left of it is the
            # name inside that folder -- and inside the snapshot.
            filename = url_path.removeprefix(f"{FRONTEND_URL_BASE}/")
            source_path = source_dir / filename
            snapshot_path = Path(directory.name) / filename
            copyfile(source_path, snapshot_path)

            # aiohttp keeps a pre-compressed sibling of an asset, so it has to
            # travel with the snapshot rather than stay in the replaced folder.
            compressed_source = source_path.with_suffix(f"{source_path.suffix}.gz")
            if compressed_source.is_file():
                copyfile(
                    compressed_source,
                    snapshot_path.with_suffix(f"{snapshot_path.suffix}.gz"),
                )
            paths[url_path] = str(snapshot_path)
    except OSError as err:
        directory.cleanup()
        _LOGGER.warning(
            "lerntausch: could not snapshot the frontend assets of %s: %s",
            source_dir,
            err,
        )
        return None
    return FrontendAssets(directory=directory, version=FRONTEND_VERSION, paths=paths)


async def async_get_frontend_assets(hass: HomeAssistant) -> FrontendAssets | None:
    """Return this process's assets, copying them once and once only."""
    assets = hass.data.get(FRONTEND_SNAPSHOT_KEY)
    if isinstance(assets, FrontendAssets):
        return assets
    assets = await hass.async_add_executor_job(_create_asset_snapshot, hass)
    if assets is None:
        return None
    hass.data[FRONTEND_SNAPSHOT_KEY] = assets

    async def async_cleanup_snapshot(_event: Mapping[str, Any]) -> None:
        """Drop the snapshot when the process stops: browser_mod's listener."""
        await hass.async_add_executor_job(assets.cleanup)

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, async_cleanup_snapshot)
    snapshot: FrontendAssets = assets
    return snapshot


def module_url(assets: FrontendAssets) -> str:
    """Return the cache-busted URL the frontend loads the bundled module from."""
    return f"{FRONTEND_MODULE_URL_PATH}?v={assets.version}"


def _loaded_module_urls(hass: HomeAssistant) -> frozenset[str]:
    """Return the module URLs core's frontend already loads."""
    manager = hass.data.get(DATA_EXTRA_MODULE_URL)
    return manager.urls if isinstance(manager, UrlManager) else frozenset()


async def async_register_frontend(hass: HomeAssistant) -> bool:
    """
    Serve the bundled module and load it on the frontend: once per run.

    Returns ``True`` when the module is registered, ``False`` when the
    integration ships no asset. Registering is idempotent by design: a second
    config entry -- or a reload of one -- keeps one snapshot, one set of static
    paths and one module URL, because the frontend's ``UrlManager`` is read
    back before anything is added. The ``RuntimeError`` guard is browser_mod's:
    a previous config-entry instance of the same process may already have
    registered the paths, and core offers no way to unregister them.
    """
    assets = await async_get_frontend_assets(hass)
    if assets is None:
        return False
    if hass.http is None:
        # No HTTP server means no static path and no URL to hand the
        # frontend; the cards are the optional half, so the entry still sets
        # up. Real installations always have the HTTP server.
        _LOGGER.warning(
            "lerntausch: this Home Assistant has no HTTP server, "
            "the frontend assets are not served",
        )
        return False
    url = module_url(assets)
    if url in _loaded_module_urls(hass):
        return True
    configs = [
        StaticPathConfig(url_path=url_path, path=path, cache_headers=True)
        for url_path, path in assets.paths.items()
    ]
    try:
        await hass.http.async_register_static_paths(configs)
    except RuntimeError:
        _LOGGER.warning(
            "lerntausch: the frontend assets of %s were already served by this"
            " run; keeping them and loading the module again",
            FRONTEND_URL_BASE,
        )
    add_extra_js_url(hass, url)
    return True


def remove_frontend(hass: HomeAssistant) -> None:
    """
    Unload: stop loading the module on the frontend.

    A no-op when nothing was registered, so an unload that runs twice -- or an
    entry that never got its assets -- stays clean. The snapshot is *kept*: core
    has no static-path removal, and browser_mod keeps the files for the rest of
    the run so re-adding the entry without a restart still serves them -- the
    re-registration then hits the ``RuntimeError`` guard above. What an unload
    has to stop is the frontend loading the module, which is what the
    ``remove_extra_js_url`` is, and it takes the same ``?v=`` URL the
    registration added.
    """
    assets = hass.data.get(FRONTEND_SNAPSHOT_KEY)
    if isinstance(assets, FrontendAssets) and module_url(assets) in _loaded_module_urls(hass):
        # Without the frontend (no HTTP server) nothing was added -- and core's
        # ``remove_extra_js_url`` would raise a ``KeyError``.
        remove_extra_js_url(hass, module_url(assets))

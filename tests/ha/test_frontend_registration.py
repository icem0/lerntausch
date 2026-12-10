"""
Tests for AP18: serving the built module and loading it on the frontend.

The integration registers the JS its build left inside the integration folder,
so these tests drive :func:`frontend_resources.async_register_frontend`
directly and only take the :func:`async_setup_entry`/
:func:`async_unload_entry` path where the entry's wiring is what is under
test. The config directory is what decides which assets one run ships, so a
test can hand in a temporary one and model a folder Marketplace replaced while
Home Assistant kept running -- the browser_mod lesson of
``docs/dashboard_integration.md`` §9 item 2.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import EVENT_HOMEASSISTANT_STOP

from custom_components.lerntausch import async_setup_entry, async_unload_entry
from custom_components.lerntausch.const import (
    DOMAIN,
    FRONTEND_ASSET_URL_PATHS,
    FRONTEND_MODULE_NAME,
    FRONTEND_MODULE_URL_PATH,
    FRONTEND_URL_BASE,
    FRONTEND_VERSION,
)
from custom_components.lerntausch.frontend_resources import (
    FRONTEND_SNAPSHOT_KEY,
    FrontendAssets,
    async_get_frontend_assets,
    async_register_frontend,
    module_url,
    remove_frontend,
)


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def module_file() -> str:
    """Return the file name the build ships, out of the single source of names."""
    return FRONTEND_MODULE_URL_PATH.removeprefix(f"{FRONTEND_URL_BASE}/")


def shipped_frontend(config_dir: str) -> Path:
    """Return the folder one run ships the built module in, inside ``config_dir``."""
    return Path(config_dir) / f"custom_components/{DOMAIN}/frontend"


def ship_frontend(config_dir: str, content: str = "build 1\n") -> Path:
    """Write a config folder that ships the module plus its ``.js.gz`` sibling."""
    module = shipped_frontend(config_dir) / module_file()
    module.parent.mkdir(parents=True)
    module.write_text(content)
    module.with_suffix(".js.gz").write_text(f"gz {content}")
    return module


def register_frontend(hass: HomeAssistant) -> bool:
    """Await one registration, the way an entry's setup does."""
    return asyncio.run(async_register_frontend(hass))


def loaded_urls(hass: HomeAssistant) -> set[str]:
    """Return the module URLs the frontend loads this run."""
    return set(hass.data[DATA_EXTRA_MODULE_URL].urls)


def served_paths(hass: HomeAssistant) -> dict[str, str]:
    """Return the served url path -> file map the HTTP server holds."""
    return {url: config.path for url, config in hass.http.static_paths.items()}


def registered_url(hass: HomeAssistant) -> str:
    """Return the cache-busted URL this run registered, read back off the snapshot."""
    return module_url(hass.data[FRONTEND_SNAPSHOT_KEY])


def test_serves_the_dedicated_prefix() -> None:
    """One asset of the build is served, under ``/lerntausch/frontend/`` only."""
    hass = HomeAssistant()
    expect(register_frontend(hass) is True, "the module registers")
    expect(
        list(served_paths(hass)) == list(FRONTEND_ASSET_URL_PATHS),
        "every asset of the build gets one served path",
    )
    expect(
        all(path.startswith(FRONTEND_URL_BASE) for path in served_paths(hass)),
        "the whole folder travels under the dedicated prefix",
    )
    expect(
        not any(path.startswith("/local") for path in served_paths(hass)),
        "nothing shadows core's ``/local`` resource of www/",
    )
    expect(
        all(config.cache_headers for config in hass.http.static_paths.values()),
        "the assets are served with long-lived cache headers",
    )


def test_loads_the_cache_busted_url() -> None:
    """The frontend loads one module URL, and the version is its cache handle."""
    hass = HomeAssistant()
    expect(register_frontend(hass) is True, "the module registers")
    expect(
        loaded_urls(hass) == {registered_url(hass)},
        "exactly the built module is loaded",
    )
    expect(
        registered_url(hass) == f"{FRONTEND_MODULE_URL_PATH}?v={FRONTEND_VERSION}",
        "the version is the handle a new build is reached by",
    )
    expect(
        FRONTEND_MODULE_NAME in registered_url(hass),
        "the registered URL names the built module",
    )
    expect(
        hass.frontend_changes == [("added", registered_url(hass))],
        "loading it fired the frontend's reload point once",
    )


def test_snapshot_copy_is_what_gets_served() -> None:
    """The served file is this run's copy, not the folder Marketplace replaces."""
    hass = HomeAssistant()
    expect(register_frontend(hass) is True, "the module registers")
    snapshot = hass.data[FRONTEND_SNAPSHOT_KEY]
    served = served_paths(hass)[FRONTEND_MODULE_URL_PATH]
    expect(
        served == snapshot.paths[FRONTEND_MODULE_URL_PATH],
        "the static path and the snapshot agree on one file",
    )
    expect(
        served.startswith(snapshot.directory.name),
        "the file sits in the per-process snapshot",
    )
    expect(
        "custom_components" not in served,
        "the shipped folder itself is never served",
    )
    expect(
        Path(served).read_text()
        == (shipped_frontend(hass.config.config_dir) / module_file()).read_text(),
        "the copy is the build this run ships",
    )


def test_replaced_folder_keeps_that_build_served() -> None:
    """Replacing the folder in place does not change what the run serves."""
    with TemporaryDirectory() as config_dir:
        source = ship_frontend(config_dir)
        hass = HomeAssistant(config_dir)
        expect(register_frontend(hass) is True, "the module registers")
        served = Path(served_paths(hass)[FRONTEND_MODULE_URL_PATH])
        expect(served.read_text() == "build 1\n", "the snapshot holds that build")
        source.write_text("build 2\n")
        expect(served.read_text() == "build 1\n", "the run keeps serving build 1")
        expect(
            Path(served) != source,
            "a replaced path/inode is why the copy exists at all",
        )


def test_re_registering_reuses_the_snapshot() -> None:
    """One process copies once, so a second entry adds nothing."""
    with TemporaryDirectory() as config_dir:
        source = ship_frontend(config_dir)
        hass = HomeAssistant(config_dir)
        expect(register_frontend(hass) is True, "the module registers")
        first = asyncio.run(async_get_frontend_assets(hass))
        expect(register_frontend(hass) is True, "registering again still reports the module")
        expect(
            hass.data[FRONTEND_SNAPSHOT_KEY] is first,
            "the same snapshot answers, so nothing was copied twice",
        )
        expect(
            isinstance(first, FrontendAssets) and first.version == FRONTEND_VERSION,
            "the snapshot carries the version the URL is cache-busted by",
        )
        expect(
            source.read_text() == "build 1\n" and len(served_paths(hass)) == 1,
            "one copy and one served path per run",
        )


def test_gz_sibling_travels() -> None:
    """A pre-compressed asset of the same build goes with the snapshot."""
    with TemporaryDirectory() as config_dir:
        source = ship_frontend(config_dir)
        hass = HomeAssistant(config_dir)
        expect(register_frontend(hass) is True, "the module registers")
        snapshot = hass.data[FRONTEND_SNAPSHOT_KEY]
        compressed = Path(snapshot.directory.name) / f"{module_file()}.gz"
        expect(
            compressed.is_file() and source.with_suffix(".js.gz").is_file(),
            "the sibling was copied next to the module",
        )
        expect(
            compressed.read_text() == "gz build 1\n",
            "and it is the copy of the same build, not the shipped one",
        )


def test_unload_stops_loading_the_module() -> None:
    """Unloading takes the module URL off the frontend, once."""
    hass = HomeAssistant()
    expect(register_frontend(hass) is True, "the module registers")
    url = registered_url(hass)
    expect(url in loaded_urls(hass), "loaded while the entry lives")
    remove_frontend(hass)
    expect(url not in loaded_urls(hass), "not loaded after an unload")
    expect(
        ("removed", url) in hass.frontend_changes,
        "the frontend was told the module came off",
    )
    expect(
        served_paths(hass) != {},
        "core has no static-path removal: the files stay for the run",
    )
    remove_frontend(hass)
    expect(
        url not in loaded_urls(hass),
        "an unload that runs twice stays clean",
    )


def test_readded_entry_survives_an_unload() -> None:
    """Re-adding without a restart meets the one-way static-path API."""
    hass = HomeAssistant()
    expect(register_frontend(hass) is True, "the module registers")
    url = registered_url(hass)
    remove_frontend(hass)
    expect(url not in loaded_urls(hass), "the frontend stopped loading it")
    expect(register_frontend(hass) is True, "re-adding still reports the module")
    expect(url in loaded_urls(hass), "and the frontend loads it again")
    expect(
        len(served_paths(hass)) == 1,
        "the already-registered path was kept, not added a second time",
    )
    expect(
        Path(served_paths(hass)[FRONTEND_MODULE_URL_PATH]).is_file(),
        "the snapshot still holds the file that serves, which is what the guard is for",
    )
    expect(
        hass.frontend_changes == [("added", url), ("removed", url), ("added", url)],
        "one registration per state of the entry",
    )


def test_static_paths_cannot_be_reregistered() -> None:
    """One URL path registered twice is the failure the guard swallows."""
    hass = HomeAssistant()
    expect(register_frontend(hass) is True, "the module registers")

    async def async_register_again() -> None:
        """Ask core for the same served path a second time."""
        await hass.http.async_register_static_paths(
            [StaticPathConfig(url_path=FRONTEND_MODULE_URL_PATH, path="ignored")],
        )

    try:
        asyncio.run(async_register_again())
    except RuntimeError:
        return
    raise AssertionError("core's one-way static-path API never said no")


def test_missing_asset_does_not_fail_setup() -> None:
    """An integration installed without its frontend still sets up."""
    with TemporaryDirectory() as config_dir:
        hass = HomeAssistant(config_dir)
        expect(
            register_frontend(hass) is False,
            "nothing to register is reported, not an error",
        )
        expect(
            FRONTEND_SNAPSHOT_KEY not in hass.data,
            "no half-built snapshot is left on the run",
        )
        expect(
            loaded_urls(hass) == set() and served_paths(hass) == {},
            "and the frontend loads and serves nothing of this domain",
        )


def test_entry_glue_registers_and_removes_it() -> None:
    """A config entry registers the module and its unload takes it off."""
    hass = HomeAssistant()
    entry = ConfigEntry("eid", {"title": "Fam", "children": ["Ada"]})
    asyncio.run(async_setup_entry(hass, entry))
    expect(
        FRONTEND_MODULE_URL_PATH
        in {url.partition("?")[0] for url in loaded_urls(hass)},
        "setup loaded the module",
    )
    expect(
        isinstance(hass.data[FRONTEND_SNAPSHOT_KEY], FrontendAssets),
        "setup kept the snapshot it served from",
    )
    asyncio.run(async_unload_entry(hass, entry))
    expect(
        loaded_urls(hass) == set(),
        "unload left no module of this domain on the frontend",
    )
    expect(
        FRONTEND_SNAPSHOT_KEY in hass.data,
        "the files stay for the run, so a re-add still serves them",
    )


def test_stop_event_drops_the_snapshot() -> None:
    """A stopping process removes the copy it was serving."""

    async def async_run_setup_and_stop() -> None:
        """Register the assets, then end the run the way core does."""
        hass = HomeAssistant()
        expect(await async_register_frontend(hass) is True, "the module registers")
        snapshot = hass.data[FRONTEND_SNAPSHOT_KEY]
        # Core's ``async_fire`` is a ``@callback``: it runs the listeners right
        # away and schedules a coroutine one as a task -- the shim does the
        # same, so the task needs one turn of the loop.
        hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
        await asyncio.sleep(0)
        expect(
            not Path(snapshot.directory.name).is_dir(),
            "the listener the registration put on the bus removed it",
        )
        expect(
            served_paths(hass) != {},
            "the paths stay registered, as core only ever lets them be added",
        )

    asyncio.run(async_run_setup_and_stop())

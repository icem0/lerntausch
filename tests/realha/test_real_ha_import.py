"""
Import the integration against a **real** Home Assistant, when one is installed.

``conftest.py`` installs a fake ``homeassistant`` package for the rest of the
suite, which cannot catch a removed/renamed core API -- that is exactly how
``ConfigAuthFailed`` and ``import voluptuous`` reached a release. This module
therefore never imports the integration in-process: it detects a real
``homeassistant`` distribution through the package metadata and, only then,
runs core's own ``_load_integration`` in a subprocess in a temporary config dir.

The normal CI image installs no Home Assistant, so the test skips there; the
``realha`` job of ``.github/workflows/tests.yml`` installs a real core and runs
this directory. Locally, with a real 2026.x environment:

    python -m pytest tests/realha

The test lives outside ``tests/ha`` because that tree installs the fake
``homeassistant`` shim in its ``conftest.py``.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from importlib import metadata
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

def _real_homeassistant_installed() -> bool:
    """Return whether a real ``homeassistant`` distribution is installed."""
    try:
        metadata.version("homeassistant")
    except metadata.PackageNotFoundError:
        return False
    return True

@pytest.mark.skipif(
    not _real_homeassistant_installed(), reason="no real Home Assistant installed"
)
def test_config_flow_loads_in_real_homeassistant(tmp_path: Path) -> None:
    """Core loads the flow, registers the handler and starts the setup form."""
    config_dir = tmp_path / "config"
    components = config_dir / "custom_components"
    components.mkdir(parents=True)
    try:
        (components / "lerntausch").symlink_to(
            REPO_ROOT / "custom_components" / "lerntausch", target_is_directory=True
        )
    except OSError as err:  # pragma: no cover - Windows without symlink rights
        pytest.skip(f"cannot link the integration into a config dir: {err}")

    script = textwrap.dedent(
        """
        import asyncio
        import importlib
        import pkgutil
        import sys

        import custom_components.lerntausch as integration
        from homeassistant import loader
        from homeassistant.config_entries import (
            ConfigEntries,
            HANDLERS,
            SOURCE_USER,
            _load_integration,
        )
        from homeassistant.core import HomeAssistant

        async def main() -> None:
            # Every module must import against the real core. A removed or
            # renamed helper surfaces here, not as "Invalid handler specified"
            # in the user's dialog (0.6.0 imported ``HomeAssistant`` from
            # ``homeassistant`` -- core only exposes it from ``homeassistant.core``).
            for info in pkgutil.walk_packages(
                integration.__path__, integration.__name__ + "."
            ):
                importlib.import_module(info.name)

            hass = HomeAssistant(sys.argv[1])
            loader.async_setup(hass)
            hass.config.components = set()
            hass.config_entries = ConfigEntries(hass, {})
            await _load_integration(hass, "lerntausch", {})
            assert "lerntausch" in HANDLERS, "config_flow did not register its handler"
            result = await hass.config_entries.flow.async_init(
                "lerntausch", context={"source": SOURCE_USER}
            )
            assert result["type"] == "form", result
            assert result["step_id"] == "user", result

            # Since AP15 the children are config subentries, not a field of
            # the entry form: the form asks for the title alone.
            fields = {
                getattr(key, "schema", key): getattr(key, "description", None)
                for key in result["data_schema"].schema
            }
            assert "title" in fields, fields

            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"title": "   "}
            )
            assert result["type"] == "form", result
            assert result["errors"] == {"base": "title_required"}, result
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"title": "Familie Muster"}
            )
            assert result["type"] == "create_entry", result
            assert result["data"] == {"title": "Familie Muster"}, result

            assert await integration.async_setup(hass, {}) is True
            services = hass.services.async_services().get("lerntausch", {})
            assert "lerntausch_offer_challenge" in services, services
            commands = hass.data.get("websocket_api", {})
            assert "lerntausch/get_state" in commands, commands

            # 0.7.2: the ChoreOps bridge listens through core's *function*
            # ``helpers.event.async_track_state_change_event`` -- the shim
            # used to offer a ``HomeAssistant`` method that core does not have.
            from homeassistant.helpers import event as core_event
            from custom_components.lerntausch import choreops_bridge
            assert not hasattr(HomeAssistant, "async_track_state_change_event")
            assert (
                choreops_bridge.async_track_state_change_event
                is core_event.async_track_state_change_event
            )

            # 0.8.1: the ChoreOps flow answered "500 Internal Server Error"
            # because it called ``registry.async_entries_for_config_entry()``
            # -- a method only the shim had. Core offers the module-level
            # helper; the integration reads the registry through it.
            from homeassistant.helpers import entity_registry as er
            from custom_components.lerntausch import choreops_entities
            assert not hasattr(er.EntityRegistry, "async_entries_for_config_entry")
            assert callable(er.async_entries_for_config_entry)
            registry = object()
            seen = []
            er.async_get = lambda _hass: registry
            er.async_entries_for_config_entry = (
                lambda reg, entry_id: seen.append((reg, entry_id)) or ["entity"]
            )
            assert choreops_entities.choreops_registry_entries(hass, "co") == ["entity"]
            assert seen == [(registry, "co")], seen

        asyncio.run(main())
        """
    )
    env = os.environ | {"PYTHONPATH": str(REPO_ROOT)}
    completed = subprocess.run(  # noqa: S603 - fixed argv, no shell, test-only
        [sys.executable, "-c", script, str(config_dir)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    if completed.returncode != 0:
        msg = completed.stdout + completed.stderr
        raise AssertionError(msg)

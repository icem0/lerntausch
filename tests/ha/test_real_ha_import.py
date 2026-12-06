"""
Import the integration against a **real** Home Assistant, when one is installed.

``conftest.py`` installs a fake ``homeassistant`` package for the rest of the
suite, which cannot catch a removed/renamed core API -- that is exactly how
``ConfigAuthFailed`` and ``import voluptuous`` reached a release. This module
therefore never imports the integration in-process: it detects a real
``homeassistant`` distribution through the package metadata and, only then,
runs core's own ``_load_integration`` in a subprocess in a temporary config dir.

The test skips in CI (which installs no Home Assistant); run it locally with a
real 2026.x environment to re-prove that ``config_flow`` loads and the setup
form starts:

    python -m pytest tests/ha/test_real_ha_import.py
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
        import sys

        from homeassistant import loader
        from homeassistant.config_entries import (
            ConfigEntries,
            HANDLERS,
            SOURCE_USER,
            _load_integration,
        )
        from homeassistant.core import HomeAssistant


        async def main() -> None:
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
            fields = {
                getattr(key, "schema", key): getattr(key, "description", None)
                for key in result["data_schema"].schema
            }
            assert {"title", "children"} <= set(fields), fields
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"title": "   ", "children": ""}
            )
            assert result["type"] == "form", result
            assert result["errors"] == {"base": "title_required"}, result
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"title": "Familie Muster", "children": "Anna, Ben"}
            )
            assert result["type"] == "create_entry", result
            assert result["data"] == {
                "title": "Familie Muster",
                "children": ["Anna", "Ben"],
            }, result

            import custom_components.lerntausch as integration

            assert await integration.async_setup(hass, {}) is True
            services = hass.services.async_services().get("lerntausch", {})
            assert "lerntausch_offer_challenge" in services, services
            commands = hass.data.get("websocket_api", {})
            assert "lerntausch/get_state" in commands, commands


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

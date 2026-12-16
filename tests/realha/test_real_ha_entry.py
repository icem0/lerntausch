"""
Set up a whole entry on a **real** Home Assistant, when one is installed.

The scenario lives in ``scenario_entry.py`` and runs in a subprocess: the fake
core of ``tests/ha`` would otherwise shadow the real one. CI runs this
directory in the ``realha`` job against ``homeassistant==2026.11.0``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ("scenario_entry.py", "scenario_task_tools.py", "scenario_content.py")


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
@pytest.mark.parametrize("scenario", SCENARIOS)
def test_a_whole_entry_on_real_homeassistant(tmp_path: Path, scenario: str) -> None:
    """Flow, subentry, entity rights, clock, timer, unload -- and the task tools -- on real core."""
    config_dir = tmp_path / "config"
    components = config_dir / "custom_components"
    components.mkdir(parents=True)
    try:
        (components / "lerntausch").symlink_to(
            REPO_ROOT / "custom_components" / "lerntausch", target_is_directory=True
        )
    except OSError as err:  # pragma: no cover - Windows without symlink rights
        pytest.skip(f"cannot link the integration into a config dir: {err}")
    env = os.environ | {"PYTHONPATH": str(config_dir)}
    completed = subprocess.run(  # noqa: S603 - fixed argv, no shell, test-only
        [sys.executable, str(Path(__file__).with_name(scenario)), str(config_dir)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    if completed.returncode != 0:
        msg = completed.stdout + completed.stderr
        raise AssertionError(msg)

"""
Check that every version marker of the repository carries the same version.

The repository names its version in eight places: the integration's
``manifest.json`` (what Home Assistant and the Marketplace read), the frontend
cache handle ``const.FRONTEND_VERSION`` (the ``?v=`` query the browser gets),
the Python package version, the frontend package version, the version the
frontend module exports, the banner the frontend build writes, and the two
documents that tell a human which version they are reading.

Seven of those were once forgotten -- the release shipped a frontend module
with a stale ``?v=`` handle, so the browser kept serving the old card from its
cache. This script is the automation that makes that impossible: it reads every
marker and fails when one of them differs, naming the file and the value it
found.

Run it directly (``python scripts/check_version.py``) or through pytest
(``tests/test_version_chain.py``). The release workflow runs it before it
publishes anything.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

#: The files that carry the version, with the pattern that finds it.
#: ``{version}`` stands for the version the script reads from the manifest.
MARKERS: tuple[tuple[str, str], ...] = (
    ("custom_components/lerntausch/manifest.json", '"version": "{version}"'),
    ("custom_components/lerntausch/const.py", 'FRONTEND_VERSION = "{version}"'),
    ("pyproject.toml", 'version = "{version}"'),
    ("frontend/package.json", '"version": "{version}",'),
    ("frontend/src/lerntausch-cards.ts", 'MODULE_VERSION = "{version}"'),
    ("frontend/tsup.config.ts", "Version {version}:"),
    ("README.md", "**Status:** v{version}."),
    ("docs/STATUS.md", "version `{version}`;"),
)


def manifest_version(repo_root: Path = REPO_ROOT) -> str:
    """Return the version the integration's manifest declares."""
    manifest = json.loads((repo_root / "custom_components/lerntausch/manifest.json").read_text())
    version = manifest.get("version")
    if not isinstance(version, str) or not version:
        msg = "manifest.json carries no version"
        raise ValueError(msg)
    return version


def check_markers(repo_root: Path = REPO_ROOT) -> list[str]:
    """
    Return one message per marker that does not carry the manifest version.

    An empty list means every marker agrees.
    """
    version = manifest_version(repo_root)
    problems: list[str] = []
    for relative, pattern in MARKERS:
        path = repo_root / relative
        if not path.is_file():
            problems.append(f"{relative}: the file does not exist")
            continue
        text = path.read_text(encoding="utf-8")
        if pattern.format(version=version) in text:
            continue
        found = _found_version(text)
        problems.append(
            f"{relative}: expected {version!r}"
            + (f", found {found!r}" if found else "")
        )
    return problems


def _found_version(text: str) -> str | None:
    """Return the version a text seems to carry, for a helpful error message."""
    match = re.search(r'"version":\s*"([^"]+)"', text)
    if match is not None:
        return match.group(1)
    match = re.search(r"version = \"([^\"]+)\"", text)
    if match is not None:
        return match.group(1)
    match = re.search(r"VERSION = \"([^\"]+)\"", text)
    if match is not None:
        return match.group(1)
    match = re.search(r"v(\d+\.\d+\.\d+)", text)
    if match is not None:
        return match.group(1)
    return None


def main() -> int:
    """Print the problems and return the exit code the CI expects."""
    problems = check_markers()
    if problems:
        print("The version markers do not agree:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"All {len(MARKERS)} version markers carry {manifest_version()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

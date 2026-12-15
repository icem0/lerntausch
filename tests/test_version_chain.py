"""
The version markers of the repository must agree (AP42).

The repository names its version in nine places (the integration's manifest,
the frontend cache handle, the Python package, the frontend package, the version
the frontend module exports -- ``frontend/src/card-model.ts`` since **AP89**,
the two versions of the build banner and the two documents). Seven of them were once forgotten -- a release shipped a frontend
module with a stale ``?v=`` handle, so the browser kept serving the old card
from its cache.

This test is the automation that makes that impossible: it reads every marker
and fails when one differs, naming the file and the value it found.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_version import (  # noqa: E402
    MARKERS,
    check_markers,
    manifest_version,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_every_marker_carries_the_same_version() -> None:
    """The manifest's version is the one every other marker names."""
    problems = check_markers()
    expect(not problems, f"the markers agree: {problems}")


def test_the_marker_list_covers_the_repository() -> None:
    """The check knows every place the version is written."""
    names = {relative for relative, _ in MARKERS}
    for expected in (
        "custom_components/lerntausch/manifest.json",
        "custom_components/lerntausch/const.py",
        "pyproject.toml",
        "frontend/package.json",
        "frontend/src/card-model.ts",
        "custom_components/lerntausch/frontend/lerntausch-cards.js",
        "README.md",
        "docs/STATUS.md",
    ):
        expect(expected in names, f"{expected} is a checked marker")


def test_a_broken_marker_is_reported() -> None:
    """A marker that differs is named with the value it carries."""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for relative, _ in MARKERS:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("nichts", encoding="utf-8")
        # The manifest is the source of the version, so it has to stay readable.
        (root / "custom_components/lerntausch/manifest.json").write_text(
            '{"version": "1.2.3"}', encoding="utf-8"
        )
        problems = check_markers(root)
        expect(problems, "the missing markers are reported")
        expect(
            all("expected '1.2.3'" in problem for problem in problems),
            "every problem names the expected version",
        )


def test_the_manifest_carries_a_version() -> None:
    """The manifest is the source of the version."""
    version = manifest_version()
    expect(version[:1].isdigit(), f"{version!r} looks like a version")

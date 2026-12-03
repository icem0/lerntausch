"""Skeleton test to keep pytest green (AP01)."""

from __future__ import annotations


def test_skeleton() -> None:
    """Placeholder for AP01."""
    value = 1 + 1
    if value != 2:
        msg = "arithmetic broken"
        raise AssertionError(msg)

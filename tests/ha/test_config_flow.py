"""
Tests for the LernTausch config flow (AP07, real 2026.x glue in AP12).

The flow raises ``ConfigAuthFailed``, which production code imports from
``homeassistant.config_entries``; these tests import it from its canonical home
``homeassistant.exceptions``, so they also prove both paths resolve to one class.
"""

from __future__ import annotations

import asyncio

import pytest
from homeassistant import HomeAssistant
from homeassistant.exceptions import ConfigAuthFailed

from custom_components.lerntausch.config_flow import LernTauschConfigFlow


def expect(condition: object, message: str) -> None:
    """Fail unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_user_step_shows_form() -> None:
    """With no input yet the user step asks for the form."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(flow.async_step_user(None))
    expect(step["type"] == "form", "the step shows a form")
    expect(step["step_id"] == "user", "the step id is user")


def test_user_step_creates_entry() -> None:
    """A display title plus child names produce the entry data."""
    flow = LernTauschConfigFlow(HomeAssistant())
    step = asyncio.run(
        flow.async_step_user({"title": "Family", "children": ["Ada", " Bo "]})
    )
    expect(step["type"] == "create_entry", "the entry is created")
    expect(step["title"] == "Family", "the entry title is the display title")
    expect(step["data"] == {"title": "Family", "children": ["Ada", "Bo"]}, "entry data built")


def test_blank_title_is_rejected() -> None:
    """A missing or blank display title aborts with ``ConfigAuthFailed``."""
    flow = LernTauschConfigFlow(HomeAssistant())
    with pytest.raises(ConfigAuthFailed, match="display title"):
        asyncio.run(flow.async_step_user({}))
    with pytest.raises(ConfigAuthFailed, match="display title"):
        asyncio.run(flow.async_step_user({"title": "   "}))


def test_non_list_children_is_rejected() -> None:
    """Malformed child names abort with ``ConfigAuthFailed``."""
    flow = LernTauschConfigFlow(HomeAssistant())
    with pytest.raises(ConfigAuthFailed, match="list"):
        asyncio.run(flow.async_step_user({"title": "X", "children": "Ada"}))

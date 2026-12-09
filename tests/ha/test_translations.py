"""
Tests for the shape of the translation files (**AP60**).

Home Assistant's ``hassfest`` validator rejects a translation key that holds
anything but ``[a-z0-9-_]+`` -- a **dot** among them. It did so for the
options of the reward action dropdown, whose values were the service names
``scene.turn_on`` and ``script.turn_on``: the option's value becomes a part of
the path the frontend resolves (``selector.<key>.options.<value>``), so a dot
would not only fail the validator, it would also make the label unreachable.

These tests therefore pin what the validator demands, so the next translation
cannot fail the same way:

* every key of every level is a valid key segment (``[a-z0-9-_]+``);
* both languages carry the **same** keys, so the frontend never finds a label
  in one language and not in the other;
* the options of a dropdown carry exactly the values the code offers -- the
  reward action dropdown and the six allowlisted actions.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from custom_components.lerntausch.flow_rewards import (
    REWARD_ACTION_TRANSLATION_KEY,
    REWARD_REVERT_TRANSLATION_KEY,
)
from custom_components.lerntausch.logic import NO_REVERT_ACTION, REWARD_ACTIONS

TRANSLATIONS = Path(__file__).resolve().parents[2] / "custom_components/lerntausch/translations"
#: The characters Home Assistant allows in a translation key.
VALID_KEY = re.compile(r"^[a-z0-9-_]+$")


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _language(name: str) -> dict[str, Any]:
    """Return the translation document of one language."""
    return json.loads((TRANSLATIONS / f"{name}.json").read_text(encoding="utf-8"))


def _keys(node: object, path: str = "") -> list[str]:
    """Return every key path of a translation document, one segment at a time."""
    if not isinstance(node, dict):
        return []
    found: list[str] = []
    for key, value in node.items():
        here = f"{path}.{key}" if path else key
        found.append(here)
        found.extend(_keys(value, here))
    return found


def _segments(path: str) -> list[str]:
    """Return the segments of a key path."""
    return path.split(".")


def _invalid_segments(document: object) -> list[str]:
    """Return every key of the document that hassfest would refuse."""
    invalid: list[str] = []
    for path in _keys(document):
        for segment in _segments(path):
            if not VALID_KEY.match(segment):
                invalid.append(path)
    return invalid


def test_every_translation_key_is_a_valid_segment() -> None:
    """No key may hold a dot or another character hassfest refuses."""
    for name in ("en", "de"):
        document = _language(name)
        invalid = _invalid_segments(document)
        expect(not invalid, f"{name}: every key segment is valid ({invalid})")


def test_both_languages_carry_the_same_keys() -> None:
    """The frontend must find a label in German as well as in English."""
    english = set(_keys(_language("en")))
    german = set(_keys(_language("de")))
    expect(english == german, f"the same keys in both languages ({english ^ german})")


def test_the_reward_action_options_are_the_allowlisted_actions() -> None:
    """The dropdown and the allowlist offer the same actions -- no drift."""
    for name in ("en", "de"):
        options = _language(name)["selector"][REWARD_ACTION_TRANSLATION_KEY]["options"]
        expect(
            set(options) == {action.value for action in REWARD_ACTIONS},
            f"{name}: the options are exactly the allowlisted actions",
        )


def test_the_reward_revert_options_carry_the_sentinel() -> None:
    """The counter-action dropdown offers the actions plus "none"."""
    for name in ("en", "de"):
        options = _language(name)["selector"][REWARD_REVERT_TRANSLATION_KEY]["options"]
        expect(
            set(options) == {action.value for action in REWARD_ACTIONS} | {NO_REVERT_ACTION},
            f"{name}: the options are the actions plus the sentinel",
        )


def test_the_reward_action_options_are_dot_free() -> None:
    """The values of the dropdown are translation keys -- so no dot in them."""
    for name in ("en", "de"):
        for key in (REWARD_ACTION_TRANSLATION_KEY, REWARD_REVERT_TRANSLATION_KEY):
            options = _language(name)["selector"][key]["options"]
            for value in options:
                expect(
                    "." not in value,
                    f"{name}: the option {value!r} would break the translation path",
                )

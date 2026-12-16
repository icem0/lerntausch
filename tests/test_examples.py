"""The sample dashboards of ``docs/beispiele`` parse and use the card options that exist."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = sorted((ROOT / "docs" / "beispiele").glob("dashboard-*.yaml"))
CARD_CONFIG = ROOT / "frontend" / "src" / "dashboard" / "dashboard-config.ts"


def _check(condition: object, msg: str) -> None:
    """Fail the test with ``msg`` unless ``condition`` holds."""
    if not condition:
        raise AssertionError(msg)


def _cards(node: Any) -> list[dict[str, Any]]:
    """Return every card and feature mapping of a dashboard, nested ones included."""
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if "type" in node:
            found.append(node)
        for value in node.values():
            found.extend(_cards(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_cards(item))
    return found


def _card_options() -> set[str]:
    """Return the options the editor form of the card offers, plus the card ``type``."""
    source = CARD_CONFIG.read_text(encoding="utf-8")
    names = set(re.findall(r"name: \"(\w+)\"", source))
    return names | {"type"}


def test_there_are_samples() -> None:
    names = {path.name for path in SAMPLES}
    expected = {"dashboard-eltern.yaml", "dashboard-kind.yaml", "dashboard-mushroom.yaml"}
    _check(names >= expected, f"missing samples: {expected - names}")


@pytest.mark.parametrize("path", SAMPLES, ids=lambda path: path.name)
def test_sample_is_a_dashboard(path: Path) -> None:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    _check(isinstance(document["views"], list) and document["views"], "a dashboard needs views")


@pytest.mark.parametrize("path", SAMPLES, ids=lambda path: path.name)
def test_sample_uses_known_lerntausch_options(path: Path) -> None:
    cards = _cards(yaml.safe_load(path.read_text(encoding="utf-8")))
    ours = [card for card in cards if str(card["type"]).startswith("custom:lerntausch")]
    _check(ours, "every sample shows LernTausch")
    allowed = _card_options()
    known = {
        "custom:lerntausch-child-card",
        "custom:lerntausch-parent-card",
        "custom:lerntausch-cards",
        "custom:lerntausch-progress",
    }
    for card in ours:
        _check(card["type"] in known, f"unknown card {card['type']}")
        if card["type"] == "custom:lerntausch-child-card":
            _check(set(card) <= allowed, f"unknown options {set(card) - allowed}")
            # No child_entity = "automatic": the child that is logged in.
            entity = card.get("child_entity")
            _check(entity is None or str(entity).startswith("sensor."), "child_entity is a sensor")


@pytest.mark.parametrize("path", SAMPLES, ids=lambda path: path.name)
def test_sample_entities_carry_the_entry_name(path: Path) -> None:
    # Home Assistant names a child's entities after the entry *and* the child
    # (the child device hangs below the entry device): sensor.lerntausch_anna_status.
    # The short sensor.anna_status of older samples never existed.
    cards = _cards(yaml.safe_load(path.read_text(encoding="utf-8")))
    keys = ("entity", "child_entity")
    entities = [str(card[key]) for card in cards for key in keys if key in card]
    for entity in entities:
        _check(entity.split(".", 1)[1].startswith("lerntausch_"), f"{entity} lacks the entry name")

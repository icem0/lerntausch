"""
Every production module must stay under the repository's 400-line budget (AP42).

The rule is a hard convention of this repository: ``docs/STATUS.md`` and
``docs/WORKINGPLAN.md`` §5 both say that no *production* module may grow past
400 lines, and every module that did was split into topical parts instead
(``logic/rewards.py`` + ``logic/reward_subentry.py``,
``coordinator_config.py`` + ``coordinator_rewards.py``, ``services_answers.py``,
``services_challenges.py``, ``services_reward.py``).

Nothing enforced that, so two modules drifted over the budget again -- the
logic package's facade and the coordinator. This test is the automation that
makes the rule hold: it counts the lines of every production module and fails,
naming the file and its size, as soon as one of them crosses the line.

Only the *production* modules are measured (``custom_components/lerntausch``).
The test helpers are not production code, and ``tests/ha/conftest.py`` is a
recorded deviation: it mirrors the Home Assistant core and is allowed to grow
past the budget (see ``docs/STATUS.md``).
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PRODUCTION_ROOT = REPO_ROOT / "custom_components" / "lerntausch"
LINE_BUDGET = 400


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def production_modules() -> list[Path]:
    """Return every production module of the integration, sorted by path."""
    return sorted(PRODUCTION_ROOT.rglob("*.py"))


def line_count(path: Path) -> int:
    """Return the number of lines of ``path``."""
    return len(path.read_text(encoding="utf-8").splitlines())


def test_no_production_module_exceeds_the_line_budget() -> None:
    """Every production module stays at or below the 400-line budget."""
    modules = production_modules()
    expect(modules, "the production modules are found")
    too_long = [
        f"{path.relative_to(REPO_ROOT)}: {line_count(path)} lines"
        for path in modules
        if line_count(path) > LINE_BUDGET
    ]
    expect(
        not too_long,
        f"the modules over the {LINE_BUDGET}-line budget: {too_long}",
    )

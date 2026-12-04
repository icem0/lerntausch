"""
Tests for the task config-subentry shape and its builders (AP16).

**Q3** of ``docs/WORKINGPLAN.md`` §6 is pinned here for the task half: the *config
subentry* is the source of truth for what an entry configures, so a task subentry
carries the whole task -- ``kind`` plus ``payload`` -- and the ``unique_id`` is the
``task_id``. The payload **may hold the answer** (``target``/``expected``): a
subentry is Settings-level, admin-visible config, and no entity or card reads
subentry data, so the answer stays where it can never reach ``hass.states``
(rule 2 of §5 keeps the whitelist serialiser the only frontend path).

The subentry is handled as the plain ``(unique_id, data)`` pair core exposes on
``ConfigSubentry``, never as a core object, so these tests need no Home Assistant
shim. What happens to a stored task nobody configures is the joint reconciliation
of :mod:`custom_components.lerntausch.logic.rules`, tested in ``test_rules.py``.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    KIND_KEY,
    PAYLOAD_KEY,
    QUESTION_KEY,
    TASK_DATA_KEYS,
    TASK_ID_KEY,
    TASK_SUBENTRY_TYPE,
    Task,
    TaskKind,
    normalise_task_data,
    task_from_subentry,
    task_id_for,
    task_id_from_payload,
    task_title,
    task_to_subentry,
    tasks_from_subentries,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


MATH_DATA = {
    KIND_KEY: "math",
    PAYLOAD_KEY: {"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4},
}
MATH = Task(
    task_id="math-7-3",
    kind=TaskKind.MATH,
    payload=dict(MATH_DATA[PAYLOAD_KEY]),
)


def test_subentry_type_and_keys() -> None:
    """The subentry type and the config keys of one task are pinned."""
    expect(TASK_SUBENTRY_TYPE == "task", "the subentry type is task")
    expect(TASK_DATA_KEYS == (KIND_KEY, PAYLOAD_KEY), "a task subentry names kind and payload")
    expect(TASK_ID_KEY not in TASK_DATA_KEYS, "the task id is the subentry's unique_id")


def test_task_id_is_a_slug_of_kind_and_question() -> None:
    """An omitted task id is derived: the kind, the question slugged."""
    expect(task_id_from_payload("math", {"question": "7 - 3 = ?"}) == "math-7-3", "kind + slug")
    expect(task_id_from_payload("mc", {"question": "Red?!"}) == "mc-red", "dashes collapse")
    expect(task_id_for("custom", "vocab", {"question": "x"}) == "custom", "an explicit id wins")
    expect(
        task_id_for(None, "vocab", {"question": "Le apple"}) == "vocab-le-apple",
        "a missing id falls back to the slug",
    )


def test_text_without_letters_has_no_task_id() -> None:
    """A question of punctuation alone cannot address a subentry."""
    with pytest.raises(ValueError, match="no task id"):
        task_id_from_payload("math", {"question": "?!"})


def test_normalise_keeps_the_answer() -> None:
    """The payload is stored untouched, including the answer it carries."""
    submitted = {KIND_KEY: "math", PAYLOAD_KEY: {"question": "7 - 3 = ?", "target": 4}}
    data = normalise_task_data(submitted)
    expect(data[KIND_KEY] == "math", "the kind discriminator is kept")
    expect(data[PAYLOAD_KEY]["target"] == 4, "the answer stays in the config data")
    expect(data == submitted, "the payload is not filtered or reordered")


def test_normalise_rejects_an_unusable_form() -> None:
    """A missing key, an unknown key, a bad kind or an empty question is rejected."""
    malformed = (
        {KIND_KEY: "math"},
        {PAYLOAD_KEY: {"question": "2 + 2 = ?"}},
        {KIND_KEY: "math", PAYLOAD_KEY: {"target": 4}},
        {KIND_KEY: "math", PAYLOAD_KEY: {"question": "2 + 2 = ?"}, "answer": 4},
        {KIND_KEY: "riddle", PAYLOAD_KEY: {"question": "2 + 2 = ?"}},
        {KIND_KEY: "math", PAYLOAD_KEY: ["question"]},
    )
    for submitted in malformed:
        with pytest.raises(ValueError):
            normalise_task_data(submitted)


def test_task_from_subentry_builds_a_validated_task() -> None:
    """One subentry pair becomes the AP02 ``Task``, the subentry winning outright."""
    task = task_from_subentry("math-7-3", MATH_DATA)
    expect(task.task_id == "math-7-3", "the unique_id becomes the task_id")
    expect(task.kind is TaskKind.MATH, "the discriminator becomes the TaskKind member")
    expect(task.payload["target"] == 4, "the payload survives into the model")

    with pytest.raises(ValueError, match="options"):
        task_from_subentry("mc-1", {KIND_KEY: "mc", PAYLOAD_KEY: {"question": "Pick one"}})
    with pytest.raises(ValueError, match="word"):
        task_from_subentry("vocab-1", {KIND_KEY: "vocab", PAYLOAD_KEY: {"question": "Which?"}})
    with pytest.raises(ValueError, match="unique_id"):
        task_from_subentry(" ", MATH_DATA)


def test_tasks_from_subentries_rejects_duplicate_ids() -> None:
    """Two subentries naming one task id are refused next to the builder."""
    second = {KIND_KEY: "math", PAYLOAD_KEY: {"question": "2 + 2 = ?", "expected": 4}}
    tasks = tasks_from_subentries((("math-7-3", MATH_DATA), ("math-2-2", second)))
    expect(len(tasks) == 2, "both tasks are built in subentry order")
    expect(
        tuple(task.task_id for task in tasks) == ("math-7-3", "math-2-2"),
        "the order of the subentries is kept",
    )
    with pytest.raises(ValueError, match="duplicate entries"):
        tasks_from_subentries((("math-7-3", MATH_DATA), ("math-7-3", MATH_DATA)))


def test_task_to_subentry_roundtrips() -> None:
    """Re-reading what one task stores gives the same task back."""
    data = task_to_subentry(MATH)
    expect(task_from_subentry(MATH.task_id, data) == MATH, "the roundtrip is stable")
    expect(data[KIND_KEY] == MATH.kind.value, "the discriminator is stored as plain JSON")


def test_task_title_labels_the_subentry() -> None:
    """The UI label of a task subentry is its question, else its kind."""
    expect(task_title(MATH_DATA) == "7 - 3 = ?", "the question labels the subentry")
    vocabulary = {KIND_KEY: "vocab", PAYLOAD_KEY: {QUESTION_KEY: "Which word?"}}
    expect(task_title(vocabulary) == "Which word?", "any question labels it")
    expect(task_title({KIND_KEY: "math", PAYLOAD_KEY: {}}) == "math", "an empty payload falls back")

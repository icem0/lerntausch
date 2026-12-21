"""Tests for the LernTausch domain models and the JSON roundtrip (AP02)."""

from __future__ import annotations

import json
from dataclasses import fields

import pytest

from custom_components.lerntausch.logic import (
    Challenge,
    Child,
    Rule,
    State,
    Task,
    TaskKind,
    TaskResult,
    challenge_from_json,
    child_from_json,
    rule_from_json,
    state_from_json,
    state_from_json_text,
    state_to_json,
    state_to_json_text,
    task_from_json,
    task_result_from_json,
    to_json,
    validate_child,
    validate_state,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


MATH_TASK = Task(
    task_id="t1",
    kind=TaskKind.MATH,
    payload={"question": "7 + 3 = ?", "expected": 10},
)
MC_TASK = Task(
    task_id="t2",
    kind=TaskKind.MC,
    payload={"question": "Which one is red?", "options": ["red", "blue"]},
)
VOCAB_TASK = Task(
    task_id="t3",
    kind=TaskKind.VOCAB,
    payload={"question": "Wie sagt du Äpfel?", "word": "Äpfel", "translation": "apple"},
)
CHILD = Child(child_id="c1", name="Ada", grade=3, privileges=("garden",))
OTHER_CHILD = Child(child_id="c2", name="Ben", grade=12, locked_until="2026-12-04T08:00:00")
LINKED_CHILD = Child(child_id="c3", name="Cora", grade=2, ha_user_id="u-c3")
LINKED_OTHER = Child(child_id="c4", name="Cai", grade=2, ha_user_id="u-c3")
RULE = Rule(
    rule_id="r1",
    privilege="garden",
    task_ids=("t1", "t2"),
    max_attempts=2,
    expiry_minutes=30,
    lockout_minutes=15,
)
CHALLENGE = Challenge(
    challenge_id="ch1",
    child_id="c1",
    task=MATH_TASK,
    max_attempts=2,
    expiry_minutes=30,
    attempts_used=1,
    issued_at="2026-12-03T16:00:00",
)
RESULT = TaskResult(
    challenge_id="ch1",
    child_id="c1",
    task_id="t1",
    correct=True,
    attempts=1,
    given_answer=10,
    resolved_at="2026-12-03T16:05:00",
)
SAMPLE_STATE = State(
    version=1,
    children=(CHILD, OTHER_CHILD),
    tasks=(MATH_TASK, MC_TASK, VOCAB_TASK),
    rules=(RULE,),
    challenges=(CHALLENGE,),
    results=(RESULT,),
)


def test_roundtrip_text() -> None:
    """A state survives the JSON text roundtrip unchanged."""
    text = state_to_json_text(SAMPLE_STATE)
    restored = state_from_json_text(text)
    expect(restored == SAMPLE_STATE, "text roundtrip must be lossless")
    expect(state_to_json_text(restored) == text, "re-encoding must be stable")


def test_roundtrip_dict() -> None:
    """A state survives the dict-level roundtrip unchanged."""
    encoded = state_to_json(SAMPLE_STATE)
    expect(json.loads(json.dumps(encoded)) == encoded, "encoding must be plain JSON data")
    expect(state_from_json(encoded) == SAMPLE_STATE, "dict roundtrip must be lossless")
    expect(state_to_json(state_from_json(encoded)) == encoded, "dict encoding must be stable")


def test_child_roundtrip() -> None:
    """Single models roundtrip through plain dicts as well."""
    expect(child_from_json(to_json(CHILD)) == CHILD, "child roundtrip must be lossless")
    expect(child_from_json(to_json(OTHER_CHILD)) == OTHER_CHILD, "locked child roundtrip")


def test_child_ha_user_link() -> None:
    """The optional ``Child.ha_user_id`` account link roundtrips and validates."""
    expect(child_from_json(to_json(LINKED_CHILD)) == LINKED_CHILD, "link roundtrip is lossless")
    expect(list(to_json(LINKED_CHILD)) == [f.name for f in fields(Child)], "child key order")
    unlinked = to_json(CHILD)
    expect(child_from_json(unlinked) == CHILD, "a null link decodes to None")
    del unlinked["ha_user_id"]
    expect(child_from_json(unlinked) == CHILD, "a document without the key still decodes")
    with pytest.raises(ValueError, match="child.ha_user_id"):
        validate_child(child_from_json({**unlinked, "ha_user_id": "  "}))
    with pytest.raises(ValueError, match="state.ha_user_id"):
        validate_state(
            State(
                version=1,
                children=(CHILD, LINKED_CHILD, LINKED_OTHER),
                tasks=(MATH_TASK,),
            )
        )


def test_all_task_kinds_roundtrip() -> None:
    """All task kinds roundtrip with payload intact."""
    for task in (MATH_TASK, MC_TASK, VOCAB_TASK):
        expect(task_from_json(to_json(task)) == task, "task roundtrip must be lossless")
    expect(task_from_json(to_json(CHALLENGE.task)) == MATH_TASK, "nested task roundtrip")


def test_challenge_and_rule_roundtrip() -> None:
    """Challenges and rules roundtrip with their embedded/nested data."""
    expect(challenge_from_json(to_json(CHALLENGE)) == CHALLENGE, "challenge roundtrip")
    expect(rule_from_json(to_json(RULE)) == RULE, "rule roundtrip")
    expect(task_result_from_json(to_json(RESULT)) == RESULT, "result roundtrip")


def test_deterministic_key_order() -> None:
    """Encoded dicts use the dataclass field order, not insertion luck."""
    encoded = to_json(SAMPLE_STATE)
    expect(list(encoded) == [f.name for f in fields(State)], "state key order")
    challenge_json = encoded["challenges"][0]
    expect(list(challenge_json) == [f.name for f in fields(Challenge)], "challenge key order")
    expect(list(challenge_json["task"]) == [f.name for f in fields(Task)], "nested task order")
    result_json = encoded["results"][0]
    expect(list(result_json) == [f.name for f in fields(TaskResult)], "result key order")


def test_json_payload_is_plain_data() -> None:
    """Payloads stay plain JSON data, unicode survives, no custom codecs."""
    encoded = to_json(VOCAB_TASK)
    expect(json.dumps(encoded, ensure_ascii=False).count("Äpfel") == 2, "unicode stays verbatim")
    expect(set(encoded["payload"]) == {"question", "word", "translation"}, "payload keys kept")


def test_empty_state_roundtrip() -> None:
    """The default (empty) state roundtrips as well."""
    expect(state_from_json(to_json(State())) == State(), "empty state roundtrip")


def test_the_stored_document_carries_no_class_anchor() -> None:
    """The anchor of a class is config, so it stays out of the stored document."""
    child = Child(child_id="c1", name="Ada", grade=3, grade_school_year=2025)
    state = State(version=1, children=(child,))
    encoded = state_to_json(state)
    expect(
        "grade_school_year" not in encoded["children"][0],
        "the anchor is not stored -- the child subentry holds it",
    )
    expect(
        "generate_math" not in encoded["children"][0],
        "and the math switch is not stored either",
    )
    expect(encoded["children"][0]["grade"] == 3, "the class of today is stored")
    restored = state_from_json(encoded)
    expect(
        restored.children[0].grade_school_year is None,
        "the document knows no anchor -- it is read from the config",
    )


def test_to_json_rejects_non_json_payload() -> None:
    """Non-JSON-safe payload values are rejected, not silently dropped."""
    task = Task(task_id="t9", kind=TaskKind.MATH, payload={"question": "q", "tags": {"a"}})
    with pytest.raises(ValueError, match="cannot JSON-encode"):
        to_json(task)


def test_task_rejects_unknown_kind() -> None:
    """Unknown task kind discriminators are rejected with a hint."""
    data = {"task_id": "t1", "kind": "history", "payload": {"question": "q"}}
    with pytest.raises(ValueError, match="expected one of"):
        task_from_json(data)


def test_task_rejects_missing_key() -> None:
    """Documents must carry exactly the model's keys."""
    with pytest.raises(ValueError, match="missing keys"):
        task_from_json({"task_id": "t1", "payload": {"question": "q"}})


def test_task_rejects_unknown_key() -> None:
    """Unknown keys in the JSON document are rejected."""
    data = {"task_id": "t1", "kind": "math", "payload": {"question": "q"}, "extra": 1}
    with pytest.raises(ValueError, match="unknown keys"):
        task_from_json(data)


def test_task_requires_question() -> None:
    """Every task kind needs a non-empty question in the payload."""
    with pytest.raises(ValueError, match="must not be empty"):
        task_from_json({"task_id": "t1", "kind": "math", "payload": {"question": "  "}})


def test_mc_task_requires_options() -> None:
    """Multiple choice tasks need a non-empty option list."""
    data = {"task_id": "t2", "kind": "mc", "payload": {"question": "q"}}
    with pytest.raises(ValueError, match="non-empty option list"):
        task_from_json(data)


def test_vocab_task_requires_word() -> None:
    """Vocabulary tasks need the word entry in the payload."""
    data = {"task_id": "t3", "kind": "vocab", "payload": {"question": "q"}}
    with pytest.raises(ValueError, match=r"payload\['word'\]"):
        task_from_json(data)


def test_challenge_rejects_over_attempts() -> None:
    """Attempts used may never exceed the attempt limit."""
    data = {
        "challenge_id": "ch1",
        "child_id": "c1",
        "task": to_json(MATH_TASK),
        "max_attempts": 1,
        "expiry_minutes": 30,
        "attempts_used": 2,
        "issued_at": "2026-12-03T16:00:00",
    }
    with pytest.raises(ValueError, match="more attempts used than allowed"):
        challenge_from_json(data)


def test_challenge_rejects_bad_timestamp() -> None:
    """Issued timestamps must be ISO-8601."""
    data = {
        "challenge_id": "ch1",
        "child_id": "c1",
        "task": to_json(MATH_TASK),
        "max_attempts": 2,
        "expiry_minutes": 30,
        "attempts_used": 0,
        "issued_at": "yesterday",
    }
    with pytest.raises(ValueError, match="ISO-8601"):
        challenge_from_json(data)


def test_result_rejects_missing_answer() -> None:
    """A correct result must record the given answer."""
    data = {
        "challenge_id": "ch1",
        "child_id": "c1",
        "task_id": "t1",
        "correct": True,
        "attempts": 1,
        "given_answer": None,
        "resolved_at": "2026-12-03T16:05:00",
    }
    with pytest.raises(ValueError, match="must record the given answer"):
        task_result_from_json(data)


def test_state_rejects_unknown_reference() -> None:
    """Challenges may only reference tasks present in the document."""
    broken = State(
        version=1,
        children=(CHILD,),
        tasks=(MATH_TASK,),
        rules=(),
        challenges=(
            Challenge(
                challenge_id="ch1",
                child_id="c1",
                task=MC_TASK,
                max_attempts=2,
                expiry_minutes=30,
                issued_at="2026-12-03T16:00:00",
            ),
        ),
        results=(),
    )
    with pytest.raises(ValueError, match="unknown task_id"):
        validate_state(broken)


def test_state_rejects_duplicate_ids() -> None:
    """Duplicate challenge ids are rejected."""
    broken = State(
        version=1,
        children=(CHILD,),
        tasks=(MATH_TASK,),
        rules=(),
        challenges=(CHALLENGE, CHALLENGE),
        results=(),
    )
    with pytest.raises(ValueError, match="duplicate entries"):
        validate_state(broken)

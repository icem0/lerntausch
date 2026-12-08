"""
The challenge id is opaque (AP40).

Before AP40 the id was ``ch-<child_id>-<task_id>-<index>``: the **task id**
stood in the payload of every child. The task id of a math task is the
expression ("math:g3:7-3") -- and a task configured by hand may carry the
answer in its id ("hund" for the vocabulary task whose answer is "Hund").

Two things are pinned here:

* the **challenge id** is a one-way digest: it names neither the task nor the
  answer, and it is stable for the same challenge (a stored document keeps its
  ids) while two different tasks never share one;
* the **invariant** "a task id never encodes the answer" holds for what a
  child gets to see: even a task whose freely configured id spells the answer
  out does not put it into the child's handle.

The tests are in the ``logic`` package on purpose: they need no Home Assistant.
"""

from __future__ import annotations

from custom_components.lerntausch.logic import (
    Challenge,
    Child,
    State,
    Task,
    TaskKind,
    Workflow,
    generate_math_task,
    task_id_for,
)
from custom_components.lerntausch.logic.challenge_ids import (
    CHALLENGE_ID_DIGEST_LENGTH,
    challenge_id_digest,
    new_challenge_id,
)

T0 = "2026-12-01T10:00:00"
T1 = "2026-12-01T10:01:00"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def ada() -> Child:
    """Return the child the tests work with."""
    return Child(child_id="c1", name="Ada", grade=3)


def vocab_task(task_id: str, word: str) -> Task:
    """Return a vocabulary task whose answer is ``word``."""
    return Task(
        task_id=task_id,
        kind=TaskKind.VOCAB,
        payload={"question": f"Was bedeutet {word}?", "word": word, "answers": [word]},
    )


# ------------------------------------------------------------- the id is a digest


def test_the_challenge_id_is_a_digest_and_not_the_task_id() -> None:
    """The id names neither the task nor the answer of the task."""
    task = vocab_task("hund", "Hund")
    state = State(children=(ada(),), tasks=(task,))
    challenge_id = new_challenge_id(state, "c1", task)
    expect(challenge_id.startswith("ch-c1-"), "the id keeps the child and its shape")
    expect("hund" not in challenge_id.lower(), "the task id does not stand in the id")
    expect("Hund" not in challenge_id, "the answer does not stand in the id either")
    digest = challenge_id.removeprefix("ch-c1-").rsplit("-", 1)[0]
    expect(len(digest) == CHALLENGE_ID_DIGEST_LENGTH, "the digest has its fixed length")
    expect(
        all(character in "0123456789abcdef" for character in digest),
        "the digest is a hex string",
    )


def test_the_challenge_id_hides_the_formula_of_a_math_task() -> None:
    """The id of a math task does not carry the expression of the task."""
    task = generate_math_task(3, seed=17)
    state = State(children=(ada(),), tasks=(task,))
    challenge_id = new_challenge_id(state, "c1", task)
    expect(task.task_id not in challenge_id, "the task id does not stand in the id")
    expect("g3" not in challenge_id, "nor the class of the task")
    expect("math" not in challenge_id, "nor the kind of the task")



def test_the_challenge_id_is_stable_and_unique() -> None:
    """The same challenge keeps its id; two tasks never share one."""
    first = vocab_task("hund", "Hund")
    second = vocab_task("katze", "Katze")
    state = State(children=(ada(),), tasks=(first, second))
    expect(
        new_challenge_id(state, "c1", first) == new_challenge_id(state, "c1", first),
        "the same challenge keeps its id",
    )
    expect(
        new_challenge_id(state, "c1", first) != new_challenge_id(state, "c1", second),
        "two tasks never share an id",
    )
    expect(
        challenge_id_digest("c1", first.task_id, 0)
        != challenge_id_digest("c1", second.task_id, 0),
        "the digest depends on the task",
    )


def test_the_digest_covers_the_child_the_task_and_the_index() -> None:
    """Every part of the challenge takes part in the digest."""
    task = vocab_task("hund", "Hund")
    base = challenge_id_digest("c1", task.task_id, 0)
    expect(base != challenge_id_digest("c2", task.task_id, 0), "the child is part of it")
    expect(base != challenge_id_digest("c1", "katze", 0), "the task is part of it")
    expect(base != challenge_id_digest("c1", task.task_id, 1), "the index is part of it")


def test_the_index_grows_and_never_reuses_a_pruned_one() -> None:
    """A pruned challenge does not free its index for a second challenge."""
    task = vocab_task("hund", "Hund")
    state = State(children=(ada(),), tasks=(task,))
    first = new_challenge_id(state, "c1", task)
    expect(first.endswith("-0"), "the first challenge of a child has the index zero")
    with_challenge = State(
        children=state.children,
        tasks=state.tasks,
        challenges=(
            Challenge(
                challenge_id=first,
                child_id="c1",
                task=task,
                max_attempts=2,
                expiry_minutes=30,
                attempts_used=0,
                issued_at=T0,
            ),
        ),
    )
    second = new_challenge_id(with_challenge, "c1", task)
    expect(second.endswith("-1"), "the next challenge takes the next index")


# ------------------------------------------------- the invariant: no answer leaks


def test_a_free_task_id_may_not_put_the_answer_into_the_handle() -> None:
    """A task id that spells the answer out does not leak it to the child."""
    # The config flow lets a parent name the task freely -- here the id *is*
    # the answer of the vocabulary task.
    task = vocab_task("Hund", "Hund")
    state = State(children=(ada(),), tasks=(task,))
    challenge_id = new_challenge_id(state, "c1", task)
    expect("Hund" not in challenge_id, "the answer does not stand in the challenge id")
    expect("hund" not in challenge_id.lower(), "nor does the task id")


def test_the_config_flow_task_id_may_not_reach_the_child() -> None:
    """A freely configured task id stays out of the handle the child gets."""
    payload = {
        "question": "Was bedeutet Schnitzel?",
        "word": "Schnitzel",
        "answers": ["Schnitzel"],
    }
    # The config flow lets the parent type the id -- here the answer itself.
    task_id = task_id_for("Schnitzel", TaskKind.VOCAB.value, payload)
    expect(task_id == "Schnitzel", "the config flow takes the typed id as it is")
    task = Task(task_id=task_id, kind=TaskKind.VOCAB, payload=payload)
    state = State(children=(ada(),), tasks=(task,))
    challenge_id = new_challenge_id(state, "c1", task)
    expect("Schnitzel" not in challenge_id, "the answer does not stand in the handle")


def test_the_workflow_hands_out_an_opaque_id() -> None:
    """The id the child gets from the workflow is the opaque one."""
    task = vocab_task("Hund", "Hund")
    start = State(children=(ada(),), tasks=(task,))
    offered = Workflow().start_challenge(start, "c1", T0, seed=17)
    challenge_id = offered.challenges[0].challenge_id
    expect(challenge_id.startswith("ch-c1-"), "the id names the child")
    expect("Hund" not in challenge_id, "and not the answer of the task")

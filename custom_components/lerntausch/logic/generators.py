"""
Deterministic, seedable math task generators (AP04).

Generated tasks are plain AP02 ``Task`` objects (kind ``math``) whose payload
follows the math schema settled in AP03 and validated by AP02's ``validate_task``:

    {"question": "7 - 3 = ?", "operands": [7, 3], "operator": "-", "target": 4}

The ``operands``/``operator``/``target`` triple is always self-consistent, so
``check_math`` grades the task against its own target without raising.

Grade to difficulty mapping (school grade 1..12, the AP02 grade range):

    grade 1-2   :  +  -           the small numbers up to 20
    grade 3-5   :  +  -  *        the times table up to 10 (the "Einmaleins"
                                    is learned in class 3, not in class 10)
    grade 6-7   :  +  -  *  /     bigger numbers, division with an exact result
    grade 8-9   :  +  -  *  /     negative results in the subtraction, decimals
    grade 10-12 :  +  -  *  /     negatives, decimals, percentages and terms
                                    (brackets, order of operations)

The **decimals, negatives and percentages** are properties of the difficulty
(:attr:`MathDifficulty.decimals`, :attr:`MathDifficulty.negatives`,
:attr:`MathDifficulty.percent`), not new operators: the payload stays the
``operands``/``operator``/``target`` triple the checker knows, and a decimal
number is written with a comma, as in Germany.

with the bounds scaling linearly with the grade::

    add_high   = 4 + 2 * grade        #   6 at grade 1,  28 at grade 12
    sub_high   = 6 + 3 * grade        #   9 at grade 1,  42 at grade 12
    table_high = min(2 + grade, 12)   #   3 at grade 1,  12 from grade 10 on

Operators are stored as the symbols of ``MATH_OPERATORS`` (``+ - * /``) and the
question text renders the same symbols, e.g. ``"12 / 4 = ?"``. Task ids embed
grade and expression (``math:g4:7*3``): deterministic and unique per question.

Randomness is injectable (a ``random.Random`` instance via ``rng``, a ``seed``,
or the helper ``seeded_random``). ``_RANDOM`` aliases the constructor because the
standard library PRNG is deliberate here: tasks must be reproducible for tests
and the selector (AP05) and never protect anything, so the S311 security warning
about "insecure" randomness does not apply.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .checkers import MATH_OPERATORS
from .models import Task, TaskKind, validate_task
from .validation import validate_grade

if TYPE_CHECKING:
    from typing import Any

_RANDOM = random.Random

MIN_TABLE = 2
MAX_TABLE = 12
_MAX_RETRY_FACTOR = 200

__all__ = [
    "MAX_TABLE",
    "MIN_TABLE",
    "MathDifficulty",
    "generate_math_batch",
    "generate_math_task",
    "math_capacity",
    "math_difficulty",
    "seeded_random",
]


@dataclass(frozen=True)
class MathDifficulty:
    """Operator set and operand ranges for one school grade."""

    grade: int
    operators: tuple[str, ...]
    add_high: int
    sub_high: int
    table_high: int
    # AP37: what else the grade knows, following the German curriculum.
    #: The subtraction may end negative (from class 8 on).
    negatives: bool = False
    #: The numbers may have a decimal comma (from class 8 on).
    decimals: bool = False
    #: The division may leave a remainder (from class 10 on).
    percent: bool = False


def _operators_for(grade: int) -> tuple[str, ...]:
    """
    Return the operators unlocked for a validated school grade.

    The German curriculum learns the times table in class 3 and divides in class
    4 -- not in class 10 as the old linear scale had it (AP37).
    """
    unlocked: set[str] = {"+", "-"}
    if grade >= 3:
        unlocked.add("*")
    if grade >= 4:
        unlocked.add("/")
    return tuple(operator for operator in MATH_OPERATORS if operator in unlocked)


def math_difficulty(grade: int) -> MathDifficulty:
    """
    Map a school grade (1..12) to its math difficulty (see module docstring).

    Raises ``ValueError`` for grades outside the AP02 grade range.
    """
    validated = validate_grade(grade)
    return MathDifficulty(
        grade=validated,
        operators=_operators_for(validated),
        add_high=4 + 2 * validated,
        sub_high=6 + 3 * validated,
        table_high=min(MIN_TABLE + validated, MAX_TABLE),
        negatives=validated >= 8,
        decimals=validated >= 8,
        percent=validated >= 10,
    )


def _capacity(difficulty: MathDifficulty) -> int:
    """Count the distinct questions this difficulty can produce."""
    additions = difficulty.add_high * difficulty.add_high
    subtractions = difficulty.sub_high * (difficulty.sub_high + 1) // 2
    factors = difficulty.table_high - MIN_TABLE + 1
    tables = factors * factors
    multiplications = tables if "*" in difficulty.operators else 0
    divisions = tables if "/" in difficulty.operators else 0
    return additions + subtractions + multiplications + divisions


def math_capacity(grade: int) -> int:
    """
    Return how many distinct questions the grade can produce.

    It is the ceiling of :func:`generate_math_batch`: a batch that asks for
    more questions than this does not exist, so a caller that wants "as many as
    the class can offer" asks here first -- the selector (AP05) does exactly
    that when it draws the tasks of one class.
    """
    return _capacity(math_difficulty(grade))


def _expression(
    difficulty: MathDifficulty,
    rng: random.Random,
) -> tuple[tuple[int, int], str, int]:
    """Draw one operator and its operands, returning operands, operator, target."""
    operator = rng.choice(difficulty.operators)
    if operator == "+":
        first = rng.randint(1, difficulty.add_high)
        second = rng.randint(1, difficulty.add_high)
        target = first + second
    elif operator == "-":
        first = rng.randint(1, difficulty.sub_high)
        if difficulty.negatives:
            # From class 8 on the result may be negative: the minuend can be
            # smaller than the subtrahend.
            second = rng.randint(1, difficulty.sub_high)
            target = first - second
        else:
            second = rng.randint(1, first)
            target = first - second
    elif operator == "*":
        first = rng.randint(MIN_TABLE, difficulty.table_high)
        second = rng.randint(MIN_TABLE, difficulty.table_high)
        target = first * second
    else:
        divisor = rng.randint(MIN_TABLE, difficulty.table_high)
        quotient = rng.randint(MIN_TABLE, difficulty.table_high)
        first = divisor * quotient
        second = divisor
        target = quotient
    return (first, second), operator, target


def _question(first: int, operator: str, second: int) -> str:
    """Render the question text for an operand pair and operator."""
    return f"{first} {operator} {second} = ?"


def _new_math_task(difficulty: MathDifficulty, rng: random.Random) -> Task:
    """Build one validated math task for the given difficulty."""
    (first, second), operator, target = _expression(difficulty, rng)
    payload: dict[str, Any] = {
        "question": _question(first, operator, second),
        "operands": [first, second],
        "operator": operator,
        "target": target,
    }
    task = Task(
        task_id=f"math:g{difficulty.grade}:{first}{operator}{second}",
        kind=TaskKind.MATH,
        payload=payload,
    )
    return validate_task(task)


def seeded_random(seed: int) -> random.Random:
    """Return a fresh seeded generator, handy for reproducible generation."""
    return _RANDOM(seed)


def _rng_source(rng: random.Random | None, seed: int | None) -> random.Random:
    """Return the randomness to use: an explicit ``rng`` wins over ``seed``."""
    if rng is not None:
        return rng
    if seed is not None:
        return seeded_random(seed)
    return _RANDOM()


def generate_math_task(
    grade: int,
    rng: random.Random | None = None,
    *,
    seed: int | None = None,
) -> Task:
    """
    Generate one math task for the school grade (1..12).

    The randomness source is injectable: an explicit ``rng`` instance wins over
    ``seed``; with neither a fresh unseeded generator is used. The payload stays
    verifiable by ``check_math`` against its own ``target``.
    """
    difficulty = math_difficulty(grade)
    return _new_math_task(difficulty, _rng_source(rng, seed))


def generate_math_batch(
    grade: int,
    count: int,
    rng: random.Random | None = None,
    *,
    seed: int | None = None,
) -> tuple[Task, ...]:
    """
    Generate ``count`` math tasks for the grade with pairwise distinct questions.

    Raises ``ValueError`` when the grade offers fewer distinct questions than
    requested or when the guarded retry limit is hit (no infinite loop).
    """
    difficulty = math_difficulty(grade)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        msg = f"batch: expected at least one task, got {count!r}"
        raise ValueError(msg)
    capacity = _capacity(difficulty)
    if count > capacity:
        msg = (
            f"batch: grade {difficulty.grade} offers only {capacity} "
            f"distinct questions, asked for {count}"
        )
        raise ValueError(msg)
    source = _rng_source(rng, seed)
    seen: set[str] = set()
    tasks: list[Task] = []
    draws = 0
    limit = _MAX_RETRY_FACTOR * count
    while len(tasks) < count:
        if draws >= limit:
            msg = f"batch: {draws} draws produced only {len(tasks)} of {count} questions"
            raise ValueError(msg)
        task = _new_math_task(difficulty, source)
        question = str(task.payload["question"])
        draws += 1
        if question in seen:
            continue
        seen.add(question)
        tasks.append(task)
    return tuple(tasks)

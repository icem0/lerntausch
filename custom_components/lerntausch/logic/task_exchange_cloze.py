"""
Cloze notes of the task exchange format (**AP81**), after Anki's ``Cloze`` type.

A cloze note is one text with numbered gaps, written the way Anki writes them::

    {{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland::Land}}.

Like in Anki, every gap number becomes **one card** -- here: one task. The task
of gap ``c1`` shows the text with that gap blanked (``[…]``, or ``[… (hint)]``
when the gap names a hint) and every other gap filled in with its answer, so
the child answers exactly one gap per task.

Two things Anki allows are refused, because they would make the solution
ambiguous or not machine-checkable in a single answer field:

* the **same gap number twice** (``{{c1::a}} … {{c1::b}}``): Anki asks both
  gaps on one card, but one task here has exactly one answer;
* **nested** or **unbalanced** braces.

An LernTausch extension: accepted alternative spellings of one gap are
separated by ``|`` (``{{c1::Köln|Koeln}}``). The first one fills the gap in the
tasks of the other gaps.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .task_exchange_rules import (
    MAX_QUESTION_CHARS,
    check_answer_not_in_question,
    limited_text,
    short_answers,
)

__all__ = ["MAX_GAPS", "ClozeGap", "cloze_gaps"]

MAX_GAPS = 20

_GAP = re.compile(
    r"\{\{c(?P<number>\d+)::(?P<answer>(?:(?!::|\{\{|\}\}).)+)"
    r"(?:::(?P<hint>(?:(?!\{\{|\}\}).)*))?\}\}"
)


@dataclass(frozen=True)
class ClozeGap:
    """One gap of a cloze text: its number, the question it yields, its answers."""

    number: int
    question: str
    answers: list[str]


def _blank(hint: str) -> str:
    """Return the marker of the asked gap, with the hint when there is one."""
    return f"[… ({hint})]" if hint else "[…]"


def cloze_gaps(value: object, label: str) -> list[ClozeGap]:
    """
    Return the gaps of a cloze text, one task each, or raise ``ValueError``.

    The whole text is checked: at least one gap, every gap number once, no
    braces left over, every gap a short unambiguous answer
    (:func:`.task_exchange_rules.short_answers`), a hint that does not give the
    answer away and a resulting question that does not contain it either.
    """
    text = " ".join(limited_text(value, label, MAX_QUESTION_CHARS).split())
    matches = list(_GAP.finditer(text))
    if not matches:
        msg = f"{label}: a cloze text needs at least one gap like {{{{c1::Antwort}}}}"
        raise ValueError(msg)
    if "{{" in _GAP.sub("", text) or "}}" in _GAP.sub("", text):
        msg = f"{label}: unbalanced or nested braces -- write each gap as {{{{cN::Antwort}}}}"
        raise ValueError(msg)
    if len(matches) > MAX_GAPS:
        msg = f"{label}: at most {MAX_GAPS} gaps, got {len(matches)}"
        raise ValueError(msg)
    parsed = _parse_gaps(matches, label)
    gaps: list[ClozeGap] = []
    for number in sorted(parsed):
        answers, _hint = parsed[number]

        def _fill(match: re.Match[str], asked: int = number) -> str:
            gap_number = int(match["number"])
            if gap_number == asked:
                return _blank(parsed[gap_number][1])
            return parsed[gap_number][0][0]

        question = _GAP.sub(_fill, text)
        check_answer_not_in_question(question, answers, f"{label} c{number}")
        gaps.append(ClozeGap(number=number, question=question, answers=answers))
    return gaps


def _parse_gaps(
    matches: list[re.Match[str]],
    label: str,
) -> dict[int, tuple[list[str], str]]:
    """Return the answers and the hint of every gap number, each number once."""
    parsed: dict[int, tuple[list[str], str]] = {}
    for match in matches:
        number = int(match["number"])
        gap_label = f"{label} c{number}"
        if number < 1:
            msg = f"{gap_label}: gap numbers start at c1"
            raise ValueError(msg)
        if number in parsed:
            msg = (
                f"{gap_label}: the gap number appears twice -- one task has exactly "
                "one answer, number the gaps c1, c2, ..."
            )
            raise ValueError(msg)
        answers = short_answers(match["answer"].split("|"), gap_label)
        hint = " ".join((match["hint"] or "").split())
        if hint:
            check_answer_not_in_question(hint, answers, f"{gap_label} hint")
        parsed[number] = (answers, hint)
    return parsed


"""
The school data of a child: the class, its anchor school year and the school type.

**Q13** of ``docs/WORKINGPLAN.md`` §6: the child form carries the **person's**
data only. The parent names the child by picking their Home Assistant account,
says their **class** and their **school type**; the class counts up on its own
(v0.27.0), so the one setting the parent makes follows the child as long as they
are at school. The **birth year** is the older, derived way of naming a class
and stays for a child whose settings leave the class empty.

The rule this module implements:

* the **school year** runs from 1 September to the end of August and is named
  after the year it starts in -- the school year 2025/26 begins on 1 September
  2025, the German rhythm of schools;
* a class a parent sets belongs to one school year, its **anchor**. From there
  the class counts up once per school year: a child set to class 3 for the
  school year 2025/26 is in class 4 from 1 September 2026 on
  (:func:`class_after_school_year_change`);
* the older way names the class instead: a child born in 2016 turns six in 2022
  and enters school in the school year 2022/23, so in the school year 2025/26
  they are in their **fourth** class -- ``class = school_year - birth_year - 5``,
  the five years between entering school and the class the child is in
  (:func:`class_for_birth_year`).

The school *type* (Grundschule, Mittelschule, Realschule, Gymnasium) is stored
with the child because it is a fact about the person -- it is not part of the
class calculation, which follows from the class and its anchor or from the birth
year alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..const import MAX_GRADE, MIN_GRADE
from .validation import validate_grade, validate_school_year

if TYPE_CHECKING:
    from datetime import date

__all__ = [
    "SCHOOL_TYPES",
    "SCHOOL_YEAR_START",
    "SchoolType",
    "class_after_school_year_change",
    "class_for_birth_year",
    "effective_grade",
    "school_type_label",
    "school_year_start",
]


@dataclass(frozen=True)
class SchoolType:
    """One school type: the technical key and the German label."""

    key: str
    label: str


#: The school types a child can attend. The keys are what the model stores, the
#: labels what the user reads in the dropdown.
SCHOOL_TYPES: tuple[SchoolType, ...] = (
    SchoolType(key="grundschule", label="Grundschule"),
    SchoolType(key="mittelschule", label="Mittelschule"),
    SchoolType(key="realschule", label="Realschule"),
    SchoolType(key="gymnasium", label="Gymnasium"),
)

#: The month and the day a school year starts on: 1 September.
SCHOOL_YEAR_START: tuple[int, int] = (9, 1)


def school_year_start(today: date) -> int:
    """
    Return the year the running school year started in.

    Before 1 September the school year that is running still began in the
    previous calendar year -- on 3 March 2026 the school year is 2025/26, and
    the class of a child moves on 1 September, not on 1 August.
    """
    if today.month >= SCHOOL_YEAR_START[0]:
        return today.year
    return today.year - 1


def class_after_school_year_change(
    grade: int,
    school_year: int | None,
    today: date,
) -> int:
    """
    Return the class a configured one is on ``today``, after every September.

    ``grade`` is the class a parent set, ``school_year`` the school year that
    class was set for -- its anchor. From the anchor the class counts up once
    per school year: set to 3 for 2025/26, the child is a 4 from 1 September
    2026 on and a 5 from 1 September 2027 on.

    Without an anchor the class stands for the school year it is read in, so it
    is kept -- that is the class of a state document, which never carries an
    anchor. The class stays within 1..12: a child at the highest class stays
    there, and a class is an address the task pool and the child card resolve.
    """
    configured = validate_grade(grade, "grade")
    if school_year is None:
        return configured
    anchor = validate_school_year(school_year, "grade_school_year", today)
    elapsed = school_year_start(today) - anchor
    return min(MAX_GRADE, max(MIN_GRADE, configured + elapsed))


def configured_class(
    grade: object,
    school_year: object,
    today: date,
) -> tuple[int | None, int | None]:
    """
    Return the validated ``(grade, grade_school_year)`` one child configures.

    A class that is named has to be anchored to a school year, and a caller that
    gives no anchor -- a hand-written document, a subentry of an older version --
    means "this class, for the school year that runs today"; the form and an
    import write the anchor themselves, so a configured class counts up every
    1 September from there. A school year without a class would name nothing to
    count up and is refused. ``None, None`` means the settings say nothing about
    the class, which is where the birth year takes over.
    """
    if grade is None:
        if school_year is not None:
            msg = "grade_school_year: a school year without a class names nothing to count up"
            raise ValueError(msg)
        return None, None
    anchor = school_year if school_year is not None else school_year_start(today)
    return validate_grade(grade, "grade"), validate_school_year(
        anchor, "grade_school_year", today
    )


def effective_grade(
    grade: int | None,
    school_year: int | None,
    birth_year: int | None,
    fallback: int,
    today: date,
) -> int:
    """
    Return the class a child is in on ``today``, from what its settings name.

    The class a parent set wins and counts up from its anchor; a child whose
    settings name no class gets it from the birth year -- the way an entry
    configured before v0.27.0 reads; a child with neither is read from a state
    document, whose stored class is the fallback. The order lives here so that
    the config subentries, the coordinator and the child form all answer the
    same class.
    """
    if grade is not None:
        return class_after_school_year_change(grade, school_year, today)
    if birth_year is not None:
        return class_for_birth_year(birth_year, today)
    return validate_grade(fallback, "grade")


def class_for_birth_year(birth_year: int, today: date) -> int:
    """
    Return the class (Jahrgangsstufe) a child of that birth year is in.

    A child enters school in the year they turn six, so the school year they
    entered is ``birth_year + 6``; in the school year that started in
    ``school_year_start(today)`` they are ``school_year - birth_year - 5``
    classes along. A birth year that puts the child outside the classes 1..12
    is refused -- too young to be in school, or too old to still be in one.
    """
    grade = school_year_start(today) - birth_year - 5
    if grade < MIN_GRADE:
        msg = (
            f"school: a child born in {birth_year} would be in class {grade}, "
            f"which is below the lowest class ({MIN_GRADE})"
        )
        raise ValueError(msg)
    if grade > MAX_GRADE:
        msg = (
            f"school: a child born in {birth_year} would be in class {grade}, "
            f"which is above the highest class ({MAX_GRADE})"
        )
        raise ValueError(msg)
    return grade


def school_type_label(key: str) -> str:
    """
    Return the German label of a school type key.

    An unknown key is returned unchanged, so an imported document with a school
    type this version does not know still shows what it says.
    """
    for school_type in SCHOOL_TYPES:
        if school_type.key == key:
            return school_type.label
    return key

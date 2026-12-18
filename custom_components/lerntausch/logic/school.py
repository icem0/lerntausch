"""
The school data of a child: the birth year, the school type and the class.

**Q13** of ``docs/WORKINGPLAN.md`` §6: the child form carries the **person's**
data only. The parent names the child by picking their Home Assistant account,
gives their **birth year** and their **school type**; the **class** (the
Jahrgangsstufe) is not asked for -- it follows from the birth year, because a
child enters school in the year they turn six and the school year starts on
1 August.

The rule this module implements:

* the **school year** runs from 1 August to 31 July and is named after the year
  it starts in -- the school year 2025/26 begins on 1 August 2025;
* a child born in 2016 turns six in 2022 and enters school in the school year
  2022/23, so in the school year 2025/26 they are in their **fourth** class;
* therefore ``class = school_year - birth_year - 5`` -- the five years between
  entering school and the class the child is in.

The birth *year* is what the parent knows; the exact day would only move a
child across the 1 August boundary, and the school year already does that.

The **school type** (Grundschule, Mittelschule, Realschule, Gymnasium) is stored
with the child because it is a fact about the person -- it is not part of the
class calculation, which follows from the birth year alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..const import MAX_GRADE, MIN_GRADE

if TYPE_CHECKING:
    from datetime import date

__all__ = [
    "SCHOOL_TYPES",
    "SchoolType",
    "class_for_birth_year",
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

#: The month the school year starts in (1 = January, so 8 = August).
_SCHOOL_YEAR_START_MONTH = 8


def school_year_start(today: date) -> int:
    """
    Return the year the running school year started in.

    Before 1 August the school year that is running still began in the
    previous calendar year -- on 3 March 2026 the school year is 2025/26.
    """
    if today.month >= _SCHOOL_YEAR_START_MONTH:
        return today.year
    return today.year - 1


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

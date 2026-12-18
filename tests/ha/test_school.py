"""
The school data of a child: the class derived from the birth year (AP24).

**Q13** of ``docs/WORKINGPLAN.md`` §6: the child form asks for the **birth
year** and the **school type**; the **class** (Jahrgangsstufe) follows from the
birth year, because a child enters school in the year they turn six and the
school year starts on 1 August.

These tests pin that rule -- the school year boundary, the class of a birth year
and the refusal of a birth year that would place a child outside the classes.
"""

from __future__ import annotations

from datetime import date

from custom_components.lerntausch.logic import (
    SCHOOL_TYPES,
    class_for_birth_year,
    school_type_label,
    school_year_start,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_school_year_starts_in_august() -> None:
    """The school year that runs in December started in the same year."""
    expect(
        school_year_start(date(2026, 12, 7)) == 2026,
        "in December the school year started this year",
    )
    expect(
        school_year_start(date(2026, 8, 1)) == 2026,
        "on 1 August the new school year starts",
    )
    expect(
        school_year_start(date(2026, 7, 31)) == 2025,
        "the day before, the school year that began last year still runs",
    )
    expect(
        school_year_start(date(2026, 3, 15)) == 2025,
        "in March the running school year began last year",
    )


def test_class_follows_the_birth_year() -> None:
    """A child born in 2016 is in their fifth class in the school year 2026/27."""
    expect(
        class_for_birth_year(2016, date(2026, 12, 7)) == 5,
        "born in 2016, entered school in 2022/23, so in 2026/27 the child is in class five",
    )
    expect(
        class_for_birth_year(2015, date(2026, 12, 7)) == 6,
        "born in 2015, the child is one class further",
    )
    expect(
        class_for_birth_year(2020, date(2026, 12, 7)) == 1,
        "born in 2020, the child entered school and is in the first class",
    )


def test_class_moves_with_the_school_year() -> None:
    """The same birth year means a higher class a year later."""
    expect(
        class_for_birth_year(2016, date(2026, 12, 7))
        == class_for_birth_year(2016, date(2027, 12, 7)) - 1,
        "a year later the child is one class further",
    )


def test_impossible_birth_year_is_refused() -> None:
    """A birth year that would place the child outside the classes is refused."""
    try:
        class_for_birth_year(2022, date(2026, 12, 7))
    except ValueError as err:
        expect("below the lowest class" in str(err), "the reason names the problem")
        return
    msg = "a birth year below the school age is refused"
    raise AssertionError(msg)


def test_a_birth_year_beyond_the_school_is_refused() -> None:
    """A child who would have left school is refused as well."""
    try:
        class_for_birth_year(2000, date(2026, 12, 7))
    except ValueError as err:
        expect("above the highest class" in str(err), "the reason names the problem")
        return
    msg = "a birth year beyond the school years is refused"
    raise AssertionError(msg)


def test_school_types_are_the_four_german_ones() -> None:
    """The school types include Grundschule, Mittelschule, Realschule and Gymnasium."""
    expect(
        [school_type.key for school_type in SCHOOL_TYPES]
        == ["grundschule", "mittelschule", "realschule", "gymnasium"],
        "four school types with stable keys",
    )
    expect(
        [school_type.label for school_type in SCHOOL_TYPES]
        == ["Grundschule", "Mittelschule", "Realschule", "Gymnasium"],
        "the German labels",
    )
    expect(school_type_label("gymnasium") == "Gymnasium", "a key resolves to its label")
    expect(school_type_label("unknown") == "unknown", "an unknown key stays as it is")

"""
The school data of a child: the class, its anchor and the school type (AP24).

**Q13** of ``docs/WORKINGPLAN.md`` §6: since v0.27.0 the child form asks for the
**class** itself and counts it up on its own, because a child enters school in
the year they turn six and the **school year starts on 1 September**. The
**birth year** stays as the older, derived way of naming a class.

These tests pin the rules -- the school year boundary, the class of a birth year,
the class that counted up since its anchor and the refusal of a birth year that
would place a child outside the classes.
"""

from __future__ import annotations

from datetime import date

from custom_components.lerntausch.logic import (
    SCHOOL_TYPES,
    class_after_school_year_change,
    class_for_birth_year,
    configured_class,
    effective_grade,
    school_type_label,
    school_year_start,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def test_school_year_starts_in_september() -> None:
    """The school year that runs in December started in the same year."""
    expect(
        school_year_start(date(2026, 12, 7)) == 2026,
        "in December the school year started this year",
    )
    expect(
        school_year_start(date(2026, 9, 1)) == 2026,
        "on 1 September the new school year starts",
    )
    expect(
        school_year_start(date(2026, 8, 31)) == 2025,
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


def test_the_configured_class_counts_up_once_per_school_year() -> None:
    """A class set for 2025/26 is one higher from 1 September 2026 on (v0.27.0)."""
    expect(
        class_after_school_year_change(3, 2025, date(2025, 10, 4)) == 3,
        "in its own school year the class the parent set stays",
    )
    expect(
        class_after_school_year_change(3, 2025, date(2026, 8, 31)) == 3,
        "until the day before the next September it is still the same class",
    )
    expect(
        class_after_school_year_change(3, 2025, date(2026, 9, 1)) == 4,
        "from the next 1 September on the child moved up one class",
    )
    expect(
        class_after_school_year_change(3, 2025, date(2028, 3, 15)) == 5,
        "two school years later the class moved up twice",
    )


def test_the_counted_up_class_stays_within_the_school() -> None:
    """A child that would count past the highest class stays in it."""
    expect(
        class_after_school_year_change(12, 2025, date(2026, 12, 7)) == 12,
        "the highest class does not move beyond the school",
    )
    expect(
        class_after_school_year_change(1, None, date(2026, 12, 7)) == 1,
        "a class without an anchor -- the one of a state document -- is kept",
    )


def test_an_anchor_may_not_name_a_school_year_that_has_not_begun() -> None:
    """In March the running school year began last year -- this year has not begun."""
    expect(
        class_after_school_year_change(3, 2025, date(2026, 3, 15)) == 3,
        "the running school year is a valid anchor",
    )
    expect(
        class_after_school_year_change(3, 2026, date(2026, 12, 7)) == 3,
        "in December the anchor of this year is the running one",
    )
    try:
        class_after_school_year_change(3, 2026, date(2026, 3, 15))
    except ValueError as err:
        expect("school year must be between" in str(err), "the reason names the problem")
        return
    msg = "an anchor of a school year that has not begun yet is refused"
    raise AssertionError(msg)


def test_a_configured_class_may_not_be_anchored_to_a_future_school_year() -> None:
    """The class of a child names the same anchor -- and refuses it as well."""
    try:
        configured_class(3, 2026, date(2026, 3, 15))
    except ValueError as err:
        expect("school year must be between" in str(err), "the reason names the problem")
        return
    msg = "a class that is anchored to a school year of the future is refused"
    raise AssertionError(msg)


def test_the_configured_class_wins_over_the_birth_year() -> None:
    """The class the parent set beats the one the birth year would give."""
    expect(
        effective_grade(2, 2025, 2016, 4, date(2026, 12, 7)) == 3,
        "the configured class counts up since its anchor",
    )
    expect(
        effective_grade(None, None, 2016, 4, date(2026, 12, 7))
        == class_for_birth_year(2016, date(2026, 12, 7)),
        "without a class the birth year gives one -- the rule before v0.27.0",
    )
    expect(
        effective_grade(None, None, None, 4, date(2026, 12, 7)) == 4,
        "a child that names neither keeps the class its document carries",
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

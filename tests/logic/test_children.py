"""
Tests for the child config-subentry shape and its reconciliation (AP15).

**Q3** of ``docs/WORKINGPLAN.md`` §6 is pinned here: the child *config subentry* is
the source of truth for what an entry configures about a child, while the stored
``State`` keeps the runtime data. So the tests check both directions -- submitted
form input to the mapping core stores as ``ConfigSubentry.data``, that mapping plus
the stored child to a validated ``Child``, and a ``State`` child without a subentry
being **dropped** together with its runtime references (rule 5 of §5).

The subentry is handled as the ``(unique_id, data)`` pair, never as a core object,
so these tests need no Home Assistant shim.
"""

from __future__ import annotations

from datetime import date

import pytest

from custom_components.lerntausch.logic import (
    BIRTH_YEAR_KEY,
    CHILD_DATA_KEYS,
    CHILD_ID_KEY,
    CHILD_SUBENTRY_TYPE,
    FILTER_KEYS,
    GENERATE_MATH_KEY,
    GRADE_KEY,
    GRADE_SCHOOL_YEAR_KEY,
    HA_USER_ID_KEY,
    MAX_GRADE,
    MIN_GRADE,
    NAME_KEY,
    PIN_KEY,
    PRIVILEGES_KEY,
    SCHOOL_TYPE_KEY,
    Challenge,
    Child,
    State,
    Task,
    TaskKind,
    TaskResult,
    child_from_subentry,
    child_id_for,
    child_id_from_name,
    child_to_subentry,
    children_from_subentries,
    class_after_school_year_change,
    class_for_birth_year,
    normalise_child_data,
    reconcile_children,
    school_year_start,
    validate_child,
    validate_state,
)

NOW = "2026-12-03T16:00:00"
LATER = "2026-12-03T17:00:00"


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


TASK = Task(task_id="t1", kind=TaskKind.MATH, payload={"question": "2 + 2 = ?", "expected": 4})
STORED = Child(
    child_id="ada",
    name="Ada",
    grade=4,
    privileges=("garden",),
    ha_user_id="user-1",
    locked_until=LATER,
    # The gamification of AP86 is runtime data too (it was found in a real
    # Home Assistant: without these the score was gone after every restart).
    points=165,
    total_solved=14,
    total_correct=11,
    day_streak=3,
    last_active_day="2026-12-15",
    badges=("first_task", "ten_tasks"),
)
STATE_WITH_RUNTIME = State(
    children=(
        STORED,
        Child(child_id="bo", name="Bo", grade=2),
    ),
    tasks=(TASK,),
    challenges=(
        Challenge(
            challenge_id="ch1",
            child_id="ada",
            task=TASK,
            max_attempts=2,
            expiry_minutes=30,
            issued_at=NOW,
        ),
        Challenge(
            challenge_id="ch2",
            child_id="bo",
            task=TASK,
            max_attempts=2,
            expiry_minutes=30,
            issued_at=NOW,
        ),
    ),
    results=(
        TaskResult(
            challenge_id="ch1",
            child_id="ada",
            task_id="t1",
            correct=True,
            attempts=1,
            given_answer=4,
            resolved_at=LATER,
        ),
        TaskResult(
            challenge_id="ch2",
            child_id="bo",
            task_id="t1",
            correct=False,
            attempts=2,
            given_answer=5,
            resolved_at=LATER,
        ),
    ),
)


def test_subentry_type_and_keys() -> None:
    """
    The subentry type and the config keys of one child are pinned.

    **Q13**: the config carries the **person's** data -- the account, the class
    and its anchor school year, the birth year and the school type. Since v0.27.0
    the class is **configured** and counts up every 1 September; the birth year
    stays as the older way of naming one, used when the class is left empty. The
    privileges are runtime data and the PIN is gone.

    **AP58** adds the four **task filters** of the child, whitelist first, so the
    config keys grow by exactly those four -- and nothing else.
    """
    expect(CHILD_SUBENTRY_TYPE == "child", "the subentry type is child")
    expect(
        CHILD_DATA_KEYS
        == (
            NAME_KEY,
            HA_USER_ID_KEY,
            GRADE_KEY,
            GRADE_SCHOOL_YEAR_KEY,
            BIRTH_YEAR_KEY,
            SCHOOL_TYPE_KEY,
            *FILTER_KEYS,
            GENERATE_MATH_KEY,
        ),
        "the config keys are name, account link, class and anchor, birth year, "
        "school type, filters, math switch",
    )
    expect(CHILD_ID_KEY not in CHILD_DATA_KEYS, "the child id is the subentry's unique_id")
    expect(GRADE_KEY in CHILD_DATA_KEYS, "the class is configured since v0.27.0")
    expect(
        GRADE_SCHOOL_YEAR_KEY in CHILD_DATA_KEYS,
        "the class comes with the school year it was set for",
    )
    expect(PRIVILEGES_KEY not in CHILD_DATA_KEYS, "the privileges are runtime data")
    expect(PIN_KEY not in CHILD_DATA_KEYS, "the PIN is gone")


def test_child_id_is_a_slug_of_the_name() -> None:
    """An omitted child id is derived from the name: lowercased, dash-joined."""
    expect(child_id_from_name(" Ada Bo ") == "ada-bo", "spaces become one dash")
    expect(child_id_from_name("Ada2") == "ada2", "digits are kept")
    expect(child_id_for("custom", "Ignored") == "custom", "an explicit id wins")
    expect(child_id_for(None, "Ignored") == "ignored", "a missing id falls back to the slug")


def test_name_without_letters_has_no_child_id() -> None:
    """A name of punctuation alone cannot address a subentry."""
    with pytest.raises(ValueError, match="no child id"):
        child_id_from_name("?!")


def test_normalise_gives_complete_data() -> None:
    """
    A name-only submission fills every **person** key, ``None`` for the rest.

    **AP58**: the four **task filters** are the exception -- a filter the subentry
    says nothing about stays **out** of the data, which is both the shape a
    document from before AP58 has and what keeps the stored list of such a
    document working. A filter that **is** named, even as an empty list, is a
    real answer and gets stored (see ``test_an_empty_filter_is_stored``).
    """
    data = normalise_child_data({"name": " Ada "})
    expect(
        set(data)
        == set(CHILD_DATA_KEYS)
        - set(FILTER_KEYS)
        - {GENERATE_MATH_KEY, GRADE_KEY, GRADE_SCHOOL_YEAR_KEY},
        "the person's complete config shape is stored -- a class it names is not",
    )
    expect(GRADE_KEY not in data, "a form that names no class stores no class")
    expect(not data.keys() & set(FILTER_KEYS), "a filter that says nothing is not stored")
    expect(data[NAME_KEY] == "Ada", "the name is trimmed")
    expect(data[HA_USER_ID_KEY] is None, "no account link configured")
    expect(data[BIRTH_YEAR_KEY] is None, "no birth year configured")
    expect(data[SCHOOL_TYPE_KEY] is None, "no school type configured")


def test_normalise_keeps_every_configured_field() -> None:
    """A full submission is validated and stored as complete subentry data."""
    data = normalise_child_data(
        {
            "name": "Ada",
            "ha_user_id": " user-1 ",
            "grade": 3,
            "grade_school_year": 2024,
            "birth_year": 2016,
            "school_type": "gymnasium",
        }
    )
    expect(data[HA_USER_ID_KEY] == "user-1", "the account link is trimmed")
    expect(data[GRADE_KEY] == 3, "the class the form named is kept")
    expect(data[GRADE_SCHOOL_YEAR_KEY] == 2024, "and the school year it belongs to")
    expect(data[BIRTH_YEAR_KEY] == 2016, "the birth year is kept as an int")
    expect(data[SCHOOL_TYPE_KEY] == "gymnasium", "the school type is kept")


def test_normalise_rejects_malformed_input() -> None:
    """A missing, blank, unknown or invalid value never reaches core."""
    with pytest.raises(ValueError, match="missing keys"):
        normalise_child_data({"birth_year": 2016})
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_child_data({"name": "Ada", "grade_min": 2})
    with pytest.raises(ValueError, match="must not be empty"):
        normalise_child_data({"name": "   "})
    with pytest.raises(ValueError, match="birth year must be between"):
        normalise_child_data({"name": "Ada", "birth_year": 1800})
    with pytest.raises(ValueError, match="grade must be between"):
        normalise_child_data({"name": "Ada", "grade": 13})
    with pytest.raises(ValueError, match="school year must be between"):
        normalise_child_data({"name": "Ada", "grade": 3, "grade_school_year": 1800})
    with pytest.raises(ValueError, match="a school year without a class"):
        normalise_child_data({"name": "Ada", "grade_school_year": 2024})
    with pytest.raises(ValueError, match="unknown school type"):
        normalise_child_data({"name": "Ada", "school_type": "havard"})


def test_subentry_wins_over_the_stored_child() -> None:
    """The subentry names the person: account, birth year and school type come from it."""
    merged = child_from_subentry(
        "ada",
        {NAME_KEY: "Ada", HA_USER_ID_KEY: "user-2", BIRTH_YEAR_KEY: 2016},
        STORED,
    )
    expect(merged.ha_user_id == "user-2", "a configured account wins over the stored one")
    expect(merged.birth_year == 2016, "the birth year comes from the subentry")
    expect(merged.name == "Ada", "the name comes from the subentry")
    fresh = child_from_subentry(
        "ada", {NAME_KEY: "Ada", HA_USER_ID_KEY: "user-2", BIRTH_YEAR_KEY: 2016}
    )
    expect(child_from_subentry("ada", child_to_subentry(fresh)) == fresh, "a roundtrip is stable")


def test_the_class_follows_the_birth_year() -> None:
    """The class is derived from the birth year, not configured (``Q13``)."""
    child = child_from_subentry("ada", {NAME_KEY: "Ada", BIRTH_YEAR_KEY: 2016}, None)
    expect(
        child.grade == class_for_birth_year(2016, date.today()),
        "the class is the one the birth year gives",
    )
    expect(child.birth_year == 2016, "the birth year is kept with the child")
    expect(child.grade_school_year is None, "a child that names no class has no anchor")


def test_a_configured_class_counts_up_since_its_anchor() -> None:
    """Since v0.27.0 the class the subentry names moves up every 1 September."""
    child = child_from_subentry(
        "ada",
        {NAME_KEY: "Ada", GRADE_KEY: 2, GRADE_SCHOOL_YEAR_KEY: 2024},
        None,
    )
    expect(
        child.grade == class_after_school_year_change(2, 2024, date.today()),
        "the class moved up since the school year it was set for",
    )
    expect(
        child.grade > 2,
        "the anchor is in the past, so today's class is a higher one",
    )
    expect(child.grade_school_year == 2024, "the anchor stays with the config")
    current = child_from_subentry(
        "ada",
        {
            NAME_KEY: "Ada",
            GRADE_KEY: 2,
            GRADE_SCHOOL_YEAR_KEY: school_year_start(date.today()),
        },
        None,
    )
    expect(current.grade == 2, "a class anchored to the running school year stands")
    highest = child_from_subentry(
        "ada",
        {NAME_KEY: "Ada", GRADE_KEY: MAX_GRADE, GRADE_SCHOOL_YEAR_KEY: 2024},
        None,
    )
    expect(highest.grade == MAX_GRADE, "a child at the highest class stays in it")


def test_the_class_the_settings_name_wins_over_the_birth_year() -> None:
    """The class a parent set beats the one the birth year would give."""
    child = child_from_subentry(
        "ada",
        {NAME_KEY: "Ada", GRADE_KEY: 2, GRADE_SCHOOL_YEAR_KEY: 2025, BIRTH_YEAR_KEY: 2016},
        None,
    )
    expect(
        child.grade == class_after_school_year_change(2, 2025, date.today()),
        "the configured class counts up and the birth year is only the fallback",
    )
    expect(child.birth_year == 2016, "the birth year is still kept with the child")


def test_stored_runtime_data_survives() -> None:
    """An unlinked account, a stored class and a lockout stay from the document."""
    child = child_from_subentry("ada", {"name": "Ada"}, STORED)
    expect(child.privileges == ("garden",), "the privilege the workflow unlocked stays")
    expect(child.ha_user_id == "user-1", "a stored account link survives")
    expect(child.locked_until == LATER, "a lockout is runtime data, always kept")
    expect(child.grade == 4, "without a birth year the stored class stays")
    fresh = child_from_subentry("ada", {"name": "Ada"})
    expect(fresh.grade == MIN_GRADE, "a new child without a birth year gets the default")
    expect(fresh.locked_until is None, "a new child is not locked out")


def test_the_score_survives_the_reload() -> None:
    """
    The points, the level, the streak and the badges are runtime data (AP86).

    The subentry configures the **person**; the score belongs to the child and
    lives in the stored document. Without this the whole gamification would be
    gone after every restart of Home Assistant.
    """
    child = child_from_subentry("ada", {"name": "Ada"}, STORED)
    expect(child.points == 165, "the points stay")
    expect(child.total_solved == 14, "the solved tasks stay")
    expect(child.total_correct == 11, "the right answers stay")
    expect(child.day_streak == 3, "the day streak stays")
    expect(child.last_active_day == "2026-12-15", "the day of the last activity stays")
    expect(child.badges == ("first_task", "ten_tasks"), "the badges stay")
    fresh = child_from_subentry("ada", {"name": "Ada"})
    expect(fresh.points == 0, "a new child has no points")
    expect(fresh.badges == (), "and no badges")


def test_the_pin_is_gone() -> None:
    """The PIN placeholder has left the child's config (``Q13``)."""
    with pytest.raises(ValueError, match="unknown keys"):
        normalise_child_data({"name": "Ada", PIN_KEY: "9999"})
    expect(PIN_KEY not in CHILD_DATA_KEYS, "the PIN is not a config key any more")


def test_children_follow_subentry_order() -> None:
    """Every subentry pair builds one child, in the order the entry holds them."""
    children = children_from_subentries(
        (
            ("bo", {NAME_KEY: "Bo"}),
            ("ada", {NAME_KEY: "Ada", BIRTH_YEAR_KEY: 2016}),
        )
    )
    expect(tuple(child.child_id for child in children) == ("bo", "ada"), "subentry order is kept")
    expect(
        tuple(child.grade for child in children)
        == (MIN_GRADE, class_for_birth_year(2016, date.today())),
        "each child reads its own data",
    )
    expect(children_from_subentries(()) == (), "an entry without subentries configures nobody")
    validate_child(children[1])


def test_duplicate_child_ids_are_rejected() -> None:
    """Two subentries addressing one child would make the document ambiguous."""
    with pytest.raises(ValueError, match="duplicate"):
        children_from_subentries(
            (("ada", {NAME_KEY: "Ada"}), ("ada", {NAME_KEY: "Ada Bo"}))
        )


def test_duplicate_account_links_are_rejected() -> None:
    """AP13 resolves a child role through a unique account link."""
    with pytest.raises(ValueError, match="duplicate"):
        children_from_subentries(
            (
                ("ada", {NAME_KEY: "Ada", HA_USER_ID_KEY: "user-1"}),
                ("bo", {NAME_KEY: "Bo", HA_USER_ID_KEY: "user-1"}),
            )
        )


def test_reconcile_keeps_configured_children() -> None:
    """A subentry-matching child keeps its stored runtime data (Q3)."""
    configured = children_from_subentries((("ada", {"name": "Ada"}),), STATE_WITH_RUNTIME)
    reconciled, issues = reconcile_children(STATE_WITH_RUNTIME, configured)
    expect(configured == (STORED,), "the subentry only adds nothing, the stored child survives")
    expect(reconciled.children == configured, "the configured child is kept")
    expect(len(reconciled.challenges) == 1, "its runtime data survives")
    expect(len(reconciled.results) == 1, "its runtime data survives")
    expect(
        issues
        == (
            "state_children_without_subentry: ['bo']",
            "pruned_runtime_of_dropped_children: 1 challenges, 1 results",
        ),
        "the dropped child and its runtime data are reported",
    )
    validate_state(reconciled)


def test_reconcile_drops_state_children_without_subentry() -> None:
    """A stored child with no subentry is dropped, never kept alive (rule 5)."""
    configured = children_from_subentries((("ada", {"name": "Ada"}),), STATE_WITH_RUNTIME)
    reconciled, _ = reconcile_children(STATE_WITH_RUNTIME, configured)
    expect(
        tuple(child.child_id for child in reconciled.children) == ("ada",),
        "only the configured child stays",
    )
    expect(
        tuple(result.child_id for result in reconciled.results) == ("ada",),
        "its orphan results are pruned",
    )
    expect(
        {challenge.child_id for challenge in reconciled.challenges} == {"ada"},
        "orphan challenges are pruned too",
    )


def test_reconcile_of_an_unchanged_entry_is_a_no_op() -> None:
    """Re-reading every stored child changes nothing and reports nothing."""
    configured = children_from_subentries(
        (
            ("ada", child_to_subentry(STORED)),
            ("bo", child_to_subentry(Child(child_id="bo", name="Bo", grade=2))),
        ),
        STATE_WITH_RUNTIME,
    )
    reconciled, issues = reconcile_children(STATE_WITH_RUNTIME, configured)
    expect(reconciled == STATE_WITH_RUNTIME, "the document is unchanged")
    expect(issues == (), "nothing was repaired")

"""
The **task filters** of a child (**AP58**, **Q17** of §13).

A child may restrict the tasks they are offered: a **whitelist** and a
**blacklist**, each of task ids and of catalog tags. Three things are pinned
here, and they are the three places the feature touches:

* **the form's data** (:func:`parse_filter_list`): a list of names, unique and
  non-blank, and -- the subtle half -- an **empty** list is a real answer while
  an **absent** key is not, which is what lets a document from before AP58 keep
  its filters and a reconfigured child switch one off;
* **the child subentry**: the four lists are stored, read back and **labelled**
  -- an unknown tag is refused with the tags the catalog does use, because a
  filter that can never match would silently strike everything out;
* **the decision** (:func:`task_allowed`): whitelist first, blacklist removes
  afterwards, and a task that came by hand or from the generators has **no tag
  at all**, so it is only filterable by task id.

The allocation itself stays in ``test_selector.py``; this file only pins the
predicate and the data, which are pure and need no Home Assistant.
"""

from __future__ import annotations

import pytest

from custom_components.lerntausch.logic import (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    FILTER_KEYS,
    Child,
    Task,
    TaskKind,
    catalog_topics,
    catalog_topics_of,
    child_from_json,
    child_from_subentry,
    child_to_subentry,
    normalise_child_data,
    parse_filter_list,
    task_allowed,
    to_json,
    validate_child,
)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        msg = message
        raise AssertionError(msg)


def _plus_task(task_id: str) -> Task:
    """Return one math task a parent configured by hand -- no grade, no tag."""
    return Task(task_id=task_id, kind=TaskKind.MATH, payload={"question": "2 + 2 = ?"})


def test_parse_of_the_four_filter_lists() -> None:
    """A submitted filter list is trimmed, unique and non-blank; absent stays absent."""
    expect(parse_filter_list(None, "allowed_task_ids") is None, "an absent key says nothing")
    expect(parse_filter_list([], "allowed_topics") == (), "an empty list restricts nothing")
    expect(
        parse_filter_list([" plus ", "minus"], "allowed_topics") == ("plus", "minus"),
        "the entries are trimmed",
    )
    with pytest.raises(ValueError, match="duplicate entries"):
        parse_filter_list(["plus", "plus"], "allowed_topics")
    with pytest.raises(ValueError, match=r"allowed_topics\[1\]: must not be empty"):
        parse_filter_list(["plus", " "], "allowed_topics")
    with pytest.raises(ValueError, match="expected a list"):
        parse_filter_list("plus,minus", "allowed_topics")


def test_the_filters_are_stored_and_read_back() -> None:
    """The four lists survive the subentry roundtrip; an unfiltered child stays as before."""
    filtered = Child(
        child_id="ada",
        name="Ada",
        grade=3,
        allowed_task_ids=("math-3-4",),
        allowed_topics=("plus",),
        blocked_task_ids=("vocab-apple",),
        blocked_topics=("minus",),
    )
    stored = child_to_subentry(filtered)
    expect(
        stored[ALLOWED_TASK_IDS_KEY] == ("math-3-4",),
        "the whitelist of tasks is written back",
    )
    expect(stored[BLOCKED_TOPICS_KEY] == ("minus",), "the blacklist of tags is written back")
    expect(
        child_from_subentry("ada", stored, filtered) == filtered,
        "reading the subentry again yields the same child",
    )
    plain = Child(child_id="bo", name="Bo", grade=3)
    plain_stored = child_to_subentry(plain)
    expect(
        not set(plain_stored) & set(FILTER_KEYS),
        "a child without filters keeps the subentry shape of the older releases",
    )


def test_an_empty_filter_is_a_real_answer() -> None:
    """An empty whitelist is stored -- it restricts nothing, unlike an absent key."""
    data = {"name": "Ada", ALLOWED_TASK_IDS_KEY: []}
    normalised = normalise_child_data(data)
    expect(ALLOWED_TASK_IDS_KEY in normalised, "the answer the form gave is stored")
    expect(normalised[ALLOWED_TASK_IDS_KEY] == (), "the answer is the empty list")
    expect(
        child_from_subentry("ada", normalised).allowed_task_ids == (),
        "and the child is not restricted",
    )


def test_duplicate_and_blank_filter_entries_are_refused() -> None:
    """A list the form cannot read back never reaches a subentry."""
    with pytest.raises(ValueError, match="duplicate entries"):
        child_from_subentry("ada", {"name": "Ada", ALLOWED_TASK_IDS_KEY: ["t1", "t1"]})
    with pytest.raises(ValueError, match="must not be empty"):
        child_from_subentry("ada", {"name": "Ada", BLOCKED_TASK_IDS_KEY: ["t1", ""]})


def test_an_unknown_tag_is_refused_with_the_tags_of_the_catalog() -> None:
    """A tag the catalog does not use would strike everything out -- it is refused."""
    with pytest.raises(ValueError, match="unknown topic"):
        child_from_subentry("ada", {"name": "Ada", ALLOWED_TOPICS_KEY: ["wolves"]})
    with pytest.raises(ValueError, match="unknown topic"):
        child_from_subentry("ada", {"name": "Ada", BLOCKED_TOPICS_KEY: ["wolves"]})
    data = {"name": "Ada", ALLOWED_TOPICS_KEY: [catalog_topics()[0]]}
    expect(
        child_from_subentry("ada", data).allowed_topics == (catalog_topics()[0],),
        "a tag the catalog does use is kept",
    )


def test_the_json_roundtrip_keeps_the_filters_optional() -> None:
    """A document from before AP58 loads, and one with filters round-trips."""
    old = {
        "child_id": "ada",
        "name": "Ada",
        "grade": 3,
        "privileges": [],
        "ha_user_id": None,
        "locked_until": None,
        "birth_year": None,
        "school_type": None,
        "lockout_count": 0,
        "streak": 0,
    }
    expect(child_from_json(old).allowed_topics == (), "an older document still loads")
    fresh = Child(
        child_id="ada",
        name="Ada",
        grade=3,
        allowed_topics=("plus",),
        blocked_task_ids=("vocab-apple",),
    )
    expect(
        child_from_json(to_json(fresh)) == fresh,
        "a document with filters round-trips",
    )
    with pytest.raises(ValueError, match=r"allowed_topics\[1\]: must not be empty"):
        child_from_json({**old, "allowed_topics": ["plus", ""]})
    with pytest.raises(ValueError, match="duplicate entries"):
        validate_child(
            Child(child_id="ada", name="Ada", grade=3, allowed_task_ids=("t1", "t1"))
        )


def test_the_filters_apply_whitelist_first_blacklist_after() -> None:
    """A blacklisted task is out even when a whitelist named it -- the decided order."""
    plus = _plus_task("math-3-4")
    minus = _plus_task("math-3-5")
    both = Child(
        child_id="ada",
        name="Ada",
        grade=3,
        allowed_task_ids=("math-3-4", "math-3-5"),
        blocked_task_ids=("math-3-5",),
    )
    expect(task_allowed(both, plus), "the whitelisted task is a candidate")
    expect(not task_allowed(both, minus), "the blacklisted task is not, even when whitelisted")
    unfiltered = Child(child_id="bo", name="Bo", grade=3)
    expect(task_allowed(unfiltered, plus), "a child without filters restricts nothing")
    whitelisted = Child(child_id="cid", name="Cid", grade=3, allowed_task_ids=("math-3-4",))
    expect(not task_allowed(whitelisted, minus), "a whitelist strikes out everything else")


def test_only_a_catalog_task_carries_a_tag() -> None:
    """A hand-made and a generated task have no tag, so only a task id filters them."""
    expect(catalog_topics_of("not-a-catalog-task") == (), "a task outside the catalog has no tag")
    hand_made = _plus_task("hand-made-1")
    child = Child(child_id="ada", name="Ada", grade=3, blocked_topics=("plus",))
    expect(task_allowed(child, hand_made), "a hand-made task is not struck by a tag")
    whitelisted = Child(child_id="bo", name="Bo", grade=3, allowed_topics=("plus",))
    expect(not task_allowed(whitelisted, hand_made), "nor is it allowed by one")

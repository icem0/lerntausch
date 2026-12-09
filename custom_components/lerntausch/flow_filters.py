"""
The **task filters** of a child as form fields (**AP58**, **Q17** of §13).

A child may restrict the tasks they are offered -- a **whitelist** and a
**blacklist**, each of task ids and catalog topics. In the config flow all four
are **multiple dropdowns** (**Q12** of §13: nothing is typed): the task
dropdowns offer the entry's task subentries labelled with their **question**, and
the topic dropdowns the catalog's tags with their **German label**. Whitelisting
by task id therefore asks the parent to point at a task they can read, and
whitelisting by tag asks for a category.

The four fields are a block of their own, drawn **after** the person's data:
they say what a child may work on, not who the child is (**Q13** of §6). Their
order is the order the selector applies them -- whitelist first, blacklist
removes afterwards -- so the form and :mod:`custom_components.lerntausch.logic.task_filters`
read alike.

A stored value that is no longer offered -- a task a parent deleted, a tag the
catalog renamed -- stays selectable, so re-saving a form cannot silently drop a
filter the user did not touch.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import probatio
from homeassistant.helpers import selector

from .logic import (
    ALLOWED_TASK_IDS_KEY,
    ALLOWED_TOPICS_KEY,
    BLOCKED_TASK_IDS_KEY,
    BLOCKED_TOPICS_KEY,
    catalog_topic_options,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["child_filter_fields", "child_filter_options"]


def _options(
    values: Sequence[tuple[str, str]],
    current: Sequence[str] = (),
) -> list[selector.SelectOptionDict]:
    """Return the dropdown options of a multiple selection, keeping stored values."""
    options = [{"value": value, "label": label} for value, label in values]
    known = {str(option["value"]) for option in options}
    options.extend({"value": value, "label": value} for value in current if value not in known)
    return options


def _multiple_dropdown(
    values: Sequence[tuple[str, str]],
    current: Sequence[str] = (),
) -> selector.SelectSelector:
    """Return one **multiple** dropdown -- a whitelist or a blacklist."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=_options(values, current),
            custom_value=True,
            multiple=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def child_filter_fields(
    tasks: Sequence[tuple[str, str]] = (),
    topics: Sequence[tuple[str, str]] | None = None,
    allowed_ids: Sequence[str] = (),
    allowed_topics: Sequence[str] = (),
    blocked_ids: Sequence[str] = (),
    blocked_topics: Sequence[str] = (),
) -> dict[probatio.Marker, selector.SelectSelector]:
    """
    Return the four filter fields of the child form, whitelist first.

    ``tasks`` are the ``(task id, question)`` pairs the entry configures, ``topics``
    the catalog's ``(tag, label)`` pairs -- ``None`` takes them from
    :func:`custom_components.lerntausch.logic.catalog_topic_options`, so the form
    and the catalog never drift apart. The four ``current_*`` arguments are the
    lists stored today, which keep their value selectable.
    """
    tags = child_filter_options() if topics is None else topics
    return {
        probatio.Optional(ALLOWED_TASK_IDS_KEY, default=list): _multiple_dropdown(
            tasks, allowed_ids
        ),
        probatio.Optional(ALLOWED_TOPICS_KEY, default=list): _multiple_dropdown(
            tags, allowed_topics
        ),
        probatio.Optional(BLOCKED_TASK_IDS_KEY, default=list): _multiple_dropdown(
            tasks, blocked_ids
        ),
        probatio.Optional(BLOCKED_TOPICS_KEY, default=list): _multiple_dropdown(
            tags, blocked_topics
        ),
    }


def child_filter_options() -> tuple[tuple[str, str], ...]:
    """Return the catalog's ``(tag, label)`` pairs -- what the topic dropdowns offer."""
    return catalog_topic_options()

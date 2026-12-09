"""
The German labels of the catalog's **topics** (**AP57** dropdowns, **AP58** filters).

:mod:`custom_components.lerntausch.logic.catalog` owns the tags themselves --
the technical keys an import filter, a task record and the whitelist/blacklist
of a child name. What the **user** reads belongs here: the label of every tag,
so a dropdown -- the one of the catalog import and the two of a child's filters
-- shows "Addition" and not ``plus`` (**Q12** of ``docs/WORKINGPLAN.md`` §13:
the parent chooses in a dropdown, nobody types a technical name).

The mapping is checked at import against :data:`catalog.CATALOG_TOPICS`, so a
tag that was added or renamed without a label is a broken dropdown the moment
the package is imported -- never a blank field in the UI.
"""

from __future__ import annotations

from .catalog import CATALOG_TOPICS

__all__ = ["CATALOG_TOPIC_LABELS", "catalog_topic_label", "catalog_topic_options"]

#: The German label of every catalog tag -- the label the parent reads.
CATALOG_TOPIC_LABELS: dict[str, str] = {
    "einmaleins": "Einmaleins",
    "plus": "Addition",
    "minus": "Subtraktion",
    "division": "Division",
    "negative": "Negative Numbers",
    "obst": "Obst",
    "monat": "Monate",
    "tier": "Tiere",
    "meer": "Meer",
    "fluss": "Fluss",
    "kontinent": "Kontinent",
    "planet": "Planet",
    "verb": "Verb",
    "plural": "Plural",
    "century": "Jahrhundert",
    "club": "Sportclub",
}

#: A tag without a label is a dropdown the parent cannot read, and a label of a
#: tag the catalog does not use is a filter that can never match -- both are
#: refused the moment the package is imported.
_unlabelled = sorted(set(CATALOG_TOPICS) - set(CATALOG_TOPIC_LABELS))
_unknown = sorted(set(CATALOG_TOPIC_LABELS) - set(CATALOG_TOPICS))
if _unlabelled or _unknown:
    msg = f"catalog_topics: labels and tags disagree: {_unlabelled} {_unknown}"
    raise ValueError(msg)


def catalog_topic_label(topic: str) -> str:
    """Return the German label of a catalog tag, the tag itself when it is unknown."""
    return CATALOG_TOPIC_LABELS.get(topic, topic)


def catalog_topic_options() -> tuple[tuple[str, str], ...]:
    """Return the ``(tag, label)`` pairs of the catalog, in the catalog's own order."""
    return tuple((topic, CATALOG_TOPIC_LABELS[topic]) for topic in CATALOG_TOPICS)

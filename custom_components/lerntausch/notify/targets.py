"""
The notify targets table of one entry (v1.1.0).

This is the **single** source of truth for "where does a note go?". The
table holds, per child and per parent, the name of the notify service
Home Assistant should be called for that recipient. No entry sets up a
notify service without going through this module, and no other module
holds a notify target.

**The hard rules** (encoded as plain assertions the test suite pins):

* a notify target may belong to **one** recipient only. Two children with
  the same target would let one device read the sibling's notes; the
  second one is dropped and reported as a repair note. Two roles with
  the same target (a child, a parent) are also refused, so a child cannot
  read a parent's note on its own device.
* the name is **normalised**: the ``notify.`` prefix is optional, so
  ``notify.mobile_app_ada`` and ``mobile_app_ada`` name the same service.
* the name is **checked against the blocklist**: ``persistent_notification``
  is the store every Home Assistant account reads, so the table refuses
  it -- **lieber gar keine Nachricht als eine an alle**.

The module is Home-Assistant-free: the table is a plain mapping, the
normalisation is a plain function, and no core object is touched here.
"""

from __future__ import annotations

from ..const import NOTIFY_DOMAIN, NOTIFY_TAG_PREFIX

__all__ = [
    "BLOCKED_NOTIFY_SERVICES",
    "NotifyTarget",
    "NotifyTargets",
    "child_collision",
    "child_target_of",
    "child_targets_of",
    "empty_notify_targets",
    "notify_targets_of_entry",
    "normalise_notify_target",
    "notify_tag_for",
    "parent_collision",
    "parent_target_of",
    "parent_targets_of",
    "refused_targets",
    "targets_for_role",
]

#: The notify services whose store **every** Home Assistant account may
#: read. The blocklist is hard-coded -- a target that ends up here is the
#: *only* thing the delivery layer checks against; the form, the
#: configurator and the import all refuse the names in it.
BLOCKED_NOTIFY_SERVICES: frozenset[str] = frozenset({"persistent_notification"})

#: The sentinel value the dropdown carries for *no target*. It is not a
#: service name; it is the marker for "the recipient has no target at all".
NO_TARGET = ""


def normalise_notify_target(value: object) -> str | None:
    """
    Return the normalised service name, or ``None`` for *no target*.

    The ``notify.`` prefix is optional. A value that is not a service name
    at all (blank, a dot in it, a space in it, the ``NO_TARGET`` sentinel,
    a member of the blocklist) is refused here -- so a caller can never
    end up holding a name the delivery layer would later refuse.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or text == NO_TARGET:
        return None
    if text.startswith(f"{NOTIFY_DOMAIN}."):
        text = text[len(NOTIFY_DOMAIN) + 1 :].strip()
    if not text or "." in text or " " in text:
        return None
    if text in BLOCKED_NOTIFY_SERVICES:
        return None
    return text


def notify_tag_for(entry_id: str, kind: str, child_id: str | None = None) -> str:
    """Return the tag of one note: prefix, entry, kind, optional child."""
    parts = [NOTIFY_TAG_PREFIX, entry_id, kind]
    if child_id is not None:
        parts.append(child_id)
    return "_".join(parts)

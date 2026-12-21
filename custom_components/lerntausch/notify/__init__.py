"""
The notification layer of LernTausch, in one package (v1.1.0).

A note reaches only the targets that the entry's own subentries name. There is
no shared service, no broadcast and no fallback: an entry without a notify
target sends nothing at all. *Lieber gar keine Nachricht als eine an alle.*

* :mod:`custom_components.lerntausch.notify.delivery` -- the **only** module
  that calls a notify service. Every call goes through ``call_notify_service``,
  which refuses a shared service (``persistent_notification``) as its last word.
  The matrix of the entry and the two quiet windows decide per note whether it
  goes out.
* :mod:`custom_components.lerntausch.notify.targets` -- the notify target of a
  child, read from its config subentry, and the repair notes about targets that
  cannot be used.
* :mod:`custom_components.lerntausch.notify.notes` and
  :mod:`custom_components.lerntausch.notify.exercises` -- the notes of the
  workflow and of the exercise runs.
* :mod:`custom_components.lerntausch.notify.flow` -- the dropdown that offers
  the notify services of this Home Assistant, without the shared ones.
* :mod:`custom_components.lerntausch.notify.cleanup` -- removes the sidebar
  notes that versions up to v0.30 left behind, once at every entry setup.
"""

__all__: list[str] = []

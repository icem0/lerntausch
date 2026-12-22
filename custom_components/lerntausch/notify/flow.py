"""
The dropdown that picks the **notify target** of a child (AP35/F8).

The target is a Home Assistant **service** of the domain ``notify``: the user
picks one from the services this installation knows, never types a name. The
shared ``persistent_notification``, the generic broadcast ``notify`` and the
entity service ``send_message`` are excluded -- a note that every account or
device receives is not a note for one child.

**The empty choice.** The dropdown always carries the entry *„kein Notify-Ziel"*
(the sentinel :data:`NO_TARGET`): a child without a target gets no note, which
is the safe default. Without that entry the form could not be **submitted**
whenever this Home Assistant has no notify service at all: core validates the
selected value against the list of the options, and an empty list refuses even
the empty value -- the child form was simply dead on a fresh installation.
The sentinel carries the value ``none`` (not the empty string), so the
translation of the entry is a normal key and the empty string stays the
*stored* value of a child without a target.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers import selector

from ..const import NOTIFY_DOMAIN
from .targets import SHARED_NOTIFY_SERVICES, usable_notify_service

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "NO_TARGET",
    "NO_TARGET_LABEL",
    "UNUSABLE_NOTIFY_SERVICES",
    "notify_service_options",
    "notify_service_selector",
]

#: The services of the notify domain a child note cannot reach (module
#: docstring). They are not offered, so the user cannot pick a target that
#: silently drops every note.
UNUSABLE_NOTIFY_SERVICES: frozenset[str] = SHARED_NOTIFY_SERVICES | {
    "send_message",
}

#: The value of the entry *„kein Notify-Ziel"* in the dropdown. It is not a
#: service name -- the flow maps it back to the empty string.
NO_TARGET = "none"

#: The translation key of the dropdown: the frontend reads the label of the
#: empty entry from ``selector.notify_service.options.none``.
TRANSLATION_KEY = "notify_service"

#: The label of the empty choice. Core's schema requires a label on every
#: option; the frontend shows the translation of the dropdown when it knows
#: one (``selector.notify_service.options.none``).
NO_TARGET_LABEL = "Kein Notify-Ziel"


def _service_label(name: str, service: Any) -> str:
    """Return the label of one notify service: its name, then the call name."""
    title = getattr(service, "name", None)
    if isinstance(title, str) and title.strip() and title.strip() != name:
        return f"{title.strip()} (notify.{name})"
    return f"notify.{name}"


def _options(
    services: Sequence[tuple[str, str]],
    current: str | None = None,
) -> list[selector.SelectOptionDict]:
    """
    Return the dropdown options, keeping a stored target selectable.

    The empty entry comes **first**: it is the default of the dropdown, so
    adding a child needs no notification target chosen. The services follow,
    and a stored target stays selectable.
    """
    # The empty choice: core's schema **requires** a label on every option
    # (``helpers/selector.py``: ``select_option``), so the label is written
    # here -- the frontend replaces it with the translation of the
    # ``translation_key`` of the dropdown when it knows one.
    options: list[selector.SelectOptionDict] = [
        {"value": NO_TARGET, "label": NO_TARGET_LABEL}
    ]
    options.extend({"value": value, "label": label} for value, label in services)
    known = {option["value"] for option in options}
    if current and current not in known:
        options.append({"value": current, "label": f"notify.{current}"})
    return options


async def notify_service_options(hass: Any) -> list[tuple[str, str]]:
    """
    Return the ``(service name, label)`` pairs a child target may name.

    Core's registration discovery (``hass.services.async_services_for_domain``)
    is read on every form open, so a notify integration that was set up later
    shows up without a restart. The shared ``persistent_notification`` and the
    entity service ``send_message`` are excluded (module docstring).
    """
    services = hass.services.async_services_for_domain(NOTIFY_DOMAIN)
    return [
        (name, _service_label(name, service))
        for name, service in sorted(services.items())
        if name not in UNUSABLE_NOTIFY_SERVICES
    ]


def notify_service_selector(
    services: Sequence[tuple[str, str]] = (),
    current: str | None = None,
) -> selector.SelectSelector:
    """
    Return the dropdown that picks the notify target of one child.

    ``custom_value`` is **not** set: the services are known to Home Assistant,
    so the user picks one instead of typing a name. The selection is
    optional at the schema level -- a child without a target gets no note,
    which is the safe default (AP35/F8).
    """
    stored = usable_notify_service(current)
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=_options(services, stored),
            mode=selector.SelectSelectorMode.DROPDOWN,
            translation_key=TRANSLATION_KEY,
        )
    )

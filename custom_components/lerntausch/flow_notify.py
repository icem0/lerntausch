"""
The notify-target dropdown of the child form (AP54).

**Q12** of ``docs/WORKINGPLAN.md`` §6 forbids typed references: a target that
names an existing object is picked from a list. The notify target of a child
was the last field that broke that rule -- it asked for a service name such as
``notify.mobile_app_ada`` as free text, which is exactly the guessing game the
rest of the forms no longer play.

The dropdown offers the notify services **this Home Assistant** has registered
(``hass.services.async_services_for_domain("notify")``, core's public discovery
API). Two kinds of services are left out because a child note cannot be
delivered there:

* ``persistent_notification`` -- every account reads its store, so the note
  would be the sibling leak AP35/F7/F8 is about;
* ``send_message`` -- core registers it as an **entity** service; it demands an
  ``entity_id`` this integration does not have, so a note sent there is
  dropped by ``notify_helper``.

The value is the bare service name (``mobile_app_ada``), matching
:func:`custom_components.lerntausch.notify_targets.notify_service_name`. A
stored target stays selectable even when its service vanished, so re-saving
the form does not silently drop it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers import selector

from .const import NOTIFY_DOMAIN
from .notify_targets import SHARED_NOTIFY_SERVICES, notify_service_name

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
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
    """Return the dropdown options, keeping a stored target selectable."""
    options: list[selector.SelectOptionDict] = [
        {"value": value, "label": label} for value, label in services
    ]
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
    so the user picks one instead of typing a name (**Q12**). The selection is
    optional at the schema level -- a child without a target gets no note,
    which is the safe default (AP35/F8).
    """
    stored = notify_service_name(current)
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=_options(services, stored),
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )

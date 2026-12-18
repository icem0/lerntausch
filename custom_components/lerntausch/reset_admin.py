"""
The reset page of the config panel: take values of a child away so it starts fresh.

``scope`` is ``subject`` (the grade of one subject: its runs) or ``child``
(everything the child collected, see :mod:`.logic.resets`). The configuration
stays. Parent-only; the command is in :mod:`.ws_reset`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ServiceValidationError

from .logic.resets import reset_child, reset_subject

if TYPE_CHECKING:
    from homeassistant import ConfigEntry

    from .coordinator import LernTauschCoordinator

__all__ = ["RESET_SCOPES", "reset_values"]

RESET_SCOPES = ("subject", "child")


async def reset_values(
    entry: ConfigEntry,
    coordinator: LernTauschCoordinator,
    scope: str,
    child_id: str,
    subject: str = "",
) -> dict[str, object]:
    """Reset one subject's grade or all values of one child; say how many runs went."""
    if not any(child.child_id == child_id for child in coordinator.state.children):
        msg = f"reset: no child {child_id!r}"
        raise ServiceValidationError(msg)
    if scope == "subject":
        if not subject:
            msg = "reset: a subject is needed"
            raise ServiceValidationError(msg)
        coordinator.state, removed = reset_subject(coordinator.state, child_id, subject)
    elif scope == "child":
        coordinator.state, removed = reset_child(coordinator.state, child_id)
    else:
        msg = f"reset: unknown scope {scope!r}"
        raise ServiceValidationError(msg)
    await coordinator.async_save(now=True)
    await coordinator.async_update(entry)
    return {"scope": scope, "child_id": child_id, "subject": subject, "removed": removed}

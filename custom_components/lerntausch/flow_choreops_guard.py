"""
The **guard** of the two ChoreOps subentry flows (v0.8.1).

ChoreOps is an **optional** neighbour of LernTausch: everything the flows of
the ``choreops_link`` and the ``choreops_reward`` subentry read comes from
another integration that may be missing, still starting or shaped differently
than expected. Two things follow, and this module holds both:

* :func:`choreops_precheck` answers *before* a form is drawn whether the form
  can be filled at all -- ChoreOps installed, children and privileges present,
  names readable -- and names the abort reason the user reads instead of an
  empty dropdown that can never be submitted.
* :func:`choreops_guarded` wraps a flow step: an unexpected error inside it
  becomes the abort ``choreops_unavailable`` with one log line, never core's
  "500 Internal Server Error" that blocks the whole dialog. Core's own
  ``AbortFlow`` passes through untouched -- it is how core ends a flow.
"""

from __future__ import annotations

import functools
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.data_entry_flow import AbortFlow

from .choreops_entities import ChoreOpsCatalog, choreops_loaded
from .flow_choreops_schema import child_options, privilege_options
from .logic import choreops_enabled_from_options

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence

    from homeassistant import HomeAssistant
    from homeassistant.config_entries import ConfigEntry

__all__ = [
    "ABORT_DISABLED",
    "ABORT_NO_CHILDREN",
    "ABORT_NO_PRIVILEGES",
    "ABORT_NO_REWARDS",
    "ABORT_NOT_INSTALLED",
    "ABORT_NOT_READY",
    "ABORT_UNAVAILABLE",
    "choreops_guarded",
    "choreops_precheck",
]

_LOGGER = logging.getLogger(__name__)

ABORT_NOT_INSTALLED = "choreops_not_installed"
ABORT_DISABLED = "choreops_disabled"
ABORT_NOT_READY = "choreops_not_ready"
ABORT_NO_REWARDS = "choreops_no_rewards"
ABORT_NO_CHILDREN = "no_children"
ABORT_NO_PRIVILEGES = "no_privileges"
ABORT_UNAVAILABLE = "choreops_unavailable"


def choreops_precheck(
    hass: HomeAssistant,
    entry: ConfigEntry,
    entries: Sequence[Any],
    catalog: ChoreOpsCatalog,
    chosen: str,
    *,
    need_children: bool,
    need_users: bool,
) -> str | None:
    """
    Return why the form cannot be filled, or ``None`` when it can.

    The order is the order in which the user can fix it: install ChoreOps,
    switch the link on (options), add a child, add a rule with a privilege,
    then let ChoreOps offer a reward. A catalog without names is "not ready"
    while the ChoreOps entry is not loaded, and "no rewards" once it is. With
    more than one ChoreOps entry an empty catalog is no reason: the user can
    pick another instance.
    """
    if not entries:
        return ABORT_NOT_INSTALLED
    if not choreops_enabled_from_options(entry.options):
        return ABORT_DISABLED
    if need_children and not child_options(entry):
        return ABORT_NO_CHILDREN
    if not privilege_options(entry):
        return ABORT_NO_PRIVILEGES
    # Only a catalog without **any** name is a reason: a partial one still
    # draws a form the user can read (and the refusals name what is missing).
    empty = not catalog.rewards and (not need_users or not catalog.users)
    if empty and len(entries) == 1:
        return ABORT_NO_REWARDS if choreops_loaded(hass, chosen) else ABORT_NOT_READY
    return None


def choreops_guarded[**P, R](
    step: Callable[P, Awaitable[R]],
) -> Callable[P, Awaitable[R]]:
    """
    Turn an unexpected error of a ChoreOps flow step into a readable abort.

    The step's first argument is the flow; its ``async_abort`` gives the
    result. ``AbortFlow`` is core's own way to end a flow and is re-raised.
    """

    @functools.wraps(step)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return await step(*args, **kwargs)
        except AbortFlow:
            raise
        except Exception:
            _LOGGER.warning(
                "ChoreOps flow step %s failed; the dialog was closed instead",
                step.__name__,
                exc_info=True,
            )
            flow = args[0]
            return flow.async_abort(reason=ABORT_UNAVAILABLE)

    return wrapper

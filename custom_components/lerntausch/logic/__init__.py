"""
Public API of the LernTausch logic layer (AP02 through AP06).

Re-exports the domain models and their JSON roundtrip, the validation, the
answer checkers, the math generators, the selector, the challenge lifecycle
(``Workflow``, its phases, and the AP59 approval transitions), the config-entry
options, the result history and its window, the opaque challenge ids, the
child/parent/task/rule config-subentry helpers, the task catalog with its
queries, the per-child task filters and the notification matrix of **Q15**
with its quiet windows -- so callers import from
``custom_components.lerntausch.logic`` alone.

The surface is split over four modules, each owning one part of it, so that no
module of the package grows past the repository's 400-line budget:
:mod:`~custom_components.lerntausch.logic.api_state` (the document),
:mod:`~custom_components.lerntausch.logic.api_content` (the tasks),
:mod:`~custom_components.lerntausch.logic.api_config` (the configuration) and
:mod:`~custom_components.lerntausch.logic.api_rewards` (the rewards and the
**ChoreOps** mapping).

Since **AP75** it also carries the **ChoreOps mapping** (``choreops_link``):
the child, the privilege and the ChoreOps names of the user, the reward and
the approver -- config, like a parent and a reward, and never part of the
stored ``State`` (**Q3**).

The **configuration document** of **AP22** (``config_document``,
``config_document_csv`` and ``config_document_import``) is imported from its
own modules: it is read by the integration layer alone.
"""

from __future__ import annotations

from . import api_config, api_content, api_rewards, api_state
from .api_config import *  # noqa: F403
from .api_content import *  # noqa: F403
from .api_rewards import *  # noqa: F403
from .api_state import *  # noqa: F403

__all__ = [
    *api_config.__all__,
    *api_content.__all__,
    *api_rewards.__all__,
    *api_state.__all__,
]

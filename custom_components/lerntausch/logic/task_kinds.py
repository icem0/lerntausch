"""
Kind discriminator for LernTausch tasks (AP02).

The discriminator enum lives in its own module so both ``models.py`` and the
object validators in ``models_validation.py`` can import it at runtime without
an import cycle.
"""

from __future__ import annotations

from enum import StrEnum


class TaskKind(StrEnum):
    """Discriminator for the supported learning task kinds."""

    MATH = "math"
    MC = "mc"
    VOCAB = "vocab"


_KIND_BY_VALUE: dict[str, TaskKind] = {member.value: member for member in TaskKind}


def task_kind_of(value: object) -> TaskKind:
    """Map a discriminator value to a ``TaskKind`` or raise ``ValueError``."""
    try:
        return _KIND_BY_VALUE[str(value)]
    except KeyError as exc:
        allowed = ", ".join(member.value for member in TaskKind)
        msg = f"kind: expected one of [{allowed}], got {value!r}"
        raise ValueError(msg) from exc

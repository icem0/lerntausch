"""
The notify options of one entry (v1.1.0).

The options live in their own slot of the entry, **separately** from the
budget knobs of :mod:`custom_components.lerntausch.logic.options`. The
rebuild started with a clean slate: the panic switch, the master switch
and the matrix that v1.0.x carried as ``entry.options`` keys are now
their own configuration. An old entry keeps loading: the **silent**
migration drops the v1.0.x keys from the read.

The shape:

* **``panic``** -- on silences the layer regardless of every other knob.
  Default off.
* **``enabled``** -- off silences the layer. The two switches together
  give the family a master off-button *and* a panic button. Default off
  for a fresh entry; existing entries migrate to on (an upgrade must
  not silently silence the notes a family relies on).
* **the matrix** -- one boolean per ``(event, role)`` pair; default on.
  A switch the entry does not name is on, the same default v1.0.x
  used; the matrix only decides *whether such a note goes out*, the
  delivery layer decides *whether it goes out at all*.
* **the two quiet windows** -- ``"HH:MM-HH:MM"`` text per role, empty
  means no window.

The module is Home-Assistant-free: the options are a plain mapping,
the validators are plain callables, the matrix is a plain dict.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..const import NOTIFICATION_EVENTS

__all__ = [
    "NotifyOptions",
    "normalise_notify_options",
    "panic_from_options",
    "enabled_from_options",
    "matrix_keys",
]


MATRIX_PREFIX = "notify"
QUIET_CHILD_KEY = "notify_quiet_hours_child"
QUIET_PARENT_KEY = "notify_quiet_hours_parent"
ENABLED_KEY = "notify_enabled"
PANIC_KEY = "notify_panic"


def matrix_keys() -> tuple[str, ...]:
    """Return the options keys of the matrix, event by event and role."""
    return tuple(
        f"{MATRIX_PREFIX}_{event}_{role}"
        for event in NOTIFICATION_EVENTS
        for role in ("child", "parent")
    )


def _validate_switch(value: object, key: str) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or value == "":
        return False
    msg = f"{key}: expected a switch (on or off), got {type(value).__name__}"
    raise ValueError(msg)


def _parse_time(text: str, label: str) -> int:
    if not isinstance(text, str):
        msg = f"{label}: expected a time, got {type(text).__name__}"
        raise ValueError(msg)
    parts = text.strip().split(":")
    if len(parts) != 2:
        msg = f"{label}: expected HH:MM, got {text!r}"
        raise ValueError(msg)
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError as err:
        msg = f"{label}: expected HH:MM, got {text!r}"
        raise ValueError(msg) from err
    if not (0 <= hour < 24 and 0 <= minute < 60):
        msg = f"{label}: time out of bounds, got {text!r}"
        raise ValueError(msg)
    return hour * 60 + minute


def _validate_window(value: object, key: str) -> str:
    if value is None or value == "":
        return ""
    text = str(value).strip()
    if "-" not in text:
        msg = f"{key}: expected HH:MM-HH:MM, got {text!r}"
        raise ValueError(msg)
    start, _, end = text.partition("-")
    _parse_time(start, key)
    _parse_time(end, key)
    return text


class NotifyOptions:
    """The notify knobs of one entry: panic, enabled, matrix, quiet windows."""

    __slots__ = (
        "_panic",
        "_enabled",
        "_matrix",
        "_quiet_child",
        "_quiet_parent",
    )

    def __init__(
        self,
        *,
        panic: bool,
        enabled: bool,
        matrix: Mapping[str, Mapping[str, bool]],
        quiet_child: str,
        quiet_parent: str,
    ) -> None:
        self._panic = bool(panic)
        self._enabled = bool(enabled)
        self._matrix = {
            event: dict.fromkeys(("child", "parent"), True) | matrix.get(event, {})
            for event in NOTIFICATION_EVENTS
        }
        self._quiet_child = str(quiet_child)
        self._quiet_parent = str(quiet_parent)

    @property
    def panic(self) -> bool:
        return self._panic

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def matrix(self) -> Mapping[str, Mapping[str, bool]]:
        return {event: dict(row) for event, row in self._matrix.items()}

    @property
    def quiet_child(self) -> str:
        return self._quiet_child

    @property
    def quiet_parent(self) -> str:
        return self._quiet_parent

    def matrix_allows(self, event: str, role: str) -> bool:
        """Return whether the matrix says the event reaches the role."""
        row = self._matrix.get(event)
        if row is None:
            return True
        return bool(row.get(role, True))


def normalise_notify_options(value: object) -> NotifyOptions:
    """
    Return the complete, validated notify options mapping for ``value``.

    ``None`` and an empty mapping both fill in defaults: panic off,
    enabled **off**, every matrix switch on, no quiet windows. An
    existing entry that was configured before v1.1.0 keeps loading with
    enabled **on** -- the migration detects it through the legacy
    keys (``notify_offer_child`` and the like) and flips the switch
    back to on.
    """
    if value is None:
        raw: Mapping[str, object] = {}
    elif isinstance(value, Mapping):
        raw = value
    else:
        msg = f"notify_options: expected a mapping, got {type(value).__name__}"
        raise ValueError(msg)
    is_existing = any(key.startswith(f"{MATRIX_PREFIX}_") and key not in (PANIC_KEY, ENABLED_KEY, QUIET_CHILD_KEY, QUIET_PARENT_KEY) for key in raw)
    matrix: dict[str, dict[str, bool]] = {
        event: dict.fromkeys(("child", "parent"), True)
        for event in NOTIFICATION_EVENTS
    }
    for key, switch in raw.items():
        if not isinstance(key, str) or not key.startswith(f"{MATRIX_PREFIX}_"):
            continue
        if key in (PANIC_KEY, ENABLED_KEY, QUIET_CHILD_KEY, QUIET_PARENT_KEY):
            continue
        parts = key[len(MATRIX_PREFIX) + 1 :].rsplit("_", 1)
        if len(parts) != 2:
            continue
        event, role = parts
        if event not in NOTIFICATION_EVENTS or role not in ("child", "parent"):
            continue
        matrix[event][role] = _validate_switch(switch, key)
    quiet_child = _validate_window(raw.get(QUIET_CHILD_KEY), QUIET_CHILD_KEY)
    quiet_parent = _validate_window(raw.get(QUIET_PARENT_KEY), QUIET_PARENT_KEY)
    panic = _validate_switch(raw.get(PANIC_KEY, False), PANIC_KEY)
    if ENABLED_KEY in raw:
        enabled = _validate_switch(raw[ENABLED_KEY], ENABLED_KEY)
    else:
        enabled = bool(is_existing)
    return NotifyOptions(
        panic=panic,
        enabled=enabled,
        matrix=matrix,
        quiet_child=quiet_child,
        quiet_parent=quiet_parent,
    )


def panic_from_options(value: object) -> bool:
    """Return whether the panic switch is on for the entry."""
    try:
        return normalise_notify_options(value).panic
    except ValueError:
        return False


def enabled_from_options(value: object) -> bool:
    """Return whether the master switch is on for the entry."""
    try:
        return normalise_notify_options(value).enabled
    except ValueError:
        return False

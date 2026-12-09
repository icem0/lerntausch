"""
Shape of the notification matrix and the quiet windows (AP56, **Q15**).

**Q15** of ``docs/WORKINGPLAN.md`` §13 decides *who* gets told about *what*: for
every entry the user picks, per event, whether the note goes to the child and/or
to the parent. The events are the six of the decision -- ``offer`` (a task was
put), ``pending`` (a reminder), ``answered`` (an outcome was recorded),
``approval`` (a parent has to confirm), ``expired`` (a window closed) and
``lockout`` (a child is locked) -- and the recipients are the two roles,
``child`` and ``parent``. Twelve switches, nothing else: the matrix is a page of
switches, so this module accepts a **boolean** per event and role and refuses
everything else (**Q12** -- no free text and no typed id ever reaches a rule).

The matrix is a knob of the entry's options like every other one, stored as
**one key per switch** (``notify_offer_child`` ... ``notify_lockout_parent``)
because the Options page is a page of switches and the frontend draws one input
per key; :func:`matrix_from_switches` reads them back as **Q15**'s nested
matrix. It lives where every other knob lives (``logic/options.py``) and
survives a reload exactly like the approver list of AP36 survived. This module
owns its **shape** -- the key names, the defaults and the validators -- the same
way ``logic/parents.py`` owns the shape of a parent subentry.

The second half of **Q15** are the **Ruhezeiten**: a quiet window on the child
side and one on the parent side, written as the two times of a clock --
``"21:00-07:00"``. Crossing midnight is allowed, because the window of the
evening closes in the morning, so a window is compared in **minutes of a day**
and a window whose end is not after its start wraps around the end of the day.
A window that names no time at all (an empty text, a start equal to its end)
silences **nothing** -- §13.4's safe direction: an entry that cannot read what
the user wrote keeps delivering, because swallowing a note because its window
was unreadable would hide a setting the entry does not understand.

**Quiet hours and the matrix suppress delivery only.** Nothing here is a rule of
the state machine: an offer that was suppressed is still an offer the workflow
made, an expired window is still expired and a lockout still locks --
``logic/workflow*`` decides all of that without knowing a notification exists.
The one question this module answers is whether a note goes out right now.

The module is Home-Assistant-free (**rule 1** of ``docs/WORKINGPLAN.md`` §5):
the options mapping is a plain mapping, the timestamps are the ISO strings of
``logic/timestamps.py``, and no core object is touched.
"""

from __future__ import annotations

from datetime import datetime

from ..const import NOTIFICATION_EVENTS
from .timestamps import parse_timestamp

# The two recipients of **Q15**, the columns of the matrix. The names are the
# roles of the rights layer (``ws_payload_filter.resolve_viewer``), so one word
# means one person here.
CHILD_ROLE = "child"
PARENT_ROLE = "parent"
NOTIFY_ROLES: tuple[str, ...] = (CHILD_ROLE, PARENT_ROLE)

#: The key names of the notification knobs: the matrix is stored as **one key
#: per switch** -- ``notify_<event>_<role>``, built by :func:`switch_key` --
#: because the Options page is a page of switches and the frontend draws one
#: input per key; :func:`matrix_from_switches` reads them back as **Q15**'s
#: nested matrix. A switch is a **boolean** and a window is a time, so neither
#: key carries a reference to an object (**Q12**, AP54/AP55).
MATRIX_PREFIX = "notify"
QUIET_CHILD_KEY = "quiet_hours_child"
QUIET_PARENT_KEY = "quiet_hours_parent"

MINUTES_PER_DAY = 24 * 60

__all__ = [
    "CHILD_ROLE",
    "MATRIX_PREFIX",
    "NOTIFY_ROLES",
    "PARENT_ROLE",
    "QUIET_CHILD_KEY",
    "QUIET_PARENT_KEY",
    "matrix_from_switches",
    "matrix_keys",
    "switch_of",
    "child_facing_events",
    "deliver",
    "matrix_defaults",
    "normalise_matrix",
    "parent_facing_events",
    "quiet_window",
    "quiet_window_text",
    "switch_key",
    "validate_matrix",
    "validate_switch",
]

#: Which events the layer can render for which role -- the tables of
#: :data:`custom_components.lerntausch.const`, read as sets so a caller may ask
#: one question without naming a kind twice.
CHILD_FACING_EVENTS: frozenset[str] = frozenset({"offer", "pending"})
PARENT_FACING_EVENTS: frozenset[str] = frozenset(
    {"approval", "answered", "expired", "lockout"}
)


def switch_key(event: str, role: str) -> str:
    """
    Return the form key of one switch of the matrix (``notify_offer_child``).

    The Options form is a flat page of switches -- the frontend draws one input
    per schema key -- so the nested matrix of the document is assembled from
    these keys by :func:`custom_components.lerntausch.flow_schemas.options_data_from_form`.
    """
    return f"{MATRIX_PREFIX}_{event}_{role}"


def matrix_keys() -> tuple[str, ...]:
    """Return the twelve options keys of the matrix, event by event and role."""
    return tuple(switch_key(event, role) for event in NOTIFICATION_EVENTS for role in NOTIFY_ROLES)


def switch_of(key: str) -> tuple[str, str] | None:
    """Return the ``(event, role)`` one matrix key names, ``None`` for a foreign key."""
    if not key.startswith(f"{MATRIX_PREFIX}_"):
        return None
    event, separator, role = key[len(MATRIX_PREFIX) + 1 :].rpartition("_")
    if not separator or event not in NOTIFICATION_EVENTS or role not in NOTIFY_ROLES:
        return None
    return event, role


def matrix_defaults() -> dict[str, dict[str, bool]]:
    """
    Return the default matrix: every event to both roles (a fresh mapping).

    All-on is what the entry did **before** the matrix existed -- AP17/AP35
    always deliver the child-facing note and the generic approver pointer -- so
    a fresh entry keeps behaving. The safety of the layer does not come from a
    default here but from the **targets** (**§13.4**'s "without a target no
    note"): a child without a notify target gets nothing (AP35/F8), and an entry
    without a parent target keeps the one generic sidebar note.
    """
    return {event: dict.fromkeys(NOTIFY_ROLES, True) for event in NOTIFICATION_EVENTS}


def matrix_from_switches(value: dict[str, object]) -> dict[str, dict[str, bool]]:
    """
    Return **Q15**'s nested matrix, read from the entry's flat switch keys.

    The Options page stores one key per switch (``notify_offer_child``), because
    that is what the frontend draws -- one input per schema key, the same reason
    the flat keys of the budget knobs exist. The delivery layer asks the nested
    question ("is this event on for this role?"), so the switches are folded
    back into events here. A switch the entry does not have is **on**: the
    default of **Q15**, and the direction that keeps a fresh entry behaving.
    """
    matrix = matrix_defaults()
    for key, switch in value.items():
        event_and_role = switch_of(str(key))
        if event_and_role is None:
            continue
        event, role = event_and_role
        matrix[event][role] = validate_switch(switch, f"{role} of {event}")
    return matrix


def validate_matrix(value: object, label: str = "notify_matrix") -> dict[str, dict[str, bool]]:
    """
    Return one complete, validated matrix -- or refuse what is not one.

    The shape is nested on purpose: an event maps its roles, a role maps a
    **boolean**. A switch is a switch: :class:`homeassistant.helpers.selector.BooleanSelector`
    hands core a real ``bool``, so a number, a string or ``None`` is refused
    here instead of becoming a truthy surprise. Unknown events and unknown roles
    are refused too, so a typo cannot invent a recipient the delivery layer
    never reads -- and cannot add an event **Q15** never named.

    The label stays the **plain key** (no index) so the rejection maps onto one
    stable form-error key (:data:`custom_components.lerntausch.flow_errors._KEYS`).
    """
    mapping = _as_mapping(value, label)
    unknown = sorted(key for key in mapping if key not in NOTIFICATION_EVENTS)
    if unknown:
        msg = f"{label}: unknown events {unknown}, expected {NOTIFICATION_EVENTS}"
        raise ValueError(msg)
    defaults = matrix_defaults()
    matrix: dict[str, dict[str, bool]] = {}
    for event in NOTIFICATION_EVENTS:
        row = _as_mapping(mapping.get(event, defaults[event]), label)
        unknown_roles = sorted(key for key in row if key not in NOTIFY_ROLES)
        if unknown_roles:
            msg = f"{label}: unknown roles {unknown_roles} of {event}, expected {NOTIFY_ROLES}"
            raise ValueError(msg)
        matrix[event] = {}
        for role in NOTIFY_ROLES:
            if role not in row:
                matrix[event][role] = defaults[event][role]
                continue
            matrix[event][role] = validate_switch(row[role], f"{label} of {event} for {role}")
    return matrix


def normalise_matrix(value: object) -> dict[str, dict[str, bool]]:
    """Return the complete matrix for a submitted or stored options value."""
    if value is None:
        return matrix_defaults()
    return validate_matrix(value)


def child_facing_events(matrix: dict[str, dict[str, bool]]) -> frozenset[str]:
    """Return the events that go out to a **child** right now."""
    return frozenset(
        event
        for event in CHILD_FACING_EVENTS
        if event in matrix and matrix[event][CHILD_ROLE]
    )


def parent_facing_events(matrix: dict[str, dict[str, bool]]) -> frozenset[str]:
    """Return the events that go out to a **parent** right now."""
    return frozenset(
        event
        for event in PARENT_FACING_EVENTS
        if event in matrix and matrix[event][PARENT_ROLE]
    )


def _as_mapping(value: object, label: str) -> dict[str, object]:
    """Return ``value`` as a plain mapping or refuse what is not one."""
    if isinstance(value, dict):
        return dict(value)
    msg = f"{label}: expected a mapping of switches, got {type(value).__name__}"
    raise ValueError(msg)


def validate_switch(value: object, label: str) -> bool:
    """Return one submitted switch as a ``bool``, refusing anything else."""
    if isinstance(value, bool):
        return value
    msg = f"{label}: expected a switch (on or off), got {type(value).__name__}"
    raise ValueError(msg)


def quiet_window(value: object, label: str = QUIET_CHILD_KEY) -> tuple[int, int] | None:
    """
    Return one Ruhefenster as ``(start, end)`` minutes of a day, or ``None``.

    The window is the text of two times of a clock -- ``"21:00-07:00"``. The
    separator may be a plain hyphen, the double hyphen or the en/em dash the
    browser types, and the spaces around it are optional, so a person copying
    "21:00 – 07:00" from the plan gets the window they meant. An empty text
    means **no window**, which is §13.4's safe direction: nothing is silenced,
    and the targets still decide whether a note is delivered at all.

    Crossing midnight is what the minutes-of-a-day arithmetic is for: a window
    whose end is not after its start wraps around the end of the day. A start
    equal to its end names no time at all ("quiet from 07:00 until 07:00"), so
    it silences nothing rather than everything.

    A malformed window is refused naming the **label** of the field, which is
    what turns the rejection into a stable form error (``flow_errors.py``).
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool) or not isinstance(value, (str, list, tuple)):
        msg = f"{label}: expected the window of two times, got {type(value).__name__}"
        raise ValueError(msg)
    if isinstance(value, str):
        parts = _split_window(value, label)
    else:
        parts = [str(item) for item in value]
        if len(parts) != 2:
            msg = f"{label}: expected two times, got {len(parts)}"
            raise ValueError(msg)
    start, end = (_minutes_of_time(part, label) for part in parts)
    return (start % MINUTES_PER_DAY, end % MINUTES_PER_DAY)


def _split_window(text: str, label: str) -> list[str]:
    """Split one written window at its dash, or refuse what is not two times."""
    normalised = (
        text.replace("\u2013", "-").replace("\u2014", "-").replace("--", "-")
        .replace(" bis ", "-")
        .replace(" to ", "-")
    )
    parts = [part.strip() for part in normalised.split("-")]
    if len(parts) != 2 or not all(parts):
        msg = f"{label}: expected two times like 21:00-07:00, got {text!r}"
        raise ValueError(msg)
    return parts


def _minutes_of_time(text: str, label: str) -> int:
    """Return one ``HH:MM`` time as minutes of a day, or refuse it."""
    hours, separator, minutes = text.partition(":")
    if not separator:
        msg = f"{label}: expected a time like 21:00, got {text!r}"
        raise ValueError(msg)
    try:
        hour = int(hours.strip())
        minute = int(minutes.strip())
    except ValueError:
        msg = f"{label}: expected a time like 21:00, got {text!r}"
        raise ValueError(msg) from None
    # ``24:00`` names the end of a day, so the hour is not below 24; it is
    # folded onto the day's first minute, which is what a window ending there
    # means: quiet until midnight.
    if not 0 <= hour <= 24 or not 0 <= minute <= 59 or (hour == 24 and minute):
        msg = f"{label}: a time has to be between 00:00 and 24:00, got {text!r}"
        raise ValueError(msg)
    return hour * 60 + minute


def quiet_window_text(window: tuple[int, int] | None) -> str:
    """Return a parsed window as the text the Options form suggests."""
    if window is None:
        return ""
    return f"{_time_text(window[0])}-{_time_text(window[1])}"


def _time_text(minutes: int) -> str:
    """Return minutes of a day as the ``HH:MM`` text the user writes."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _window_minutes(value: object, label: str) -> tuple[int, int] | None:
    """
    Return a stored window in minutes, ``None`` when it silences nothing.

    This is the **tolerant** reading the delivery path uses: the form refuses a
    malformed window, so only an edited or foreign document leaves one, and such
    a window decides nothing -- the notes keep going out. A caller that wants to
    *store* a window calls :func:`quiet_window` and hears the refusal instead.

    A window the caller already parsed -- the ``(start, end)`` minutes of
    :func:`custom_components.lerntausch.logic.options.quiet_hours_from_options`
    -- is taken as it is, so the delivery question never re-reads a time that is
    already a number.
    """
    if isinstance(value, tuple) and len(value) == 2:
        minutes = [one for one in value if isinstance(one, int) and not isinstance(one, bool)]
        if len(minutes) == 2:
            start, end = minutes
            if 0 <= start < MINUTES_PER_DAY and 0 <= end < MINUTES_PER_DAY:
                return start, end
    try:
        return quiet_window(value, label)
    except ValueError:
        return None


def _minutes_of_day(now: object) -> int | None:
    """Return the minutes of a day one timestamp falls on, ``None`` when unreadable."""
    if isinstance(now, datetime):
        moment = now
    elif isinstance(now, str):
        try:
            moment = parse_timestamp("now", now)
        except ValueError:
            return None
    else:
        return None
    return (moment.hour * 60 + moment.minute) % MINUTES_PER_DAY


def _in_quiet(minutes: int, window: tuple[int, int]) -> bool:
    """Say whether one minute of a day lies inside a window that may wrap."""
    start, end = window
    if start == end:
        return False
    if start < end:
        return start <= minutes < end
    return minutes >= start or minutes < end


def deliver(event: str, role: str, now: object, quiet: object = None) -> bool:
    """
    Return whether a note about ``event`` goes out to ``role`` at ``now``.

    This is the layer's only decision, and it is only about **suppression by a
    quiet window**: the caller reads the matrix itself
    (:func:`normalise_matrix` answers which switches are on, and
    :func:`child_facing_events`/:func:`parent_facing_events` say which events
    there is a note to gate at all), and whether there is a note is what
    ``notify_notes.py`` builds from the state. The matrix and the window are the
    entry's knobs, so both halves of the delivery ask the same question.

    An unknown event or role is refused instead of quietly delivering something
    the Options dialog never offered. An empty, unreadable or not-matching
    ``quiet`` delivers -- §13.4's safe direction again, a note is never lost
    because its window could not be read.
    """
    if event not in NOTIFICATION_EVENTS:
        msg = f"event: expected one of {NOTIFICATION_EVENTS}, got {event!r}"
        raise ValueError(msg)
    if role not in NOTIFY_ROLES:
        msg = f"role: expected one of {NOTIFY_ROLES}, got {role!r}"
        raise ValueError(msg)
    window = _window_minutes(quiet, QUIET_CHILD_KEY if role == CHILD_ROLE else QUIET_PARENT_KEY)
    if window is None:
        return True
    minutes = _minutes_of_day(now)
    if minutes is None:
        return True
    return not _in_quiet(minutes, window)

"""
Scalar validators for LernTausch values.

Every validator raises ``ValueError`` with a precise message on invalid input
and returns the validated value, so callers can inline the check. The module
stays free of the model classes to avoid an import cycle: ``models.py`` imports
these helpers and applies them to the dataclasses.
"""

from __future__ import annotations

from datetime import date

MIN_GRADE = 1
MAX_GRADE = 12
MIN_EXPIRY_MINUTES = 1
MIN_MAX_ATTEMPTS = 1
MIN_LOCKOUT_MINUTES = 0
MIN_STATE_VERSION = 1
#: The longest lockout a child may ever get. The penalty doubles with
#: every strike, but it is **capped at a day**: a child who fails over and over
#: is locked out for hours, never for weeks.
MAX_LOCKOUT_MINUTES = 24 * 60
#: The oldest and the youngest year a child may be born in: a child in the
#: highest class (12) is at most 19, one in the lowest class at least 6.
MIN_BIRTH_YEAR = 1900
#: The newest year a birth may have: the current one. Whether the child is old
#: enough for school is not decided here -- the class is derived from the birth
#: year (``logic/school.py``) and that is where the message names the class the
#: child would be in, which says far more than a year bound.
MAX_BIRTH_YEAR = date.today().year


def _as_int(value: object, label: str) -> int:
    """Return ``value`` as an int, rejecting booleans and other types."""
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{label}: expected an integer, got {type(value).__name__}"
        raise ValueError(msg)
    return value


def validate_grade(grade: object, label: str = "grade") -> int:
    """Ensure a school grade lies within the valid range 1..12."""
    value = _as_int(grade, label)
    if value < MIN_GRADE or value > MAX_GRADE:
        msg = f"{label}: grade must be between {MIN_GRADE} and {MAX_GRADE}, got {value}"
        raise ValueError(msg)
    return value


def validate_birth_year(year: object, label: str = "birth_year") -> int:
    """Ensure a birth year lies within the range a school child can have."""
    value = _as_int(year, label)
    if value < MIN_BIRTH_YEAR or value > MAX_BIRTH_YEAR:
        msg = (
            f"{label}: birth year must be between {MIN_BIRTH_YEAR} and "
            f"{MAX_BIRTH_YEAR}, got {value}"
        )
        raise ValueError(msg)
    return value


def validate_school_year(
    year: object,
    label: str = "grade_school_year",
    today: date | None = None,
) -> int:
    """
    Ensure a school-year anchor names a school year that has already begun.

    A class in the child settings is anchored to the school year it was set for
    (``logic/school.py`` counts it up every 1 September from there). The anchor
    may therefore name no school year of the future: the school year starts on
    1 September, so between January and August the running school year is the
    one that began in the year before -- an anchor of the current calendar year
    would name a school year that has not started yet. Such an anchor is
    refused, because counting up from it would *lower* the class instead of
    raising it.

    ``today`` is the day the anchor is judged against; without it the current
    day is used.
    """
    value = _as_int(year, label)
    # The import is local: ``logic/school.py`` imports this module, so a module
    # level import would close a circle.
    from .school import school_year_start

    latest = school_year_start(today if today is not None else date.today())
    if value < MIN_BIRTH_YEAR or value > latest:
        msg = (
            f"{label}: school year must be between {MIN_BIRTH_YEAR} and "
            f"{latest} (the running school year), got {value}"
        )
        raise ValueError(msg)
    return value


def validate_school_type(school_type: object, label: str = "school_type") -> str:
    """Ensure a school type is one of the known ones (Mittelschule et al)."""
    from .school import SCHOOL_TYPES

    if not isinstance(school_type, str):
        msg = f"{label}: expected a string, got {type(school_type).__name__}"
        raise ValueError(msg)
    known = {school_type.key for school_type in SCHOOL_TYPES}
    if school_type not in known:
        msg = f"{label}: unknown school type {school_type!r}, expected one of {sorted(known)}"
        raise ValueError(msg)
    return school_type


def validate_expiry_minutes(minutes: object, label: str = "expiry_minutes") -> int:
    """Ensure a challenge expiry window is a positive number of minutes."""
    value = _as_int(minutes, label)
    if value < MIN_EXPIRY_MINUTES:
        msg = f"{label}: expiry minutes must be greater than 0, got {value}"
        raise ValueError(msg)
    return value


def validate_max_attempts(attempts: object, label: str = "max_attempts") -> int:
    """Ensure a challenge allows at least one attempt."""
    value = _as_int(attempts, label)
    if value < MIN_MAX_ATTEMPTS:
        msg = f"{label}: max attempts must be at least {MIN_MAX_ATTEMPTS}, got {value}"
        raise ValueError(msg)
    return value


def validate_lockout_minutes(minutes: object, label: str = "lockout_minutes") -> int:
    """Ensure a lockout penalty is not negative (0 disables the lockout)."""
    value = _as_int(minutes, label)
    if value < MIN_LOCKOUT_MINUTES:
        msg = f"{label}: lockout minutes must be at least {MIN_LOCKOUT_MINUTES}, got {value}"
        raise ValueError(msg)
    return value


def validate_lockout_count(count: object, label: str = "lockout_count") -> int:
    """Ensure a lockout counter counts strikes and is not negative."""
    value = _as_int(count, label)
    if value < 0:
        msg = f"{label}: lockout count must not be negative, got {value}"
        raise ValueError(msg)
    return value


def validate_streak(streak: object, label: str = "streak") -> int:
    """Ensure a streak counter is an integer (its sign is the class direction)."""
    return _as_int(streak, label)


def validate_counter(count: object, label: str) -> int:
    """Ensure a counter counts something and is not negative."""
    value = _as_int(count, label)
    if value < 0:
        msg = f"{label}: must not be negative, got {value}"
        raise ValueError(msg)
    return value


def validate_points(points: object, label: str = "points") -> int:
    """Ensure the point counter is a whole number that is not negative."""
    return validate_counter(points, label)


def clamp_streak(streak: int) -> int:
    """
    Keep the streak within one step of the child's school-year class.

    The class moves **one step at a time**: a streak of five is not a class of
    five steps up, it is a class one step up. The clamp lives here so that the
    selector (which reads the streak) and the progress (which writes it) cannot
    disagree about what a streak means.
    """
    return max(-1, min(1, streak))


def validate_attempt_count(count: object, label: str = "attempts_used") -> int:
    """Ensure an open challenge did not use a negative attempt count."""
    value = _as_int(count, label)
    if value < 0:
        msg = f"{label}: attempt count must not be negative, got {value}"
        raise ValueError(msg)
    return value


def validate_result_attempts(count: object, label: str = "attempts") -> int:
    """Ensure a finished challenge result records at least one attempt."""
    value = _as_int(count, label)
    if value < MIN_MAX_ATTEMPTS:
        msg = f"{label}: a result needs at least one attempt, got {value}"
        raise ValueError(msg)
    return value


def validate_version(version: object, label: str = "version") -> int:
    """Ensure a stored document uses a known schema version."""
    value = _as_int(version, label)
    if value < MIN_STATE_VERSION:
        msg = f"{label}: document version must be at least {MIN_STATE_VERSION}, got {value}"
        raise ValueError(msg)
    return value


def validate_text(value: object, label: str) -> str:
    """Require a non-empty string and return it unchanged."""
    if not isinstance(value, str):
        msg = f"{label}: expected a string, got {type(value).__name__}"
        raise ValueError(msg)
    if not value.strip():
        msg = f"{label}: must not be empty"
        raise ValueError(msg)
    return value


def validate_optional_text(value: object, label: str) -> str | None:
    """Allow ``None`` or a non-empty string and return the value."""
    if value is None:
        return None
    return validate_text(value, label)

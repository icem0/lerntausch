"""
Scalar helpers shared by the LernTausch flow modules.

The config/options/subentry forms are plain HTML inputs: every list arrives as
one comma-separated string and every optional number arrives as either an
integer or ``""``. These helpers turn such form values into the shapes the
Home-Assistant-free ``logic`` layer validates. They live apart from
``flow_schemas.py`` and ``flow_tasks.py`` so both can use them without a cycle.
"""

from __future__ import annotations


def text_list(value: object) -> list[str]:
    """Return a comma-separated form value (or a list) as trimmed strings."""
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        parts = value.replace("\n", ",").split(",")
        return [part.strip() for part in parts if part.strip()]
    return []


def optional_int(value: object, label: str) -> int | None:
    """
    Return an optional integer form value; ``""``/``None`` mean "not named".

    A number **selector** hands the value over as a float (core's
    ``NumberSelector`` coerces to ``float``, ``helpers/selector.py``:1540), so
    a whole float is accepted and returned as the int the logic layer wants.
    """
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        msg = f"{label}: expected an integer, got bool"
        raise ValueError(msg)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not value.is_integer():
            msg = f"{label}: expected an integer, got {value!r}"
            raise ValueError(msg)
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError as exc:
            msg = f"{label}: expected an integer, got {value!r}"
            raise ValueError(msg) from exc
    msg = f"{label}: expected an integer, got {type(value).__name__}"
    raise ValueError(msg)


def optional_text(value: object) -> str | None:
    """Return an optional trimmed text form value, ``None`` when empty."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def number(value: object, label: str) -> int | float:
    """Return a numeric form value as ``int`` when whole, else ``float``."""
    if isinstance(value, bool):
        msg = f"{label}: expected a number, got bool"
        raise ValueError(msg)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        # A number selector hands the value over as a float; a whole one is
        # stored as the int it was typed as.
        return int(value) if value.is_integer() else value
    text = str(value or "").strip().replace(",", ".")
    if not text:
        msg = f"{label}: a number is required"
        raise ValueError(msg)
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError as exc:
            msg = f"{label}: expected a number, got {text!r}"
            raise ValueError(msg) from exc


def correct(value: object) -> int | str | list[int] | list[str] | None:
    """Return the ``correct`` payload field from its form value."""
    parts = text_list(value)
    if not parts:
        return None
    if all(part.lstrip("-").isdigit() for part in parts):
        indices = [int(part) for part in parts]
        return indices[0] if len(indices) == 1 else indices
    return parts[0] if len(parts) == 1 else parts

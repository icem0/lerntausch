"""Integration constants."""

from __future__ import annotations

DOMAIN = "lerntausch"
ISSUE_KEY = "lerntausch"
STORAGE_KEY = "lerntausch.data"
STORAGE_VERSION = 1

DEFAULT_CHALLENGE_EXPIRY_MIN = 30
DEFAULT_MAX_ATTEMPTS = 2
DEFAULT_LOCKOUT_MIN = 15

MIN_GRADE = 1
MAX_GRADE = 12

HISTORY_MAX_DAYS = 365

COLORS: list[str] = [
    "#e63946",
    "#f77f00",
    "#fbb13c",
    "#06d6a0",
    "#118ab0",
    "#073958",
    "#073958",
    "#69d2e5",
]

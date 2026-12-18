"""
The optional fields a note hands on to its tasks.

They are the title, class, school type, tags, Fach, language, image, solution
hint and tip.

None of them takes part in the solution, so none of them is an answer field:
they travel with the question to the panel and, for the image, to the child's
card. They live in their own module because the format checks them the same
way for every note type, and because the panel, the generator and the image
store all read the same keys.

**The title** (``title``) is a short name for the task in the panel's lists. It
never reaches the child's card, so it may say what the task is about.

**The school type** (``school_type``) is one of the keys of
:data:`.school.SCHOOL_TYPES` (``grundschule``, ``mittelschule``, ``realschule``,
``gymnasium``): the school type the task is written for.

**The tags** are a list of words (``Bruchrechnen``, ``einheiten_umstellen``); a
document may also give them as one comma-separated text.

**The solution hint** (``solution_hint``) tells the child *how* to enter the
result -- ``12,4 g`` or ``34,34 km`` -- so the answer can be verified. It is
shown with the question, so it may never contain the solution itself.

**The tip** (``tip``) is a small nudge toward the solution. Unlike the hint it
does **not** travel with the question: the child's card only learns that a tip
exists and fetches it when the child presses "Give me a tip". It may name the
way, never the solution itself.

**The image** is a *reference*, never the picture itself, once it is stored:

* ``/lerntausch/media/<hash>.<ext>`` -- a picture the panel's upload or the
  import stored in ``<config>/www/lerntausch/``,
* ``/local/<path>.<ext>`` -- any other file in Home Assistant's ``www`` folder,
* ``https://...`` -- a picture on the web,
* ``data:image/<type>;base64,...`` -- **only in a document**: the import
  stores the picture under ``/lerntausch/media/`` and keeps the path.

A reference may not spell out the answer (``/local/paris.png`` for "Hauptstadt
von Frankreich?"), for the same reason a task id may not: it reaches the child.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from .school import SCHOOL_TYPES
from .validation import MAX_GRADE, MIN_GRADE

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

__all__ = [
    "EXTRA_KEYS",
    "GRADE_KEY",
    "HINT_KEY",
    "TIP_KEY",
    "IMAGE_KEY",
    "IMAGE_TYPES",
    "LANG_KEY",
    "MAX_HINT_CHARS",
    "MAX_TIP_CHARS",
    "MAX_TITLE_CHARS",
    "SCHOOL_TYPE_KEY",
    "TITLE_KEY",
    "validate_tag",
    "validate_title",
    "validate_school_type",
    "MAX_IMAGE_BYTES",
    "SUBJECT_KEY",
    "TAGS_KEY",
    "check_answer_not_in_image",
    "is_data_image",
    "keep_extras",
    "note_extras",
    "validate_hint",
    "validate_tip",
    "validate_image",
    "validate_lang",
    "validate_subject",
]

TITLE_KEY = "title"
GRADE_KEY = "grade"
SCHOOL_TYPE_KEY = "school_type"
TAGS_KEY = "tags"
SUBJECT_KEY = "subject"
LANG_KEY = "lang"
IMAGE_KEY = "image"
HINT_KEY = "solution_hint"
TIP_KEY = "tip"
EXTRA_KEYS: tuple[str, ...] = (
    TITLE_KEY, GRADE_KEY, SCHOOL_TYPE_KEY, TAGS_KEY, SUBJECT_KEY, LANG_KEY, IMAGE_KEY,
    HINT_KEY, TIP_KEY,
)

MAX_TAGS = 10
#: The longest solution hint (``12,4 g``, ``two words, no article``...).
MAX_HINT_CHARS = 80
#: The longest title.
MAX_TITLE_CHARS = 100
#: The longest tip: a sentence or two.
MAX_TIP_CHARS = 200
#: The largest picture the panel and the import accept (decoded bytes).
MAX_IMAGE_BYTES = 2 * 1024 * 1024
#: The picture types a browser shows everywhere, by the file extension they get.
IMAGE_TYPES: dict[str, str] = {"png": "png", "jpeg": "jpg", "webp": "webp", "gif": "gif"}

_TAG = re.compile(r"^[\w.-]{1,40}$")
_SUBJECT = re.compile(r"^[a-z][a-z0-9_-]{0,39}$")
_LANG = re.compile(r"^[a-z]{2,3}$")
_LOCAL = re.compile(
    r"^/(local|lerntausch/media)/[A-Za-z0-9_./-]{1,200}\.(png|jpe?g|webp|gif|svg)$", re.IGNORECASE
)
_WEB = re.compile(r"^https://[^\s\"'<>]{4,500}$")
_DATA = re.compile(r"^data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=\s]+$")


def validate_subject(value: object, label: str = SUBJECT_KEY) -> str:
    """Return a Fach key: lowercase letters, digits, ``_`` and ``-``."""
    if not isinstance(value, str) or not _SUBJECT.match(value):
        msg = f"{label}: expected a lowercase Fach key like 'math' or 'english', got {value!r}"
        raise ValueError(msg)
    return value


def validate_lang(value: object, label: str = LANG_KEY) -> str:
    """Return a language code of ISO 639 (``de``, ``en``, ``tr``...)."""
    if not isinstance(value, str) or not _LANG.match(value):
        msg = f"{label}: expected a language code like 'de' or 'en', got {value!r}"
        raise ValueError(msg)
    return value


def validate_hint(value: object, label: str = HINT_KEY) -> str:
    """Return a solution hint: one short line that says how to enter the result."""
    if not isinstance(value, str):
        msg = f"{label}: expected a short text like '12,4 g', got {value!r}"
        raise ValueError(msg)  # noqa: TRY004 -- the format reports ValueError only
    text = " ".join(value.split())
    if len(text) > MAX_HINT_CHARS:
        msg = f"{label}: expected at most {MAX_HINT_CHARS} characters, got {len(text)}"
        raise ValueError(msg)
    return text


def validate_title(value: object, label: str = TITLE_KEY) -> str:
    """Return a title: one short line that names the task in the panel."""
    if not isinstance(value, str):
        msg = f"{label}: expected a short text, got {value!r}"
        raise ValueError(msg)  # noqa: TRY004 -- the format reports ValueError only
    text = " ".join(value.split())
    if len(text) > MAX_TITLE_CHARS:
        msg = f"{label}: expected at most {MAX_TITLE_CHARS} characters, got {len(text)}"
        raise ValueError(msg)
    return text


def validate_school_type(value: object, label: str = SCHOOL_TYPE_KEY) -> str:
    """Return a school type key (``grundschule``, ``mittelschule``, ...)."""
    keys = [one.key for one in SCHOOL_TYPES]
    if not isinstance(value, str) or value not in keys:
        msg = f"{label}: expected one of {keys}, got {value!r}"
        raise ValueError(msg)
    return value


def validate_tag(value: object, label: str = TAGS_KEY) -> str:
    """Return one tag: letters, digits and ``_.-``, at most 40 characters, no spaces."""
    if not isinstance(value, str) or not _TAG.match(value):
        msg = f"{label}: {value!r} is no tag (letters, digits, '-._', no spaces)"
        raise ValueError(msg)
    return value


def validate_tip(value: object, label: str = TIP_KEY) -> str:
    """Return a tip: a short text that nudges toward the solution."""
    if not isinstance(value, str):
        msg = f"{label}: expected a short text, got {value!r}"
        raise ValueError(msg)  # noqa: TRY004 -- the format reports ValueError only
    text = " ".join(value.split())
    if len(text) > MAX_TIP_CHARS:
        msg = f"{label}: expected at most {MAX_TIP_CHARS} characters, got {len(text)}"
        raise ValueError(msg)
    return text


def is_data_image(value: object) -> bool:
    """Say whether ``value`` is an embedded picture (a ``data:`` URL)."""
    return isinstance(value, str) and value.startswith("data:")


def validate_image(value: object, label: str = IMAGE_KEY) -> str:
    """Return an image reference: a ``/local/`` path, an ``https`` URL or a ``data:`` URL."""
    if isinstance(value, str):
        if is_data_image(value):
            if _DATA.match(value) and len(value) <= MAX_IMAGE_BYTES * 4 // 3 + 100:
                return value
            msg = f"{label}: an embedded picture must be PNG, JPEG, WebP or GIF of at most 2 MB"
            raise ValueError(msg)
        if (_LOCAL.match(value) and ".." not in value) or _WEB.match(value):
            return value
    msg = (
        f"{label}: expected '/local/<file>.png', '/lerntausch/media/<file>.png', "
        f"an https URL or a data URL, got {value!r}"
    )
    raise ValueError(msg)


def check_answer_not_in_image(image: str, answers: Sequence[object], label: str) -> None:
    """Refuse an image reference whose words spell out one of the answers."""
    if is_data_image(image):
        return
    tokens = "-" + re.sub(r"[^a-z0-9]+", "-", image.lower()) + "-"
    for answer in answers:
        token = re.sub(r"[^a-z0-9]+", "-", str(answer).lower()).strip("-")
        if len(token) > 1 and f"-{token}-" in tokens:
            msg = f"{label}: the image {image!r} contains the answer {answer!r}"
            raise ValueError(msg)


def _grade(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"grade: expected a whole number, got {value!r}"
        raise ValueError(msg)
    if not MIN_GRADE <= value <= MAX_GRADE:
        msg = f"grade: expected {MIN_GRADE}..{MAX_GRADE}, got {value}"
        raise ValueError(msg)
    return value


def _tags(value: object) -> list[str]:
    if isinstance(value, str):
        value = [part.strip() for part in value.split(",") if part.strip()]
    if not isinstance(value, list) or len(value) > MAX_TAGS:
        msg = f"tags: expected a list (or comma-separated text) of at most {MAX_TAGS} tags"
        raise ValueError(msg)
    return list(dict.fromkeys(validate_tag(tag) for tag in value))


def note_extras(note: Mapping[str, Any]) -> dict[str, Any]:
    """Return the optional fields of a note, each one checked; absent ones stay absent."""
    extras: dict[str, Any] = {}
    checks: dict[str, Callable[[Any], Any]] = {
        TITLE_KEY: validate_title,
        GRADE_KEY: _grade,
        SCHOOL_TYPE_KEY: validate_school_type,
        TAGS_KEY: _tags,
        SUBJECT_KEY: validate_subject,
        LANG_KEY: validate_lang,
        IMAGE_KEY: validate_image,
        HINT_KEY: validate_hint,
        TIP_KEY: validate_tip,
    }
    for key, check in checks.items():
        value = note.get(key)
        if value is None:
            continue
        checked = check(value)
        if checked or checked == 0:
            extras[key] = checked
    return extras


def keep_extras(old_payload: object, new_payload: object) -> object:
    """
    Return ``new_payload`` with the optional fields of ``old_payload`` it lacks.

    The task form only knows the question, the answer and the class; saving it
    must not drop the tags, the Fach, the language or the image of a task.
    """
    if not isinstance(old_payload, dict) or not isinstance(new_payload, dict):
        return new_payload
    kept = {key: old_payload[key] for key in EXTRA_KEYS if key in old_payload}
    return {**kept, **new_payload}

"""
The optional fields a note hands on to its tasks: class, tags, Fach, language, image.

None of them takes part in the solution, so none of them is an answer field:
they travel with the question to the panel and, for the image, to the child's
card. They live in their own module because the format checks them the same
way for every note type, and because the panel, the generator and the image
store all read the same keys.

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

from .validation import MAX_GRADE, MIN_GRADE

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = [
    "EXTRA_KEYS",
    "GRADE_KEY",
    "IMAGE_KEY",
    "IMAGE_TYPES",
    "LANG_KEY",
    "MAX_IMAGE_BYTES",
    "SUBJECT_KEY",
    "TAGS_KEY",
    "check_answer_not_in_image",
    "is_data_image",
    "keep_extras",
    "note_extras",
    "validate_image",
    "validate_lang",
    "validate_subject",
]

GRADE_KEY = "grade"
TAGS_KEY = "tags"
SUBJECT_KEY = "subject"
LANG_KEY = "lang"
IMAGE_KEY = "image"
EXTRA_KEYS: tuple[str, ...] = (GRADE_KEY, TAGS_KEY, SUBJECT_KEY, LANG_KEY, IMAGE_KEY)

MAX_TAGS = 10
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
    if not isinstance(value, list) or len(value) > MAX_TAGS:
        msg = f"tags: expected a list of at most {MAX_TAGS} tags"
        raise ValueError(msg)
    for tag in value:
        if not isinstance(tag, str) or not _TAG.match(tag):
            msg = f"tags: {tag!r} is no tag (letters, digits, '-._', no spaces)"
            raise ValueError(msg)
    return list(dict.fromkeys(value))


def note_extras(note: Mapping[str, Any]) -> dict[str, Any]:
    """Return the optional fields of a note, each one checked; absent ones stay absent."""
    extras: dict[str, Any] = {}
    checks = {
        GRADE_KEY: _grade,
        TAGS_KEY: _tags,
        SUBJECT_KEY: validate_subject,
        LANG_KEY: validate_lang,
        IMAGE_KEY: validate_image,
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

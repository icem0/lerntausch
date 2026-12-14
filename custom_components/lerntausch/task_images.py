"""
The pictures of the learning tasks: stored on disk, served under ``/lerntausch/media``.

A parent uploads a picture in the panel, or an imported document embeds one as
a ``data:`` URL. Either way the picture is written **once** to
``<config>/www/lerntausch/<hash>.<ext>`` -- the name is the hash of the bytes,
so the same picture is stored once and the name says nothing about the answer
-- and the task keeps only the reference ``/lerntausch/media/<hash>.<ext>``.

The folder is served as its own static path, registered when the entry sets
up (or by the first upload): core serves ``/local`` only when ``www``
existed at start, and a first upload must work without a restart. Like
``/local``, the path is served without authentication; a task picture
carries no answer (the format refuses a reference that spells one out).
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import ServiceValidationError

from .logic.models import Task
from .logic.task_extras import IMAGE_KEY, IMAGE_TYPES, MAX_IMAGE_BYTES, is_data_image

if TYPE_CHECKING:
    from collections.abc import Iterable

    from homeassistant.core import HomeAssistant

__all__ = [
    "MEDIA_URL",
    "async_register_media",
    "async_store_image",
    "async_store_task_images",
    "decode_image",
]

_LOGGER = logging.getLogger(__name__)

MEDIA_URL = "/lerntausch/media"
_REGISTERED_KEY = "lerntausch_media_registered"
_MAGIC: tuple[tuple[bytes, str], ...] = (
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpeg"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
)


def media_dir(hass: HomeAssistant) -> Path:
    """Return the folder the pictures are stored in."""
    return Path(hass.config.path("www", "lerntausch"))


def _sniff(data: bytes) -> str | None:
    """Return the picture type the bytes really are, or ``None``."""
    for magic, kind in _MAGIC:
        if data.startswith(magic):
            return kind
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def decode_image(data_url: str) -> tuple[bytes, str]:
    """
    Return the bytes and the file extension of a ``data:image/...`` URL, or raise.

    The type is read from the **bytes**, not from the URL, so a renamed file
    of another kind is refused.
    """
    header, _, encoded = data_url.partition(",")
    if not header.startswith("data:image/") or ";base64" not in header:
        msg = "image: expected a base64 data URL of a picture"
        raise ServiceValidationError(msg)
    try:
        data = base64.b64decode("".join(encoded.split()), validate=True)
    except (binascii.Error, ValueError) as err:
        msg = "image: the picture is not valid base64"
        raise ServiceValidationError(msg) from err
    if not data or len(data) > MAX_IMAGE_BYTES:
        msg = f"image: a picture may have at most {MAX_IMAGE_BYTES // (1024 * 1024)} MB"
        raise ServiceValidationError(msg)
    kind = _sniff(data)
    if kind is None:
        msg = "image: only PNG, JPEG, WebP and GIF pictures are accepted"
        raise ServiceValidationError(msg)
    return data, IMAGE_TYPES[kind]


def _write(folder: Path, name: str, data: bytes) -> None:
    """Write one picture, unless a file of that name (the same bytes) is there."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    if not target.exists():
        target.write_bytes(data)


async def async_store_image(hass: HomeAssistant, data_url: str) -> str:
    """Store a picture and return the reference a task keeps."""
    data, ext = decode_image(data_url)
    name = f"{hashlib.sha256(data).hexdigest()[:24]}.{ext}"
    await hass.async_add_executor_job(_write, media_dir(hass), name, data)
    await async_register_media(hass)
    return f"{MEDIA_URL}/{name}"


async def async_store_task_images(hass: HomeAssistant, tasks: Iterable[Task]) -> tuple[Task, ...]:
    """Return the tasks with every embedded picture stored and replaced by its path."""
    stored: list[Task] = []
    for task in tasks:
        image = task.payload.get(IMAGE_KEY)
        if is_data_image(image):
            path = await async_store_image(hass, str(image))
            payload = {**task.payload, IMAGE_KEY: path}
            task = Task(task_id=task.task_id, kind=task.kind, payload=payload)
        stored.append(task)
    return tuple(stored)


async def async_register_media(hass: HomeAssistant) -> None:
    """
    Serve the picture folder under :data:`MEDIA_URL`, once per run.

    The entry's setup calls this, and so does the first stored picture: a
    folder that does not exist yet is not served (and not created) until a
    picture needs it.
    """
    if hass.data.get(_REGISTERED_KEY) or getattr(hass, "http", None) is None:
        return
    folder = media_dir(hass)
    if not await hass.async_add_executor_job(folder.is_dir):
        return
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(url_path=MEDIA_URL, path=str(folder), cache_headers=True)]
        )
    except RuntimeError:
        _LOGGER.debug("lerntausch: %s is already served by this run", MEDIA_URL)
    hass.data[_REGISTERED_KEY] = True

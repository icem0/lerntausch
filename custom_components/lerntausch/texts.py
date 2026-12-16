"""
The texts LernTausch sends itself, in the language Home Assistant is set to.

Notifications (notify services and the persistent pointer for the parents) are
sent by LernTausch, not drawn by the frontend, so nothing in Home Assistant
translates them on the way. Their
texts therefore live in the translation files (``translations/<lang>.json``,
section ``exceptions``: the one section hassfest accepts for free texts with
placeholders) and are read through core's own translation loader
(:func:`homeassistant.helpers.translation.async_get_translations`).

The language is ``hass.config.language`` (Settings > System > General). A
regional code such as ``de-CH`` falls back to ``de``, a language without a
file to English, and a key missing in a language to the English text.

Loading is async; a note is often built inside a ``@callback`` that may not
await. :func:`async_load_texts`
therefore fills a module cache per language (at setup and before every push),
and :func:`text` reads it synchronously. The texts are the same files for every
Home Assistant instance, so the cache is keyed by the language alone.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Protocol

from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

__all__ = [
    "FALLBACK_LANGUAGE",
    "TEXT_CATEGORY",
    "Texts",
    "async_load_texts",
    "clock_time",
    "language_of",
    "text",
    "texts_for",
]

TEXT_CATEGORY = "exceptions"
FALLBACK_LANGUAGE = "en"
_PREFIX = f"component.{DOMAIN}.{TEXT_CATEGORY}."
_SUFFIX = ".message"


class Texts(Protocol):
    """A text lookup: key and placeholders in, the finished sentence out."""

    def __call__(self, key: str, /, **placeholders: object) -> str:
        """Return the text of ``key`` with its placeholders filled in."""
        ...


class _Keep(dict[str, str]):
    """Placeholders that leave an unknown ``{name}`` as it is instead of failing."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def language_of(hass: HomeAssistant) -> str:
    """Return the language Home Assistant is set to (``en`` when unset)."""
    language = getattr(hass.config, "language", None)
    return language if isinstance(language, str) and language else FALLBACK_LANGUAGE


def _candidates(language: str) -> list[str]:
    """Return the languages to merge, the weakest first: English, base, regional."""
    order = [FALLBACK_LANGUAGE, language.split("-")[0], language]
    return list(dict.fromkeys(order))


# Language -> key -> template; and the language loaded last, for a lookup
# that has no ``hass`` at hand.
_CACHE: dict[str, dict[str, str]] = {}
_LAST: list[str] = []


async def async_load_texts(hass: HomeAssistant) -> None:
    """Load the texts of the configured language into the cache (once per language)."""
    language = language_of(hass)
    _LAST[:] = [language]
    if language in _CACHE:
        return
    merged: dict[str, str] = {}
    for candidate in _candidates(language):
        loaded = await async_get_translations(hass, candidate, TEXT_CATEGORY, [DOMAIN])
        merged.update(
            {
                key[len(_PREFIX) : -len(_SUFFIX)]: value
                for key, value in loaded.items()
                if key.startswith(_PREFIX) and key.endswith(_SUFFIX) and value
            }
        )
    _CACHE[language] = merged


def text(hass: HomeAssistant | None, key: str, /, **placeholders: object) -> str:
    """
    Return the text of ``key`` in the configured language, placeholders filled in.

    Reads the cache only. When the language changed and was not loaded yet,
    the English texts (or any loaded set) stand in until the next load; a key
    nobody knows comes back as the key itself, never as an exception.
    """
    language = language_of(hass) if hass is not None else (_LAST or [FALLBACK_LANGUAGE])[0]
    table = _CACHE.get(language) or _CACHE.get(FALLBACK_LANGUAGE)
    if table is None and _CACHE:
        table = next(iter(_CACHE.values()))
    template = (table or {}).get(key)
    if template is None:
        return key
    return template.format_map(_Keep({name: str(value) for name, value in placeholders.items()}))


def texts_for(hass: HomeAssistant) -> Texts:
    """Return :func:`text` bound to ``hass``, for the pure note builders."""

    def lookup(key: str, /, **placeholders: object) -> str:
        return text(hass, key, **placeholders)

    return lookup


def clock_time(moment: object) -> str:
    """Return an ISO timestamp as the local ``HH:MM`` a notification shows."""
    if not isinstance(moment, str):
        return str(moment)
    try:
        parsed = datetime.fromisoformat(moment)
    except ValueError:
        return moment
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(dt_util.get_default_time_zone())
    return parsed.strftime("%H:%M")

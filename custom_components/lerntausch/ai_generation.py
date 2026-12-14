"""
Generate learning tasks with an AI Task entity of Home Assistant (Ollama, OpenAI, ...).

LernTausch talks to no model itself: it calls core's ``ai_task.generate_data``
action, so any integration that offers an AI Task entity works -- a local
Ollama as well as a cloud service. The parent picks the entity in the panel;
without one, core uses the preferred AI Task entity of the installation.

The harness lives in :mod:`.logic.task_generation`. This module runs at most
two rounds: when the first answer brings fewer usable tasks than asked for,
the second round gets the problems of the refused ones and asks for the rest.
**Nothing is written**: the answer is a preview -- a ``lerntausch.tasks``
document the panel imports when the parent accepts it.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .coordinator_config import configured_tasks
from .logic.task_exchange import FORMAT_NAME, FORMAT_VERSION
from .logic.task_generation import (
    GenerationRequest,
    build_instructions,
    parse_generated,
    prepare_notes,
    question_key,
    validate_request,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

__all__ = ["AI_TASK_DOMAIN", "ROUNDS", "async_generate_tasks"]

AI_TASK_DOMAIN = "ai_task"
AI_TASK_SERVICE = "generate_data"
ROUNDS = 2
#: A local model on a small machine can take minutes for twenty tasks.
TIMEOUT_SECONDS = 300


def _existing_questions(entry: ConfigEntry) -> frozenset[str]:
    """Return the normalised questions the entry already has."""
    return frozenset(
        question_key({"question": task.payload.get("question")})
        for task in configured_tasks(entry) or ()
    )


async def _ask(hass: HomeAssistant, instructions: str, entity_id: str | None) -> object:
    """Run one ``ai_task.generate_data`` call and return its ``data``."""
    data: dict[str, Any] = {"task_name": "LernTausch tasks", "instructions": instructions}
    if entity_id:
        data["entity_id"] = entity_id
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            response = await hass.services.async_call(
                AI_TASK_DOMAIN, AI_TASK_SERVICE, data, blocking=True, return_response=True
            )
    except TimeoutError as err:
        msg = f"ai: the AI Task entity did not answer within {TIMEOUT_SECONDS} seconds"
        raise HomeAssistantError(msg) from err
    return (response or {}).get("data") if isinstance(response, dict) else None


async def async_generate_tasks(
    hass: HomeAssistant,
    entry: ConfigEntry,
    request: GenerationRequest,
    entity_id: str | None = None,
) -> dict[str, object]:
    """
    Return a preview of generated tasks: the document, the problems and the rounds used.

    Raises :class:`ServiceValidationError` for a request out of range or a
    Home Assistant without the AI Task integration.
    """
    try:
        request = validate_request(request)
    except ValueError as err:
        raise ServiceValidationError(str(err)) from err
    if not hass.services.has_service(AI_TASK_DOMAIN, AI_TASK_SERVICE):
        msg = (
            "ai: no AI Task integration is set up -- add one (for example Ollama) "
            "under Settings > Devices & services"
        )
        raise ServiceValidationError(msg)
    request = GenerationRequest(**{**request.__dict__, "existing": _existing_questions(entry)})
    stamp = dt_util.now().strftime("%y%m%d%H%M%S")
    notes: list[dict[str, Any]] = []
    problems: list[str] = []
    rounds = 0
    while rounds < ROUNDS and len(notes) < request.count:
        rounds += 1
        wanted = GenerationRequest(
            **{
                **request.__dict__,
                "count": request.count - len(notes),
                "existing": request.existing | {question_key(note) for note in notes},
            }
        )
        answer = await _ask(hass, build_instructions(wanted, problems or None), entity_id)
        try:
            raw = parse_generated(answer)
        except ValueError as err:
            problems = [str(err)]
            continue
        found, problems = prepare_notes(raw[: wanted.count * 2], wanted, stamp, len(notes))
        notes.extend(found[: wanted.count])
    document: dict[str, object] = {"format": FORMAT_NAME, "version": FORMAT_VERSION, "notes": notes}
    return {"document": document, "problems": problems, "rounds": rounds}


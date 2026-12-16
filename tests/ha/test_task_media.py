"""
The pictures of the tasks and the task generator over the WebSocket API.

``lerntausch/set_task_image`` stores an uploaded picture under
``<config>/www/lerntausch`` and keeps its path in the task; the import stores
an embedded picture the same way. ``lerntausch/generate_tasks`` asks an AI
Task entity (here a fake ``ai_task.generate_data``) and answers with a checked
preview that writes nothing. All three are parent-only.
"""

from __future__ import annotations

import asyncio
import base64
import json
from itertools import count
from typing import TYPE_CHECKING

import pytest
from homeassistant import ConfigEntry, HomeAssistant
from homeassistant.components.websocket_api import Connection, User
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError

from custom_components.lerntausch.const import DOMAIN
from custom_components.lerntausch.content_store import subentries_of
from custom_components.lerntausch.coordinator import LernTauschCoordinator
from custom_components.lerntausch.logic import TASK_SUBENTRY_TYPE, Child, State
from custom_components.lerntausch.services import register_services
from custom_components.lerntausch.storage import async_save_state
from custom_components.lerntausch.websocket_api import (
    CMD_GENERATE_TASKS,
    CMD_IMPORT_TASKS,
    CMD_SET_TASK_IMAGE,
    register_commands,
)
from custom_components.lerntausch.ws_payload_filter import PermissionsRequired

if TYPE_CHECKING:
    from pathlib import Path

STATE = State(children=(Child(child_id="c1", name="Ada", grade=3, ha_user_id="u-c1"),))
ADMIN = User("u-admin", name="Parent", is_admin=True)
ADA = User("u-c1", name="Ada")
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg=="
)
PNG = "data:image/png;base64," + base64.b64encode(PNG_BYTES).decode()
_IDS = count(1)


def expect(condition: object, message: str) -> None:
    """Fail the test unless ``condition`` holds (repo style: no bare asserts)."""
    if not condition:
        raise AssertionError(message)


def _setup(config_dir: Path) -> tuple[HomeAssistant, ConfigEntry]:
    """One entry with Ada and one task, the accounts, the actions and the commands."""
    hass = HomeAssistant(str(config_dir))
    asyncio.run(async_save_state(hass, STATE))
    coordinator = LernTauschCoordinator(hass)
    asyncio.run(coordinator.async_update())
    hass.data.setdefault(DOMAIN, {})["eid"] = coordinator
    for user in (ADMIN, ADA):
        hass.auth.async_add_user(user)
    entry = ConfigEntry("eid", {"title": "Familie"})
    asyncio.run(hass.config_entries.async_add(entry))
    register_services(hass)
    register_commands(hass)
    document = {"format": "lerntausch.tasks", "version": 1, "notes": [
        {"id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56},
    ]}
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=json.dumps(document))
    return hass, entry


def _ws(hass: HomeAssistant, user: User, command: str, **fields: object) -> object:
    """Dispatch one message over a connection of ``user``."""
    msg: dict[str, object] = {"id": next(_IDS), "type": command, **fields}
    return asyncio.run(hass.websocket.async_handle_message(hass, msg, Connection(user)))


def _payload(entry: ConfigEntry, task_id: str) -> dict[str, object]:
    for subentry in subentries_of(entry, TASK_SUBENTRY_TYPE):
        if subentry.unique_id == task_id:
            return dict(subentry.data["payload"])
    raise AssertionError(task_id)


def test_a_parent_uploads_and_removes_a_picture(tmp_path: Path) -> None:
    """The picture lands in www/lerntausch, the task keeps its path; ``None`` removes it."""
    hass, entry = _setup(tmp_path)
    result = _ws(hass, ADMIN, CMD_SET_TASK_IMAGE, task_id="rechnen-7x8", image=PNG)
    path = result["image"]
    expect(path.startswith("/lerntausch/media/") and path.endswith(".png"), f"{result}")
    stored = tmp_path / "www" / "lerntausch" / path.rsplit("/", 1)[1]
    expect(stored.read_bytes() == PNG_BYTES, "the bytes are on disk")
    expect(_payload(entry, "rechnen-7x8")["image"] == path, "the task keeps the path")
    expect(_payload(entry, "rechnen-7x8")["target"] == 56, "the answer stays")
    _ws(hass, ADMIN, CMD_SET_TASK_IMAGE, task_id="rechnen-7x8", image=None)
    expect("image" not in _payload(entry, "rechnen-7x8"), "removed again")


@pytest.mark.parametrize(
    "image",
    ["data:image/png;base64," + base64.b64encode(b"<svg onload=alert(1)>").decode(),
     "data:image/png;base64,###", "/local/x.png"],
)
def test_a_wrong_picture_is_refused(tmp_path: Path, image: str) -> None:
    """Bytes that are no picture, broken base64 and a plain path are refused."""
    hass, entry = _setup(tmp_path)
    with pytest.raises(ServiceValidationError, match="image"):
        _ws(hass, ADMIN, CMD_SET_TASK_IMAGE, task_id="rechnen-7x8", image=image)
    expect("image" not in _payload(entry, "rechnen-7x8"), "nothing written")


def test_a_child_may_not_set_a_picture(tmp_path: Path) -> None:
    """Only a parent changes a task."""
    hass, _entry = _setup(tmp_path)
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ADA, CMD_SET_TASK_IMAGE, task_id="rechnen-7x8", image=PNG)


def test_an_imported_picture_is_stored(tmp_path: Path) -> None:
    """An embedded ``data:`` URL becomes a file and a path; a dry run stores nothing."""
    hass, entry = _setup(tmp_path)
    document = json.dumps({"format": "lerntausch.tasks", "version": 1, "notes": [
        {"id": "bild-punkte", "type": "number", "question": "Wie viele Punkte?", "answer": 1,
         "image": PNG},
    ]})
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=document, dry_run=True)
    expect(not (tmp_path / "www").exists(), "a dry run stores nothing")
    _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=document)
    path = str(_payload(entry, "bild-punkte")["image"])
    expect(path.startswith("/lerntausch/media/"), f"stored: {path}")


def _fake_ai(hass: HomeAssistant, answers: list[object]) -> list[dict[str, object]]:
    """Register a fake ``ai_task.generate_data`` that answers ``answers`` in turn."""
    calls: list[dict[str, object]] = []

    async def handler(call: object) -> dict[str, object]:
        calls.append(dict(call.data))  # type: ignore[attr-defined]
        return {"conversation_id": "x", "data": answers[len(calls) - 1]}

    hass.services.async_register(
        "ai_task", "generate_data", handler, supports_response=SupportsResponse.ONLY
    )
    return calls


def test_the_generator_answers_a_checked_preview(tmp_path: Path) -> None:
    """Two rounds: the second gets the problems and asks for the missing tasks."""
    hass, entry = _setup(tmp_path)
    first = {"notes": [
        {"type": "number", "question": "6 · 7 = ?", "answer": 42},
        {"type": "number", "question": "7 · 8 = ?", "answer": 56},
        {"type": "text", "question": "Was ist schön?",
         "answers": ["das ist eine Frage des Geschmacks"]},
    ]}
    second = '```json\n{"notes": [{"type": "choice", "question": "Was ist 3 · 3?", ' \
             '"options": ["6", "9", "12"], "correct": 1}]}\n```'
    calls = _fake_ai(hass, [first, second])
    result = _ws(hass, ADMIN, CMD_GENERATE_TASKS, subject="math", grade=3, count=2,
                 language="de", prompt="Einmaleins", entity_id="ai_task.ollama")
    notes = result["document"]["notes"]
    expect([note["type"] for note in notes] == ["number", "choice"], f"{notes}")
    expect(result["rounds"] == 2, f"two rounds: {result}")
    expect(calls[0]["entity_id"] == "ai_task.ollama", "the picked entity")
    expect("same question" in calls[1]["instructions"], "the problems went back")
    expect("exactly 1 tasks" in calls[1]["instructions"], "only the missing task")
    expect(len({note["id"] for note in notes}) == 2, "unique ids")
    expect({str(s.unique_id) for s in subentries_of(entry, TASK_SUBENTRY_TYPE)}
           == {"rechnen-7x8"}, "a preview writes nothing")
    imported = _ws(hass, ADMIN, CMD_IMPORT_TASKS, document=json.dumps(result["document"]))
    expect(imported["tasks"] == 2, f"the preview imports: {imported}")


def test_the_generator_needs_an_ai_task_integration(tmp_path: Path) -> None:
    """Without ``ai_task`` the parent is told what to set up."""
    hass, _entry = _setup(tmp_path)
    with pytest.raises(ServiceValidationError, match="AI Task"):
        _ws(hass, ADMIN, CMD_GENERATE_TASKS, subject="math", grade=3)


def test_a_child_may_not_generate(tmp_path: Path) -> None:
    """The generator is parent-only."""
    hass, _entry = _setup(tmp_path)
    _fake_ai(hass, [{"notes": []}])
    with pytest.raises(PermissionsRequired, match="parent"):
        _ws(hass, ADA, CMD_GENERATE_TASKS, subject="math", grade=3)

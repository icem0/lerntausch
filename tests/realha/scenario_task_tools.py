"""
The task tools on a **real** Home Assistant (run by ``test_real_ha_entry.py``).

* the WebSocket schemas of ``set_task_image`` and ``generate_tasks`` accept the
  messages the panel sends (``image: null`` included);
* a picture is stored under ``<config>/www/lerntausch`` and the task keeps its path;
* the generator calls a real ``ai_task.generate_data`` service registration
  (``SupportsResponse.ONLY``, here with a canned answer) and answers a checked
  preview that imports.
"""

from __future__ import annotations

import asyncio
import base64
import json
import sys
from pathlib import Path

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.setup import async_setup_component
from scenario_entry import _hass, check

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg=="
)
DOCUMENT = {"format": "lerntausch.tasks", "version": 1, "notes": [
    {"id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56},
]}


async def main(config_dir: str) -> None:
    """Run the scenario."""
    from custom_components.lerntausch.ai_generation import async_generate_tasks
    from custom_components.lerntausch.logic.task_generation import GenerationRequest
    from custom_components.lerntausch.task_transfer import import_tasks, set_task_image

    hass: HomeAssistant = await _hass(config_dir)
    check(await async_setup_component(hass, "lerntausch", {}), "component set up")
    commands = hass.data.get("websocket_api", {})
    for command, message in (
        ("lerntausch/set_task_image", {"task_id": "t", "image": None}),
        ("lerntausch/generate_tasks", {"subject": "math", "grade": 3, "kinds": ["number"]}),
    ):
        check(command in commands, f"WS command {command}")
        _handler, schema = commands[command]
        schema({"id": 1, "type": command, **message})

    flow = await hass.config_entries.flow.async_init("lerntausch", context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"title": "Fam"})
    entry = result["result"]
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    await import_tasks(hass, entry, coordinator, json.dumps(DOCUMENT))
    await hass.async_block_till_done()

    data_url = "data:image/png;base64," + base64.b64encode(PNG).decode()
    answer = await set_task_image(hass, entry, coordinator, "rechnen-7x8", data_url)
    path = str(answer["image"])
    stored = Path(config_dir) / "www" / "lerntausch" / path.rsplit("/", 1)[1]
    check(stored.read_bytes() == PNG, f"stored at {stored}")
    await hass.async_block_till_done()
    task = next(t for t in coordinator.state.tasks if t.task_id == "rechnen-7x8")
    check(task.payload.get("image") == path, f"the task keeps the path: {task.payload}")

    async def generate(call: ServiceCall) -> dict[str, object]:
        check("class 3" in call.data["instructions"], call.data)
        notes = [{"type": "number", "question": "6 · 7 = ?", "answer": 42}]
        return {"conversation_id": "c", "data": json.dumps({"notes": notes})}

    hass.services.async_register(
        "ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY
    )
    preview = await async_generate_tasks(
        hass, entry, GenerationRequest(subject="math", grade=3, count=1)
    )
    notes = preview["document"]["notes"]  # type: ignore[index]
    check(len(notes) == 1 and notes[0]["answer"] == 42, f"preview: {preview}")
    summary = await import_tasks(hass, entry, coordinator, json.dumps(preview["document"]))
    check(summary["tasks"] == 1, summary)
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_stop(force=True)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    asyncio.run(main(sys.argv[1]))

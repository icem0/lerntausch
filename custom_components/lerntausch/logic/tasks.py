"""
Shape, builders and reconciliation of the task config subentries.

**Q3** of ``docs/WORKINGPLAN.md`` §6 makes a *config subentry* the source of truth
for what a parent entry configures, while the ``State`` document keeps the runtime
data -- this module owns that shape for the **task** half, exactly the way
``children.py`` owns it for the child half (rule 1 and rule 5 of §5), so
``config_flow.py`` and ``coordinator.py`` stay thin transports.

What one task subentry configures (``docs/config_ui.md`` §3) mirrors the AP02
``Task`` model one-for-one: the ``unique_id`` **is** the ``task_id`` and the data
is a ``kind`` discriminator plus the free-form ``payload`` --

    {"kind": "math", "payload": {"question": "7 - 3 = ?", "operands": [7, 3],
                                 "operator": "-", "target": 4}}

The payload **may hold the answer** (``target``/``expected``): a subentry is
Settings-level, admin-visible config, so keeping the answer there is deliberate.
**No leakage policy is added here**: which frontend-visible path may carry what
stays the single whitelist serialiser of AP11 (``ws_payload_filter.py``), and no
entity or card reads subentry data, so an answer cannot reach ``hass.states``.

Budgets are **not** part of a task subentry: a ``Task`` has none in the AP02 model,
and :func:`workflow_phases.rule_config_for` reads them from the ``Rule`` that
references the task -- which is where ``rules.py`` puts them (**Q4**: the entry's
own knobs stay *defaults* for a task no rule names).

``kind`` is stored as the plain discriminator **string** (``logic/task_kinds.py``)
so the subentry data stays JSON, and AP02's ``validate_task`` is the payload's
sanity check: ``question`` non-empty, an ``mc`` task naming options, a ``vocab``
task naming its word.

Unlike ``child_from_subentry`` there is **no runtime half** to merge: a task is
whole config, so the subentry wins outright. A stored task nobody configures is
kept only while an open challenge or a recorded result still references it --
the tasks the selector generates at runtime -- and every other one is dropped by
:func:`rules.reconcile_tasks_and_rules`.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .json_helpers import _as_mapping, _as_payload, _require_unique
from .models import Task
from .models_validation import validate_task
from .task_kinds import task_kind_of
from .validation import validate_text

if TYPE_CHECKING:
    from collections.abc import Iterable

TASK_SUBENTRY_TYPE = "task"
TASK_ID_KEY = "task_id"
KIND_KEY = "kind"
PAYLOAD_KEY = "payload"
QUESTION_KEY = "question"

TASK_DATA_KEYS: tuple[str, ...] = (KIND_KEY, PAYLOAD_KEY)
TASK_REQUIRED_KEYS: tuple[str, ...] = (KIND_KEY, PAYLOAD_KEY)

__all__ = [
    "KIND_KEY",
    "PAYLOAD_KEY",
    "QUESTION_KEY",
    "TASK_DATA_KEYS",
    "TASK_ID_KEY",
    "TASK_REQUIRED_KEYS",
    "TASK_SUBENTRY_TYPE",
    "normalise_task_data",
    "task_from_subentry",
    "task_id_for",
    "task_id_from_payload",
    "task_title",
    "task_to_subentry",
    "tasks_from_subentries",
]


def _trimmed(value: object, label: str) -> str:
    """Return a submitted text value trimmed, rejecting a non-string or a blank one."""
    if isinstance(value, str):
        return validate_text(value.strip(), label)
    return validate_text(value, label)


def task_slug(value: object, label: str) -> str:
    """Return the lowercased, dash-joined slug of a task text, rejecting a blank one."""
    text = _trimmed(value, label)
    slug = "".join(char.lower() if char.isalnum() else "-" for char in text)
    while "--" in slug:
        slug = slug.replace("--", "-")
    slug = slug.strip("-")
    if not slug:
        msg = f"{label}: a text without letters or digits gives no task id, got {text!r}"
        raise ValueError(msg)
    return slug


def task_id_from_payload(kind: object, payload: object, label: str = TASK_ID_KEY) -> str:
    """Return the task id a form gets when it names none: the slug of kind and question."""
    kind_value = task_kind_of(kind).value
    question = _as_mapping(payload, PAYLOAD_KEY).get(QUESTION_KEY)
    return f"{kind_value}-{task_slug(question, label)}"


def task_id_for(submitted: object, kind: object, payload: object) -> str:
    """Return the ``unique_id`` a task subentry gets: an explicit id wins, else a slug."""
    if submitted is not None:
        return _trimmed(submitted, TASK_ID_KEY)
    return task_id_from_payload(kind, payload)


def _task_config(value: object) -> tuple[str, dict[str, object]]:
    """Return the validated ``(kind, payload)`` of one submitted task subentry form."""
    mapping = _as_mapping(value, "task subentry")
    missing = [key for key in TASK_REQUIRED_KEYS if key not in mapping]
    if missing:
        msg = f"task subentry: missing keys {missing}"
        raise ValueError(msg)
    unknown = sorted(key for key in mapping if key not in TASK_DATA_KEYS)
    if unknown:
        msg = f"task subentry: unknown keys {unknown}"
        raise ValueError(msg)
    kind = task_kind_of(mapping[KIND_KEY]).value
    payload = _as_payload(mapping, PAYLOAD_KEY)
    validate_text(payload.get(QUESTION_KEY), f"{PAYLOAD_KEY}[{QUESTION_KEY}]")
    return kind, payload


def normalise_task_data(value: object) -> dict[str, object]:
    """
    Return the complete, validated config data of one task subentry.

    The ``task_id`` is **not** part of the data: it is the subentry's ``unique_id``.
    A payload is kept as the plain JSON mapping it was submitted in, so the answer
    a payload carries stays in this config object and is never read here. An
    unknown key is rejected, so a typo in the task form cannot invent config data
    the reconciliation does not know about, and a payload without a non-empty
    ``question`` is rejected -- the same sanity AP02's ``validate_task`` applies.
    """
    kind, payload = _task_config(value)
    return {KIND_KEY: kind, PAYLOAD_KEY: payload}


def task_from_subentry(task_id: object, data: object) -> Task:
    """
    Build a validated ``Task`` from one subentry, the subentry winning outright.

    ``task_id`` is the subentry's ``unique_id`` and ``data`` its ``kind`` plus
    ``payload``; AP02's ``validate_task`` then grades the payload shape (options
    for an ``mc`` task, a word for a ``vocab`` task), so a malformed task form is
    rejected here instead of reaching a challenge later.
    """
    identifier = validate_text(task_id, "task subentry unique_id")
    kind, payload = _task_config(data)
    task = Task(task_id=identifier, kind=task_kind_of(kind), payload=payload)
    validate_task(task)
    return task


def tasks_from_subentries(pairs: Iterable[tuple[object, object]]) -> tuple[Task, ...]:
    """
    Build every configured task from ``(unique_id, data)`` pairs, in subentry order.

    Duplicate task ids are rejected here: the add step must not be able to enroll
    the same task twice, and AP02's ``validate_state`` rejects one document naming
    a task twice, so the shape check belongs next to the builder.
    """
    tasks = tuple(task_from_subentry(task_id, data) for task_id, data in pairs)
    _require_unique("task subentry unique_id", tuple(task.task_id for task in tasks))
    return tasks


def task_to_subentry(task: Task) -> dict[str, object]:
    """
    Return the config data the task subentry of ``task`` should carry.

    The reverse of :func:`task_from_subentry`: every field it names is stored in
    the subentry, so re-reading it yields the same task again.
    """
    return {KIND_KEY: task.kind.value, PAYLOAD_KEY: dict(task.payload)}


def task_title(data: Mapping[str, object]) -> str:
    """Return the label one task subentry shows in the UI: title, else question, else kind."""
    payload = data.get(PAYLOAD_KEY)
    if isinstance(payload, Mapping):
        title = payload.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()
        question = payload.get(QUESTION_KEY)
        if isinstance(question, str) and question.strip():
            return question.strip()
    return _trimmed(data.get(KIND_KEY), KIND_KEY)

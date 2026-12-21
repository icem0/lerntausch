"""Integration constants."""

from __future__ import annotations

DOMAIN = "lerntausch"
ISSUE_KEY = "lerntausch"
STORAGE_KEY = "lerntausch.data"
STORAGE_VERSION = 1

#: The key of ``hass.data`` under which the coordinator of an entry that is
#: **reloading** waits.
RELOADING_KEY = f"{DOMAIN}.reloading"

DEFAULT_CHALLENGE_EXPIRY_MIN = 30
DEFAULT_MAX_ATTEMPTS = 2
DEFAULT_LOCKOUT_MIN = 15

MIN_GRADE = 1
MAX_GRADE = 12

HISTORY_MAX_DAYS = 365

# The entity surface.
PLATFORMS: tuple[str, ...] = ("sensor", "number", "button")

# v1.0.7: the notify domain and the tag prefix live with the new delivery
# layer (:mod:`custom_components.lerntausch.notify`).
NOTIFY_DOMAIN = "notify"
NOTIFY_TAG_PREFIX = "lerntausch"
#: The notify services whose store every Home Assistant account may read.
#: Hard-coded so the delivery layer cannot drift from what core registers.
NOTIFY_BLOCKLIST: frozenset[str] = frozenset({"persistent_notification"})
#: The notify tag separator, kept here so tests and delivery agree.
NOTIFY_TAG_SEPARATOR = "_"

# v1.1.0: the events of the notification matrix. The values are the
# kinds the delivery layer can render. They stay here because the
# notify module is built around them.
NOTIFICATION_EVENTS: tuple[str, ...] = (
    "offer",
    "pending",
    "answered",
    "approval",
    "expired",
    "lockout",
    "exercise",
)

# The service names, i.e. the actions of the ``services.yaml`` menu of AP16 and the
# handlers of ``services.py``: constants since AP17.
SERVICE_OFFER_CHALLENGE = "lerntausch_offer_challenge"
SERVICE_SUBMIT_ANSWER = "lerntausch_submit_answer"
SERVICE_SET_CHILD_GRADE = "lerntausch_set_child_grade"
SERVICE_RESET_LOCKOUT = "lerntausch_reset_lockout"
SERVICE_REPAIR_STATE = "lerntausch_repair_state"
SERVICE_LINK_CHILD = "lerntausch_link_child"
SERVICE_IMPORT_CATALOG_TASKS = "lerntausch_import_catalog_tasks"
SERVICE_APPROVE_ANSWER = "lerntausch_approve_answer"
SERVICE_DENY_ANSWER = "lerntausch_deny_answer"
SERVICE_REQUEST_REWARD = "request_reward"
SERVICE_EXPORT_CONFIG = "lerntausch_export_config"
SERVICE_IMPORT_CONFIG = "lerntausch_import_config"
SERVICE_EXPORT_TASKS = "lerntausch_export_tasks"
SERVICE_IMPORT_TASKS = "lerntausch_import_tasks"

EVENT_REWARD_GRANTED = "lerntausch_reward_granted"
EVENT_REWARD_DENIED = "lerntausch_reward_denied"
EVENT_EXERCISE_PREFIX = "lerntausch_exercise_"
EVENT_POINTS_EARNED = "lerntausch_points_earned"
EVENT_LEVEL_UP = "lerntausch_level_up"

# The frontend layer.
FRONTEND_DIR = "frontend"
FRONTEND_MODULE_NAME = "lerntausch-cards"
FRONTEND_URL_BASE = f"/{DOMAIN}/frontend"
FRONTEND_MODULE_URL_PATH = f"{FRONTEND_URL_BASE}/{FRONTEND_MODULE_NAME}.js"
FRONTEND_ASSET_URL_PATHS: tuple[str, ...] = (FRONTEND_MODULE_URL_PATH,)
FRONTEND_VERSION = "1.1.0"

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


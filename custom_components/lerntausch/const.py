"""Integration constants."""

from __future__ import annotations

DOMAIN = "lerntausch"
ISSUE_KEY = "lerntausch"
STORAGE_KEY = "lerntausch.data"
STORAGE_VERSION = 1

#: The key of ``hass.data`` under which the coordinator of an entry that is
#: **reloading** waits. A write of the panel (a task, a set, an exercise, a
#: reward) reloads the entry -- the progress sensor of a new exercise needs a
#: new entity -- and the reload takes the coordinator out of the
#: ``hass.data[DOMAIN]`` bucket for a moment. The panel reads the document
#: right after the write, and that read landed in the gap: it was refused with
#: "no LernTausch entry is set up on this Home Assistant". The stash keeps the
#: coordinator of the reloading entry, so the read finds it
#: (:func:`custom_components.lerntausch.services_target.resolve_entry`); the
#: setup of the reloaded entry empties it again
#: (:mod:`custom_components.lerntausch.subentry_reload`).
RELOADING_KEY = f"{DOMAIN}.reloading"

DEFAULT_CHALLENGE_EXPIRY_MIN = 30
DEFAULT_MAX_ATTEMPTS = 2
DEFAULT_LOCKOUT_MIN = 15

MIN_GRADE = 1
MAX_GRADE = 12

HISTORY_MAX_DAYS = 365

# The entity surface. The names double as the module file names the core
# loader resolves a platform from (``docs/entities_notifications.md`` §1, step 5:
# ``Integration.async_get_platforms`` imports ``f"{pkg_path}.{platform_name}"``),
# so a platform listed here without a file of that name cannot come up. ``calendar``
# is verified to exist at this core tag but deliberately not listed -- see §4.
PLATFORMS: tuple[str, ...] = ("sensor", "number", "button")

# The notification layer, modelled on the ChoreOps tag namespace
# (``docs/choreops_api.md`` §2, risk F): a tag is the handle that makes an
# outgoing notification replaceable instead of ever growing.
NOTIFY_DOMAIN = "notify"
NOTIFY_TAG_PREFIX = "lerntausch"
# **Q15** of ``docs/WORKINGPLAN.md`` §13: the six events the notification matrix
# of an entry offers -- the rows of the matrix, the columns being the two roles.
# Their meaning stays with the workflow: an ``offer`` is a task that was put, a
# ``pending`` a reminder, an ``answered`` a recorded outcome, an ``approval`` a
# parent that has to confirm, an ``expired`` a closed window and a ``lockout`` a
# child that is locked. Which of them a note is *built* for whom is the split
# below -- the matrix only decides whether such a note goes out.
NOTIFICATION_EVENTS: tuple[str, ...] = (
    "offer",
    "pending",
    "answered",
    "approval",
    "expired",
    "lockout",
    # v0.18.3: a run of an exercise started, passed, failed or expired
    # (``notify_exercises.py``).
    "exercise",
)
# The events the layer renders for the **child's own** target today: the
# two things a child can act on. The outcome, the expired window and the lockout
# belong to the approval lifecycle (**AP59**'s ``answered -> awaiting_approval``),
# so no note of those is built for a child yet -- a switch the matrix offers for
# them is stored and read, it just has no note to gate here.
NOTIFICATION_KINDS_CHILD: frozenset[str] = frozenset({"offer", "pending"})
# The events the layer renders for the **parent's own** target. These
# notes are entry-wide and **generic**: a parent target is a notify service of
# the house, so the child's name, the outcome and the attempts stay on the
# rights-filtered WebSocket view (AP35/F7).
NOTIFICATION_KINDS_PARENT: frozenset[str] = frozenset(
    {"approval", "answered", "expired", "lockout"}
)
# Every kind the layer can render: the six events plus the one generic sidebar
# pointer, which is not an event of the matrix but the fallback of
# **Q15**'s " Eltern (eigenes Ziel, sonst generische persistent_notification)".
NOTIFICATION_KINDS: tuple[str, ...] = (*NOTIFICATION_EVENTS, "approver")
# The approver-facing kind becomes a persistent notification, which core shows
# in the sidebar without any external notify integration (ChoreOps does the same,
# see docs/choreops_api.md §2 "Notifications (outgoing)").
NOTIFICATION_KINDS_APPROVER: frozenset[str] = frozenset({"approver"})
# v0.18.3: the notes of an exercise run go to the child and to the parents, built
# from the transition rather than from the state (``notify_exercises.py``).
NOTIFICATION_KINDS_EXERCISE: frozenset[str] = frozenset({"exercise"})
# ChoreOps also stores a per-user importance (min|low|default|high|max plus a
# stored-only ``none``); LernTausch has no such config key (``logic/children.py``
# CHILD_DATA_KEYS), so no importance is shipped here.

# The key of the **notify target** of a child in its config subentry (AP35/F8):
# the name of a service of the notify domain, e.g. ``mobile_app_ada_tablet``.
# It is a runtime key of the subentry -- the logic layer knows the person's
# data only -- so the seams that read a subentry strip it before they hand the
# data to the model (``notify_targets.without_notify_service``).
NOTIFY_SERVICE_KEY = "notify_service"

# The value the notify dropdown carries for *no target* (AP54/AP55). It is
# **not** a service name: the dropdown offers it as the empty choice, and the
# flow maps it back to *no target* -- a stored target is the name of a service
# or nothing at all. The constant lives here because both layers read it: the
# flow (which writes it) and the logic layer (which reads a stored value).
NOTIFY_TARGET_NONE = "none"

# The notify services whose store **every** account may read: core shows the
# notes of ``persistent_notification`` in the sidebar of every account
# (``persistent_notification/subscribe`` has no admin gate). A child's note and a
# parent's note must not go there -- a shared service of the house is not a
# personal target (AP35/F7/F8).
SHARED_NOTIFY_SERVICES: frozenset[str] = frozenset({"persistent_notification"})

# The service names, i.e. the actions of the ``services.yaml`` menu of AP16 and the
# handlers of ``services.py``: constants since AP17, when the entity surface calls
# two of them (:mod:`custom_components.lerntausch.button` presses through
# :data:`SERVICE_OFFER_CHALLENGE`, :mod:`custom_components.lerntausch.number` sets
# through :data:`SERVICE_SET_CHILD_GRADE`), so the names live in one place
# (``docs/entities_notifications.md`` §3). ``services.py`` keeps their order in
# :data:`custom_components.lerntausch.services.SERVICE_NAMES`.
SERVICE_OFFER_CHALLENGE = "lerntausch_offer_challenge"
SERVICE_SUBMIT_ANSWER = "lerntausch_submit_answer"
SERVICE_SET_CHILD_GRADE = "lerntausch_set_child_grade"
SERVICE_RESET_LOCKOUT = "lerntausch_reset_lockout"
SERVICE_REPAIR_STATE = "lerntausch_repair_state"
SERVICE_LINK_CHILD = "lerntausch_link_child"
# The catalog's tasks are chosen through this action, so a
# parent seeds tasks instead of typing them in; the filters are the categories of
# ``logic/catalog.py``, never a task id.
SERVICE_IMPORT_CATALOG_TASKS = "lerntausch_import_catalog_tasks"
# The parent's decision about an answer that waits in
# ``awaiting_approval``. Both are parent-only; the challenge id comes from the
# parent's card, never from configuration.
SERVICE_APPROVE_ANSWER = "lerntausch_approve_answer"
SERVICE_DENY_ANSWER = "lerntausch_deny_answer"
# The **request** for a reward. The service name is the
# short one -- ``lerntausch.request_reward`` -- so the qualified name an
# automation calls is exactly the name the contract names. It asks the entry to
# assign the child the task of a privilege; the two events below report the
# decision about it.
SERVICE_REQUEST_REWARD = "request_reward"
# The **export** and the **import** of the entry's configuration. Both
# are parent-only: the configuration of a family is the parents' business, and
# a child may neither read the whole of it nor rewrite it.
SERVICE_EXPORT_CONFIG = "lerntausch_export_config"
SERVICE_IMPORT_CONFIG = "lerntausch_import_config"
# The **task exchange format** (``lerntausch.tasks``) -- tasks only,
# every one with an unambiguous, machine-checkable solution. Parent-only: the
# tasks carry their solutions.
SERVICE_EXPORT_TASKS = "lerntausch_export_tasks"
SERVICE_IMPORT_TASKS = "lerntausch_import_tasks"
# The two events of the AP61 contract. They are fired by the integration when a
# reward request is granted or refused; the payload carries the handles only
# (challenge, child, privilege, source, reason) -- never an answer or a task
# payload (see ``ws_payload_filter.ANSWER_FIELDS``).
EVENT_REWARD_GRANTED = "lerntausch_reward_granted"
EVENT_REWARD_DENIED = "lerntausch_reward_denied"
# v0.17.2: a run of an exercise started, passed, failed or expired (its period ended).
EVENT_EXERCISE_PREFIX = "lerntausch_exercise_"
#: The gamification events of AP87: the points a child earned and the level
#: it reached. They carry handles and numbers only -- never an answer.
EVENT_POINTS_EARNED = "lerntausch_points_earned"
EVENT_LEVEL_UP = "lerntausch_level_up"

# The frontend layer: one bundled JS module built out of the Lit/TS
# sources in the repo's ``frontend/`` and shipped **inside** the integration
# folder (``docs/marketplace.md``, ``docs/dashboard_integration.md`` §9 item 1).
# The URL prefix is dedicated -- core registers ``/local`` as one aiohttp
# ``StaticResource`` for ``www/``, so a later ``/local/...`` asset would be
# shadowed by registration order (``docs/dashboard_integration.md`` §3).
FRONTEND_DIR = "frontend"
FRONTEND_MODULE_NAME = "lerntausch-cards"
FRONTEND_URL_BASE = f"/{DOMAIN}/frontend"
FRONTEND_MODULE_URL_PATH = f"{FRONTEND_URL_BASE}/{FRONTEND_MODULE_NAME}.js"
# Everything the integration serves out of that folder: one module now, the
# config panel's web component of AP21 travels with it.
FRONTEND_ASSET_URL_PATHS: tuple[str, ...] = (FRONTEND_MODULE_URL_PATH,)
# The cache handle: the module URL is registered as ``?v=<version>``, and the
# asset is served with long-lived cache headers, so a new build only reaches a
# browser once this version changes. It is the release version ``manifest.json``
# ``manifest.json`` carries.
FRONTEND_VERSION = "0.33.0"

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

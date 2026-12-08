"""Integration constants."""

from __future__ import annotations

DOMAIN = "lerntausch"
ISSUE_KEY = "lerntausch"
STORAGE_KEY = "lerntausch.data"
STORAGE_VERSION = 1

DEFAULT_CHALLENGE_EXPIRY_MIN = 30
DEFAULT_MAX_ATTEMPTS = 2
DEFAULT_LOCKOUT_MIN = 15

MIN_GRADE = 1
MAX_GRADE = 12

HISTORY_MAX_DAYS = 365

# The entity surface (AP17). The names double as the module file names the core
# loader resolves a platform from (``docs/entities_notifications.md`` §1, step 5:
# ``Integration.async_get_platforms`` imports ``f"{pkg_path}.{platform_name}"``),
# so a platform listed here without a file of that name cannot come up. ``calendar``
# is verified to exist at this core tag but deliberately not listed -- see §4.
PLATFORMS: tuple[str, ...] = ("sensor", "number", "button")

# The notification layer (AP17), modelled on the ChoreOps tag namespace
# (``docs/choreops_api.md`` §2, risk F): a tag is the handle that makes an
# outgoing notification replaceable instead of ever growing.
NOTIFY_DOMAIN = "notify"
NOTIFY_TAG_PREFIX = "lerntausch"
# The kinds of the notification layer. The child-facing ones (``offer``,
# ``pending``) go to the notify target **of that child** (AP35/F8: the
# services of the notify domain are shared by every device, so a note of one
# child must not reach the tablet of the other). The approver-facing one
# (``approver``) is a **generic** pointer to the rights-filtered WebSocket
# view: core's persistent notifications are readable by *every* account, a
# child included, so the outcome, the attempts and the lockout time may not
# travel that way (AP35/F7).
NOTIFICATION_KINDS: tuple[str, ...] = ("offer", "pending", "approver")
# The approver-facing kind becomes a persistent notification, which core shows
# in the sidebar without any external notify integration (ChoreOps does the same,
# see docs/choreops_api.md §2 "Notifications (outgoing)").
NOTIFICATION_KINDS_APPROVER: frozenset[str] = frozenset({"approver"})
# ChoreOps also stores a per-user importance (min|low|default|high|max plus a
# stored-only ``none``); LernTausch has no such config key (``logic/children.py``
# CHILD_DATA_KEYS), so no importance is shipped here.

# The key of the **notify target** of a child in its config subentry (AP35/F8):
# the name of a service of the notify domain, e.g. ``mobile_app_ada_tablet``.
# It is a runtime key of the subentry -- the logic layer knows the person's
# data only -- so the seams that read a subentry strip it before they hand the
# data to the model (``notify_targets.without_notify_service``).
NOTIFY_SERVICE_KEY = "notify_service"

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

# The frontend layer (AP18): one bundled JS module built out of the Lit/TS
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
FRONTEND_VERSION = "0.3.0"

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

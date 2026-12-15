/*! LernTausch dashboard module -- built from frontend/src by tsup.
 * Version 0.13.0: the integration registers it as
 * /lerntausch/frontend/lerntausch-cards.js?v=0.13.0, and that query is the
 * cache handle, since the file is served with long-lived cache headers. */
var __defProp = Object.defineProperty;
var __defProps = Object.defineProperties;
var __getOwnPropDescs = Object.getOwnPropertyDescriptors;
var __getOwnPropSymbols = Object.getOwnPropertySymbols;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __propIsEnum = Object.prototype.propertyIsEnumerable;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __spreadValues = (a, b) => {
  for (var prop in b || (b = {}))
    if (__hasOwnProp.call(b, prop))
      __defNormalProp(a, prop, b[prop]);
  if (__getOwnPropSymbols)
    for (var prop of __getOwnPropSymbols(b)) {
      if (__propIsEnum.call(b, prop))
        __defNormalProp(a, prop, b[prop]);
    }
  return a;
};
var __spreadProps = (a, b) => __defProps(a, __getOwnPropDescs(b));

// src/card-model.ts
var CARD_TYPE = "lerntausch-cards";
var DOMAIN = "lerntausch";
var DE = {
  noChild: "Kein LernTausch-Kind gefunden. Bitte die Integration einrichten.",
  noChallenge: "Keine offene Aufgabe.",
  offer: "Aufgabe stellen",
  submit: "Antwort senden",
  answer: "Antwort",
  correct: "Richtig!",
  wrong: "Leider falsch. Neuer Versuch?",
  locked: "Gesperrt bis",
  attempts: "Versuch",
  due: "F\xE4llig",
  grade: "Klasse",
  schoolType: "Schulart",
  pin: "PIN (nur Anzeigeschutz)",
  unlock: "Entsperren",
  wrongPin: "Falsche PIN.",
  error: "Fehler",
  loading: "Lade \u2026",
  approvals: "Offene Freigaben",
  approve: "Freigeben",
  deny: "Ablehnen",
  noApprovals: "Keine offenen Freigaben.",
  approved: "Antwort freigegeben.",
  denied: "Antwort abgelehnt.",
  statistics: "Statistik",
  statChild: "Kind",
  statToday: "Heute",
  statWeek: "7 Tage",
  statTotal: "Gesamt",
  statRate: "Richtig",
  statAttempts: "\xD8 Versuche",
  statOpen: "Offen",
  noStatistics: "Noch keine Ergebnisse.",
  statNote: "Richtig/gel\xF6st; Gesamt im Verlaufsfenster der Integration.",
  phases: {
    idle: "Bereit",
    offered: "Aufgabe offen",
    answered: "Antwort abgegeben",
    unlocked: "Freigeschaltet",
    graded: "Bewertet",
    locked_out: "Gesperrt",
    expired: "Aufgabe abgelaufen"
  }
};
var EN = {
  noChild: "No LernTausch child found. Set up the integration first.",
  noChallenge: "No open challenge.",
  offer: "Offer a challenge",
  submit: "Send answer",
  answer: "Answer",
  correct: "Correct!",
  wrong: "Not quite. Try again?",
  locked: "Locked until",
  attempts: "Attempt",
  due: "Due",
  grade: "Class",
  schoolType: "School type",
  pin: "PIN (display guard only)",
  unlock: "Unlock",
  wrongPin: "Wrong PIN.",
  error: "Error",
  loading: "Loading \u2026",
  approvals: "Open approvals",
  approve: "Approve",
  deny: "Deny",
  noApprovals: "No open approvals.",
  approved: "Answer approved.",
  denied: "Answer denied.",
  statistics: "Statistics",
  statChild: "Child",
  statToday: "Today",
  statWeek: "7 days",
  statTotal: "Total",
  statRate: "Correct",
  statAttempts: "Avg. attempts",
  statOpen: "Open",
  noStatistics: "No results yet.",
  statNote: "Correct/solved; total within the history window of the integration.",
  phases: {
    idle: "Ready",
    offered: "Challenge open",
    answered: "Answer sent",
    unlocked: "Unlocked",
    graded: "Graded",
    locked_out: "Locked",
    expired: "Challenge expired"
  }
};
var PICKER_DESCRIPTION = {
  de: "Status, Klasse, Schulart und die offene Aufgabe eines LernTausch-Kindes",
  en: "Status, class, school type and the open challenge of one LernTausch child"
};
function pickerDescription(language) {
  return (language || "en").toLowerCase().startsWith("de") ? PICKER_DESCRIPTION.de : PICKER_DESCRIPTION.en;
}
function stringsFor(language, overrides) {
  const base = (language || "en").toLowerCase().startsWith("de") ? DE : EN;
  if (!overrides) return base;
  const strings = __spreadProps(__spreadValues({}, base), { phases: __spreadValues({}, base.phases) });
  const plain = overrides.strings;
  for (const field of Object.keys(plain)) {
    const value = plain[field];
    if (typeof value === "string" && value) strings[field] = value;
  }
  for (const [phase, value] of Object.entries(overrides.phases)) {
    if (value) strings.phases[phase] = value;
  }
  return strings;
}
function escapeHtml(value) {
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function errorMessage(error) {
  if (error instanceof Error) return error.message;
  return String(error);
}
function formatTime(value, language) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  try {
    return date.toLocaleString(language, {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit"
    });
  } catch (e) {
    return date.toLocaleString();
  }
}

// src/card-approvals.ts
function resolveApprovals(state) {
  const records = state == null ? void 0 : state.pending_approvals;
  if (!Array.isArray(records)) return { present: false, groups: [] };
  const groups = [];
  const byChild = /* @__PURE__ */ new Map();
  for (const record of records) {
    const entry = approvalEntry(record);
    if (!entry) continue;
    let group = byChild.get(entry.childId);
    if (!group) {
      group = { childId: entry.childId, childName: entry.childName, entries: [] };
      byChild.set(entry.childId, group);
      groups.push(group);
    }
    group.entries.push(entry);
  }
  return { present: true, groups };
}
function approvalEntry(record) {
  var _a, _b, _c;
  const challengeId = trimmed(record == null ? void 0 : record.challenge_id);
  if (!challengeId) return void 0;
  return {
    challengeId,
    childId: (_a = trimmed(record == null ? void 0 : record.child_id)) != null ? _a : "",
    childName: (_b = trimmed(record == null ? void 0 : record.child_name)) != null ? _b : "",
    question: (_c = trimmed(record == null ? void 0 : record.question)) != null ? _c : "",
    answer: answerText(record == null ? void 0 : record.given_answer, record == null ? void 0 : record.options),
    attempts: typeof (record == null ? void 0 : record.attempts) === "number" ? record.attempts : void 0,
    resolvedAt: trimmed(record == null ? void 0 : record.resolved_at)
  };
}
function answerText(given, options) {
  if (options && options.length > 0) {
    const values = Array.isArray(given) ? given : [given];
    return values.map((value) => optionText(value, options)).join(", ");
  }
  return rawText(given);
}
function optionText(value, options) {
  if (typeof value === "number" && Number.isInteger(value) && value >= 0 && value < options.length) {
    return options[value];
  }
  return rawText(value);
}
function rawText(value) {
  var _a;
  if (value === null || value === void 0) return "";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return (_a = JSON.stringify(value)) != null ? _a : "";
}
function trimmed(value) {
  return typeof value === "string" && value.trim() ? value.trim() : void 0;
}

// src/card-entity.ts
function statusFromEntity(hass, entityId) {
  if (!hass || !entityId) return void 0;
  const entity = hass.states[entityId];
  if (!entity) return void 0;
  const attributes = entity.attributes;
  return {
    phase: entity.state,
    locked: attributes.locked === true,
    attempts: typeof attributes.attempts_used === "number" ? attributes.attempts_used : null,
    maxAttempts: typeof attributes.max_attempts === "number" ? attributes.max_attempts : null,
    dueAt: typeof attributes.challenge_due_at === "string" ? attributes.challenge_due_at : null
  };
}
function withEntityStatus(status, entity) {
  return __spreadProps(__spreadValues({}, status != null ? status : { phase: "", locked: false }), {
    phase: entity.phase,
    locked: entity.locked,
    attempts: entity.attempts,
    maxAttempts: entity.maxAttempts,
    dueAt: entity.dueAt
  });
}
function withPersonStatus(status, person) {
  var _a;
  return __spreadProps(__spreadValues({}, status != null ? status : { phase: "", locked: false }), {
    name: person == null ? void 0 : person.name,
    grade: person == null ? void 0 : person.grade,
    schoolType: person == null ? void 0 : person.schoolType,
    lockedUntil: (_a = person == null ? void 0 : person.lockedUntil) != null ? _a : null
  });
}

// src/card-child.ts
var STATUS_KEY = "status";
var STATUS_SUFFIX = `_${STATUS_KEY}`;
function looksLikeEntityId(value) {
  return /^[a-z][a-z0-9_]*\.[a-z0-9_]+$/.test(value);
}
function statusEntities(hass) {
  if (!hass) return [];
  return Object.values(hass.entities || {}).filter(
    (entity) => entity.platform === DOMAIN && entity.translation_key === STATUS_KEY
  ).map((entity) => entity.entity_id).filter((entityId) => typeof entityId === "string");
}
function childIdOfEntity(hass, entityId) {
  if (!hass) return void 0;
  const entity = (hass.entities || {})[entityId];
  const deviceId = entity == null ? void 0 : entity.device_id;
  if (!deviceId) return void 0;
  const device = (hass.devices || {})[deviceId];
  for (const [domain, identifier] of (device == null ? void 0 : device.identifiers) || []) {
    if (domain === DOMAIN && identifier) return identifier;
  }
  return void 0;
}
function statusEntityOfChild(hass, childId) {
  if (!hass) return void 0;
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN || entity.translation_key !== STATUS_KEY) continue;
    const deviceId = entity.device_id;
    if (!deviceId) continue;
    const device = (hass.devices || {})[deviceId];
    const owns = ((device == null ? void 0 : device.identifiers) || []).some(
      ([domain, identifier]) => domain === DOMAIN && identifier === childId
    );
    if (owns) return entity.entity_id;
  }
  return void 0;
}
function childIdFromView(state, entityId) {
  const children = (state == null ? void 0 : state.children) || [];
  for (const child of children) {
    const named = child.entity_id || child.status_entity;
    if (named && named === entityId) {
      return { childId: child.child_id, exact: true };
    }
  }
  const slug = nameSlugOfEntity(entityId);
  if (!slug) return { exact: false };
  for (const child of children) {
    const id = child.child_id;
    if (!id) continue;
    if (id === slug || id.replace(/-/g, "_") === slug) {
      return { childId: id, exact: false };
    }
    if (child.name && slugify(child.name) === slug) {
      return { childId: id, exact: false };
    }
  }
  return { exact: false };
}
function resolveConfiguredChild(config, state, hass) {
  const configuredEntity = entityOf(config == null ? void 0 : config.child_entity) || entityOf(config == null ? void 0 : config.child_id);
  const configuredChild = childOf(config == null ? void 0 : config.child_id);
  if (configuredEntity) {
    const exact = childIdOfEntity(hass, configuredEntity);
    if (exact) return { childId: exact, entityId: configuredEntity, exact: true };
    const fromView = childIdFromView(state, configuredEntity);
    if (fromView.childId) {
      return {
        childId: fromView.childId,
        entityId: configuredEntity,
        exact: fromView.exact
      };
    }
    return { childId: configuredChild, entityId: configuredEntity, exact: false };
  }
  if (configuredChild) {
    return {
      childId: configuredChild,
      entityId: statusEntityOfChild(hass, configuredChild),
      exact: true
    };
  }
  return { exact: false };
}
function entityOf(value) {
  const trimmed3 = value == null ? void 0 : value.trim();
  if (!trimmed3 || !looksLikeEntityId(trimmed3)) return void 0;
  return trimmed3;
}
function childOf(value) {
  const trimmed3 = value == null ? void 0 : value.trim();
  if (!trimmed3 || looksLikeEntityId(trimmed3)) return void 0;
  return trimmed3;
}
function nameSlugOfEntity(entityId) {
  const objectId = entityId.split(".")[1];
  if (!objectId || !objectId.endsWith(STATUS_SUFFIX)) return void 0;
  const slug = objectId.slice(0, -STATUS_SUFFIX.length);
  return slug || void 0;
}
function slugify(text2) {
  return text2.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-zA-Z0-9]+/g, "_").replace(/^_+|_+$/g, "").toLowerCase();
}

// src/card-binding.ts
var ChildBinding = class {
  /**
   * Find the child the card speaks for.
   *
   * The resolution runs from the configured sensor to the child id (AP48) and
   * never depends on the registries being loaded already: the view names the
   * children too, and if neither is known yet the card simply has no child
   * for the moment (AP49).
   *
   * The **child view** names its own child (AP47): the configuration may not
   * take that child away from the card -- the viewer is the authority.
   *
   * The resolved id is returned when it was determined rather than guessed:
   * only an exact one may be written back into the configuration.
   */
  resolve(config, state, hass) {
    if (!hass) return void 0;
    const resolution = resolveConfiguredChild(config, state, hass);
    const viewer = state == null ? void 0 : state.viewer;
    const target2 = viewer || resolution.childId;
    if (target2 && target2 !== this.childId) {
      this.adopt(target2, viewer ? void 0 : resolution.entityId, hass);
    } else if (!viewer && resolution.entityId) {
      this.statusEntity = resolution.entityId;
    }
    return resolution.childId && resolution.exact ? resolution.childId : void 0;
  }
  /**
   * Point the card at another child.
   *
   * The status entity and the cached status belong to the child they were
   * read for, so both are dropped when the child changes -- otherwise the
   * card would show the previous child's name next to the new child's task.
   */
  adopt(childId, entityId, hass) {
    this.childId = childId;
    this.statusEntity = entityId || statusEntityOfChild(hass, childId);
    this.status = void 0;
    this.person = void 0;
  }
  /**
   * Merge the workflow facts of the entity into the status.
   *
   * The entity knows the rotation; the person data comes from the view and
   * stays where it is.
   */
  updateFromEntities(hass) {
    const status = statusFromEntity(hass, this.statusEntity);
    if (!status) return;
    this.status = withEntityStatus(this.status, status);
  }
  /**
   * Merge the person data of the view into the status.
   *
   * The name, the class, the school type and the end of the lockout are facts
   * about a *person*, so they travel in the rights-filtered WebSocket view
   * (AP35) and not in the shared entity attribute. They are replaced as a
   * whole -- a card that changes its child must not keep the old name.
   */
  applyPersonStatus(person) {
    this.person = person;
    this.status = withPersonStatus(this.status, person);
  }
};

// src/card-statistics.ts
var DAY_MS = 24 * 60 * 60 * 1e3;
function resolveStatistics(state, now) {
  var _a;
  if (!state || !Array.isArray(state.results) || !Array.isArray(state.children)) {
    return { present: false, children: [] };
  }
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const startOfWeek = startOfToday - 6 * DAY_MS;
  const resolved = new Set(
    state.results.map((result) => result == null ? void 0 : result.challenge_id).filter((id) => typeof id === "string")
  );
  const rows = [];
  for (const child of state.children) {
    const childId = typeof (child == null ? void 0 : child.child_id) === "string" ? child.child_id : "";
    if (!childId) continue;
    const results = state.results.filter((result) => (result == null ? void 0 : result.child_id) === childId);
    const total = tally(results);
    const today = tally(results.filter((result) => since(result, startOfToday)));
    const week = tally(results.filter((result) => since(result, startOfWeek)));
    const attempts = results.filter((result) => result.correct === true && typeof result.attempts === "number").map((result) => result.attempts);
    const open = ((_a = state.challenges) != null ? _a : []).filter(
      (challenge) => (challenge == null ? void 0 : challenge.child_id) === childId && typeof challenge.challenge_id === "string" && !resolved.has(challenge.challenge_id)
    ).length;
    rows.push({
      childId,
      name: typeof child.name === "string" && child.name.trim() ? child.name.trim() : childId,
      today,
      week,
      total,
      rate: total.solved > 0 ? Math.round(100 * total.correct / total.solved) : void 0,
      attempts: attempts.length > 0 ? roundOne(average(attempts)) : void 0,
      open
    });
  }
  return { present: true, children: rows };
}
function tally(results) {
  return {
    solved: results.length,
    correct: results.filter((result) => result.correct === true).length
  };
}
function since(result, start) {
  if (typeof result.resolved_at !== "string" || !result.resolved_at) return false;
  const moment = new Date(result.resolved_at).getTime();
  return !Number.isNaN(moment) && moment >= start;
}
function average(values) {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}
function roundOne(value) {
  return Math.round(value * 10) / 10;
}

// src/card-config.ts
var FORM_LABELS = {
  child_entity: { de: "Kind", en: "Child" },
  child_id: { de: "Kind-ID", en: "Child id" },
  pin: { de: "PIN (optional)", en: "PIN (optional)" },
  title: { de: "Titel (optional)", en: "Title (optional)" },
  show_approvals: { de: "Freigaben anzeigen", en: "Show approvals" },
  show_statistics: { de: "Statistik anzeigen", en: "Show statistics" }
};
function configLabel(name, german) {
  const label = FORM_LABELS[name];
  return label ? german ? label.de : label.en : name;
}
function normalizeCardConfig(config) {
  if (!config || typeof config !== "object") {
    throw new Error(`${CARD_TYPE}: a configuration object is required`);
  }
  const raw = config;
  const nested = raw.config;
  const source = nested && typeof nested === "object" ? nested : raw;
  return {
    child_entity: optionalText(source.child_entity, "child_entity"),
    child_id: optionalText(source.child_id, "child_id"),
    pin: optionalText(source.pin, "pin"),
    title: optionalText(source.title, "title"),
    show_approvals: optionalBoolean(source.show_approvals, "show_approvals"),
    show_statistics: optionalBoolean(source.show_statistics, "show_statistics")
  };
}
function optionalText(value, name) {
  if (value === void 0 || value === null) return void 0;
  if (typeof value !== "string") {
    throw new Error(`${CARD_TYPE}: ${name} must be a string`);
  }
  const trimmed3 = value.trim();
  return trimmed3 || void 0;
}
function optionalBoolean(value, name) {
  if (value === void 0 || value === null) return false;
  if (typeof value !== "boolean") {
    throw new Error(`${CARD_TYPE}: ${name} must be a boolean`);
  }
  return value;
}
function configForm(german) {
  return {
    schema: [
      {
        name: "child_entity",
        required: true,
        selector: {
          entity: { filter: { integration: DOMAIN, domain: "sensor" } }
        }
      },
      { name: "pin", selector: { text: { type: "password" } } },
      { name: "title", selector: { text: {} } },
      {
        // The parent's waiting answers (AP62). The switch is off by default:
        // the card is the child's card, and the approvals are the parent's
        // opt-in.
        name: "show_approvals",
        selector: { boolean: {} }
      },
      // The learning statistics of every child (AP20), the parent's opt-in too.
      { name: "show_statistics", selector: { boolean: {} } }
    ],
    computeLabel: (schema) => configLabel(schema.name, german)
  };
}
function stubConfig(hass) {
  const entities = statusEntities(hass);
  return entities.length === 1 ? { child_entity: entities[0] } : {};
}
function pinKey(config) {
  const scope = (config == null ? void 0 : config.child_entity) || (config == null ? void 0 : config.child_id) || "unknown";
  return `lerntausch-pin-${scope}`;
}
function sameChild(before, after) {
  if (before.child_entity && after.child_entity) {
    return before.child_entity === after.child_entity;
  }
  if (before.child_id && after.child_id) {
    return before.child_id === after.child_id;
  }
  return before.child_entity === after.child_entity && before.child_id === after.child_id;
}

// src/card-i18n.ts
var CARD_CATEGORY = "selector";
var CARD_DOMAIN = "lerntausch";
var CARD_BLOCK = "card";
function cardKey(name) {
  return `component.${CARD_DOMAIN}.${CARD_CATEGORY}.${CARD_BLOCK}.options.${name}`;
}
var STRING_NAMES = {
  noChild: "no_child",
  noChallenge: "no_challenge",
  offer: "offer",
  submit: "submit",
  answer: "answer",
  correct: "correct",
  wrong: "wrong",
  locked: "locked",
  attempts: "attempts",
  due: "due",
  grade: "grade",
  schoolType: "school_type",
  pin: "pin",
  unlock: "unlock",
  wrongPin: "wrong_pin",
  error: "error",
  loading: "loading",
  approvals: "approvals",
  approve: "approve",
  deny: "deny",
  noApprovals: "no_approvals",
  approved: "approved",
  denied: "denied",
  statistics: "statistics",
  statChild: "stat_child",
  statToday: "stat_today",
  statWeek: "stat_week",
  statTotal: "stat_total",
  statRate: "stat_rate",
  statAttempts: "stat_attempts",
  statOpen: "stat_open",
  noStatistics: "no_statistics",
  statNote: "stat_note"
};
var PHASE_NAMES = {
  idle: "phases_idle",
  offered: "phases_offered",
  answered: "phases_answered",
  unlocked: "phases_unlocked",
  graded: "phases_graded",
  locked_out: "phases_locked_out",
  expired: "phases_expired"
};
async function loadCardStrings(hass) {
  const overrides = { strings: {}, phases: {} };
  const load = hass.loadBackendTranslation;
  if (!load) return overrides;
  let localize;
  try {
    localize = await load(CARD_CATEGORY, CARD_DOMAIN);
  } catch (e) {
    return overrides;
  }
  for (const [field, name] of Object.entries(STRING_NAMES)) {
    const value = localize(cardKey(name));
    if (value) overrides.strings[field] = value;
  }
  for (const [phase, name] of Object.entries(PHASE_NAMES)) {
    const value = localize(cardKey(name));
    if (value) overrides.phases[phase] = value;
  }
  return overrides;
}
var CardStrings = class {
  /** The strings of Home Assistant, once they have arrived. */
  get overrides() {
    return this._overrides;
  }
  /**
   * Load the strings of a language and report whether they have arrived.
   *
   * The card renders again when they have: the strings are part of the
   * markup, so the card has to show them as soon as they are there.
   */
  async load(hass, language) {
    if (this._language === language) return false;
    this._language = language;
    const overrides = await loadCardStrings(hass);
    if (this._language !== language) return false;
    this._overrides = overrides;
    return true;
  }
};

// src/card-pin.ts
function pinUnlocked(config) {
  if (!(config == null ? void 0 : config.pin)) return true;
  try {
    return window.sessionStorage.getItem(pinKey(config)) === "1";
  } catch (e) {
    return false;
  }
}
function rememberUnlock(config) {
  try {
    window.sessionStorage.setItem(pinKey(config), "1");
  } catch (e) {
  }
}

// src/card-state.ts
function resolveCardState(state, configuredChildId) {
  var _a;
  const viewer = trimmed2(state == null ? void 0 : state.viewer);
  const configured = trimmed2(configuredChildId);
  const childId = viewer != null ? viewer : configured;
  const role = viewer ? "child" : Array.isArray(state == null ? void 0 : state.children) ? "parent" : "unknown";
  const childExists = childId !== void 0 && ((_a = state == null ? void 0 : state.children) != null ? _a : []).some((child) => (child == null ? void 0 : child.child_id) === childId);
  const canOffer = role === "parent" && childExists;
  let challenge;
  if (role === "child") {
    challenge = openChallengeFromChildView(state == null ? void 0 : state.open_challenges);
  } else if (role === "parent" && childExists && childId !== void 0 && state) {
    challenge = openChallengeFromParentView(state, childId);
  }
  const status = childStatusFrom(state, role, childId);
  return { childId, role, canOffer, challenge, status };
}
function childStatusFrom(state, role, childId) {
  var _a;
  if (role === "child") {
    return statusFromChildView(state == null ? void 0 : state.status);
  }
  if (role !== "parent" || childId === void 0) return void 0;
  const child = ((_a = state == null ? void 0 : state.children) != null ? _a : []).find((one) => (one == null ? void 0 : one.child_id) === childId);
  if (!child) return void 0;
  return {
    name: trimmed2(child.name),
    grade: typeof child.grade === "number" ? child.grade : void 0,
    schoolType: trimmed2(child.school_type),
    lockedUntil: typeof child.locked_until === "string" ? child.locked_until : null
  };
}
function statusFromChildView(status) {
  if (!status) return void 0;
  return {
    name: trimmed2(status.child_name),
    grade: typeof status.grade === "number" ? status.grade : void 0,
    schoolType: trimmed2(status.school_type),
    lockedUntil: typeof status.locked_until === "string" ? status.locked_until : null
  };
}
function openChallengeFromChildView(open) {
  const usable = (open != null ? open : []).filter((item) => Boolean(item == null ? void 0 : item.challenge_id));
  const newest = usable[usable.length - 1];
  if (!newest) return void 0;
  return {
    id: String(newest.challenge_id),
    kind: newest.kind,
    question: String(newest.question || ""),
    // The alternatives of a multiple-choice task travel with the question
    // (AP35) -- without the key that names the right one, so the child still
    // has to choose.
    options: Array.isArray(newest.options) ? newest.options.filter((option3) => typeof option3 === "string") : void 0,
    image: taskImage(newest.image)
  };
}
function openChallengeFromParentView(state, childId) {
  var _a, _b, _c, _d;
  const resolved = new Set(
    ((_a = state.results) != null ? _a : []).filter((result) => !result.child_id || result.child_id === childId).map((result) => result.challenge_id).filter(Boolean)
  );
  const usable = ((_b = state.challenges) != null ? _b : []).filter(
    (item) => isOpenFor(item, childId) && !resolved.has(item.challenge_id)
  );
  const newest = usable[usable.length - 1];
  if (!newest) return void 0;
  const payload = ((_c = newest.task) == null ? void 0 : _c.payload) || {};
  return {
    id: String(newest.challenge_id),
    kind: (_d = newest.task) == null ? void 0 : _d.kind,
    question: typeof payload.question === "string" ? payload.question : "",
    options: Array.isArray(payload.options) ? payload.options.filter((option3) => typeof option3 === "string") : void 0,
    image: taskImage(payload.image),
    attempts: newest.attempts_used,
    maxAttempts: newest.max_attempts
  };
}
function isOpenFor(challenge, childId) {
  return (challenge == null ? void 0 : challenge.child_id) === childId && typeof challenge.challenge_id === "string" && challenge.challenge_id.length > 0;
}
function trimmed2(value) {
  return typeof value === "string" && value.trim() ? value.trim() : void 0;
}
function taskImage(value) {
  if (typeof value !== "string") return void 0;
  const text2 = value.trim();
  return /^(\/(?!\/)|https:\/\/)/.test(text2) ? text2 : void 0;
}

// src/card-style.ts
var STYLE = `
  ha-card { overflow: hidden; }
  .lt { padding: 16px; display: flex; flex-direction: column; gap: 12px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .who { display: flex; align-items: baseline; gap: 8px; min-width: 0; }
  .name { font-size: 1.2rem; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .grade { color: var(--secondary-text-color); font-size: 0.9rem; }
  .school { color: var(--secondary-text-color); font-size: 0.9rem; }
  .badge { font-size: 0.8rem; padding: 2px 8px; border-radius: 12px; background: var(--secondary-background-color); color: var(--primary-text-color); white-space: nowrap; }
  .badge.bad { background: var(--error-color); color: var(--text-primary-color); }
  .meta { display: flex; flex-wrap: wrap; gap: 12px; color: var(--secondary-text-color); font-size: 0.9rem; }
  .question { font-size: 1.35rem; font-weight: 500; margin: 4px 0; }
  .options { display: flex; flex-direction: column; gap: 8px; }
  .options button { text-align: left; }
  form { display: flex; gap: 8px; }
  input { flex: 1; min-width: 0; min-height: 44px; padding: 10px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font-size: 1rem; }
  /* Touch targets: WCAG 2.5.8 asks for 44px, the buttons were 38px (AP50). */
  button { min-height: 44px; min-width: 44px; padding: 10px 14px; border-radius: 8px; border: 1px solid var(--primary-color); background: var(--primary-color); color: var(--text-primary-color); font-size: 1rem; cursor: pointer; }
  button.secondary { background: transparent; color: var(--primary-color); }
  button:disabled { opacity: 0.6; cursor: default; }
  .verdict.ok { color: var(--success-color, #2e7d32); font-weight: 600; }
  .verdict.no { color: var(--error-color); font-weight: 600; }
  .decision { font-weight: 600; }
  .approvals { display: flex; flex-direction: column; gap: 12px; border-top: 1px solid var(--divider-color); padding-top: 12px; }
  .approvals-head { font-weight: 600; }
  .approval-group { display: flex; flex-direction: column; gap: 8px; }
  .approval-child { font-weight: 600; }
  .approval { display: flex; flex-direction: column; gap: 6px; }
  .approval-question { font-size: 1.05rem; }
  .approval-meta { display: flex; flex-wrap: wrap; gap: 12px; color: var(--secondary-text-color); font-size: 0.9rem; }
  .approval-actions { display: flex; gap: 8px; }
  .locked, .error { color: var(--error-color); font-size: 0.95rem; }
  .muted { color: var(--secondary-text-color); }
  .stats { display: flex; flex-direction: column; gap: 8px; border-top: 1px solid var(--divider-color); padding-top: 12px; }
  .stats-head { font-weight: 600; }
  .stats table { width: 100%; border-collapse: collapse; font-size: 0.95rem; font-variant-numeric: tabular-nums; }
  .stats th, .stats td { padding: 4px 6px; text-align: right; white-space: nowrap; }
  .stats th:first-child, .stats td:first-child { text-align: left; white-space: normal; }
  .stats thead th { color: var(--secondary-text-color); font-weight: 500; font-size: 0.85rem; border-bottom: 1px solid var(--divider-color); }
  .stats-note { color: var(--secondary-text-color); font-size: 0.85rem; }
`;

// src/card-approvals-view.ts
function renderApprovals(state) {
  const approvals = state.approvals;
  if (!approvals || !approvals.present) return "";
  const groups = approvals.groups.map((group) => renderGroup(group, state)).join("");
  const empty = groups ? "" : `<div class="muted">${escapeHtml(state.strings.noApprovals)}</div>`;
  const outcome = state.outcome ? `<div class="decision" role="status" aria-live="polite">${escapeHtml(
    state.outcome
  )}</div>` : "";
  return `<div class="approvals">
      <div class="approvals-head">${escapeHtml(state.strings.approvals)}</div>
      ${groups}${empty}${outcome}
    </div>`;
}
function renderGroup(group, state) {
  const name = group.childName || group.childId;
  const entries = group.entries.map((entry) => renderEntry(entry, state)).join("");
  return `<div class="approval-group">
      <div class="approval-child">${escapeHtml(name)}</div>
      ${entries}
    </div>`;
}
function renderEntry(entry, state) {
  const { strings, busy } = state;
  const meta = [`${strings.answer}: ${entry.answer}`];
  if (entry.attempts !== void 0) meta.push(`${strings.attempts} ${entry.attempts}`);
  if (entry.resolvedAt) meta.push(formatTime(entry.resolvedAt, state.language));
  const disabled = busy ? "disabled" : "";
  const challenge = escapeHtml(entry.challengeId);
  const approve = escapeHtml(`${strings.approve}: ${entry.question}`);
  const deny = escapeHtml(`${strings.deny}: ${entry.question}`);
  return `<div class="approval">
      <div class="approval-question">${escapeHtml(entry.question)}</div>
      <div class="approval-meta">${meta.map((item) => `<span>${escapeHtml(item)}</span>`).join("")}</div>
      <div class="approval-actions">
        <button data-action="approve" data-challenge="${challenge}" aria-label="${approve}" ${disabled}>${escapeHtml(
    strings.approve
  )}</button>
        <button class="secondary" data-action="deny" data-challenge="${challenge}" aria-label="${deny}" ${disabled}>${escapeHtml(
    strings.deny
  )}</button>
      </div>
    </div>`;
}

// src/card-statistics-view.ts
function renderStatistics(statistics, strings, language) {
  if (!statistics || !statistics.present) return "";
  const head = `<div class="stats-head">${escapeHtml(strings.statistics)}</div>`;
  const withResults = statistics.children.some((row) => row.total.solved > 0 || row.open > 0);
  if (!withResults) {
    return `<div class="stats">${head}<div class="muted">${escapeHtml(
      strings.noStatistics
    )}</div></div>`;
  }
  const columns = [
    strings.statChild,
    strings.statToday,
    strings.statWeek,
    strings.statTotal,
    strings.statRate,
    strings.statAttempts,
    strings.statOpen
  ].map((label) => `<th scope="col">${escapeHtml(label)}</th>`).join("");
  const rows = statistics.children.map((row) => renderRow(row, language)).join("");
  return `<div class="stats">
      ${head}
      <table>
        <thead><tr>${columns}</tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <div class="stats-note">${escapeHtml(strings.statNote)}</div>
    </div>`;
}
function renderRow(row, language) {
  const cells = [
    tallyText(row.today),
    tallyText(row.week),
    tallyText(row.total),
    row.rate === void 0 ? "\u2013" : `${row.rate} %`,
    row.attempts === void 0 ? "\u2013" : formatNumber(row.attempts, language),
    String(row.open)
  ].map((cell) => `<td>${escapeHtml(cell)}</td>`).join("");
  return `<tr><th scope="row">${escapeHtml(row.name)}</th>${cells}</tr>`;
}
function tallyText(tally2) {
  return tally2.solved > 0 ? `${tally2.correct}/${tally2.solved}` : "\u2013";
}
function formatNumber(value, language) {
  try {
    return value.toLocaleString(language, { maximumFractionDigits: 1 });
  } catch (e) {
    return String(value);
  }
}

// src/card-school.ts
var SCHOOL_TYPE_LABELS = {
  mittelschule: { de: "Mittelschule", en: "Secondary school" },
  realschule: { de: "Realschule", en: "Realschule" },
  gymnasium: { de: "Gymnasium", en: "Gymnasium" }
};
function schoolTypeLabel(key, language) {
  const label = SCHOOL_TYPE_LABELS[key];
  if (label === void 0) return key;
  return (language || "en").toLowerCase().startsWith("de") ? label.de : label.en;
}

// src/card-view.ts
function renderBody(view) {
  var _a;
  const { strings, challenge, busy } = view;
  if (!view.unlocked) {
    return `
      <form data-form="pin">
        <input data-input="pin" type="password" inputmode="numeric" autocomplete="off"
          aria-label="${escapeHtml(strings.pin)}" placeholder="${escapeHtml(strings.pin)}" />
        <button type="submit">${escapeHtml(strings.unlock)}</button>
      </form>`;
  }
  if (!challenge) {
    let body2 = `<div class="muted">${escapeHtml(strings.noChallenge)}</div>`;
    if (view.canOffer) {
      body2 += `<button data-action="offer" ${busy ? "disabled" : ""}>${escapeHtml(strings.offer)}</button>`;
    }
    return body2;
  }
  let body = challenge.image ? `<img class="task-image" src="${escapeHtml(challenge.image)}" alt=""
        style="display:block;max-width:100%;max-height:240px;margin:0 auto 8px;border-radius:8px" />` : "";
  body += `<div class="question">${escapeHtml(challenge.question)}</div>`;
  if ((_a = challenge.options) == null ? void 0 : _a.length) {
    const buttons = challenge.options.map(
      (option3) => `<button class="secondary" data-answer="${escapeHtml(option3)}" ${busy ? "disabled" : ""}>${escapeHtml(option3)}</button>`
    ).join("");
    return body + `<div class="options">${buttons}</div>`;
  }
  body += `
    <form data-form="answer">
      <input data-input="answer" inputmode="numeric" autocomplete="off"
        aria-label="${escapeHtml(strings.answer)}" placeholder="${escapeHtml(strings.answer)}"
        value="${escapeHtml(view.draft)}" ${busy ? "disabled" : ""} />
      <button type="submit" ${busy ? "disabled" : ""}>${escapeHtml(strings.submit)}</button>
    </form>`;
  return body;
}
function renderKey(view) {
  return JSON.stringify({
    status: view.status,
    challenge: view.challenge,
    verdict: view.verdict,
    error: view.error,
    unlocked: view.unlocked,
    canOffer: view.canOffer,
    busy: view.busy,
    title: view.title,
    childId: view.childId,
    approvals: view.approvals,
    decision: view.decision,
    statistics: view.statistics
  });
}
function renderCard(view) {
  const { strings, status } = view;
  const name = (status == null ? void 0 : status.name) || view.title || view.childId;
  const phase = (status == null ? void 0 : status.phase) ? strings.phases[status.phase] || status.phase : "";
  const meta = [];
  if (typeof (status == null ? void 0 : status.attempts) === "number" && typeof (status == null ? void 0 : status.maxAttempts) === "number") {
    meta.push(`${strings.attempts} ${status.attempts}/${status.maxAttempts}`);
  }
  if (status == null ? void 0 : status.dueAt) meta.push(`${strings.due} ${formatTime(status.dueAt, view.language)}`);
  const verdict = view.verdict === void 0 ? "" : `<div class="verdict ${view.verdict ? "ok" : "no"}" role="status" aria-live="polite">${escapeHtml(
    view.verdict ? strings.correct : strings.wrong
  )}</div>`;
  const locked = (status == null ? void 0 : status.locked) && status.lockedUntil ? `<div class="locked">${escapeHtml(strings.locked)} ${escapeHtml(
    formatTime(status.lockedUntil, view.language)
  )}</div>` : "";
  const error = view.error ? `<div class="error">${escapeHtml(strings.error)}: ${escapeHtml(view.error)}</div>` : "";
  const grade = (status == null ? void 0 : status.grade) !== void 0 ? `<span class="grade">${escapeHtml(strings.grade)} ${status.grade}</span>` : "";
  const school = (status == null ? void 0 : status.schoolType) !== void 0 ? `<span class="school">${escapeHtml(strings.schoolType)} ${escapeHtml(
    schoolTypeLabel(status.schoolType, view.language)
  )}</span>` : "";
  const approvals = view.unlocked ? renderApprovals({
    approvals: view.approvals,
    strings,
    busy: view.busy,
    outcome: view.decision,
    language: view.language
  }) : "";
  const statistics = view.unlocked ? renderStatistics(view.statistics, strings, view.language) : "";
  return `<style>${STYLE}</style>
    <ha-card>
      <div class="lt">
        <div class="head">
          <div class="who">
            <span class="name">${escapeHtml(name || strings.noChild)}</span>
            ${grade}
            ${school}
          </div>
          <span class="badge ${(status == null ? void 0 : status.locked) ? "bad" : ""}">${escapeHtml(phase)}</span>
        </div>
        ${meta.length ? `<div class="meta">${meta.map(escapeHtml).join("")}</div>` : ""}
        ${locked}
        ${renderBody(view)}
        ${approvals}
        ${statistics}
        ${verdict}
        ${error}
      </div>
    </ha-card>`;
}

// src/card-render.ts
function renderInto(root, view) {
  var _a, _b, _c, _d;
  const focused = root.activeElement;
  const keepFocus = ((_a = focused == null ? void 0 : focused.dataset) == null ? void 0 : _a.input) === "answer";
  const selection = keepFocus ? [(_b = focused == null ? void 0 : focused.selectionStart) != null ? _b : null, (_c = focused == null ? void 0 : focused.selectionEnd) != null ? _c : null] : void 0;
  root.innerHTML = renderCard(view);
  const input = (_d = root.querySelector) == null ? void 0 : _d.call(root, '[data-input="answer"]');
  if (!input) return;
  if (input.value !== view.draft) input.value = view.draft;
  if (keepFocus) {
    input.focus();
    if (selection && selection[0] !== null && selection[1] !== null) {
      input.setSelectionRange(selection[0], selection[1]);
    }
  }
}

// src/lerntausch-cards.ts
var MODULE_VERSION = "0.13.0";
var LernTauschCardsCard = class extends HTMLElement {
  constructor() {
    super();
    /** The child the card speaks for, with the status it shows (AP48). */
    this._child = new ChildBinding();
    this._unlocked = true;
    this._canOffer = false;
    this._draft = "";
    this._busy = false;
    this._subscribing = false;
    this._refreshing = false;
    this._renderKey = "";
    /**
     * The strings of Home Assistant (AP52).
     *
     * They arrive asynchronously: until they are there the card shows its
     * built-in fallback.
     */
    this._strings = new CardStrings();
    const root = this.attachShadow({ mode: "open" });
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("submit", (event) => this._onSubmit(event));
    root.addEventListener("input", (event) => {
      var _a;
      const target2 = event.target;
      if (((_a = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _a.input) === "answer") this._draft = target2.value;
    });
  }
  static getStubConfig(hass) {
    return stubConfig(hass);
  }
  static getConfigForm() {
    const german = (navigator.language || "en").toLowerCase().startsWith("de");
    return configForm(german);
  }
  setConfig(config) {
    const normalized = normalizeCardConfig(config);
    const previous = this._config;
    this._config = normalized;
    this._unlocked = pinUnlocked(normalized);
    this._error = void 0;
    if (previous && !sameChild(previous, normalized)) {
      this._challenge = void 0;
      this._verdict = void 0;
    }
    this._renderKey = "";
    if (this._hass) {
      this._resolveChild();
      this._render();
      if (!this._unsub && !this._subscribing) void this._start();
    }
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (!this._config) return;
    this._resolveChild();
    void this._loadStrings();
    if (first) {
      void this._start();
    } else {
      this._child.updateFromEntities(this._hass);
      this._render();
    }
  }
  connectedCallback() {
    if (this._hass && !this._unsub && !this._subscribing) void this._start();
  }
  disconnectedCallback() {
    var _a;
    if (this._refreshTimer) {
      window.clearTimeout(this._refreshTimer);
      this._refreshTimer = void 0;
    }
    (_a = this._unsub) == null ? void 0 : _a.call(this);
    this._unsub = void 0;
  }
  _language() {
    var _a;
    return ((_a = this._hass) == null ? void 0 : _a.language) || navigator.language;
  }
  /**
   * Load the strings of the card from Home Assistant (AP52).
   *
   * The load is **asynchronous**: the card keeps its built-in fallback until
   * the translations have arrived, and renders again once they are there.
   * A load that fails leaves the fallback in place -- a card in English is
   * better than a card in nothing.
   */
  async _loadStrings() {
    const hass = this._hass;
    if (!hass) return;
    if (!await this._strings.load(hass, this._language() || "en")) return;
    this._renderKey = "";
    this._render();
  }
  /**
   * Find the child the card speaks for and name it in the configuration.
   *
   * The resolution itself lives in `card-binding.ts`; what is left here is the
   * writing back into the configuration, because that is a DOM event.
   */
  _resolveChild() {
    const childId = this._child.resolve(this._config, this._state, this._hass);
    if (childId) this._publishChildId(childId);
  }
  /**
   * Write the resolved child id back into the configuration.
   *
   * The visual editor listens for `config-changed` and stores the new
   * configuration, so the card ends up naming the child it shows -- and a
   * dashboard that is only read keeps its configuration untouched.
   */
  _publishChildId(childId) {
    if (!this._config || this._config.child_id === childId) return;
    const config = __spreadProps(__spreadValues({}, this._config), { child_id: childId });
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config },
        bubbles: true,
        composed: true
      })
    );
  }
  async _start() {
    if (!pinUnlocked(this._config)) return;
    await this._subscribe();
    await this._refresh();
  }
  async _subscribe() {
    var _a;
    if (this._unsub || this._subscribing || !((_a = this._hass) == null ? void 0 : _a.connection)) return;
    this._subscribing = true;
    try {
      this._unsub = await this._hass.connection.subscribeMessage(
        (message) => this._onEvent(message),
        { type: "lerntausch/subscribe_state" }
      );
    } catch (error) {
      this._fail(error);
    } finally {
      this._subscribing = false;
    }
  }
  _onEvent(message) {
    var _a;
    if (!message || message.type !== "lerntausch/state") return;
    if (this._child.childId && message.child_id && message.child_id !== this._child.childId) {
      return;
    }
    if (message.event === "graded" && message.challenge_id && message.challenge_id === ((_a = this._challenge) == null ? void 0 : _a.id)) {
      this._verdict = message.correct === true;
    }
    this._scheduleRefresh();
  }
  _scheduleRefresh() {
    if (this._refreshTimer) return;
    this._refreshTimer = window.setTimeout(() => {
      this._refreshTimer = void 0;
      void this._refresh();
    }, 120);
  }
  async _refresh() {
    if (!this._hass || this._refreshing) return;
    this._refreshing = true;
    try {
      const state = await this._hass.callWS({ type: "lerntausch/get_state" });
      this._applyState(state);
      this._error = void 0;
    } catch (error) {
      this._fail(error);
    } finally {
      this._refreshing = false;
    }
    this._render();
  }
  _applyState(state) {
    var _a, _b;
    if (!state) return;
    this._state = state;
    this._resolveChild();
    const resolved = resolveCardState(state, this._child.childId);
    this._canOffer = resolved.canOffer;
    if (resolved.childId && resolved.childId !== this._child.childId) {
      this._child.adopt(resolved.childId, void 0, this._hass);
    }
    this._child.applyPersonStatus(resolved.status);
    this._child.updateFromEntities(this._hass);
    this._approvals = resolveApprovals(state);
    const previous = (_a = this._challenge) == null ? void 0 : _a.id;
    this._challenge = resolved.challenge;
    if (previous && ((_b = this._challenge) == null ? void 0 : _b.id) !== previous) {
      this._draft = "";
      if (this._challenge) this._verdict = void 0;
    }
  }
  _fail(error) {
    this._error = errorMessage(error);
    this._render();
  }
  /**
   * Render the card.
   *
   * The render **key** does not contain the draft (AP50): a render that
   * replaces the answer field would throw away the cursor position and the
   * focus of the child who is typing. When a render does happen, the field is
   * handed its value and its focus back.
   */
  _render() {
    var _a, _b, _c, _d;
    const root = this.shadowRoot;
    if (!root) return;
    const view = {
      strings: stringsFor(this._language(), this._strings.overrides),
      status: this._child.status,
      challenge: this._challenge,
      title: (_a = this._config) == null ? void 0 : _a.title,
      childId: this._child.childId,
      unlocked: !((_b = this._config) == null ? void 0 : _b.pin) || this._unlocked,
      canOffer: this._canOffer,
      verdict: this._verdict,
      error: this._error,
      busy: this._busy,
      draft: this._draft,
      language: this._language(),
      // The approvals are the parent's opt-in (AP62): without the switch the
      // card says nothing about them.
      approvals: ((_c = this._config) == null ? void 0 : _c.show_approvals) ? this._approvals : void 0,
      decision: this._decision,
      // The statistics are the parent's opt-in too (AP20).
      statistics: ((_d = this._config) == null ? void 0 : _d.show_statistics) ? resolveStatistics(this._state, /* @__PURE__ */ new Date()) : void 0
    };
    const key = renderKey(view);
    if (key === this._renderKey) return;
    this._renderKey = key;
    renderInto(root, view);
  }
  _onClick(event) {
    var _a;
    const target2 = event.target;
    if (!target2) return;
    const element = target2.closest("[data-action]");
    const action = element == null ? void 0 : element.dataset.action;
    if (action === "offer") {
      void this._offer();
      return;
    }
    if (action === "approve" || action === "deny") {
      const challengeId = element == null ? void 0 : element.dataset.challenge;
      if (challengeId) void this._decide(challengeId, action === "approve");
      return;
    }
    const answer = (_a = target2.closest("[data-answer]")) == null ? void 0 : _a.dataset.answer;
    if (answer !== void 0) void this._submit(answer);
  }
  _onSubmit(event) {
    event.preventDefault();
    const form = event.target;
    if (!form) return;
    if (form.dataset.form === "answer") {
      void this._submit(this._draft);
    } else if (form.dataset.form === "pin") {
      const input = form.querySelector('[data-input="pin"]');
      this._unlock((input == null ? void 0 : input.value) || "");
    }
  }
  _unlock(pin) {
    var _a;
    if (!((_a = this._config) == null ? void 0 : _a.pin) || pin !== this._config.pin) {
      this._error = stringsFor(this._language(), this._strings.overrides).wrongPin;
      this._render();
      return;
    }
    this._unlocked = true;
    this._error = void 0;
    rememberUnlock(this._config);
    void this._start();
    this._render();
  }
  async _offer() {
    if (!this._hass || !this._child.childId || this._busy) return;
    this._busy = true;
    this._error = void 0;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/offer_challenge",
        child_id: this._child.childId
      });
      this._verdict = void 0;
      this._draft = "";
    } catch (error) {
      this._fail(error);
    } finally {
      this._busy = false;
      this._render();
      this._scheduleRefresh();
    }
  }
  async _submit(answer) {
    if (!this._hass || !this._challenge || this._busy) return;
    const trimmed3 = answer.trim();
    if (!trimmed3) return;
    this._busy = true;
    this._error = void 0;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/submit_answer",
        challenge_id: this._challenge.id,
        answer: trimmed3
      });
      this._draft = "";
    } catch (error) {
      this._fail(error);
    } finally {
      this._busy = false;
      this._render();
      this._scheduleRefresh();
    }
  }
  /**
   * Decide about a waiting answer (AP62).
   *
   * The two commands are the ones the backend already knows -- the card adds
   * no state transition of its own. While the decision runs the card is busy
   * (the buttons are disabled), the outcome is announced, and the state is
   * read again so the decided answer leaves the list.
   */
  async _decide(challengeId, approve) {
    if (!this._hass || this._busy) return;
    this._busy = true;
    this._error = void 0;
    this._decision = void 0;
    this._render();
    try {
      await this._hass.callWS({
        type: approve ? "lerntausch/approve_answer" : "lerntausch/deny_answer",
        challenge_id: challengeId
      });
      const strings = stringsFor(this._language(), this._strings.overrides);
      this._decision = approve ? strings.approved : strings.denied;
    } catch (error) {
      this._fail(error);
    } finally {
      this._busy = false;
      this._render();
      this._scheduleRefresh();
    }
  }
};

// src/card-feature.ts
var FEATURE_TYPE = "lerntausch-progress";
function isProgressEntity(state) {
  var _a;
  return typeof ((_a = state == null ? void 0 : state.attributes) == null ? void 0 : _a.phase) === "string";
}
function isProgressSupported(hass, context) {
  const entityId = context == null ? void 0 : context.entity_id;
  if (!hass || !entityId) return false;
  return isProgressEntity(hass.states[entityId]);
}
function progressFacts(state) {
  if (!isProgressEntity(state)) return void 0;
  const attributes = (state == null ? void 0 : state.attributes) || {};
  const attempts = attributes.attempts_used;
  const maxAttempts = attributes.max_attempts;
  const dueAt = attributes.challenge_due_at;
  return {
    phase: String(attributes.phase),
    attempts: typeof attempts === "number" ? attempts : void 0,
    maxAttempts: typeof maxAttempts === "number" ? maxAttempts : void 0,
    dueAt: typeof dueAt === "string" ? dueAt : void 0
  };
}
function progressKey(facts, language) {
  var _a, _b, _c;
  if (!facts) return "";
  return [
    facts.phase,
    (_a = facts.attempts) != null ? _a : "",
    (_b = facts.maxAttempts) != null ? _b : "",
    (_c = facts.dueAt) != null ? _c : "",
    language != null ? language : ""
  ].join("|");
}
function renderProgress(facts, strings, language) {
  const phase = strings.phases[facts.phase] || facts.phase;
  const parts = [`<span class="phase">${escapeHtml(phase)}</span>`];
  if (typeof facts.attempts === "number" && typeof facts.maxAttempts === "number") {
    parts.push(
      `<span>${escapeHtml(strings.attempts)} ${facts.attempts}/${facts.maxAttempts}</span>`
    );
  }
  if (facts.dueAt) {
    parts.push(
      `<span>${escapeHtml(strings.due)} ${escapeHtml(formatTime(facts.dueAt, language))}</span>`
    );
  }
  return [
    "<style>",
    ":host{display:block}",
    ".row{display:flex;gap:12px;align-items:center;justify-content:center;",
    "min-height:var(--feature-height,42px);font-size:14px;color:var(--primary-text-color)}",
    ".phase{font-weight:600}",
    "</style>",
    `<div class="row">${parts.join("")}</div>`
  ].join("");
}
var LernTauschProgressFeature = class extends HTMLElement {
  constructor() {
    super();
    this._renderKey = "";
    this._strings = new CardStrings();
    this.attachShadow({ mode: "open" });
  }
  setConfig(config) {
    if (!config || typeof config !== "object") {
      throw new Error("Invalid configuration");
    }
    this._config = config;
    this._render();
  }
  set hass(hass) {
    this._hass = hass;
    void this._loadStrings();
    this._render();
  }
  set context(context) {
    this._context = context;
    this._render();
  }
  _language() {
    var _a;
    const browser = typeof navigator === "undefined" ? void 0 : navigator.language;
    return ((_a = this._hass) == null ? void 0 : _a.language) || browser || "en";
  }
  async _loadStrings() {
    const hass = this._hass;
    if (!hass) return;
    if (!await this._strings.load(hass, this._language())) return;
    this._renderKey = "";
    this._render();
  }
  _render() {
    var _a;
    const root = this.shadowRoot;
    if (!root) return;
    const entityId = (_a = this._context) == null ? void 0 : _a.entity_id;
    const state = entityId && this._hass ? this._hass.states[entityId] : void 0;
    const facts = progressFacts(state);
    const key = progressKey(facts, this._language());
    if (key === this._renderKey) return;
    this._renderKey = key;
    if (!this._config || !facts) {
      root.innerHTML = "";
      return;
    }
    const strings = stringsFor(this._language(), this._strings.overrides);
    root.innerHTML = renderProgress(facts, strings, this._language());
  }
};

// src/panel-model.ts
var PANEL_TYPE = "lerntausch-panel";
function text(value) {
  if (typeof value !== "string") return "";
  return value.trim();
}
function optionalNumber(value) {
  if (typeof value !== "number" || Number.isNaN(value)) return void 0;
  return value;
}
function list(value) {
  return Array.isArray(value) ? value : [];
}
function childRow(child) {
  const id = text(child.child_id);
  return {
    id,
    name: text(child.name) || id,
    account: text(child.ha_user_id),
    grade: optionalNumber(child.grade),
    birthYear: optionalNumber(child.birth_year),
    schoolType: text(child.school_type) || void 0
  };
}
function taskRow(task, privileges) {
  var _a;
  const id = text(task.task_id);
  return {
    id,
    question: text(task.question),
    kind: text(task.kind),
    grade: optionalNumber(task.grade),
    subject: text(task.subject),
    tags: list(task.tags).map((tag) => text(tag)).filter((tag) => tag !== ""),
    lang: text(task.lang),
    image: text(task.image),
    privileges: (_a = privileges.get(id)) != null ? _a : []
  };
}
function ruleRow(rule, questions) {
  const ids = Array.isArray(rule.task_ids) ? rule.task_ids : [];
  return {
    id: text(rule.rule_id),
    privilege: text(rule.privilege),
    tasks: ids.map((id) => {
      var _a;
      return (_a = questions.get(text(id))) != null ? _a : text(id);
    }),
    maxAttempts: optionalNumber(rule.max_attempts),
    expiryMinutes: optionalNumber(rule.expiry_minutes),
    lockoutMinutes: optionalNumber(rule.lockout_minutes),
    requiresApproval: rule.require_approval === true
  };
}
function rewardRow(reward) {
  return {
    privilege: text(reward.privilege),
    entity: text(reward.entity_id),
    action: text(reward.action),
    value: text(reward.value),
    revert: text(reward.revert_action)
  };
}
function linkRow(link) {
  const cost = optionalNumber(link.cost_override);
  return {
    child: text(link.child_id),
    privilege: text(link.privilege),
    user: text(link.user_name),
    reward: text(link.reward_name),
    approver: text(link.approver_name),
    cost: cost === void 0 ? "" : String(cost),
    bonus: text(link.bonus_name)
  };
}
function choreopsRewardRow(reward) {
  const cost = optionalNumber(reward.cost_override);
  return {
    privilege: text(reward.privilege),
    reward: text(reward.reward_name),
    cost: cost === void 0 ? "" : String(cost)
  };
}
function parentRow(parent) {
  return {
    account: text(parent.ha_user_id),
    notify: text(parent.notify_service),
    notifyEnabled: parent.notify_enabled === true,
    ownView: parent.own_view === true
  };
}
function resolvePanel(document2) {
  var _a;
  const children = list(document2 == null ? void 0 : document2.children);
  const tasks = list(document2 == null ? void 0 : document2.tasks);
  const rules = list(document2 == null ? void 0 : document2.rules);
  const questions = /* @__PURE__ */ new Map();
  for (const task of tasks) {
    const id = text(task.task_id);
    if (id) questions.set(id, text(task.question));
  }
  const privileges = /* @__PURE__ */ new Map();
  for (const rule of rules) {
    const privilege = text(rule.privilege);
    for (const id of list(rule.task_ids)) {
      const key = text(id);
      const known = (_a = privileges.get(key)) != null ? _a : [];
      if (privilege && !known.includes(privilege)) known.push(privilege);
      privileges.set(key, known);
    }
  }
  const issues = list(document2 == null ? void 0 : document2.repair_issues);
  return {
    // The command is parent-only, so a document that carries no key at all is
    // not a parent's document: the panel says so instead of showing nothing.
    isParent: document2 !== void 0 && document2 !== null,
    children: children.map(childRow),
    tasks: tasks.map((task) => taskRow(task, privileges)),
    rules: rules.map((rule) => ruleRow(rule, questions)),
    rewards: list(document2 == null ? void 0 : document2.rewards).map(rewardRow),
    choreopsLinks: list(document2 == null ? void 0 : document2.choreops_links).map(linkRow),
    choreopsRewards: list(document2 == null ? void 0 : document2.choreops_rewards).map(
      choreopsRewardRow
    ),
    parents: list(document2 == null ? void 0 : document2.parents).map(parentRow),
    approvers: list(document2 == null ? void 0 : document2.approvers).map((id) => text(id)).filter((id) => id !== ""),
    repairIssues: issues.map((issue) => text(issue)).filter((issue) => issue !== "")
  };
}

// src/panel-strings-tasks.ts
var TASK_TOOLS_DE = {
  language: "Sprache",
  allLanguages: "Alle Sprachen",
  noLanguage: "Ohne Sprache",
  image: "Bild",
  imageAdd: "Bild hochladen",
  imageRemove: "Bild entfernen",
  imageTooLarge: "Das Bild ist gr\xF6\xDFer als 2 MB. Bitte ein kleineres Bild w\xE4hlen.",
  generate: "Aufgaben mit KI generieren",
  generateHint: "Eine KI-Aufgaben-Entit\xE4t von Home Assistant (z. B. Ollama) schreibt Vorschl\xE4ge. Jeder Vorschlag wird wie beim Import gepr\xFCft: genau eine eindeutige L\xF6sung. Erst \u201E\xDCbernehmen\u201C speichert.",
  generateEntity: "KI-Entit\xE4t",
  generateDefault: "Standard von Home Assistant",
  generateNoEntity: "Keine KI-Aufgaben-Entit\xE4t gefunden. Richte unter Einstellungen \u2192 Ger\xE4te & Dienste eine ein, z. B. Ollama, und f\xFCge dort einen \u201EAI Task\u201C hinzu.",
  generateCount: "Anzahl",
  generateKinds: "Aufgabenarten",
  generatePrompt: "Wunsch an die KI",
  generatePromptPlaceholder: "z. B. Bayern, Bruchrechnung, Kapitel 4 im Buch",
  generateRun: "Generieren",
  generateBusy: "Die KI schreibt \u2026 Mit einem lokalen Modell kann das einige Minuten dauern.",
  generatePreview: "%count% gepr\xFCfte Vorschl\xE4ge",
  generateProblems: "%count% Vorschl\xE4ge wurden verworfen:",
  generateAccept: "\xDCbernehmen",
  generateAgain: "Neu generieren",
  generateDiscard: "Verwerfen",
  generateAccepted: "%count% Aufgaben \xFCbernommen.",
  generateEmpty: "Die KI hat keine brauchbare Aufgabe geliefert. Versuche es erneut oder \xE4ndere den Wunsch.",
  solution: "L\xF6sung",
  kindCloze: "L\xFCckentext"
};
var TASK_TOOLS_EN = {
  language: "Language",
  allLanguages: "All languages",
  noLanguage: "No language",
  image: "Picture",
  imageAdd: "Upload picture",
  imageRemove: "Remove picture",
  imageTooLarge: "The picture is larger than 2 MB. Please choose a smaller one.",
  generate: "Generate tasks with AI",
  generateHint: "An AI Task entity of Home Assistant (for example Ollama) writes suggestions. Every suggestion is checked like an import: exactly one unambiguous solution. Only \u201CAccept\u201D saves.",
  generateEntity: "AI entity",
  generateDefault: "Home Assistant default",
  generateNoEntity: "No AI Task entity found. Set one up under Settings \u2192 Devices & services, for example Ollama, and add an \u201CAI Task\u201D there.",
  generateCount: "Number",
  generateKinds: "Task kinds",
  generatePrompt: "Wish for the AI",
  generatePromptPlaceholder: "e.g. fractions, chapter 4 of the textbook",
  generateRun: "Generate",
  generateBusy: "The AI is writing \u2026 With a local model this can take a few minutes.",
  generatePreview: "%count% checked suggestions",
  generateProblems: "%count% suggestions were dropped:",
  generateAccept: "Accept",
  generateAgain: "Generate again",
  generateDiscard: "Discard",
  generateAccepted: "%count% tasks accepted.",
  generateEmpty: "The AI did not deliver a usable task. Try again or change the wish.",
  solution: "Solution",
  kindCloze: "Gap text"
};
function snake(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var TASK_TOOL_STRING_NAMES = Object.keys(TASK_TOOLS_EN).reduce(
  (names, field) => __spreadProps(__spreadValues({}, names), { [field]: snake(field) }),
  {}
);

// src/panel-i18n.ts
var PANEL_CATEGORY = "selector";
var PANEL_DOMAIN = "lerntausch";
var PANEL_BLOCK = "panel";
function panelKey(name) {
  return `component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${PANEL_BLOCK}.options.${name}`;
}
var PANEL_STRING_NAMES = __spreadProps(__spreadValues({}, TASK_TOOL_STRING_NAMES), {
  heading: "heading",
  reload: "reload",
  hint: "hint",
  loading: "loading",
  error: "error",
  noRights: "no_rights",
  timeout: "timeout",
  empty: "empty",
  children: "children",
  tasks: "tasks",
  rules: "rules",
  rewards: "rewards",
  choreopsLinks: "choreops_links",
  choreopsRewards: "choreops_rewards",
  parents: "parents",
  approvers: "approvers",
  repairIssues: "repair_issues",
  name: "name",
  account: "account",
  noAccount: "no_account",
  grade: "grade",
  birthYear: "birth_year",
  schoolType: "school_type",
  question: "question",
  kind: "kind",
  privilege: "privilege",
  ruleTasks: "rule_tasks",
  attempts: "attempts",
  expiry: "expiry",
  lockout: "lockout",
  approval: "approval",
  noApproval: "no_approval",
  entity: "entity",
  action: "action",
  value: "value",
  revert: "revert",
  child: "child",
  choreopsUser: "choreops_user",
  choreopsReward: "choreops_reward",
  approverName: "approver_name",
  cost: "cost",
  bonus: "bonus",
  notify: "notify",
  notifyEnabled: "notify_enabled",
  ownView: "own_view",
  on: "on",
  off: "off",
  none: "none",
  noChildren: "no_children",
  noTasks: "no_tasks",
  noRules: "no_rules",
  noRewards: "no_rewards",
  noLinks: "no_links",
  noChoreOpsRewards: "no_choreops_rewards",
  noParents: "no_parents",
  noApprovers: "no_approvers",
  tabOverview: "tab_overview",
  tabChoreops: "tab_choreops",
  pages: "pages",
  openSettings: "open_settings",
  overviewHint: "overview_hint",
  search: "search",
  searchPlaceholder: "search_placeholder",
  subject: "subject",
  topics: "topics",
  allSubjects: "all_subjects",
  noSubject: "no_subject",
  allGrades: "all_grades",
  noGrade: "no_grade",
  gradeN: "grade_n",
  allKinds: "all_kinds",
  allTopics: "all_topics",
  groupBy: "group_by",
  groupNone: "group_none",
  usedBy: "used_by",
  notUsed: "not_used",
  range: "range",
  filtered: "filtered",
  noMatch: "no_match",
  resetFilters: "reset_filters",
  previous: "previous",
  next: "next",
  pageOf: "page_of",
  perPage: "per_page",
  more: "more",
  kindMath: "kind_math",
  kindMc: "kind_mc",
  kindVocab: "kind_vocab",
  exchange: "exchange",
  exchangeHint: "exchange_hint",
  exportJson: "export_json",
  exportCsv: "export_csv",
  exportDone: "export_done",
  exchangeSkipped: "exchange_skipped",
  importDocument: "import_document",
  importFile: "import_file",
  importCheck: "import_check",
  importRun: "import_run",
  exchangeChecked: "exchange_checked",
  exchangeImported: "exchange_imported"
});
async function loadPanelTranslations(hass) {
  const overrides = {};
  const load = hass.loadBackendTranslation;
  if (!load) return { overrides };
  let localize;
  try {
    localize = await load(PANEL_CATEGORY, PANEL_DOMAIN);
  } catch (e) {
    return { overrides };
  }
  for (const [field, name] of Object.entries(PANEL_STRING_NAMES)) {
    const value = localize(panelKey(name));
    if (value) overrides[field] = value;
  }
  const labels = (block, key) => {
    try {
      return localize(`component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${block}.options.${key}`) || "";
    } catch (e) {
      return "";
    }
  };
  return { overrides, labels };
}
var PanelStringsLoader = class {
  /** The names of Fächer and topics, once the translations have arrived. */
  get labels() {
    return this._labels;
  }
  /** The strings of Home Assistant, once they have arrived. */
  get overrides() {
    return this._overrides;
  }
  /**
   * Load the strings of a language and report whether they have arrived.
   *
   * The panel renders again when they have: the strings are part of the
   * markup, so the panel has to show them as soon as they are there.
   */
  async load(hass, language) {
    if (this._language === language) return false;
    this._language = language;
    const { overrides, labels } = await loadPanelTranslations(hass);
    if (this._language !== language) return false;
    this._overrides = overrides;
    this._labels = labels;
    return true;
  }
};

// src/panel-labels.ts
var SUBJECTS = {
  de: {
    math: "Mathematik",
    vocabulary: "Vokabular",
    geography: "Erdkunde",
    science: "Naturkunde",
    grammar: "Grammatik",
    history: "Historie",
    german: "Deutsch",
    english: "Englisch",
    french: "Franz\xF6sisch",
    latin: "Latein",
    spanish: "Spanisch",
    biology: "Biologie",
    physics: "Physik",
    chemistry: "Chemie"
  },
  en: {
    math: "Mathematics",
    vocabulary: "Vocabulary",
    geography: "Geography",
    science: "Science",
    grammar: "Grammar",
    history: "History",
    german: "German",
    english: "English",
    french: "French",
    latin: "Latin",
    spanish: "Spanish",
    biology: "Biology",
    physics: "Physics",
    chemistry: "Chemistry"
  }
};
function lang(language) {
  return (language || "en").toLowerCase().startsWith("de") ? "de" : "en";
}
function fill(template, values) {
  return template.replace(
    /%(\w+)%/g,
    (match, name) => name in values ? String(values[name]) : match
  );
}
function subjectLabel(key, language, labels) {
  return (labels == null ? void 0 : labels("catalog_subject", key)) || (labels == null ? void 0 : labels("task_subject", key)) || SUBJECTS[lang(language)][key] || key;
}
function languageLabel(code, language) {
  try {
    const DisplayNames = Intl.DisplayNames;
    const name = DisplayNames ? new DisplayNames([language || "en"], { type: "language" }).of(code) : void 0;
    return name ? name.charAt(0).toUpperCase() + name.slice(1) : code;
  } catch (e) {
    return code;
  }
}
function topicLabel(key, labels) {
  return (labels == null ? void 0 : labels("catalog_topic", key)) || key;
}
function kindLabel(kind, strings) {
  if (kind === "math") return strings.kindMath;
  if (kind === "mc") return strings.kindMc;
  if (kind === "vocab") return strings.kindVocab;
  return kind;
}

// src/panel-pages.ts
var RULE_TASKS_SHOWN = 3;
function renderChildren(children, view) {
  const { strings } = view;
  const rows = children.map(
    (child) => `<tr>
        <td>${escapeHtml(child.name)}</td>
        <td>${child.account ? escapeHtml(child.account) : escapeHtml(strings.noAccount)}</td>
        <td>${child.grade === void 0 ? "" : escapeHtml(String(child.grade))}</td>
        <td>${child.birthYear === void 0 ? "" : escapeHtml(String(child.birthYear))}</td>
        <td>${escapeHtml(schoolTypeLabel(child.schoolType || "", view.language))}</td>
      </tr>`
  ).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.children)}</h2>
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.name)}</th>
          <th>${escapeHtml(strings.account)}</th>
          <th>${escapeHtml(strings.grade)}</th>
          <th>${escapeHtml(strings.birthYear)}</th>
          <th>${escapeHtml(strings.schoolType)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(5, strings.noChildren)}</tbody>
      </table></div>
    </section>`;
}
function renderRules(rules, view) {
  const { strings } = view;
  const rows = rules.map(
    (rule) => `<tr>
        <td>${escapeHtml(rule.privilege)}</td>
        <td>${escapeHtml(ruleTasks(rule.tasks, view))}</td>
        <td>${rule.maxAttempts === void 0 ? "" : escapeHtml(String(rule.maxAttempts))}</td>
        <td>${rule.expiryMinutes === void 0 ? "" : escapeHtml(String(rule.expiryMinutes))}</td>
        <td>${rule.lockoutMinutes === void 0 ? "" : escapeHtml(String(rule.lockoutMinutes))}</td>
        <td>${escapeHtml(
      rule.requiresApproval ? strings.approval : strings.noApproval
    )}</td>
      </tr>`
  ).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.rules)}</h2>
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.ruleTasks)}</th>
          <th>${escapeHtml(strings.attempts)}</th>
          <th>${escapeHtml(strings.expiry)}</th>
          <th>${escapeHtml(strings.lockout)}</th>
          <th>${escapeHtml(strings.approval)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(6, strings.noRules)}</tbody>
      </table></div>
    </section>`;
}
function ruleTasks(tasks, view) {
  const shown = tasks.slice(0, RULE_TASKS_SHOWN).join(", ");
  const rest = tasks.length - RULE_TASKS_SHOWN;
  return rest > 0 ? `${shown} ${fill(view.strings.more, { count: rest })}` : shown;
}
function renderRewards(rewards, view) {
  const { strings } = view;
  const rows = rewards.map(
    (reward) => `<tr>
        <td>${escapeHtml(reward.privilege)}</td>
        <td>${escapeHtml(reward.entity)}</td>
        <td>${escapeHtml(reward.action)}</td>
        <td>${escapeHtml(reward.value || strings.none)}</td>
        <td>${escapeHtml(reward.revert || strings.none)}</td>
      </tr>`
  ).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.rewards)}</h2>
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.entity)}</th>
          <th>${escapeHtml(strings.action)}</th>
          <th>${escapeHtml(strings.value)}</th>
          <th>${escapeHtml(strings.revert)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(5, strings.noRewards)}</tbody>
      </table></div>
    </section>`;
}
function renderLinks(links, view) {
  const { strings } = view;
  const rows = links.map(
    (link) => `<tr>
        <td>${escapeHtml(link.child)}</td>
        <td>${escapeHtml(link.privilege)}</td>
        <td>${escapeHtml(link.user)}</td>
        <td>${escapeHtml(link.reward)}</td>
        <td>${escapeHtml(link.approver || strings.none)}</td>
        <td>${escapeHtml(link.cost || strings.none)}</td>
        <td>${escapeHtml(link.bonus || strings.none)}</td>
      </tr>`
  ).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.choreopsLinks)}</h2>
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.child)}</th>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.choreopsUser)}</th>
          <th>${escapeHtml(strings.choreopsReward)}</th>
          <th>${escapeHtml(strings.approverName)}</th>
          <th>${escapeHtml(strings.cost)}</th>
          <th>${escapeHtml(strings.bonus)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(7, strings.noLinks)}</tbody>
      </table></div>
    </section>`;
}
function renderChoreOpsRewards(rewards, view) {
  const { strings } = view;
  const rows = rewards.map(
    (reward) => `<tr>
        <td>${escapeHtml(reward.privilege)}</td>
        <td>${escapeHtml(reward.reward)}</td>
        <td>${escapeHtml(reward.cost || strings.none)}</td>
      </tr>`
  ).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.choreopsRewards)}</h2>
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.choreopsReward)}</th>
          <th>${escapeHtml(strings.cost)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(3, strings.noChoreOpsRewards)}</tbody>
      </table></div>
    </section>`;
}
function renderParents(parents, view) {
  const { strings } = view;
  const rows = parents.map(
    (parent) => `<tr>
        <td>${escapeHtml(parent.account)}</td>
        <td>${escapeHtml(parent.notify || strings.none)}</td>
        <td>${escapeHtml(parent.notifyEnabled ? strings.on : strings.off)}</td>
        <td>${escapeHtml(parent.ownView ? strings.on : strings.off)}</td>
      </tr>`
  ).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.parents)}</h2>
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.account)}</th>
          <th>${escapeHtml(strings.notify)}</th>
          <th>${escapeHtml(strings.notifyEnabled)}</th>
          <th>${escapeHtml(strings.ownView)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(4, strings.noParents)}</tbody>
      </table></div>
    </section>`;
}
function renderApprovers(approvers, view) {
  const { strings } = view;
  const items = approvers.map((id) => `<li>${escapeHtml(id)}</li>`).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.approvers)}</h2>
      ${items ? `<ul class="list">${items}</ul>` : `<div class="muted">${escapeHtml(strings.noApprovers)}</div>`}
    </section>`;
}
function renderIssues(issues, view) {
  if (!issues.length) return "";
  const { strings } = view;
  const items = issues.map((issue) => `<li>${escapeHtml(issue)}</li>`).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.repairIssues)}</h2>
      <ul class="notes">${items}</ul>
    </section>`;
}
function emptyRow(columns, text2) {
  return `<tr><td colspan="${columns}" class="muted">${escapeHtml(text2)}</td></tr>`;
}

// src/panel-style.ts
var PANEL_STYLE = `
  :host { display: block; }
  .panel { max-width: 1100px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: 16px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  h1 { font-size: 1.5rem; font-weight: 600; margin: 0; }
  h2 { font-size: 1.1rem; font-weight: 600; margin: 0 0 8px; }
  h3 { font-size: 1rem; font-weight: 600; margin: 0; }
  .hint { color: var(--secondary-text-color); margin: 0; }
  .block { background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 12px; padding: 16px; }
  .scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 0.95rem; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--divider-color); vertical-align: top; }
  th { color: var(--secondary-text-color); font-weight: 500; }
  tr:last-child td { border-bottom: none; }
  tr.group td { background: var(--secondary-background-color); font-weight: 600; padding-top: 10px; }
  .count { color: var(--secondary-text-color); font-weight: 400; margin-left: 6px; }
  .muted { color: var(--secondary-text-color); }
  .small { font-size: 0.8rem; }
  .error { color: var(--error-color); }
  .notes { margin: 8px 0 0; padding-left: 20px; color: var(--secondary-text-color); font-size: 0.9rem; }
  .list { margin: 0; padding-left: 20px; color: var(--secondary-text-color); font-size: 0.95rem; }
  .chip { display: inline-block; padding: 1px 8px; margin: 1px 4px 1px 0; border-radius: 10px; background: var(--secondary-background-color); font-size: 0.8rem; }
  button { min-height: 40px; min-width: 40px; padding: 8px 14px; border-radius: 8px; border: 1px solid var(--primary-color); background: var(--primary-color); color: var(--text-primary-color); font-size: 0.95rem; cursor: pointer; }
  button.plain { background: transparent; color: var(--primary-color); }
  button:disabled { opacity: 0.5; cursor: default; }
  a.settings { color: var(--primary-color); }
  .tabs { display: flex; gap: 4px; flex-wrap: wrap; border-bottom: 1px solid var(--divider-color); }
  .tabs button { background: transparent; color: var(--primary-text-color); border: none; border-bottom: 3px solid transparent; border-radius: 0; }
  .tabs button[aria-selected="true"] { color: var(--primary-color); border-bottom-color: var(--primary-color); font-weight: 600; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; }
  .tiles button { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 16px; background: var(--card-background-color); color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 12px; text-align: left; }
  .tiles button .number { font-size: 1.8rem; font-weight: 600; color: var(--primary-color); }
  .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; }
  .toolbar label { display: flex; flex-direction: column; gap: 2px; font-size: 0.8rem; color: var(--secondary-text-color); }
  .toolbar input, .toolbar select { min-height: 36px; padding: 4px 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font-size: 0.95rem; }
  .toolbar input { min-width: 220px; }
  .pager { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
  .pager .buttons { display: flex; gap: 8px; align-items: center; }
  .task-exchange { display: flex; flex-direction: column; gap: 8px; }
  .exchange-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .exchange-text, .file { display: flex; flex-direction: column; gap: 2px; font-size: 0.8rem; color: var(--secondary-text-color); }
  .exchange-text textarea { font-family: var(--code-font-family, monospace); font-size: 0.85rem; padding: 6px 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  pre.error { white-space: pre-wrap; margin: 0; }
  .ok { color: var(--success-color, var(--primary-color)); margin: 0; }
`;

// src/panel-exchange.ts
var CMD_EXPORT_TASKS = "lerntausch/export_tasks";
var CMD_IMPORT_TASKS = "lerntausch/import_tasks";
function emptyExchange() {
  return { text: "", busy: false, skipped: [] };
}
function target(entryId) {
  return entryId ? { config_entry_id: entryId } : {};
}
function exportMessage(entryId, format) {
  return __spreadValues({ type: CMD_EXPORT_TASKS, format }, target(entryId));
}
function importMessage(entryId, text2, dryRun) {
  return __spreadValues({ type: CMD_IMPORT_TASKS, document: text2, dry_run: dryRun }, target(entryId));
}
function exportFile(answer, format) {
  var _a;
  if (format === "csv") {
    return { name: "lerntausch-aufgaben.csv", content: (_a = answer.csv) != null ? _a : "", mime: "text/csv" };
  }
  return {
    name: "lerntausch-aufgaben.json",
    content: `${JSON.stringify(answer.document, null, 2)}
`,
    mime: "application/json"
  };
}
function summaryText(summary, strings) {
  const values = {
    tasks: summary.tasks,
    created: summary.created.length,
    updated: summary.updated.length
  };
  return fill(summary.dry_run ? strings.exchangeChecked : strings.exchangeImported, values);
}
function errorText(error) {
  if (error && typeof error === "object" && "message" in error) {
    return String(error.message);
  }
  return String(error);
}
function renderExchange(state, strings) {
  const disabled = state.busy ? " disabled" : "";
  const message = state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : "";
  const skipped = state.skipped.length ? `<p class="muted">${escapeHtml(fill(strings.exchangeSkipped, { count: state.skipped.length }))}</p>
       <ul class="list">${state.skipped.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>` : "";
  return `<h3>${escapeHtml(strings.exchange)}</h3>
    <p class="hint">${escapeHtml(strings.exchangeHint)}</p>
    <div class="exchange-row">
      <button class="plain" data-action="export-tasks" data-format="json"${disabled}>${escapeHtml(strings.exportJson)}</button>
      <button class="plain" data-action="export-tasks" data-format="csv"${disabled}>${escapeHtml(strings.exportCsv)}</button>
    </div>
    <label class="exchange-text">${escapeHtml(strings.importDocument)}
      <textarea data-exchange="text" rows="6" spellcheck="false">${escapeHtml(state.text)}</textarea>
    </label>
    <div class="exchange-row">
      <label class="file">${escapeHtml(strings.importFile)}
        <input type="file" data-exchange="file" accept=".json,.csv,.txt,application/json,text/csv"></label>
      <button class="plain" data-action="import-tasks" data-dry-run="true"${disabled}>${escapeHtml(strings.importCheck)}</button>
      <button data-action="import-tasks" data-dry-run="false"${disabled}>${escapeHtml(strings.importRun)}</button>
    </div>
    ${message}${error}${skipped}`;
}
function download(name, content, mime) {
  if (typeof document === "undefined" || typeof URL === "undefined" || !URL.createObjectURL) return;
  const url = URL.createObjectURL(new Blob([content], { type: mime }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}
var TaskExchange = class {
  constructor(render, imported, save = download) {
    this.render = render;
    this.imported = imported;
    this.save = save;
    this.state = emptyExchange();
  }
  /** The parent typed or picked a document; nothing renders while typing. */
  setText(text2, rerender = false) {
    this.state = __spreadProps(__spreadValues({}, this.state), { text: text2 });
    if (rerender) this.render();
  }
  async exportTasks(hass, entryId, format, strings) {
    var _a;
    this._start();
    try {
      const answer = await hass.callWS(exportMessage(entryId, format));
      const file = exportFile(answer, format);
      this.save(file.name, file.content, file.mime);
      const skipped = ((_a = answer.skipped) != null ? _a : []).map((item) => `${item.task_id}: ${item.reason}`);
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, skipped, message: fill(strings.exportDone, { name: file.name }) });
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorText(error) });
    }
    this.render();
  }
  async importTasks(hass, entryId, dryRun, strings) {
    if (!this.state.text.trim()) return;
    this._start();
    try {
      const summary = await hass.callWS(
        importMessage(entryId, this.state.text, dryRun)
      );
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, message: summaryText(summary, strings) });
      this.render();
      if (!dryRun) this.imported();
      return;
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorText(error) });
    }
    this.render();
  }
  _start() {
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, message: void 0, error: void 0, skipped: [] });
    this.render();
  }
};

// src/panel-generate.ts
var CMD_GENERATE_TASKS = "lerntausch/generate_tasks";
var GENERATOR_SUBJECTS = [
  "math",
  "german",
  "english",
  "french",
  "latin",
  "spanish",
  "science",
  "biology",
  "physics",
  "chemistry",
  "geography",
  "history"
];
var GENERATOR_LANGUAGES = ["de", "en", "fr", "es", "it", "nl", "pl", "tr", "uk", "ar"];
var NOTE_KINDS = ["number", "choice", "text", "cloze"];
function emptyGenerate(language = "de") {
  const lang2 = GENERATOR_LANGUAGES.includes(language) ? language : "en";
  return {
    form: { entity: "", subject: "math", grade: 3, count: 5, language: lang2, prompt: "", kinds: [...NOTE_KINDS] },
    busy: false,
    dropped: [],
    problems: []
  };
}
function aiTaskEntities(hass) {
  var _a;
  const states = (_a = hass == null ? void 0 : hass.states) != null ? _a : {};
  return Object.keys(states).filter((id) => id.startsWith("ai_task.")).sort();
}
function generateMessage(entryId, form) {
  return __spreadValues(__spreadValues({
    type: CMD_GENERATE_TASKS,
    subject: form.subject,
    grade: form.grade,
    count: form.count,
    language: form.language,
    prompt: form.prompt,
    kinds: form.kinds
  }, form.entity ? { entity_id: form.entity } : {}), entryId ? { config_entry_id: entryId } : {});
}
function noteSummary(note) {
  var _a, _b, _c, _d, _e, _f, _g, _h, _i;
  if (note.type === "cloze") {
    const text2 = (_a = note.text) != null ? _a : "";
    const gaps = [];
    const pattern = /\{\{c\d+::([^:}]+)/g;
    for (let match = pattern.exec(text2); match; match = pattern.exec(text2)) gaps.push(match[1]);
    const solution = gaps.join(", ");
    return { question: text2.replace(/\{\{c\d+::([^:}]+)(?:::[^}]*)?\}\}/g, "[\u2026]"), solution };
  }
  if (note.type === "choice") {
    const options = (_b = note.options) != null ? _b : [];
    return {
      question: `${(_c = note.question) != null ? _c : ""} (${options.join(" / ")})`,
      solution: (_e = options[(_d = note.correct) != null ? _d : -1]) != null ? _e : ""
    };
  }
  if (note.type === "number") return { question: (_f = note.question) != null ? _f : "", solution: String((_g = note.answer) != null ? _g : "") };
  return { question: (_h = note.question) != null ? _h : "", solution: ((_i = note.answers) != null ? _i : []).join(" | ") };
}
function kindOf(type, strings) {
  var _a;
  if (type === "cloze") return strings.kindCloze;
  return kindLabel((_a = { number: "math", choice: "mc", text: "vocab" }[type]) != null ? _a : type, strings);
}
function option(value, label, selected) {
  return `<option value="${escapeHtml(value)}"${value === selected ? " selected" : ""}>${escapeHtml(label)}</option>`;
}
function renderGenerate(state, strings, entities, language, labels) {
  const { form } = state;
  const disabled = state.busy ? " disabled" : "";
  const entityOptions = option("", strings.generateDefault, form.entity) + entities.map((id) => option(id, id, form.entity)).join("");
  const subjects = GENERATOR_SUBJECTS.map(
    (key) => option(key, subjectLabel(key, language, labels), form.subject)
  ).join("");
  const grades = Array.from(
    { length: 12 },
    (_, i) => option(String(i + 1), fill(strings.gradeN, { grade: i + 1 }), String(form.grade))
  ).join("");
  const languages = GENERATOR_LANGUAGES.map(
    (code) => option(code, languageLabel(code, language), form.language)
  ).join("");
  const kinds = NOTE_KINDS.map(
    (kind) => `<label class="check"><input type="checkbox" data-gen="kind" value="${kind}"${form.kinds.includes(kind) ? " checked" : ""}> ${escapeHtml(kindOf(kind, strings))}</label>`
  ).join("");
  const missing = entities.length ? "" : `<p class="muted" role="note">${escapeHtml(strings.generateNoEntity)}</p>`;
  return `<h3>${escapeHtml(strings.generate)}</h3>
    <p class="hint">${escapeHtml(strings.generateHint)}</p>${missing}
    <div class="toolbar">
      <label>${escapeHtml(strings.generateEntity)}<select data-gen="entity">${entityOptions}</select></label>
      <label>${escapeHtml(strings.subject)}<select data-gen="subject">${subjects}</select></label>
      <label>${escapeHtml(strings.grade)}<select data-gen="grade">${grades}</select></label>
      <label>${escapeHtml(strings.generateCount)}<input type="number" min="1" max="20" data-gen="count" value="${form.count}"></label>
      <label>${escapeHtml(strings.language)}<select data-gen="language">${languages}</select></label>
    </div>
    <div class="exchange-row"><span>${escapeHtml(strings.generateKinds)}:</span> ${kinds}</div>
    <label class="exchange-text">${escapeHtml(strings.generatePrompt)}
      <textarea data-gen="prompt" rows="2" maxlength="500" placeholder="${escapeHtml(strings.generatePromptPlaceholder)}">${escapeHtml(form.prompt)}</textarea>
    </label>
    <div class="exchange-row">
      <button data-action="gen-run"${disabled}>${escapeHtml(state.document ? strings.generateAgain : strings.generateRun)}</button>
    </div>
    ${state.busy ? `<p class="muted" role="status">${escapeHtml(strings.generateBusy)}</p>` : ""}
    ${state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : ""}
    ${state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : ""}
    ${renderPreview(state, strings)}`;
}
function renderPreview(state, strings) {
  var _a;
  const notes = (_a = state.document) == null ? void 0 : _a.notes;
  if (!notes) return "";
  const problems = state.problems.length ? `<p class="muted">${escapeHtml(fill(strings.generateProblems, { count: state.problems.length }))}</p>
       <ul class="list">${state.problems.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>` : "";
  if (!notes.length) return `<p class="muted">${escapeHtml(strings.generateEmpty)}</p>${problems}`;
  const rows = notes.map((note) => {
    const { question, solution } = noteSummary(note);
    const kept2 = !state.dropped.includes(note.id);
    return `<tr>
        <td><input type="checkbox" data-gen="pick" value="${escapeHtml(note.id)}"${kept2 ? " checked" : ""}></td>
        <td>${escapeHtml(question)}</td>
        <td>${escapeHtml(solution)}</td>
        <td>${escapeHtml(kindOf(note.type, strings))}</td>
      </tr>`;
  }).join("");
  const kept = notes.filter((note) => !state.dropped.includes(note.id)).length;
  return `<p><strong>${escapeHtml(fill(strings.generatePreview, { count: notes.length }))}</strong></p>
    <div class="scroll"><table>
      <thead><tr><th></th><th>${escapeHtml(strings.question)}</th><th>${escapeHtml(strings.solution)}</th><th>${escapeHtml(strings.kind)}</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="exchange-row">
      <button data-action="gen-accept"${state.busy || !kept ? " disabled" : ""}>${escapeHtml(strings.generateAccept)} (${kept})</button>
      <button class="plain" data-action="gen-discard"${state.busy ? " disabled" : ""}>${escapeHtml(strings.generateDiscard)}</button>
    </div>
    ${problems}`;
}
var TaskGenerator = class {
  constructor(render, imported, language) {
    this.render = render;
    this.imported = imported;
    this.state = emptyGenerate((language || "de").slice(0, 2));
  }
  /** A field of the form changed; only a checkbox re-renders (the counter of the button). */
  set(field, target2) {
    var _a;
    const value = String((_a = target2.value) != null ? _a : "");
    const form = __spreadValues({}, this.state.form);
    if (field === "kind") {
      const checked = target2.checked;
      form.kinds = NOTE_KINDS.filter((kind) => kind === value ? checked : form.kinds.includes(kind));
    } else if (field === "pick") {
      const checked = target2.checked;
      const dropped = this.state.dropped.filter((id) => id !== value);
      this.state = __spreadProps(__spreadValues({}, this.state), { dropped: checked ? dropped : [...dropped, value] });
      this.render();
      return;
    } else if (field === "grade" || field === "count") {
      const number = Math.round(Number(value));
      form[field] = field === "grade" ? Math.min(12, Math.max(1, number || 1)) : Math.min(20, Math.max(1, number || 1));
    } else if (field === "entity" || field === "subject" || field === "language" || field === "prompt") {
      form[field] = value;
    } else return;
    this.state = __spreadProps(__spreadValues({}, this.state), { form });
    if (field === "kind") this.render();
  }
  async generate(hass, entryId) {
    var _a;
    if (!this.state.form.kinds.length) return;
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, message: void 0, error: void 0 });
    this.render();
    try {
      const answer = await hass.callWS(generateMessage(entryId, this.state.form));
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, document: answer.document, problems: (_a = answer.problems) != null ? _a : [], dropped: [] });
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorText(error) });
    }
    this.render();
  }
  async accept(hass, entryId, strings) {
    const document2 = this.state.document;
    if (!document2) return;
    const notes = document2.notes.filter((note) => !this.state.dropped.includes(note.id));
    if (!notes.length) return;
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, error: void 0 });
    this.render();
    try {
      await hass.callWS(__spreadValues({
        type: CMD_IMPORT_TASKS,
        document: JSON.stringify(__spreadProps(__spreadValues({}, document2), { notes }))
      }, entryId ? { config_entry_id: entryId } : {}));
      this.state = __spreadProps(__spreadValues({}, this.state), {
        busy: false,
        document: void 0,
        problems: [],
        dropped: [],
        message: fill(strings.generateAccepted, { count: notes.length })
      });
      this.render();
      this.imported();
      return;
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorText(error) });
    }
    this.render();
  }
  discard() {
    this.state = __spreadProps(__spreadValues({}, this.state), { document: void 0, problems: [], dropped: [], message: void 0, error: void 0 });
    this.render();
  }
};

// src/panel-images.ts
var CMD_SET_TASK_IMAGE = "lerntausch/set_task_image";
var MAX_IMAGE_BYTES = 2 * 1024 * 1024;
var IMAGE_ACCEPT = "image/png,image/jpeg,image/webp,image/gif";
function imageMessage(entryId, taskId, image) {
  return __spreadValues({
    type: CMD_SET_TASK_IMAGE,
    task_id: taskId,
    image
  }, entryId ? { config_entry_id: entryId } : {});
}
function readDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      var _a;
      return resolve(String((_a = reader.result) != null ? _a : ""));
    };
    reader.onerror = () => {
      var _a;
      return reject((_a = reader.error) != null ? _a : new Error("read failed"));
    };
    reader.readAsDataURL(file);
  });
}
async function setTaskImage(hass, entryId, taskId, file, strings, read = readDataUrl) {
  if (file && file.size > MAX_IMAGE_BYTES) return strings.imageTooLarge;
  try {
    const image = file ? await read(file) : null;
    await hass.callWS(imageMessage(entryId, taskId, image));
    return void 0;
  } catch (error) {
    return errorText(error);
  }
}

// src/panel-tasks.ts
var ALL = "";
var NONE = "-";
var PAGE_SIZES = [25, 50, 100];
function defaultTaskQuery() {
  return {
    search: "",
    subject: ALL,
    grade: ALL,
    kind: ALL,
    topic: ALL,
    lang: ALL,
    group: "subject",
    page: 1,
    pageSize: PAGE_SIZES[0]
  };
}
function haystack(task) {
  return [task.question, task.id, task.subject, ...task.tags].join(" ").toLowerCase();
}
function matches(task, query, words) {
  if (query.subject === NONE ? task.subject !== "" : query.subject && task.subject !== query.subject) {
    return false;
  }
  if (query.grade === NONE) {
    if (task.grade !== void 0) return false;
  } else if (query.grade && String(task.grade) !== query.grade) {
    return false;
  }
  if (query.kind && task.kind !== query.kind) return false;
  if (query.topic && !task.tags.includes(query.topic)) return false;
  if (query.lang === NONE ? task.lang !== "" : query.lang && task.lang !== query.lang) return false;
  if (words.length) {
    const text2 = haystack(task);
    if (!words.every((word) => text2.includes(word))) return false;
  }
  return true;
}
function groupKey(task, group) {
  if (group === "subject") return task.subject || NONE;
  if (group === "grade") return task.grade === void 0 ? NONE : String(task.grade);
  if (group === "kind") return task.kind || NONE;
  return "";
}
function compareKeys(a, b, group) {
  if (a === b) return 0;
  if (a === NONE) return 1;
  if (b === NONE) return -1;
  if (group === "grade") return Number(a) - Number(b);
  return a.localeCompare(b);
}
function compareTasks(a, b) {
  var _a, _b;
  const ga = (_a = a.grade) != null ? _a : Number.MAX_SAFE_INTEGER;
  const gb = (_b = b.grade) != null ? _b : Number.MAX_SAFE_INTEGER;
  if (ga !== gb) return ga - gb;
  return (a.question || a.id).localeCompare(b.question || b.id, void 0, { numeric: true });
}
function taskOptions(tasks) {
  const subjects = /* @__PURE__ */ new Set();
  const grades = /* @__PURE__ */ new Set();
  const kinds = /* @__PURE__ */ new Set();
  const topics = /* @__PURE__ */ new Set();
  const langs = /* @__PURE__ */ new Set();
  let withoutSubject = false;
  let withoutGrade = false;
  for (const task of tasks) {
    if (task.subject) subjects.add(task.subject);
    else withoutSubject = true;
    if (task.grade !== void 0) grades.add(task.grade);
    else withoutGrade = true;
    if (task.kind) kinds.add(task.kind);
    for (const tag of task.tags) topics.add(tag);
    if (task.lang) langs.add(task.lang);
  }
  return {
    subjects: [...subjects].sort(),
    grades: [...grades].sort((a, b) => a - b),
    kinds: [...kinds].sort(),
    topics: [...topics].sort(),
    langs: [...langs].sort(),
    withoutSubject,
    withoutGrade
  };
}
function queryTasks(tasks, query) {
  var _a, _b;
  const words = query.search.toLowerCase().split(/\s+/).filter((word) => word !== "");
  const kept = tasks.filter((task) => matches(task, query, words));
  const sorted = kept.map((task) => ({ task, key: groupKey(task, query.group) })).sort((a, b) => compareKeys(a.key, b.key, query.group) || compareTasks(a.task, b.task));
  const totals = /* @__PURE__ */ new Map();
  for (const { key } of sorted) totals.set(key, ((_a = totals.get(key)) != null ? _a : 0) + 1);
  const pageSize = Math.max(1, Math.floor(query.pageSize) || PAGE_SIZES[0]);
  const pages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const page = Math.min(Math.max(1, Math.floor(query.page) || 1), pages);
  const start = (page - 1) * pageSize;
  const slice = sorted.slice(start, start + pageSize);
  const groups = [];
  for (const { task, key } of slice) {
    const last = groups[groups.length - 1];
    if (last && last.key === key) last.rows.push(task);
    else groups.push({ key, total: (_b = totals.get(key)) != null ? _b : 0, rows: [task] });
  }
  return {
    total: tasks.length,
    matched: sorted.length,
    page,
    pages,
    from: slice.length ? start + 1 : 0,
    to: start + slice.length,
    groups,
    options: taskOptions(tasks),
    filtered: words.length > 0 || query.subject !== ALL || query.grade !== ALL || query.kind !== ALL || query.topic !== ALL || query.lang !== ALL
  };
}

// src/panel-tasks-view.ts
function option2(value, label, selected) {
  const mark = value === selected ? " selected" : "";
  return `<option value="${escapeHtml(value)}"${mark}>${escapeHtml(label)}</option>`;
}
function select(name, label, options) {
  return `<label>${escapeHtml(label)}<select data-filter="${name}">${options}</select></label>`;
}
function renderTaskToolbar(view, options) {
  const { strings } = view;
  const query = view.taskQuery;
  const subjects = option2(ALL, strings.allSubjects, query.subject) + options.subjects.map((key) => option2(key, subjectLabel(key, view.language, view.labels), query.subject)).join("") + (options.withoutSubject ? option2(NONE, strings.noSubject, query.subject) : "");
  const grades = option2(ALL, strings.allGrades, query.grade) + options.grades.map((grade) => option2(String(grade), fill(strings.gradeN, { grade }), query.grade)).join("") + (options.withoutGrade ? option2(NONE, strings.noGrade, query.grade) : "");
  const kinds = option2(ALL, strings.allKinds, query.kind) + options.kinds.map((kind) => option2(kind, kindLabel(kind, strings), query.kind)).join("");
  const topics = option2(ALL, strings.allTopics, query.topic) + options.topics.map((tag) => option2(tag, topicLabel(tag, view.labels), query.topic)).join("");
  const langs = option2(ALL, strings.allLanguages, query.lang) + options.langs.map((code) => option2(code, languageLabel(code, view.language), query.lang)).join("");
  const groupings = [
    ["subject", strings.subject],
    ["grade", strings.grade],
    ["kind", strings.kind],
    ["none", strings.groupNone]
  ];
  const group = groupings.map(([key, label]) => option2(key, label, query.group)).join("");
  const sizes = PAGE_SIZES.map(
    (size) => option2(String(size), `${size} ${strings.perPage}`, String(query.pageSize))
  ).join("");
  return `<div class="toolbar" role="search">
      <label>${escapeHtml(strings.search)}<input type="search" data-filter="search"
        value="${escapeHtml(query.search)}" placeholder="${escapeHtml(strings.searchPlaceholder)}"></label>
      ${select("subject", strings.subject, subjects)}
      ${select("grade", strings.grade, grades)}
      ${select("kind", strings.kind, kinds)}
      ${options.topics.length ? select("topic", strings.topics, topics) : ""}
      ${options.langs.length ? select("lang", strings.language, langs) : ""}
      ${select("group", strings.groupBy, group)}
      ${select("pageSize", strings.perPage, sizes)}
    </div>`;
}
function groupHeading(group, grouping, view) {
  if (grouping === "none") return "";
  const { strings } = view;
  let label;
  if (grouping === "subject") {
    label = group.key === NONE ? strings.noSubject : subjectLabel(group.key, view.language, view.labels);
  } else if (grouping === "grade") {
    label = group.key === NONE ? strings.noGrade : fill(strings.gradeN, { grade: group.key });
  } else {
    label = kindLabel(group.key, strings);
  }
  return `<tr class="group"><td colspan="6">${escapeHtml(label)}<span class="count">${group.total}</span></td></tr>`;
}
function renderTaskResults(view) {
  const { strings } = view;
  const tasks = view.resolution.tasks;
  if (!tasks.length) return `<div class="muted">${escapeHtml(strings.noTasks)}</div>`;
  const page = queryTasks(tasks, view.taskQuery);
  const summary = page.filtered ? fill(strings.filtered, { count: page.matched, total: page.total }) : `${page.total} ${strings.tasks}`;
  const reset = page.filtered ? `<button class="plain" data-action="reset-filters">${escapeHtml(strings.resetFilters)}</button>` : "";
  if (!page.matched) {
    return `<p class="muted">${escapeHtml(strings.noMatch)}</p>${reset}`;
  }
  const rows = page.groups.map(
    (group) => groupHeading(group, view.taskQuery.group, view) + group.rows.map(
      (task) => `<tr>
        <td>${escapeHtml(task.question || task.id)}<div class="muted small">${escapeHtml(task.id)}${task.lang ? ` \xB7 ${escapeHtml(languageLabel(task.lang, view.language))}` : ""}</div></td>
        <td>${task.grade === void 0 ? "" : escapeHtml(String(task.grade))}</td>
        <td>${escapeHtml(task.subject ? subjectLabel(task.subject, view.language, view.labels) : strings.none)}
          ${task.tags.map((tag) => `<span class="chip">${escapeHtml(topicLabel(tag, view.labels))}</span>`).join("")}</td>
        <td>${escapeHtml(kindLabel(task.kind, strings))}</td>
        <td>${task.privileges.length ? task.privileges.map((name) => `<span class="chip">${escapeHtml(name)}</span>`).join("") : `<span class="muted">${escapeHtml(strings.notUsed)}</span>`}</td>
        <td>${imageCell(task.id, task.image, strings)}</td>
      </tr>`
    ).join("")
  ).join("");
  const imageError = view.imageError ? `<pre class="error" role="alert">${escapeHtml(view.imageError)}</pre>` : "";
  return `${imageError}<div class="pager"><span class="muted">${escapeHtml(summary)}</span>${reset}</div>
    <div class="scroll"><table>
      <thead><tr>
        <th>${escapeHtml(strings.question)}</th>
        <th>${escapeHtml(strings.grade)}</th>
        <th>${escapeHtml(strings.subject)} / ${escapeHtml(strings.topics)}</th>
        <th>${escapeHtml(strings.kind)}</th>
        <th>${escapeHtml(strings.usedBy)}</th>
        <th>${escapeHtml(strings.image)}</th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="pager">
      <span class="muted">${escapeHtml(fill(strings.range, { from: page.from, to: page.to, count: page.matched }))}</span>
      <span class="buttons">
        <button class="plain" data-action="page" data-page="${page.page - 1}"${page.page <= 1 ? " disabled" : ""}>${escapeHtml(strings.previous)}</button>
        <span>${escapeHtml(fill(strings.pageOf, { page: page.page, pages: page.pages }))}</span>
        <button class="plain" data-action="page" data-page="${page.page + 1}"${page.page >= page.pages ? " disabled" : ""}>${escapeHtml(strings.next)}</button>
      </span>
    </div>`;
}
function imageCell(taskId, image, strings) {
  const id = escapeHtml(taskId);
  const upload = `<label class="file small">${escapeHtml(strings.imageAdd)}
    <input type="file" accept="${IMAGE_ACCEPT}" data-image="${id}"></label>`;
  if (!image) return upload;
  return `<img class="thumb" src="${escapeHtml(image)}" alt="" loading="lazy"
      style="max-width:64px;max-height:48px;border-radius:4px;display:block">
    <button class="plain small" data-action="image-remove" data-task="${id}">${escapeHtml(strings.imageRemove)}</button>`;
}
function renderTaskPage(view) {
  var _a, _b, _c;
  const { strings } = view;
  const toolbar = view.resolution.tasks.length ? renderTaskToolbar(view, taskOptions(view.resolution.tasks)) : "";
  return `<section class="block">
      <h2>${escapeHtml(strings.tasks)}</h2>
      ${toolbar}
      <div class="task-results">${renderTaskResults(view)}</div>
    </section>
    <section class="block task-generate">${renderGenerate(
    (_a = view.generate) != null ? _a : emptyGenerate(),
    strings,
    (_b = view.aiEntities) != null ? _b : [],
    view.language,
    view.labels
  )}</section>
    <section class="block task-exchange">${renderExchange((_c = view.exchange) != null ? _c : emptyExchange(), strings)}</section>`;
}

// src/panel-view.ts
var PANEL_TABS = [
  "overview",
  "children",
  "tasks",
  "rules",
  "rewards",
  "choreops",
  "parents"
];
function isPanelTab(value) {
  return typeof value === "string" && PANEL_TABS.includes(value);
}
var SETTINGS_PATH = "/config/integrations/integration/lerntausch";
function panelRenderKey(view) {
  return JSON.stringify({
    resolution: view.resolution,
    loading: view.loading,
    error: view.error,
    noRights: view.noRights,
    tab: view.tab,
    taskQuery: view.taskQuery,
    imageError: view.imageError
  });
}
function renderPanel(view) {
  const { strings, resolution } = view;
  const error = view.error ? `<div class="error" role="alert">${escapeHtml(strings.error)}: ${escapeHtml(
    view.error === "timeout" ? strings.timeout : view.error
  )}</div>` : "";
  const loading = view.loading ? `<div class="muted" role="status">${escapeHtml(strings.loading)}</div>` : "";
  const body = view.loading ? "" : view.noRights ? `<div class="muted">${escapeHtml(strings.noRights)}</div>` : view.error ? "" : renderBody2(resolution, view);
  return `<style>${PANEL_STYLE}</style>
    <div class="panel">
      <div class="head">
        <h1>${escapeHtml(strings.heading)}</h1>
        <button data-action="reload">${escapeHtml(strings.reload)}</button>
      </div>
      <p class="hint">${escapeHtml(strings.hint)}
        <a class="settings" href="${SETTINGS_PATH}" data-action="settings">${escapeHtml(strings.openSettings)}</a></p>
      ${error}${loading}${body}
    </div>`;
}
function counts(resolution) {
  return {
    overview: 0,
    children: resolution.children.length,
    tasks: resolution.tasks.length,
    rules: resolution.rules.length,
    rewards: resolution.rewards.length,
    choreops: resolution.choreopsLinks.length + resolution.choreopsRewards.length,
    parents: resolution.parents.length + resolution.approvers.length
  };
}
function tabLabel(tab, strings) {
  if (tab === "overview") return strings.tabOverview;
  if (tab === "choreops") return strings.tabChoreops;
  return strings[tab];
}
function renderBody2(resolution, view) {
  var _a;
  const { strings } = view;
  if (!resolution.isParent) {
    return `<div class="muted">${escapeHtml(strings.noRights)}</div>`;
  }
  const numbers = counts(resolution);
  const empty = Object.values(numbers).every((count) => count === 0);
  if (empty) {
    return `<div class="block"><div class="muted">${escapeHtml(strings.empty)}</div></div>`;
  }
  const active = (_a = view.tab) != null ? _a : "overview";
  const tabs = PANEL_TABS.map((tab) => {
    const count = tab === "overview" ? "" : `<span class="count">${numbers[tab]}</span>`;
    return `<button role="tab" data-action="tab" data-tab="${tab}" aria-selected="${tab === active ? "true" : "false"}">${escapeHtml(tabLabel(tab, strings))}${count}</button>`;
  }).join("");
  return `<nav class="tabs" role="tablist" aria-label="${escapeHtml(strings.pages)}">${tabs}</nav>
    ${renderPage(active, resolution, view, numbers)}`;
}
function renderPage(tab, resolution, view, numbers) {
  switch (tab) {
    case "children":
      return renderChildren(resolution.children, view);
    case "tasks":
      return renderTaskPage(view);
    case "rules":
      return renderRules(resolution.rules, view);
    case "rewards":
      return renderRewards(resolution.rewards, view);
    case "choreops":
      return renderLinks(resolution.choreopsLinks, view) + renderChoreOpsRewards(resolution.choreopsRewards, view);
    case "parents":
      return renderParents(resolution.parents, view) + renderApprovers(resolution.approvers, view);
    default:
      return renderOverview(resolution, view, numbers);
  }
}
function renderOverview(resolution, view, numbers) {
  const { strings } = view;
  const tiles = PANEL_TABS.filter((tab) => tab !== "overview").map(
    (tab) => `<button data-action="tab" data-tab="${tab}">
        <span class="number">${numbers[tab]}</span>
        <span>${escapeHtml(tabLabel(tab, strings))}</span>
      </button>`
  ).join("");
  return `<p class="hint">${escapeHtml(strings.overviewHint)}</p>
    <div class="tiles">${tiles}</div>
    ${renderIssues(resolution.repairIssues, view)}`;
}

// src/panel-strings.ts
var DE2 = __spreadProps(__spreadValues({}, TASK_TOOLS_DE), {
  heading: "LernTausch",
  reload: "Neu laden",
  hint: "Diese Seite zeigt, was dieser Eintrag eingerichtet hat.",
  loading: "Lade \u2026",
  error: "Fehler",
  noRights: "Diese Seite zeigt die Konfiguration eines Elternteils. Bitte mit einem Elternkonto anmelden.",
  timeout: "Die Antwort hat zu lange gedauert.",
  empty: "Dieser Eintrag hat noch nichts eingerichtet.",
  children: "Kinder",
  tasks: "Aufgaben",
  rules: "Regeln",
  rewards: "Pr\xE4mien",
  choreopsLinks: "ChoreOps-Zuordnungen",
  choreopsRewards: "ChoreOps-Pr\xE4mien",
  parents: "Elternteile",
  approvers: "Freigabeberechtigte Konten",
  repairIssues: "Hinweise",
  name: "Name",
  account: "Konto",
  noAccount: "nicht verkn\xFCpft",
  grade: "Klasse",
  birthYear: "Geburtsjahr",
  schoolType: "Schulart",
  question: "Frage",
  kind: "Art",
  privilege: "Privileg",
  ruleTasks: "Aufgaben",
  attempts: "Versuche",
  expiry: "G\xFCltigkeit",
  lockout: "Sperre",
  approval: "Best\xE4tigung durch ein Elternteil",
  noApproval: "ohne Best\xE4tigung",
  entity: "Entit\xE4t",
  action: "Aktion",
  value: "Wert",
  revert: "Gegenaktion",
  child: "Kind",
  choreopsUser: "ChoreOps-Nutzer",
  choreopsReward: "ChoreOps-Belohnung",
  approverName: "ChoreOps-Approver",
  cost: "Kosten",
  bonus: "Bonus",
  notify: "Benachrichtigung",
  notifyEnabled: "Benachrichtigung aktiv",
  ownView: "eigene Ansicht",
  on: "an",
  off: "aus",
  none: "\u2014",
  noChildren: "Keine Kinder eingerichtet.",
  noTasks: "Keine Aufgaben eingerichtet.",
  noRules: "Keine Regeln eingerichtet.",
  noRewards: "Keine Pr\xE4mien eingerichtet.",
  noLinks: "Keine ChoreOps-Zuordnungen eingerichtet.",
  noChoreOpsRewards: "Keine ChoreOps-Pr\xE4mien eingerichtet.",
  noParents: "Keine Elternteile eingerichtet.",
  noApprovers: "Keine weiteren freigabeberechtigten Konten.",
  tabOverview: "\xDCbersicht",
  tabChoreops: "ChoreOps",
  pages: "Bereiche",
  openSettings: "\xC4ndern unter \u201EKonfigurieren\u201C (Kinder, Aufgaben, Regeln, Pr\xE4mien, Eltern)",
  overviewHint: "W\xE4hle einen Bereich, um alle Eintr\xE4ge zu sehen.",
  search: "Suchen",
  searchPlaceholder: "Frage, Id oder Thema \u2026",
  subject: "Fach",
  topics: "Themen",
  allSubjects: "Alle F\xE4cher",
  noSubject: "Ohne Fach",
  allGrades: "Alle Klassen",
  noGrade: "Ohne Klasse",
  gradeN: "Klasse %grade%",
  allKinds: "Alle Arten",
  allTopics: "Alle Themen",
  groupBy: "Gruppieren nach",
  groupNone: "nicht gruppieren",
  usedBy: "Verwendet in",
  notUsed: "keiner Regel",
  range: "%from%\u2013%to% von %count%",
  filtered: "%count% von %total% Aufgaben passen",
  noMatch: "Keine Aufgabe passt zu den Filtern.",
  resetFilters: "Filter zur\xFCcksetzen",
  previous: "Zur\xFCck",
  next: "Weiter",
  pageOf: "Seite %page% von %pages%",
  perPage: "pro Seite",
  more: "\u2026 und %count% weitere",
  kindMath: "Rechnen",
  kindMc: "Auswahl",
  kindVocab: "Kurzantwort",
  exchange: "Aufgaben austauschen",
  exchangeHint: "Exportiert alle Aufgaben als lerntausch.tasks-Datei oder importiert eine. Jede Aufgabe braucht genau eine eindeutige L\xF6sung; ein Dokument mit einem Fehler wird ganz abgelehnt. Vorhandene Aufgaben werden erg\xE4nzt oder aktualisiert, nie gel\xF6scht.",
  exportJson: "Als JSON exportieren",
  exportCsv: "Als CSV exportieren",
  exportDone: "Gespeichert als %name%.",
  exchangeSkipped: "%count% Aufgaben ohne eindeutige L\xF6sung wurden nicht exportiert:",
  importDocument: "Dokument zum Importieren (JSON oder CSV)",
  importFile: "Datei w\xE4hlen",
  importCheck: "Pr\xFCfen",
  importRun: "Importieren",
  exchangeChecked: "Pr\xFCfung bestanden: %tasks% Aufgaben, davon %created% neu und %updated% zum Aktualisieren. Noch nichts gespeichert.",
  exchangeImported: "Importiert: %tasks% Aufgaben, davon %created% neu und %updated% aktualisiert."
});
var EN2 = __spreadProps(__spreadValues({}, TASK_TOOLS_EN), {
  heading: "LernTausch",
  reload: "Reload",
  hint: "This page shows what this entry has set up.",
  loading: "Loading \u2026",
  error: "Error",
  noRights: "This page shows the configuration of a parent. Please sign in with a parent account.",
  timeout: "The answer took too long.",
  empty: "This entry has not set anything up yet.",
  children: "Children",
  tasks: "Tasks",
  rules: "Rules",
  rewards: "Rewards",
  choreopsLinks: "ChoreOps mappings",
  choreopsRewards: "ChoreOps rewards",
  parents: "Parents",
  approvers: "Accounts that may approve",
  repairIssues: "Notes",
  name: "Name",
  account: "Account",
  noAccount: "not linked",
  grade: "Class",
  birthYear: "Birth year",
  schoolType: "School type",
  question: "Question",
  kind: "Kind",
  privilege: "Privilege",
  ruleTasks: "Tasks",
  attempts: "Attempts",
  expiry: "Validity",
  lockout: "Lockout",
  approval: "Confirmation by a parent",
  noApproval: "no confirmation",
  entity: "Entity",
  action: "Action",
  value: "Value",
  revert: "Reverse action",
  child: "Child",
  choreopsUser: "ChoreOps user",
  choreopsReward: "ChoreOps reward",
  approverName: "ChoreOps approver",
  cost: "Cost",
  bonus: "Bonus",
  notify: "Notification",
  notifyEnabled: "Notification on",
  ownView: "own view",
  on: "on",
  off: "off",
  none: "\u2014",
  noChildren: "No children configured.",
  noTasks: "No tasks configured.",
  noRules: "No rules configured.",
  noRewards: "No rewards configured.",
  noLinks: "No ChoreOps mappings configured.",
  noChoreOpsRewards: "No ChoreOps rewards configured.",
  noParents: "No parents configured.",
  noApprovers: "No further accounts that may approve.",
  tabOverview: "Overview",
  tabChoreops: "ChoreOps",
  pages: "Sections",
  openSettings: "Change under \u201CConfigure\u201D (children, tasks, rules, rewards, parents)",
  overviewHint: "Pick a section to see all of its entries.",
  search: "Search",
  searchPlaceholder: "Question, id or topic \u2026",
  subject: "Subject",
  topics: "Topics",
  allSubjects: "All subjects",
  noSubject: "No subject",
  allGrades: "All classes",
  noGrade: "No class",
  gradeN: "Class %grade%",
  allKinds: "All kinds",
  allTopics: "All topics",
  groupBy: "Group by",
  groupNone: "no grouping",
  usedBy: "Used by",
  notUsed: "no rule",
  range: "%from%\u2013%to% of %count%",
  filtered: "%count% of %total% tasks match",
  noMatch: "No task matches the filters.",
  resetFilters: "Reset filters",
  previous: "Previous",
  next: "Next",
  pageOf: "Page %page% of %pages%",
  perPage: "per page",
  more: "\u2026 and %count% more",
  kindMath: "Arithmetic",
  kindMc: "Multiple choice",
  kindVocab: "Short answer",
  exchange: "Exchange tasks",
  exchangeHint: "Exports every task as a lerntausch.tasks file or imports one. Every task needs exactly one unambiguous solution; a document with one error is refused as a whole. Existing tasks are added to or updated, never deleted.",
  exportJson: "Export as JSON",
  exportCsv: "Export as CSV",
  exportDone: "Saved as %name%.",
  exchangeSkipped: "%count% tasks without an unambiguous solution were not exported:",
  importDocument: "Document to import (JSON or CSV)",
  importFile: "Choose a file",
  importCheck: "Check",
  importRun: "Import",
  exchangeChecked: "Check passed: %tasks% tasks, %created% new and %updated% to update. Nothing saved yet.",
  exchangeImported: "Imported: %tasks% tasks, %created% new and %updated% updated."
});
function panelStringsFor(language, overrides) {
  const base = (language || "en").toLowerCase().startsWith("de") ? DE2 : EN2;
  if (!overrides) return base;
  const strings = __spreadValues({}, base);
  for (const [field, value] of Object.entries(overrides)) {
    if (typeof value === "string" && value) {
      strings[field] = value;
    }
  }
  return strings;
}

// src/panel.ts
var GET_CONFIG = "lerntausch/get_config";
var READ_TIMEOUT_MS = 1e4;
function isUnauthorized(error) {
  if (!error || typeof error !== "object") return false;
  const record = error;
  const code = typeof record.code === "string" ? record.code.toLowerCase() : "";
  if (code === "unauthorized") return true;
  const message = typeof record.message === "string" ? record.message.toLowerCase() : "";
  return message.includes("unauthorized");
}
var LernTauschPanel = class extends HTMLElement {
  constructor() {
    super();
    this._resolution = resolvePanel(void 0);
    /** The viewer is not a parent: the command refused them. */
    this._noRights = false;
    /** A read is in flight. */
    this._pending = false;
    /** The frontend is not connected yet: the read waits for the connection. */
    this._waiting = false;
    /** The last read did not answer: it is not repeated on every change. */
    this._failed = false;
    this._loaded = false;
    this._renderKey = "";
    /**
     * The number of the read that is running.
     *
     * Every read gets a number of its own: a read that answers after a newer
     * read started is dropped -- its document belongs to an older state of the
     * entry.
     */
    this._readId = 0;
    /**
     * The strings of Home Assistant (the same pattern the card uses).
     *
     * They arrive asynchronously: until they are there the panel shows its
     * built-in fallback.
     */
    this._strings = new PanelStringsLoader();
    /** The page the parent is on. */
    this._tab = readTab();
    /** The search and filters of the task page. */
    this._taskQuery = defaultTaskQuery();
    /** The task exchange (AP81): an import that wrote reads the configuration again. */
    this._exchange = new TaskExchange(
      () => this._renderExchange(),
      () => void this._load(true)
    );
    /** The task generator: accepted tasks are imported, then the page reads again. */
    this._generator = new TaskGenerator(
      () => this._renderBlock(".task-generate", () => {
        var _a;
        const view = this._view();
        return renderGenerate(this._generator.state, view.strings, (_a = view.aiEntities) != null ? _a : [], view.language, view.labels);
      }),
      () => void this._load(true)
    );
    const root = this.attachShadow({ mode: "open" });
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("input", (event) => this._onInput(event));
    root.addEventListener("change", (event) => this._onInput(event));
  }
  /**
   * The panel was attached (again).
   *
   * The frontend keeps the element while the parent is on another page -- for
   * example adding a child under "Configure". Coming back reads the document
   * again, so the new child is there without pressing "Reload".
   */
  connectedCallback() {
    if (this._loaded) void this._load(true);
  }
  /** Home Assistant hands the panel a fresh ``hass`` on every change. */
  set hass(hass) {
    var _a;
    const wasConnected = ((_a = this._hass) == null ? void 0 : _a.connected) !== false;
    this._hass = hass;
    void this._loadStrings();
    if (wasConnected !== (hass.connected !== false)) {
      this._failed = false;
      this._waiting = false;
    }
    void this._load();
  }
  /** The panel the frontend created, with the config the backend registered. */
  set panel(panel) {
    this._panel = panel;
    const entryId = this._entryId();
    if (entryId !== this._loadedEntryId) {
      this._loaded = false;
      void this._load();
    }
  }
  /** The id of the entry the panel belongs to, if the backend named one. */
  _entryId() {
    var _a, _b;
    const entryId = (_b = (_a = this._panel) == null ? void 0 : _a.config) == null ? void 0 : _b.config_entry_id;
    return typeof entryId === "string" && entryId.trim() !== "" ? entryId.trim() : void 0;
  }
  _language() {
    var _a;
    return ((_a = this._hass) == null ? void 0 : _a.language) || "en";
  }
  /**
   * Load the strings of the panel from Home Assistant.
   *
   * The load is **asynchronous**: the panel shows its built-in fallback until
   * the translations arrive, and renders again once they are there. The load
   * itself happens once per language (the loader knows that).
   */
  async _loadStrings() {
    const hass = this._hass;
    if (!hass) return;
    if (!await this._strings.load(hass, this._language())) return;
    this._renderKey = "";
    this._render();
  }
  /**
   * Read the configuration of the entry.
   *
   * The command is the one the panel owns: it answers with the configuration
   * of the entry -- the children, the tasks, the rules, the rewards, the
   * ChoreOps mappings and the parents -- and it is parent-only, so a viewer
   * without the parent's rights is refused instead of served.
   *
   * The read is **bounded**: it has a deadline, and a new read supersedes a
   * pending one. Both matter, because a read that is never answered would
   * leave the page on "Lade …" for ever.
   */
  async _load(force = false) {
    const hass = this._hass;
    if (!hass) return;
    if (!force && (this._pending || this._loaded || this._failed)) return;
    if (hass.connected === false) {
      this._waiting = true;
      this._render();
      return;
    }
    this._waiting = false;
    this._pending = true;
    this._failed = false;
    this._error = void 0;
    this._noRights = false;
    const id = ++this._readId;
    this._render();
    try {
      const message = { type: GET_CONFIG };
      const entryId = this._entryId();
      if (entryId) message.config_entry_id = entryId;
      const document2 = await this._read(hass, message);
      if (id !== this._readId) return;
      this._resolution = resolvePanel(document2);
      this._loadedEntryId = entryId;
      this._loaded = true;
      this._error = void 0;
      this._noRights = false;
    } catch (error) {
      if (id !== this._readId) return;
      this._failed = true;
      if (isUnauthorized(error)) {
        this._noRights = true;
        this._error = void 0;
      } else {
        this._error = errorMessage(error);
        this._noRights = false;
      }
    } finally {
      if (id === this._readId) {
        this._pending = false;
        this._render();
      }
    }
  }
  /**
   * One read, with a deadline.
   *
   * The read is abandoned when it is not answered within
   * {@link READ_TIMEOUT_MS}: the caller reports the timeout as an error, so
   * the page says what happened and offers the read again.
   */
  async _read(hass, message) {
    let timer;
    const deadline = new Promise((_resolve, reject) => {
      timer = setTimeout(() => {
        reject(new Error("timeout"));
      }, READ_TIMEOUT_MS);
    });
    try {
      return await Promise.race([hass.callWS(message), deadline]);
    } finally {
      if (timer !== void 0) clearTimeout(timer);
    }
  }
  _view() {
    return {
      strings: panelStringsFor(this._language(), this._strings.overrides),
      resolution: this._resolution,
      loading: this._pending || this._waiting,
      error: this._error,
      noRights: this._noRights,
      language: this._language(),
      tab: this._tab,
      taskQuery: this._taskQuery,
      labels: this._strings.labels,
      exchange: this._exchange.state,
      generate: this._generator.state,
      aiEntities: aiTaskEntities(this._hass),
      imageError: this._imageError
    };
  }
  /** Render the panel. */
  _render() {
    const root = this.shadowRoot;
    if (!root) return;
    const view = this._view();
    const key = panelRenderKey(view);
    if (key === this._renderKey) return;
    this._renderKey = key;
    root.innerHTML = renderPanel(view);
  }
  /**
   * Render the results of the task page only.
   *
   * The toolbar stays as it is, so the search field keeps its focus and caret
   * while the parent types. Without the container the whole panel renders.
   */
  _renderResults() {
    var _a;
    const container = (_a = this.shadowRoot) == null ? void 0 : _a.querySelector(".task-results");
    if (!container) {
      this._render();
      return;
    }
    const view = this._view();
    this._renderKey = panelRenderKey(view);
    container.innerHTML = renderTaskResults(view);
  }
  /** Render the exchange block only, so the pasted text keeps its caret. */
  _renderExchange() {
    this._renderBlock(".task-exchange", () => renderExchange(this._exchange.state, this._view().strings));
  }
  /** Render one block of the task page only; the whole panel when it is not there. */
  _renderBlock(selector, markup) {
    var _a;
    const container = (_a = this.shadowRoot) == null ? void 0 : _a.querySelector(selector);
    if (container) {
      container.innerHTML = markup();
      return;
    }
    this._renderKey = "";
    this._render();
  }
  /** Store (a picked file) or remove (``null``) the picture of a task, then read again. */
  async _setImage(taskId, file) {
    const hass = this._hass;
    if (!hass || !taskId) return;
    this._imageError = await setTaskImage(hass, this._entryId(), taskId, file, this._view().strings);
    if (this._imageError) this._renderResults();
    else void this._load(true);
  }
  /** Export or import tasks (AP81). */
  _onExchange(action, element) {
    const hass = this._hass;
    if (!hass) return;
    const strings = this._view().strings;
    if (action === "export-tasks") {
      const format = element.dataset.format === "csv" ? "csv" : "json";
      void this._exchange.exportTasks(hass, this._entryId(), format, strings);
    } else {
      void this._exchange.importTasks(hass, this._entryId(), element.dataset.dryRun !== "false", strings);
    }
  }
  _onClick(event) {
    var _a;
    const target2 = event.target;
    if (!target2) return;
    const element = target2.closest("[data-action]");
    const action = element == null ? void 0 : element.dataset.action;
    if (action === "reload") void this._load(true);
    else if ((action === "export-tasks" || action === "import-tasks") && element) {
      this._onExchange(action, element);
    } else if (action === "gen-run" && this._hass) void this._generator.generate(this._hass, this._entryId());
    else if (action === "gen-accept" && this._hass) {
      void this._generator.accept(this._hass, this._entryId(), this._view().strings);
    } else if (action === "gen-discard") this._generator.discard();
    else if (action === "image-remove") void this._setImage((_a = element == null ? void 0 : element.dataset.task) != null ? _a : "", null);
    else if (action === "tab" && isPanelTab(element == null ? void 0 : element.dataset.tab)) this._showTab(element.dataset.tab);
    else if (action === "page") {
      this._taskQuery = __spreadProps(__spreadValues({}, this._taskQuery), { page: Number(element == null ? void 0 : element.dataset.page) || 1 });
      this._renderResults();
    } else if (action === "reset-filters") {
      this._taskQuery = __spreadProps(__spreadValues({}, defaultTaskQuery()), { group: this._taskQuery.group, pageSize: this._taskQuery.pageSize });
      this._renderKey = "";
      this._render();
    } else if (action === "settings") {
      event.preventDefault();
      navigate(SETTINGS_PATH);
    }
  }
  /** Show one page and remember it in the URL's hash. */
  _showTab(tab) {
    this._tab = tab;
    writeTab(tab);
    this._render();
  }
  /** A filter of the task page changed. */
  _onInput(event) {
    var _a, _b, _c, _d, _e, _f;
    const target2 = event.target;
    const exchange = (_a = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _a.exchange;
    if (target2 && exchange) {
      this._onExchangeInput(exchange, target2, event.type);
      return;
    }
    const gen = (_b = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _b.gen;
    if (target2 && gen) {
      this._generator.set(gen, target2);
      return;
    }
    const image = (_c = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _c.image;
    if (target2 && image) {
      const file = (_d = target2.files) == null ? void 0 : _d[0];
      if (event.type === "change" && file) void this._setImage(image, file);
      return;
    }
    const filter = (_e = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _e.filter;
    if (!target2 || !filter) return;
    const value = String((_f = target2.value) != null ? _f : "");
    const query = __spreadProps(__spreadValues({}, this._taskQuery), { page: 1 });
    if (filter === "search") {
      if (event.type !== "input" || value === query.search) return;
      this._taskQuery = __spreadProps(__spreadValues({}, query), { search: value });
      this._renderResults();
      return;
    }
    if (filter === "group") query.group = value;
    else if (filter === "pageSize") query.pageSize = Number(value) || query.pageSize;
    else if (["subject", "grade", "kind", "topic", "lang"].includes(filter)) {
      query[filter] = value;
    } else return;
    this._taskQuery = query;
    this._renderResults();
  }
  /** The pasted text or a picked file of the exchange block. */
  _onExchangeInput(field, target2, type) {
    var _a, _b;
    if (field === "text" && type === "input") {
      this._exchange.setText(String((_a = target2.value) != null ? _a : ""));
    } else if (field === "file" && type === "change") {
      const file = (_b = target2.files) == null ? void 0 : _b[0];
      if (file) void file.text().then((text2) => this._exchange.setText(text2, true));
    }
  }
};
function readTab() {
  const hash = typeof location === "undefined" ? "" : location.hash.replace(/^#/, "");
  return isPanelTab(hash) ? hash : "overview";
}
function writeTab(tab) {
  if (typeof history === "undefined" || typeof location === "undefined") return;
  history.replaceState(history.state, "", `${location.pathname}${location.search}#${tab}`);
}
function navigate(path) {
  if (typeof history === "undefined" || typeof window === "undefined") return;
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}

// src/index.ts
customElements.define(CARD_TYPE, LernTauschCardsCard);
customElements.define(FEATURE_TYPE, LernTauschProgressFeature);
customElements.define(PANEL_TYPE, LernTauschPanel);
var browserWindow = window;
var customCards = browserWindow.customCards || [];
browserWindow.customCards = customCards;
customCards.push({
  type: CARD_TYPE,
  name: "LernTausch",
  // The description follows the language of the browser (AP50): it used to be
  // a hard-wired English sentence, so a German dashboard offered an English
  // card.
  description: pickerDescription(navigator.language),
  preview: false,
  // The version is in the URL, so a card that is loaded out of a stale module
  // still points a user at the docs of the build they actually got.
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`
});
var customCardFeatures = browserWindow.customCardFeatures || [];
browserWindow.customCardFeatures = customCardFeatures;
customCardFeatures.push({
  type: FEATURE_TYPE,
  name: "LernTausch",
  isSupported: isProgressSupported,
  // The feature has no options of its own: it shows the status sensor the
  // card is about.
  configurable: false
});

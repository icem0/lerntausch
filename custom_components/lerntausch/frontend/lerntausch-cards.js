/*! LernTausch dashboard module -- built from frontend/src by tsup.
 * Version 0.17.2: the integration registers it as
 * /lerntausch/frontend/lerntausch-cards.js?v=0.17.2, and that query is the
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

// src/card-exercise-strings.ts
var EXERCISE_CARD_DE = {
  exerciseProgress: "%name%: %right% von %required% richtig, noch %left% Aufgaben",
  exercisePassed: "%name%: Geschafft!",
  exerciseReward: "Belohnung: %reward%",
  exerciseFailed: "%name%: Nicht geschafft.",
  exerciseRetry: "Neuer Anlauf ab %time%",
  exerciseExpired: "%name%: Zeit abgelaufen, die n\xE4chste Runde startet neu.",
  statExercise: "\xDCbung",
  statPassed: "bestanden",
  statFailed: "nicht bestanden",
  statExpired: "verfallen"
};
var EXERCISE_CARD_EN = {
  exerciseProgress: "%name%: %right% of %required% right, %left% tasks to go",
  exercisePassed: "%name%: Done!",
  exerciseReward: "Reward: %reward%",
  exerciseFailed: "%name%: Not passed.",
  exerciseRetry: "New try from %time%",
  exerciseExpired: "%name%: time is up, the next round starts anew.",
  statExercise: "Exercise",
  statPassed: "passed",
  statFailed: "not passed",
  statExpired: "expired"
};
var EXERCISE_CARD_NAMES = {
  exerciseProgress: "exercise_progress",
  exercisePassed: "exercise_passed",
  exerciseReward: "exercise_reward",
  exerciseFailed: "exercise_failed",
  exerciseRetry: "exercise_retry",
  exerciseExpired: "exercise_expired",
  statExercise: "stat_exercise",
  statPassed: "stat_passed",
  statFailed: "stat_failed",
  statExpired: "stat_expired"
};

// src/card-model.ts
var CARD_TYPE = "lerntausch-cards";
var DOMAIN = "lerntausch";
var DE = __spreadProps(__spreadValues({}, EXERCISE_CARD_DE), {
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
});
var EN = __spreadProps(__spreadValues({}, EXERCISE_CARD_EN), {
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
});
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
function answerText(given, options2) {
  if (options2 && options2.length > 0) {
    const values = Array.isArray(given) ? given : [given];
    return values.map((value) => optionText(value, options2)).join(", ");
  }
  return rawText(given);
}
function optionText(value, options2) {
  if (typeof value === "number" && Number.isInteger(value) && value >= 0 && value < options2.length) {
    return options2[value];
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
function withEntityStatus(status4, entity) {
  return __spreadProps(__spreadValues({}, status4 != null ? status4 : { phase: "", locked: false }), {
    phase: entity.phase,
    locked: entity.locked,
    attempts: entity.attempts,
    maxAttempts: entity.maxAttempts,
    dueAt: entity.dueAt
  });
}
function withPersonStatus(status4, person) {
  var _a;
  return __spreadProps(__spreadValues({}, status4 != null ? status4 : { phase: "", locked: false }), {
    name: person == null ? void 0 : person.name,
    grade: person == null ? void 0 : person.grade,
    schoolType: person == null ? void 0 : person.schoolType,
    lockedUntil: (_a = person == null ? void 0 : person.lockedUntil) != null ? _a : null,
    exercise: person == null ? void 0 : person.exercise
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
function slugify(text4) {
  return text4.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-zA-Z0-9]+/g, "_").replace(/^_+|_+$/g, "").toLowerCase();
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
    const status4 = statusFromEntity(hass, this.statusEntity);
    if (!status4) return;
    this.status = withEntityStatus(this.status, status4);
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

// src/card-exercise.ts
function whole(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}
function exerciseFrom(wire) {
  if (!wire || typeof wire !== "object" || typeof wire.status !== "string") return void 0;
  return {
    name: typeof wire.exercise === "string" ? wire.exercise : "",
    status: wire.status,
    right: whole(wire.right),
    required: whole(wire.required),
    left: whole(wire.left),
    count: whole(wire.count),
    reward: typeof wire.reward === "string" ? wire.reward : "",
    retryAt: typeof wire.retry_at === "string" ? wire.retry_at : void 0
  };
}
function fill(template, values) {
  return template.replace(/%(\w+)%/g, (whole3, key) => key in values ? String(values[key]) : whole3);
}
function renderExercise(progress, strings, language) {
  if (!progress || progress.status === "not_started") return "";
  const values = { name: progress.name, right: progress.right, required: progress.required, left: progress.left };
  let line = fill(strings.exerciseProgress, values);
  let tone = "";
  if (progress.status === "passed") {
    line = fill(strings.exercisePassed, values);
    if (progress.reward) line += ` ${fill(strings.exerciseReward, { reward: progress.reward })}`;
    tone = " ok";
  } else if (progress.status === "failed") {
    line = fill(strings.exerciseFailed, values);
    if (progress.retryAt) line += ` ${fill(strings.exerciseRetry, { time: formatTime(progress.retryAt, language) })}`;
    tone = " no";
  } else if (progress.status === "expired") {
    line = fill(strings.exerciseExpired, values);
  }
  return `<div class="exercise${tone}" role="status">${escapeHtml(line)}</div>`;
}
function tallyExercises(runs, names2 = {}) {
  var _a;
  const rows = /* @__PURE__ */ new Map();
  for (const run2 of Array.isArray(runs) ? runs : []) {
    const id = typeof (run2 == null ? void 0 : run2.exercise_id) === "string" ? run2.exercise_id : "";
    if (!id || !["passed", "failed", "expired"].includes(String(run2.status))) continue;
    const row = (_a = rows.get(id)) != null ? _a : { name: names2[id] || id, passed: 0, failed: 0, expired: 0 };
    row[run2.status] += 1;
    rows.set(id, row);
  }
  return [...rows.values()];
}

// src/card-statistics.ts
var DAY_MS = 24 * 60 * 60 * 1e3;
function resolveStatistics(state, now) {
  var _a, _b;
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
    const results = state.results.filter(
      (result) => (result == null ? void 0 : result.child_id) === childId && !(result.correct !== true && result.attempts === 0)
    );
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
  const exercises = tallyExercises(state.exercise_runs, (_b = state.exercise_progress) == null ? void 0 : _b.exercises);
  return { present: true, children: rows, exercises };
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
  const source2 = nested && typeof nested === "object" ? nested : raw;
  return {
    child_entity: optionalText(source2.child_entity, "child_entity"),
    child_id: optionalText(source2.child_id, "child_id"),
    pin: optionalText(source2.pin, "pin"),
    title: optionalText(source2.title, "title"),
    show_approvals: optionalBoolean(source2.show_approvals, "show_approvals"),
    show_statistics: optionalBoolean(source2.show_statistics, "show_statistics")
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
var STRING_NAMES = __spreadProps(__spreadValues({}, EXERCISE_CARD_NAMES), {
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
});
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
  const status4 = childStatusFrom(state, role, childId);
  return { childId, role, canOffer, challenge, status: status4 };
}
function childStatusFrom(state, role, childId) {
  var _a, _b, _c;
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
    lockedUntil: typeof child.locked_until === "string" ? child.locked_until : null,
    exercise: exerciseFrom((_c = (_b = state == null ? void 0 : state.exercise_progress) == null ? void 0 : _b.children) == null ? void 0 : _c[childId])
  };
}
function statusFromChildView(status4) {
  if (!status4) return void 0;
  return {
    name: trimmed2(status4.child_name),
    grade: typeof status4.grade === "number" ? status4.grade : void 0,
    schoolType: trimmed2(status4.school_type),
    lockedUntil: typeof status4.locked_until === "string" ? status4.locked_until : null,
    exercise: exerciseFrom(status4.exercise)
  };
}
function openChallengeFromChildView(open) {
  const usable = (open != null ? open : []).filter((item2) => Boolean(item2 == null ? void 0 : item2.challenge_id));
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
    (item2) => isOpenFor(item2, childId) && !resolved.has(item2.challenge_id)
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
  const text4 = value.trim();
  return /^(\/(?!\/)|https:\/\/)/.test(text4) ? text4 : void 0;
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
  .exercise { margin: 6px 0; padding: 6px 10px; border-radius: 8px; background: var(--secondary-background-color, rgba(127,127,127,0.1)); font-size: 0.95rem; }
  .exercise.ok { color: var(--success-color, #2e7d32); font-weight: 600; }
  .exercise.no { color: var(--error-color); }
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
      <div class="approval-meta">${meta.map((item2) => `<span>${escapeHtml(item2)}</span>`).join("")}</div>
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
      ${renderExerciseTable(statistics, strings)}
      <div class="stats-note">${escapeHtml(strings.statNote)}</div>
    </div>`;
}
function renderExerciseTable(statistics, strings) {
  var _a;
  const rows = (_a = statistics.exercises) != null ? _a : [];
  if (!rows.length) return "";
  const head = [strings.statExercise, strings.statPassed, strings.statFailed, strings.statExpired].map((label) => `<th scope="col">${escapeHtml(label)}</th>`).join("");
  const body = rows.map(
    (row) => `<tr><th scope="row">${escapeHtml(row.name)}</th><td>${row.passed}</td><td>${row.failed}</td><td>${row.expired}</td></tr>`
  ).join("");
  return `<table class="stats-exercises"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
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
  const { strings, status: status4 } = view;
  const name = (status4 == null ? void 0 : status4.name) || view.title || view.childId;
  const phase = (status4 == null ? void 0 : status4.phase) ? strings.phases[status4.phase] || status4.phase : "";
  const meta = [];
  if (typeof (status4 == null ? void 0 : status4.attempts) === "number" && typeof (status4 == null ? void 0 : status4.maxAttempts) === "number") {
    meta.push(`${strings.attempts} ${status4.attempts}/${status4.maxAttempts}`);
  }
  if (status4 == null ? void 0 : status4.dueAt) meta.push(`${strings.due} ${formatTime(status4.dueAt, view.language)}`);
  const verdict = view.verdict === void 0 ? "" : `<div class="verdict ${view.verdict ? "ok" : "no"}" role="status" aria-live="polite">${escapeHtml(
    view.verdict ? strings.correct : strings.wrong
  )}</div>`;
  const locked = (status4 == null ? void 0 : status4.locked) && status4.lockedUntil ? `<div class="locked">${escapeHtml(strings.locked)} ${escapeHtml(
    formatTime(status4.lockedUntil, view.language)
  )}</div>` : "";
  const error = view.error ? `<div class="error">${escapeHtml(strings.error)}: ${escapeHtml(view.error)}</div>` : "";
  const grade = (status4 == null ? void 0 : status4.grade) !== void 0 ? `<span class="grade">${escapeHtml(strings.grade)} ${status4.grade}</span>` : "";
  const school = (status4 == null ? void 0 : status4.schoolType) !== void 0 ? `<span class="school">${escapeHtml(strings.schoolType)} ${escapeHtml(
    schoolTypeLabel(status4.schoolType, view.language)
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
          <span class="badge ${(status4 == null ? void 0 : status4.locked) ? "bad" : ""}">${escapeHtml(phase)}</span>
        </div>
        ${meta.length ? `<div class="meta">${meta.map(escapeHtml).join("")}</div>` : ""}
        ${locked}
        ${view.unlocked ? renderExercise(status4 == null ? void 0 : status4.exercise, strings, view.language) : ""}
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
var MODULE_VERSION = "0.17.2";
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

// src/panel-sets-model.ts
function ids(value) {
  if (!Array.isArray(value)) return [];
  return value.map((item2) => typeof item2 === "string" ? item2.trim() : "").filter((item2) => item2 !== "");
}
function taskSetRow(set) {
  const id = typeof set.set_id === "string" ? set.set_id.trim() : "";
  const name = typeof set.name === "string" ? set.name.trim() : "";
  const childIds = ids(set.child_ids);
  return {
    id,
    name: name || id,
    enabled: set.enabled !== false,
    allChildren: typeof set.all_children === "boolean" ? set.all_children : !childIds.length,
    matchGrade: set.match_grade !== false,
    childIds,
    taskIds: ids(set.task_ids)
  };
}
function setReaches(set, childId) {
  return set.enabled && (set.allChildren || set.childIds.includes(childId));
}
function orphanIds(taskIds, sets) {
  const members = new Set(sets.reduce((all, set) => all.concat(set.taskIds), []));
  return taskIds.filter((id) => !members.has(id));
}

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
function fill2(template, values) {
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

// src/panel-rewards.ts
var CMD_SAVE_REWARD = "lerntausch/save_reward";
var CMD_DELETE_REWARD = "lerntausch/delete_reward";
var CMD_SAVE_CHOREOPS_CHILD = "lerntausch/save_choreops_child";
function text(value) {
  return typeof value === "string" ? value.trim() : "";
}
function names(value) {
  return Array.isArray(value) ? value.map(text).filter((one) => one !== "") : [];
}
function resolveRewardPage(document2) {
  var _a, _b, _c, _d, _e, _f, _g;
  const choreops = (_a = document2 == null ? void 0 : document2.choreops) != null ? _a : {};
  const instances = (Array.isArray(choreops.entries) ? choreops.entries : []).map((one) => ({
    id: text(one.entry_id),
    title: text(one.title) || text(one.entry_id),
    users: names(one.users),
    rewards: names(one.rewards),
    approvers: names(one.approvers)
  }));
  const choreopsRewards = new Map(
    ((_b = document2 == null ? void 0 : document2.choreops_rewards) != null ? _b : []).map((one) => [text(one.privilege), one])
  );
  const devices = new Map(((_c = document2 == null ? void 0 : document2.rewards) != null ? _c : []).map((one) => [text(one.privilege), one]));
  const privileges = [
    ...names(document2 == null ? void 0 : document2.reward_defs),
    ...((_d = document2 == null ? void 0 : document2.rules) != null ? _d : []).map((rule) => text(rule.privilege))
  ].filter((one, index, all) => one !== "" && all.indexOf(one) === index);
  const exercises = (_e = document2 == null ? void 0 : document2.exercises) != null ? _e : [];
  const items = privileges.map((privilege) => {
    const booked = choreopsRewards.get(privilege);
    const device = devices.get(privilege);
    const cost = booked == null ? void 0 : booked.cost_override;
    return {
      privilege,
      exercises: exercises.filter((one) => text(one.reward) === privilege).map((one) => text(one.name)),
      choreopsReward: text(booked == null ? void 0 : booked.reward_name),
      choreopsEntry: text(booked == null ? void 0 : booked.choreops_entry_id),
      cost: typeof cost === "number" ? String(cost) : "",
      device: device ? `${text(device.entity_id)} (${text(device.action)})` : ""
    };
  });
  const links = new Map(((_f = document2 == null ? void 0 : document2.choreops_links) != null ? _f : []).map((one) => [text(one.child_id), one]));
  const children = ((_g = document2 == null ? void 0 : document2.children) != null ? _g : []).map((child) => {
    const id = text(child.child_id);
    const link = links.get(id);
    return {
      childId: id,
      name: text(child.name) || id,
      entry: text(link == null ? void 0 : link.choreops_entry_id),
      user: text(link == null ? void 0 : link.user_name),
      approver: text(link == null ? void 0 : link.approver_name)
    };
  });
  return { installed: choreops.installed === true, instances, items, children };
}
function emptyRewards() {
  return { childForms: {}, busy: false };
}
function childForm(state, page, child) {
  var _a;
  const open = state.childForms[child.childId];
  if (open) return open;
  const entry = child.entry || ((_a = page.instances[0]) == null ? void 0 : _a.id) || "";
  const instance = page.instances.find((one) => one.id === entry);
  const user = child.user || (instance == null ? void 0 : instance.users.find((one) => one.toLowerCase() === child.name.toLowerCase())) || "";
  const approver = child.approver || ((instance == null ? void 0 : instance.approvers.length) === 1 ? instance.approvers[0] : "");
  return { entry, user, approver };
}
var RewardEditor = class {
  constructor(render, changed) {
    this.render = render;
    this.changed = changed;
    this.state = emptyRewards();
  }
  set(patch) {
    this.state = __spreadValues(__spreadValues({}, this.state), patch);
    this.render();
  }
  /** A button of the page. */
  action(action, element, ctx) {
    var _a, _b;
    const page = ctx.resolution.rewardPage;
    const privilege = (_a = element.dataset.privilege) != null ? _a : "";
    if (action === "r-new") {
      const entry = page.instances.length === 1 ? page.instances[0].id : "";
      this.set({
        form: { existing: false, privilege: "", choreopsReward: "", choreopsEntry: entry, cost: "" },
        message: void 0,
        error: void 0
      });
    } else if (action === "r-edit") {
      const item2 = page.items.find((one) => one.privilege === privilege);
      if (!item2) return;
      const entry = item2.choreopsEntry || (page.instances.length === 1 ? page.instances[0].id : "");
      const { privilege: name, choreopsReward, cost } = item2;
      this.set({ form: { existing: true, privilege: name, choreopsReward, cost, choreopsEntry: entry }, message: void 0, error: void 0 });
    } else if (action === "r-cancel") this.set({ form: void 0, confirmDelete: void 0 });
    else if (action === "r-save") void this.save(ctx);
    else if (action === "r-delete") this.set({ confirmDelete: privilege });
    else if (action === "r-delete-yes") void this.remove(ctx, privilege);
    else if (action === "r-connect") void this.connect(ctx, (_b = element.dataset.child) != null ? _b : "");
  }
  /** A field of the page changed. */
  input(field, target2, ctx) {
    var _a;
    const value = String((_a = target2.value) != null ? _a : "");
    const form = this.state.form;
    if (["privilege", "choreopsReward", "choreopsEntry", "cost"].includes(field)) {
      if (form) this.state = __spreadProps(__spreadValues({}, this.state), { form: __spreadProps(__spreadValues({}, form), { [field]: value }) });
      if (field === "choreopsEntry") this.render();
    } else if (field.startsWith("child-")) {
      const page = ctx.resolution.rewardPage;
      const child = page.children.find((one) => one.childId === target2.dataset.child);
      if (!child) return;
      const key = field.slice("child-".length);
      const current = childForm(this.state, page, child);
      const next = key === "entry" ? { entry: value, user: "", approver: "" } : __spreadProps(__spreadValues({}, current), { [key]: value });
      this.set({ childForms: __spreadProps(__spreadValues({}, this.state.childForms), { [child.childId]: next }) });
    }
  }
  async call(ctx, message) {
    if (!ctx.hass) return false;
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: void 0, error: void 0 });
    try {
      await ctx.hass.callWS(message);
      return true;
    } catch (error) {
      this.set({ error: errorMessage(error) });
      return false;
    } finally {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false });
    }
  }
  async save(ctx) {
    const form = this.state.form;
    if (!form) return;
    const { strings } = ctx;
    const privilege = form.privilege.trim();
    if (!privilege) return this.set({ error: strings.rwNeedName });
    const message = {
      type: CMD_SAVE_REWARD,
      privilege,
      choreops_reward: form.choreopsReward
    };
    if (form.choreopsEntry) message.choreops_entry_id = form.choreopsEntry;
    const cost = form.cost.trim().replace(",", ".");
    if (form.choreopsReward) message.cost_override = cost === "" ? null : Number(cost);
    if (await this.call(ctx, message)) {
      this.set({ form: void 0, message: fill2(strings.rwSaved, { name: privilege }) });
      this.changed();
    }
  }
  async remove(ctx, privilege) {
    if (await this.call(ctx, { type: CMD_DELETE_REWARD, privilege })) {
      this.set({ confirmDelete: void 0, form: void 0, message: ctx.strings.rwDeleted });
      this.changed();
    }
  }
  async connect(ctx, childId) {
    var _a;
    const page = ctx.resolution.rewardPage;
    const child = page.children.find((one) => one.childId === childId);
    if (!child) return;
    const form = (_a = this.state.childForms[childId]) != null ? _a : childForm(this.state, page, child);
    const message = {
      type: CMD_SAVE_CHOREOPS_CHILD,
      child_id: childId,
      user_name: form.user,
      approver_name: form.approver
    };
    if (form.entry) message.choreops_entry_id = form.entry;
    if (await this.call(ctx, message)) {
      const rest = __spreadValues({}, this.state.childForms);
      delete rest[childId];
      this.set({ childForms: rest, message: fill2(ctx.strings.rwConnected, { name: child.name }) });
      this.changed();
    }
  }
};

// src/panel-exercises-model.ts
var REPEAT_MODES = ["once", "again", "daily", "weekly", "monthly"];
function isRepeatMode(value) {
  return typeof value === "string" && REPEAT_MODES.includes(value);
}
function text2(value) {
  return typeof value === "string" ? value.trim() : "";
}
function count(value, fallback = 0) {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}
function texts(value) {
  return Array.isArray(value) ? value.map(text2).filter((one) => one !== "") : [];
}
function item(exercise) {
  var _a;
  const available = {};
  for (const [child, number] of Object.entries((_a = exercise.available) != null ? _a : {})) available[child] = count(number);
  const grade = exercise.filter_grade;
  return {
    id: text2(exercise.exercise_id),
    name: text2(exercise.name) || text2(exercise.exercise_id),
    enabled: exercise.enabled !== false,
    source: exercise.source === "tasks" ? "tasks" : "filter",
    taskIds: texts(exercise.task_ids),
    filterSubject: text2(exercise.filter_subject),
    filterGrade: typeof grade === "number" ? String(grade) : "",
    filterTags: texts(exercise.filter_tags),
    filterSetIds: texts(exercise.filter_set_ids),
    filterLang: text2(exercise.filter_lang),
    count: count(exercise.count, 10),
    required: count(exercise.required, 7),
    allChildren: exercise.all_children !== false,
    childIds: texts(exercise.child_ids),
    reward: text2(exercise.reward),
    repeat: isRepeatMode(exercise.repeat) ? exercise.repeat : "once",
    retryMinutes: count(exercise.retry_minutes),
    requireApproval: exercise.require_approval === true,
    periodWeekday: count(exercise.period_weekday),
    periodDay: count(exercise.period_day, 1),
    periodTime: text2(exercise.period_time) || "00:00",
    startDate: text2(exercise.start_date),
    endDate: text2(exercise.end_date),
    available
  };
}
function run(one) {
  return {
    exerciseId: text2(one.exercise_id),
    name: text2(one.name) || text2(one.exercise_id),
    status: text2(one.status) || "open",
    current: one.current === true,
    count: count(one.count),
    required: count(one.required),
    right: count(one.right),
    wrong: count(one.wrong),
    startedAt: text2(one.started_at),
    finishedAt: text2(one.finished_at)
  };
}
function resolveExercisePage(document2) {
  const items = (Array.isArray(document2 == null ? void 0 : document2.exercises) ? document2.exercises : []).map(item);
  const children = (Array.isArray(document2 == null ? void 0 : document2.children) ? document2.children : []).map((child) => ({
    id: text2(child.child_id),
    name: text2(child.name) || text2(child.child_id),
    runs: (Array.isArray(child.runs) ? child.runs : []).map(run)
  }));
  return { items, children, rewards: texts(document2 == null ? void 0 : document2.reward_defs) };
}
function reaches(item2, childId) {
  return item2.allChildren || item2.childIds.includes(childId);
}
function periodic(mode) {
  return mode === "daily" || mode === "weekly" || mode === "monthly";
}
function history2(child, exerciseId) {
  return child.runs.filter((one) => one.exerciseId === exerciseId && one.status !== "open");
}
function latestRun(child, exerciseId) {
  return child.runs.find((one) => one.exerciseId === exerciseId);
}
function stillNeeded(row) {
  return Math.max(0, row.required - row.right);
}
function percent(required, total) {
  return total > 0 ? Math.round(required / total * 100) : 0;
}

// src/panel-model.ts
var PANEL_TYPE = "lerntausch-panel";
function text3(value) {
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
  var _a;
  const id = text3(child.child_id);
  return {
    id,
    name: text3(child.name) || id,
    account: text3(child.ha_user_id),
    grade: optionalNumber(child.grade),
    birthYear: optionalNumber(child.birth_year),
    schoolType: text3(child.school_type) || void 0,
    taskIds: ids(child.task_ids),
    setTaskIds: ids((_a = child.set_task_ids) != null ? _a : child.task_ids),
    exceptions: ids(child.exceptions),
    generateMath: child.generate_math !== false
  };
}
function taskRow(task, privileges) {
  var _a;
  const id = text3(task.task_id);
  return {
    id,
    question: text3(task.question),
    kind: text3(task.kind),
    grade: optionalNumber(task.grade),
    subject: text3(task.subject),
    tags: list(task.tags).map((tag) => text3(tag)).filter((tag) => tag !== ""),
    lang: text3(task.lang),
    image: text3(task.image),
    privileges: (_a = privileges.get(id)) != null ? _a : [],
    sets: ids(task.sets)
  };
}
function ruleRow(rule, questions) {
  const ids2 = Array.isArray(rule.task_ids) ? rule.task_ids : [];
  return {
    id: text3(rule.rule_id),
    privilege: text3(rule.privilege),
    tasks: ids2.map((id) => {
      var _a;
      return (_a = questions.get(text3(id))) != null ? _a : text3(id);
    }),
    maxAttempts: optionalNumber(rule.max_attempts),
    expiryMinutes: optionalNumber(rule.expiry_minutes),
    lockoutMinutes: optionalNumber(rule.lockout_minutes),
    requiresApproval: rule.require_approval === true
  };
}
function rewardRow(reward) {
  return {
    privilege: text3(reward.privilege),
    entity: text3(reward.entity_id),
    action: text3(reward.action),
    value: text3(reward.value),
    revert: text3(reward.revert_action)
  };
}
function linkRow(link) {
  const cost = optionalNumber(link.cost_override);
  return {
    child: text3(link.child_id),
    privilege: text3(link.privilege),
    user: text3(link.user_name),
    reward: text3(link.reward_name),
    approver: text3(link.approver_name),
    cost: cost === void 0 ? "" : String(cost),
    bonus: text3(link.bonus_name)
  };
}
function choreopsRewardRow(reward) {
  const cost = optionalNumber(reward.cost_override);
  return {
    privilege: text3(reward.privilege),
    reward: text3(reward.reward_name),
    cost: cost === void 0 ? "" : String(cost)
  };
}
function parentRow(parent) {
  return {
    account: text3(parent.ha_user_id),
    notify: text3(parent.notify_service),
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
    const id = text3(task.task_id);
    if (id) questions.set(id, text3(task.question));
  }
  const privileges = /* @__PURE__ */ new Map();
  for (const rule of rules) {
    const privilege = text3(rule.privilege);
    for (const id of list(rule.task_ids)) {
      const key = text3(id);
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
    taskSets: list(document2 == null ? void 0 : document2.task_sets).map(taskSetRow),
    rules: rules.map((rule) => ruleRow(rule, questions)),
    rewards: list(document2 == null ? void 0 : document2.rewards).map(rewardRow),
    choreopsLinks: list(document2 == null ? void 0 : document2.choreops_links).map(linkRow),
    choreopsRewards: list(document2 == null ? void 0 : document2.choreops_rewards).map(
      choreopsRewardRow
    ),
    parents: list(document2 == null ? void 0 : document2.parents).map(parentRow),
    approvers: list(document2 == null ? void 0 : document2.approvers).map((id) => text3(id)).filter((id) => id !== ""),
    repairIssues: issues.map((issue) => text3(issue)).filter((issue) => issue !== ""),
    rewardPage: resolveRewardPage(document2),
    exercisePage: resolveExercisePage(document2)
  };
}

// src/panel-strings-rewards.ts
var REWARDS_DE = {
  tabRewards: "Belohnungen",
  rwHowTitle: "So h\xE4ngt es zusammen",
  rwHowTask: "Eine \xDCbung legt fest, welche Aufgaben dein Kind wie gut l\xF6sen muss (Reiter \u201E\xDCbungen\u201C).",
  rwHowReward: "Eine Belohnung ist das, was es f\xFCr eine bestandene \xDCbung bekommt. Hier legst du sie an; welche \xDCbung sie gibt, w\xE4hlst du bei der \xDCbung.",
  rwHowChoreops: "Mit ChoreOps w\xE4hlst du einfach eine ChoreOps-Belohnung aus: LernTausch bucht sie dann direkt in ChoreOps. Daf\xFCr muss jedes Kind einmal unten mit seinem ChoreOps-Konto und einem Genehmiger verbunden sein.",
  rwListTitle: "Belohnungen",
  rwNone: "Noch keine Belohnung. Lege eine an.",
  rwName: "Name der Belohnung",
  rwNameHint: "z. B. \u201E30 Minuten Tablet\u201C. Der Name l\xE4sst sich sp\xE4ter nicht mehr \xE4ndern.",
  rwChoreops: "ChoreOps-Belohnung",
  rwChoreopsNone: "keine (nur in LernTausch)",
  rwInstance: "ChoreOps-Instanz",
  rwCost: "Punkte",
  rwCostHint: "Leer: Preis aus ChoreOps, die Punkte werden abgezogen. 0: geschenkt.",
  rwDevice: "Ger\xE4t",
  rwUsedBy: "Gegeben von: %names%",
  rwUnused: "Noch in keiner \xDCbung, dein Kind kann sie so nicht bekommen.",
  rwNew: "Neue Belohnung",
  rwEdit: "Bearbeiten",
  rwSave: "Speichern",
  rwCancel: "Abbrechen",
  rwDelete: "L\xF6schen",
  rwDeleteConfirm: "Belohnung \u201E%name%\u201C l\xF6schen? \xDCbungen bleiben, geben sie dann aber nicht mehr.",
  rwSaved: "Belohnung \u201E%name%\u201C gespeichert.",
  rwDeleted: "Belohnung gel\xF6scht.",
  rwNeedName: "Gib der Belohnung einen Namen.",
  rwChildrenTitle: "Kinder mit ChoreOps verbinden",
  rwChildrenHint: "ChoreOps bucht eine Belohnung immer f\xFCr eine Person und im Namen eines Genehmigers. W\xE4hle deshalb f\xFCr jedes Kind sein ChoreOps-Konto und den Genehmiger (ein Elternteil in ChoreOps).",
  rwApproverHint: "Best\xE4tigst du eine Antwort, pr\xFCft ChoreOps zus\xE4tzlich dein Home Assistant-Konto: Es muss Administrator sein oder in ChoreOps als Genehmiger dieses Kindes eingetragen sein. Ohne Best\xE4tigung entf\xE4llt diese Pr\xFCfung.",
  rwUser: "ChoreOps-Konto des Kindes",
  rwNotConnected: "nicht verbunden",
  rwApprover: "Genehmiger",
  rwApproverNone: "bitte w\xE4hlen",
  rwConnect: "Speichern",
  rwConnected: "%name% ist mit ChoreOps verbunden.",
  rwMissingChild: "Noch nicht mit ChoreOps verbunden: %name%. F\xFCr diese Kinder wird nichts gebucht.",
  rwNoChoreops: "ChoreOps ist nicht installiert. Belohnungen funktionieren trotzdem: in der Karte und als Ereignis f\xFCr Automationen.",
  rwChoreopsEmpty: "ChoreOps zeigt noch keine Namen. Lege in ChoreOps Kinder, Belohnungen und Genehmiger an und lade die Seite neu.",
  rwDetails: "Technische Details",
  rwDetailsHint: "So ist es intern gespeichert. Ger\xE4te-Aktionen, Versuche und Sperren \xE4nderst du unter Konfigurieren."
};
var REWARDS_EN = {
  tabRewards: "Rewards",
  rwHowTitle: "How it fits together",
  rwHowTask: "An exercise says which tasks your child solves and how well (the \u201CExercises\u201D tab).",
  rwHowReward: "A reward is what it gets for a passed exercise. You create it here; which exercise gives it is chosen on the exercise.",
  rwHowChoreops: "With ChoreOps you simply pick a ChoreOps reward: LernTausch then books it in ChoreOps directly. For that, connect every child once below with its ChoreOps account and an approver.",
  rwListTitle: "Rewards",
  rwNone: "No reward yet. Create one.",
  rwName: "Name of the reward",
  rwNameHint: "e.g. \u201C30 minutes tablet\u201D. The name cannot be changed later.",
  rwChoreops: "ChoreOps reward",
  rwChoreopsNone: "none (LernTausch only)",
  rwInstance: "ChoreOps instance",
  rwCost: "Points",
  rwCostHint: "Empty: the ChoreOps price, the points are deducted. 0: free.",
  rwDevice: "Device",
  rwUsedBy: "Given by: %names%",
  rwUnused: "Not in any exercise yet, so your child cannot earn it.",
  rwNew: "New reward",
  rwEdit: "Edit",
  rwSave: "Save",
  rwCancel: "Cancel",
  rwDelete: "Delete",
  rwDeleteConfirm: "Delete the reward \u201C%name%\u201D? Exercises stay but no longer give it.",
  rwSaved: "Reward \u201C%name%\u201D saved.",
  rwDeleted: "Reward deleted.",
  rwNeedName: "Give the reward a name.",
  rwChildrenTitle: "Connect children with ChoreOps",
  rwChildrenHint: "ChoreOps always books a reward for one person and in the name of an approver. Pick each child's ChoreOps account and the approver (a parent in ChoreOps).",
  rwApproverHint: "When you confirm an answer, ChoreOps also checks your Home Assistant account: it has to be an administrator or an approver of this child in ChoreOps. Without confirmation there is no such check.",
  rwUser: "The child's ChoreOps account",
  rwNotConnected: "not connected",
  rwApprover: "Approver",
  rwApproverNone: "please choose",
  rwConnect: "Save",
  rwConnected: "%name% is connected with ChoreOps.",
  rwMissingChild: "Not connected with ChoreOps yet: %name%. Nothing is booked for these children.",
  rwNoChoreops: "ChoreOps is not installed. Rewards still work: in the card and as an event for automations.",
  rwChoreopsEmpty: "ChoreOps shows no names yet. Add children, rewards and approvers in ChoreOps and reload the page.",
  rwDetails: "Technical details",
  rwDetailsHint: "This is how it is stored. Device actions, attempts and lockouts are changed under Configure."
};
function snake(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var REWARD_STRING_NAMES = Object.keys(REWARDS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake(field) }),
  {}
);

// src/panel-strings-exercises.ts
var EXERCISES_DE = {
  tabExercises: "\xDCbungen",
  exHowTitle: "So funktionieren \xDCbungen",
  exHowTasks: "Eine \xDCbung legt fest, welche Aufgaben dein Kind bekommt: alle, die zu einem Filter passen (z. B. Fach Mathematik), oder eine feste Liste.",
  exHowQuota: "Daraus zieht LernTausch X Aufgaben. Es z\xE4hlt nur der erste Versuch. Sind mindestens Y richtig, ist die \xDCbung bestanden und es gibt die Belohnung.",
  exHowOnly: "Sobald es eine \xDCbung gibt, bekommt dein Kind nur noch Aufgaben aus seinen \xDCbungen, eine nach der anderen. Abgelaufene Aufgaben z\xE4hlen nicht als falsch.",
  exListTitle: "\xDCbungen",
  exNone: "Noch keine \xDCbung. Lege eine an.",
  exNew: "Neue \xDCbung",
  exEdit: "Bearbeiten",
  exSave: "Speichern",
  exCancel: "Abbrechen",
  exDelete: "L\xF6schen",
  exDeleteConfirm: "\xDCbung \u201E%name%\u201C l\xF6schen? Ihr Fortschritt geht verloren, Aufgaben und Belohnung bleiben.",
  exSaved: "\xDCbung \u201E%name%\u201C gespeichert.",
  exDeleted: "\xDCbung gel\xF6scht.",
  exName: "Name der \xDCbung",
  exEnabled: "Aktiv",
  exPaused: "pausiert",
  exSource: "Aufgaben",
  exSourceFilter: "Nach Filter",
  exSourceTasks: "Feste Aufgaben",
  exAny: "beliebig",
  exGrade: "Klasse",
  exTags: "Themen (mit Komma getrennt)",
  exSets: "Nur aus diesen S\xE4tzen",
  exFilterHint: "Leer gelassene Felder schr\xE4nken nicht ein. Es kommen nur Aufgaben in Frage, die dem Kind zugewiesen sind.",
  exTasksCount: "%count% Aufgaben gew\xE4hlt",
  exFromSet: "Aufgaben aus einem Satz \xFCbernehmen",
  exTakeSet: "\xDCbernehmen",
  exClearTasks: "Alle abw\xE4hlen",
  exCount: "Anzahl Aufgaben (X)",
  exRequired: "Davon richtig (Y)",
  exQuota: "%required% von %count% richtig (%percent% %)",
  exFor: "F\xFCr",
  exAllChildren: "Alle Kinder",
  exReward: "Belohnung",
  exRewardNone: "keine",
  exRewardNew: "oder neue Belohnung",
  exRewardHint: "Eine neue Belohnung wird beim Speichern angelegt. Mit ChoreOps verkn\xFCpfst du sie unter \u201EBelohnungen\u201C.",
  exRepeat: "Wiederholen",
  exRepeatOnce: "Einmal: nach dem Bestehen ist Schluss",
  exRepeatAgain: "Immer wieder: nach dem Bestehen startet die n\xE4chste Runde",
  exRetry: "Wartezeit nach \u201Enicht bestanden\u201C (Minuten)",
  exRetryHint: "0: sofort neu. Beim Neustart zieht LernTausch neue Aufgaben, wenn es genug gibt.",
  exRetryNever: "Bei \u201EEinmal\u201C hei\xDFt 0: kein neuer Versuch.",
  exApproval: "Best\xE4tigung",
  exApprovalYes: "Ein Elternteil best\xE4tigt jede Antwort",
  exApprovalNo: "Ohne Best\xE4tigung",
  exPreview: "Passende Aufgaben z\xE4hlen",
  exPreviewResult: "%name%: %count% passende Aufgaben",
  exShort: "Zu wenig Aufgaben f\xFCr %name%: %available% passen, %count% werden gebraucht. F\xFCr dieses Kind startet die \xDCbung erst, wenn es genug gibt.",
  exNeedName: "Gib der \xDCbung einen Namen.",
  exNeedTasks: "W\xE4hle mindestens eine Aufgabe.",
  exNeedChild: "W\xE4hle mindestens ein Kind.",
  exProgress: "%name%: %done% von %count% erledigt, %right% richtig, braucht noch %needed%",
  exPassed: "%name%: bestanden (%right% von %count% richtig)",
  exFailed: "%name%: nicht bestanden (%right% von %count% richtig)",
  exNotStarted: "%name%: noch nicht begonnen",
  exReset: "Neu starten",
  exResetDone: "\xDCbung f\xFCr %name% zur\xFCckgesetzt.",
  exGoal: "Ziel",
  exProgressTitle: "Stand",
  exFixedTasks: "%count% feste Aufgaben",
  exFilterAll: "alle zugewiesenen Aufgaben",
  exRepeatDaily: "T\xE4glich: einmal pro Tag",
  exRepeatWeekly: "W\xF6chentlich: einmal pro Woche",
  exRepeatMonthly: "Monatlich: einmal pro Monat",
  exPeriodWeekday: "Neue Woche beginnt am",
  exPeriodDay: "Neuer Monat beginnt am Tag (1\u201328)",
  exPeriodTime: "um (HH:MM)",
  exPeriodHint: "Pro Zeitraum kann die \xDCbung einmal bestanden werden. Eine nicht fertige Runde verf\xE4llt am Ende des Zeitraums: sie z\xE4hlt nicht als \u201Enicht bestanden\u201C, und es startet eine neue.",
  exWeekdays: "Montag,Dienstag,Mittwoch,Donnerstag,Freitag,Samstag,Sonntag",
  exStartDate: "Ab",
  exEndDate: "Bis",
  exDatesHint: "Leer: ohne Begrenzung. Au\xDFerhalb dieser Tage bekommt dein Kind die \xDCbung nicht.",
  exPeriodDaily: "t\xE4glich ab %time%",
  exPeriodWeekly: "w\xF6chentlich ab %day% %time%",
  exPeriodMonthly: "monatlich ab dem %day%. um %time%",
  exFrom: "ab %date%",
  exUntil: "bis %date%",
  exExpired: "%name%: letzte Runde verfallen (%right% von %count% richtig)",
  exHistory: "Verlauf",
  exHistoryNone: "Noch keine abgeschlossene Runde.",
  exRunPassed: "bestanden",
  exRunFailed: "nicht bestanden",
  exRunExpired: "verfallen",
  exHistoryLine: "%date% \xB7 %name%: %status% (%right% von %count% richtig)"
};
var EXERCISES_EN = {
  tabExercises: "Exercises",
  exHowTitle: "How exercises work",
  exHowTasks: "An exercise says which tasks your child gets: all that match a filter (e.g. the subject mathematics), or a fixed list.",
  exHowQuota: "LernTausch draws X tasks from them. Only the first try counts. With at least Y right the exercise is passed and the reward is given.",
  exHowOnly: "As soon as there is an exercise, your child only gets tasks of its exercises, one after the other. Expired tasks do not count as wrong.",
  exListTitle: "Exercises",
  exNone: "No exercise yet. Create one.",
  exNew: "New exercise",
  exEdit: "Edit",
  exSave: "Save",
  exCancel: "Cancel",
  exDelete: "Delete",
  exDeleteConfirm: "Delete the exercise \u201C%name%\u201D? Its progress is lost, the tasks and the reward stay.",
  exSaved: "Exercise \u201C%name%\u201D saved.",
  exDeleted: "Exercise deleted.",
  exName: "Name of the exercise",
  exEnabled: "Active",
  exPaused: "paused",
  exSource: "Tasks",
  exSourceFilter: "By filter",
  exSourceTasks: "Fixed tasks",
  exAny: "any",
  exGrade: "Class",
  exTags: "Topics (separated by commas)",
  exSets: "Only from these sets",
  exFilterHint: "Empty fields do not narrow anything. Only tasks assigned to the child qualify.",
  exTasksCount: "%count% tasks chosen",
  exFromSet: "Take the tasks of a set",
  exTakeSet: "Take",
  exClearTasks: "Clear",
  exCount: "Number of tasks (X)",
  exRequired: "Of them right (Y)",
  exQuota: "%required% of %count% right (%percent% %)",
  exFor: "For",
  exAllChildren: "All children",
  exReward: "Reward",
  exRewardNone: "none",
  exRewardNew: "or a new reward",
  exRewardHint: "A new reward is created on saving. Connect it with ChoreOps under \u201CRewards\u201D.",
  exRepeat: "Repeat",
  exRepeatOnce: "Once: it ends when passed",
  exRepeatAgain: "Again and again: a passed round starts the next one",
  exRetry: "Waiting time after \u201Cnot passed\u201D (minutes)",
  exRetryHint: "0: at once. A restart draws new tasks when there are enough.",
  exRetryNever: "With \u201COnce\u201D, 0 means: no new try.",
  exApproval: "Confirmation",
  exApprovalYes: "A parent confirms every answer",
  exApprovalNo: "Without confirmation",
  exPreview: "Count matching tasks",
  exPreviewResult: "%name%: %count% matching tasks",
  exShort: "Too few tasks for %name%: %available% match, %count% are needed. The exercise starts for this child once there are enough.",
  exNeedName: "Give the exercise a name.",
  exNeedTasks: "Choose at least one task.",
  exNeedChild: "Choose at least one child.",
  exProgress: "%name%: %done% of %count% done, %right% right, needs %needed% more",
  exPassed: "%name%: passed (%right% of %count% right)",
  exFailed: "%name%: not passed (%right% of %count% right)",
  exNotStarted: "%name%: not started yet",
  exReset: "Restart",
  exResetDone: "Exercise reset for %name%.",
  exGoal: "Goal",
  exProgressTitle: "Progress",
  exFixedTasks: "%count% fixed tasks",
  exFilterAll: "all assigned tasks",
  exRepeatDaily: "Daily: once a day",
  exRepeatWeekly: "Weekly: once a week",
  exRepeatMonthly: "Monthly: once a month",
  exPeriodWeekday: "A new week starts on",
  exPeriodDay: "A new month starts on day (1\u201328)",
  exPeriodTime: "at (HH:MM)",
  exPeriodHint: "The exercise can be passed once per period. An unfinished round expires at the end of the period: it does not count as \u201Cnot passed\u201D, and a new one starts.",
  exWeekdays: "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday",
  exStartDate: "From",
  exEndDate: "Until",
  exDatesHint: "Empty: no limit. Outside these days your child does not get the exercise.",
  exPeriodDaily: "daily from %time%",
  exPeriodWeekly: "weekly from %day% %time%",
  exPeriodMonthly: "monthly from day %day% at %time%",
  exFrom: "from %date%",
  exUntil: "until %date%",
  exExpired: "%name%: last round expired (%right% of %count% right)",
  exHistory: "History",
  exHistoryNone: "No finished round yet.",
  exRunPassed: "passed",
  exRunFailed: "not passed",
  exRunExpired: "expired",
  exHistoryLine: "%date% \xB7 %name%: %status% (%right% of %count% right)"
};
function snake2(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var EXERCISE_STRING_NAMES = Object.keys(EXERCISES_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake2(field) }),
  {}
);

// src/panel-strings-sets.ts
var TASK_SETS_DE = {
  taskSets: "Aufgabens\xE4tze",
  taskSetsHint: "Ein Kind bekommt genau die Aufgaben der aktiven S\xE4tze, die in seiner Spalte angehakt sind. \u201EAn Klasse anpassen\u201C gibt nur Aufgaben passend zur Klasse (\xB11), sonst alle des Satzes. Aufgaben ohne Satz bekommt niemand.",
  noTaskSets: "Noch keine Aufgabens\xE4tze. Lege einen an und ordne ihm unten Aufgaben zu, oder importiere eine Datei mit Deck-Namen.",
  setName: "Name",
  setChildren: "Kinder",
  setAllChildren: "alle Kinder",
  setChildrenHint: "Die Kinder hakst du in der Tabelle an.",
  setActive: "Aktiv",
  setInactive: "inaktiv",
  setNew: "Neuer Aufgabensatz",
  setEdit: "Bearbeiten",
  setSave: "Speichern",
  setCancel: "Abbrechen",
  setExport: "Exportieren",
  setDeleteConfirm: "Aufgabensatz \u201E%name%\u201C l\xF6schen? Die Aufgaben bleiben erhalten; ohne anderen Satz bekommt sie niemand.",
  setSaved: "Aufgabensatz \u201E%name%\u201C gespeichert.",
  setDeleted: "Aufgabensatz gel\xF6scht.",
  setColumn: "S\xE4tze",
  allSets: "Alle S\xE4tze",
  noSet: "Ohne Satz",
  childFilter: "F\xFCr Kind",
  allChildren: "Alle Kinder",
  whoGets: "Was \xFCbt jedes Kind",
  whoGetsHint: "Die S\xE4tze aus der Tabelle, abz\xFCglich der Aufgaben, die du f\xFCr ein Kind ausgeblendet hast (Aufgaben unten anhaken, \u201EF\xFCr Kind ausblenden\u201C).",
  childOffered: "%count% Aufgaben",
  childNone: "keine passenden Aufgaben",
  showTasks: "Zeigen",
  importTarget: "Neue Aufgaben aus Import und KI-Generator kommen in",
  importTargetNone: "Deck-Name der Datei, sonst \u201EAllgemein\u201C",
  selected: "%count% ausgew\xE4hlt",
  selectPage: "Alle auf dieser Seite ausw\xE4hlen",
  selectMatches: "Alle %count% Treffer ausw\xE4hlen",
  selectNone: "Auswahl aufheben",
  chooseSet: "Satz w\xE4hlen \u2026",
  addToSet: "Zum Satz hinzuf\xFCgen",
  removeFromSet: "Aus Satz entfernen",
  delete: "L\xF6schen",
  deleteConfirm: "%count% Aufgaben endg\xFCltig l\xF6schen? Das l\xE4sst sich nicht r\xFCckg\xE4ngig machen.",
  deleteRules: "Regeln nutzen sie: %rules%. Eine Regel ohne verbleibende Aufgabe wird mit gel\xF6scht.",
  deleteYes: "Ja, endg\xFCltig l\xF6schen",
  deleted: "%count% Aufgaben gel\xF6scht.",
  deletedRules: "Mit gel\xF6schte Regeln: %rules%.",
  addedToSet: "%count% Aufgaben zu \u201E%name%\u201C hinzugef\xFCgt.",
  removedFromSet: "%count% Aufgaben aus \u201E%name%\u201C entfernt.",
  setAllColumn: "Alle (auch neue Kinder)",
  setMatchGrade: "An Klasse anpassen",
  orphanRow: "Ohne Satz",
  orphanHint: "%count% Aufgaben sind in keinem Satz und gehen an niemanden.",
  childCounts: "%count% Aufgaben, davon %fit% passend zur Klasse",
  childSets: "\xFCbt: %sets%",
  childNoSets: "kein Satz angehakt",
  generateMath: "Wenn nichts passt: Rechenaufgaben erzeugen",
  exceptions: "Ausgeblendet",
  showAgain: "Wieder einblenden",
  hideForChild: "F\xFCr Kind ausblenden",
  chooseChild: "Kind w\xE4hlen \u2026",
  hiddenFor: "%count% Aufgaben f\xFCr %name% ausgeblendet.",
  shownFor: "F\xFCr %name% gespeichert.",
  planSaved: "Gespeichert."
};
var TASK_SETS_EN = {
  taskSets: "Task sets",
  taskSetsHint: "A child gets exactly the tasks of the active sets ticked in its column. \u201CMatch the class\u201D gives only tasks that fit the class (\xB11), otherwise every task of the set. Tasks in no set go to nobody.",
  noTaskSets: "No task sets yet. Create one and add tasks to it below, or import a file with a deck name.",
  setName: "Name",
  setChildren: "Children",
  setAllChildren: "all children",
  setChildrenHint: "Tick the children in the table.",
  setActive: "Active",
  setInactive: "inactive",
  setNew: "New task set",
  setEdit: "Edit",
  setSave: "Save",
  setCancel: "Cancel",
  setExport: "Export",
  setDeleteConfirm: "Delete the task set \u201C%name%\u201D? The tasks stay; without another set nobody gets them.",
  setSaved: "Task set \u201C%name%\u201D saved.",
  setDeleted: "Task set deleted.",
  setColumn: "Sets",
  allSets: "All sets",
  noSet: "No set",
  childFilter: "For child",
  allChildren: "All children",
  whoGets: "What each child practises",
  whoGetsHint: "The sets of the table, minus the tasks you hid for a child (tick tasks below, \u201CHide for child\u201D).",
  childOffered: "%count% tasks",
  childNone: "no fitting tasks",
  showTasks: "Show",
  importTarget: "New tasks from the import and the AI generator go into",
  importTargetNone: "the file's deck name, else \u201CAllgemein\u201D",
  selected: "%count% selected",
  selectPage: "Select all on this page",
  selectMatches: "Select all %count% matches",
  selectNone: "Clear selection",
  chooseSet: "Choose a set \u2026",
  addToSet: "Add to set",
  removeFromSet: "Remove from set",
  delete: "Delete",
  deleteConfirm: "Delete %count% tasks for good? This cannot be undone.",
  deleteRules: "Rules use them: %rules%. A rule left without a task is deleted too.",
  deleteYes: "Yes, delete for good",
  deleted: "%count% tasks deleted.",
  deletedRules: "Rules deleted with them: %rules%.",
  addedToSet: "%count% tasks added to \u201C%name%\u201D.",
  removedFromSet: "%count% tasks removed from \u201C%name%\u201D.",
  setAllColumn: "All (also new children)",
  setMatchGrade: "Match the class",
  orphanRow: "No set",
  orphanHint: "%count% tasks are in no set and go to nobody.",
  childCounts: "%count% tasks, %fit% of them fit the class",
  childSets: "practises: %sets%",
  childNoSets: "no set ticked",
  generateMath: "When nothing fits: generate math questions",
  exceptions: "Hidden",
  showAgain: "Show again",
  hideForChild: "Hide for child",
  chooseChild: "Choose a child \u2026",
  hiddenFor: "%count% tasks hidden for %name%.",
  shownFor: "Saved for %name%.",
  planSaved: "Saved."
};
function snake3(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var TASK_SET_STRING_NAMES = Object.keys(TASK_SETS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake3(field) }),
  {}
);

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
function snake4(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var TASK_TOOL_STRING_NAMES = Object.keys(TASK_TOOLS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake4(field) }),
  {}
);

// src/panel-i18n.ts
var PANEL_CATEGORY = "selector";
var PANEL_DOMAIN = "lerntausch";
var PANEL_BLOCK = "panel";
function panelKey(name) {
  return `component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${PANEL_BLOCK}.options.${name}`;
}
var PANEL_STRING_NAMES = __spreadProps(__spreadValues(__spreadValues(__spreadValues(__spreadValues({}, TASK_TOOL_STRING_NAMES), TASK_SET_STRING_NAMES), REWARD_STRING_NAMES), EXERCISE_STRING_NAMES), {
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
  return rest > 0 ? `${shown} ${fill2(view.strings.more, { count: rest })}` : shown;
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
function emptyRow(columns, text4) {
  return `<tr><td colspan="${columns}" class="muted">${escapeHtml(text4)}</td></tr>`;
}

// src/panel-exercises.ts
var CMD_SAVE_EXERCISE = "lerntausch/save_exercise";
var CMD_DELETE_EXERCISE = "lerntausch/delete_exercise";
var CMD_PREVIEW_EXERCISE = "lerntausch/preview_exercise";
var CMD_RESET_EXERCISE_RUN = "lerntausch/reset_exercise_run";
function emptyExercises() {
  return { busy: false };
}
function exerciseForm(item2) {
  var _a, _b, _c, _d, _e, _f, _g, _h, _i, _j, _k, _l, _m, _n, _o, _p, _q, _r, _s, _t, _u, _v, _w;
  return {
    id: (_a = item2 == null ? void 0 : item2.id) != null ? _a : "",
    name: (_b = item2 == null ? void 0 : item2.name) != null ? _b : "",
    enabled: (_c = item2 == null ? void 0 : item2.enabled) != null ? _c : true,
    source: (_d = item2 == null ? void 0 : item2.source) != null ? _d : "filter",
    taskIds: (_e = item2 == null ? void 0 : item2.taskIds) != null ? _e : [],
    filterSubject: (_f = item2 == null ? void 0 : item2.filterSubject) != null ? _f : "",
    filterGrade: (_g = item2 == null ? void 0 : item2.filterGrade) != null ? _g : "",
    filterTags: ((_h = item2 == null ? void 0 : item2.filterTags) != null ? _h : []).join(", "),
    filterSetIds: (_i = item2 == null ? void 0 : item2.filterSetIds) != null ? _i : [],
    filterLang: (_j = item2 == null ? void 0 : item2.filterLang) != null ? _j : "",
    count: String((_k = item2 == null ? void 0 : item2.count) != null ? _k : 10),
    required: String((_l = item2 == null ? void 0 : item2.required) != null ? _l : 7),
    allChildren: (_m = item2 == null ? void 0 : item2.allChildren) != null ? _m : true,
    childIds: (_n = item2 == null ? void 0 : item2.childIds) != null ? _n : [],
    reward: (_o = item2 == null ? void 0 : item2.reward) != null ? _o : "",
    newReward: "",
    repeat: (_p = item2 == null ? void 0 : item2.repeat) != null ? _p : "once",
    retryMinutes: String((_q = item2 == null ? void 0 : item2.retryMinutes) != null ? _q : 0),
    requireApproval: (_r = item2 == null ? void 0 : item2.requireApproval) != null ? _r : false,
    periodWeekday: String((_s = item2 == null ? void 0 : item2.periodWeekday) != null ? _s : 0),
    periodDay: String((_t = item2 == null ? void 0 : item2.periodDay) != null ? _t : 1),
    periodTime: (_u = item2 == null ? void 0 : item2.periodTime) != null ? _u : "00:00",
    startDate: (_v = item2 == null ? void 0 : item2.startDate) != null ? _v : "",
    endDate: (_w = item2 == null ? void 0 : item2.endDate) != null ? _w : "",
    set: ""
  };
}
function whole2(value) {
  const number = Number.parseInt(value.trim(), 10);
  return Number.isFinite(number) ? number : 0;
}
function exerciseFields(form) {
  const grade = form.filterGrade.trim();
  return {
    name: form.name.trim(),
    enabled: form.enabled,
    source: form.source,
    task_ids: form.taskIds,
    filter_subject: form.filterSubject,
    filter_grade: grade === "" ? null : whole2(grade),
    filter_tags: form.filterTags.split(",").map((one) => one.trim()).filter((one) => one !== ""),
    filter_set_ids: form.filterSetIds,
    filter_lang: form.filterLang,
    count: whole2(form.count),
    required: whole2(form.required),
    all_children: form.allChildren,
    child_ids: form.allChildren ? [] : form.childIds,
    reward: form.newReward.trim() || form.reward,
    repeat: form.repeat,
    retry_minutes: whole2(form.retryMinutes),
    require_approval: form.requireApproval,
    period_weekday: whole2(form.periodWeekday),
    period_day: whole2(form.periodDay) || 1,
    period_time: form.periodTime.trim() || "00:00",
    start_date: form.startDate,
    end_date: form.endDate
  };
}
var TYPED = ["name", "filterGrade", "filterTags", "count", "required", "newReward", "retryMinutes", "periodDay", "periodTime"];
var ExerciseEditor = class {
  constructor(render, changed) {
    this.render = render;
    this.changed = changed;
    this.state = emptyExercises();
  }
  set(patch) {
    this.state = __spreadValues(__spreadValues({}, this.state), patch);
    this.render();
  }
  patchForm(patch, render = true) {
    const form = this.state.form;
    if (!form) return;
    if (render) this.set({ form: __spreadValues(__spreadValues({}, form), patch) });
    else this.state = __spreadProps(__spreadValues({}, this.state), { form: __spreadValues(__spreadValues({}, form), patch) });
  }
  /** A button of the page. */
  action(action, element, ctx) {
    var _a, _b;
    const id = (_a = element.dataset.exerciseId) != null ? _a : "";
    const fresh = { message: void 0, error: void 0, preview: void 0 };
    if (action === "x-new") this.set(__spreadValues({ form: exerciseForm() }, fresh));
    else if (action === "x-edit") {
      const item2 = ctx.resolution.exercisePage.items.find((one) => one.id === id);
      if (item2) this.set(__spreadValues({ form: exerciseForm(item2) }, fresh));
    } else if (action === "x-cancel") this.set({ form: void 0, confirmDelete: void 0, preview: void 0 });
    else if (action === "x-take-set") this.takeSet(ctx);
    else if (action === "x-clear") this.patchForm({ taskIds: [] });
    else if (action === "x-save") void this.save(ctx);
    else if (action === "x-preview") void this.preview(ctx);
    else if (action === "x-delete") this.set({ confirmDelete: id });
    else if (action === "x-delete-yes") void this.remove(ctx, id);
    else if (action === "x-reset") void this.reset(ctx, id, (_b = element.dataset.child) != null ? _b : "");
  }
  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field, target2, typing) {
    var _a;
    const value = String((_a = target2.value) != null ? _a : "");
    const checked = target2.checked === true;
    const form = this.state.form;
    if (!form) return;
    if (TYPED.includes(field)) {
      if (typing) this.patchForm({ [field]: value }, false);
      return;
    }
    if (typing) return;
    if (field === "task") this.patchForm({ taskIds: toggle(form.taskIds, target2.dataset.task, checked) });
    else if (field === "filterSet") this.patchForm({ filterSetIds: toggle(form.filterSetIds, target2.dataset.set, checked) });
    else if (field === "child") this.patchForm({ childIds: toggle(form.childIds, target2.dataset.child, checked) });
    else if (field === "allChildren") this.patchForm({ allChildren: checked });
    else if (field === "enabled") this.patchForm({ enabled: checked });
    else if (field === "approval") this.patchForm({ requireApproval: value === "yes" });
    else if (field === "source") this.patchForm({ source: value === "tasks" ? "tasks" : "filter", set: "" });
    else if (field === "repeat") this.patchForm({ repeat: isRepeatMode(value) ? value : "once" });
    else if (["filterSubject", "filterLang", "reward", "set", "periodWeekday", "startDate", "endDate"].includes(field)) {
      this.patchForm({ [field]: value });
    }
  }
  takeSet(ctx) {
    const form = this.state.form;
    const set = ctx.resolution.taskSets.find((one) => one.id === (form == null ? void 0 : form.set));
    if (!form || !set) return;
    this.patchForm({ taskIds: [.../* @__PURE__ */ new Set([...form.taskIds, ...set.taskIds])] });
  }
  async call(ctx, message) {
    var _a;
    if (!ctx.hass) return void 0;
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: void 0, error: void 0 });
    try {
      return (_a = await ctx.hass.callWS(message)) != null ? _a : {};
    } catch (error) {
      this.set({ error: errorMessage(error) });
      return void 0;
    } finally {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false });
    }
  }
  /** The refusal of an incomplete form, in words; empty when it is complete. */
  check(form, strings) {
    if (!form.name.trim()) return strings.exNeedName;
    if (form.source === "tasks" && !form.taskIds.length) return strings.exNeedTasks;
    if (!form.allChildren && !form.childIds.length) return strings.exNeedChild;
    return "";
  }
  async save(ctx) {
    const form = this.state.form;
    if (!form) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal });
    const message = __spreadValues({ type: CMD_SAVE_EXERCISE }, exerciseFields(form));
    if (form.id) message.exercise_id = form.id;
    if (await this.call(ctx, message)) {
      this.set({ form: void 0, preview: void 0, message: fill2(ctx.strings.exSaved, { name: form.name.trim() }) });
      this.changed();
    }
  }
  async preview(ctx) {
    var _a;
    const form = this.state.form;
    if (!form) return;
    const fields = exerciseFields(form);
    delete fields.name;
    const answer = await this.call(ctx, __spreadValues({
      type: CMD_PREVIEW_EXERCISE
    }, fields));
    if (answer) this.set({ preview: (_a = answer.children) != null ? _a : {} });
  }
  async remove(ctx, id) {
    if (await this.call(ctx, { type: CMD_DELETE_EXERCISE, exercise_id: id })) {
      this.set({ confirmDelete: void 0, form: void 0, message: ctx.strings.exDeleted });
      this.changed();
    }
  }
  async reset(ctx, id, childId) {
    var _a;
    const child = ctx.resolution.exercisePage.children.find((one) => one.id === childId);
    if (await this.call(ctx, { type: CMD_RESET_EXERCISE_RUN, exercise_id: id, child_id: childId })) {
      this.set({ message: fill2(ctx.strings.exResetDone, { name: (_a = child == null ? void 0 : child.name) != null ? _a : childId }) });
      this.changed();
    }
  }
};
function toggle(values, value, on) {
  if (!value) return values;
  const rest = values.filter((one) => one !== value);
  return on ? [...rest, value] : rest;
}

// src/panel-exercises-view.ts
function esc(value) {
  return escapeHtml(value);
}
function status(state) {
  const message = state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : "";
  return message + error;
}
function how(strings) {
  return `<section class="block">
      <h2>${esc(strings.exHowTitle)}</h2>
      <ol class="list"><li>${esc(strings.exHowTasks)}</li><li>${esc(strings.exHowQuota)}</li><li>${esc(strings.exHowOnly)}</li></ol>
    </section>`;
}
function source(item2, view) {
  const { strings, resolution } = view;
  if (item2.source === "tasks") return fill2(strings.exFixedTasks, { count: item2.taskIds.length });
  const sets = resolution.taskSets.filter((one) => item2.filterSetIds.includes(one.id)).map((one) => one.name);
  const parts = [
    item2.filterSubject ? subjectLabel(item2.filterSubject, view.language, view.labels) : "",
    item2.filterGrade ? `${strings.exGrade} ${item2.filterGrade}` : "",
    item2.filterTags.join(", "),
    sets.join(", "),
    item2.filterLang ? languageLabel(item2.filterLang, view.language) : ""
  ].filter((one) => one !== "");
  return parts.length ? parts.join(" \xB7 ") : strings.exFilterAll;
}
function standing(item2, child, strings, busy) {
  var _a, _b, _c;
  const run2 = latestRun(child, item2.id);
  const values = run2 && {
    name: child.name,
    count: run2.count,
    right: run2.right,
    done: run2.right + run2.wrong,
    needed: stillNeeded(run2)
  };
  let line = fill2(strings.exNotStarted, { name: child.name });
  if (run2 && values) {
    const templates = { passed: strings.exPassed, failed: strings.exFailed, expired: strings.exExpired };
    const template = (_a = templates[run2.status]) != null ? _a : strings.exProgress;
    line = fill2(template, values);
  }
  const reset = run2 && run2.status !== "passed" ? ` <button class="plain small" data-action="x-reset" data-exercise-id="${esc(item2.id)}" data-child="${esc(child.id)}"${busy ? " disabled" : ""}>${esc(strings.exReset)}</button>` : "";
  const short = item2.enabled && ((_b = item2.available[child.id]) != null ? _b : item2.count) < item2.count ? `<div class="error small">${esc(
    fill2(strings.exShort, { name: child.name, available: (_c = item2.available[child.id]) != null ? _c : 0, count: item2.count })
  )}</div>` : "";
  return `<div>${esc(line)}${reset}${short}</div>`;
}
function when(value, language, time = true) {
  const moment = new Date(time ? value : `${value}T12:00:00`);
  if (!value || Number.isNaN(moment.getTime())) return value;
  const options2 = { day: "2-digit", month: "2-digit", year: "numeric" };
  if (time) Object.assign(options2, { hour: "2-digit", minute: "2-digit" });
  return moment.toLocaleString(language || "de", options2);
}
function schedule(item2, view) {
  var _a;
  const { strings } = view;
  const day = (_a = strings.exWeekdays.split(",")[item2.periodWeekday]) != null ? _a : "";
  const modes = {
    once: strings.exRepeatOnce,
    again: strings.exRepeatAgain,
    daily: fill2(strings.exPeriodDaily, { time: item2.periodTime }),
    weekly: fill2(strings.exPeriodWeekly, { day, time: item2.periodTime }),
    monthly: fill2(strings.exPeriodMonthly, { day: item2.periodDay, time: item2.periodTime })
  };
  const dates = [
    item2.startDate ? fill2(strings.exFrom, { date: when(item2.startDate, view.language, false) }) : "",
    item2.endDate ? fill2(strings.exUntil, { date: when(item2.endDate, view.language, false) }) : ""
  ].filter((one) => one !== "");
  return [modes[item2.repeat], ...dates].join(", ");
}
function historyBlock(item2, children, view) {
  const { strings } = view;
  const statuses = {
    passed: strings.exRunPassed,
    failed: strings.exRunFailed,
    expired: strings.exRunExpired
  };
  const rows = [];
  for (const child of children) for (const run2 of history2(child, item2.id)) rows.push({ child, run: run2 });
  rows.sort((a, b) => (b.run.finishedAt || b.run.startedAt).localeCompare(a.run.finishedAt || a.run.startedAt));
  const lines = rows.map(
    ({ child, run: run2 }) => {
      var _a;
      return `<li>${esc(
        fill2(strings.exHistoryLine, {
          date: when(run2.finishedAt || run2.startedAt, view.language),
          name: child.name,
          status: (_a = statuses[run2.status]) != null ? _a : run2.status,
          right: run2.right,
          count: run2.count
        })
      )}</li>`;
    }
  ).join("");
  return `<details class="small"><summary>${esc(strings.exHistory)}</summary>${lines ? `<ul class="list">${lines}</ul>` : `<p class="muted">${esc(strings.exHistoryNone)}</p>`}</details>`;
}
function itemRow(item2, page, view, state) {
  const { strings } = view;
  const id = ` data-exercise-id="${esc(item2.id)}"`;
  const children = page.children.filter((child) => reaches(item2, child.id));
  const confirm = state.confirmDelete === item2.id ? `<tr><td colspan="5"><div class="confirm" role="alertdialog">${esc(
    fill2(strings.exDeleteConfirm, { name: item2.name })
  )} <button class="danger" data-action="x-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc(
    strings.exDelete
  )}</button> <button class="plain small" data-action="x-cancel">${esc(strings.exCancel)}</button></div></td></tr>` : "";
  const quota = fill2(strings.exQuota, {
    required: item2.required,
    count: item2.count,
    percent: percent(item2.required, item2.count)
  });
  const reward = item2.reward ? `<div class="muted small">${esc(strings.exReward)}: ${esc(item2.reward)}</div>` : "";
  return `<tr>
      <td><strong>${esc(item2.name)}</strong>${item2.enabled ? "" : ` <span class="chip">${esc(strings.exPaused)}</span>`}${reward}</td>
      <td>${esc(source(item2, view))}</td>
      <td>${esc(quota)}<div class="muted small">${esc(schedule(item2, view))}</div></td>
      <td>${children.map((child) => standing(item2, child, strings, state.busy)).join("")}${historyBlock(item2, children, view)}</td>
      <td class="actions"><button class="plain small" data-action="x-edit"${id}>${esc(strings.exEdit)}</button><button class="plain small" data-action="x-delete"${id}>${esc(
    strings.exDelete
  )}</button></td>
    </tr>${confirm}`;
}
function choices(values, selected, label, first) {
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return `<option value="">${esc(first)}</option>` + all.map((value) => `<option value="${esc(value)}"${value === selected ? " selected" : ""}>${esc(label(value))}</option>`).join("");
}
function unique(values) {
  return [...new Set(values.filter((one) => one !== ""))].sort();
}
function filterFields(form, view) {
  const { strings, resolution } = view;
  const subjects = unique(resolution.tasks.map((task) => task.subject));
  const langs = unique(resolution.tasks.map((task) => task.lang));
  const sets = resolution.taskSets.map(
    (set) => `<label class="check"><input type="checkbox" data-exercise="filterSet" data-set="${esc(set.id)}"${form.filterSetIds.includes(set.id) ? " checked" : ""}> ${esc(set.name)}</label>`
  ).join(" ");
  return `<div class="toolbar">
      <label>${esc(strings.subject)}<select data-exercise="filterSubject">${choices(
    subjects,
    form.filterSubject,
    (key) => subjectLabel(key, view.language, view.labels),
    strings.exAny
  )}</select></label>
      <label>${esc(strings.exGrade)}<input type="text" inputmode="numeric" data-exercise="filterGrade" value="${esc(form.filterGrade)}" placeholder="${esc(strings.exAny)}" style="min-width:60px"></label>
      <label>${esc(strings.exTags)}<input type="text" data-exercise="filterTags" value="${esc(form.filterTags)}"></label>
      <label>${esc(strings.language)}<select data-exercise="filterLang">${choices(
    langs,
    form.filterLang,
    (code) => languageLabel(code, view.language),
    strings.exAny
  )}</select></label>
    </div>
    ${sets ? `<div class="toolbar"><strong>${esc(strings.exSets)}</strong> ${sets}</div>` : ""}
    <p class="hint small">${esc(strings.exFilterHint)}</p>`;
}
function taskFields(form, view) {
  const { strings, resolution } = view;
  const chosen = new Set(form.taskIds);
  const tasks = [...resolution.tasks].sort((a, b) => Number(chosen.has(b.id)) - Number(chosen.has(a.id)));
  const boxes = tasks.map(
    (task) => `<label class="check"><input type="checkbox" data-exercise="task" data-task="${esc(task.id)}"${chosen.has(task.id) ? " checked" : ""}> ${esc(task.question || task.id)}</label>`
  ).join("<br>");
  const sets = resolution.taskSets.length ? `<label>${esc(strings.exFromSet)}<select data-exercise="set"><option value="">\u2014</option>${resolution.taskSets.map((set) => `<option value="${esc(set.id)}"${set.id === form.set ? " selected" : ""}>${esc(set.name)}</option>`).join("")}</select></label>
      <button class="plain small" data-action="x-take-set">${esc(strings.exTakeSet)}</button>` : "";
  return `<div class="exchange-row"><span class="muted">${esc(fill2(strings.exTasksCount, { count: form.taskIds.length }))}</span></div>
    <div class="toolbar">${sets}<button class="plain small" data-action="x-clear">${esc(strings.exClearTasks)}</button></div>
    <div class="task-pick">${boxes || `<span class="muted">${esc(strings.noTasks)}</span>`}</div>`;
}
function childFields(form, page, strings) {
  const each = form.allChildren ? "" : page.children.map(
    (child) => `<label class="check"><input type="checkbox" data-exercise="child" data-child="${esc(child.id)}"${form.childIds.includes(child.id) ? " checked" : ""}> ${esc(child.name)}</label>`
  ).join(" ");
  return `<div class="toolbar"><strong>${esc(strings.exFor)}</strong>
      <label class="check"><input type="checkbox" data-exercise="allChildren"${form.allChildren ? " checked" : ""}> ${esc(
    strings.exAllChildren
  )}</label> ${each}</div>`;
}
function previewLine(state, page, strings) {
  if (!state.preview) return "";
  const lines = page.children.filter((child) => {
    var _a;
    return child.id in ((_a = state.preview) != null ? _a : {});
  }).map((child) => {
    var _a, _b;
    return fill2(strings.exPreviewResult, { name: child.name, count: (_b = (_a = state.preview) == null ? void 0 : _a[child.id]) != null ? _b : 0 });
  });
  return lines.length ? `<p class="hint small" role="status">${esc(lines.join(" \xB7 "))}</p>` : "";
}
function periodFields(form, strings) {
  if (!periodic(form.repeat)) return "";
  const days = strings.exWeekdays.split(",");
  const weekday = form.repeat === "weekly" ? `<label>${esc(strings.exPeriodWeekday)}<select data-exercise="periodWeekday">${days.map((day2, index) => `<option value="${index}"${String(index) === form.periodWeekday ? " selected" : ""}>${esc(day2)}</option>`).join("")}</select></label>` : "";
  const day = form.repeat === "monthly" ? `<label>${esc(strings.exPeriodDay)}<input type="text" inputmode="numeric" data-exercise="periodDay" value="${esc(form.periodDay)}" style="min-width:50px"></label>` : "";
  return `<div class="toolbar">${weekday}${day}
      <label>${esc(strings.exPeriodTime)}<input type="text" data-exercise="periodTime" value="${esc(form.periodTime)}" placeholder="00:00" style="min-width:70px"></label>
    </div>
    <p class="hint small">${esc(strings.exPeriodHint)}</p>`;
}
function editor(view, state) {
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const page = view.resolution.exercisePage;
  const count2 = Number.parseInt(form.count, 10) || 0;
  const required = Number.parseInt(form.required, 10) || 0;
  const option3 = (value, label, on) => `<option value="${value}"${on ? " selected" : ""}>${esc(label)}</option>`;
  return `<div class="set-editor">
      <h3>${esc(form.id ? strings.exEdit : strings.exNew)}</h3>
      <div class="toolbar">
        <label>${esc(strings.exName)}<input type="text" maxlength="80" data-exercise="name" value="${esc(form.name)}"></label>
        <label class="check"><input type="checkbox" data-exercise="enabled"${form.enabled ? " checked" : ""}> ${esc(strings.exEnabled)}</label>
      </div>
      <div class="toolbar"><label>${esc(strings.exSource)}<select data-exercise="source">
        ${option3("filter", strings.exSourceFilter, form.source === "filter")}${option3("tasks", strings.exSourceTasks, form.source === "tasks")}
      </select></label></div>
      ${form.source === "tasks" ? taskFields(form, view) : filterFields(form, view)}
      <div class="toolbar">
        <label>${esc(strings.exCount)}<input type="text" inputmode="numeric" data-exercise="count" value="${esc(form.count)}" style="min-width:60px"></label>
        <label>${esc(strings.exRequired)}<input type="text" inputmode="numeric" data-exercise="required" value="${esc(form.required)}" style="min-width:60px"></label>
        <span class="muted small">${esc(fill2(strings.exQuota, { required, count: count2, percent: percent(required, count2) }))}</span>
      </div>
      ${childFields(form, page, strings)}
      <div class="toolbar">
        <label>${esc(strings.exReward)}<select data-exercise="reward">${choices(page.rewards, form.reward, (name) => name, strings.exRewardNone)}</select></label>
        <label>${esc(strings.exRewardNew)}<input type="text" maxlength="80" data-exercise="newReward" value="${esc(form.newReward)}"></label>
      </div>
      <p class="hint small">${esc(strings.exRewardHint)}</p>
      <div class="toolbar">
        <label>${esc(strings.exRepeat)}<select data-exercise="repeat">
          ${option3("once", strings.exRepeatOnce, form.repeat === "once")}${option3("again", strings.exRepeatAgain, form.repeat === "again")}
          ${option3("daily", strings.exRepeatDaily, form.repeat === "daily")}${option3("weekly", strings.exRepeatWeekly, form.repeat === "weekly")}
          ${option3("monthly", strings.exRepeatMonthly, form.repeat === "monthly")}
        </select></label>
        <label>${esc(strings.exRetry)}<input type="text" inputmode="numeric" data-exercise="retryMinutes" value="${esc(form.retryMinutes)}" style="min-width:60px"></label>
      </div>
      <p class="hint small">${esc(strings.exRetryHint)} ${esc(form.repeat === "once" ? strings.exRetryNever : "")}</p>
      ${periodFields(form, strings)}
      <div class="toolbar">
        <label>${esc(strings.exStartDate)}<input type="date" data-exercise="startDate" value="${esc(form.startDate)}"></label>
        <label>${esc(strings.exEndDate)}<input type="date" data-exercise="endDate" value="${esc(form.endDate)}"></label>
      </div>
      <p class="hint small">${esc(strings.exDatesHint)}</p>
      <div class="toolbar"><label>${esc(strings.exApproval)}<select data-exercise="approval">
        ${option3("no", strings.exApprovalNo, !form.requireApproval)}${option3("yes", strings.exApprovalYes, form.requireApproval)}
      </select></label></div>
      ${previewLine(state, page, strings)}
      <div class="exchange-row">
        <button data-action="x-save"${state.busy ? " disabled" : ""}>${esc(strings.exSave)}</button>
        <button class="plain small" data-action="x-preview"${state.busy ? " disabled" : ""}>${esc(strings.exPreview)}</button>
        <button class="plain small" data-action="x-cancel">${esc(strings.exCancel)}</button>
      </div>
    </div>`;
}
function renderExercisePage(view) {
  var _a;
  const { strings } = view;
  const state = (_a = view.exercises) != null ? _a : emptyExercises();
  const page = view.resolution.exercisePage;
  const table = page.items.length ? `<div class="scroll"><table>
        <thead><tr><th>${esc(strings.exName)}</th><th>${esc(strings.exSource)}</th><th>${esc(strings.exGoal)}</th>
          <th>${esc(strings.exProgressTitle)}</th><th></th></tr></thead>
        <tbody>${page.items.map((item2) => itemRow(item2, page, view, state)).join("")}</tbody>
      </table></div>` : `<p class="muted">${esc(strings.exNone)}</p>`;
  const create = state.form ? "" : `<div class="exchange-row"><button data-action="x-new">${esc(strings.exNew)}</button></div>`;
  return `${how(strings)}
    <section class="block exercises">
      <h2>${esc(strings.exListTitle)}</h2>
      ${status(state)}${table}${create}${editor(view, state)}
    </section>`;
}

// src/panel-rewards-view.ts
function esc2(value) {
  return escapeHtml(value);
}
function options(values, selected, first) {
  const head = first === void 0 ? "" : `<option value="">${esc2(first)}</option>`;
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return head + all.map((value) => `<option value="${esc2(value)}"${value === selected ? " selected" : ""}>${esc2(value)}</option>`).join("");
}
function instanceOf(page, id) {
  var _a;
  return (_a = page.instances.find((one) => one.id === id)) != null ? _a : page.instances.length === 1 ? page.instances[0] : void 0;
}
function status2(state) {
  const message = state.message ? `<p class="ok" role="status">${esc2(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc2(state.error)}</pre>` : "";
  return message + error;
}
function how2(strings, page) {
  const choreops = page.installed ? `<li>${esc2(strings.rwHowChoreops)}</li>` : "";
  return `<section class="block">
      <h2>${esc2(strings.rwHowTitle)}</h2>
      <ol class="list"><li>${esc2(strings.rwHowTask)}</li><li>${esc2(strings.rwHowReward)}</li>${choreops}</ol>
      ${page.installed ? "" : `<p class="hint small">${esc2(strings.rwNoChoreops)}</p>`}
    </section>`;
}
function itemRow2(item2, view, state) {
  const { strings } = view;
  const id = ` data-privilege="${esc2(item2.privilege)}"`;
  const booked = item2.choreopsReward ? `${item2.choreopsReward}${item2.cost ? ` (${strings.rwCost}: ${item2.cost})` : ""}` : strings.none;
  const confirm = state.confirmDelete === item2.privilege ? `<tr><td colspan="4"><div class="confirm" role="alertdialog">${esc2(
    fill2(strings.rwDeleteConfirm, { name: item2.privilege })
  )} <button class="danger" data-action="r-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc2(
    strings.rwDelete
  )}</button> <button class="plain small" data-action="r-cancel">${esc2(strings.rwCancel)}</button></div></td></tr>` : "";
  return `<tr>
      <td><strong>${esc2(item2.privilege)}</strong>${item2.device ? `<div class="muted small">${esc2(strings.rwDevice)}: ${esc2(item2.device)}</div>` : ""}</td>
      <td>${item2.exercises.length ? esc2(fill2(strings.rwUsedBy, { names: item2.exercises.join(", ") })) : `<span class="error small">${esc2(strings.rwUnused)}</span>`}</td>
      <td>${esc2(booked)}</td>
      <td class="actions"><button class="plain small" data-action="r-edit"${id}>${esc2(strings.rwEdit)}</button><button class="plain small" data-action="r-delete"${id}>${esc2(
    strings.rwDelete
  )}</button></td>
    </tr>${confirm}`;
}
function choreopsChoice(form, page, strings) {
  var _a;
  if (!page.installed) return "";
  if (!page.instances.length) return `<p class="hint small">${esc2(strings.rwChoreopsEmpty)}</p>`;
  const instance = instanceOf(page, form.choreopsEntry);
  const pickInstance = page.instances.length > 1 ? `<label>${esc2(strings.rwInstance)}<select data-reward="choreopsEntry">${page.instances.map((one) => `<option value="${esc2(one.id)}"${one.id === (instance == null ? void 0 : instance.id) ? " selected" : ""}>${esc2(one.title)}</option>`).join("")}</select></label>` : "";
  const empty = instance && !instance.rewards.length ? `<p class="hint small">${esc2(strings.rwChoreopsEmpty)}</p>` : "";
  return `<div class="toolbar">${pickInstance}
      <label>${esc2(strings.rwChoreops)}<select data-reward="choreopsReward">${options(
    (_a = instance == null ? void 0 : instance.rewards) != null ? _a : [],
    form.choreopsReward,
    strings.rwChoreopsNone
  )}</select></label>
      <label>${esc2(strings.rwCost)}<input type="text" inputmode="decimal" data-reward="cost" value="${esc2(form.cost)}" style="min-width:80px"></label>
    </div>
    <p class="hint small">${esc2(strings.rwCostHint)}</p>${empty}`;
}
function editor2(view, state) {
  const form = state.form;
  if (!form) return "";
  const { strings, resolution } = view;
  const name = form.existing ? `<p><strong>${esc2(form.privilege)}</strong></p>` : `<label>${esc2(strings.rwName)}<input type="text" maxlength="80" data-reward="privilege" value="${esc2(form.privilege)}"></label>`;
  return `<div class="set-editor">
      <h3>${esc2(form.existing ? strings.rwEdit : strings.rwNew)}</h3>
      <div class="toolbar">${name}</div>
      ${form.existing ? "" : `<p class="hint small">${esc2(strings.rwNameHint)}</p>`}
      ${choreopsChoice(form, resolution.rewardPage, strings)}
      <div class="exchange-row">
        <button data-action="r-save"${state.busy ? " disabled" : ""}>${esc2(strings.rwSave)}</button>
        <button class="plain small" data-action="r-cancel">${esc2(strings.rwCancel)}</button>
      </div>
    </div>`;
}
function childrenBlock(view, state) {
  const { strings } = view;
  const page = view.resolution.rewardPage;
  if (!page.installed || !page.children.length) return "";
  if (!page.instances.length) {
    return `<section class="block"><h2>${esc2(strings.rwChildrenTitle)}</h2><p class="hint">${esc2(strings.rwChoreopsEmpty)}</p></section>`;
  }
  const rows = page.children.map((child) => {
    var _a, _b;
    const form = childForm(state, page, child);
    const instance = instanceOf(page, form.entry);
    const id = ` data-child="${esc2(child.childId)}"`;
    const pickInstance = page.instances.length > 1 ? `<select data-reward="child-entry"${id}>${page.instances.map((one) => `<option value="${esc2(one.id)}"${one.id === (instance == null ? void 0 : instance.id) ? " selected" : ""}>${esc2(one.title)}</option>`).join("")}</select> ` : "";
    return `<tr>
        <td><strong>${esc2(child.name)}</strong>${child.user ? "" : ` <span class="chip">${esc2(strings.rwNotConnected)}</span>`}</td>
        <td>${pickInstance}<select data-reward="child-user"${id} aria-label="${esc2(strings.rwUser)}">${options(
      (_a = instance == null ? void 0 : instance.users) != null ? _a : [],
      form.user,
      strings.rwNotConnected
    )}</select></td>
        <td><select data-reward="child-approver"${id} aria-label="${esc2(strings.rwApprover)}">${options(
      (_b = instance == null ? void 0 : instance.approvers) != null ? _b : [],
      form.approver,
      strings.rwApproverNone
    )}</select></td>
        <td class="actions"><button class="plain small" data-action="r-connect"${id}${state.busy ? " disabled" : ""}>${esc2(
      strings.rwConnect
    )}</button></td>
      </tr>`;
  }).join("");
  return `<section class="block">
      <h2>${esc2(strings.rwChildrenTitle)}</h2>
      <p class="hint">${esc2(strings.rwChildrenHint)}</p>
      <div class="scroll"><table>
        <thead><tr><th>${esc2(strings.child)}</th><th>${esc2(strings.rwUser)}</th><th>${esc2(strings.rwApprover)}</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      <p class="hint small">${esc2(strings.rwApproverHint)}</p>
    </section>`;
}
function missing(page, strings) {
  if (!page.items.some((item2) => item2.choreopsReward)) return "";
  const names2 = page.children.filter((child) => !child.user).map((child) => child.name);
  return names2.length ? `<p class="error small">${esc2(fill2(strings.rwMissingChild, { name: names2.join(", ") }))}</p>` : "";
}
function renderRewardPage(view) {
  var _a;
  const { strings, resolution } = view;
  const state = (_a = view.rewards) != null ? _a : emptyRewards();
  const page = resolution.rewardPage;
  const table = page.items.length ? `<div class="scroll"><table>
        <thead><tr><th>${esc2(strings.rwName)}</th><th>${esc2(strings.tabExercises)}</th>
          <th>${esc2(strings.rwChoreops)}</th><th></th></tr></thead>
        <tbody>${page.items.map((item2) => itemRow2(item2, view, state)).join("")}</tbody>
      </table></div>` : `<p class="muted">${esc2(strings.rwNone)}</p>`;
  const create = state.form ? "" : `<div class="exchange-row"><button data-action="r-new">${esc2(strings.rwNew)}</button></div>`;
  return `${how2(strings, page)}
    <section class="block task-sets">
      <h2>${esc2(strings.rwListTitle)}</h2>
      ${status2(state)}${missing(page, strings)}${table}${create}${editor2(view, state)}
    </section>
    ${childrenBlock(view, state)}
    <details class="block"><summary>${esc2(strings.rwDetails)}</summary>
      <p class="hint small">${esc2(strings.rwDetailsHint)}</p>
      ${renderRules(resolution.rules, view)}${renderRewards(resolution.rewards, view)}
      ${renderLinks(resolution.choreopsLinks, view)}${renderChoreOpsRewards(resolution.choreopsRewards, view)}
    </details>`;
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
  .task-sets { display: flex; flex-direction: column; gap: 8px; }
  .set-editor { display: flex; flex-direction: column; gap: 8px; padding: 12px; border: 1px dashed var(--divider-color); border-radius: 8px; }
  .bulk { margin-bottom: 8px; }
  .bulk select { min-height: 32px; padding: 4px 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  .confirm { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 10px 12px; margin: 8px 0; border-radius: 8px; border: 1px solid var(--error-color); }
  .confirm .buttons { display: flex; gap: 8px; }
  button.danger { background: var(--error-color); border-color: var(--error-color); color: var(--text-primary-color); }
  button.small { min-height: 32px; padding: 4px 10px; font-size: 0.85rem; }
  td.actions { white-space: nowrap; }
  tr.inactive td { color: var(--secondary-text-color); }
  .chip.off { opacity: 0.55; text-decoration: line-through; }
  .task-pick { max-height: 260px; overflow-y: auto; padding: 8px; border: 1px solid var(--divider-color); border-radius: 6px; }
  details.block summary { cursor: pointer; font-weight: 600; }
  ol.list li { margin-bottom: 4px; }
  label.check { display: inline-flex; flex-direction: row; align-items: center; gap: 4px; }
  td.center, th.center { text-align: center; }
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
function exportMessage(entryId, format, setId) {
  return __spreadValues(__spreadValues({ type: CMD_EXPORT_TASKS, format }, setId ? { set_id: setId } : {}), target(entryId));
}
function importMessage(entryId, text4, dryRun, setId) {
  const set = setId ? { set_id: setId } : {};
  return __spreadValues(__spreadValues({ type: CMD_IMPORT_TASKS, document: text4, dry_run: dryRun }, set), target(entryId));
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
  return fill2(summary.dry_run ? strings.exchangeChecked : strings.exchangeImported, values);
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
  const skipped = state.skipped.length ? `<p class="muted">${escapeHtml(fill2(strings.exchangeSkipped, { count: state.skipped.length }))}</p>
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
  setText(text4, rerender = false) {
    this.state = __spreadProps(__spreadValues({}, this.state), { text: text4 });
    if (rerender) this.render();
  }
  async exportTasks(hass, entryId, format, strings, setId) {
    var _a;
    this._start();
    try {
      const answer = await hass.callWS(exportMessage(entryId, format, setId));
      const file = exportFile(answer, format);
      this.save(file.name, file.content, file.mime);
      const skipped = ((_a = answer.skipped) != null ? _a : []).map((item2) => `${item2.task_id}: ${item2.reason}`);
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, skipped, message: fill2(strings.exportDone, { name: file.name }) });
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorText(error) });
    }
    this.render();
  }
  async importTasks(hass, entryId, dryRun, strings, setId) {
    if (!this.state.text.trim()) return;
    this._start();
    try {
      const summary = await hass.callWS(
        importMessage(entryId, this.state.text, dryRun, setId)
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
    const text4 = (_a = note.text) != null ? _a : "";
    const gaps = [];
    const pattern = /\{\{c\d+::([^:}]+)/g;
    for (let match = pattern.exec(text4); match; match = pattern.exec(text4)) gaps.push(match[1]);
    const solution = gaps.join(", ");
    return { question: text4.replace(/\{\{c\d+::([^:}]+)(?:::[^}]*)?\}\}/g, "[\u2026]"), solution };
  }
  if (note.type === "choice") {
    const options2 = (_b = note.options) != null ? _b : [];
    return {
      question: `${(_c = note.question) != null ? _c : ""} (${options2.join(" / ")})`,
      solution: (_e = options2[(_d = note.correct) != null ? _d : -1]) != null ? _e : ""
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
    (_, i) => option(String(i + 1), fill2(strings.gradeN, { grade: i + 1 }), String(form.grade))
  ).join("");
  const languages = GENERATOR_LANGUAGES.map(
    (code) => option(code, languageLabel(code, language), form.language)
  ).join("");
  const kinds = NOTE_KINDS.map(
    (kind) => `<label class="check"><input type="checkbox" data-gen="kind" value="${kind}"${form.kinds.includes(kind) ? " checked" : ""}> ${escapeHtml(kindOf(kind, strings))}</label>`
  ).join("");
  const missing2 = entities.length ? "" : `<p class="muted" role="note">${escapeHtml(strings.generateNoEntity)}</p>`;
  return `<h3>${escapeHtml(strings.generate)}</h3>
    <p class="hint">${escapeHtml(strings.generateHint)}</p>${missing2}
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
  const problems = state.problems.length ? `<p class="muted">${escapeHtml(fill2(strings.generateProblems, { count: state.problems.length }))}</p>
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
  return `<p><strong>${escapeHtml(fill2(strings.generatePreview, { count: notes.length }))}</strong></p>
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
  async accept(hass, entryId, strings, setId) {
    const document2 = this.state.document;
    if (!document2) return;
    const notes = document2.notes.filter((note) => !this.state.dropped.includes(note.id));
    if (!notes.length) return;
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, error: void 0 });
    this.render();
    try {
      await hass.callWS(__spreadValues(__spreadValues({
        type: CMD_IMPORT_TASKS,
        document: JSON.stringify(__spreadProps(__spreadValues({}, document2), { notes }))
      }, setId ? { set_id: setId } : {}), entryId ? { config_entry_id: entryId } : {}));
      this.state = __spreadProps(__spreadValues({}, this.state), {
        busy: false,
        document: void 0,
        problems: [],
        dropped: [],
        message: fill2(strings.generateAccepted, { count: notes.length })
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
    set: ALL,
    child: ALL,
    group: "subject",
    page: 1,
    pageSize: PAGE_SIZES[0]
  };
}
function haystack(task) {
  return [task.question, task.id, task.subject, ...task.tags].join(" ").toLowerCase();
}
function matches(task, query, words, offered) {
  if (query.set === NONE ? task.sets.length > 0 : query.set && !task.sets.includes(query.set)) {
    return false;
  }
  if (query.child && offered && !offered.has(task.id)) return false;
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
    const text4 = haystack(task);
    if (!words.every((word) => text4.includes(word))) return false;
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
function queryTasks(tasks, query, offered) {
  var _a, _b;
  const words = query.search.toLowerCase().split(/\s+/).filter((word) => word !== "");
  const kept = tasks.filter((task) => matches(task, query, words, offered));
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
    filtered: words.length > 0 || query.subject !== ALL || query.grade !== ALL || query.kind !== ALL || query.topic !== ALL || query.lang !== ALL || query.set !== ALL || query.child !== ALL,
    matchedIds: sorted.map(({ task }) => task.id)
  };
}

// src/panel-manage.ts
var CMD_DELETE_TASKS = "lerntausch/delete_tasks";
var CMD_SAVE_TASK_SET = "lerntausch/save_task_set";
var CMD_DELETE_TASK_SET = "lerntausch/delete_task_set";
var CMD_SAVE_CHILD_PLAN = "lerntausch/save_child_plan";
var TARGET_KEY = "lerntausch-target-set";
function storedTarget() {
  var _a, _b;
  try {
    return (_b = (_a = globalThis.localStorage) == null ? void 0 : _a.getItem(TARGET_KEY)) != null ? _b : "";
  } catch (e) {
    return "";
  }
}
function storeTarget(value) {
  var _a;
  try {
    (_a = globalThis.localStorage) == null ? void 0 : _a.setItem(TARGET_KEY, value);
  } catch (e) {
  }
}
function emptyManage() {
  return { selected: [], bulkSet: "", bulkChild: "", target: storedTarget(), busy: false };
}
function manageContext(view, hass, entryId) {
  const child = view.resolution.children.find((one) => one.id === view.taskQuery.child);
  const page = queryTasks(view.resolution.tasks, view.taskQuery, child ? new Set(child.taskIds) : void 0);
  return {
    hass,
    entryId,
    strings: view.strings,
    resolution: view.resolution,
    pageIds: page.groups.reduce((all, group) => all.concat(group.rows.map((row) => row.id)), []),
    matchedIds: page.matchedIds
  };
}
var TaskManager = class {
  constructor(render, changed, exportSet) {
    this.render = render;
    this.changed = changed;
    this.exportSet = exportSet;
    this.state = emptyManage();
  }
  /** The set id the import and the generator should fill, if any. */
  target(resolution) {
    const id = this.state.target;
    return id && resolution.taskSets.some((set) => set.id === id) ? id : void 0;
  }
  /** Forget ticked tasks that are gone after a read. */
  prune(resolution) {
    const known = new Set(resolution.tasks.map((task) => task.id));
    const selected = this.state.selected.filter((id) => known.has(id));
    if (selected.length !== this.state.selected.length) this.state = __spreadProps(__spreadValues({}, this.state), { selected });
  }
  /** A checkbox, a select or a field of the management changed. */
  input(field, target2, ctx, type = "change") {
    var _a, _b, _c, _d;
    if (field === "editor-name" !== (type === "input")) return;
    const value = String((_a = target2.value) != null ? _a : "");
    const checked = target2.checked === true;
    if (field === "select") {
      const id = (_b = target2.dataset.task) != null ? _b : "";
      this._select([id], checked);
      this.render("results");
    } else if (field === "select-page") {
      this._select(ctx.pageIds, checked);
      this.render("results");
    } else if (field === "bulk-set") {
      this.state = __spreadProps(__spreadValues({}, this.state), { bulkSet: value });
    } else if (field === "bulk-child") {
      this.state = __spreadProps(__spreadValues({}, this.state), { bulkChild: value });
    } else if (field === "target") {
      storeTarget(value);
      this.state = __spreadProps(__spreadValues({}, this.state), { target: value });
    } else if (field === "set-enabled") {
      void this._save(ctx, { set_id: target2.dataset.set, enabled: checked }, false);
    } else if (field === "set-match") {
      void this._save(ctx, { set_id: target2.dataset.set, match_grade: checked }, false);
    } else if (field === "set-all") {
      void this._save(ctx, { set_id: target2.dataset.set, all_children: checked }, false);
    } else if (field === "set-child") {
      const set = ctx.resolution.taskSets.find((one) => one.id === target2.dataset.set);
      const id = (_c = target2.dataset.child) != null ? _c : "";
      if (!set || !id) return;
      const rest = set.childIds.filter((one) => one !== id);
      void this._save(ctx, { set_id: set.id, child_ids: checked ? [...rest, id] : rest }, false);
    } else if (field === "child-math") {
      void this._plan(ctx, { child_id: (_d = target2.dataset.child) != null ? _d : "", generate_math: checked }, "sets");
    } else if (this.state.editor) {
      const editor4 = __spreadValues({}, this.state.editor);
      if (field === "editor-name") editor4.name = value;
      else if (field === "editor-enabled") editor4.enabled = checked;
      else if (field === "editor-match") editor4.matchGrade = checked;
      this.state = __spreadProps(__spreadValues({}, this.state), { editor: editor4 });
    }
  }
  /** A button of the management was pressed (its action starts with ``m-``). */
  action(action, element, ctx) {
    var _a, _b, _c;
    const setId = (_a = element.dataset.set) != null ? _a : "";
    const set = ctx.resolution.taskSets.find((one) => one.id === setId);
    if (action === "m-select-matches") this._select(ctx.matchedIds, true);
    else if (action === "m-select-none") this.state = __spreadProps(__spreadValues({}, this.state), { selected: [] });
    else if (action === "m-delete") {
      const ids2 = element.dataset.task ? [element.dataset.task] : this.state.selected;
      if (ids2.length) this.state = __spreadProps(__spreadValues({}, this.state), { confirmDelete: ids2, message: void 0, error: void 0 });
    } else if (action === "m-delete-cancel") this.state = __spreadProps(__spreadValues({}, this.state), { confirmDelete: void 0 });
    else if (action === "m-delete-yes") return void this._delete(ctx);
    else if (action === "m-add" || action === "m-remove") return void this._bulk(ctx, action === "m-add");
    else if (action === "m-hide") {
      const ids2 = this.state.selected;
      if (!this.state.bulkChild || !ids2.length) return;
      return void this._plan(ctx, { child_id: this.state.bulkChild, hide_task_ids: ids2 }, "results");
    } else if (action === "m-show-again") {
      const fields = { child_id: (_b = element.dataset.child) != null ? _b : "", show_task_ids: [(_c = element.dataset.task) != null ? _c : ""] };
      return void this._plan(ctx, fields, "sets");
    } else if (action === "m-set-new") {
      this.state = __spreadProps(__spreadValues({}, this.state), { editor: { name: "", enabled: true, matchGrade: true }, message: void 0 });
      return this.render("sets");
    } else if (action === "m-set-edit" && set) {
      this.state = __spreadProps(__spreadValues({}, this.state), {
        editor: { setId: set.id, name: set.name, enabled: set.enabled, matchGrade: set.matchGrade },
        message: void 0
      });
      return this.render("sets");
    } else if (action === "m-set-cancel") {
      this.state = __spreadProps(__spreadValues({}, this.state), { editor: void 0, confirmSet: void 0 });
      return this.render("sets");
    } else if (action === "m-set-save" && this.state.editor) {
      const editor4 = this.state.editor;
      return void this._save(
        ctx,
        { set_id: editor4.setId, name: editor4.name, enabled: editor4.enabled, match_grade: editor4.matchGrade },
        true
      );
    } else if (action === "m-set-delete" && set) {
      this.state = __spreadProps(__spreadValues({}, this.state), { confirmSet: set.id, editor: void 0 });
      return this.render("sets");
    } else if (action === "m-set-delete-yes" && set) return void this._deleteSet(ctx, set.id);
    else if (action === "m-set-export" && set) return this.exportSet(set.id);
    else return;
    this.render("results");
  }
  _select(ids2, checked) {
    const wanted = new Set(ids2.filter((id) => id !== ""));
    const rest = this.state.selected.filter((id) => !wanted.has(id));
    this.state = __spreadProps(__spreadValues({}, this.state), { selected: checked ? [...rest, ...wanted] : rest });
  }
  async _call(ctx, message, part) {
    if (!ctx.hass) return void 0;
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, where: part, message: void 0, error: void 0 });
    this.render(part);
    try {
      const answer = await ctx.hass.callWS(__spreadValues(__spreadValues({}, message), ctx.entryId ? { config_entry_id: ctx.entryId } : {}));
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false });
      return answer != null ? answer : {};
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorMessage(error) });
      this.render(part);
      return void 0;
    }
  }
  async _delete(ctx) {
    var _a;
    const ids2 = (_a = this.state.confirmDelete) != null ? _a : [];
    if (!ids2.length) return;
    const answer = await this._call(ctx, { type: CMD_DELETE_TASKS, task_ids: ids2 }, "results");
    if (!answer) return;
    const removed = Array.isArray(answer.rules_removed) ? answer.rules_removed.map(String) : [];
    const gone = new Set(ids2);
    const message = fill2(ctx.strings.deleted, { count: ids2.length }) + (removed.length ? ` ${fill2(ctx.strings.deletedRules, { rules: removed.join(", ") })}` : "");
    this.state = __spreadProps(__spreadValues({}, this.state), {
      confirmDelete: void 0,
      selected: this.state.selected.filter((id) => !gone.has(id)),
      message
    });
    this.changed();
  }
  async _bulk(ctx, add) {
    const set = ctx.resolution.taskSets.find((one) => one.id === this.state.bulkSet);
    const ids2 = this.state.selected;
    if (!set || !ids2.length) return;
    const field = add ? "add_task_ids" : "remove_task_ids";
    const answer = await this._call(ctx, { type: CMD_SAVE_TASK_SET, set_id: set.id, [field]: ids2 }, "results");
    if (!answer) return;
    const text4 = add ? ctx.strings.addedToSet : ctx.strings.removedFromSet;
    this.state = __spreadProps(__spreadValues({}, this.state), { message: fill2(text4, { count: ids2.length, name: set.name }) });
    this.changed();
  }
  async _save(ctx, fields, closes) {
    var _a, _b;
    const message = { type: CMD_SAVE_TASK_SET };
    for (const [key, value] of Object.entries(fields)) if (value !== void 0) message[key] = value;
    const answer = await this._call(ctx, message, "sets");
    if (!answer) return;
    this.state = __spreadProps(__spreadValues({}, this.state), {
      editor: closes ? void 0 : this.state.editor,
      message: fill2(ctx.strings.setSaved, { name: String((_b = (_a = answer.name) != null ? _a : fields.name) != null ? _b : "") })
    });
    this.changed();
  }
  async _plan(ctx, fields, part) {
    var _a, _b;
    const answer = await this._call(ctx, __spreadValues({ type: CMD_SAVE_CHILD_PLAN }, fields), part);
    if (!answer) return;
    const child = ctx.resolution.children.find((one) => one.id === fields.child_id);
    const name = (_b = child == null ? void 0 : child.name) != null ? _b : String((_a = fields.child_id) != null ? _a : "");
    const hidden = Array.isArray(fields.hide_task_ids) ? fields.hide_task_ids.length : 0;
    const message = hidden ? fill2(ctx.strings.hiddenFor, { count: hidden, name }) : fill2(ctx.strings.shownFor, { name });
    this.state = __spreadProps(__spreadValues({}, this.state), { selected: hidden ? [] : this.state.selected, message });
    this.changed();
  }
  _forgetTarget(setId) {
    if (this.state.target !== setId) return this.state.target;
    storeTarget("");
    return "";
  }
  async _deleteSet(ctx, setId) {
    const answer = await this._call(ctx, { type: CMD_DELETE_TASK_SET, set_id: setId }, "sets");
    if (!answer) return;
    this.state = __spreadProps(__spreadValues({}, this.state), {
      confirmSet: void 0,
      bulkSet: this.state.bulkSet === setId ? "" : this.state.bulkSet,
      target: this._forgetTarget(setId),
      message: ctx.strings.setDeleted
    });
    this.changed();
  }
};

// src/panel-sets.ts
function button(action, label, extra = "", disabled = false) {
  const cls = extra.includes('class="danger"') ? "" : ' class="plain small"';
  return `<button${cls} data-action="${action}"${extra}${disabled ? " disabled" : ""}>${escapeHtml(label)}</button>`;
}
function status3(state, where) {
  if (state.where !== where) return "";
  const message = state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : "";
  return message + error;
}
function check(field, attrs, label, checked, disabled) {
  return `<input type="checkbox" data-manage="${field}"${attrs} aria-label="${escapeHtml(label)}"${checked ? " checked" : ""}${disabled ? " disabled" : ""}>`;
}
function setRow(set, view, state) {
  const { strings } = view;
  const children = view.resolution.children;
  const id = ` data-set="${escapeHtml(set.id)}"`;
  const confirm = state.confirmSet === set.id ? `<tr><td colspan="${children.length + 6}"><div class="confirm" role="alertdialog">${escapeHtml(
    fill2(strings.setDeleteConfirm, { name: set.name })
  )} ${button("m-set-delete-yes", strings.delete, `${id} class="danger"`, state.busy)}
          ${button("m-set-cancel", strings.setCancel)}</div></td></tr>` : "";
  const cells = children.map(
    (child) => `<td class="center">${check(
      "set-child",
      `${id} data-child="${escapeHtml(child.id)}"`,
      `${set.name}: ${child.name}`,
      set.allChildren || set.childIds.includes(child.id),
      state.busy || set.allChildren
    )}</td>`
  ).join("");
  return `<tr${set.enabled ? "" : ' class="inactive"'}>
      <td>${escapeHtml(set.name)}${set.enabled ? "" : ` <span class="chip">${escapeHtml(strings.setInactive)}</span>`}</td>
      <td>${set.taskIds.length}</td>
      <td class="center">${check("set-enabled", id, strings.setActive, set.enabled, state.busy)}</td>
      <td class="center">${check("set-match", id, strings.setMatchGrade, set.matchGrade, state.busy)}</td>
      <td class="center">${check("set-all", id, strings.setAllColumn, set.allChildren, state.busy)}</td>
      ${cells}
      <td class="actions">${button("m-set-edit", strings.setEdit, id)}${button("m-set-export", strings.setExport, id)}${button(
    "m-set-delete",
    strings.delete,
    id
  )}</td>
    </tr>${confirm}`;
}
function editor3(view, state) {
  const form = state.editor;
  if (!form) return "";
  const { strings } = view;
  return `<div class="set-editor">
      <h3>${escapeHtml(form.setId ? strings.setEdit : strings.setNew)}</h3>
      <div class="toolbar">
        <label>${escapeHtml(strings.setName)}<input type="text" maxlength="80" data-manage="editor-name"
          value="${escapeHtml(form.name)}"></label>
        <label class="check"><input type="checkbox" data-manage="editor-enabled"${form.enabled ? " checked" : ""}> ${escapeHtml(
    strings.setActive
  )}</label>
        <label class="check"><input type="checkbox" data-manage="editor-match"${form.matchGrade ? " checked" : ""}> ${escapeHtml(
    strings.setMatchGrade
  )}</label>
      </div>
      <p class="hint small">${escapeHtml(strings.setChildrenHint)}</p>
      <div class="exchange-row">
        <button data-action="m-set-save"${state.busy ? " disabled" : ""}>${escapeHtml(strings.setSave)}</button>
        ${button("m-set-cancel", strings.setCancel)}
      </div>
    </div>`;
}
function exceptionList(child, view, busy) {
  if (!child.exceptions.length) return "";
  const questions = new Map(view.resolution.tasks.map((task) => [task.id, task.question]));
  const items = child.exceptions.map(
    (id) => `<li>${escapeHtml(questions.get(id) || id)} ${button(
      "m-show-again",
      view.strings.showAgain,
      ` data-child="${escapeHtml(child.id)}" data-task="${escapeHtml(id)}"`,
      busy
    )}</li>`
  ).join("");
  return `<details><summary>${escapeHtml(view.strings.exceptions)} (${child.exceptions.length})</summary>
    <ul class="list">${items}</ul></details>`;
}
function whoGets(view, state) {
  const { strings, resolution } = view;
  if (!resolution.children.length) return "";
  const items = resolution.children.map((child) => {
    const sets = resolution.taskSets.filter((set) => setReaches(set, child.id)).map((set) => set.name);
    const practises = sets.length ? fill2(strings.childSets, { sets: sets.join(", ") }) : strings.childNoSets;
    const count2 = child.setTaskIds.length;
    const what = count2 ? fill2(strings.childCounts, { count: count2, fit: child.taskIds.length }) : strings.childNone;
    const show = child.taskIds.length ? ` ${button("filter-child", strings.showTasks, ` data-child="${escapeHtml(child.id)}"`)}` : "";
    const grade = child.grade === void 0 ? "" : ` (${fill2(strings.gradeN, { grade: child.grade })})`;
    const math = `<label class="check small">${check(
      "child-math",
      ` data-child="${escapeHtml(child.id)}"`,
      strings.generateMath,
      child.generateMath,
      state.busy
    )} ${escapeHtml(strings.generateMath)}</label>`;
    return `<li><strong>${escapeHtml(child.name)}</strong>${escapeHtml(grade)} ${escapeHtml(practises)}. ${escapeHtml(
      what
    )}${show}<br>${math}${exceptionList(child, view, state.busy)}</li>`;
  }).join("");
  return `<h3>${escapeHtml(strings.whoGets)}</h3>
    <p class="hint small">${escapeHtml(strings.whoGetsHint)}</p>
    <ul class="list">${items}</ul>`;
}
function setOptions(sets, selected, first) {
  const options2 = sets.map(
    (set) => `<option value="${escapeHtml(set.id)}"${set.id === selected ? " selected" : ""}>${escapeHtml(set.name)}</option>`
  );
  return `<option value="">${escapeHtml(first)}</option>${options2.join("")}`;
}
function renderSetsBlock(view) {
  var _a;
  const { strings, resolution } = view;
  const state = (_a = view.manage) != null ? _a : emptyManage();
  const sets = resolution.taskSets;
  const heads = resolution.children.map(
    (child) => `<th class="center">${escapeHtml(child.name)}<br><span class="muted small">${child.setTaskIds.length}/${child.taskIds.length}</span></th>`
  ).join("");
  const orphans = orphanIds(
    resolution.tasks.map((task) => task.id),
    sets
  );
  const orphanRow = orphans.length ? `<tr class="inactive"><td>${escapeHtml(strings.orphanRow)}</td><td>${orphans.length}</td>
        <td colspan="${resolution.children.length + 4}" class="muted">${escapeHtml(
    fill2(strings.orphanHint, { count: orphans.length })
  )}</td></tr>` : "";
  const table = sets.length ? `<div class="scroll"><table>
        <thead><tr><th>${escapeHtml(strings.setName)}</th><th>${escapeHtml(strings.tasks)}</th>
          <th>${escapeHtml(strings.setActive)}</th><th>${escapeHtml(strings.setMatchGrade)}</th>
          <th>${escapeHtml(strings.setAllColumn)}</th>${heads}<th></th></tr></thead>
        <tbody>${sets.map((set) => setRow(set, view, state)).join("")}${orphanRow}</tbody>
      </table></div>` : `<p class="muted">${escapeHtml(strings.noTaskSets)}</p>`;
  const target2 = sets.length ? `<div class="toolbar"><label>${escapeHtml(strings.importTarget)}<select data-manage="target">${setOptions(
    sets,
    state.target,
    strings.importTargetNone
  )}</select></label></div>` : "";
  return `<h2>${escapeHtml(strings.taskSets)}</h2>
    <p class="hint">${escapeHtml(strings.taskSetsHint)}</p>
    ${status3(state, "sets")}${table}
    ${state.editor ? editor3(view, state) : `<div class="exchange-row"><button data-action="m-set-new">${escapeHtml(strings.setNew)}</button></div>`}
    ${target2}
    ${whoGets(view, state)}`;
}
function renderSelectionBar(view, page) {
  var _a;
  const { strings, resolution } = view;
  const state = (_a = view.manage) != null ? _a : emptyManage();
  const count2 = state.selected.length;
  const matches2 = page.matched > count2 || !page.matchedIds.every((id) => state.selected.includes(id)) ? button("m-select-matches", fill2(strings.selectMatches, { count: page.matched })) : "";
  const tools = count2 ? `<select data-manage="bulk-set" aria-label="${escapeHtml(strings.chooseSet)}">${setOptions(
    resolution.taskSets,
    state.bulkSet,
    strings.chooseSet
  )}</select>
      ${resolution.taskSets.length ? button("m-add", strings.addToSet, "", state.busy) + button("m-remove", strings.removeFromSet, "", state.busy) : ""}
      <select data-manage="bulk-child" aria-label="${escapeHtml(strings.chooseChild)}"><option value="">${escapeHtml(
    strings.chooseChild
  )}</option>${resolution.children.map(
    (child) => `<option value="${escapeHtml(child.id)}"${child.id === state.bulkChild ? " selected" : ""}>${escapeHtml(
      child.name
    )}</option>`
  ).join("")}</select>
      ${resolution.children.length ? button("m-hide", strings.hideForChild, "", state.busy) : ""}
      ${button("m-delete", strings.delete, ' class="danger"', state.busy)}
      ${button("m-select-none", strings.selectNone)}` : "";
  return `<div class="bulk exchange-row"><span class="muted">${escapeHtml(
    fill2(strings.selected, { count: count2 })
  )}</span>${matches2}${tools}</div>${renderDeleteConfirm(view, state)}${status3(state, "results")}`;
}
function renderDeleteConfirm(view, state) {
  const ids2 = state.confirmDelete;
  if (!(ids2 == null ? void 0 : ids2.length)) return "";
  const { strings, resolution } = view;
  const wanted = new Set(ids2);
  const rules = /* @__PURE__ */ new Set();
  for (const task of resolution.tasks) {
    if (wanted.has(task.id)) for (const privilege of task.privileges) rules.add(privilege);
  }
  const ruleText = rules.size ? ` ${fill2(strings.deleteRules, { rules: [...rules].join(", ") })}` : "";
  return `<div class="confirm" role="alertdialog">${escapeHtml(
    fill2(strings.deleteConfirm, { count: ids2.length }) + ruleText
  )}
    <span class="buttons">${button("m-delete-yes", strings.deleteYes, ' class="danger"', state.busy)}${button(
    "m-delete-cancel",
    strings.setCancel
  )}</span></div>`;
}
function renderPageCheckbox(view, page) {
  var _a;
  const state = (_a = view.manage) != null ? _a : emptyManage();
  const ids2 = page.groups.reduce((all2, group) => all2.concat(group.rows.map((row) => row.id)), []);
  const all = ids2.length > 0 && ids2.every((id) => state.selected.includes(id));
  return `<input type="checkbox" data-manage="select-page" aria-label="${escapeHtml(view.strings.selectPage)}"${all ? " checked" : ""}>`;
}
function renderRowCheckbox(view, task) {
  var _a;
  const selected = ((_a = view.manage) != null ? _a : emptyManage()).selected.includes(task.id);
  return `<input type="checkbox" data-manage="select" data-task="${escapeHtml(task.id)}" aria-label="${escapeHtml(
    task.question || task.id
  )}"${selected ? " checked" : ""}>`;
}
function renderSetChips(view, task) {
  const names2 = new Map(view.resolution.taskSets.map((set) => [set.id, set]));
  return task.sets.map((id) => {
    const set = names2.get(id);
    const label = set ? set.name : id;
    return `<span class="chip${set && !set.enabled ? " off" : ""}">${escapeHtml(label)}</span>`;
  }).join("");
}

// src/panel-tasks-view.ts
function option2(value, label, selected) {
  const mark = value === selected ? " selected" : "";
  return `<option value="${escapeHtml(value)}"${mark}>${escapeHtml(label)}</option>`;
}
function select(name, label, options2) {
  return `<label>${escapeHtml(label)}<select data-filter="${name}">${options2}</select></label>`;
}
function renderTaskToolbar(view, options2) {
  const { strings } = view;
  const query = view.taskQuery;
  const subjects = option2(ALL, strings.allSubjects, query.subject) + options2.subjects.map((key) => option2(key, subjectLabel(key, view.language, view.labels), query.subject)).join("") + (options2.withoutSubject ? option2(NONE, strings.noSubject, query.subject) : "");
  const grades = option2(ALL, strings.allGrades, query.grade) + options2.grades.map((grade) => option2(String(grade), fill2(strings.gradeN, { grade }), query.grade)).join("") + (options2.withoutGrade ? option2(NONE, strings.noGrade, query.grade) : "");
  const kinds = option2(ALL, strings.allKinds, query.kind) + options2.kinds.map((kind) => option2(kind, kindLabel(kind, strings), query.kind)).join("");
  const topics = option2(ALL, strings.allTopics, query.topic) + options2.topics.map((tag) => option2(tag, topicLabel(tag, view.labels), query.topic)).join("");
  const langs = option2(ALL, strings.allLanguages, query.lang) + options2.langs.map((code) => option2(code, languageLabel(code, view.language), query.lang)).join("");
  const sets = option2(ALL, strings.allSets, query.set) + view.resolution.taskSets.map((set) => option2(set.id, set.name, query.set)).join("") + option2(NONE, strings.noSet, query.set);
  const children = option2(ALL, strings.allChildren, query.child) + view.resolution.children.map((child) => option2(child.id, child.name, query.child)).join("");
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
      ${options2.topics.length ? select("topic", strings.topics, topics) : ""}
      ${options2.langs.length ? select("lang", strings.language, langs) : ""}
      ${view.resolution.taskSets.length ? select("set", strings.setColumn, sets) : ""}
      ${view.resolution.children.length ? select("child", strings.childFilter, children) : ""}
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
    label = group.key === NONE ? strings.noGrade : fill2(strings.gradeN, { grade: group.key });
  } else {
    label = kindLabel(group.key, strings);
  }
  return `<tr class="group"><td colspan="9">${escapeHtml(label)}<span class="count">${group.total}</span></td></tr>`;
}
function renderTaskResults(view) {
  const { strings } = view;
  const tasks = view.resolution.tasks;
  if (!tasks.length) return `<div class="muted">${escapeHtml(strings.noTasks)}</div>`;
  const child = view.resolution.children.find((one) => one.id === view.taskQuery.child);
  const page = queryTasks(tasks, view.taskQuery, child ? new Set(child.taskIds) : void 0);
  const summary = page.filtered ? fill2(strings.filtered, { count: page.matched, total: page.total }) : `${page.total} ${strings.tasks}`;
  const reset = page.filtered ? `<button class="plain" data-action="reset-filters">${escapeHtml(strings.resetFilters)}</button>` : "";
  if (!page.matched) {
    return `<p class="muted">${escapeHtml(strings.noMatch)}</p>${reset}`;
  }
  const rows = page.groups.map(
    (group) => groupHeading(group, view.taskQuery.group, view) + group.rows.map(
      (task) => `<tr>
        <td>${renderRowCheckbox(view, task)}</td>
        <td>${escapeHtml(task.question || task.id)}<div class="muted small">${escapeHtml(task.id)}${task.lang ? ` \xB7 ${escapeHtml(languageLabel(task.lang, view.language))}` : ""}</div></td>
        <td>${task.grade === void 0 ? "" : escapeHtml(String(task.grade))}</td>
        <td>${escapeHtml(task.subject ? subjectLabel(task.subject, view.language, view.labels) : strings.none)}
          ${task.tags.map((tag) => `<span class="chip">${escapeHtml(topicLabel(tag, view.labels))}</span>`).join("")}</td>
        <td>${escapeHtml(kindLabel(task.kind, strings))}</td>
        <td>${task.privileges.length ? task.privileges.map((name) => `<span class="chip">${escapeHtml(name)}</span>`).join("") : `<span class="muted">${escapeHtml(strings.notUsed)}</span>`}</td>
        <td>${renderSetChips(view, task)}</td>
        <td>${imageCell(task.id, task.image, strings)}</td>
        <td><button class="plain small" data-action="m-delete" data-task="${escapeHtml(task.id)}"
          aria-label="${escapeHtml(`${strings.delete}: ${task.question || task.id}`)}">${escapeHtml(strings.delete)}</button></td>
      </tr>`
    ).join("")
  ).join("");
  const imageError = view.imageError ? `<pre class="error" role="alert">${escapeHtml(view.imageError)}</pre>` : "";
  return `${imageError}<div class="pager"><span class="muted">${escapeHtml(summary)}</span>${reset}</div>
    ${renderSelectionBar(view, page)}
    <div class="scroll"><table>
      <thead><tr>
        <th>${renderPageCheckbox(view, page)}</th>
        <th>${escapeHtml(strings.question)}</th>
        <th>${escapeHtml(strings.grade)}</th>
        <th>${escapeHtml(strings.subject)} / ${escapeHtml(strings.topics)}</th>
        <th>${escapeHtml(strings.kind)}</th>
        <th>${escapeHtml(strings.usedBy)}</th>
        <th>${escapeHtml(strings.setColumn)}</th>
        <th>${escapeHtml(strings.image)}</th>
        <th></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="pager">
      <span class="muted">${escapeHtml(fill2(strings.range, { from: page.from, to: page.to, count: page.matched }))}</span>
      <span class="buttons">
        <button class="plain" data-action="page" data-page="${page.page - 1}"${page.page <= 1 ? " disabled" : ""}>${escapeHtml(strings.previous)}</button>
        <span>${escapeHtml(fill2(strings.pageOf, { page: page.page, pages: page.pages }))}</span>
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
  return `<section class="block task-sets">${renderSetsBlock(view)}</section>
    <section class="block">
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
var PANEL_TABS = ["overview", "children", "tasks", "exercises", "rewards", "parents"];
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
    imageError: view.imageError,
    manage: view.manage,
    rewards: view.rewards,
    exercises: view.exercises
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
    exercises: resolution.exercisePage.items.length,
    rewards: resolution.rewardPage.items.length,
    parents: resolution.parents.length + resolution.approvers.length
  };
}
function tabLabel(tab, strings) {
  if (tab === "overview") return strings.tabOverview;
  if (tab === "rewards") return strings.tabRewards;
  if (tab === "exercises") return strings.tabExercises;
  return strings[tab];
}
function renderBody2(resolution, view) {
  var _a;
  const { strings } = view;
  if (!resolution.isParent) {
    return `<div class="muted">${escapeHtml(strings.noRights)}</div>`;
  }
  const numbers = counts(resolution);
  const empty = Object.values(numbers).every((count2) => count2 === 0);
  if (empty) {
    return `<div class="block"><div class="muted">${escapeHtml(strings.empty)}</div></div>`;
  }
  const active = (_a = view.tab) != null ? _a : "overview";
  const tabs = PANEL_TABS.map((tab) => {
    const count2 = tab === "overview" ? "" : `<span class="count">${numbers[tab]}</span>`;
    return `<button role="tab" data-action="tab" data-tab="${tab}" aria-selected="${tab === active ? "true" : "false"}">${escapeHtml(tabLabel(tab, strings))}${count2}</button>`;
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
    case "exercises":
      return renderExercisePage(view);
    case "rewards":
      return renderRewardPage(view);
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
var DE2 = __spreadProps(__spreadValues(__spreadValues(__spreadValues(__spreadValues({}, TASK_TOOLS_DE), TASK_SETS_DE), REWARDS_DE), EXERCISES_DE), {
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
var EN2 = __spreadProps(__spreadValues(__spreadValues(__spreadValues(__spreadValues({}, TASK_TOOLS_EN), TASK_SETS_EN), REWARDS_EN), EXERCISES_EN), {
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

// src/panel-nav.ts
function isUnauthorized(error) {
  if (!error || typeof error !== "object") return false;
  const record = error;
  const code = typeof record.code === "string" ? record.code.toLowerCase() : "";
  if (code === "unauthorized") return true;
  const message = typeof record.message === "string" ? record.message.toLowerCase() : "";
  return message.includes("unauthorized");
}
function readTab() {
  const hash = typeof location === "undefined" ? "" : location.hash.replace(/^#/, "");
  if (hash === "rules" || hash === "choreops") return "rewards";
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

// src/panel.ts
var GET_CONFIG = "lerntausch/get_config";
var READ_TIMEOUT_MS = 1e4;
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
    /** The task management: selection, deleting, task sets; a write reads again. */
    this._manager = new TaskManager(
      (part) => part === "sets" ? this._renderBlock(".task-sets", () => renderSetsBlock(this._view())) : this._renderResults(),
      () => void this._load(true),
      (setId) => {
        if (this._hass) void this._exchange.exportTasks(this._hass, this._entryId(), "json", this._view().strings, setId);
      }
    );
    /** The rewards and exercises pages: a write reads again. */
    this._rewards = new RewardEditor(() => this._rerender(), () => void this._load(true));
    this._exercises = new ExerciseEditor(() => this._rerender(), () => void this._load(true));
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
      this._manager.prune(this._resolution);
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
      imageError: this._imageError,
      manage: this._manager.state,
      rewards: this._rewards.state,
      exercises: this._exercises.state
    };
  }
  /** What the task management needs for an action: the call and the shown tasks. */
  _manageContext() {
    return manageContext(this._view(), this._hass, this._entryId());
  }
  /** What the rewards page needs for an action. */
  _rewardContext() {
    return { hass: this._hass, entryId: this._entryId(), strings: this._view().strings, resolution: this._resolution };
  }
  /** Render the whole panel again, whatever the key says. */
  _rerender() {
    this._renderKey = "";
    this._render();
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
      const dryRun = element.dataset.dryRun !== "false";
      void this._exchange.importTasks(hass, this._entryId(), dryRun, strings, this._manager.target(this._resolution));
    }
  }
  _onClick(event) {
    var _a, _b;
    const target2 = event.target;
    if (!target2) return;
    const element = target2.closest("[data-action]");
    const action = element == null ? void 0 : element.dataset.action;
    if (action === "reload") void this._load(true);
    else if ((action === "export-tasks" || action === "import-tasks") && element) {
      this._onExchange(action, element);
    } else if (action === "gen-run" && this._hass) void this._generator.generate(this._hass, this._entryId());
    else if (action === "gen-accept" && this._hass) {
      const target3 = this._manager.target(this._resolution);
      void this._generator.accept(this._hass, this._entryId(), this._view().strings, target3);
    } else if (action === "gen-discard") this._generator.discard();
    else if ((action == null ? void 0 : action.startsWith("m-")) && element) this._manager.action(action, element, this._manageContext());
    else if ((action == null ? void 0 : action.startsWith("r-")) && element) this._rewards.action(action, element, this._rewardContext());
    else if ((action == null ? void 0 : action.startsWith("x-")) && element) this._exercises.action(action, element, this._rewardContext());
    else if (action === "filter-child") {
      this._taskQuery = __spreadProps(__spreadValues({}, this._taskQuery), { child: (_a = element == null ? void 0 : element.dataset.child) != null ? _a : "", page: 1 });
      this._renderKey = "";
      this._render();
    } else if (action === "image-remove") void this._setImage((_b = element == null ? void 0 : element.dataset.task) != null ? _b : "", null);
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
    var _a, _b, _c, _d, _e, _f, _g, _h;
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
    const manage = (_c = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _c.manage;
    if (target2 && manage) {
      this._manager.input(manage, target2, this._manageContext(), event.type);
      return;
    }
    const { reward, exercise } = (_d = target2 == null ? void 0 : target2.dataset) != null ? _d : {};
    if (target2 && (reward || exercise)) {
      const typing = target2.tagName === "INPUT" && target2.type === "text";
      if (event.type !== (typing ? "input" : "change")) return;
      if (exercise) this._exercises.input(exercise, target2, typing);
      else if (reward) this._rewards.input(reward, target2, this._rewardContext());
      return;
    }
    const image = (_e = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _e.image;
    if (target2 && image) {
      const file = (_f = target2.files) == null ? void 0 : _f[0];
      if (event.type === "change" && file) void this._setImage(image, file);
      return;
    }
    const filter = (_g = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _g.filter;
    if (!target2 || !filter) return;
    const value = String((_h = target2.value) != null ? _h : "");
    const query = __spreadProps(__spreadValues({}, this._taskQuery), { page: 1 });
    if (filter === "search") {
      if (event.type !== "input" || value === query.search) return;
      this._taskQuery = __spreadProps(__spreadValues({}, query), { search: value });
      this._renderResults();
      return;
    }
    if (filter === "group") query.group = value;
    else if (filter === "pageSize") query.pageSize = Number(value) || query.pageSize;
    else if (["subject", "grade", "kind", "topic", "lang", "set", "child"].includes(filter)) {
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
      if (file) void file.text().then((text4) => this._exchange.setText(text4, true));
    }
  }
};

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

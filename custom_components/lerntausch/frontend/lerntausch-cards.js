/*! LernTausch dashboard module -- built from frontend/src by tsup.
 * Version 1.4.0: the integration registers it as
 * /lerntausch/frontend/lerntausch-cards.js?v=1.4.0, and that query is the
 * cache handle, since the file is served with long-lived cache headers. */
var __defProp = Object.defineProperty;
var __defProps = Object.defineProperties;
var __getOwnPropDescs = Object.getOwnPropertyDescriptors;
var __getOwnPropSymbols = Object.getOwnPropertySymbols;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __propIsEnum = Object.prototype.propertyIsEnumerable;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __spreadValues = (a3, b3) => {
  for (var prop in b3 || (b3 = {}))
    if (__hasOwnProp.call(b3, prop))
      __defNormalProp(a3, prop, b3[prop]);
  if (__getOwnPropSymbols)
    for (var prop of __getOwnPropSymbols(b3)) {
      if (__propIsEnum.call(b3, prop))
        __defNormalProp(a3, prop, b3[prop]);
    }
  return a3;
};
var __spreadProps = (a3, b3) => __defProps(a3, __getOwnPropDescs(b3));

// src/card-model.ts
var CARD_TYPE = "lerntausch-cards";
var DOMAIN = "lerntausch";
var MODULE_VERSION = "1.4.0";
function escapeHtml(value) {
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function errorMessage(error) {
  if (error instanceof Error) return error.message;
  if (error && typeof error === "object") {
    const record = error;
    if (typeof record.message === "string" && record.message !== "") return record.message;
    if (typeof record.code === "string" && record.code !== "") return record.code;
  }
  return String(error);
}
function formatTime(value, language2) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  try {
    return date.toLocaleString(language2, {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit"
    });
  } catch (e6) {
    return date.toLocaleString();
  }
}

// src/ui/i18n.ts
var CARD_CATEGORY = "selector";
var CARD_DOMAIN = "lerntausch";
var CARD_BLOCK = "card";
var DE = {
  level: "Level",
  points: "Punkte",
  streak: "Serie",
  streakDays: "Tage in Folge",
  class: "Klasse",
  schoolType: "Schulart",
  noChallenge: "Keine offene Aufgabe.",
  manageExercises: "\xDCbungen verwalten",
  answer: "Deine Antwort",
  submit: "Antwort senden",
  correct: "Richtig!",
  wrong: "Leider falsch.",
  tryAgain: "Nochmal versuchen",
  giveTip: "Gib mir einen Tipp",
  attempts: "Versuch",
  due: "F\xE4llig",
  remaining: "Noch",
  locked: "Gesperrt bis",
  expired: "Die Aufgabe ist abgelaufen.",
  expiredHint: "Frag deine Eltern nach einer neuen Aufgabe.",
  awaitingApproval: "Deine Antwort wartet auf die Freigabe.",
  awaitingApprovalHint: "Mama oder Papa entscheidet \u2013 du bekommst gleich Bescheid.",
  denied: "Die Antwort wurde abgelehnt.",
  deniedHint: "Frag deine Eltern, was daran nicht passt.",
  unlocked: "Freigeschaltet!",
  allDone: "Alles erledigt \u2013 stark!",
  today: "Heute",
  goal: "Tagesziel",
  badges: "Abzeichen",
  noBadges: "Noch keine Abzeichen \u2013 die erste Aufgabe bringt eins.",
  exercise: "\xDCbung",
  exerciseProgress: "geschafft",
  reward: "Belohnung",
  grades: "Noten",
  noGrades: "Noch keine abgeschlossene \xDCbung: es gibt noch keine Note.",
  grade: "Note",
  gradeImproved: "Besser geworden!",
  approvals: "Offene Freigaben",
  noApprovals: "Alles freigegeben \u2013 nichts wartet auf dich.",
  approve: "Freigeben",
  deny: "Ablehnen",
  approved: "Antwort freigegeben.",
  denied_answer: "Antwort abgelehnt.",
  approveAll: "Alle freigeben",
  approveAllConfirm: "Alle %count% offenen Antworten freigeben?",
  cancel: "Abbrechen",
  parentOnly: "Diese Karte ist f\xFCr Elternkonten.",
  chooseChild: "Welches Kind soll diese Karte zeigen? Bearbeite die Karte und w\xE4hle das Kind aus der Liste.",
  unknownChild: "Diese Entit\xE4t gibt es nicht. Bearbeite die Karte und w\xE4hle das Kind aus der Liste.",
  noChildren: "Noch kein Kind angelegt: Einstellungen \u2192 Ger\xE4te & Dienste \u2192 LernTausch \u2192 Kind hinzuf\xFCgen.",
  children: "Deine Kinder",
  week: "Diese Woche",
  openTasks: "Offen",
  unlockReward: "L\xF6st aus",
  pin: "PIN (nur Anzeigeschutz)",
  unlock: "Entsperren",
  wrongPin: "Falsche PIN.",
  error: "Fehler",
  loading: "Lade \u2026"
};
var EN = {
  level: "Level",
  points: "Points",
  streak: "Streak",
  streakDays: "days in a row",
  class: "Class",
  schoolType: "School type",
  noChallenge: "No open challenge.",
  manageExercises: "Manage exercises",
  answer: "Your answer",
  submit: "Send answer",
  correct: "Correct!",
  wrong: "Not quite.",
  tryAgain: "Try again",
  giveTip: "Give me a tip",
  attempts: "Attempt",
  due: "Due",
  remaining: "Left",
  locked: "Locked until",
  expired: "The challenge expired.",
  expiredHint: "Ask your parents for a new task.",
  awaitingApproval: "Your answer waits for the approval.",
  awaitingApprovalHint: "Mum or dad decides \u2013 you will hear soon.",
  denied: "The answer was denied.",
  deniedHint: "Ask your parents what was not right.",
  unlocked: "Unlocked!",
  allDone: "All done \u2013 well done!",
  today: "Today",
  goal: "Daily goal",
  badges: "Badges",
  noBadges: "No badge yet \u2013 the first task brings one.",
  exercise: "Exercise",
  exerciseProgress: "done",
  reward: "Reward",
  grades: "Grades",
  noGrades: "No finished exercise yet: there is no grade.",
  grade: "Grade",
  gradeImproved: "You got better!",
  approvals: "Open approvals",
  noApprovals: "Everything approved \u2013 nothing waits for you.",
  approve: "Approve",
  deny: "Deny",
  approved: "Answer approved.",
  denied_answer: "Answer denied.",
  approveAll: "Approve all",
  approveAllConfirm: "Approve all %count% waiting answers?",
  cancel: "Cancel",
  parentOnly: "This card is for parent accounts.",
  chooseChild: "Which child should this card show? Edit the card and pick the child from the list.",
  unknownChild: "This entity does not exist. Edit the card and pick the child from the list.",
  noChildren: "No child yet: Settings \u2192 Devices & services \u2192 LernTausch \u2192 add a child.",
  children: "Your children",
  week: "This week",
  openTasks: "Open",
  unlockReward: "Unlocks",
  pin: "PIN (display guard only)",
  unlock: "Unlock",
  wrongPin: "Wrong PIN.",
  error: "Error",
  loading: "Loading \u2026"
};
var DE_PHASES = {
  idle: "Bereit",
  offered: "Aufgabe offen",
  answered: "Antwort abgegeben",
  unlocked: "Freigeschaltet",
  graded: "Bewertet",
  locked_out: "Gesperrt",
  expired: "Aufgabe abgelaufen",
  awaiting_approval: "Wartet auf Freigabe",
  denied: "Abgelehnt"
};
var EN_PHASES = {
  idle: "Ready",
  offered: "Challenge open",
  answered: "Answer sent",
  unlocked: "Unlocked",
  graded: "Graded",
  locked_out: "Locked",
  expired: "Challenge expired",
  awaiting_approval: "Waiting for approval",
  denied: "Denied"
};
function cardKey(name) {
  return `component.${CARD_DOMAIN}.${CARD_CATEGORY}.${CARD_BLOCK}.options.${name}`;
}
var STRING_NAMES = {
  level: "level",
  points: "points",
  streak: "streak",
  streakDays: "streak_days",
  class: "class",
  schoolType: "school_type",
  noChallenge: "no_challenge",
  manageExercises: "manage_exercises",
  answer: "answer",
  submit: "submit",
  correct: "correct",
  wrong: "wrong",
  tryAgain: "try_again",
  giveTip: "give_tip",
  attempts: "attempts",
  due: "due",
  remaining: "remaining",
  locked: "locked",
  expired: "expired",
  expiredHint: "expired_hint",
  awaitingApproval: "awaiting_approval",
  awaitingApprovalHint: "awaiting_approval_hint",
  denied: "denied",
  deniedHint: "denied_hint",
  unlocked: "unlocked",
  allDone: "all_done",
  today: "today",
  goal: "goal",
  badges: "badges",
  noBadges: "no_badges",
  exercise: "exercise",
  exerciseProgress: "exercise_progress",
  reward: "reward",
  grades: "grades",
  noGrades: "no_grades",
  grade: "grade",
  gradeImproved: "grade_improved",
  approvals: "approvals",
  noApprovals: "no_approvals",
  approve: "approve",
  deny: "deny",
  approved: "approved",
  denied_answer: "denied_answer",
  approveAll: "approve_all",
  approveAllConfirm: "approve_all_confirm",
  cancel: "cancel",
  parentOnly: "parent_only",
  chooseChild: "choose_child",
  unknownChild: "unknown_child",
  noChildren: "no_children",
  children: "children",
  week: "week",
  openTasks: "open_tasks",
  unlockReward: "unlock_reward",
  pin: "pin",
  unlock: "unlock",
  wrongPin: "wrong_pin",
  error: "error",
  loading: "loading"
};
var PHASE_NAMES = {
  idle: "phases_idle",
  offered: "phases_offered",
  answered: "phases_answered",
  unlocked: "phases_unlocked",
  graded: "phases_graded",
  locked_out: "phases_locked_out",
  expired: "phases_expired",
  awaiting_approval: "phases_awaiting_approval",
  denied: "phases_denied"
};
function textFor(language2, overrides) {
  var _a6, _b2;
  const german = (language2 || "en").toLowerCase().startsWith("de");
  const strings = __spreadValues({}, german ? DE : EN);
  const phases = __spreadValues({}, german ? DE_PHASES : EN_PHASES);
  for (const [field, value] of Object.entries((_a6 = overrides == null ? void 0 : overrides.strings) != null ? _a6 : {})) {
    if (typeof value === "string" && value) {
      strings[field] = value;
    }
  }
  for (const [phase, value] of Object.entries((_b2 = overrides == null ? void 0 : overrides.phases) != null ? _b2 : {})) {
    if (typeof value === "string" && value) {
      phases[phase] = value;
    }
  }
  return { strings, phases };
}
async function loadDashboardText(hass) {
  const overrides = { strings: {}, phases: {} };
  const load = hass.loadBackendTranslation;
  if (!load) return overrides;
  let localize;
  try {
    localize = await load(CARD_CATEGORY, CARD_DOMAIN);
  } catch (e6) {
    return overrides;
  }
  for (const [field, name] of Object.entries(STRING_NAMES)) {
    const value = localize(cardKey(name));
    if (value && overrides.strings) {
      overrides.strings[field] = value;
    }
  }
  for (const [phase, name] of Object.entries(PHASE_NAMES)) {
    const value = localize(cardKey(name));
    if (value && overrides.phases) {
      overrides.phases[phase] = value;
    }
  }
  return overrides;
}
var TextController = class {
  constructor(host) {
    this._host = host;
    this.host = host;
    host.addController(this);
  }
  /** The texts of the current language. */
  get text() {
    return textFor(this._language, this._overrides);
  }
  /** Load the texts of a language; the host renders again when they arrive. */
  async load(hass, language2) {
    if (this._language === language2) return;
    this._language = language2;
    const overrides = await loadDashboardText(hass);
    if (this._language !== language2) return;
    this._overrides = overrides;
    this._host.requestUpdate();
  }
};

// src/card-feature.ts
var FEATURE_TYPE = "lerntausch-progress";
function isProgressEntity(state) {
  var _a6;
  return typeof ((_a6 = state == null ? void 0 : state.attributes) == null ? void 0 : _a6.phase) === "string";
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
function progressKey(facts, language2) {
  var _a6, _b2, _c;
  if (!facts) return "";
  return [
    facts.phase,
    (_a6 = facts.attempts) != null ? _a6 : "",
    (_b2 = facts.maxAttempts) != null ? _b2 : "",
    (_c = facts.dueAt) != null ? _c : "",
    language2 != null ? language2 : ""
  ].join("|");
}
function renderProgress(facts, strings, phases, language2) {
  const phase = phases[facts.phase] || facts.phase;
  const parts = [`<span class="phase">${escapeHtml(phase)}</span>`];
  if (typeof facts.attempts === "number" && typeof facts.maxAttempts === "number") {
    parts.push(
      `<span>${escapeHtml(strings.attempts)} ${facts.attempts + 1}/${facts.maxAttempts}</span>`
    );
  }
  if (facts.dueAt) {
    parts.push(
      `<span>${escapeHtml(strings.due)} ${escapeHtml(formatTime(facts.dueAt, language2))}</span>`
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
    var _a6;
    const browser = typeof navigator === "undefined" ? void 0 : navigator.language;
    return ((_a6 = this._hass) == null ? void 0 : _a6.language) || browser || "en";
  }
  async _loadStrings() {
    const hass = this._hass;
    if (!hass) return;
    this._overrides = await loadDashboardText(hass);
    this._renderKey = "";
    this._render();
  }
  _render() {
    var _a6;
    const root = this.shadowRoot;
    if (!root) return;
    const entityId = (_a6 = this._context) == null ? void 0 : _a6.entity_id;
    const state = entityId && this._hass ? this._hass.states[entityId] : void 0;
    const facts = progressFacts(state);
    const key = progressKey(facts, this._language());
    if (key === this._renderKey) return;
    this._renderKey = key;
    if (!this._config || !facts) {
      root.innerHTML = "";
      return;
    }
    const text6 = textFor(this._language(), this._overrides);
    root.innerHTML = renderProgress(facts, text6.strings, text6.phases, this._language());
  }
};

// src/card-child.ts
var STATUS_KEY = "status";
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

// src/dashboard/dashboard-config.ts
function childChoices(hass) {
  return statusEntities(hass).map((entity) => {
    var _a6, _b2, _c;
    const deviceId = (_b2 = (_a6 = hass == null ? void 0 : hass.entities) == null ? void 0 : _a6[entity]) == null ? void 0 : _b2.device_id;
    const device = deviceId ? (_c = hass == null ? void 0 : hass.devices) == null ? void 0 : _c[deviceId] : void 0;
    return { entity, name: (device == null ? void 0 : device.name_by_user) || (device == null ? void 0 : device.name) || entity };
  }).sort((one, other) => one.name.localeCompare(other.name));
}
var FORM_LABELS = {
  child_entity: { de: "Kind", en: "Child" },
  automatic: {
    de: "Automatisch (das angemeldete Kind)",
    en: "Automatic (the child that is logged in)"
  },
  child_help: {
    de: "Meldet sich ein Kind mit seinem eigenen Konto an, sieht es immer seine eigene Karte. Die Auswahl gilt, wenn ein Elternkonto die Karte zeigt.",
    en: "A child that logs in with its own account always sees its own card. The choice counts when a parent account shows the card."
  },
  no_children: {
    de: "Noch kein Kind angelegt: Einstellungen \u2192 Ger\xE4te & Dienste \u2192 LernTausch \u2192 Kind hinzuf\xFCgen.",
    en: "No child yet: Settings \u2192 Devices & services \u2192 LernTausch \u2192 add a child."
  },
  unknown_entity: {
    de: "Diese Entit\xE4t gibt es nicht (mehr). Bitte das Kind neu w\xE4hlen.",
    en: "This entity does not exist (any more). Please choose the child again."
  },
  pin: { de: "PIN (optional)", en: "PIN (optional)" },
  pin_help: {
    de: "Nur ein Anzeigeschutz f\xFCr ein gemeinsames Tablet, kein Ersatz f\xFCr eigene Konten.",
    en: "Only a display guard for a shared tablet, no replacement for own accounts."
  },
  title: { de: "Titel (optional)", en: "Title (optional)" }
};
function configLabel(name, german) {
  const label = FORM_LABELS[name];
  return label ? german ? label.de : label.en : name;
}
function germanBrowser() {
  return (navigator.language || "en").toLowerCase().startsWith("de");
}
function parentCardForm() {
  const german = germanBrowser();
  return {
    schema: [{ name: "title", selector: { text: {} } }],
    computeLabel: (schema) => configLabel(schema.name, german)
  };
}
function pickerDescription(language2) {
  return (language2 || "en").toLowerCase().startsWith("de") ? "Level, Punkte, Serie und die offene Aufgabe eines LernTausch-Kindes" : "Level, points, streak and the open challenge of one LernTausch child";
}
function stubConfig(hass) {
  const entities = statusEntities(hass);
  return entities.length === 1 ? { child_entity: entities[0] } : {};
}
function isGerman(language2) {
  return (language2 || "en").toLowerCase().startsWith("de");
}

// src/dashboard/entity-suggestions.ts
function isOurs(hass, entityId) {
  var _a6, _b2;
  return ((_b2 = (_a6 = hass == null ? void 0 : hass.entities) == null ? void 0 : _a6[entityId]) == null ? void 0 : _b2.platform) === DOMAIN;
}
function statusEntityOf(hass, entityId) {
  var _a6, _b2;
  if (!isOurs(hass, entityId)) return void 0;
  const status5 = statusEntities(hass);
  if (status5.includes(entityId)) return entityId;
  const deviceId = (_b2 = (_a6 = hass == null ? void 0 : hass.entities) == null ? void 0 : _a6[entityId]) == null ? void 0 : _b2.device_id;
  if (!deviceId) return void 0;
  return status5.find((candidate) => {
    var _a7, _b3;
    return ((_b3 = (_a7 = hass == null ? void 0 : hass.entities) == null ? void 0 : _a7[candidate]) == null ? void 0 : _b3.device_id) === deviceId;
  });
}
function childCardSuggestion(hass, entityId, cardType) {
  var _a6, _b2, _c;
  const status5 = statusEntityOf(hass, entityId);
  if (!status5) return null;
  const deviceId = (_b2 = (_a6 = hass == null ? void 0 : hass.entities) == null ? void 0 : _a6[status5]) == null ? void 0 : _b2.device_id;
  const device = deviceId ? (_c = hass == null ? void 0 : hass.devices) == null ? void 0 : _c[deviceId] : void 0;
  const name = (device == null ? void 0 : device.name_by_user) || (device == null ? void 0 : device.name) || void 0;
  const label = name || void 0;
  const config = { type: `custom:${cardType}`, child_entity: status5 };
  return [label ? { label, config } : { config }];
}
function parentCardSuggestion(hass, entityId, cardType) {
  if (!isOurs(hass, entityId)) return null;
  return [{ config: { type: `custom:${cardType}` } }];
}

// node_modules/@lit/reactive-element/css-tag.js
var t = globalThis;
var e = t.ShadowRoot && (void 0 === t.ShadyCSS || t.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype;
var s = /* @__PURE__ */ Symbol();
var o = /* @__PURE__ */ new WeakMap();
var n = class {
  constructor(t4, e6, o6) {
    if (this._$cssResult$ = true, o6 !== s) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = t4, this.t = e6;
  }
  get styleSheet() {
    let t4 = this.o;
    const s4 = this.t;
    if (e && void 0 === t4) {
      const e6 = void 0 !== s4 && 1 === s4.length;
      e6 && (t4 = o.get(s4)), void 0 === t4 && ((this.o = t4 = new CSSStyleSheet()).replaceSync(this.cssText), e6 && o.set(s4, t4));
    }
    return t4;
  }
  toString() {
    return this.cssText;
  }
};
var r = (t4) => new n("string" == typeof t4 ? t4 : t4 + "", void 0, s);
var i = (t4, ...e6) => {
  const o6 = 1 === t4.length ? t4[0] : e6.reduce((e7, s4, o7) => e7 + ((t5) => {
    if (true === t5._$cssResult$) return t5.cssText;
    if ("number" == typeof t5) return t5;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + t5 + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s4) + t4[o7 + 1], t4[0]);
  return new n(o6, t4, s);
};
var S = (s4, o6) => {
  if (e) s4.adoptedStyleSheets = o6.map((t4) => t4 instanceof CSSStyleSheet ? t4 : t4.styleSheet);
  else for (const e6 of o6) {
    const o7 = document.createElement("style"), n4 = t.litNonce;
    void 0 !== n4 && o7.setAttribute("nonce", n4), o7.textContent = e6.cssText, s4.appendChild(o7);
  }
};
var c = e ? (t4) => t4 : (t4) => t4 instanceof CSSStyleSheet ? ((t5) => {
  let e6 = "";
  for (const s4 of t5.cssRules) e6 += s4.cssText;
  return r(e6);
})(t4) : t4;

// node_modules/@lit/reactive-element/reactive-element.js
var { is: i2, defineProperty: e2, getOwnPropertyDescriptor: h, getOwnPropertyNames: r2, getOwnPropertySymbols: o2, getPrototypeOf: n2 } = Object;
var a = globalThis;
var c2 = a.trustedTypes;
var l = c2 ? c2.emptyScript : "";
var p = a.reactiveElementPolyfillSupport;
var d = (t4, s4) => t4;
var u = { toAttribute(t4, s4) {
  switch (s4) {
    case Boolean:
      t4 = t4 ? l : null;
      break;
    case Object:
    case Array:
      t4 = null == t4 ? t4 : JSON.stringify(t4);
  }
  return t4;
}, fromAttribute(t4, s4) {
  let i6 = t4;
  switch (s4) {
    case Boolean:
      i6 = null !== t4;
      break;
    case Number:
      i6 = null === t4 ? null : Number(t4);
      break;
    case Object:
    case Array:
      try {
        i6 = JSON.parse(t4);
      } catch (t5) {
        i6 = null;
      }
  }
  return i6;
} };
var f = (t4, s4) => !i2(t4, s4);
var b = { attribute: true, type: String, converter: u, reflect: false, useDefault: false, hasChanged: f };
var _a, _b;
(_a = Symbol.metadata) != null ? _a : Symbol.metadata = /* @__PURE__ */ Symbol("metadata"), (_b = a.litPropertyMetadata) != null ? _b : a.litPropertyMetadata = /* @__PURE__ */ new WeakMap();
var y = class extends HTMLElement {
  static addInitializer(t4) {
    var _a6;
    this._$Ei(), ((_a6 = this.l) != null ? _a6 : this.l = []).push(t4);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(t4, s4 = b) {
    if (s4.state && (s4.attribute = false), this._$Ei(), this.prototype.hasOwnProperty(t4) && ((s4 = Object.create(s4)).wrapped = true), this.elementProperties.set(t4, s4), !s4.noAccessor) {
      const i6 = /* @__PURE__ */ Symbol(), h3 = this.getPropertyDescriptor(t4, i6, s4);
      void 0 !== h3 && e2(this.prototype, t4, h3);
    }
  }
  static getPropertyDescriptor(t4, s4, i6) {
    var _a6;
    const { get: e6, set: r4 } = (_a6 = h(this.prototype, t4)) != null ? _a6 : { get() {
      return this[s4];
    }, set(t5) {
      this[s4] = t5;
    } };
    return { get: e6, set(s5) {
      const h3 = e6 == null ? void 0 : e6.call(this);
      r4 == null ? void 0 : r4.call(this, s5), this.requestUpdate(t4, h3, i6);
    }, configurable: true, enumerable: true };
  }
  static getPropertyOptions(t4) {
    var _a6;
    return (_a6 = this.elementProperties.get(t4)) != null ? _a6 : b;
  }
  static _$Ei() {
    if (this.hasOwnProperty(d("elementProperties"))) return;
    const t4 = n2(this);
    t4.finalize(), void 0 !== t4.l && (this.l = [...t4.l]), this.elementProperties = new Map(t4.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(d("finalized"))) return;
    if (this.finalized = true, this._$Ei(), this.hasOwnProperty(d("properties"))) {
      const t5 = this.properties, s4 = [...r2(t5), ...o2(t5)];
      for (const i6 of s4) this.createProperty(i6, t5[i6]);
    }
    const t4 = this[Symbol.metadata];
    if (null !== t4) {
      const s4 = litPropertyMetadata.get(t4);
      if (void 0 !== s4) for (const [t5, i6] of s4) this.elementProperties.set(t5, i6);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (const [t5, s4] of this.elementProperties) {
      const i6 = this._$Eu(t5, s4);
      void 0 !== i6 && this._$Eh.set(i6, t5);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(s4) {
    const i6 = [];
    if (Array.isArray(s4)) {
      const e6 = new Set(s4.flat(1 / 0).reverse());
      for (const s5 of e6) i6.unshift(c(s5));
    } else void 0 !== s4 && i6.push(c(s4));
    return i6;
  }
  static _$Eu(t4, s4) {
    const i6 = s4.attribute;
    return false === i6 ? void 0 : "string" == typeof i6 ? i6 : "string" == typeof t4 ? t4.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = false, this.hasUpdated = false, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    var _a6;
    this._$ES = new Promise((t4) => this.enableUpdating = t4), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), (_a6 = this.constructor.l) == null ? void 0 : _a6.forEach((t4) => t4(this));
  }
  addController(t4) {
    var _a6, _b2;
    ((_a6 = this._$EO) != null ? _a6 : this._$EO = /* @__PURE__ */ new Set()).add(t4), void 0 !== this.renderRoot && this.isConnected && ((_b2 = t4.hostConnected) == null ? void 0 : _b2.call(t4));
  }
  removeController(t4) {
    var _a6;
    (_a6 = this._$EO) == null ? void 0 : _a6.delete(t4);
  }
  _$E_() {
    const t4 = /* @__PURE__ */ new Map(), s4 = this.constructor.elementProperties;
    for (const i6 of s4.keys()) this.hasOwnProperty(i6) && (t4.set(i6, this[i6]), delete this[i6]);
    t4.size > 0 && (this._$Ep = t4);
  }
  createRenderRoot() {
    var _a6;
    const t4 = (_a6 = this.shadowRoot) != null ? _a6 : this.attachShadow(this.constructor.shadowRootOptions);
    return S(t4, this.constructor.elementStyles), t4;
  }
  connectedCallback() {
    var _a6, _b2;
    (_a6 = this.renderRoot) != null ? _a6 : this.renderRoot = this.createRenderRoot(), this.enableUpdating(true), (_b2 = this._$EO) == null ? void 0 : _b2.forEach((t4) => {
      var _a7;
      return (_a7 = t4.hostConnected) == null ? void 0 : _a7.call(t4);
    });
  }
  enableUpdating(t4) {
  }
  disconnectedCallback() {
    var _a6;
    (_a6 = this._$EO) == null ? void 0 : _a6.forEach((t4) => {
      var _a7;
      return (_a7 = t4.hostDisconnected) == null ? void 0 : _a7.call(t4);
    });
  }
  attributeChangedCallback(t4, s4, i6) {
    this._$AK(t4, i6);
  }
  _$ET(t4, s4) {
    var _a6;
    const i6 = this.constructor.elementProperties.get(t4), e6 = this.constructor._$Eu(t4, i6);
    if (void 0 !== e6 && true === i6.reflect) {
      const h3 = (void 0 !== ((_a6 = i6.converter) == null ? void 0 : _a6.toAttribute) ? i6.converter : u).toAttribute(s4, i6.type);
      this._$Em = t4, null == h3 ? this.removeAttribute(e6) : this.setAttribute(e6, h3), this._$Em = null;
    }
  }
  _$AK(t4, s4) {
    var _a6, _b2, _c;
    const i6 = this.constructor, e6 = i6._$Eh.get(t4);
    if (void 0 !== e6 && this._$Em !== e6) {
      const t5 = i6.getPropertyOptions(e6), h3 = "function" == typeof t5.converter ? { fromAttribute: t5.converter } : void 0 !== ((_a6 = t5.converter) == null ? void 0 : _a6.fromAttribute) ? t5.converter : u;
      this._$Em = e6;
      const r4 = h3.fromAttribute(s4, t5.type);
      this[e6] = (_c = r4 != null ? r4 : (_b2 = this._$Ej) == null ? void 0 : _b2.get(e6)) != null ? _c : r4, this._$Em = null;
    }
  }
  requestUpdate(t4, s4, i6, e6 = false, h3) {
    var _a6, _b2;
    if (void 0 !== t4) {
      const r4 = this.constructor;
      if (false === e6 && (h3 = this[t4]), i6 != null ? i6 : i6 = r4.getPropertyOptions(t4), !(((_a6 = i6.hasChanged) != null ? _a6 : f)(h3, s4) || i6.useDefault && i6.reflect && h3 === ((_b2 = this._$Ej) == null ? void 0 : _b2.get(t4)) && !this.hasAttribute(r4._$Eu(t4, i6)))) return;
      this.C(t4, s4, i6);
    }
    false === this.isUpdatePending && (this._$ES = this._$EP());
  }
  C(t4, s4, { useDefault: i6, reflect: e6, wrapped: h3 }, r4) {
    var _a6, _b2, _c;
    i6 && !((_a6 = this._$Ej) != null ? _a6 : this._$Ej = /* @__PURE__ */ new Map()).has(t4) && (this._$Ej.set(t4, (_b2 = r4 != null ? r4 : s4) != null ? _b2 : this[t4]), true !== h3 || void 0 !== r4) || (this._$AL.has(t4) || (this.hasUpdated || i6 || (s4 = void 0), this._$AL.set(t4, s4)), true === e6 && this._$Em !== t4 && ((_c = this._$Eq) != null ? _c : this._$Eq = /* @__PURE__ */ new Set()).add(t4));
  }
  async _$EP() {
    this.isUpdatePending = true;
    try {
      await this._$ES;
    } catch (t5) {
      Promise.reject(t5);
    }
    const t4 = this.scheduleUpdate();
    return null != t4 && await t4, !this.isUpdatePending;
  }
  scheduleUpdate() {
    return this.performUpdate();
  }
  performUpdate() {
    var _a6, _b2;
    if (!this.isUpdatePending) return;
    if (!this.hasUpdated) {
      if ((_a6 = this.renderRoot) != null ? _a6 : this.renderRoot = this.createRenderRoot(), this._$Ep) {
        for (const [t6, s5] of this._$Ep) this[t6] = s5;
        this._$Ep = void 0;
      }
      const t5 = this.constructor.elementProperties;
      if (t5.size > 0) for (const [s5, i6] of t5) {
        const { wrapped: t6 } = i6, e6 = this[s5];
        true !== t6 || this._$AL.has(s5) || void 0 === e6 || this.C(s5, void 0, i6, e6);
      }
    }
    let t4 = false;
    const s4 = this._$AL;
    try {
      t4 = this.shouldUpdate(s4), t4 ? (this.willUpdate(s4), (_b2 = this._$EO) == null ? void 0 : _b2.forEach((t5) => {
        var _a7;
        return (_a7 = t5.hostUpdate) == null ? void 0 : _a7.call(t5);
      }), this.update(s4)) : this._$EM();
    } catch (s5) {
      throw t4 = false, this._$EM(), s5;
    }
    t4 && this._$AE(s4);
  }
  willUpdate(t4) {
  }
  _$AE(t4) {
    var _a6;
    (_a6 = this._$EO) == null ? void 0 : _a6.forEach((t5) => {
      var _a7;
      return (_a7 = t5.hostUpdated) == null ? void 0 : _a7.call(t5);
    }), this.hasUpdated || (this.hasUpdated = true, this.firstUpdated(t4)), this.updated(t4);
  }
  _$EM() {
    this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = false;
  }
  get updateComplete() {
    return this.getUpdateComplete();
  }
  getUpdateComplete() {
    return this._$ES;
  }
  shouldUpdate(t4) {
    return true;
  }
  update(t4) {
    this._$Eq && (this._$Eq = this._$Eq.forEach((t5) => this._$ET(t5, this[t5]))), this._$EM();
  }
  updated(t4) {
  }
  firstUpdated(t4) {
  }
};
var _a2;
y.elementStyles = [], y.shadowRootOptions = { mode: "open" }, y[d("elementProperties")] = /* @__PURE__ */ new Map(), y[d("finalized")] = /* @__PURE__ */ new Map(), p == null ? void 0 : p({ ReactiveElement: y }), ((_a2 = a.reactiveElementVersions) != null ? _a2 : a.reactiveElementVersions = []).push("2.1.2");

// node_modules/lit-html/lit-html.js
var t2 = globalThis;
var i3 = (t4) => t4;
var s2 = t2.trustedTypes;
var e3 = s2 ? s2.createPolicy("lit-html", { createHTML: (t4) => t4 }) : void 0;
var h2 = "$lit$";
var o3 = `lit$${Math.random().toFixed(9).slice(2)}$`;
var n3 = "?" + o3;
var r3 = `<${n3}>`;
var l2 = document;
var c3 = () => l2.createComment("");
var a2 = (t4) => null === t4 || "object" != typeof t4 && "function" != typeof t4;
var u2 = Array.isArray;
var d2 = (t4) => u2(t4) || "function" == typeof (t4 == null ? void 0 : t4[Symbol.iterator]);
var f2 = "[ 	\n\f\r]";
var v = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g;
var _ = /-->/g;
var m = />/g;
var p2 = RegExp(`>|${f2}(?:([^\\s"'>=/]+)(${f2}*=${f2}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g");
var g = /'/g;
var $ = /"/g;
var y2 = /^(?:script|style|textarea|title)$/i;
var x = (t4) => (i6, ...s4) => ({ _$litType$: t4, strings: i6, values: s4 });
var b2 = x(1);
var E = /* @__PURE__ */ Symbol.for("lit-noChange");
var A = /* @__PURE__ */ Symbol.for("lit-nothing");
var C = /* @__PURE__ */ new WeakMap();
var P = l2.createTreeWalker(l2, 129);
function V(t4, i6) {
  if (!u2(t4) || !t4.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return void 0 !== e3 ? e3.createHTML(i6) : i6;
}
var N = (t4, i6) => {
  const s4 = t4.length - 1, e6 = [];
  let n4, l3 = 2 === i6 ? "<svg>" : 3 === i6 ? "<math>" : "", c4 = v;
  for (let i7 = 0; i7 < s4; i7++) {
    const s5 = t4[i7];
    let a3, u3, d3 = -1, f3 = 0;
    for (; f3 < s5.length && (c4.lastIndex = f3, u3 = c4.exec(s5), null !== u3); ) f3 = c4.lastIndex, c4 === v ? "!--" === u3[1] ? c4 = _ : void 0 !== u3[1] ? c4 = m : void 0 !== u3[2] ? (y2.test(u3[2]) && (n4 = RegExp("</" + u3[2], "g")), c4 = p2) : void 0 !== u3[3] && (c4 = p2) : c4 === p2 ? ">" === u3[0] ? (c4 = n4 != null ? n4 : v, d3 = -1) : void 0 === u3[1] ? d3 = -2 : (d3 = c4.lastIndex - u3[2].length, a3 = u3[1], c4 = void 0 === u3[3] ? p2 : '"' === u3[3] ? $ : g) : c4 === $ || c4 === g ? c4 = p2 : c4 === _ || c4 === m ? c4 = v : (c4 = p2, n4 = void 0);
    const x2 = c4 === p2 && t4[i7 + 1].startsWith("/>") ? " " : "";
    l3 += c4 === v ? s5 + r3 : d3 >= 0 ? (e6.push(a3), s5.slice(0, d3) + h2 + s5.slice(d3) + o3 + x2) : s5 + o3 + (-2 === d3 ? i7 : x2);
  }
  return [V(t4, l3 + (t4[s4] || "<?>") + (2 === i6 ? "</svg>" : 3 === i6 ? "</math>" : "")), e6];
};
var S2 = class _S {
  constructor({ strings: t4, _$litType$: i6 }, e6) {
    let r4;
    this.parts = [];
    let l3 = 0, a3 = 0;
    const u3 = t4.length - 1, d3 = this.parts, [f3, v2] = N(t4, i6);
    if (this.el = _S.createElement(f3, e6), P.currentNode = this.el.content, 2 === i6 || 3 === i6) {
      const t5 = this.el.content.firstChild;
      t5.replaceWith(...t5.childNodes);
    }
    for (; null !== (r4 = P.nextNode()) && d3.length < u3; ) {
      if (1 === r4.nodeType) {
        if (r4.hasAttributes()) for (const t5 of r4.getAttributeNames()) if (t5.endsWith(h2)) {
          const i7 = v2[a3++], s4 = r4.getAttribute(t5).split(o3), e7 = /([.?@])?(.*)/.exec(i7);
          d3.push({ type: 1, index: l3, name: e7[2], strings: s4, ctor: "." === e7[1] ? I : "?" === e7[1] ? L : "@" === e7[1] ? z : H }), r4.removeAttribute(t5);
        } else t5.startsWith(o3) && (d3.push({ type: 6, index: l3 }), r4.removeAttribute(t5));
        if (y2.test(r4.tagName)) {
          const t5 = r4.textContent.split(o3), i7 = t5.length - 1;
          if (i7 > 0) {
            r4.textContent = s2 ? s2.emptyScript : "";
            for (let s4 = 0; s4 < i7; s4++) r4.append(t5[s4], c3()), P.nextNode(), d3.push({ type: 2, index: ++l3 });
            r4.append(t5[i7], c3());
          }
        }
      } else if (8 === r4.nodeType) if (r4.data === n3) d3.push({ type: 2, index: l3 });
      else {
        let t5 = -1;
        for (; -1 !== (t5 = r4.data.indexOf(o3, t5 + 1)); ) d3.push({ type: 7, index: l3 }), t5 += o3.length - 1;
      }
      l3++;
    }
  }
  static createElement(t4, i6) {
    const s4 = l2.createElement("template");
    return s4.innerHTML = t4, s4;
  }
};
function M(t4, i6, s4 = t4, e6) {
  var _a6, _b2, _c;
  if (i6 === E) return i6;
  let h3 = void 0 !== e6 ? (_a6 = s4._$Co) == null ? void 0 : _a6[e6] : s4._$Cl;
  const o6 = a2(i6) ? void 0 : i6._$litDirective$;
  return (h3 == null ? void 0 : h3.constructor) !== o6 && ((_b2 = h3 == null ? void 0 : h3._$AO) == null ? void 0 : _b2.call(h3, false), void 0 === o6 ? h3 = void 0 : (h3 = new o6(t4), h3._$AT(t4, s4, e6)), void 0 !== e6 ? ((_c = s4._$Co) != null ? _c : s4._$Co = [])[e6] = h3 : s4._$Cl = h3), void 0 !== h3 && (i6 = M(t4, h3._$AS(t4, i6.values), h3, e6)), i6;
}
var R = class {
  constructor(t4, i6) {
    this._$AV = [], this._$AN = void 0, this._$AD = t4, this._$AM = i6;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(t4) {
    var _a6;
    const { el: { content: i6 }, parts: s4 } = this._$AD, e6 = ((_a6 = t4 == null ? void 0 : t4.creationScope) != null ? _a6 : l2).importNode(i6, true);
    P.currentNode = e6;
    let h3 = P.nextNode(), o6 = 0, n4 = 0, r4 = s4[0];
    for (; void 0 !== r4; ) {
      if (o6 === r4.index) {
        let i7;
        2 === r4.type ? i7 = new k(h3, h3.nextSibling, this, t4) : 1 === r4.type ? i7 = new r4.ctor(h3, r4.name, r4.strings, this, t4) : 6 === r4.type && (i7 = new Z(h3, this, t4)), this._$AV.push(i7), r4 = s4[++n4];
      }
      o6 !== (r4 == null ? void 0 : r4.index) && (h3 = P.nextNode(), o6++);
    }
    return P.currentNode = l2, e6;
  }
  p(t4) {
    let i6 = 0;
    for (const s4 of this._$AV) void 0 !== s4 && (void 0 !== s4.strings ? (s4._$AI(t4, s4, i6), i6 += s4.strings.length - 2) : s4._$AI(t4[i6])), i6++;
  }
};
var k = class _k {
  get _$AU() {
    var _a6, _b2;
    return (_b2 = (_a6 = this._$AM) == null ? void 0 : _a6._$AU) != null ? _b2 : this._$Cv;
  }
  constructor(t4, i6, s4, e6) {
    var _a6;
    this.type = 2, this._$AH = A, this._$AN = void 0, this._$AA = t4, this._$AB = i6, this._$AM = s4, this.options = e6, this._$Cv = (_a6 = e6 == null ? void 0 : e6.isConnected) != null ? _a6 : true;
  }
  get parentNode() {
    let t4 = this._$AA.parentNode;
    const i6 = this._$AM;
    return void 0 !== i6 && 11 === (t4 == null ? void 0 : t4.nodeType) && (t4 = i6.parentNode), t4;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(t4, i6 = this) {
    t4 = M(this, t4, i6), a2(t4) ? t4 === A || null == t4 || "" === t4 ? (this._$AH !== A && this._$AR(), this._$AH = A) : t4 !== this._$AH && t4 !== E && this._(t4) : void 0 !== t4._$litType$ ? this.$(t4) : void 0 !== t4.nodeType ? this.T(t4) : d2(t4) ? this.k(t4) : this._(t4);
  }
  O(t4) {
    return this._$AA.parentNode.insertBefore(t4, this._$AB);
  }
  T(t4) {
    this._$AH !== t4 && (this._$AR(), this._$AH = this.O(t4));
  }
  _(t4) {
    this._$AH !== A && a2(this._$AH) ? this._$AA.nextSibling.data = t4 : this.T(l2.createTextNode(t4)), this._$AH = t4;
  }
  $(t4) {
    var _a6;
    const { values: i6, _$litType$: s4 } = t4, e6 = "number" == typeof s4 ? this._$AC(t4) : (void 0 === s4.el && (s4.el = S2.createElement(V(s4.h, s4.h[0]), this.options)), s4);
    if (((_a6 = this._$AH) == null ? void 0 : _a6._$AD) === e6) this._$AH.p(i6);
    else {
      const t5 = new R(e6, this), s5 = t5.u(this.options);
      t5.p(i6), this.T(s5), this._$AH = t5;
    }
  }
  _$AC(t4) {
    let i6 = C.get(t4.strings);
    return void 0 === i6 && C.set(t4.strings, i6 = new S2(t4)), i6;
  }
  k(t4) {
    u2(this._$AH) || (this._$AH = [], this._$AR());
    const i6 = this._$AH;
    let s4, e6 = 0;
    for (const h3 of t4) e6 === i6.length ? i6.push(s4 = new _k(this.O(c3()), this.O(c3()), this, this.options)) : s4 = i6[e6], s4._$AI(h3), e6++;
    e6 < i6.length && (this._$AR(s4 && s4._$AB.nextSibling, e6), i6.length = e6);
  }
  _$AR(t4 = this._$AA.nextSibling, s4) {
    var _a6;
    for ((_a6 = this._$AP) == null ? void 0 : _a6.call(this, false, true, s4); t4 !== this._$AB; ) {
      const s5 = i3(t4).nextSibling;
      i3(t4).remove(), t4 = s5;
    }
  }
  setConnected(t4) {
    var _a6;
    void 0 === this._$AM && (this._$Cv = t4, (_a6 = this._$AP) == null ? void 0 : _a6.call(this, t4));
  }
};
var H = class {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(t4, i6, s4, e6, h3) {
    this.type = 1, this._$AH = A, this._$AN = void 0, this.element = t4, this.name = i6, this._$AM = e6, this.options = h3, s4.length > 2 || "" !== s4[0] || "" !== s4[1] ? (this._$AH = Array(s4.length - 1).fill(new String()), this.strings = s4) : this._$AH = A;
  }
  _$AI(t4, i6 = this, s4, e6) {
    const h3 = this.strings;
    let o6 = false;
    if (void 0 === h3) t4 = M(this, t4, i6, 0), o6 = !a2(t4) || t4 !== this._$AH && t4 !== E, o6 && (this._$AH = t4);
    else {
      const e7 = t4;
      let n4, r4;
      for (t4 = h3[0], n4 = 0; n4 < h3.length - 1; n4++) r4 = M(this, e7[s4 + n4], i6, n4), r4 === E && (r4 = this._$AH[n4]), o6 || (o6 = !a2(r4) || r4 !== this._$AH[n4]), r4 === A ? t4 = A : t4 !== A && (t4 += (r4 != null ? r4 : "") + h3[n4 + 1]), this._$AH[n4] = r4;
    }
    o6 && !e6 && this.j(t4);
  }
  j(t4) {
    t4 === A ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t4 != null ? t4 : "");
  }
};
var I = class extends H {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(t4) {
    this.element[this.name] = t4 === A ? void 0 : t4;
  }
};
var L = class extends H {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(t4) {
    this.element.toggleAttribute(this.name, !!t4 && t4 !== A);
  }
};
var z = class extends H {
  constructor(t4, i6, s4, e6, h3) {
    super(t4, i6, s4, e6, h3), this.type = 5;
  }
  _$AI(t4, i6 = this) {
    var _a6;
    if ((t4 = (_a6 = M(this, t4, i6, 0)) != null ? _a6 : A) === E) return;
    const s4 = this._$AH, e6 = t4 === A && s4 !== A || t4.capture !== s4.capture || t4.once !== s4.once || t4.passive !== s4.passive, h3 = t4 !== A && (s4 === A || e6);
    e6 && this.element.removeEventListener(this.name, this, s4), h3 && this.element.addEventListener(this.name, this, t4), this._$AH = t4;
  }
  handleEvent(t4) {
    var _a6, _b2;
    "function" == typeof this._$AH ? this._$AH.call((_b2 = (_a6 = this.options) == null ? void 0 : _a6.host) != null ? _b2 : this.element, t4) : this._$AH.handleEvent(t4);
  }
};
var Z = class {
  constructor(t4, i6, s4) {
    this.element = t4, this.type = 6, this._$AN = void 0, this._$AM = i6, this.options = s4;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(t4) {
    M(this, t4);
  }
};
var B = t2.litHtmlPolyfillSupport;
var _a3;
B == null ? void 0 : B(S2, k), ((_a3 = t2.litHtmlVersions) != null ? _a3 : t2.litHtmlVersions = []).push("3.3.3");
var D = (t4, i6, s4) => {
  var _a6, _b2;
  const e6 = (_a6 = s4 == null ? void 0 : s4.renderBefore) != null ? _a6 : i6;
  let h3 = e6._$litPart$;
  if (void 0 === h3) {
    const t5 = (_b2 = s4 == null ? void 0 : s4.renderBefore) != null ? _b2 : null;
    e6._$litPart$ = h3 = new k(i6.insertBefore(c3(), t5), t5, void 0, s4 != null ? s4 : {});
  }
  return h3._$AI(t4), h3;
};

// node_modules/lit-element/lit-element.js
var s3 = globalThis;
var i4 = class extends y {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    var _a6, _b2;
    const t4 = super.createRenderRoot();
    return (_b2 = (_a6 = this.renderOptions).renderBefore) != null ? _b2 : _a6.renderBefore = t4.firstChild, t4;
  }
  update(t4) {
    const r4 = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t4), this._$Do = D(r4, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    var _a6;
    super.connectedCallback(), (_a6 = this._$Do) == null ? void 0 : _a6.setConnected(true);
  }
  disconnectedCallback() {
    var _a6;
    super.disconnectedCallback(), (_a6 = this._$Do) == null ? void 0 : _a6.setConnected(false);
  }
  render() {
    return E;
  }
};
var _a4;
i4._$litElement$ = true, i4["finalized"] = true, (_a4 = s3.litElementHydrateSupport) == null ? void 0 : _a4.call(s3, { LitElement: i4 });
var o4 = s3.litElementPolyfillSupport;
o4 == null ? void 0 : o4({ LitElement: i4 });
var _a5;
((_a5 = s3.litElementVersions) != null ? _a5 : s3.litElementVersions = []).push("4.2.2");

// src/card-subject.ts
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
function subjectLabel(key, language2) {
  var _a6;
  const german = (language2 || "en").toLowerCase().startsWith("de");
  return (_a6 = SUBJECTS[german ? "de" : "en"][key]) != null ? _a6 : key;
}

// src/ui/theme.ts
var tokens = i`
  :host {
    /* The colours of the Home Assistant theme. */
    --lt-primary: var(--primary-color, #03a9f4);
    --lt-on-primary: var(--text-primary-color, #ffffff);
    --lt-text: var(--primary-text-color, #212121);
    --lt-text-muted: var(--secondary-text-color, #727272);
    --lt-surface: var(--card-background-color, #ffffff);
    --lt-surface-alt: var(--secondary-background-color, #f1f1f1);
    --lt-border: var(--divider-color, #e0e0e0);
    --lt-error: var(--error-color, #db4437);
    --lt-success: var(--success-color, #43a047);
    --lt-warning: var(--warning-color, #ffa726);
    --lt-accent: var(--accent-color, var(--lt-primary));

    /* The shape of the cards. */
    --lt-radius: 18px;
    --lt-radius-small: 12px;
    --lt-gap: 12px;
    --lt-gap-small: 8px;
    --lt-touch: 48px;
    --lt-shadow: 0 1px 2px rgba(0, 0, 0, 0.08), 0 4px 16px rgba(0, 0, 0, 0.06);
  }
`;
var base = i`
  * {
    box-sizing: border-box;
  }

  ha-card {
    overflow: hidden;
    border-radius: var(--lt-radius);
    box-shadow: var(--lt-shadow);
  }

  .lt {
    display: flex;
    flex-direction: column;
    gap: var(--lt-gap);
    padding: 16px;
  }

  /* The buttons: a touch target of 48px (WCAG 2.5.8 asks for 44px). */
  button {
    min-height: var(--lt-touch);
    min-width: var(--lt-touch);
    padding: 12px 18px;
    border: 1px solid var(--lt-primary);
    border-radius: var(--lt-radius-small);
    background: var(--lt-primary);
    color: var(--lt-on-primary);
    font: inherit;
    font-weight: 600;
    cursor: pointer;
    transition:
      transform 120ms ease,
      box-shadow 120ms ease,
      opacity 120ms ease;
  }

  button:hover:not(:disabled) {
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18);
  }

  button:active:not(:disabled) {
    transform: scale(0.97);
  }

  button:focus-visible {
    outline: 2px solid var(--lt-accent);
    outline-offset: 2px;
  }

  button:disabled {
    opacity: 0.55;
    cursor: default;
  }

  button.secondary {
    background: transparent;
    color: var(--lt-primary);
  }

  button.danger {
    border-color: var(--lt-error);
    background: transparent;
    color: var(--lt-error);
  }

  button.ghost {
    border-color: transparent;
    background: transparent;
    color: var(--lt-text-muted);
  }

  input {
    flex: 1;
    min-width: 0;
    min-height: var(--lt-touch);
    padding: 12px 14px;
    border: 1px solid var(--lt-border);
    border-radius: var(--lt-radius-small);
    background: var(--lt-surface);
    color: var(--lt-text);
    font: inherit;
    font-size: 1.1rem;
  }

  input:focus-visible {
    outline: 2px solid var(--lt-accent);
    outline-offset: 1px;
  }

  .muted {
    color: var(--lt-text-muted);
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--lt-gap-small);
  }

  .wrap {
    display: flex;
    flex-wrap: wrap;
    gap: var(--lt-gap-small);
  }

  .grow {
    flex: 1;
  }

  .error {
    color: var(--lt-error);
    font-weight: 600;
  }

  @media (prefers-reduced-motion: reduce) {
    * {
      animation-duration: 0.001ms !important;
      transition-duration: 0.001ms !important;
    }
  }
`;

// src/dashboard/child-card-editor.ts
var CHILD_CARD_EDITOR = "lerntausch-child-card-editor";
var LernTauschChildCardEditor = class extends i4 {
  constructor() {
    super(...arguments);
    /** The configuration being edited. */
    this._config = {};
  }
  /** Called by the card editor with the configuration of the card. */
  setConfig(config) {
    this._config = __spreadValues({}, config || {});
  }
  _german() {
    var _a6;
    return isGerman(((_a6 = this.hass) == null ? void 0 : _a6.language) || navigator.language);
  }
  /** Write one field and tell the card editor. */
  _set(name, value) {
    const next = __spreadValues({}, this._config);
    if (value) next[name] = value;
    else delete next[name];
    this._config = next;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: next },
        bubbles: true,
        composed: true
      })
    );
  }
  render() {
    const german = this._german();
    const label = (name) => configLabel(name, german);
    const choices2 = childChoices(this.hass);
    const current = typeof this._config.child_entity === "string" ? this._config.child_entity : "";
    const unknown = current && !choices2.some((one) => one.entity === current);
    const value = (name) => typeof this._config[name] === "string" ? this._config[name] : "";
    return b2`
      <div class="field">
        <label for="child">${label("child_entity")}</label>
        <select
          id="child"
          data-field="child_entity"
          @change=${(event) => this._set("child_entity", event.target.value)}
        >
          <option value="" ?selected=${!current}>${label("automatic")}</option>
          ${choices2.map(
      (one) => b2`<option value=${one.entity} ?selected=${one.entity === current}>
                ${one.name}
              </option>`
    )}
          ${unknown ? b2`<option value=${current} selected>${current} ⚠</option>` : A}
        </select>
        ${choices2.length ? b2`<div class="help">${label("child_help")}</div>` : b2`<div class="warning">${label("no_children")}</div>`}
        ${unknown ? b2`<div class="warning">${label("unknown_entity")}</div>` : A}
      </div>
      <div class="field">
        <label for="pin">${label("pin")}</label>
        <input
          id="pin"
          data-field="pin"
          type="password"
          inputmode="numeric"
          autocomplete="off"
          .value=${value("pin")}
          @change=${(event) => this._set("pin", event.target.value)}
        />
        <div class="help">${label("pin_help")}</div>
      </div>
      <div class="field">
        <label for="title">${label("title")}</label>
        <input
          id="title"
          data-field="title"
          .value=${value("title")}
          @change=${(event) => this._set("title", event.target.value)}
        />
      </div>
    `;
  }
};
LernTauschChildCardEditor.properties = {
  hass: { attribute: false },
  _config: { state: true }
};
LernTauschChildCardEditor.styles = [
  tokens,
  i`
      :host {
        display: block;
      }
      .field {
        display: flex;
        flex-direction: column;
        gap: 4px;
        margin-bottom: 16px;
      }
      label {
        font-weight: 500;
        color: var(--lt-text);
      }
      select,
      input {
        min-height: 48px;
        padding: 0 12px;
        border: 1px solid var(--lt-border);
        border-radius: 8px;
        background: var(--lt-surface);
        color: var(--lt-text);
        font: inherit;
      }
      .help {
        color: var(--lt-text-muted);
        font-size: 0.85rem;
      }
      .warning {
        color: var(--lt-error);
        font-size: 0.85rem;
      }
    `
];

// src/card-pin.ts
function pinKey(config) {
  const scope = (config == null ? void 0 : config.child_entity) || (config == null ? void 0 : config.child_id) || "unknown";
  return `lerntausch-pin-${scope}`;
}
function pinUnlocked(config) {
  if (!(config == null ? void 0 : config.pin)) return true;
  try {
    return window.sessionStorage.getItem(pinKey(config)) === "1";
  } catch (e6) {
    return false;
  }
}
function rememberUnlock(config) {
  try {
    window.sessionStorage.setItem(pinKey(config), "1");
  } catch (e6) {
  }
}

// src/ui/base-element.ts
var LernTauschElement = class extends i4 {
  constructor() {
    super(...arguments);
    /** Whether an action is running (the buttons are disabled meanwhile). */
    this._busy = false;
    /** The texts of the card. */
    this._text = new TextController(this);
    /** Whether the subscription is being opened (it is async). */
    this._subscribing = false;
    /** Whether a read is running (two reads at once are one). */
    this._refreshing = false;
  }
  /** The texts of the card. */
  get text() {
    return this._text.text;
  }
  /** The language of the card: the one of Home Assistant, not the des Browsers. */
  language() {
    var _a6;
    return ((_a6 = this.hass) == null ? void 0 : _a6.language) || navigator.language || "en";
  }
  /** Set by Home Assistant when the card is created or edited. */
  setConfig(config) {
    this._onConfig(config);
  }
  /** The entry the card works on (the card may override it). */
  configEntryId() {
    return this._entryId;
  }
  /** The message the card sends to the backend. */
  message(message) {
    const entry = this.configEntryId();
    return entry ? __spreadProps(__spreadValues({}, message), { config_entry_id: entry }) : message;
  }
  /** Called when Home Assistant hands a new ``hass`` object to the card. */
  hassChanged() {
  }
  connectedCallback() {
    super.connectedCallback();
    void this._start();
  }
  disconnectedCallback() {
    var _a6;
    if (this._refreshTimer) {
      window.clearTimeout(this._refreshTimer);
      this._refreshTimer = void 0;
    }
    (_a6 = this._unsub) == null ? void 0 : _a6.call(this);
    this._unsub = void 0;
    super.disconnectedCallback();
  }
  /** A new ``hass`` object arrived: read the document again. */
  updated(changed) {
    super.updated(changed);
    if (changed.has("hass")) void this._start();
  }
  /** Open the subscription and read the document the first time. */
  async _start() {
    if (!this.hass) return;
    const language2 = this.language();
    if (language2 !== this._loadedLanguage) {
      this._loadedLanguage = language2;
      void this._text.load(this.hass, language2);
    }
    this.hassChanged();
    await this._subscribe();
    await this.refresh();
  }
  /** Open the one subscription to the lifecycle events. */
  async _subscribe() {
    const hass = this.hass;
    if (!(hass == null ? void 0 : hass.connection) || this._unsub || this._subscribing) return;
    this._subscribing = true;
    try {
      this._unsub = await hass.connection.subscribeMessage((message) => {
        this._onEvent(message);
      }, { type: "lerntausch/subscribe_state" });
    } catch (e6) {
    } finally {
      this._subscribing = false;
    }
  }
  /** A lifecycle event arrived: read the document again (bundled). */
  _onEvent(_message) {
    this._scheduleRefresh();
  }
  /** Bundle the refreshes: several events in a row cause one read. */
  _scheduleRefresh() {
    if (this._refreshTimer) return;
    this._refreshTimer = window.setTimeout(() => {
      this._refreshTimer = void 0;
      void this.refresh();
    }, 120);
  }
  /** Read the dashboard document. */
  async refresh() {
    const hass = this.hass;
    if (!hass || this._refreshing) return;
    this._refreshing = true;
    try {
      this._document = await hass.callWS(
        this.message({ type: "lerntausch/get_dashboard" })
      );
      this._error = void 0;
    } catch (error) {
      this._error = errorMessage(error);
    } finally {
      this._refreshing = false;
    }
  }
  /** Run an action of the card and report a failure in a sentence. */
  async run(action) {
    if (this._busy) return;
    this._busy = true;
    this._error = void 0;
    try {
      await action();
    } catch (error) {
      this._error = errorMessage(error);
    } finally {
      this._busy = false;
      this._scheduleRefresh();
    }
  }
  /** Call the backend and read the document again. */
  async call(message) {
    const hass = this.hass;
    if (!hass) return;
    await hass.callWS(this.message(message));
    await this.refresh();
  }
};
/** The reactive properties of every card (no decorators in this repository). */
LernTauschElement.properties = {
  hass: { attribute: false },
  _document: { state: true },
  _error: { state: true },
  _busy: { state: true },
  _note: { state: true }
};

// src/card-school.ts
var SCHOOL_TYPE_LABELS = {
  grundschule: { de: "Grundschule", en: "Primary school" },
  mittelschule: { de: "Mittelschule", en: "Secondary school" },
  realschule: { de: "Realschule", en: "Realschule" },
  gymnasium: { de: "Gymnasium", en: "Gymnasium" }
};
function schoolTypeLabel(key, language2) {
  const label = SCHOOL_TYPE_LABELS[key];
  if (label === void 0) return key;
  return (language2 || "en").toLowerCase().startsWith("de") ? label.de : label.en;
}
var SCHOOL_TYPE_KEYS = Object.keys(SCHOOL_TYPE_LABELS);

// src/child-card/child-view.ts
function buildChildView(document2, phases, language2, now = /* @__PURE__ */ new Date()) {
  var _a6, _b2, _c, _d, _e, _f, _g, _h, _i, _j, _k;
  const phase = phaseOf(document2);
  const exercise = document2 == null ? void 0 : document2.exercise;
  return {
    name: (document2 == null ? void 0 : document2.name) || "",
    grade: document2 == null ? void 0 : document2.grade,
    schoolType: (document2 == null ? void 0 : document2.school_type) ? schoolTypeLabel(document2.school_type, language2) : void 0,
    phase,
    phaseLabel: phases[phase] || phase,
    level: (_a6 = document2 == null ? void 0 : document2.level) != null ? _a6 : 1,
    points: (_b2 = document2 == null ? void 0 : document2.points) != null ? _b2 : 0,
    levelInto: (_c = document2 == null ? void 0 : document2.level_into) != null ? _c : 0,
    levelNeeded: (_d = document2 == null ? void 0 : document2.level_needed) != null ? _d : 0,
    levelProgress: clamp01((_e = document2 == null ? void 0 : document2.level_progress) != null ? _e : 0),
    streak: (_f = document2 == null ? void 0 : document2.day_streak) != null ? _f : 0,
    badges: (document2 == null ? void 0 : document2.badges) || [],
    today: (_g = document2 == null ? void 0 : document2.today) != null ? _g : 0,
    goal: (_h = document2 == null ? void 0 : document2.goal) != null ? _h : 0,
    exercise,
    subjects: subjectGrades(document2 == null ? void 0 : document2.subjects),
    reward: (exercise == null ? void 0 : exercise.reward) || "",
    awaitingApproval: phase === "awaiting_approval",
    denied: phase === "denied",
    locked: phase === "locked_out" || Boolean(document2 == null ? void 0 : document2.locked),
    lockedUntil: document2 == null ? void 0 : document2.locked_until,
    challenge: document2 == null ? void 0 : document2.challenge,
    attemptsUsed: (_i = document2 == null ? void 0 : document2.attempts_used) != null ? _i : void 0,
    maxAttempts: (_j = document2 == null ? void 0 : document2.max_attempts) != null ? _j : void 0,
    dueAt: (_k = document2 == null ? void 0 : document2.due_at) != null ? _k : void 0,
    remainingMinutes: minutesLeft(document2 == null ? void 0 : document2.due_at, now),
    expired: Boolean(document2 == null ? void 0 : document2.expired) || phase === "expired",
    idle: phase === "idle"
  };
}
function subjectGrades(subjects) {
  return Object.entries(subjects != null ? subjects : {}).map(([subject, one]) => ({
    subject,
    grade: one.grade,
    lastGrade: typeof one.last_grade === "number" ? one.last_grade : void 0,
    improved: one.improved === true
  })).sort((a3, b3) => a3.subject.localeCompare(b3.subject));
}
function phaseOf(document2) {
  const phase = document2 == null ? void 0 : document2.phase;
  if (phase === "idle" || phase === "offered" || phase === "answered") return phase;
  if (phase === "unlocked" || phase === "graded") return phase;
  if (phase === "locked_out" || phase === "expired") return phase;
  if (phase === "awaiting_approval" || phase === "denied") return phase;
  return "idle";
}
function minutesLeft(dueAt, now) {
  if (!dueAt) return void 0;
  const due = new Date(dueAt).getTime();
  if (Number.isNaN(due)) return void 0;
  const minutes = Math.ceil((due - now.getTime()) / 6e4);
  return minutes > 0 ? minutes : 0;
}
function answerText(given, options3) {
  if (typeof given === "number") {
    const option4 = options3 == null ? void 0 : options3[given];
    return option4 != null ? option4 : String(given);
  }
  if (Array.isArray(given)) {
    return given.map((one) => {
      var _a6;
      return typeof one === "number" ? (_a6 = options3 == null ? void 0 : options3[one]) != null ? _a6 : String(one) : String(one);
    }).join(", ");
  }
  if (given === null || given === void 0) return "";
  return String(given);
}
function taskImage(value) {
  if (typeof value !== "string") return void 0;
  const text6 = value.trim();
  return /^(\/(?!\/)|https:\/\/)/.test(text6) ? text6 : void 0;
}
function clamp01(value) {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(1, value));
}

// src/child-card/child-card.ts
var CHILD_CARD_TYPE = "lerntausch-child-card";
var cardStyles = i`
    :host {
      display: block;
    }

    .note {
      padding: 10px 14px;
      border-radius: var(--lt-radius-small);
      background: color-mix(in srgb, var(--lt-warning) 16%, var(--lt-surface));
      color: var(--lt-text);
      font-size: 0.9rem;
    }

    .head {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .avatar {
      display: grid;
      place-items: center;
      width: 48px;
      height: 48px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--lt-primary), var(--lt-accent));
      color: var(--lt-on-primary);
      font-weight: 700;
      font-size: 1.05rem;
      letter-spacing: 0.02em;
    }

    .who {
      flex: 1;
      min-width: 0;
    }

    .name {
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--lt-text);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .sub {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
    }

    .score {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 2px;
    }

    .level {
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--lt-primary);
      color: var(--lt-on-primary);
      font-size: 0.85rem;
      font-weight: 700;
    }

    .points {
      color: var(--lt-text-muted);
      font-size: 0.85rem;
      font-variant-numeric: tabular-nums;
    }

    .streak {
      align-self: flex-start;
      padding: 4px 12px;
      border-radius: 999px;
      background: var(--lt-surface-alt);
      color: var(--lt-text);
      font-size: 0.9rem;
      font-weight: 600;
    }

    .progress {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .bar {
      height: 10px;
      border-radius: 999px;
      background: var(--lt-surface-alt);
      overflow: hidden;
    }

    .bar.small {
      height: 6px;
    }

    .fill {
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, var(--lt-primary), var(--lt-accent));
      transition: width 400ms ease;
    }

    .progress-note {
      display: flex;
      color: var(--lt-text-muted);
      font-size: 0.85rem;
      font-variant-numeric: tabular-nums;
    }

    .spacer {
      flex: 1;
    }

    .task {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding: 16px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface-alt);
    }

    .task-image {
      width: 100%;
      max-height: 240px;
      object-fit: contain;
      border-radius: var(--lt-radius-small);
    }

    .solution-hint {
      font-size: 0.95rem;
      color: var(--lt-text-muted);
    }

    .tip {
      padding: 10px 12px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface);
      color: var(--lt-text);
    }

    .tip-button {
      align-self: flex-start;
    }

    .question {
      font-size: 1.45rem;
      font-weight: 600;
      line-height: 1.35;
      color: var(--lt-text);
    }

    .options {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .option {
      display: flex;
      align-items: center;
      gap: 12px;
      width: 100%;
      text-align: left;
      overflow-wrap: anywhere;
      background: var(--lt-surface);
      color: var(--lt-text);
      border: 1px solid var(--lt-border);
    }

    .option .key {
      display: grid;
      place-items: center;
      width: 32px;
      height: 32px;
      flex: none;
      border-radius: 50%;
      background: var(--lt-primary);
      color: var(--lt-on-primary);
      font-size: 0.9rem;
      font-weight: 700;
    }

    .answer {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }

    /* On a very narrow card the button goes below the field instead of squeezing it. */
    .answer input {
      flex: 1 1 140px;
    }

    .answer button {
      flex: 0 1 auto;
    }

    .task-meta {
      display: flex;
      gap: 16px;
      color: var(--lt-text-muted);
      font-size: 0.85rem;
    }

    .state {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 14px 16px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface-alt);
    }

    .state .icon {
      font-size: 1.6rem;
      line-height: 1;
    }

    .state-title {
      font-weight: 600;
      color: var(--lt-text);
    }

    .state-hint {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
    }

    .state.waiting {
      background: color-mix(in srgb, var(--lt-warning) 16%, var(--lt-surface));
    }

    .state.refused {
      background: color-mix(in srgb, var(--lt-error) 14%, var(--lt-surface));
    }

    .state.locked {
      background: color-mix(in srgb, var(--lt-text-muted) 16%, var(--lt-surface));
    }

    .exercise {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 14px 16px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface-alt);
    }

    .tag {
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--lt-surface);
      color: var(--lt-text-muted);
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .exercise-name {
      font-weight: 600;
      color: var(--lt-text);
    }

    .exercise-count {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
      font-variant-numeric: tabular-nums;
    }

    .reward {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
    }

    .grades {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .grade {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      background: var(--lt-surface-alt);
      color: var(--lt-text);
      font-size: 0.9rem;
      font-weight: 600;
    }

    .grade.improved {
      background: color-mix(in srgb, var(--lt-success) 22%, var(--lt-surface));
      color: var(--lt-success);
      animation: lt-grade-glow 1.6s ease-in-out infinite alternate;
    }

    .grades-empty {
      font-size: 0.9rem;
    }

    @keyframes lt-grade-glow {
      from {
        box-shadow: 0 0 0 0 color-mix(in srgb, var(--lt-success) 45%, transparent);
      }
      to {
        box-shadow: 0 0 12px 3px color-mix(in srgb, var(--lt-success) 45%, transparent);
      }
    }

    .badges {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .badge {
      display: grid;
      place-items: center;
      width: 40px;
      height: 40px;
      border-radius: 50%;
      background: var(--lt-surface-alt);
      color: var(--lt-warning);
    }

    .badges-empty {
      font-size: 0.9rem;
    }

    .verdict {
      padding: 12px 16px;
      border-radius: var(--lt-radius-small);
      font-weight: 700;
      text-align: center;
    }

    .verdict.correct {
      background: color-mix(in srgb, var(--lt-success) 18%, var(--lt-surface));
      color: var(--lt-success);
    }

    .verdict.wrong {
      background: color-mix(in srgb, var(--lt-error) 16%, var(--lt-surface));
      color: var(--lt-error);
    }

    .celebrate {
      position: fixed;
      inset: 0;
      pointer-events: none;
      background: radial-gradient(
        circle at 50% 40%,
        color-mix(in srgb, var(--lt-success) 35%, transparent),
        transparent 60%
      );
      animation: lt-fade 1.4s ease forwards;
    }

    @keyframes lt-fade {
      from {
        opacity: 1;
      }
      to {
        opacity: 0;
      }
    }
`;
var LernTauschChildCard = class extends LernTauschElement {
  constructor() {
    super(...arguments);
    /** The configuration of the card. */
    this._config = {};
    /** What the child has typed so far. */
    this._draft = "";
    /** Whether the PIN gate is open. */
    this._unlocked = true;
    /** Whether the success animation runs. */
    this._celebrate = false;
  }
  /** The configuration of the card, normalised. */
  get config() {
    return this._config;
  }
  /** The editor of the card: the children by name (``child-card-editor.ts``). */
  static getConfigElement() {
    return document.createElement(CHILD_CARD_EDITOR);
  }
  /** A new card: the only child, or "automatic" when there are several. */
  static getStubConfig(hass) {
    return __spreadValues({}, stubConfig(hass));
  }
  _onConfig(config) {
    const raw = config || {};
    this._config = {
      child_entity: text(raw.child_entity),
      child_id: text(raw.child_id),
      pin: text(raw.pin),
      title: text(raw.title)
    };
    this._unlocked = pinUnlocked(this._config);
  }
  hassChanged() {
    var _a6, _b2, _c;
    const entity = this._config.child_entity;
    const entry = entity ? (_c = (_b2 = (_a6 = this.hass) == null ? void 0 : _a6.entities) == null ? void 0 : _b2[entity]) == null ? void 0 : _c.config_entry_id : void 0;
    if (typeof entry === "string") this._entryId = entry;
  }
  /** The child the card shows: the one the document names, or the configured one. */
  _child() {
    const document2 = this._document;
    if (!document2) return void 0;
    if (document2.role === "child") return document2;
    const children = document2.children || [];
    const wanted = this._wantedChildId();
    if (wanted) return children.find((one) => one.child_id === wanted);
    if (!this._config.child_entity && children.length === 1) return children[0];
    return void 0;
  }
  /**
   * Why the card cannot show a child, or nothing when it can.
   *
   * Before, a card that named no child -- or a ``sensor.anna_status`` that
   * does not exist -- showed "no open task, all done!", which reads as if
   * everything worked.
   */
  _missingChild() {
    var _a6, _b2;
    const document2 = this._document;
    if (!document2 || document2.role === "child" || this._child()) return void 0;
    const { strings } = this.text;
    const entity = this._config.child_entity;
    if (entity && !((_b2 = (_a6 = this.hass) == null ? void 0 : _a6.entities) == null ? void 0 : _b2[entity])) {
      return `${entity}: ${strings.unknownChild}`;
    }
    return (document2.children || []).length ? strings.chooseChild : strings.noChildren;
  }
  /** The id of the child the configuration names. */
  _wantedChildId() {
    if (this._config.child_id) return this._config.child_id;
    const entity = this._config.child_entity;
    if (!entity) return void 0;
    return childIdOfEntity(this.hass, entity);
  }
  /** The view the card renders. */
  _view() {
    const { phases } = this.text;
    return buildChildView(this._child(), phases, this.language());
  }
  render() {
    if (!this._unlocked) return this._renderPin();
    const missing2 = this._missingChild();
    if (missing2) {
      return b2`<ha-card><div class="lt"><div class="note" role="status">${missing2}</div></div></ha-card>`;
    }
    const view = this._view();
    return b2`
      <ha-card>
        <div class="lt">
          ${this._note ? b2`<div class="note">${this._note}</div>` : A}
          ${this._renderHead(view)}
          ${this._renderProgress(view)}
          ${this._renderTask(view)}
          ${this._renderFeedback()}
          ${this._renderState(view)}
          ${this._renderExercise(view)}
          ${this._renderGrades(view)}
          ${this._renderBadges(view)}
        </div>
      </ha-card>
      ${this._celebrate ? b2`<div class="celebrate" aria-hidden="true"></div>` : A}
    `;
  }
  /** The head: the child, its level, its points and its streak. */
  _renderHead(view) {
    const { strings } = this.text;
    const name = view.name || this._config.title || "";
    return b2`
      <div class="head">
        <div class="avatar" aria-hidden="true">${initials(name)}</div>
        <div class="who">
          <div class="name">${name}</div>
          <div class="sub">
            ${view.grade !== void 0 ? `${strings.class} ${view.grade}` : ""}
            ${view.schoolType ? ` \xB7 ${view.schoolType}` : ""}
          </div>
        </div>
        <div class="score">
          <span class="level">${strings.level} ${view.level}</span>
          <span class="points">${view.points} ${strings.points}</span>
        </div>
      </div>
      ${view.streak > 0 ? b2`<div class="streak">🔥 ${view.streak} ${strings.streakDays}</div>` : A}
    `;
  }
  /** The bar towards the next level. */
  _renderProgress(view) {
    const { strings } = this.text;
    const percent = Math.round(view.levelProgress * 100);
    return b2`
      <div class="progress">
        <div
          class="bar"
          role="progressbar"
          aria-valuemin="0"
          aria-valuemax="100"
          aria-valuenow=${percent}
          aria-label=${strings.level}
        >
          <div class="fill" style="width: ${percent}%"></div>
        </div>
        <div class="progress-note">
          ${view.levelNeeded > 0 ? b2`${view.levelInto} / ${view.levelNeeded} ${strings.points}` : b2`${strings.level} ${view.level}`}
          <span class="spacer"></span>
          ${view.goal > 0 ? b2`${strings.today}: ${view.today} / ${view.goal}` : b2`${strings.today}: ${view.today}`}
        </div>
      </div>
    `;
  }
  /** The task: the picture, the question and the answer. */
  _renderTask(view) {
    var _a6;
    const { strings } = this.text;
    const challenge = view.challenge;
    if (!challenge) return b2``;
    const options3 = ((_a6 = challenge.options) == null ? void 0 : _a6.length) ? b2`
          <div class="options">
            ${challenge.options.map(
      (option4, index) => b2`
                <button
                  class="option"
                  data-answer=${option4}
                  ?disabled=${this._busy}
                  @click=${() => this._submit(option4)}
                >
                  <span class="key">${String.fromCharCode(65 + index)}</span>
                  <span>${option4}</span>
                </button>
              `
    )}
          </div>
        ` : b2`
          <form class="answer" @submit=${(event) => this._onSubmit(event)}>
            <input
              data-input="answer"
              inputmode=${challenge.kind === "math" ? "numeric" : "text"}
              enterkeyhint="send"
              autocomplete="off"
              autocapitalize="off"
              autocorrect="off"
              spellcheck="false"
              aria-label=${strings.answer}
              placeholder=${strings.answer}
              .value=${this._draft}
              ?disabled=${this._busy}
              @input=${(event) => this._draft = event.target.value}
            />
            <button type="submit" ?disabled=${this._busy}>${strings.submit}</button>
          </form>
        `;
    return b2`
      <div class="task">
        ${challenge.image ? b2`<img class="task-image" src=${challenge.image} alt="" />` : A}
        <div class="question">${challenge.question}</div>
        ${challenge.solution_hint ? b2`<div class="solution-hint">${challenge.solution_hint}</div>` : A}
        ${options3}
        ${this._renderTip(challenge)}
        <div class="task-meta">
          ${view.attemptsUsed !== void 0 && view.attemptsUsed !== null && view.maxAttempts !== void 0 && view.maxAttempts !== null ? b2`<span
                >${strings.attempts} ${view.attemptsUsed + 1}/${view.maxAttempts}</span
              >` : A}
          ${view.remainingMinutes !== void 0 ? b2`<span>${strings.remaining} ${view.remainingMinutes} min</span>` : A}
        </div>
      </div>
    `;
  }
  /** The "Give me a tip" button, or the tip once the child asked for it. */
  _renderTip(challenge) {
    var _a6;
    if (((_a6 = this._tip) == null ? void 0 : _a6.challenge) === challenge.id) {
      return b2`<div class="tip" role="note">💡 ${this._tip.text}</div>`;
    }
    if (!challenge.has_tip) return A;
    return b2`<button
      class="tip-button"
      data-action="tip"
      ?disabled=${this._busy}
      @click=${() => void this._askTip(challenge.id)}
    >
      💡 ${this.text.strings.giveTip}
    </button>`;
  }
  /** Fetch the tip of the open challenge; it stays visible until the challenge changes. */
  async _askTip(challengeId) {
    const hass = this.hass;
    if (!hass) return;
    await this.run(async () => {
      const result = await hass.callWS(
        this.message({ type: "lerntausch/get_tip", challenge_id: challengeId })
      );
      if (result == null ? void 0 : result.tip) this._tip = { challenge: challengeId, text: result.tip };
    });
  }
  /** The state of the rotation: what the child waits for. */
  _renderState(view) {
    const { strings } = this.text;
    if (view.awaitingApproval) {
      return b2`
        <div class="state waiting" role="status">
          <span class="icon">⏳</span>
          <div>
            <div class="state-title">${strings.awaitingApproval}</div>
            <div class="state-hint">${strings.awaitingApprovalHint}</div>
          </div>
        </div>
      `;
    }
    if (view.denied) {
      return b2`
        <div class="state refused" role="status">
          <span class="icon">✋</span>
          <div>
            <div class="state-title">${strings.denied}</div>
            <div class="state-hint">${strings.deniedHint}</div>
          </div>
        </div>
      `;
    }
    if (view.locked) {
      return b2`
        <div class="state locked" role="status">
          <span class="icon">⏳</span>
          <div>
            <div class="state-title">${strings.locked}</div>
            ${view.lockedUntil ? b2`<div class="state-hint">${formatTime2(view.lockedUntil)}</div>` : A}
          </div>
        </div>
      `;
    }
    if (view.expired) {
      return b2`
        <div class="state expired" role="status">
          <span class="icon">⌛</span>
          <div>
            <div class="state-title">${strings.expired}</div>
            <div class="state-hint">${strings.expiredHint}</div>
          </div>
        </div>
      `;
    }
    if (view.idle) {
      return b2`
        <div class="state done" role="status">
          <span class="icon">🎉</span>
          <div>
            <div class="state-title">${strings.allDone}</div>
          </div>
        </div>
      `;
    }
    return b2``;
  }
  /** The exercise the child is working on and what it brings. */
  _renderExercise(view) {
    const { strings } = this.text;
    const exercise = view.exercise;
    if (!exercise) return b2``;
    const percent = exercise.count ? Math.round(100 * exercise.right / exercise.count) : 0;
    return b2`
      <div class="exercise">
        <div class="row">
          <span class="tag">${strings.exercise}</span>
          <span class="exercise-name">${exercise.name}</span>
          <span class="spacer"></span>
          <span class="exercise-count"
            >${exercise.grade !== null && exercise.grade !== void 0 ? `${strings.grade} ${exercise.grade}` : `${exercise.right}/${exercise.count} ${strings.exerciseProgress}`}</span
          >
        </div>
        <div class="bar small">
          <div class="fill" style="width: ${percent}%"></div>
        </div>
        ${view.reward ? b2`<div class="reward">${strings.reward}: ${view.reward}</div>` : A}
      </div>
    `;
  }
  /**
   * The subject grades of the child (v0.20.0).
   *
   * Every subject the child has finished a run in gets its **average** grade;
   * a subject whose last run was better than the one before glows -- that is
   * the effect the parent asked for.
   */
  _renderGrades(view) {
    const { strings } = this.text;
    if (!view.subjects.length) {
      return b2`<div class="muted grades-empty">${strings.noGrades}</div>`;
    }
    return b2`
      <div class="grades" role="list" aria-label=${strings.grades}>
        ${view.subjects.map(
      (one) => b2`
            <span class="grade ${one.improved ? "improved" : ""}" role="listitem">
              <span>${subjectLabel(one.subject, this.language())}</span>
              <span>${strings.grade} ${one.grade.toFixed(2)}</span>
              ${one.improved ? b2`<span aria-label=${strings.gradeImproved}>✨</span>` : A}
            </span>
          `
    )}
      </div>
    `;
  }
  /** The badges the child has earned. */
  _renderBadges(view) {
    const { strings } = this.text;
    if (!view.badges.length) {
      return b2`<div class="muted badges-empty">${strings.noBadges}</div>`;
    }
    return b2`
      <div class="badges">
        ${view.badges.map(
      (badge) => b2`
            <span class="badge" title=${badge.id} role="img" aria-label=${badge.id}>
              <ha-icon icon=${badge.icon} aria-hidden="true"></ha-icon>
            </span>
          `
    )}
      </div>
    `;
  }
  /** The verdict of the last answer and the errors. */
  _renderFeedback() {
    const { strings } = this.text;
    return b2`
      ${this._verdict ? b2`<div
            class="verdict ${this._verdict}"
            role="status"
            aria-live="polite"
          >
            ${this._verdict === "correct" ? strings.correct : strings.wrong}
          </div>` : A}
      ${this._error ? b2`<div class="error" role="alert">${strings.error}: ${this._error}</div>` : A}
    `;
  }
  /** The PIN gate: the card shows nothing before it is opened. */
  _renderPin() {
    const { strings } = this.text;
    return b2`
      <ha-card>
        <div class="lt">
          <form class="answer" @submit=${(event) => this._onPin(event)}>
            <input
              data-input="pin"
              type="password"
              inputmode="numeric"
              autocomplete="off"
              aria-label=${strings.pin}
              placeholder=${strings.pin}
            />
            <button type="submit">${strings.unlock}</button>
          </form>
          ${this._error ? b2`<div class="error" role="alert">${this._error}</div>` : A}
        </div>
      </ha-card>
    `;
  }
  /** The form of the answer was submitted. */
  _onSubmit(event) {
    event.preventDefault();
    void this._submit(this._draft);
  }
  /** The PIN was typed. */
  _onPin(event) {
    event.preventDefault();
    const form = event.target;
    const input = form == null ? void 0 : form.querySelector('[data-input="pin"]');
    if (!input) return;
    if (!this._config.pin || input.value !== this._config.pin) {
      this._error = this.text.strings.wrongPin;
      return;
    }
    this._unlocked = true;
    this._error = void 0;
    rememberUnlock(this._config);
    void this._start();
  }
  /** Send the answer of the child. */
  async _submit(answer) {
    var _a6;
    const challenge = (_a6 = this._child()) == null ? void 0 : _a6.challenge;
    const trimmed = answer.trim();
    if (!challenge || !trimmed) return;
    this._answeredChallenge = challenge.id;
    this._verdict = void 0;
    await this.run(async () => {
      await this.call({
        type: "lerntausch/submit_answer",
        challenge_id: challenge.id,
        answer: trimmed
      });
      this._draft = "";
    });
  }
  /**
   * The lifecycle events tell the card whether the answer was right.
   *
   * The answer itself does not say: the backend answers with an
   * acknowledgement, and the **verdict** comes with the ``graded`` event of
   * the challenge the card has just answered for. A card that guessed would
   * tell a child "Richtig!" after a wrong answer -- so it waits for the event.
   */
  _onEvent(message) {
    const event = message;
    if ((event == null ? void 0 : event.event) === "graded" && event.challenge_id === this._answeredChallenge) {
      this._verdict = event.correct === true ? "correct" : "wrong";
      if (event.correct === true) this._celebrateNow();
    }
    super._onEvent(message);
  }
  /** Show the success animation for a moment. */
  _celebrateNow() {
    this._celebrate = true;
    if (this._celebrateTimer) window.clearTimeout(this._celebrateTimer);
    this._celebrateTimer = window.setTimeout(() => {
      this._celebrate = false;
      this._celebrateTimer = void 0;
    }, 1400);
  }
  disconnectedCallback() {
    if (this._celebrateTimer) {
      window.clearTimeout(this._celebrateTimer);
      this._celebrateTimer = void 0;
    }
    super.disconnectedCallback();
  }
};
/** The reactive properties of the card. */
LernTauschChildCard.properties = __spreadProps(__spreadValues({}, LernTauschElement.properties), {
  _config: { state: true },
  _verdict: { state: true },
  _draft: { state: true },
  _tip: { state: true },
  _unlocked: { state: true },
  _celebrate: { state: true }
});
LernTauschChildCard.styles = [tokens, base, cardStyles];
function initials(name) {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}
function formatTime2(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  try {
    return date.toLocaleString(void 0, {
      hour: "2-digit",
      minute: "2-digit",
      day: "2-digit",
      month: "2-digit"
    });
  } catch (e6) {
    return date.toLocaleString();
  }
}
function text(value) {
  if (typeof value !== "string") return void 0;
  const trimmed = value.trim();
  return trimmed || void 0;
}

// src/legacy-card.ts
var LernTauschLegacyCard = class extends LernTauschChildCard {
  _onConfig(config) {
    super._onConfig(config);
    const raw = config || {};
    const legacy = raw.show_approvals === true || raw.show_statistics === true;
    this._note = legacy ? "Diese Karte ist jetzt die Kinderkarte. F\xFCr die Freigaben bitte die Elternkarte (LernTausch \u2013 Eltern) benutzen." : void 0;
  }
};

// src/panel-bar.ts
var ICONS = {
  menu: "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z",
  back: "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z",
  home: "M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z",
  reload: "M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z"
};
function button(action, icon, label, disabled = false) {
  const text6 = escapeHtml(label);
  return `<button data-action="${action}" aria-label="${text6}" title="${text6}"${disabled ? " disabled" : ""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[icon]}"/></svg></button>`;
}
function renderBar(overview, title, view) {
  const { strings } = view;
  return `<header class="bar">
      ${button("menu", "menu", strings.navMenu)}
      ${overview ? button("back", "home", strings.navHome) : button("back", "back", strings.navBack)}
      <h1>${title}</h1>
      ${button("reload", "reload", strings.reload, view.refreshing)}
    </header>`;
}

// src/panel-labels.ts
function fill(template, values) {
  return template.replace(
    /%(\w+)%/g,
    (match, name) => name in values ? String(values[name]) : match
  );
}
function subjectLabel2(key, language2, labels) {
  return (labels == null ? void 0 : labels("catalog_subject", key)) || (labels == null ? void 0 : labels("task_subject", key)) || subjectLabel(key, language2);
}
function languageLabel(code, language2) {
  try {
    const DisplayNames = Intl.DisplayNames;
    const name = DisplayNames ? new DisplayNames([language2 || "en"], { type: "language" }).of(code) : void 0;
    return name ? name.charAt(0).toUpperCase() + name.slice(1) : code;
  } catch (e6) {
    return code;
  }
}
function topicLabel(key, labels) {
  return (labels == null ? void 0 : labels("catalog_topic", key)) || key;
}
function schoolTypeLabel2(key, labels) {
  return (labels == null ? void 0 : labels("catalog_school_type", key)) || key;
}
function kindLabel(kind, strings) {
  if (kind === "math") return strings.kindMath;
  if (kind === "mc") return strings.kindMc;
  if (kind === "vocab") return strings.kindVocab;
  return kind;
}

// src/panel-strings-notes.ts
var NOTES_DE = {
  noteRewardPrivilegeUnknown: "Die Ger\xE4te-Aktion \u201E%detail%\u201C geh\xF6rt zu keiner Belohnung. Lege unter \u201EBelohnungen\u201C eine Belohnung mit genau diesem Namen an oder l\xF6sche die Ger\xE4te-Aktion.",
  noteChoreopsRewardPrivilegeUnknown: "Die ChoreOps-Buchung \u201E%detail%\u201C geh\xF6rt zu keiner Belohnung mehr. Lege unter \u201EBelohnungen\u201C eine Belohnung mit diesem Namen an.",
  noteChoreopsPrivilegeUnknown: "Eine ChoreOps-Verbindung nennt die Belohnung \u201E%detail%\u201C, die es nicht mehr gibt. Sie wird ignoriert.",
  noteRewardSubentryUnreadable: "Gespeicherte Ger\xE4te-Aktionen sind besch\xE4digt und werden ignoriert (%detail%).",
  noteChoreopsRewardSubentryUnreadable: "Gespeicherte ChoreOps-Buchungen sind besch\xE4digt und werden ignoriert (%detail%).",
  noteChoreopsLinkUnreadable: "Gespeicherte ChoreOps-Verbindungen sind besch\xE4digt und werden ignoriert (%detail%). Verbinde die Kinder unter \u201EBelohnungen\u201C neu.",
  noteParentSubentryUnreadable: "Gespeicherte Elternkonten sind besch\xE4digt und werden ignoriert (%detail%).",
  noteRewardEntityMissing: "Eine Ger\xE4te-Aktion lief ins Leere: %detail% gibt es in Home Assistant nicht (mehr).",
  noteRewardActionFailed: "Eine Ger\xE4te-Aktion ist fehlgeschlagen: %detail%",
  noteKidschoresDetected: "Die alte Integration KidsChores ist noch eingerichtet. LernTausch arbeitet nur mit ChoreOps zusammen; ChoreOps \xFCbernimmt die Daten von KidsChores. Danach kannst du KidsChores entfernen.",
  noteChoreopsVersionUnsupported: "Die installierte ChoreOps-Version passt nicht (LernTausch braucht 1.6.0 oder neuer). Aktualisiere ChoreOps und lade LernTausch neu.",
  noteChoreopsLinkBroken: "In ChoreOps konnte nichts gebucht werden: %detail%. Pr\xFCfe unter \u201EBelohnungen\u201C das ChoreOps-Konto des Kindes.",
  noteChoreopsRequestRefused: "ChoreOps hat eine Anfrage abgelehnt: %detail%",
  noteChoreopsRewardNoLink: "F\xFCr %detail% wurde nichts in ChoreOps gebucht, weil das Kind noch nicht mit ChoreOps verbunden ist. Verbinde es unter \u201EBelohnungen\u201C.",
  noteChoreopsRewardEntryMismatch: "Belohnung und Kind geh\xF6ren zu verschiedenen ChoreOps-Instanzen: %detail%. W\xE4hle unter \u201EBelohnungen\u201C dieselbe Instanz.",
  noteChoreopsChildUnknown: "Eine ChoreOps-Verbindung geh\xF6rt zu einem Kind, das es nicht mehr gibt (%detail%).",
  noteStateTasksWithoutSubentry: "Aufgaben ohne Eintrag wurden aus dem Speicher entfernt: %detail%",
  noteStateRulesWithoutSubentry: "Regeln ohne Eintrag wurden aus dem Speicher entfernt: %detail%",
  noteStateChildrenWithoutSubentry: "Kinder ohne Eintrag wurden aus dem Speicher entfernt: %detail%",
  notePrunedRuntimeOfDroppedTasks: "Offene Aufgaben und Ergebnisse gel\xF6schter Aufgaben wurden aufger\xE4umt.",
  notePrunedRuntimeOfDroppedChildren: "Offene Aufgaben und Ergebnisse gel\xF6schter Kinder wurden aufger\xE4umt.",
  noteRuleTaskIdsWithoutTask: "Eine Regel nannte gel\xF6schte Aufgaben; sie wurden entfernt: %detail%",
  noteDroppedRuleWithoutKnownTasks: "Eine Regel ohne vorhandene Aufgaben wurde entfernt: %detail%",
  noteExerciseTaskIdsWithoutTask: "Eine \xDCbung nannte gel\xF6schte Aufgaben; sie wurden entfernt: %detail%",
  noteUnreadableTaskSets: "Die Aufgabens\xE4tze konnten nicht gelesen werden: %detail%",
  noteUnreadableExercises: "Die \xDCbungen konnten nicht gelesen werden: %detail%",
  noteParentAccountIsChild: "Ein Elternkonto ist zugleich als Kind eingetragen und z\xE4hlt nicht als Elternteil: %detail%",
  noteTechnical: "Technisch: %detail%"
};
var NOTES_EN = {
  noteRewardPrivilegeUnknown: "The device action \u201C%detail%\u201D belongs to no reward. Add a reward with exactly this name under \u201CRewards\u201D or delete the device action.",
  noteChoreopsRewardPrivilegeUnknown: "The ChoreOps booking \u201C%detail%\u201D belongs to no reward any more. Add a reward with this name under \u201CRewards\u201D.",
  noteChoreopsPrivilegeUnknown: "A ChoreOps connection names the reward \u201C%detail%\u201D, which no longer exists. It is ignored.",
  noteRewardSubentryUnreadable: "Stored device actions are damaged and ignored (%detail%).",
  noteChoreopsRewardSubentryUnreadable: "Stored ChoreOps bookings are damaged and ignored (%detail%).",
  noteChoreopsLinkUnreadable: "Stored ChoreOps connections are damaged and ignored (%detail%). Connect the children again under \u201CRewards\u201D.",
  noteParentSubentryUnreadable: "Stored parent accounts are damaged and ignored (%detail%).",
  noteRewardEntityMissing: "A device action went nowhere: %detail% does not exist in Home Assistant (any more).",
  noteRewardActionFailed: "A device action failed: %detail%",
  noteKidschoresDetected: "The old KidsChores integration is still set up. LernTausch works with ChoreOps only; ChoreOps takes over the KidsChores data. Afterwards you can remove KidsChores.",
  noteChoreopsVersionUnsupported: "The installed ChoreOps version does not fit (LernTausch needs 1.6.0 or newer). Update ChoreOps and reload LernTausch.",
  noteChoreopsLinkBroken: "Nothing could be booked in ChoreOps: %detail%. Check the child's ChoreOps account under \u201CRewards\u201D.",
  noteChoreopsRequestRefused: "ChoreOps refused a request: %detail%",
  noteChoreopsRewardNoLink: "Nothing was booked in ChoreOps for %detail% because the child is not connected with ChoreOps yet. Connect it under \u201CRewards\u201D.",
  noteChoreopsRewardEntryMismatch: "Reward and child belong to different ChoreOps instances: %detail%. Choose the same instance under \u201CRewards\u201D.",
  noteChoreopsChildUnknown: "A ChoreOps connection belongs to a child that no longer exists (%detail%).",
  noteStateTasksWithoutSubentry: "Tasks without an entry were removed from storage: %detail%",
  noteStateRulesWithoutSubentry: "Rules without an entry were removed from storage: %detail%",
  noteStateChildrenWithoutSubentry: "Children without an entry were removed from storage: %detail%",
  notePrunedRuntimeOfDroppedTasks: "Open tasks and results of deleted tasks were cleaned up.",
  notePrunedRuntimeOfDroppedChildren: "Open tasks and results of deleted children were cleaned up.",
  noteRuleTaskIdsWithoutTask: "A rule named deleted tasks; they were removed: %detail%",
  noteDroppedRuleWithoutKnownTasks: "A rule without existing tasks was removed: %detail%",
  noteExerciseTaskIdsWithoutTask: "An exercise named deleted tasks; they were removed: %detail%",
  noteUnreadableTaskSets: "The task sets could not be read: %detail%",
  noteUnreadableExercises: "The exercises could not be read: %detail%",
  noteParentAccountIsChild: "A parent account is also set up as a child and does not count as a parent: %detail%",
  noteTechnical: "Technical: %detail%"
};
function snake(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var NOTE_STRING_NAMES = Object.keys(NOTES_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake(field) }),
  {}
);
function noteField(key) {
  const field = `note${key.replace(/(^|_)([a-z])/g, (_all, _sep, letter) => letter.toUpperCase())}`;
  return field in NOTES_EN && field !== "noteTechnical" ? field : void 0;
}
function parseNote(note) {
  var _a6;
  const match = /^([a-z][a-z0-9_]*)(?::\s*([\s\S]*))?$/.exec(note.trim());
  if (!match) return { key: "", detail: note.trim() };
  let detail = ((_a6 = match[2]) != null ? _a6 : "").trim();
  detail = detail.replace(/^(\d+) subentries$/, "$1");
  detail = detail.replace(/^\[([\s\S]*)\]$/, (_all, inner) => inner.replace(/'/g, ""));
  return { key: match[1], detail };
}

// src/panel-pages.ts
var RULE_TASKS_SHOWN = 3;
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
          <th>${escapeHtml(strings.cost)}</th>
          <th>${escapeHtml(strings.bonus)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(6, strings.noLinks)}</tbody>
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
function renderIssues(issues, view) {
  if (!issues.length) return "";
  const { strings } = view;
  const names2 = new Map(view.resolution.children.map((child) => [child.id, child.name]));
  const items = issues.map((issue) => `<li>${noteHtml(issue, strings, names2)}</li>`).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.repairIssues)}</h2>
      <ul class="notes">${items}</ul>
    </section>`;
}
function noteHtml(note, strings, names2) {
  const { key, detail } = parseNote(note);
  const field = noteField(key);
  if (!field) return escapeHtml(note);
  const named = detail.replace(/^[^\s(]+/, (first) => {
    var _a6;
    return (_a6 = names2.get(first)) != null ? _a6 : first;
  });
  return `${escapeHtml(fill(strings[field], { detail: named }))}<div class="muted small">${escapeHtml(
    fill(strings.noteTechnical, { detail: note })
  )}</div>`;
}
function emptyRow(columns, text6) {
  return `<tr><td colspan="${columns}" class="muted">${escapeHtml(text6)}</td></tr>`;
}

// src/panel-people-model.ts
function resolvePeople(document2) {
  var _a6, _b2, _c;
  const people = document2 == null ? void 0 : document2.people;
  if (!people) return void 0;
  return {
    accounts: ((_a6 = people.accounts) != null ? _a6 : []).filter((one) => one.id).map((one) => ({ id: String(one.id), name: one.name || String(one.id), admin: one.admin === true })),
    notifyServices: ((_b2 = people.notify_services) != null ? _b2 : []).filter((one) => one.id).map((one) => ({ id: String(one.id), name: one.name || String(one.id) })),
    childNotify: (_c = people.child_notify) != null ? _c : {}
  };
}
function accountName(id, people) {
  var _a6, _b2;
  return (_b2 = (_a6 = people == null ? void 0 : people.accounts.find((one) => one.id === id)) == null ? void 0 : _a6.name) != null ? _b2 : id;
}

// src/panel-people-view.ts
var esc = escapeHtml;
var GRADES = Array.from({ length: 12 }, (_2, index) => String(index + 1));
function option(value, label, current) {
  return `<option value="${esc(value)}"${value === current ? " selected" : ""}>${esc(label)}</option>`;
}
function options(items, current, empty) {
  const known = !current || items.some((one) => one.id === current);
  return [
    option("", empty, current),
    ...items.map((one) => option(one.id, one.name, current)),
    ...known ? [] : [option(current, current, current)]
  ].join("");
}
function freeAccounts(kind, form, view) {
  var _a6;
  const { children, parents, people } = view.resolution;
  const taken = new Set([...children, ...parents].map((one) => one.account));
  return ((_a6 = people == null ? void 0 : people.accounts) != null ? _a6 : []).filter(
    (one) => one.id === form.account || !taken.has(one.id) && !(kind === "c" && one.admin)
  );
}
function editor(kind, state, people, view) {
  var _a6;
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const child = kind === "c";
  const accounts = freeAccounts(kind, form, view);
  const title = form.id ? strings.pplEditTitle.replace("%name%", () => {
    var _a7, _b2;
    return (_b2 = child ? (_a7 = view.resolution.children.find((one) => one.id === form.id)) == null ? void 0 : _a7.name : accountName(form.account, people)) != null ? _b2 : form.id;
  }) : child ? strings.pplNewChild : strings.pplNewParent;
  const account = `<label>${esc(strings.account)}<select data-person="account">${options(accounts, form.account, strings.pplPickAccount)}</select></label>`;
  const notify = `<label>${esc(strings.notify)}<select data-person="notify">${options(people.notifyServices, form.notify, strings.pplNoNotify)}</select></label>`;
  const stored = ((_a6 = view.resolution.children.find((one) => one.id === form.id)) == null ? void 0 : _a6.grade) !== void 0;
  const grades = `${stored ? "" : option("", strings.pplGradeFromYear, form.grade)}${GRADES.map((one) => option(one, one, form.grade)).join("")}`;
  const school = [
    option("", strings.none, form.schoolType),
    ...SCHOOL_TYPE_KEYS.map((key) => option(key, schoolTypeLabel(key, view.language), form.schoolType))
  ].join("");
  const fields = child ? `<div class="toolbar">${account}
        <label>${esc(strings.grade)}<select data-person="grade">${grades}</select></label>
        <label>${esc(strings.birthYear)}<input type="text" inputmode="numeric" maxlength="4" data-person="birthYear" value="${esc(form.birthYear)}"></label>
        <label>${esc(strings.schoolType)}<select data-person="schoolType">${school}</select></label>
        ${notify}</div>
      <p class="hint small">${esc(strings.pplChildHint)}</p>` : `<div class="toolbar">${account}${notify}
        <label class="check"><input type="checkbox" data-person="ownView"${form.ownView ? " checked" : ""}> ${esc(strings.pplOwnView)}</label></div>
      <p class="hint small">${esc(strings.pplParentHint)}</p>`;
  return `<div class="set-editor">
      <h3>${esc(title)}</h3>
      ${fields}
      <div class="exchange-row"><span class="hint small">${esc(strings.pplAccountHint)}</span><button class="plain small" data-action="accounts">${esc(strings.pplOpenAccounts)}</button></div>
      ${state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : ""}
      <div class="exchange-row">
        <button data-action="${kind}-save"${state.busy ? " disabled" : ""}>${esc(strings.pplSave)}</button>
        <button class="plain small" data-action="${kind}-cancel">${esc(strings.pplCancel)}</button>
      </div>
    </div>`;
}
function page(kind, title, table, view) {
  var _a6;
  const { strings } = view;
  const people = view.resolution.people;
  const state = (_a6 = kind === "c" ? view.childForm : view.parentForm) != null ? _a6 : { busy: false };
  const add = people && !state.form ? `<button data-action="${kind}-new">${esc(kind === "c" ? strings.pplAddChild : strings.pplAddParent)}</button>` : "";
  return `<section class="block people">
      <div class="block-head"><h2>${esc(title)}</h2>${add}</div>
      ${state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : ""}
      ${table}
      ${people ? editor(kind, state, people, view) : ""}
    </section>
    <div class="exchange-row people-foot"><span class="hint">${esc(strings.pplRemoveHint)}</span>
      <button class="plain small" data-action="settings">${esc(strings.openSettings)}</button></div>`;
}
function editCell(kind, id, name, view) {
  if (!view.resolution.people) return "";
  const { strings } = view;
  return `<td class="actions"><button class="plain small" data-action="${kind}-edit" data-person="${esc(id)}" aria-label="${esc(
    strings.pplEditTitle.replace("%name%", () => name)
  )}">${esc(strings.pplEdit)}</button></td>`;
}
function renderChildren(children, view) {
  const { strings } = view;
  const people = view.resolution.people;
  const rows = children.map(
    (child) => `<tr>
        <td>${esc(child.name)}${scoreOf(child)}</td>
        <td>${esc(child.account ? accountName(child.account, people) : strings.noAccount)}</td>
        <td>${child.grade === void 0 ? "" : esc(String(child.grade))}</td>
        <td>${child.birthYear === void 0 ? "" : esc(String(child.birthYear))}</td>
        <td>${esc(schoolTypeLabel(child.schoolType || "", view.language))}</td>
        ${editCell("c", child.id, child.name, view)}
      </tr>`
  ).join("");
  const table = `<div class="scroll"><table>
        <thead><tr>
          <th>${esc(strings.name)}</th>
          <th>${esc(strings.account)}</th>
          <th>${esc(strings.grade)}</th>
          <th>${esc(strings.birthYear)}</th>
          <th>${esc(strings.schoolType)}</th>${people ? "<th></th>" : ""}
        </tr></thead>
        <tbody>${rows || emptyRow(people ? 6 : 5, strings.noChildren)}</tbody>
      </table></div>`;
  return page("c", strings.children, table, view);
}
function scoreOf(child) {
  if (child.points === void 0 && child.level === void 0) return "";
  const level = child.level === void 0 ? "" : `L${child.level}`;
  const points = child.points === void 0 ? "" : `${child.points}`;
  const streak = child.dayStreak ? ` \u{1F525} ${child.dayStreak}` : "";
  return `<span class="score"><span class="level">${esc(level)}</span
    ><span class="points">${esc(points)}${streak}</span></span>`;
}
function renderParents(parents, view) {
  const { strings } = view;
  const people = view.resolution.people;
  const flag = (on) => `<td class="center"><span class="flag${on ? " yes" : " no"}">${esc(on ? strings.on : strings.off)}</span></td>`;
  const rows = parents.map((parent) => {
    const name = accountName(parent.account, people);
    return `<tr>
        <td>${esc(name)}</td>
        <td>${esc(parent.notify || strings.none)}</td>
        ${flag(parent.notifyEnabled)}
        ${flag(parent.ownView)}
        ${editCell("p", parent.id, name, view)}
      </tr>`;
  }).join("");
  const table = `<div class="scroll"><table>
        <thead><tr>
          <th>${esc(strings.account)}</th>
          <th>${esc(strings.notify)}</th>
          <th class="center">${esc(strings.notifyEnabled)}</th>
          <th class="center">${esc(strings.ownView)}</th>${people ? "<th></th>" : ""}
        </tr></thead>
        <tbody>${rows || emptyRow(people ? 5 : 4, strings.noParents)}</tbody>
      </table></div>`;
  return page("p", strings.parents, table, view);
}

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
  var _a6;
  const available = {};
  for (const [child, number] of Object.entries((_a6 = exercise.available) != null ? _a6 : {})) available[child] = count(number);
  const grade = exercise.filter_grade;
  return {
    id: text2(exercise.exercise_id),
    name: text2(exercise.name) || text2(exercise.exercise_id),
    source: exercise.source === "tasks" ? "tasks" : "filter",
    taskIds: texts(exercise.task_ids),
    filterSubject: text2(exercise.filter_subject),
    filterGrade: typeof grade === "number" ? String(grade) : "",
    filterSchoolType: text2(exercise.filter_school_type),
    filterTags: texts(exercise.filter_tags),
    filterSetIds: texts(exercise.filter_set_ids),
    filterLang: text2(exercise.filter_lang),
    count: count(exercise.count, 10),
    repeat: isRepeatMode(exercise.repeat) ? exercise.repeat : "once",
    retryMinutes: count(exercise.retry_minutes),
    requireApproval: exercise.require_approval === true,
    periodWeekday: count(exercise.period_weekday),
    periodDay: count(exercise.period_day, 1),
    periodTime: text2(exercise.period_time) || "00:00",
    legacySets: exercise.source !== "tasks" && exercise.legacy_sets === true,
    available
  };
}
function run(one) {
  const grade = one.grade;
  const passGrade = one.pass_grade;
  return {
    exerciseId: text2(one.exercise_id),
    name: text2(one.name) || text2(one.exercise_id),
    status: text2(one.status) || "open",
    current: one.current === true,
    count: count(one.count),
    right: count(one.right),
    wrong: count(one.wrong),
    grade: typeof grade === "number" ? grade : void 0,
    passGrade: typeof passGrade === "number" ? passGrade : void 0,
    subject: text2(one.subject),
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
  return { items, children };
}
function setTicksMatter(page2) {
  return !page2.items.length || page2.items.some((one) => one.legacySets);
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

// src/panel-exercise-pick.ts
var PICK_STEP = 50;
function esc2(value) {
  return escapeHtml(value);
}
function pickable(tasks) {
  return tasks.filter((task) => task.grade !== void 0 || !/^math:g\d+:/.test(task.id));
}
function fits(task, form, words) {
  var _a6;
  if (form.filterSubject && task.subject !== form.filterSubject) return false;
  if (form.filterGrade && String((_a6 = task.grade) != null ? _a6 : "") !== form.filterGrade) return false;
  if (form.filterSchoolType && task.schoolType !== form.filterSchoolType) return false;
  if (form.filterLang && task.lang !== form.filterLang) return false;
  if (form.filterTags.length && !form.filterTags.some((tag) => task.tags.includes(tag))) return false;
  if (form.filterSetIds.length && !form.filterSetIds.some((set) => task.sets.includes(set))) return false;
  const text6 = `${task.title} ${task.question} ${task.id} ${task.tags.join(" ")}`.toLowerCase();
  return words.every((word) => text6.includes(word));
}
function pickMatches(tasks, form) {
  const words = form.source === "tasks" ? form.search.toLowerCase().split(/\s+/).filter((word) => word) : [];
  return pickable(tasks).filter((task) => fits(task, form, words)).sort(
    (a3, b3) => {
      var _a6, _b2;
      return a3.subject.localeCompare(b3.subject) || ((_a6 = a3.grade) != null ? _a6 : 0) - ((_b2 = b3.grade) != null ? _b2 : 0) || a3.question.localeCompare(b3.question, void 0, { numeric: true });
    }
  );
}
function choices(values, selected, label, first) {
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return `<option value="">${esc2(first)}</option>` + all.map((value) => `<option value="${esc2(value)}"${value === selected ? " selected" : ""}>${esc2(label(value))}</option>`).join("");
}
function unique(values) {
  return [...new Set(values.filter((one) => one !== ""))].sort((a3, b3) => a3.localeCompare(b3, void 0, { numeric: true }));
}
function chosenChips(action, values, label, view) {
  return values.map(
    (value) => `<button class="plain small" data-action="${action}" data-value="${esc2(value)}" aria-label="${esc2(
      fill(view.strings.exDropFilter, { name: label(value) })
    )}">${esc2(label(value))} \u2715</button>`
  ).join("");
}
function filters(form, view) {
  const { strings, resolution } = view;
  const tasks = pickable(resolution.tasks);
  const field = (name, label, options3) => `<label>${esc2(label)}<select data-exercise="${name}">${options3}</select></label>`;
  const tags = unique(tasks.reduce((all, task) => all.concat(task.tags), []));
  const setName = (id) => {
    var _a6, _b2;
    return (_b2 = (_a6 = resolution.taskSets.find((set) => set.id === id)) == null ? void 0 : _a6.name) != null ? _b2 : id;
  };
  const tagName = (tag) => topicLabel(tag, view.labels);
  const adder = (name, label, all, chosen, text6) => all.length ? field(name, label, choices(all.filter((one) => !chosen.includes(one)), "", text6, chosen.length ? strings.exAddMore : strings.exAny)) : "";
  const schoolTypes = unique(tasks.map((task) => task.schoolType));
  const langs = unique(tasks.map((task) => task.lang));
  const chips = chosenChips("x-drop-tag", form.filterTags, tagName, view) + chosenChips("x-drop-set", form.filterSetIds, setName, view);
  return `<div class="toolbar">
      ${field("filterSubject", strings.subject, choices(unique(tasks.map((task) => task.subject)), form.filterSubject, (key) => subjectLabel2(key, view.language, view.labels), strings.exAny))}
      ${field("filterGrade", strings.exGrade, choices(unique(tasks.map((task) => {
    var _a6;
    return String((_a6 = task.grade) != null ? _a6 : "");
  })), form.filterGrade, (grade) => fill(strings.gradeN, { grade }), strings.exAny))}
      ${adder("addTag", strings.exTags, tags, form.filterTags, tagName)}
      ${adder("addSet", strings.setColumn, resolution.taskSets.map((set) => set.id), form.filterSetIds, setName)}
      ${schoolTypes.length || form.filterSchoolType ? field("filterSchoolType", strings.schoolType, choices(schoolTypes, form.filterSchoolType, (key) => schoolTypeLabel2(key, view.labels), strings.exAny)) : ""}
      ${langs.length > 1 || form.filterLang ? field("filterLang", strings.language, choices(langs, form.filterLang, (code) => languageLabel(code, view.language), strings.exAny)) : ""}
    </div>
    ${chips ? `<div class="exchange-row">${chips}</div>` : ""}`;
}
function renderPickHead(form, view) {
  const { strings } = view;
  const matches2 = pickMatches(view.resolution.tasks, form);
  if (form.source !== "tasks") return `<strong>${esc2(fill(strings.exMatches, { count: matches2.length }))}</strong>`;
  const chosen = new Set(form.taskIds);
  const all = matches2.length > 0 && matches2.every((task) => chosen.has(task.id));
  return `<label class="check"><input type="checkbox" data-exercise="all"${all ? " checked" : ""}${matches2.length ? "" : " disabled"}> <strong>${esc2(fill(strings.exTickMatches, { count: matches2.length }))}</strong></label>
    <span class="exchange-row">
      <label class="check"><input type="checkbox" data-exercise="onlyChosen"${form.onlyChosen ? " checked" : ""}> ${esc2(strings.exOnlyChosen)} (${chosen.size})</label>
      ${chosen.size ? `<button class="plain small" data-action="x-clear">${esc2(strings.exClearTasks)}</button>` : ""}
    </span>`;
}
function renderPickList(form, view) {
  const { strings, resolution } = view;
  const chosen = new Set(form.taskIds);
  const ticks = form.source === "tasks";
  const tasks = ticks && form.onlyChosen ? pickable(resolution.tasks).filter((task) => chosen.has(task.id)) : pickMatches(resolution.tasks, form);
  if (!tasks.length) return `<p class="muted pick-row">${esc2(resolution.tasks.length ? strings.noMatch : strings.noTasks)}</p>`;
  const names2 = new Map(resolution.taskSets.map((set) => [set.id, set.name]));
  const rows = tasks.slice(0, form.shown).map((task) => {
    const facts = [
      task.subject ? subjectLabel2(task.subject, view.language, view.labels) : "",
      task.grade === void 0 ? "" : fill(strings.gradeN, { grade: task.grade }),
      task.tags.map((tag2) => topicLabel(tag2, view.labels)).join(", "),
      task.sets.map((id) => {
        var _a6;
        return (_a6 = names2.get(id)) != null ? _a6 : id;
      }).join(", ")
    ].filter((fact) => fact);
    const box = ticks ? `<input type="checkbox" data-exercise="task" data-task="${esc2(task.id)}"${chosen.has(task.id) ? " checked" : ""}>` : "";
    const tag = ticks ? "label" : "div";
    return `<${tag} class="pick-row">${box}<span class="pick-text">${esc2(
      task.title || task.question || task.id
    )}</span><span class="muted small">${esc2(facts.join(" \xB7 "))}</span></${tag}>`;
  }).join("");
  const rest = tasks.length - form.shown;
  const more = rest > 0 ? `<div class="pick-row"><button class="plain small" data-action="x-more">${esc2(fill(strings.exShowMore, { count: rest }))}</button></div>` : "";
  return rows + more;
}
function renderPickSummary(form, view) {
  const { strings } = view;
  const ticks = form.source === "tasks";
  const matches2 = pickMatches(view.resolution.tasks, form);
  const available = ticks ? form.taskIds.length : matches2.length;
  const count3 = Number.parseInt(form.count, 10) || 0;
  const parts = [fill(ticks ? strings.exSumTasks : strings.exSumFilter, { available, count: count3 })];
  if (ticks && !available) parts.push(strings.exNeedTasks);
  else if (available < count3) parts.push(ticks ? fill(strings.exSumShort, { available }) : strings.exSumWaits);
  const found = new Set(matches2.map((task) => task.id));
  const outside = ticks ? form.taskIds.filter((id) => !found.has(id)).length : 0;
  if (outside) parts.push(fill(strings.exSumOutside, { count: outside }));
  return `<p class="${available < count3 || !available ? "notice" : "pick-ok"}" role="status">${esc2(parts.join(" "))}</p>`;
}
function renderPick(form, view) {
  const { strings } = view;
  const way = (source2, label, hint) => `<button data-action="x-source" data-source="${source2}" aria-pressed="${form.source === source2}"><strong>${esc2(
    label
  )}</strong><span class="small">${esc2(hint)}</span></button>`;
  const search = form.source === "tasks" ? `<div class="toolbar"><label>${esc2(strings.search)}<input type="text" data-exercise="search" value="${esc2(
    form.search
  )}" placeholder="${esc2(strings.searchPlaceholder)}"></label></div>` : "";
  return `<h4>${esc2(strings.exStepFind)}</h4>
    ${filters(form, view)}
    <p class="hint small">${esc2(strings.exFilterHint)}</p>
    <h4>${esc2(strings.exStepTake)}</h4>
    <div class="ways">${way("filter", strings.exSourceFilter, strings.exSourceFilterHint)}${way(
    "tasks",
    strings.exSourceTasks,
    strings.exSourceTasksHint
  )}</div>
    ${search}
    <div class="pick">
      <div class="pick-head">${renderPickHead(form, view)}</div>
      <div class="pick-list">${renderPickList(form, view)}</div>
    </div>`;
}

// src/panel-exercises.ts
var CMD_SAVE_EXERCISE = "lerntausch/save_exercise";
var CMD_DELETE_EXERCISE = "lerntausch/delete_exercise";
var CMD_RESET_EXERCISE_RUN = "lerntausch/reset_exercise_run";
function emptyExercises() {
  return { busy: false };
}
function exerciseForm(item3) {
  var _a6, _b2, _c, _d, _e, _f, _g, _h, _i, _j, _k, _l, _m, _n, _o, _p, _q;
  return {
    id: (_a6 = item3 == null ? void 0 : item3.id) != null ? _a6 : "",
    name: (_b2 = item3 == null ? void 0 : item3.name) != null ? _b2 : "",
    source: (_c = item3 == null ? void 0 : item3.source) != null ? _c : "filter",
    taskIds: (_d = item3 == null ? void 0 : item3.taskIds) != null ? _d : [],
    filterSubject: (_e = item3 == null ? void 0 : item3.filterSubject) != null ? _e : "",
    filterGrade: (_f = item3 == null ? void 0 : item3.filterGrade) != null ? _f : "",
    filterSchoolType: (_g = item3 == null ? void 0 : item3.filterSchoolType) != null ? _g : "",
    filterTags: (_h = item3 == null ? void 0 : item3.filterTags) != null ? _h : [],
    filterSetIds: (_i = item3 == null ? void 0 : item3.filterSetIds) != null ? _i : [],
    filterLang: (_j = item3 == null ? void 0 : item3.filterLang) != null ? _j : "",
    count: String((_k = item3 == null ? void 0 : item3.count) != null ? _k : 10),
    repeat: (_l = item3 == null ? void 0 : item3.repeat) != null ? _l : "once",
    retryMinutes: String((_m = item3 == null ? void 0 : item3.retryMinutes) != null ? _m : 0),
    requireApproval: (_n = item3 == null ? void 0 : item3.requireApproval) != null ? _n : false,
    periodWeekday: String((_o = item3 == null ? void 0 : item3.periodWeekday) != null ? _o : 0),
    periodDay: String((_p = item3 == null ? void 0 : item3.periodDay) != null ? _p : 1),
    periodTime: (_q = item3 == null ? void 0 : item3.periodTime) != null ? _q : "00:00",
    search: "",
    onlyChosen: false,
    shown: PICK_STEP
  };
}
function whole(value) {
  const number = Number.parseInt(value.trim(), 10);
  return Number.isFinite(number) ? number : 0;
}
function exerciseFields(form) {
  const filter = form.source === "filter";
  const grade = filter ? form.filterGrade.trim() : "";
  return {
    name: form.name.trim(),
    source: form.source,
    task_ids: form.source === "tasks" ? form.taskIds : [],
    filter_subject: filter ? form.filterSubject : "",
    filter_grade: grade === "" ? null : whole(grade),
    filter_school_type: filter ? form.filterSchoolType.trim() : "",
    filter_tags: filter ? form.filterTags.filter((one) => one !== "") : [],
    filter_set_ids: filter ? form.filterSetIds : [],
    filter_lang: filter ? form.filterLang : "",
    count: whole(form.count),
    repeat: form.repeat,
    retry_minutes: whole(form.retryMinutes),
    require_approval: form.requireApproval,
    period_weekday: whole(form.periodWeekday),
    period_day: whole(form.periodDay) || 1,
    period_time: form.periodTime.trim() || "00:00"
  };
}
var TYPED = ["name", "count", "search", "retryMinutes", "periodDay", "periodTime"];
var ExerciseEditor = class {
  constructor(render, changed, renderPick2 = () => render(), assign = () => void 0) {
    this.render = render;
    this.changed = changed;
    this.renderPick = renderPick2;
    this.assign = assign;
    this.state = emptyExercises();
  }
  /** Open the form with tasks chosen elsewhere (the task page, a task set). */
  start(patch) {
    this.state = { busy: false, form: __spreadValues(__spreadValues({}, exerciseForm()), patch) };
    this.render();
  }
  /** Change the choice of tasks and render the picker only. */
  pick(patch, part = "all") {
    this.patchForm(patch, false);
    this.renderPick(part);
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
    var _a6, _b2, _c, _d, _e, _f, _g;
    const id = (_a6 = element.dataset.exerciseId) != null ? _a6 : "";
    const fresh = { message: void 0, error: void 0 };
    if (action === "x-new") this.set(__spreadValues({ form: exerciseForm() }, fresh));
    else if (action === "x-edit") {
      const item3 = ctx.resolution.exercisePage.items.find((one) => one.id === id);
      if (item3) this.set(__spreadValues({ form: exerciseForm(item3) }, fresh));
    } else if (action === "x-cancel") {
      this.set({ form: void 0, confirmDelete: void 0, confirmReset: void 0 });
    } else if (action === "x-source") {
      const source2 = element.dataset.source === "tasks" ? "tasks" : "filter";
      this.patchForm({ source: source2, search: "", onlyChosen: false, shown: PICK_STEP });
    } else if (action === "x-drop-tag" || action === "x-drop-set") {
      const key = action === "x-drop-tag" ? "filterTags" : "filterSetIds";
      const rest = ((_c = (_b2 = this.state.form) == null ? void 0 : _b2[key]) != null ? _c : []).filter((one) => one !== element.dataset.value);
      this.patchForm({ [key]: rest, shown: PICK_STEP });
    } else if (action === "x-clear") this.pick({ taskIds: [], onlyChosen: false });
    else if (action === "x-more") this.pick({ shown: ((_e = (_d = this.state.form) == null ? void 0 : _d.shown) != null ? _e : 0) + PICK_STEP });
    else if (action === "x-save") void this.save(ctx);
    else if (action === "x-save-assign") void this.save(ctx, true);
    else if (action === "x-delete") this.set({ confirmDelete: id });
    else if (action === "x-delete-yes") void this.remove(ctx, id);
    else if (action === "x-reset") this.set({ confirmReset: { exerciseId: id, childId: (_f = element.dataset.child) != null ? _f : "" } });
    else if (action === "x-reset-no") this.set({ confirmReset: void 0 });
    else if (action === "x-reset-yes") void this.reset(ctx, id, (_g = element.dataset.child) != null ? _g : "");
  }
  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field, target2, typing, ctx) {
    var _a6;
    const value = String((_a6 = target2.value) != null ? _a6 : "");
    const checked = target2.checked === true;
    const form = this.state.form;
    if (!form) return;
    if (TYPED.includes(field)) {
      if (!typing) return;
      this.patchForm({ [field]: value }, false);
      if (field === "search") this.pick({ shown: PICK_STEP, onlyChosen: false });
      else if (field === "count") this.renderPick("sums");
      return;
    }
    if (typing) return;
    if (field === "task") this.pick({ taskIds: toggle(form.taskIds, target2.dataset.task, checked) }, "sums");
    else if (field === "onlyChosen") this.pick({ onlyChosen: checked, shown: PICK_STEP });
    else if (field === "all") this.tickMatches(form, checked, ctx);
    else if (field === "addSet") this.patchForm({ filterSetIds: toggle(form.filterSetIds, value, true), shown: PICK_STEP });
    else if (field === "addTag") this.patchForm({ filterTags: toggle(form.filterTags, value, true), shown: PICK_STEP });
    else if (field === "approval") this.patchForm({ requireApproval: value === "yes" });
    else if (field === "repeat") this.patchForm({ repeat: isRepeatMode(value) ? value : "once" });
    else if (["filterSubject", "filterLang", "filterGrade", "filterSchoolType", "periodWeekday"].includes(field)) {
      this.patchForm({ [field]: value, shown: PICK_STEP });
    }
  }
  /** Tick or untick every task that matches the filters and the search. */
  tickMatches(form, on, ctx) {
    var _a6;
    const ids2 = pickMatches((_a6 = ctx == null ? void 0 : ctx.resolution.tasks) != null ? _a6 : [], form).map((task) => task.id);
    const rest = form.taskIds.filter((id) => !ids2.includes(id));
    this.pick({ taskIds: on ? [...rest, ...ids2] : rest });
  }
  async call(ctx, message) {
    var _a6;
    if (!ctx.hass) return void 0;
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: void 0, error: void 0 });
    try {
      return (_a6 = await ctx.hass.callWS(message)) != null ? _a6 : {};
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
    return "";
  }
  async save(ctx, assign = false) {
    const form = this.state.form;
    if (!form) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal });
    const message = __spreadValues({ type: CMD_SAVE_EXERCISE }, exerciseFields(form));
    if (form.id) message.exercise_id = form.id;
    const saved = await this.call(ctx, message);
    if (saved) {
      this.set({ form: void 0, message: fill(ctx.strings.exSaved, { name: form.name.trim() }) });
      this.changed();
      if (assign && saved.exercise_id) this.assign(saved.exercise_id);
    }
  }
  async remove(ctx, id) {
    if (await this.call(ctx, { type: CMD_DELETE_EXERCISE, exercise_id: id })) {
      this.set({ confirmDelete: void 0, form: void 0, message: ctx.strings.exDeleted });
      this.changed();
    }
  }
  async reset(ctx, id, childId) {
    var _a6;
    const child = ctx.resolution.exercisePage.children.find((one) => one.id === childId);
    if (await this.call(ctx, { type: CMD_RESET_EXERCISE_RUN, exercise_id: id, child_id: childId })) {
      this.set({ confirmReset: void 0, message: fill(ctx.strings.exResetDone, { name: (_a6 = child == null ? void 0 : child.name) != null ? _a6 : childId }) });
      this.changed();
    }
  }
};
function toggle(values, value, on) {
  if (!value) return values;
  const rest = values.filter((one) => one !== value);
  return on ? [...rest, value] : rest;
}
function formOfTasks(taskIds, resolution) {
  const known = new Set(pickable(resolution.tasks).map((task) => task.id));
  const chosen = taskIds.filter((id) => known.has(id));
  const count3 = String(Math.min(10, Math.max(1, chosen.length)));
  return { source: "tasks", taskIds: chosen, count: count3, onlyChosen: true };
}
function formOfSet(setId, resolution) {
  const set = resolution.taskSets.find((one) => one.id === setId);
  if (!set) return {};
  const count3 = String(Math.min(10, Math.max(1, set.taskIds.length)));
  return { source: "filter", filterSetIds: [set.id], name: set.name, count: count3 };
}

// src/panel-exercises-view.ts
function esc3(value) {
  return escapeHtml(value);
}
function status(state) {
  const message = state.message ? `<p class="ok" role="status">${esc3(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc3(state.error)}</pre>` : "";
  return message + error;
}
function how(strings) {
  return `<section class="block">
      <h2>${esc3(strings.exHowTitle)}</h2>
      <ol class="list"><li>${esc3(strings.exHowTasks)}</li><li>${esc3(strings.exHowNote)}</li><li>${esc3(strings.exHowOnly)}</li></ol>
    </section>`;
}
function source(item3, view) {
  const { strings, resolution } = view;
  if (item3.source === "tasks") return fill(strings.exFixedTasks, { count: item3.taskIds.length });
  const sets = resolution.taskSets.filter((one) => item3.filterSetIds.includes(one.id)).map((one) => one.name);
  const parts = [
    item3.filterSubject ? subjectLabel2(item3.filterSubject, view.language, view.labels) : "",
    item3.filterGrade ? `${strings.exGrade} ${item3.filterGrade}` : "",
    item3.filterSchoolType ? schoolTypeLabel2(item3.filterSchoolType, view.labels) : "",
    item3.filterTags.join(", "),
    sets.join(", "),
    item3.filterLang ? languageLabel(item3.filterLang, view.language) : ""
  ].filter((one) => one !== "");
  return parts.length ? parts.join(" \xB7 ") : strings.exFilterAll;
}
function gradeOf(run2) {
  return run2.grade === void 0 ? "" : String(run2.grade);
}
function standing(item3, child, strings, state) {
  var _a6, _b2, _c, _d;
  const busy = state.busy;
  const run2 = latestRun(child, item3.id);
  const values = run2 && {
    name: child.name,
    count: run2.count,
    right: run2.right,
    done: run2.right + run2.wrong,
    grade: gradeOf(run2)
  };
  let line = fill(strings.exNotStarted, { name: child.name });
  if (run2 && values) {
    const templates = {
      passed: strings.exPassed,
      failed: strings.exFailed,
      expired: strings.exExpired
    };
    const template = (_a6 = templates[run2.status]) != null ? _a6 : strings.exProgress;
    line = fill(template, values);
  }
  const reset = run2 && run2.status !== "passed" ? ` <button class="plain small" data-action="x-reset" data-exercise-id="${esc3(item3.id)}" data-child="${esc3(child.id)}"${busy ? " disabled" : ""}>${esc3(strings.exReset)}</button>` : "";
  const asking = ((_b2 = state.confirmReset) == null ? void 0 : _b2.exerciseId) === item3.id && state.confirmReset.childId === child.id;
  const confirm = asking ? `<div class="confirm" role="alertdialog"><span>${esc3(fill(strings.exResetConfirm, { name: child.name }))}</span>
        <span class="buttons">
          <button class="danger small" data-action="x-reset-yes" data-exercise-id="${esc3(item3.id)}" data-child="${esc3(child.id)}"${busy ? " disabled" : ""}>${esc3(strings.resetYes)}</button>
          <button class="plain small" data-action="x-reset-no">${esc3(strings.resetCancel)}</button>
        </span></div>` : "";
  const short = ((_c = item3.available[child.id]) != null ? _c : item3.count) < item3.count ? `<div class="error small">${esc3(
    fill(strings.exShort, { name: child.name, available: (_d = item3.available[child.id]) != null ? _d : 0, count: item3.count })
  )}</div>` : "";
  return `<div>${esc3(line)}${reset}${confirm}${short}</div>`;
}
function when(value, language2, time = true) {
  const moment = new Date(time ? value : `${value}T12:00:00`);
  if (!value || Number.isNaN(moment.getTime())) return value;
  const options3 = { day: "2-digit", month: "2-digit", year: "numeric" };
  if (time) Object.assign(options3, { hour: "2-digit", minute: "2-digit" });
  return moment.toLocaleString(language2 || "de", options3);
}
function schedule(item3, view) {
  var _a6;
  const { strings } = view;
  const day = (_a6 = strings.exWeekdays.split(",")[item3.periodWeekday]) != null ? _a6 : "";
  const modes = {
    once: strings.exRepeatOnce,
    again: strings.exRepeatAgain,
    daily: fill(strings.exPeriodDaily, { time: item3.periodTime }),
    weekly: fill(strings.exPeriodWeekly, { day, time: item3.periodTime }),
    monthly: fill(strings.exPeriodMonthly, { day: item3.periodDay, time: item3.periodTime })
  };
  return modes[item3.repeat];
}
function historyBlock(item3, children, view) {
  const { strings } = view;
  const statuses = {
    passed: strings.exRunPassed,
    failed: strings.exRunFailed,
    expired: strings.exRunExpired
  };
  const rows = [];
  for (const child of children) for (const run2 of history2(child, item3.id)) rows.push({ child, run: run2 });
  rows.sort((a3, b3) => (b3.run.finishedAt || b3.run.startedAt).localeCompare(a3.run.finishedAt || a3.run.startedAt));
  const lines = rows.map(
    ({ child, run: run2 }) => {
      var _a6;
      return `<li>${esc3(
        fill(strings.exHistoryLine, {
          date: when(run2.finishedAt || run2.startedAt, view.language),
          name: child.name,
          status: (_a6 = statuses[run2.status]) != null ? _a6 : run2.status,
          grade: gradeOf(run2)
        })
      )}</li>`;
    }
  ).join("");
  return `<details class="small"><summary>${esc3(strings.exHistory)}</summary>${lines ? `<ul class="list">${lines}</ul>` : `<p class="muted">${esc3(strings.exHistoryNone)}</p>`}</details>`;
}
function itemRow(item3, page2, view, state) {
  const { strings } = view;
  const id = ` data-exercise-id="${esc3(item3.id)}"`;
  const assigned = new Set(
    view.resolution.assignmentPage.items.filter((one) => one.exerciseId === item3.id).map((one) => one.childId)
  );
  const children = page2.children.filter((child) => assigned.has(child.id));
  const confirm = state.confirmDelete === item3.id ? `<tr><td colspan="5"><div class="confirm" role="alertdialog">${esc3(
    fill(strings.exDeleteConfirm, { name: item3.name })
  )} <button class="danger" data-action="x-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc3(
    strings.exDelete
  )}</button> <button class="plain small" data-action="x-cancel">${esc3(strings.exCancel)}</button></div></td></tr>` : "";
  const scope = `${strings.exCount}: ${item3.count}`;
  return `<tr>
      <td><strong>${esc3(item3.name)}</strong></td>
      <td>${esc3(source(item3, view))}${item3.legacySets ? `<div class="notice small">${esc3(strings.exLegacySets)}</div>` : ""}</td>
      <td>${esc3(scope)}<div class="muted small">${esc3(schedule(item3, view))}</div></td>
      <td>${children.map((child) => standing(item3, child, strings, state)).join("")}${historyBlock(item3, children, view)}</td>
      <td class="actions"><button class="plain small" data-action="x-edit"${id}>${esc3(strings.exEdit)}</button><button class="plain small" data-action="x-delete"${id}>${esc3(
    strings.exDelete
  )}</button></td>
    </tr>${confirm}`;
}
function periodFields(form, strings) {
  if (!periodic(form.repeat)) return "";
  const days = strings.exWeekdays.split(",");
  const weekday = form.repeat === "weekly" ? `<label>${esc3(strings.exPeriodWeekday)}<select data-exercise="periodWeekday">${days.map((day2, index) => `<option value="${index}"${String(index) === form.periodWeekday ? " selected" : ""}>${esc3(day2)}</option>`).join("")}</select></label>` : "";
  const day = form.repeat === "monthly" ? `<label>${esc3(strings.exPeriodDay)}<input type="text" inputmode="numeric" data-exercise="periodDay" value="${esc3(form.periodDay)}" style="min-width:50px"></label>` : "";
  return `<div class="toolbar">${weekday}${day}
      <label>${esc3(strings.exPeriodTime)}<input type="text" data-exercise="periodTime" value="${esc3(form.periodTime)}" placeholder="00:00" style="min-width:70px"></label>
    </div>
    <p class="hint small">${esc3(strings.exPeriodHint)}</p>`;
}
function editor2(view, state) {
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const legacy = view.resolution.exercisePage.items.some((one) => one.id === form.id && one.legacySets);
  const off = state.busy ? " disabled" : "";
  const save = form.id ? `<button data-action="x-save"${off}>${esc3(strings.exSave)}</button>` : `<button data-action="x-save-assign"${off}>${esc3(strings.exSaveAssign)}</button>
        <button class="plain small" data-action="x-save"${off}>${esc3(strings.exSaveOnly)}</button>`;
  const option4 = (value, label, on) => `<option value="${value}"${on ? " selected" : ""}>${esc3(label)}</option>`;
  return `<div class="set-editor">
      <h3>${esc3(form.id ? strings.exEdit : strings.exNew)}</h3>
      <div class="toolbar">
        <label>${esc3(strings.exName)}<input type="text" maxlength="80" data-exercise="name" value="${esc3(form.name)}"></label>
      </div>
      ${legacy ? `<p class="notice small">${esc3(strings.exLegacyForm)}</p>` : ""}
      ${renderPick(form, view)}
      <h4>${esc3(strings.exStepScope)}</h4>
      <div class="toolbar">
        <label>${esc3(strings.exCount)}<input type="text" inputmode="numeric" data-exercise="count" value="${esc3(form.count)}" style="min-width:60px"></label>
      </div>
      <div class="toolbar">
        <label>${esc3(strings.exRepeat)}<select data-exercise="repeat">
          ${option4("once", strings.exRepeatOnce, form.repeat === "once")}${option4("again", strings.exRepeatAgain, form.repeat === "again")}
          ${option4("daily", strings.exRepeatDaily, form.repeat === "daily")}${option4("weekly", strings.exRepeatWeekly, form.repeat === "weekly")}
          ${option4("monthly", strings.exRepeatMonthly, form.repeat === "monthly")}
        </select></label>
        <label>${esc3(strings.exRetry)}<input type="text" inputmode="numeric" data-exercise="retryMinutes" value="${esc3(form.retryMinutes)}" style="min-width:60px"></label>
      </div>
      <p class="hint small">${esc3(strings.exRetryHint)} ${esc3(form.repeat === "once" ? strings.exRetryNever : "")}</p>
      ${periodFields(form, strings)}
      <div class="toolbar"><label>${esc3(strings.exApproval)}<select data-exercise="approval">
        ${option4("no", strings.exApprovalNo, !form.requireApproval)}${option4("yes", strings.exApprovalYes, form.requireApproval)}
      </select></label></div>
      <div class="pick-sum">${renderPickSummary(form, view)}</div>
      <div class="exchange-row">
        ${save}
        <button class="plain small" data-action="x-cancel">${esc3(strings.exCancel)}</button>
      </div>
    </div>`;
}
function renderExercisePage(view) {
  var _a6;
  const { strings } = view;
  const state = (_a6 = view.exercises) != null ? _a6 : emptyExercises();
  const page2 = view.resolution.exercisePage;
  const table = page2.items.length ? `<div class="scroll"><table>
        <thead><tr><th>${esc3(strings.exName)}</th><th>${esc3(strings.exSource)}</th><th>${esc3(strings.exGoal)}</th>
          <th>${esc3(strings.exProgressTitle)}</th><th></th></tr></thead>
        <tbody>${page2.items.map((item3) => itemRow(item3, page2, view, state)).join("")}</tbody>
      </table></div>` : `<p class="muted">${esc3(strings.exNone)}</p>`;
  const create = state.form ? "" : `<div class="exchange-row"><button data-action="x-new">${esc3(strings.exNew)}</button></div>`;
  return `${how(strings)}
    <section class="block exercises">
      <h2>${esc3(strings.exListTitle)}</h2>
      ${status(state)}${table}${create}${editor2(view, state)}
    </section>`;
}

// src/panel-assignments.ts
var CMD_SAVE_ASSIGNMENT = "lerntausch/save_assignment";
var CMD_DELETE_ASSIGNMENT = "lerntausch/delete_assignment";
function emptyAssignments() {
  return { busy: false };
}
function assignmentForm(item3) {
  var _a6, _b2, _c, _d, _e, _f, _g, _h;
  return {
    id: (_a6 = item3 == null ? void 0 : item3.id) != null ? _a6 : "",
    exerciseId: (_b2 = item3 == null ? void 0 : item3.exerciseId) != null ? _b2 : "",
    childId: (_c = item3 == null ? void 0 : item3.childId) != null ? _c : "",
    reward: (_d = item3 == null ? void 0 : item3.reward) != null ? _d : "",
    newReward: "",
    passGrade: String((_e = item3 == null ? void 0 : item3.passGrade) != null ? _e : 3),
    startDate: (_f = item3 == null ? void 0 : item3.startDate) != null ? _f : "",
    endDate: (_g = item3 == null ? void 0 : item3.endDate) != null ? _g : "",
    enabled: (_h = item3 == null ? void 0 : item3.enabled) != null ? _h : true
  };
}
function whole2(value) {
  const number = Number.parseInt(value.trim(), 10);
  return Number.isFinite(number) ? number : 0;
}
function assignmentFields(form) {
  return {
    exercise_id: form.exerciseId,
    child_id: form.childId,
    reward: form.newReward.trim() || form.reward,
    pass_grade: whole2(form.passGrade),
    start_date: form.startDate,
    end_date: form.endDate,
    enabled: form.enabled
  };
}
var TYPED2 = ["newReward", "passGrade"];
var AssignmentEditor = class {
  constructor(render, changed) {
    this.render = render;
    this.changed = changed;
    this.state = emptyAssignments();
  }
  /** Open the form for an exercise that was just saved. */
  start(exerciseId) {
    this.state = { busy: false, form: __spreadProps(__spreadValues({}, assignmentForm()), { exerciseId }) };
    this.render();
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
    var _a6;
    const id = (_a6 = element.dataset.assignmentId) != null ? _a6 : "";
    const fresh = { message: void 0, error: void 0 };
    if (action === "z-new") this.set(__spreadValues({ form: assignmentForm() }, fresh));
    else if (action === "z-edit") {
      const item3 = ctx.resolution.assignmentPage.items.find((one) => one.id === id);
      if (item3) this.set(__spreadValues({ form: assignmentForm(item3) }, fresh));
    } else if (action === "z-cancel") this.set({ form: void 0, confirmDelete: void 0 });
    else if (action === "z-save") void this.save(ctx);
    else if (action === "z-delete") this.set({ confirmDelete: id });
    else if (action === "z-delete-yes") void this.remove(ctx, id);
  }
  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field, target2, typing) {
    var _a6;
    const value = String((_a6 = target2.value) != null ? _a6 : "");
    const checked = target2.checked === true;
    const form = this.state.form;
    if (!form) return;
    if (TYPED2.includes(field)) {
      this.patchForm({ [field]: value }, !typing);
      return;
    }
    if (typing) return;
    if (field === "enabled") this.patchForm({ enabled: checked });
    else if (["exerciseId", "childId", "reward", "passGrade", "startDate", "endDate"].includes(field)) {
      this.patchForm({ [field]: value });
    }
  }
  async call(ctx, message) {
    var _a6;
    if (!ctx.hass) return void 0;
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: void 0, error: void 0 });
    try {
      return (_a6 = await ctx.hass.callWS(message)) != null ? _a6 : {};
    } catch (error) {
      this.set({ error: errorMessage(error) });
      return void 0;
    } finally {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false });
    }
  }
  /** The refusal of an incomplete form, in words; empty when it is complete. */
  check(form, strings) {
    if (!form.exerciseId) return strings.asNeedExercise;
    if (!form.childId) return strings.asNeedChild;
    return "";
  }
  async save(ctx) {
    var _a6, _b2;
    const form = this.state.form;
    if (!form) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal });
    const message = __spreadValues({
      type: CMD_SAVE_ASSIGNMENT
    }, assignmentFields(form));
    if (form.id) message.assignment_id = form.id;
    if (await this.call(ctx, message)) {
      const name = (_b2 = (_a6 = ctx.resolution.assignmentPage.exercises.find((one) => one.id === form.exerciseId)) == null ? void 0 : _a6.name) != null ? _b2 : form.exerciseId;
      this.set({ form: void 0, message: ctx.strings.asSaved.replace("%name%", name) });
      this.changed();
    }
  }
  async remove(ctx, id) {
    if (await this.call(ctx, { type: CMD_DELETE_ASSIGNMENT, assignment_id: id })) {
      this.set({ confirmDelete: void 0, form: void 0, message: ctx.strings.asDeleted });
      this.changed();
    }
  }
};

// src/panel-assignments-model.ts
function text3(value) {
  return typeof value === "string" ? value.trim() : "";
}
function count2(value, fallback = 0) {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}
function item2(one) {
  return {
    id: text3(one.assignment_id),
    exerciseId: text3(one.exercise_id),
    childId: text3(one.child_id),
    reward: text3(one.reward),
    passGrade: count2(one.pass_grade, 3),
    startDate: text3(one.start_date),
    endDate: text3(one.end_date),
    enabled: one.enabled !== false
  };
}
function resolveAssignmentPage(document2) {
  var _a6;
  const items = (Array.isArray(document2 == null ? void 0 : document2.assignments) ? document2.assignments : []).map(item2);
  const exercises = (Array.isArray(document2 == null ? void 0 : document2.exercises) ? document2.exercises : []).map((one) => ({
    id: text3(one.exercise_id),
    name: text3(one.name) || text3(one.exercise_id)
  }));
  const children = (Array.isArray(document2 == null ? void 0 : document2.children) ? document2.children : []).map((one) => ({
    id: text3(one.child_id),
    name: text3(one.name) || text3(one.child_id)
  }));
  const grades = {};
  for (const child of Array.isArray(document2 == null ? void 0 : document2.children) ? document2.children : []) {
    const id = text3(child.child_id);
    const own = (_a6 = child.subject_grades) != null ? _a6 : {};
    grades[id] = Object.entries(own).map(([subject, value]) => ({
      subject,
      grade: count2(value)
    }));
  }
  return {
    items,
    exercises,
    children,
    rewards: (Array.isArray(document2 == null ? void 0 : document2.reward_defs) ? document2.reward_defs : []).map((one) => text3(one)).filter((one) => one !== ""),
    grades
  };
}
function exerciseName(page2, exerciseId) {
  var _a6, _b2;
  return (_b2 = (_a6 = page2.exercises.find((one) => one.id === exerciseId)) == null ? void 0 : _a6.name) != null ? _b2 : exerciseId;
}
function childName(page2, childId) {
  var _a6, _b2;
  return (_b2 = (_a6 = page2.children.find((one) => one.id === childId)) == null ? void 0 : _a6.name) != null ? _b2 : childId;
}

// src/panel-assignments-view.ts
function esc4(value) {
  return escapeHtml(value);
}
function status2(state) {
  const message = state.message ? `<p class="ok" role="status">${esc4(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc4(state.error)}</pre>` : "";
  return message + error;
}
function how2(strings) {
  return `<section class="block">
      <h2>${esc4(strings.asHowTitle)}</h2>
      <p class="hint">${esc4(strings.asHowText)}</p>
    </section>`;
}
var GRADES2 = ["1", "2", "3", "4", "5", "6"];
function windowText(item3, strings) {
  const parts = [
    item3.startDate ? fill(strings.asFrom, { date: item3.startDate }) : "",
    item3.endDate ? fill(strings.asUntil, { date: item3.endDate }) : ""
  ].filter((one) => one !== "");
  return parts.length ? parts.join(", ") : strings.asNoWindow;
}
function itemRow2(item3, page2, view, state) {
  const { strings } = view;
  const id = ` data-assignment-id="${esc4(item3.id)}"`;
  const name = exerciseName(page2, item3.exerciseId);
  const confirm = state.confirmDelete === item3.id ? `<tr><td colspan="5"><div class="confirm" role="alertdialog">${esc4(
    fill(strings.asDeleteConfirm, { name })
  )} <button class="danger" data-action="z-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc4(
    strings.asDelete
  )}</button> <button class="plain small" data-action="z-cancel">${esc4(strings.asCancel)}</button></div></td></tr>` : "";
  const reward = item3.reward ? `<div class="muted small">${esc4(strings.asReward)}: ${esc4(item3.reward)}</div>` : `<div class="muted small">${esc4(strings.asReward)}: ${esc4(strings.asRewardNone)}</div>`;
  return `<tr>
      <td><strong>${esc4(name)}</strong>${item3.enabled ? "" : ` <span class="chip">${esc4(strings.asPaused)}</span>`}${reward}</td>
      <td>${esc4(childName(page2, item3.childId))}</td>
      <td>${esc4(String(item3.passGrade))}</td>
      <td>${esc4(windowText(item3, strings))}</td>
      <td class="actions"><button class="plain small" data-action="z-edit"${id}>${esc4(strings.asEdit)}</button><button class="plain small" data-action="z-delete"${id}>${esc4(
    strings.asDelete
  )}</button></td>
    </tr>${confirm}`;
}
function gradesBlock(page2, view) {
  const { strings } = view;
  const rows = page2.children.map((child) => {
    var _a6;
    const grades = (_a6 = page2.grades[child.id]) != null ? _a6 : [];
    const text6 = grades.length ? grades.map(
      (one) => `${subjectLabel2(one.subject, view.language, view.labels)}: ${one.grade.toFixed(2)}`
    ).join(" \xB7 ") : strings.asNoGrades;
    return `<tr><td>${esc4(child.name)}</td><td>${esc4(text6)}</td></tr>`;
  }).join("");
  if (!rows) return "";
  return `<section class="block">
      <h2>${esc4(strings.asGrades)}</h2>
      <p class="hint">${esc4(strings.asGradeHint)}</p>
      <div class="scroll"><table>
        <thead><tr><th>${esc4(strings.asChild)}</th><th>${esc4(strings.asGrades)}</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>`;
}
function editor3(view, state) {
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const page2 = view.resolution.assignmentPage;
  const option4 = (value, label, on) => `<option value="${esc4(value)}"${on ? " selected" : ""}>${esc4(label)}</option>`;
  const exercises = page2.exercises.map((one) => option4(one.id, one.name, one.id === form.exerciseId)).join("");
  const children = page2.children.map((one) => option4(one.id, one.name, one.id === form.childId)).join("");
  const rewards = page2.rewards.map((name) => option4(name, name, name === form.reward)).join("");
  return `<div class="set-editor">
      <h3>${esc4(form.id ? strings.asEdit : strings.asNew)}</h3>
      <div class="toolbar">
        <label>${esc4(strings.asExercise)}<select data-assignment="exerciseId">
          ${option4("", strings.asExercise, form.exerciseId === "")}${exercises}
        </select></label>
        <label>${esc4(strings.asChild)}<select data-assignment="childId">
          ${option4("", strings.asChild, form.childId === "")}${children}
        </select></label>
      </div>
      <div class="toolbar">
        <label>${esc4(strings.asReward)}<select data-assignment="reward">${option4("", strings.asRewardNone, form.reward === "")}${rewards}</select></label>
        <label>${esc4(strings.asRewardNew)}<input type="text" maxlength="80" data-assignment="newReward" value="${esc4(form.newReward)}"></label>
      </div>
      <p class="hint small">${esc4(strings.asRewardHint)}</p>
      <div class="toolbar">
        <label>${esc4(strings.asPassGrade)}<select data-assignment="passGrade">
          ${GRADES2.map((grade) => option4(grade, grade, grade === form.passGrade)).join("")}
        </select></label>
        <label class="check"><input type="checkbox" data-assignment="enabled"${form.enabled ? " checked" : ""}> ${esc4(strings.asEnabled)}</label>
      </div>
      <p class="hint small">${esc4(strings.asPassGradeHint)}</p>
      <div class="toolbar">
        <label>${esc4(strings.asStartDate)}<input type="date" data-assignment="startDate" value="${esc4(form.startDate)}"></label>
        <label>${esc4(strings.asEndDate)}<input type="date" data-assignment="endDate" value="${esc4(form.endDate)}"></label>
      </div>
      <p class="hint small">${esc4(strings.asDatesHint)}</p>
      <div class="exchange-row">
        <button data-action="z-save"${state.busy ? " disabled" : ""}>${esc4(strings.asSave)}</button>
        <button class="plain small" data-action="z-cancel">${esc4(strings.asCancel)}</button>
      </div>
    </div>`;
}
function renderAssignmentPage(view) {
  var _a6;
  const { strings } = view;
  const state = (_a6 = view.assignments) != null ? _a6 : emptyAssignments();
  const page2 = view.resolution.assignmentPage;
  const table = page2.items.length ? `<div class="scroll"><table>
        <thead><tr><th>${esc4(strings.asExercise)}</th><th>${esc4(strings.asChild)}</th>
          <th>${esc4(strings.asPassGrade)}</th><th>${esc4(strings.asWindow)}</th><th></th></tr></thead>
        <tbody>${page2.items.map((item3) => itemRow2(item3, page2, view, state)).join("")}</tbody>
      </table></div>` : `<p class="muted">${esc4(strings.asNone)}</p>`;
  const create = state.form ? "" : `<div class="exchange-row"><button data-action="z-new">${esc4(strings.asNew)}</button></div>`;
  return `${how2(strings)}
    <section class="block assignments">
      <h2>${esc4(strings.asListTitle)}</h2>
      ${status2(state)}${table}${create}${editor3(view, state)}
    </section>
    ${gradesBlock(page2, view)}`;
}

// src/panel-rewards.ts
var CMD_SAVE_REWARD = "lerntausch/save_reward";
var CMD_DELETE_REWARD = "lerntausch/delete_reward";
var CMD_SAVE_CHOREOPS_CHILD = "lerntausch/save_choreops_child";
function text4(value) {
  return typeof value === "string" ? value.trim() : "";
}
function names(value) {
  return Array.isArray(value) ? value.map(text4).filter((one) => one !== "") : [];
}
function resolveRewardPage(document2) {
  var _a6, _b2, _c, _d, _e, _f, _g, _h;
  const choreops = (_a6 = document2 == null ? void 0 : document2.choreops) != null ? _a6 : {};
  const instances = (Array.isArray(choreops.entries) ? choreops.entries : []).map((one) => ({
    id: text4(one.entry_id),
    title: text4(one.title) || text4(one.entry_id),
    users: names(one.users),
    rewards: names(one.rewards)
  }));
  const choreopsRewards = new Map(
    ((_b2 = document2 == null ? void 0 : document2.choreops_rewards) != null ? _b2 : []).map((one) => [text4(one.privilege), one])
  );
  const devices = new Map(((_c = document2 == null ? void 0 : document2.rewards) != null ? _c : []).map((one) => [text4(one.privilege), one]));
  const privileges = [
    ...names(document2 == null ? void 0 : document2.reward_defs),
    ...((_d = document2 == null ? void 0 : document2.rules) != null ? _d : []).map((rule) => text4(rule.privilege))
  ].filter((one, index, all) => one !== "" && all.indexOf(one) === index);
  const exercises = (_e = document2 == null ? void 0 : document2.exercises) != null ? _e : [];
  const assignments = (_f = document2 == null ? void 0 : document2.assignments) != null ? _f : [];
  const enabled = new Set(
    exercises.filter((one) => one.enabled !== false).map((one) => text4(one.exercise_id))
  );
  const items = privileges.map((privilege) => {
    const booked = choreopsRewards.get(privilege);
    const device = devices.get(privilege);
    const cost = booked == null ? void 0 : booked.cost_override;
    return {
      privilege,
      exercises: [
        ...new Set(
          assignments.filter((one) => text4(one.reward) === privilege).map(
            (one) => {
              var _a7;
              return text4((_a7 = exercises.find((two) => text4(two.exercise_id) === text4(one.exercise_id))) == null ? void 0 : _a7.name);
            }
          ).filter((one) => one !== "")
        )
      ],
      choreopsReward: text4(booked == null ? void 0 : booked.reward_name),
      choreopsEntry: text4(booked == null ? void 0 : booked.choreops_entry_id),
      cost: typeof cost === "number" ? String(cost) : "",
      device: device ? `${text4(device.entity_id)} (${text4(device.action)})` : ""
    };
  });
  const links = new Map(((_g = document2 == null ? void 0 : document2.choreops_links) != null ? _g : []).map((one) => [text4(one.child_id), one]));
  const children = ((_h = document2 == null ? void 0 : document2.children) != null ? _h : []).map((child) => {
    const id = text4(child.child_id);
    const link = links.get(id);
    return {
      childId: id,
      name: text4(child.name) || id,
      entry: text4(link == null ? void 0 : link.choreops_entry_id),
      user: text4(link == null ? void 0 : link.user_name)
    };
  });
  const booking = new Set(items.filter((item3) => item3.choreopsReward).map((item3) => item3.privilege));
  const bookingChildren = children.map((child) => child.childId).filter(
    (id) => assignments.some(
      (one) => enabled.has(text4(one.exercise_id)) && booking.has(text4(one.reward)) && text4(one.child_id) === id
    )
  );
  return {
    installed: choreops.installed === true,
    instances,
    items,
    children,
    bookingChildren
  };
}
function emptyRewards() {
  return { childForms: {}, busy: false };
}
function childForm(state, page2, child) {
  var _a6;
  const open = state.childForms[child.childId];
  if (open) return open;
  const entry = child.entry || ((_a6 = page2.instances[0]) == null ? void 0 : _a6.id) || "";
  const instance = page2.instances.find((one) => one.id === entry);
  const user = child.user || (instance == null ? void 0 : instance.users.find((one) => one.toLowerCase() === child.name.toLowerCase())) || "";
  return { entry, user };
}
function mark(target2) {
  target2.focus({ preventScroll: true });
  target2.classList.remove("mark");
  void target2.offsetWidth;
  target2.classList.add("mark");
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
    var _a6, _b2;
    const page2 = ctx.resolution.rewardPage;
    const privilege = (_a6 = element.dataset.privilege) != null ? _a6 : "";
    if (action === "r-new") {
      const entry = page2.instances.length === 1 ? page2.instances[0].id : "";
      this.set({
        form: { existing: false, privilege: "", choreopsReward: "", choreopsEntry: entry, cost: "" },
        message: void 0,
        error: void 0
      });
    } else if (action === "r-edit") {
      const item3 = page2.items.find((one) => one.privilege === privilege);
      if (!item3) return;
      const entry = item3.choreopsEntry || (page2.instances.length === 1 ? page2.instances[0].id : "");
      const { privilege: name, choreopsReward, cost } = item3;
      this.set({ form: { existing: true, privilege: name, choreopsReward, cost, choreopsEntry: entry }, message: void 0, error: void 0 });
    } else if (action === "r-cancel") this.set({ form: void 0, confirmDelete: void 0 });
    else if (action === "r-save") void this.save(ctx);
    else if (action === "r-delete") this.set({ confirmDelete: privilege });
    else if (action === "r-delete-yes") void this.remove(ctx, privilege);
    else if (action === "r-connect") void this.connect(ctx, (_b2 = element.dataset.child) != null ? _b2 : "");
    else if (action === "r-goto-children") {
      const root = element.getRootNode();
      const target2 = root.querySelector("#rw-children");
      if (!target2) return;
      target2.scrollIntoView({ behavior: "smooth", block: "start" });
      mark(target2);
    }
  }
  /** A field of the page changed. */
  input(field, target2, ctx) {
    var _a6;
    const value = String((_a6 = target2.value) != null ? _a6 : "");
    const form = this.state.form;
    if (["privilege", "choreopsReward", "choreopsEntry", "cost"].includes(field)) {
      if (form) this.state = __spreadProps(__spreadValues({}, this.state), { form: __spreadProps(__spreadValues({}, form), { [field]: value }) });
      if (field === "choreopsEntry") this.render();
    } else if (field.startsWith("child-")) {
      const page2 = ctx.resolution.rewardPage;
      const child = page2.children.find((one) => one.childId === target2.dataset.child);
      if (!child) return;
      const key = field.slice("child-".length);
      const current = childForm(this.state, page2, child);
      const next = key === "entry" ? { entry: value, user: "" } : __spreadProps(__spreadValues({}, current), { [key]: value });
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
      this.set({ form: void 0, message: fill(strings.rwSaved, { name: privilege }) });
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
    var _a6;
    const page2 = ctx.resolution.rewardPage;
    const child = page2.children.find((one) => one.childId === childId);
    if (!child) return;
    const form = (_a6 = this.state.childForms[childId]) != null ? _a6 : childForm(this.state, page2, child);
    const message = {
      type: CMD_SAVE_CHOREOPS_CHILD,
      child_id: childId,
      user_name: form.user
    };
    if (form.entry) message.choreops_entry_id = form.entry;
    if (await this.call(ctx, message)) {
      const rest = __spreadValues({}, this.state.childForms);
      delete rest[childId];
      this.set({ childForms: rest, message: fill(ctx.strings.rwConnected, { name: child.name }) });
      this.changed();
    }
  }
};

// src/panel-rewards-view.ts
function esc5(value) {
  return escapeHtml(value);
}
function options2(values, selected, first) {
  const head = first === void 0 ? "" : `<option value="">${esc5(first)}</option>`;
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return head + all.map((value) => `<option value="${esc5(value)}"${value === selected ? " selected" : ""}>${esc5(value)}</option>`).join("");
}
function instanceOf(page2, id) {
  var _a6;
  return (_a6 = page2.instances.find((one) => one.id === id)) != null ? _a6 : page2.instances.length === 1 ? page2.instances[0] : void 0;
}
function status3(state) {
  const message = state.message ? `<p class="ok" role="status">${esc5(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc5(state.error)}</pre>` : "";
  return message + error;
}
function how3(strings, page2) {
  const choreops = page2.installed ? `<li>${esc5(strings.rwHowChoreops)}</li>` : "";
  return `<section class="block">
      <h2>${esc5(strings.rwHowTitle)}</h2>
      <ol class="list"><li>${esc5(strings.rwHowTask)}</li><li>${esc5(strings.rwHowReward)}</li>${choreops}</ol>
      ${page2.installed ? "" : `<p class="hint small">${esc5(strings.rwNoChoreops)}</p>`}
    </section>`;
}
function itemRow3(item3, view, state) {
  const { strings } = view;
  const id = ` data-privilege="${esc5(item3.privilege)}"`;
  const booked = item3.choreopsReward ? `${item3.choreopsReward}${item3.cost ? ` (${strings.rwCost}: ${item3.cost})` : ""}` : strings.none;
  const confirm = state.confirmDelete === item3.privilege ? `<tr><td colspan="4"><div class="confirm" role="alertdialog">${esc5(
    fill(strings.rwDeleteConfirm, { name: item3.privilege })
  )} <button class="danger" data-action="r-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc5(
    strings.rwDelete
  )}</button> <button class="plain small" data-action="r-cancel">${esc5(strings.rwCancel)}</button></div></td></tr>` : "";
  return `<tr>
      <td><strong>${esc5(item3.privilege)}</strong>${item3.device ? `<div class="muted small">${esc5(strings.rwDevice)}: ${esc5(item3.device)}</div>` : ""}</td>
      <td>${item3.exercises.length ? esc5(fill(strings.rwUsedBy, { names: item3.exercises.join(", ") })) : `<span class="error small">${esc5(strings.rwUnused)}</span>`}</td>
      <td>${esc5(booked)}</td>
      <td class="actions"><button class="plain small" data-action="r-edit"${id}>${esc5(strings.rwEdit)}</button><button class="plain small" data-action="r-delete"${id}>${esc5(
    strings.rwDelete
  )}</button></td>
    </tr>${confirm}`;
}
function choreopsChoice(form, page2, strings) {
  var _a6;
  if (!page2.installed) return "";
  if (!page2.instances.length) return `<p class="hint small">${esc5(strings.rwChoreopsEmpty)}</p>`;
  const instance = instanceOf(page2, form.choreopsEntry);
  const pickInstance = page2.instances.length > 1 ? `<label>${esc5(strings.rwInstance)}<select data-reward="choreopsEntry">${page2.instances.map((one) => `<option value="${esc5(one.id)}"${one.id === (instance == null ? void 0 : instance.id) ? " selected" : ""}>${esc5(one.title)}</option>`).join("")}</select></label>` : "";
  const empty = instance && !instance.rewards.length ? `<p class="hint small">${esc5(strings.rwChoreopsEmpty)}</p>` : "";
  return `<div class="toolbar">${pickInstance}
      <label>${esc5(strings.rwChoreops)}<select data-reward="choreopsReward">${options2(
    (_a6 = instance == null ? void 0 : instance.rewards) != null ? _a6 : [],
    form.choreopsReward,
    strings.rwChoreopsNone
  )}</select></label>
      <label>${esc5(strings.rwCost)}<input type="text" inputmode="decimal" data-reward="cost" value="${esc5(form.cost)}" style="min-width:80px"></label>
    </div>
    <p class="hint small">${esc5(strings.rwCostHint)}</p>${empty}`;
}
function editor4(view, state) {
  const form = state.form;
  if (!form) return "";
  const { strings, resolution } = view;
  const name = form.existing ? `<p><strong>${esc5(form.privilege)}</strong></p>` : `<label>${esc5(strings.rwName)}<input type="text" maxlength="80" data-reward="privilege" value="${esc5(form.privilege)}"></label>`;
  return `<div class="set-editor">
      <h3>${esc5(form.existing ? strings.rwEdit : strings.rwNew)}</h3>
      <div class="toolbar">${name}</div>
      ${form.existing ? "" : `<p class="hint small">${esc5(strings.rwNameHint)}</p>`}
      ${choreopsChoice(form, resolution.rewardPage, strings)}
      <div class="exchange-row">
        <button data-action="r-save"${state.busy ? " disabled" : ""}>${esc5(strings.rwSave)}</button>
        <button class="plain small" data-action="r-cancel">${esc5(strings.rwCancel)}</button>
      </div>
    </div>`;
}
function childrenBlock(view, state) {
  const { strings } = view;
  const page2 = view.resolution.rewardPage;
  if (!page2.installed || !page2.children.length) return "";
  if (!page2.instances.length) {
    return `<section class="block" id="rw-children" tabindex="-1"><h2>${esc5(strings.rwChildrenTitle)}</h2><p class="hint">${esc5(strings.rwChoreopsEmpty)}</p></section>`;
  }
  const rows = page2.children.map((child) => {
    var _a6;
    const form = childForm(state, page2, child);
    const instance = instanceOf(page2, form.entry);
    const id = ` data-child="${esc5(child.childId)}"`;
    const pickInstance = page2.instances.length > 1 ? `<select data-reward="child-entry"${id}>${page2.instances.map((one) => `<option value="${esc5(one.id)}"${one.id === (instance == null ? void 0 : instance.id) ? " selected" : ""}>${esc5(one.title)}</option>`).join("")}</select> ` : "";
    return `<tr>
        <td><strong>${esc5(child.name)}</strong>${child.user ? "" : ` <span class="chip">${esc5(strings.rwNotConnected)}</span>`}</td>
        <td>${pickInstance}<select data-reward="child-user"${id} aria-label="${esc5(strings.rwUser)}">${options2(
      (_a6 = instance == null ? void 0 : instance.users) != null ? _a6 : [],
      form.user,
      strings.rwNotConnected
    )}</select></td>
        <td class="actions"><button class="plain small" data-action="r-connect"${id}${state.busy ? " disabled" : ""}>${esc5(
      strings.rwConnect
    )}</button></td>
      </tr>`;
  }).join("");
  return `<section class="block" id="rw-children" tabindex="-1">
      <h2>${esc5(strings.rwChildrenTitle)}</h2>
      <p class="hint">${esc5(strings.rwChildrenHint)}</p>
      <div class="scroll"><table>
        <thead><tr><th>${esc5(strings.child)}</th><th>${esc5(strings.rwUser)}</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>`;
}
function missing(page2, strings) {
  if (!page2.installed || !page2.instances.length) return "";
  const names2 = page2.children.filter((child) => page2.bookingChildren.includes(child.childId) && !child.user).map((child) => child.name);
  if (!names2.length) return "";
  return `<div class="error small" role="status">${esc5(fill(strings.rwMissingChild, { name: names2.join(", ") }))}
      <button class="plain small" data-action="r-goto-children">${esc5(strings.rwGotoChildren)}</button></div>`;
}
function renderRewardPage(view) {
  var _a6;
  const { strings, resolution } = view;
  const state = (_a6 = view.rewards) != null ? _a6 : emptyRewards();
  const page2 = resolution.rewardPage;
  const table = page2.items.length ? `<div class="scroll"><table>
        <thead><tr><th>${esc5(strings.rwName)}</th><th>${esc5(strings.tabExercises)}</th>
          <th>${esc5(strings.rwChoreops)}</th><th></th></tr></thead>
        <tbody>${page2.items.map((item3) => itemRow3(item3, view, state)).join("")}</tbody>
      </table></div>` : `<p class="muted">${esc5(strings.rwNone)}</p>`;
  const create = state.form ? "" : `<div class="exchange-row"><button data-action="r-new">${esc5(strings.rwNew)}</button></div>`;
  return `${how3(strings, page2)}
    <section class="block reward-list">
      <h2>${esc5(strings.rwListTitle)}</h2>
      ${status3(state)}${missing(page2, strings)}${table}${create}${editor4(view, state)}
    </section>
    ${childrenBlock(view, state)}
    <details class="block"><summary>${esc5(strings.rwDetails)}</summary>
      <p class="hint small">${esc5(strings.rwDetailsHint)}</p>
      ${renderRules(resolution.rules, view)}${renderRewards(resolution.rewards, view)}
      ${renderLinks(resolution.choreopsLinks, view)}${renderChoreOpsRewards(resolution.choreopsRewards, view)}
    </details>`;
}

// src/panel-reset.ts
var CMD_RESET_VALUES = "lerntausch/reset_values";
function emptyReset() {
  return { childId: "", subject: "", typed: "", busy: false };
}
function subjectsOf(resolution, childId) {
  var _a6;
  const child = resolution.exercisePage.children.find((one) => one.id === childId);
  return [...new Set(((_a6 = child == null ? void 0 : child.runs) != null ? _a6 : []).map((run2) => {
    var _a7;
    return (_a7 = run2.subject) != null ? _a7 : "";
  }).filter((one) => one !== ""))].sort();
}
function roundsOf(resolution, childId, subject) {
  var _a6;
  const child = resolution.exercisePage.children.find((one) => one.id === childId);
  return ((_a6 = child == null ? void 0 : child.runs) != null ? _a6 : []).filter((run2) => run2.subject === subject).length;
}
var INVISIBLE_CHARS = /[\u200B\u200C\u200D\u200E\u200F]/g;
function namesChild(typed, name) {
  const clean = (value) => value.replace(INVISIBLE_CHARS, "").trim();
  return clean(typed).toLocaleLowerCase() === clean(name).toLocaleLowerCase() && clean(name) !== "";
}
var ResetEditor = class {
  constructor(render, changed) {
    this.render = render;
    this.changed = changed;
    this.state = emptyReset();
  }
  set(patch) {
    this.state = __spreadValues(__spreadValues({}, this.state), patch);
    this.render();
  }
  /** Leave the page: a question left open is dropped. */
  leave() {
    this.state = __spreadProps(__spreadValues({}, emptyReset()), { childId: this.state.childId });
  }
  /** A button of the page. */
  action(action, ctx) {
    if (action === "v-subject") this.set({ ask: "subject", typed: "", message: void 0, error: void 0 });
    else if (action === "v-child") this.set({ ask: "child", typed: "", message: void 0, error: void 0 });
    else if (action === "v-cancel") this.set({ ask: void 0, typed: "" });
    else if (action === "v-yes") void this.confirm(ctx);
  }
  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field, target2, typing) {
    var _a6;
    const value = String((_a6 = target2.value) != null ? _a6 : "");
    if (field === "typed") {
      this.state = __spreadProps(__spreadValues({}, this.state), { typed: value });
      return;
    }
    if (typing) return;
    if (field === "child") this.set({ childId: value, subject: "", ask: void 0, typed: "" });
    else if (field === "subject") this.set({ subject: value, ask: void 0 });
  }
  async confirm(ctx) {
    var _a6;
    const { childId, subject, ask, typed } = this.state;
    const child = ctx.resolution.exercisePage.children.find((one) => one.id === childId);
    if (!ctx.hass || !child || this.state.busy) return;
    if (ask === "child" && !namesChild(typed, child.name)) {
      return this.set({ error: fill(ctx.strings.resetAllMismatch, { name: child.name }) });
    }
    if (ask === "subject" && !subject) return;
    const message = ask === "subject" ? { type: CMD_RESET_VALUES, scope: "subject", child_id: childId, subject } : { type: CMD_RESET_VALUES, scope: "child", child_id: childId };
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: void 0, error: void 0 });
    try {
      const answer = await ctx.hass.callWS(message);
      const values = { name: child.name, count: (_a6 = answer == null ? void 0 : answer.removed) != null ? _a6 : 0, subject: subjectLabel2(subject, ctx.language) };
      const done = ask === "subject" ? ctx.strings.resetSubjectDone : ctx.strings.resetAllDone;
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, ask: void 0, typed: "", subject: "" });
      this.set({ message: fill(done, values) });
      this.changed();
    } catch (error) {
      this.set({ busy: false, error: errorMessage(error) });
    }
  }
};

// src/panel-reset-view.ts
function esc6(value) {
  return escapeHtml(value);
}
function renderResetPage(view) {
  var _a6;
  const { strings, resolution } = view;
  const state = (_a6 = view.reset) != null ? _a6 : emptyReset();
  const children = resolution.exercisePage.children;
  const child = children.find((one) => one.id === state.childId);
  const message = state.message ? `<p class="ok" role="status">${esc6(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc6(state.error)}</pre>` : "";
  const options3 = children.map((one) => `<option value="${esc6(one.id)}"${one.id === state.childId ? " selected" : ""}>${esc6(one.name)}</option>`).join("");
  const picker = children.length ? `<label>${esc6(strings.resetChild)}
        <select data-reset="child"><option value="">${esc6(strings.resetPickChild)}</option>${options3}</select></label>` : `<p class="muted">${esc6(strings.resetNoChildren)}</p>`;
  return `<section class="block">
      <h2>${esc6(strings.resetTitle)}</h2>
      <p class="hint">${esc6(strings.resetHint)}</p>
      ${message}${error}${picker}
    </section>${child ? renderChild(view, state, child.name) : ""}
    <p><button class="plain" data-action="tab" data-tab="overview">${esc6(strings.resetBack)}</button></p>`;
}
function renderChild(view, state, name) {
  return renderSubject(view, state, name) + renderAll(view, state, name);
}
function confirmBox(text6, strings, yes, extra, ready, busy) {
  return `<div class="confirm" role="alertdialog"><span>${esc6(text6)}</span>${extra}
      <span class="buttons">
        <button class="danger small" data-action="${yes}"${!busy ? "" : " disabled"}>${esc6(strings.resetYes)}</button>
        <button class="plain small" data-action="v-cancel">${esc6(strings.resetCancel)}</button>
      </span></div>`;
}
function renderSubject(view, state, name) {
  const { strings, resolution } = view;
  const subjects = subjectsOf(resolution, state.childId);
  const options3 = subjects.map(
    (one) => `<option value="${esc6(one)}"${one === state.subject ? " selected" : ""}>${esc6(
      subjectLabel2(one, view.language, view.labels)
    )}</option>`
  ).join("");
  const body = subjects.length ? `<label>${esc6(strings.resetSubject)}
        <select data-reset="subject"><option value="">${esc6(strings.resetPickSubject)}</option>${options3}</select></label>
       <button data-action="v-subject"${state.subject && !state.busy ? "" : " disabled"}>${esc6(strings.resetSubjectButton)}</button>` : `<p class="muted">${esc6(strings.resetNoSubjects)}</p>`;
  const ask = state.ask === "subject" && state.subject ? confirmBox(
    fill(strings.resetSubjectConfirm, {
      name,
      subject: subjectLabel2(state.subject, view.language, view.labels),
      count: roundsOf(resolution, state.childId, state.subject)
    }),
    strings,
    "v-yes",
    "",
    true,
    state.busy
  ) : "";
  return `<section class="block">
      <h2>${esc6(strings.resetSubjectTitle)}</h2>
      <p class="hint">${esc6(strings.resetSubjectText)}</p>${body}${ask}
    </section>`;
}
function renderAll(view, state, name) {
  const { strings } = view;
  const field = `<label>${esc6(strings.resetAllTyped)}
      <input type="text" data-reset="typed" value="${esc6(state.typed)}" autocomplete="off"></label>`;
  const ask = state.ask === "child" ? confirmBox(fill(strings.resetAllConfirm, { name }), strings, "v-yes", field, true, state.busy) : "";
  return `<section class="block">
      <h2>${esc6(strings.resetAllTitle)}</h2>
      <p class="hint">${esc6(strings.resetAllText)}</p>
      <button class="danger" data-action="v-child"${state.busy ? " disabled" : ""}>${esc6(strings.resetAllButton)}</button>${ask}
    </section>`;
}

// src/panel-style-mobile.ts
var PANEL_STYLE_MOBILE = `
  /* The top bar where Home Assistant shows no sidebar (v1.4.0): the menu, the
     way back and the name of the page stay in view while the page scrolls. */
  .bar { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 4px; margin: -16px -16px 0; padding: 4px 8px; background: var(--app-header-background-color, var(--lt-primary)); color: var(--app-header-text-color, var(--lt-on-primary)); }
  .bar h1 { flex: 1 1 auto; min-width: 0; padding: 0 4px; font-size: 1.15rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bar h1 .muted { color: inherit; opacity: 0.8; font-weight: 400; }
  .bar button { flex: none; display: grid; place-items: center; width: 48px; height: 48px; padding: 0; background: transparent; border-color: transparent; border-radius: 50%; color: inherit; }
  .bar button:focus-visible { outline-color: currentColor; }
  .bar svg { width: 24px; height: 24px; fill: currentColor; }
  /* The last visible tab fades: the row goes on. */
  .with-bar .tabs { scrollbar-width: none; padding-right: 32px; -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 32px), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 32px), transparent); }
  .with-bar .set-editor { scroll-margin-top: 64px; }

  @media (max-width: 720px) {
    .panel { padding: 10px; gap: var(--lt-gap-small); }
    .bar { margin: -10px -10px 0; }
    h1 { font-size: 1.2rem; }
    .block { padding: 12px; }
    .tabpanel { display: flex; flex-direction: column; gap: var(--lt-gap-small); min-width: 0; }
    .tabs { margin: 0 -10px; padding: 0 32px 0 10px; scrollbar-width: none; }
    .tabs::-webkit-scrollbar { display: none; }

    /* Two fields side by side, a tick on a line of its own. */
    .toolbar { gap: 10px; }
    .toolbar label { flex: 1 1 calc(50% - 10px); min-width: 130px; }
    .toolbar label.check { flex: 1 1 100%; }
    .toolbar input[type="date"], .toolbar input[type="number"], .toolbar input[inputmode="numeric"] { width: 100%; }
    .tiles { grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); }
    input[type="file"] { width: 100%; min-width: 0; }

    /* The buttons share the row and wrap; a long name wraps inside its button. */
    button { max-width: 100%; overflow-wrap: anywhere; }
    .exchange-row > button, .confirm button, .bulk > button { flex: 1 1 auto; }
    .exchange-row > button.plain { border-color: var(--lt-border); }
    .confirm .buttons { flex: 1 1 100%; flex-wrap: wrap; }
    .bulk > select { flex: 1 1 100%; }
    .bulk > .muted { flex: 1 1 100%; }
    .pager .buttons { flex: 1 1 100%; justify-content: space-between; }

    .pick-row { flex-wrap: wrap; }
    .pick-row .pick-text { flex: 1 1 60%; }
    .pick-row .muted { flex: 1 1 100%; text-align: left; }

    /* A row is a card. */
    table, tbody, tr, td { display: block; width: auto; }
    table { font-size: 0.92rem; }
    thead { display: none; }
    tbody { display: flex; flex-direction: column; gap: 10px; }
    tbody tr { border: 1px solid var(--lt-border); border-radius: var(--lt-radius-small); padding: 8px 12px; overflow: hidden; }
    tbody tr td, tbody tr:nth-of-type(even) td, tbody tr:hover td { background: transparent; }
    td, tr:last-child td { border-bottom: none; padding: 5px 0; overflow-wrap: anywhere; }
    td:first-child { font-size: 1rem; }
    td:empty { display: none; }
    td[data-label]:not(:first-child)::before { content: attr(data-label); display: block; color: var(--lt-text-muted); font-size: 0.78rem; }
    td.pick, td.number, td.center { display: flex; align-items: center; justify-content: space-between; gap: 12px; width: auto; text-align: left; }
    td.pick[data-label]:not(:first-child)::before, td.number[data-label]:not(:first-child)::before, td.center[data-label]:not(:first-child)::before { font-size: 0.88rem; }
    td.actions { display: flex; flex-wrap: wrap; gap: 8px; white-space: normal; }
    .tag-actions button, td.actions button { flex: 1 1 auto; }
    td.actions button + button { margin-left: 0; }
    td.actions::before { display: none !important; }

    /* The list of the tasks: the tick beside the question. */
    table.tasks tbody tr { display: grid; grid-template-columns: 38px minmax(0, 1fr); }
    table.tasks tbody td { grid-column: 2; }
    table.tasks tbody td[data-label]::before { display: none; }
    table.tasks tbody td.pick { grid-column: 1; grid-row: 1; align-items: flex-start; }
    table.tasks tbody td.actions, table.tasks tbody td[colspan] { grid-column: 1 / -1; }
    table.tasks tbody tr.group { display: block; border: none; padding: 6px 0 0; }
    table.tasks tbody tr.group td { background: transparent; padding: 0; }
    tbody tr.preview-row { border-color: var(--lt-primary); }
    tbody tr.preview-row td, tbody tr.preview-row:hover td { border-left: none; padding: 4px 0; }
  }

  /* A screen that is touched: the tick and the buttons get their full size
     back, so a finger does not aim at a 20px box. 16px in a field keeps the
     iPhone from zooming into the page when the field is tapped. */
  @media (pointer: coarse) {
    input[type="checkbox"] { width: 26px; min-width: 26px; height: 26px; min-height: 26px; }
    label.check, label.check.small { min-height: var(--lt-touch); }
    td button, button.small, .pager button, .tabs button, .head button[data-action="reload"] { min-height: var(--lt-touch); }
    input:not([type="checkbox"]), select, textarea { min-height: var(--lt-touch); font-size: 16px; }
    .toolbar input:not([type="checkbox"]), .toolbar select { font-size: 16px; }
    details summary { min-height: var(--lt-touch); }
  }
`;

// src/panel-style.ts
var PANEL_STYLE = `
  :host {
    /* The colours of the Home Assistant theme -- the same tokens the cards use. */
    --lt-primary: var(--primary-color, #03a9f4);
    --lt-on-primary: var(--text-primary-color, #ffffff);
    --lt-text: var(--primary-text-color, #212121);
    --lt-text-muted: var(--secondary-text-color, #727272);
    --lt-surface: var(--card-background-color, #ffffff);
    --lt-surface-alt: var(--secondary-background-color, #f1f1f1);
    --lt-border: var(--divider-color, #e0e0e0);
    --lt-error: var(--error-color, #db4437);
    --lt-success: var(--success-color, #43a047);
    --lt-warning: var(--warning-color, #ffa726);
    --lt-accent: var(--accent-color, var(--lt-primary));

    /* The shape: one radius, one rhythm, one size of a tick. */
    --lt-radius: 16px;
    --lt-radius-small: 10px;
    --lt-gap: 14px;
    --lt-gap-small: 8px;
    --lt-touch: 44px;
    --lt-field: 36px;
    --lt-box: 20px;
    --lt-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
    --lt-tint: rgba(127, 127, 127, 0.07);
  }

  * { box-sizing: border-box; }

  .panel { max-width: 1120px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: var(--lt-gap); }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  /* Reload repeats a read that failed; it is a quiet secondary action, not the page's main button. */
  .head button[data-action="reload"] { min-height: 36px; padding: 6px 12px; background: transparent; border-color: var(--lt-border); color: var(--lt-text); font-weight: 500; }
  .head button[data-action="reload"]:hover:not(:disabled) { border-color: var(--lt-primary); color: var(--lt-primary); box-shadow: none; }

  /* The type: a heading per area, one readable size in the tables. */
  h1 { font-size: 1.4rem; font-weight: 700; margin: 0; }
  h2 { font-size: 1.15rem; font-weight: 600; margin: 0 0 6px; }
  /* A title with the button of its page; the button wraps below it on a phone. */
  .block-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 12px; margin-bottom: 8px; }
  .block-head h2 { margin: 0; }
  h3 { font-size: 1.02rem; font-weight: 600; margin: 0 0 6px; }
  .hint { color: var(--lt-text-muted); font-size: 0.92rem; margin: 0; }
  /* The way to the destructive reset page is kept quiet, but visible as a warning. */
  .head-links { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; }
  .head-links button[data-tab="reset"] { color: var(--lt-error); }
  .small { font-size: 0.8rem; }
  .muted { color: var(--lt-text-muted); }
  .count { color: var(--lt-text-muted); font-weight: 500; margin-left: 8px; font-variant-numeric: tabular-nums; }
  .list { margin: 0; padding-left: 20px; color: var(--lt-text-muted); font-size: 0.92rem; }
  .list li { margin-bottom: 6px; }
  ol.list li { margin-bottom: 6px; }
  .notes { margin: 8px 0 0; padding-left: 20px; color: var(--lt-text-muted); font-size: 0.9rem; }
  details.small { font-size: 0.85rem; }

  /* The blocks: a card per area, so the page has a shape of its own. */
  .block { background: var(--lt-surface); border: 1px solid var(--lt-border); border-radius: var(--lt-radius); padding: 14px 16px; box-shadow: var(--lt-shadow); }
  details.block summary { cursor: pointer; font-weight: 600; min-height: 32px; display: flex; align-items: center; }
  details.block { padding: 12px 16px; }
  details.block[open] summary { margin-bottom: 10px; }
  .scroll { overflow-x: auto; overscroll-behavior-x: contain; }

  /* The tables: even rows are tinted and the row under the pointer is
     highlighted -- a parent follows one line with the eye and does not need
     to hold the row above and below it. */
  table { width: 100%; border-collapse: collapse; font-size: 0.92rem; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--lt-border); vertical-align: middle; }
  th { color: var(--lt-text); font-weight: 600; }
  thead th { background: var(--lt-surface-alt); }
  tr:last-child td { border-bottom: none; }
  tbody tr:nth-of-type(even) td { background: var(--lt-tint); }
  tbody tr:hover td { background: var(--lt-surface-alt); }
  tbody tr.group td { background: var(--lt-surface-alt); color: var(--lt-text); font-weight: 700; padding: 10px 12px; }
  tr.inactive td { color: var(--lt-text-muted); }
  td.center, th.center { text-align: center; }
  /* The column of ticks and of the numbers: narrow, so the text keeps the page. */
  td.pick, th.pick { width: 40px; min-width: 40px; text-align: center; }
  td.number, th.number { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  td.actions { white-space: nowrap; }
  td.actions button + button { margin-left: 6px; }
  .thumb { display: block; max-width: 64px; max-height: 48px; border-radius: 4px; }

  /* The buttons: one shape, a quiet secondary, a loud destructive. */
  button { min-height: var(--lt-touch); min-width: var(--lt-touch); padding: 9px 15px; border-radius: var(--lt-radius-small); border: 1px solid var(--lt-primary); background: var(--lt-primary); color: var(--lt-on-primary); font: inherit; font-size: 0.92rem; font-weight: 600; cursor: pointer; transition: transform 120ms ease, box-shadow 120ms ease, background 120ms ease, color 120ms ease; }
  button:hover:not(:disabled) { box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16); }
  button:active:not(:disabled) { transform: scale(0.97); }
  button:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 2px; }
  button.plain { background: transparent; border-color: transparent; color: var(--lt-primary); }
  /* A small plain button keeps an outline: without one a row of them reads as running text. */
  button.plain.small { border-color: var(--lt-border); background: var(--lt-surface); }
  button.plain.small[data-action$="delete"] { color: var(--lt-error); }
  button.plain:hover:not(:disabled) { background: var(--lt-tint); color: var(--lt-text); }
  button.danger { background: var(--lt-error); border-color: var(--lt-error); color: var(--lt-on-primary); }
  button.danger:hover:not(:disabled) { box-shadow: 0 4px 14px rgba(0, 0, 0, 0.26); }
  button:disabled { opacity: 0.5; cursor: default; }
  /* In a table a button is a label, not a block: the row stays one line. */
  td button { min-height: 30px; padding: 4px 10px; font-size: 0.85rem; }
  button.small { min-height: 30px; padding: 4px 10px; font-size: 0.85rem; }
  a.settings { color: var(--lt-primary); text-decoration: underline; padding: 3px 8px; border-radius: 8px; }
  a.settings:hover { background: var(--lt-tint); }

  /* The tick box: 20px, an outline when off, filled in the theme's colour
     when on. It is a box and never a field, so the wide input of the
     toolbar never reaches it again. */
  label.check { display: inline-flex; align-items: center; gap: 8px; min-height: 30px; }
  label.check.small { min-height: 26px; }
  input[type="checkbox"] { width: var(--lt-box); min-width: var(--lt-box); height: var(--lt-box); min-height: var(--lt-box); appearance: none; -webkit-appearance: none; display: inline-block; vertical-align: middle; margin: 2px 0; padding: 0; border: 1.5px solid var(--lt-text-muted); border-radius: 5px; background: var(--lt-surface); color: var(--lt-text); transition: background 120ms ease, border-color 120ms ease; }
  input[type="checkbox"]:hover { border-color: var(--lt-primary); }
  input[type="checkbox"]:checked { background: var(--lt-primary); border-color: var(--lt-primary); }
  input[type="checkbox"]:disabled { opacity: 0.5; cursor: default; }
  input[type="checkbox"]:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 2px; }

  /* The fields: text, dates, numbers, selects. A checkbox is not one of
     them -- the rules below name it out on purpose. */
  input:not([type="checkbox"]), select, textarea { min-height: var(--lt-field); padding: 6px 10px; border-radius: var(--lt-radius-small); border: 1px solid var(--lt-border); background: var(--lt-surface); color: var(--lt-text); font: inherit; font-size: 0.92rem; }
  input:not([type="checkbox"]):focus-visible, select:focus-visible, textarea:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 1px; }
  input[type="file"] { min-height: 30px; min-width: 150px; }
  details summary { cursor: pointer; font-weight: 600; display: flex; align-items: center; gap: 10px; list-style: none; }
  details summary::-webkit-details-marker { display: none; }
  /* A fold shows that it opens: an arrow that turns. */
  details summary::before { content: ""; flex: none; width: 7px; height: 7px; margin: 0 3px; border: solid var(--lt-text-muted); border-width: 0 2px 2px 0; transform: rotate(-45deg); transition: transform 120ms ease; }
  details[open] > summary::before { transform: rotate(45deg); }

  /* The toolbar: the label above its field, every field of the same height,
     a number as narrow as it is -- so the fields line up and the row can be
     read left to right. */
  .toolbar { display: flex; flex-wrap: wrap; gap: 10px 12px; align-items: flex-end; }
  .toolbar label { display: flex; flex-direction: column; flex: 1 1 170px; min-width: 150px; gap: 4px; font-size: 0.82rem; color: var(--lt-text-muted); }
  .toolbar label strong { color: var(--lt-text); font-weight: 600; }
  .toolbar label.check { flex: 0 0 auto; min-width: 0; flex-direction: row; align-items: center; min-height: 30px; }
  .toolbar input:not([type="checkbox"]), .toolbar select { width: 100%; min-width: 0; }
  .toolbar input[type="date"] { width: 130px; }
  .toolbar input[type="number"], .toolbar input[inputmode="numeric"] { width: 90px; }

  /* The rows of buttons and fields that belong together. */
  .exchange-row { display: flex; flex-wrap: wrap; gap: var(--lt-gap-small); align-items: center; }
  .exchange-text, .file { display: flex; flex-direction: column; gap: 4px; font-size: 0.82rem; color: var(--lt-text-muted); }
  .exchange-text textarea { width: 100%; font-family: var(--code-font-family, monospace); font-size: 0.85rem; }
  .bulk { gap: var(--lt-gap-small); padding: 8px 12px; margin-bottom: 10px; border-radius: var(--lt-radius); background: var(--lt-surface-alt); }
  .bulk select { min-width: 150px; }

  /* The task page: the sets above the table, the picker, the pager. */
  .set-editor h4 { margin: 6px 0 0; font-size: 0.98rem; }
  /* The two ways to take tasks: one of them is pressed. */
  .ways { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: var(--lt-gap-small); }
  .ways button { display: flex; flex-direction: column; align-items: flex-start; gap: 2px; padding: 10px 14px; text-align: left; font-weight: 400; background: var(--lt-surface); color: var(--lt-text); border: 1.5px solid var(--lt-border); }
  .ways button[aria-pressed="true"] { border-color: var(--lt-primary); box-shadow: inset 0 -3px 0 var(--lt-primary); }
  /* The tasks to choose from: one line each, what they are on the right. */
  .pick { border: 1px solid var(--lt-border); border-radius: var(--lt-radius-small); background: var(--lt-surface); overflow: hidden; }
  .pick-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; padding: 8px 14px; border-bottom: 1px solid var(--lt-border); }
  .pick-list { max-height: 380px; overflow-y: auto; }
  .pick-row { display: flex; align-items: center; gap: 4px 12px; margin: 0; padding: 7px 14px; border-top: 1px solid var(--lt-border); }
  .pick-row:first-child { border-top: none; }
  label.pick-row { cursor: pointer; }
  label.pick-row:hover { background: var(--lt-tint); }
  .pick-row input { flex: none; }
  .pick-text { flex: 1 1 auto; min-width: 0; overflow-wrap: anywhere; }
  .pick-row .muted { flex: 0 1 auto; text-align: right; }
  .pick-ok { margin: 0; padding: 8px 12px; border-radius: var(--lt-radius-small); background: rgba(67, 160, 71, 0.14); }
  .set-editor p.notice { margin: 0; }
  .pager { display: flex; align-items: center; gap: var(--lt-gap); flex-wrap: wrap; margin-top: 12px; }
  .pager .buttons { display: flex; gap: var(--lt-gap-small); align-items: center; }
  .pager button { min-height: 36px; }
  .task-exchange { display: flex; flex-direction: column; gap: var(--lt-gap-small); }
  /* The sets of the task page and the list of the rewards page share the
     layout -- but not the class: the panel renders the sets block on its own
     and finds it by its class, so a second block with the same name would
     take the place of the wrong one. */
  .people { display: flex; flex-direction: column; align-items: stretch; gap: var(--lt-gap-small); }
  .people .block-head { margin-bottom: 0; }
  .people .ok { align-self: flex-start; }
  .people-foot { margin-top: 10px; }
  .task-sets, .reward-list { display: flex; flex-direction: column; gap: var(--lt-gap-small); }

  /* The preview of a task: the card as the child sees it, with the title above it. */
  .task-preview { display: flex; flex-direction: column; gap: var(--lt-gap-small); margin-bottom: var(--lt-gap-small); }
  .preview-head { display: flex; justify-content: space-between; align-items: center; }
  .preview-parent-title { font-weight: 600; }
  .preview-card { max-width: 420px; padding: 16px; border-radius: 12px; border: 1px solid var(--divider-color, #ddd); display: flex; flex-direction: column; gap: 10px; }
  .preview-image { max-width: 100%; border-radius: 8px; }
  .preview-question { font-size: 1.2em; font-weight: 600; }
  .preview-solution { color: var(--secondary-text-color, #666); font-style: italic; }
  .preview-answer { display: flex; flex-wrap: wrap; gap: 8px; }
  .preview-answer input { flex: 1 1 140px; min-width: 0; }
  .preview-options { display: flex; flex-direction: column; gap: 8px; }
  .preview-option { display: flex; align-items: center; gap: 12px; min-height: var(--lt-touch); padding: 6px 12px; border: 1px solid var(--lt-border); border-radius: var(--lt-radius-small); background: var(--lt-surface); overflow-wrap: anywhere; }
  .preview-option .key { display: grid; place-items: center; flex: none; width: 28px; height: 28px; border-radius: 50%; background: var(--lt-primary); color: var(--lt-on-primary); font-weight: 700; font-size: 0.85rem; }
  .preview-body { display: flex; flex-wrap: wrap; gap: var(--lt-gap); align-items: flex-start; }
  .preview-body .preview-card { flex: 1 1 280px; background: var(--lt-surface-alt); }
  .preview-parent { flex: 1 1 240px; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .preview-parent dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 4px 12px; margin: 0; overflow-wrap: anywhere; }
  .preview-parent dt { color: var(--lt-text-muted); }
  .preview-parent dd { margin: 0; }
  tbody tr.preview-row td, tbody tr.preview-row:hover td { background: var(--lt-surface); border-left: 3px solid var(--lt-primary); padding: 12px 14px; }

  /* The list of the tasks: what the task is, in one readable cell. */
  .task-title { font-weight: 600; overflow-wrap: anywhere; }
  .task-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 8px; margin-top: 2px; color: var(--lt-text-muted); font-size: 0.82rem; }
  .task-line { display: flex; gap: 10px; align-items: flex-start; }
  .task-line .thumb { flex: none; }
  .task-preview p { margin: 0; }
  .hint + .scroll, .scroll + .exchange-row { margin-top: 10px; }
  a.settings { margin-left: -8px; }
  .notice { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; margin: 10px 0 0; padding: 8px 12px; border-radius: var(--lt-radius-small); background: rgba(255, 167, 38, 0.14); }
  .tag-actions { display: flex; flex-wrap: wrap; gap: 8px; }
  details.filters { margin: 10px 0; }
  details.filters .toolbar { margin-top: 10px; }
  .preview-tip { align-self: flex-start; }

  /* The form that is being filled in: the card says "you are editing this". */
  .set-editor { display: flex; flex-direction: column; gap: 10px; padding: 14px 16px; border: 1.5px solid var(--lt-primary); border-radius: var(--lt-radius); background: var(--lt-surface-alt); }
  .set-editor h3 { color: var(--lt-text); }

  /* The question before something is deleted -- the only red card. */
  .confirm { display: flex; flex-wrap: wrap; gap: var(--lt-gap-small); align-items: center; padding: 10px 14px; margin: 8px 0; border-radius: var(--lt-radius); border: 1.5px solid var(--lt-error); background: var(--lt-surface-alt); }
  .confirm .buttons { display: flex; gap: var(--lt-gap-small); align-items: center; }

  /* What the last write did, in words. */
  .error { color: var(--lt-error); }
  pre.error { display: block; white-space: pre-wrap; margin: 0; padding: 8px 12px; border-radius: var(--lt-radius-small); background: rgba(219, 68, 55, 0.12); color: var(--lt-error); font-size: 0.85rem; }
  .ok { display: inline-block; margin: 0; padding: 4px 10px; border-radius: 8px; color: var(--lt-success); background: rgba(67, 160, 71, 0.14); font-weight: 600; }

  /* The state of a switch, so "On" and "Off" can be seen in a column. */
  .flag { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; }
  .flag.yes { color: var(--lt-success); background: rgba(67, 160, 71, 0.14); }
  .flag.no { color: var(--lt-text-muted); background: var(--lt-tint); }

  /* The tags of a task and the name of a set. */
  .chip { display: inline-block; padding: 2px 8px; margin: 2px 4px 2px 0; border-radius: 999px; background: var(--lt-surface-alt); color: var(--lt-text); font-size: 0.78rem; }
  .chip.off { opacity: 0.55; text-decoration: line-through; }

  /* The pages: the tab bar is the address of the page the parent is on. */
  .tabs { display: flex; flex-wrap: nowrap; gap: 2px 4px; align-items: center; border-bottom: 1px solid var(--lt-border); overflow-x: auto; scrollbar-width: thin; }
  .tabpanel:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 4px; border-radius: var(--lt-radius-small); }
  /* A tab never shrinks: the bar scrolls. A shrunk tab let its name run into the next one. */
  .tabs button { flex: 0 0 auto; white-space: nowrap; min-height: 40px; padding: 6px 14px; background: transparent; border: none; border-bottom: 3px solid transparent; border-radius: var(--lt-radius-small) var(--lt-radius-small) 0 0; color: var(--lt-text-muted); font-weight: 500; }
  .tabs button:hover { color: var(--lt-text); background: var(--lt-tint); }
  .tabs button[aria-selected="true"] { color: var(--lt-primary); border-bottom-color: var(--lt-primary); font-weight: 700; }
  .tabs button .count { font-size: 0.8rem; }

  /* The overview: one tile per area, the number of its entries on it. */
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }
  .tiles button { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 14px 16px; background: var(--lt-surface); color: var(--lt-text); border: 1px solid var(--lt-border); border-radius: var(--lt-radius); box-shadow: var(--lt-shadow); text-align: left; cursor: pointer; }
  .tiles button:hover { border-color: var(--lt-primary); box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16); }
  .tiles button span { display: block; font-size: 0.85rem; color: var(--lt-text-muted); }
  .tiles button .number { font-size: 1.5rem; font-weight: 700; color: var(--lt-primary); font-variant-numeric: tabular-nums; }

  /* The score of a child (AP87): the level and the points next to its name. */
  .score { display: inline-flex; align-items: center; gap: 6px; margin-left: 8px; }
  .score .level { padding: 2px 8px; border-radius: 999px; background: var(--lt-primary); color: var(--lt-on-primary); font-size: 0.75rem; font-weight: 700; }
  .score .points { color: var(--lt-text-muted); font-size: 0.8rem; font-variant-numeric: tabular-nums; }

  /* The form of the children: the "Jetzt verbinden" button leads here (v0.18.8).
     The block is the target of the jump, so it is focusable, and a jump that
     cannot scroll marks it instead -- a click with no answer looked broken. */
  #rw-children { scroll-margin-top: 12px; }
  #rw-children:focus { outline: none; }
  #rw-children.mark { animation: rw-jump 1.6s ease-out 1; border-color: var(--lt-accent); }
  @keyframes rw-jump {
    0%, 45% { box-shadow: 0 0 0 3px var(--lt-accent); }
    100% { box-shadow: var(--lt-shadow); }
  }

  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; }
    #rw-children.mark { animation: none; }
  }

  ${PANEL_STYLE_MOBILE}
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
function importMessage(entryId, text6, dryRun, setId) {
  const set = setId ? { set_id: setId } : {};
  return __spreadValues(__spreadValues({ type: CMD_IMPORT_TASKS, document: text6, dry_run: dryRun }, set), target(entryId));
}
function exportFile(answer, format) {
  var _a6;
  if (format === "csv") {
    return { name: "lerntausch-aufgaben.csv", content: (_a6 = answer.csv) != null ? _a6 : "", mime: "text/csv" };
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
  return errorMessage(error);
}
function renderExchange(state, strings) {
  const disabled = state.busy ? " disabled" : "";
  const message = state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : "";
  const skipped = state.skipped.length ? `<p class="muted">${escapeHtml(fill(strings.exchangeSkipped, { count: state.skipped.length }))}</p>
       <ul class="list">${state.skipped.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>` : "";
  return `<p class="hint">${escapeHtml(strings.exchangeHint)}</p>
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
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
var TaskExchange = class {
  constructor(render, imported, save = download) {
    this.render = render;
    this.imported = imported;
    this.save = save;
    this.state = emptyExchange();
  }
  /** The parent typed or picked a document; nothing renders while typing. */
  setText(text6, rerender = false) {
    this.state = __spreadProps(__spreadValues({}, this.state), { text: text6 });
    if (rerender) this.render();
  }
  /** The picked file could not be read: the block says so instead of staying silent. */
  setError(error) {
    this.state = __spreadProps(__spreadValues({}, this.state), { error: errorText(error) });
    this.render();
  }
  async exportTasks(hass, entryId, format, strings, setId) {
    var _a6;
    this._start();
    try {
      const answer = await hass.callWS(exportMessage(entryId, format, setId));
      const file = exportFile(answer, format);
      this.save(file.name, file.content, file.mime);
      const skipped = ((_a6 = answer.skipped) != null ? _a6 : []).map((item3) => `${item3.task_id}: ${item3.reason}`);
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, skipped, message: fill(strings.exportDone, { name: file.name }) });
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
function readExchangeFile(file, exchange) {
  void file.text().then((text6) => exchange.setText(text6, true)).catch((error) => exchange.setError(error));
}

// src/panel-tags.ts
var CMD_MANAGE_TAGS = "lerntausch/manage_tags";
function emptyTags() {
  return { target: "", busy: false };
}
function tagCounts(tasks) {
  var _a6;
  const counts2 = /* @__PURE__ */ new Map();
  for (const task of tasks) {
    for (const tag of task.ownTags) counts2.set(tag, ((_a6 = counts2.get(tag)) != null ? _a6 : 0) + 1);
  }
  return [...counts2.entries()].map(([tag, count3]) => ({ tag, count: count3 })).sort((a3, b3) => b3.count - a3.count || a3.tag.localeCompare(b3.tag));
}
function tagMessage(entryId, mode, tag, target2) {
  return __spreadValues(__spreadValues({
    type: CMD_MANAGE_TAGS,
    action: mode,
    tags: [tag]
  }, mode === "delete" ? {} : { target: target2 }), entryId ? { config_entry_id: entryId } : {});
}
function validTag(value) {
  return /^[\p{L}\p{N}_.-]{1,40}$/u.test(value);
}
function row(item3, state, strings) {
  const tag = escapeHtml(item3.tag);
  const open = state.tag === item3.tag && state.mode;
  const buttons = ["rename", "merge", "delete"].map((mode) => {
    const label = { rename: strings.tagRename, merge: strings.tagMerge, delete: strings.delete }[mode];
    return `<button class="plain small" data-action="t-open" data-mode="${mode}" data-tag="${tag}">${escapeHtml(label)}</button>`;
  }).join(" ");
  let form = "";
  if (open === "delete") {
    form = `<div class="confirm" role="alertdialog">${escapeHtml(
      fill(strings.tagDeleteConfirm, { tag: item3.tag, count: item3.count })
    )} <button class="danger" data-action="t-apply" data-tag="${tag}"${state.busy ? " disabled" : ""}>${escapeHtml(strings.delete)}</button>
      <button class="plain small" data-action="t-cancel">${escapeHtml(strings.setCancel)}</button></div>`;
  } else if (open) {
    const label = open === "rename" ? strings.tagNewName : strings.tagMergeInto;
    form = `<div class="confirm"><label>${escapeHtml(label)}
        <input type="text" data-tags="target" maxlength="40" value="${escapeHtml(state.target)}"></label>
      <button data-action="t-apply" data-tag="${tag}"${state.busy ? " disabled" : ""}>${escapeHtml(strings.tagApply)}</button>
      <button class="plain small" data-action="t-cancel">${escapeHtml(strings.setCancel)}</button></div>`;
  }
  return `<tr><td><span class="chip">${tag}</span></td><td class="number">${item3.count}</td>
    <td><div class="tag-actions">${buttons}</div>${form}</td></tr>`;
}
function renderTags(state, tasks, strings) {
  const counts2 = tagCounts(tasks);
  const message = state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : "";
  const body = counts2.length ? `<div class="scroll"><table><thead><tr><th>${escapeHtml(strings.topics)}</th>
        <th class="number">${escapeHtml(strings.tasks)}</th><th></th></tr></thead>
        <tbody>${counts2.map((item3) => row(item3, state, strings)).join("")}</tbody></table></div>` : `<p class="muted">${escapeHtml(strings.noTags)}</p>`;
  return `<p class="hint">${escapeHtml(strings.tagsHint)}</p>${message}${error}${body}`;
}
var TagManager = class {
  constructor(render, changed) {
    this.render = render;
    this.changed = changed;
    this.state = emptyTags();
  }
  /** The parent typed the new name; nothing renders while typing. */
  setTarget(value) {
    this.state = __spreadProps(__spreadValues({}, this.state), { target: value.trim() });
  }
  /** A button of the block was pressed (its action starts with ``t-``). */
  action(action, element, hass, entryId, strings) {
    var _a6;
    if (action === "t-cancel") {
      this.state = __spreadProps(__spreadValues({}, this.state), { tag: void 0, mode: void 0, target: "", error: void 0 });
    } else if (action === "t-open") {
      const mode = element.dataset.mode;
      const tag = (_a6 = element.dataset.tag) != null ? _a6 : "";
      this.state = __spreadProps(__spreadValues({}, this.state), { tag, mode, target: "", message: void 0, error: void 0 });
    } else if (action === "t-apply" && hass) {
      return void this._apply(hass, entryId, strings);
    }
    this.render();
  }
  async _apply(hass, entryId, strings) {
    const { tag, mode, target: target2 } = this.state;
    if (!tag || !mode) return;
    if (mode !== "delete" && !validTag(target2)) {
      this.state = __spreadProps(__spreadValues({}, this.state), { error: strings.tagInvalid });
      return this.render();
    }
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, error: void 0 });
    this.render();
    try {
      await hass.callWS(tagMessage(entryId, mode, tag, target2));
      const text6 = { rename: strings.tagRenamed, merge: strings.tagMerged, delete: strings.tagDeleted }[mode];
      this.state = __spreadProps(__spreadValues({}, emptyTags()), { message: fill(text6, { tag, target: target2 }) });
      this.render();
      this.changed();
      return;
    } catch (error) {
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, error: errorMessage(error) });
    }
    this.render();
  }
};

// src/panel-sets-model.ts
function ids(value) {
  if (!Array.isArray(value)) return [];
  return value.map((item3) => typeof item3 === "string" ? item3.trim() : "").filter((item3) => item3 !== "");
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
function emptyGenerate(language2 = "de") {
  const lang = GENERATOR_LANGUAGES.includes(language2) ? language2 : "en";
  return {
    form: { entity: "", subject: "math", grade: 3, count: 5, language: lang, prompt: "", kinds: [...NOTE_KINDS] },
    busy: false,
    dropped: [],
    problems: []
  };
}
function aiTaskEntities(hass) {
  var _a6;
  const states = (_a6 = hass == null ? void 0 : hass.states) != null ? _a6 : {};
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
  var _a6, _b2, _c, _d, _e, _f, _g, _h, _i;
  if (note.type === "cloze") {
    const text6 = (_a6 = note.text) != null ? _a6 : "";
    const gaps = [];
    const pattern = /\{\{c\d+::([^:}]+)/g;
    for (let match = pattern.exec(text6); match; match = pattern.exec(text6)) gaps.push(match[1]);
    const solution = gaps.join(", ");
    return { question: text6.replace(/\{\{c\d+::([^:}]+)(?:::[^}]*)?\}\}/g, "[\u2026]"), solution };
  }
  if (note.type === "choice") {
    const options3 = (_b2 = note.options) != null ? _b2 : [];
    return {
      question: `${(_c = note.question) != null ? _c : ""} (${options3.join(" / ")})`,
      solution: (_e = options3[(_d = note.correct) != null ? _d : -1]) != null ? _e : ""
    };
  }
  if (note.type === "number") return { question: (_f = note.question) != null ? _f : "", solution: String((_g = note.answer) != null ? _g : "") };
  return { question: (_h = note.question) != null ? _h : "", solution: ((_i = note.answers) != null ? _i : []).join(" | ") };
}
function kindOf(type, strings) {
  var _a6;
  if (type === "cloze") return strings.kindCloze;
  return kindLabel((_a6 = { number: "math", choice: "mc", text: "vocab" }[type]) != null ? _a6 : type, strings);
}
function option2(value, label, selected) {
  return `<option value="${escapeHtml(value)}"${value === selected ? " selected" : ""}>${escapeHtml(label)}</option>`;
}
function renderGenerate(state, strings, entities, language2, labels) {
  const { form } = state;
  const disabled = state.busy ? " disabled" : "";
  const entityOptions = option2("", strings.generateDefault, form.entity) + entities.map((id) => option2(id, id, form.entity)).join("");
  const subjects = GENERATOR_SUBJECTS.map(
    (key) => option2(key, subjectLabel2(key, language2, labels), form.subject)
  ).join("");
  const grades = Array.from(
    { length: 12 },
    (_2, i6) => option2(String(i6 + 1), fill(strings.gradeN, { grade: i6 + 1 }), String(form.grade))
  ).join("");
  const languages = GENERATOR_LANGUAGES.map(
    (code) => option2(code, languageLabel(code, language2), form.language)
  ).join("");
  const kinds = NOTE_KINDS.map(
    (kind) => `<label class="check"><input type="checkbox" data-gen="kind" value="${kind}"${form.kinds.includes(kind) ? " checked" : ""}> ${escapeHtml(kindOf(kind, strings))}</label>`
  ).join("");
  const missing2 = entities.length ? "" : `<p class="muted" role="note">${escapeHtml(strings.generateNoEntity)}</p>`;
  return `<p class="hint">${escapeHtml(strings.generateHint)}</p>${missing2}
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
  var _a6;
  const notes = (_a6 = state.document) == null ? void 0 : _a6.notes;
  if (!notes) return "";
  const problems = state.problems.length ? `<p class="muted">${escapeHtml(fill(strings.generateProblems, { count: state.problems.length }))}</p>
       <ul class="list">${state.problems.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>` : "";
  if (!notes.length) return `<p class="muted">${escapeHtml(strings.generateEmpty)}</p>${problems}`;
  const rows = notes.map((note) => {
    const { question, solution } = noteSummary(note);
    const kept2 = !state.dropped.includes(note.id);
    return `<tr>
        <td class="pick"><input type="checkbox" data-gen="pick" value="${escapeHtml(note.id)}"${kept2 ? " checked" : ""}></td>
        <td>${escapeHtml(question)}</td>
        <td>${escapeHtml(solution)}</td>
        <td>${escapeHtml(kindOf(note.type, strings))}</td>
      </tr>`;
  }).join("");
  const kept = notes.filter((note) => !state.dropped.includes(note.id)).length;
  return `<p><strong>${escapeHtml(fill(strings.generatePreview, { count: notes.length }))}</strong></p>
    <div class="scroll"><table>
      <thead><tr><th class="pick"></th><th>${escapeHtml(strings.question)}</th><th>${escapeHtml(strings.solution)}</th><th>${escapeHtml(strings.kind)}</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="exchange-row">
      <button data-action="gen-accept"${state.busy || !kept ? " disabled" : ""}>${escapeHtml(strings.generateAccept)} (${kept})</button>
      <button class="plain" data-action="gen-discard"${state.busy ? " disabled" : ""}>${escapeHtml(strings.generateDiscard)}</button>
    </div>
    ${problems}`;
}
var TaskGenerator = class {
  constructor(render, imported, language2) {
    this.render = render;
    this.imported = imported;
    this.state = emptyGenerate((language2 || "de").slice(0, 2));
  }
  /** A field of the form changed; only a checkbox re-renders (the counter of the button). */
  set(field, target2) {
    var _a6;
    const value = String((_a6 = target2.value) != null ? _a6 : "");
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
    var _a6;
    if (!this.state.form.kinds.length) return;
    this.state = __spreadProps(__spreadValues({}, this.state), { busy: true, message: void 0, error: void 0 });
    this.render();
    try {
      const answer = await hass.callWS(generateMessage(entryId, this.state.form));
      this.state = __spreadProps(__spreadValues({}, this.state), { busy: false, document: answer.document, problems: (_a6 = answer.problems) != null ? _a6 : [], dropped: [] });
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
      var _a6;
      return resolve(String((_a6 = reader.result) != null ? _a6 : ""));
    };
    reader.onerror = () => {
      var _a6;
      return reject((_a6 = reader.error) != null ? _a6 : new Error("read failed"));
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
    const text6 = haystack(task);
    if (!words.every((word) => text6.includes(word))) return false;
  }
  return true;
}
function groupKey(task, group) {
  if (group === "subject") return task.subject || NONE;
  if (group === "grade") return task.grade === void 0 ? NONE : String(task.grade);
  if (group === "kind") return task.kind || NONE;
  return "";
}
function compareKeys(a3, b3, group) {
  if (a3 === b3) return 0;
  if (a3 === NONE) return 1;
  if (b3 === NONE) return -1;
  if (group === "grade") return Number(a3) - Number(b3);
  return a3.localeCompare(b3);
}
function compareTasks(a3, b3) {
  var _a6, _b2;
  const ga = (_a6 = a3.grade) != null ? _a6 : Number.MAX_SAFE_INTEGER;
  const gb = (_b2 = b3.grade) != null ? _b2 : Number.MAX_SAFE_INTEGER;
  if (ga !== gb) return ga - gb;
  return (a3.question || a3.id).localeCompare(b3.question || b3.id, void 0, { numeric: true });
}
function taskOptions(tasks) {
  const subjects = /* @__PURE__ */ new Set();
  const grades = /* @__PURE__ */ new Set();
  const kinds = /* @__PURE__ */ new Set();
  const topics = /* @__PURE__ */ new Set();
  const langs = /* @__PURE__ */ new Set();
  let withoutSubject = false;
  let withoutGrade = false;
  let withoutLang = false;
  for (const task of tasks) {
    if (task.subject) subjects.add(task.subject);
    else withoutSubject = true;
    if (task.grade !== void 0) grades.add(task.grade);
    else withoutGrade = true;
    if (task.kind) kinds.add(task.kind);
    for (const tag of task.tags) topics.add(tag);
    if (task.lang) langs.add(task.lang);
    else withoutLang = true;
  }
  return {
    subjects: [...subjects].sort(),
    grades: [...grades].sort((a3, b3) => a3 - b3),
    kinds: [...kinds].sort(),
    topics: [...topics].sort(),
    langs: [...langs].sort(),
    withoutSubject,
    withoutGrade,
    withoutLang
  };
}
function queryTasks(tasks, query, offered) {
  var _a6, _b2;
  const words = query.search.toLowerCase().split(/\s+/).filter((word) => word !== "");
  const kept = tasks.filter((task) => matches(task, query, words, offered));
  const sorted = kept.map((task) => ({ task, key: groupKey(task, query.group) })).sort((a3, b3) => compareKeys(a3.key, b3.key, query.group) || compareTasks(a3.task, b3.task));
  const totals = /* @__PURE__ */ new Map();
  for (const { key } of sorted) totals.set(key, ((_a6 = totals.get(key)) != null ? _a6 : 0) + 1);
  const pageSize = Math.max(1, Math.floor(query.pageSize) || PAGE_SIZES[0]);
  const pages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const page2 = Math.min(Math.max(1, Math.floor(query.page) || 1), pages);
  const start = (page2 - 1) * pageSize;
  const slice = sorted.slice(start, start + pageSize);
  const groups = [];
  for (const { task, key } of slice) {
    const last = groups[groups.length - 1];
    if (last && last.key === key) last.rows.push(task);
    else groups.push({ key, total: (_b2 = totals.get(key)) != null ? _b2 : 0, rows: [task] });
  }
  return {
    total: tasks.length,
    matched: sorted.length,
    page: page2,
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
  var _a6, _b2;
  try {
    return (_b2 = (_a6 = globalThis.localStorage) == null ? void 0 : _a6.getItem(TARGET_KEY)) != null ? _b2 : "";
  } catch (e6) {
    return "";
  }
}
function storeTarget(value) {
  var _a6;
  try {
    (_a6 = globalThis.localStorage) == null ? void 0 : _a6.setItem(TARGET_KEY, value);
  } catch (e6) {
  }
}
function emptyManage() {
  return { selected: [], bulkSet: "", bulkChild: "", target: storedTarget(), busy: false };
}
function manageContext(view, hass, entryId) {
  const child = view.resolution.children.find((one) => one.id === view.taskQuery.child);
  const page2 = queryTasks(view.resolution.tasks, view.taskQuery, child ? new Set(child.taskIds) : void 0);
  return {
    hass,
    entryId,
    strings: view.strings,
    resolution: view.resolution,
    pageIds: page2.groups.reduce((all, group) => all.concat(group.rows.map((row2) => row2.id)), []),
    matchedIds: page2.matchedIds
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
    var _a6, _b2, _c, _d;
    if (field === "editor-name" !== (type === "input")) return;
    const value = String((_a6 = target2.value) != null ? _a6 : "");
    const checked = target2.checked === true;
    if (field === "select") {
      const id = (_b2 = target2.dataset.task) != null ? _b2 : "";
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
      const editor6 = __spreadValues({}, this.state.editor);
      if (field === "editor-name") editor6.name = value;
      else if (field === "editor-enabled") editor6.enabled = checked;
      else if (field === "editor-match") editor6.matchGrade = checked;
      this.state = __spreadProps(__spreadValues({}, this.state), { editor: editor6 });
    }
  }
  /** A button of the management was pressed (its action starts with ``m-``). */
  action(action, element, ctx) {
    var _a6, _b2, _c;
    const setId = (_a6 = element.dataset.set) != null ? _a6 : "";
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
      const fields = { child_id: (_b2 = element.dataset.child) != null ? _b2 : "", show_task_ids: [(_c = element.dataset.task) != null ? _c : ""] };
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
      const editor6 = this.state.editor;
      return void this._save(
        ctx,
        { set_id: editor6.setId, name: editor6.name, enabled: editor6.enabled, match_grade: editor6.matchGrade },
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
    var _a6;
    const ids2 = (_a6 = this.state.confirmDelete) != null ? _a6 : [];
    if (!ids2.length) return;
    const answer = await this._call(ctx, { type: CMD_DELETE_TASKS, task_ids: ids2 }, "results");
    if (!answer) return;
    const removed = Array.isArray(answer.rules_removed) ? answer.rules_removed.map(String) : [];
    const gone = new Set(ids2);
    const message = fill(ctx.strings.deleted, { count: ids2.length }) + (removed.length ? ` ${fill(ctx.strings.deletedRules, { rules: removed.join(", ") })}` : "");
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
    const text6 = add ? ctx.strings.addedToSet : ctx.strings.removedFromSet;
    this.state = __spreadProps(__spreadValues({}, this.state), { message: fill(text6, { count: ids2.length, name: set.name }) });
    this.changed();
  }
  async _save(ctx, fields, closes) {
    var _a6, _b2;
    const message = { type: CMD_SAVE_TASK_SET };
    for (const [key, value] of Object.entries(fields)) if (value !== void 0) message[key] = value;
    const answer = await this._call(ctx, message, "sets");
    if (!answer) return;
    this.state = __spreadProps(__spreadValues({}, this.state), {
      editor: closes ? void 0 : this.state.editor,
      message: fill(ctx.strings.setSaved, { name: String((_b2 = (_a6 = answer.name) != null ? _a6 : fields.name) != null ? _b2 : "") })
    });
    this.changed();
  }
  async _plan(ctx, fields, part) {
    var _a6, _b2;
    const answer = await this._call(ctx, __spreadValues({ type: CMD_SAVE_CHILD_PLAN }, fields), part);
    if (!answer) return;
    const child = ctx.resolution.children.find((one) => one.id === fields.child_id);
    const name = (_b2 = child == null ? void 0 : child.name) != null ? _b2 : String((_a6 = fields.child_id) != null ? _a6 : "");
    const hidden = Array.isArray(fields.hide_task_ids) ? fields.hide_task_ids.length : 0;
    const message = hidden ? fill(ctx.strings.hiddenFor, { count: hidden, name }) : fill(ctx.strings.shownFor, { name });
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
function button2(action, label, extra = "", disabled = false) {
  const cls = extra.includes('class="danger"') ? "" : ' class="plain small"';
  return `<button${cls} data-action="${action}"${extra}${disabled ? " disabled" : ""}>${escapeHtml(label)}</button>`;
}
function status4(state, where) {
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
  const ticks = setTicksMatter(view.resolution.exercisePage);
  const children = ticks ? view.resolution.children : [];
  const id = ` data-set="${escapeHtml(set.id)}"`;
  const confirm = state.confirmSet === set.id ? `<tr><td colspan="${children.length + (ticks ? 6 : 3)}"><div class="confirm" role="alertdialog">${escapeHtml(
    fill(ticks ? strings.setDeleteConfirm : strings.setDeleteFolder, { name: set.name })
  )} ${button2("m-set-delete-yes", strings.delete, `${id} class="danger"`, state.busy)}
          ${button2("m-set-cancel", strings.setCancel)}</div></td></tr>` : "";
  const cells = children.map(
    (child) => `<td class="pick">${check(
      "set-child",
      `${id} data-child="${escapeHtml(child.id)}"`,
      `${set.name}: ${child.name}`,
      set.allChildren || set.childIds.includes(child.id),
      state.busy || set.allChildren
    )}</td>`
  ).join("");
  const active = set.enabled || !ticks;
  const switches = ticks ? `<td class="pick">${check("set-enabled", id, strings.setActive, set.enabled, state.busy)}</td>
      <td class="pick">${check("set-match", id, strings.setMatchGrade, set.matchGrade, state.busy)}</td>
      <td class="pick">${check("set-all", id, strings.setAllColumn, set.allChildren, state.busy)}</td>` : "";
  return `<tr${active ? "" : ' class="inactive"'}>
      <td>${escapeHtml(set.name)}${active ? "" : ` <span class="chip">${escapeHtml(strings.setInactive)}</span>`}</td>
      <td class="number">${set.taskIds.length}</td>
      ${switches}${cells}
      <td class="actions">${set.taskIds.length ? button2("m-set-exercise", strings.exFromTasks, id) : ""}${button2("m-set-edit", strings.setEdit, id)}${button2("m-set-export", strings.setExport, id)}${button2(
    "m-set-delete",
    strings.delete,
    id
  )}</td>
    </tr>${confirm}`;
}
function editor5(view, state) {
  const form = state.editor;
  if (!form) return "";
  const { strings } = view;
  const ticks = setTicksMatter(view.resolution.exercisePage);
  return `<div class="set-editor">
      <h3>${escapeHtml(form.setId ? strings.setEdit : strings.setNew)}</h3>
      <div class="toolbar">
        <label>${escapeHtml(strings.setName)}<input type="text" maxlength="80" data-manage="editor-name"
          value="${escapeHtml(form.name)}"></label>
        ${ticks ? `<label class="check"><input type="checkbox" data-manage="editor-enabled"${form.enabled ? " checked" : ""}> ${escapeHtml(
    strings.setActive
  )}</label>
        <label class="check"><input type="checkbox" data-manage="editor-match"${form.matchGrade ? " checked" : ""}> ${escapeHtml(
    strings.setMatchGrade
  )}</label>` : ""}
      </div>
      ${ticks ? `<p class="hint small">${escapeHtml(strings.setChildrenHint)}</p>` : ""}
      <div class="exchange-row">
        <button data-action="m-set-save"${state.busy ? " disabled" : ""}>${escapeHtml(strings.setSave)}</button>
        ${button2("m-set-cancel", strings.setCancel)}
      </div>
    </div>`;
}
function exceptionList(child, view, busy) {
  if (!child.exceptions.length) return "";
  const questions = new Map(view.resolution.tasks.map((task) => [task.id, task.question]));
  const items = child.exceptions.map(
    (id) => `<li>${escapeHtml(questions.get(id) || id)} ${button2(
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
  if (!setTicksMatter(resolution.exercisePage)) {
    return resolution.children.filter((child) => child.exceptions.length).map((child) => `<div><strong>${escapeHtml(child.name)}</strong>${exceptionList(child, view, state.busy)}</div>`).join("");
  }
  const items = resolution.children.map((child) => {
    const sets = resolution.taskSets.filter((set) => setReaches(set, child.id)).map((set) => set.name);
    const practises = sets.length ? fill(strings.childSets, { sets: sets.join(", ") }) : strings.childNoSets;
    const count3 = child.setTaskIds.length;
    const what = count3 ? fill(strings.childCounts, { count: count3, fit: child.taskIds.length }) : strings.childNone;
    const show = child.taskIds.length ? ` ${button2("filter-child", strings.showTasks, ` data-child="${escapeHtml(child.id)}"`)}` : "";
    const grade = child.grade === void 0 ? "" : ` (${fill(strings.gradeN, { grade: child.grade })})`;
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
  const options3 = sets.map(
    (set) => `<option value="${escapeHtml(set.id)}"${set.id === selected ? " selected" : ""}>${escapeHtml(set.name)}</option>`
  );
  return `<option value="">${escapeHtml(first)}</option>${options3.join("")}`;
}
function renderSetsBlock(view) {
  var _a6;
  const { strings, resolution } = view;
  const state = (_a6 = view.manage) != null ? _a6 : emptyManage();
  const sets = resolution.taskSets;
  const ticks = setTicksMatter(resolution.exercisePage);
  const heads = (ticks ? resolution.children : []).map(
    (child) => `<th class="center" data-label="${escapeHtml(child.name)}">${escapeHtml(child.name)}<br><span class="muted small">${child.setTaskIds.length}/${child.taskIds.length}</span></th>`
  ).join("");
  const orphans = orphanIds(
    resolution.tasks.map((task) => task.id),
    sets
  );
  const orphanRow = orphans.length && ticks ? `<tr class="inactive"><td>${escapeHtml(strings.orphanRow)}</td><td>${orphans.length}</td>
        <td colspan="${resolution.children.length + 4}" class="muted">${escapeHtml(
    fill(strings.orphanHint, { count: orphans.length })
  )}</td></tr>` : "";
  const table = sets.length ? `<div class="scroll"><table>
        <thead><tr><th>${escapeHtml(strings.setName)}</th><th class="number">${escapeHtml(strings.tasks)}</th>
          ${ticks ? `<th>${escapeHtml(strings.setActive)}</th><th>${escapeHtml(strings.setMatchGrade)}</th>
          <th>${escapeHtml(strings.setAllColumn)}</th>` : ""}${heads}<th></th></tr></thead>
        <tbody>${sets.map((set) => setRow(set, view, state)).join("")}${orphanRow}</tbody>
      </table></div>` : `<p class="muted">${escapeHtml(strings.noTaskSets)}</p>`;
  const target2 = sets.length ? `<div class="toolbar"><label>${escapeHtml(strings.importTarget)}<select data-manage="target">${setOptions(
    sets,
    state.target,
    strings.importTargetNone
  )}</select></label></div>` : "";
  return `<p class="hint">${escapeHtml(ticks ? strings.taskSetsHint : strings.taskSetsFolder)}</p>
    ${status4(state, "sets")}${table}
    ${state.editor ? editor5(view, state) : `<div class="exchange-row"><button data-action="m-set-new">${escapeHtml(strings.setNew)}</button></div>`}
    ${target2}
    ${whoGets(view, state)}`;
}
function renderSelectionBar(view, page2) {
  var _a6;
  const { strings, resolution } = view;
  const state = (_a6 = view.manage) != null ? _a6 : emptyManage();
  const count3 = state.selected.length;
  const matches2 = page2.matched > count3 || !page2.matchedIds.every((id) => state.selected.includes(id)) ? button2("m-select-matches", fill(strings.selectMatches, { count: page2.matched })) : "";
  const tools = count3 ? `<button class="small" data-action="m-exercise">${escapeHtml(strings.exFromTasks)}</button>
      <select data-manage="bulk-set" aria-label="${escapeHtml(strings.chooseSet)}">${setOptions(
    resolution.taskSets,
    state.bulkSet,
    strings.chooseSet
  )}</select>
      ${resolution.taskSets.length ? button2("m-add", strings.addToSet, "", state.busy) + button2("m-remove", strings.removeFromSet, "", state.busy) : ""}
      <select data-manage="bulk-child" aria-label="${escapeHtml(strings.chooseChild)}"><option value="">${escapeHtml(
    strings.chooseChild
  )}</option>${resolution.children.map(
    (child) => `<option value="${escapeHtml(child.id)}"${child.id === state.bulkChild ? " selected" : ""}>${escapeHtml(
      child.name
    )}</option>`
  ).join("")}</select>
      ${resolution.children.length ? button2("m-hide", strings.hideForChild, "", state.busy) : ""}
      ${button2("m-delete", strings.delete, ' class="danger"', state.busy)}
      ${button2("m-select-none", strings.selectNone)}` : "";
  return `<div class="bulk exchange-row"><span class="muted">${escapeHtml(
    fill(strings.selected, { count: count3 })
  )}</span>${matches2}${tools}</div>${renderDeleteConfirm(view, state)}${status4(state, "results")}`;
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
  const ruleText = rules.size ? ` ${fill(strings.deleteRules, { rules: [...rules].join(", ") })}` : "";
  return `<div class="confirm" role="alertdialog">${escapeHtml(
    fill(strings.deleteConfirm, { count: ids2.length }) + ruleText
  )}
    <span class="buttons">${button2("m-delete-yes", strings.deleteYes, ' class="danger"', state.busy)}${button2(
    "m-delete-cancel",
    strings.setCancel
  )}</span></div>`;
}
function renderPageCheckbox(view, page2) {
  var _a6;
  const state = (_a6 = view.manage) != null ? _a6 : emptyManage();
  const ids2 = page2.groups.reduce((all2, group) => all2.concat(group.rows.map((row2) => row2.id)), []);
  const all = ids2.length > 0 && ids2.every((id) => state.selected.includes(id));
  return `<input type="checkbox" data-manage="select-page" aria-label="${escapeHtml(view.strings.selectPage)}"${all ? " checked" : ""}>`;
}
function renderRowCheckbox(view, task) {
  var _a6;
  const selected = ((_a6 = view.manage) != null ? _a6 : emptyManage()).selected.includes(task.id);
  return `<input type="checkbox" data-manage="select" data-task="${escapeHtml(task.id)}" aria-label="${escapeHtml(
    task.question || task.id
  )}"${selected ? " checked" : ""}>`;
}
function renderSetChips(view, task) {
  const names2 = new Map(view.resolution.taskSets.map((set) => [set.id, set]));
  const ticks = setTicksMatter(view.resolution.exercisePage);
  return task.sets.map((id) => {
    const set = names2.get(id);
    const label = set ? set.name : id;
    return `<span class="chip${set && ticks && !set.enabled ? " off" : ""}">${escapeHtml(label)}</span>`;
  }).join("");
}

// src/panel-task-preview.ts
function answerArea(task, answer, submit) {
  if (task.options.length) {
    const options3 = task.options.map(
      (option4, index) => `<div class="preview-option"><span class="key">${String.fromCharCode(65 + index)}</span><span>${escapeHtml(option4)}</span></div>`
    ).join("");
    return `<div class="preview-options">${options3}</div>`;
  }
  return `<div class="preview-answer">
          <input disabled aria-label="${escapeHtml(answer)}" placeholder="${escapeHtml(answer)}">
          <button disabled>${escapeHtml(submit)}</button>
        </div>`;
}
function renderTaskPreview(task, strings, language2, details = "") {
  const image = taskImage(task.image);
  const card = textFor(language2).strings;
  return `<section class="task-preview" aria-label="${escapeHtml(strings.preview)}">
      <p class="muted small">${escapeHtml(strings.previewHint)}</p>
      <div class="preview-body">
      <div class="preview-card">
        ${image ? `<img class="preview-image" src="${escapeHtml(image)}" alt="">` : ""}
        <div class="preview-question">${escapeHtml(task.question || task.id)}</div>
        ${task.solutionHint ? `<div class="preview-solution">${escapeHtml(task.solutionHint)}</div>` : ""}
        ${answerArea(task, card.answer, card.submit)}
        ${task.tip ? `<button class="preview-tip" disabled>\u{1F4A1} ${escapeHtml(card.giveTip)}</button>` : ""}
      </div>
      ${details}
      </div>
    </section>`;
}

// src/panel-tasks-view.ts
function option3(value, label, selected) {
  const mark2 = value === selected ? " selected" : "";
  return `<option value="${escapeHtml(value)}"${mark2}>${escapeHtml(label)}</option>`;
}
function select(name, label, options3) {
  return `<label>${escapeHtml(label)}<select data-filter="${name}">${options3}</select></label>`;
}
function renderTaskToolbar(view, options3) {
  const { strings } = view;
  const query = view.taskQuery;
  const subjects = option3(ALL, strings.allSubjects, query.subject) + options3.subjects.map((key) => option3(key, subjectLabel2(key, view.language, view.labels), query.subject)).join("") + (options3.withoutSubject ? option3(NONE, strings.noSubject, query.subject) : "");
  const grades = option3(ALL, strings.allGrades, query.grade) + options3.grades.map((grade) => option3(String(grade), fill(strings.gradeN, { grade }), query.grade)).join("") + (options3.withoutGrade ? option3(NONE, strings.noGrade, query.grade) : "");
  const kinds = option3(ALL, strings.allKinds, query.kind) + options3.kinds.map((kind) => option3(kind, kindLabel(kind, strings), query.kind)).join("");
  const topics = option3(ALL, strings.allTopics, query.topic) + options3.topics.map((tag) => option3(tag, topicLabel(tag, view.labels), query.topic)).join("");
  const langs = option3(ALL, strings.allLanguages, query.lang) + options3.langs.map((code) => option3(code, languageLabel(code, view.language), query.lang)).join("") + (options3.withoutLang ? option3(NONE, strings.noLanguage, query.lang) : "");
  const sets = option3(ALL, strings.allSets, query.set) + view.resolution.taskSets.map((set) => option3(set.id, set.name, query.set)).join("") + option3(NONE, strings.noSet, query.set);
  const children = option3(ALL, strings.allChildren, query.child) + view.resolution.children.map((child) => option3(child.id, child.name, query.child)).join("");
  const groupings = [
    ["subject", strings.subject],
    ["grade", strings.grade],
    ["kind", strings.kind],
    ["none", strings.groupNone]
  ];
  const group = groupings.map(([key, label]) => option3(key, label, query.group)).join("");
  const sizes = PAGE_SIZES.map(
    (size) => option3(String(size), `${size} ${strings.perPage}`, String(query.pageSize))
  ).join("");
  const extra = [query.kind, query.topic, query.lang, query.child].some((value) => value !== ALL) || isOpen(view, "filters");
  return `<div role="search">
      <div class="toolbar">
        <label>${escapeHtml(strings.search)}<input type="search" data-filter="search"
          value="${escapeHtml(query.search)}" placeholder="${escapeHtml(strings.searchPlaceholder)}"></label>
        ${select("subject", strings.subject, subjects)}
        ${select("grade", strings.grade, grades)}
        ${view.resolution.taskSets.length ? select("set", strings.setColumn, sets) : ""}
      </div>
      <details class="filters" data-fold="filters"${extra ? " open" : ""}>
        <summary>${escapeHtml(strings.moreFilters)}</summary>
        <div class="toolbar">
          ${select("kind", strings.kind, kinds)}
          ${options3.topics.length ? select("topic", strings.topics, topics) : ""}
          ${options3.langs.length ? select("lang", strings.language, langs) : ""}
          ${view.resolution.children.length ? select("child", strings.childFilter, children) : ""}
          ${select("group", strings.groupBy, group)}
          ${select("pageSize", strings.perPage, sizes)}
        </div>
      </details>
    </div>`;
}
function isOpen(view, fold2) {
  var _a6;
  return ((_a6 = view.open) == null ? void 0 : _a6.has(fold2)) === true;
}
var COLUMNS = 4;
function groupHeading(group, grouping, view) {
  if (grouping === "none") return "";
  const { strings } = view;
  let label;
  if (grouping === "subject") {
    label = group.key === NONE ? strings.noSubject : subjectLabel2(group.key, view.language, view.labels);
  } else if (grouping === "grade") {
    label = group.key === NONE ? strings.noGrade : fill(strings.gradeN, { grade: group.key });
  } else {
    label = kindLabel(group.key, strings);
  }
  return `<tr class="group"><td colspan="${COLUMNS}">${escapeHtml(label)}<span class="count">${group.total}</span></td></tr>`;
}
function renderTaskResults(view) {
  const { strings } = view;
  const tasks = view.resolution.tasks;
  if (!tasks.length) return `<div class="muted">${escapeHtml(strings.noTasks)}</div>`;
  const child = view.resolution.children.find((one) => one.id === view.taskQuery.child);
  const page2 = queryTasks(tasks, view.taskQuery, child ? new Set(child.taskIds) : void 0);
  const summary = page2.filtered ? fill(strings.filtered, { count: page2.matched, total: page2.total }) : `${page2.total} ${strings.tasks}`;
  const reset = page2.filtered ? `<button class="plain" data-action="reset-filters">${escapeHtml(strings.resetFilters)}</button>` : "";
  if (!page2.matched) {
    return `<p class="muted">${escapeHtml(strings.noMatch)}</p>${reset}`;
  }
  const rows = page2.groups.map(
    (group) => groupHeading(group, view.taskQuery.group, view) + group.rows.map(
      (task) => taskRow(task, view)
    ).join("")
  ).join("");
  return `<div class="pager"><span class="muted">${escapeHtml(summary)}</span>${reset}</div>
    ${renderSelectionBar(view, page2)}
    <div class="scroll"><table class="tasks">
      <thead><tr>
        <th class="pick">${renderPageCheckbox(view, page2)}</th>
        <th>${escapeHtml(strings.question)}</th>
        <th>${escapeHtml(strings.setColumn)}</th>
        <th></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="pager">
      <span class="muted">${escapeHtml(fill(strings.range, { from: page2.from, to: page2.to, count: page2.matched }))}</span>
      <span class="buttons">
        <button class="plain" data-action="page" data-page="${page2.page - 1}"${page2.page <= 1 ? " disabled" : ""}>${escapeHtml(strings.previous)}</button>
        <span>${escapeHtml(fill(strings.pageOf, { page: page2.page, pages: page2.pages }))}</span>
        <button class="plain" data-action="page" data-page="${page2.page + 1}"${page2.page >= page2.pages ? " disabled" : ""}>${escapeHtml(strings.next)}</button>
      </span>
    </div>`;
}
function taskRow(task, view) {
  const { strings } = view;
  const id = escapeHtml(task.id);
  const name = task.title || task.question || task.id;
  const open = view.preview === task.id;
  const image = taskImage(task.image);
  const facts = [
    task.subject ? subjectLabel2(task.subject, view.language, view.labels) : strings.noSubject,
    task.grade === void 0 ? "" : fill(strings.gradeN, { grade: task.grade }),
    kindLabel(task.kind, strings),
    task.lang ? languageLabel(task.lang, view.language) : "",
    task.schoolType ? schoolTypeLabel(task.schoolType, view.language) : ""
  ].filter((fact) => fact);
  const tags = task.tags.map((tag) => `<span class="chip">${escapeHtml(topicLabel(tag, view.labels))}</span>`).join("");
  const sets = renderSetChips(view, task) || `<span class="muted small">${escapeHtml(strings.noSet)}</span>`;
  const row2 = `<tr>
      <td class="pick">${renderRowCheckbox(view, task)}</td>
      <td><div class="task-line">${image ? `<img class="thumb" src="${escapeHtml(image)}" alt="" loading="lazy">` : ""}<div>
        <div class="task-title">${escapeHtml(name)}</div>
        ${task.title ? `<div class="small">${escapeHtml(task.question)}</div>` : ""}
        <div class="task-meta"><span>${escapeHtml(facts.join(" \xB7 "))}</span><span>${tags}</span></div>
      </div></div></td>
      <td>${sets}</td>
      <td class="actions"><button class="plain small" data-action="task-preview" data-task="${id}" aria-expanded="${open}"
          aria-label="${escapeHtml(`${strings.preview}: ${name}`)}">${escapeHtml(open ? strings.previewClose : strings.preview)}</button><button class="plain small" data-action="m-delete" data-task="${id}"
          aria-label="${escapeHtml(`${strings.delete}: ${name}`)}">${escapeHtml(strings.delete)}</button></td>
    </tr>`;
  if (!open) return row2;
  return `${row2}<tr class="preview-row"><td colspan="${COLUMNS}">${renderTaskPreview(
    task,
    strings,
    view.language,
    parentDetails(task, view)
  )}</td></tr>`;
}
function parentDetails(task, view) {
  const { strings } = view;
  const facts = [
    [strings.title, task.title],
    [strings.solutionHint, task.solutionHint],
    [strings.tip, task.tip],
    [strings.usedBy, task.privileges.join(", ")],
    [strings.taskId, task.id]
  ];
  const lines = facts.filter(([, value]) => value).map(([label, value]) => `<dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd>`).join("");
  const error = view.imageError ? `<pre class="error" role="alert">${escapeHtml(view.imageError)}</pre>` : "";
  return `<div class="preview-parent small"><strong>${escapeHtml(strings.taskDetails)}</strong>
      <dl>${lines}</dl>${imageControl(task, strings)}${error}</div>`;
}
function imageControl(task, strings) {
  const id = escapeHtml(task.id);
  if (task.image) {
    return `<div><button class="plain small" data-action="image-remove" data-task="${id}">${escapeHtml(strings.imageRemove)}</button></div>`;
  }
  return `<label class="file small">${escapeHtml(strings.imageAdd)}
    <input type="file" accept="${IMAGE_ACCEPT}" data-image="${id}"></label>`;
}
function fold(view, name, title, body) {
  return `<details class="block" data-fold="${name}"${isOpen(view, name) ? " open" : ""}>
      <summary>${escapeHtml(title)}</summary>
      ${body}
    </details>`;
}
function orphanNotice(view) {
  const { strings, resolution } = view;
  if (!setTicksMatter(resolution.exercisePage)) return "";
  const count3 = orphanIds(resolution.tasks.map((task) => task.id), resolution.taskSets).length;
  if (!count3) return "";
  return `<div class="notice small"><span>${escapeHtml(fill(strings.orphanHint, { count: count3 }))}</span>
      <button class="plain small" data-action="filter-orphans">${escapeHtml(strings.showTasks)}</button></div>`;
}
function renderTaskPage(view) {
  var _a6, _b2, _c, _d;
  const { strings } = view;
  const toolbar = view.resolution.tasks.length ? renderTaskToolbar(view, taskOptions(view.resolution.tasks)) : "";
  const sets = view.resolution.taskSets.length;
  return `<section class="block">
      <h2>${escapeHtml(strings.tasks)}</h2>
      ${toolbar}
      ${orphanNotice(view)}
      <div class="task-results">${renderTaskResults(view)}</div>
    </section>
    ${fold(view, "sets", `${strings.taskSets} (${sets})`, `<div class="task-sets">${renderSetsBlock(view)}</div>`)}
    ${fold(view, "generate", strings.generate, `<div class="task-generate">${renderGenerate(
    (_a6 = view.generate) != null ? _a6 : emptyGenerate(),
    strings,
    (_b2 = view.aiEntities) != null ? _b2 : [],
    view.language,
    view.labels
  )}</div>`)}
    ${fold(view, "tags", strings.tagsManage, `<div class="task-tags">${renderTags(
    (_c = view.tags) != null ? _c : emptyTags(),
    view.resolution.tasks,
    strings
  )}</div>`)}
    ${fold(view, "exchange", strings.exchange, `<div class="task-exchange">${renderExchange(
    (_d = view.exchange) != null ? _d : emptyExchange(),
    strings
  )}</div>`)}`;
}

// src/panel-view.ts
var PANEL_TABS = [
  "overview",
  "children",
  "tasks",
  "exercises",
  "assignments",
  "rewards",
  "parents"
];
function isPanelTab(value) {
  return value === "reset" || typeof value === "string" && PANEL_TABS.includes(value);
}
var SETTINGS_PATH = "/config/integrations/integration/lerntausch";
var ACCOUNTS_PATH = "/config/person";
function renderPanel(view) {
  var _a6;
  const { strings, resolution } = view;
  const error = view.error ? `<div class="error" role="alert">${escapeHtml(strings.error)}: ${escapeHtml(
    view.error === "timeout" ? strings.timeout : view.error
  )}</div>` : "";
  const loading = view.loading ? `<div class="muted" role="status">${escapeHtml(strings.loading)}</div>` : "";
  const body = view.loading ? "" : view.noRights ? `<div class="muted">${escapeHtml(strings.noRights)}</div>` : view.error ? "" : renderBody(resolution, view);
  const tab = (_a6 = view.tab) != null ? _a6 : "overview";
  const version = `<span class="muted small">v${escapeHtml(MODULE_VERSION)}</span>`;
  const head = view.bar ? renderBar(tab === "overview", tab === "overview" ? `${escapeHtml(strings.heading)} ${version}` : escapeHtml(tabLabel(tab, strings)), view) : `<div class="head">
        <h1>${escapeHtml(strings.heading)} ${version}</h1>
        <button data-action="reload"${view.refreshing ? " disabled" : ""}>${escapeHtml(view.refreshing ? strings.loading : strings.reload)}</button>
      </div>`;
  const links = view.bar && tab !== "overview" ? "" : `<p class="hint">${escapeHtml(strings.hint)}</p>
      <div class="head-links">
        <a class="settings" href="${SETTINGS_PATH}" data-action="settings">${escapeHtml(strings.openSettings)}</a>
        <button class="plain small" data-action="tab" data-tab="reset">${escapeHtml(strings.resetLink)}</button></div>`;
  return `<style>${PANEL_STYLE}</style>
    <div class="panel${view.bar ? " with-bar" : ""}">
      ${head}
      ${links}
      ${error}${loading}${body}
    </div>`;
}
function counts(resolution) {
  return {
    overview: 0,
    children: resolution.children.length,
    tasks: resolution.tasks.length,
    exercises: resolution.exercisePage.items.length,
    assignments: resolution.assignmentPage.items.length,
    rewards: resolution.rewardPage.items.length,
    parents: resolution.parents.length
  };
}
function tabLabel(tab, strings) {
  if (tab === "reset") return strings.resetTitle;
  if (tab === "overview") return strings.tabOverview;
  if (tab === "rewards") return strings.tabRewards;
  if (tab === "exercises") return strings.tabExercises;
  if (tab === "assignments") return strings.tabAssignments;
  return strings[tab];
}
function renderBody(resolution, view) {
  var _a6;
  const { strings } = view;
  if (!resolution.isParent) {
    return `<div class="muted">${escapeHtml(strings.noRights)}</div>`;
  }
  const numbers = counts(resolution);
  const active = (_a6 = view.tab) != null ? _a6 : "overview";
  if (active === "reset") {
    return `<div class="tabpanel" role="tabpanel" id="panel-page">${renderResetPage(view)}</div>`;
  }
  if (view.bar && active === "overview") {
    return `<div class="tabpanel" id="panel-page">${renderPage(active, resolution, view, numbers)}</div>`;
  }
  const tabs = PANEL_TABS.map((tab) => {
    const count3 = tab === "overview" ? "" : `<span class="count">${numbers[tab]}</span>`;
    const selected = tab === active;
    return `<button role="tab" data-action="tab" data-tab="${tab}" aria-selected="${selected ? "true" : "false"}" id="tab-${tab}" aria-controls="panel-page" tabindex="${selected ? "0" : "-1"}">${escapeHtml(
      tabLabel(tab, strings)
    )}${count3}</button>`;
  }).join("");
  return `<nav class="tabs" role="tablist" aria-label="${escapeHtml(strings.pages)}">${tabs}</nav>
    <div class="tabpanel" role="tabpanel" id="panel-page" aria-labelledby="tab-${active}" tabindex="0">
      ${renderPage(active, resolution, view, numbers)}
    </div>`;
}
function renderPage(tab, resolution, view, numbers) {
  switch (tab) {
    case "children":
      return renderChildren(resolution.children, view);
    case "tasks":
      return renderTaskPage(view);
    case "exercises":
      return renderExercisePage(view);
    case "assignments":
      return renderAssignmentPage(view);
    case "rewards":
      return renderRewardPage(view);
    case "parents":
      return renderParents(resolution.parents, view);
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
  const empty = Object.values(numbers).every((count3) => count3 === 0);
  const hint = empty ? `${strings.empty} ${strings.pplStart}` : strings.overviewHint;
  return `<p class="hint">${escapeHtml(hint)}</p>
    <div class="tiles">${tiles}</div>
    ${renderIssues(resolution.repairIssues, view)}`;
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
  return isPanelTab(hash) && hash !== "reset" ? hash : "overview";
}
var PAGE_MARK = "lerntauschPage";
function hasPageEntry() {
  var _a6;
  return ((_a6 = history.state) == null ? void 0 : _a6[PAGE_MARK]) === true;
}
function writeTab(tab, from) {
  if (typeof history === "undefined" || typeof location === "undefined") return;
  if (tab === "overview" && hasPageEntry()) {
    history.back();
    return;
  }
  const url = tab === "reset" ? void 0 : `${location.pathname}${location.search}#${tab}`;
  if (from === "overview" && tab !== "overview") history.pushState({ [PAGE_MARK]: true }, "", url);
  else history.replaceState(history.state, "", url);
}
function navigate(path) {
  if (typeof history === "undefined" || typeof window === "undefined") return;
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}
function toggleMenu(element) {
  element.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
}

// src/parent-card/parent-view.ts
function buildParentView(document2, phases) {
  const isParent = (document2 == null ? void 0 : document2.role) === "parent";
  const groups = isParent ? groupApprovals((document2 == null ? void 0 : document2.pending_approvals) || []) : [];
  const week = (document2 == null ? void 0 : document2.week) || {};
  return {
    groups,
    pending: groups.reduce((sum, group) => sum + group.entries.length, 0),
    children: ((document2 == null ? void 0 : document2.children) || []).map((child) => childRow(child, phases, week)),
    isParent
  };
}
function groupApprovals(approvals) {
  const groups = [];
  for (const approval of approvals) {
    const childId = approval.child_id || "";
    let group = groups.find((one) => one.childId === childId);
    if (!group) {
      group = { childId, childName: approval.child_name || childId, entries: [] };
      groups.push(group);
    }
    group.entries.push({
      challengeId: approval.challenge_id,
      question: approval.question,
      answer: answerText(approval.given_answer, approval.options),
      attempts: approval.attempts,
      resolvedAt: approval.resolved_at,
      reward: approval.reward || ""
    });
  }
  return groups;
}
function childRow(child, phases, week) {
  var _a6, _b2, _c, _d, _e;
  const phase = child.phase || "idle";
  return {
    childId: child.child_id || "",
    name: child.name || "",
    grade: child.grade,
    phase,
    phaseLabel: phases[phase] || phase,
    level: (_a6 = child.level) != null ? _a6 : 1,
    points: (_b2 = child.points) != null ? _b2 : 0,
    streak: (_c = child.day_streak) != null ? _c : 0,
    badges: child.badges || [],
    today: (_d = child.today) != null ? _d : 0,
    goal: (_e = child.goal) != null ? _e : 0,
    locked: Boolean(child.locked),
    lockedUntil: child.locked_until,
    exercise: child.exercise,
    subjects: subjectGrades(child.subjects),
    week: week[child.child_id || ""] || []
  };
}

// src/parent-card/parent-card.ts
var PARENT_CARD_TYPE = "lerntausch-parent-card";
var cardStyles2 = i`
  :host {
    display: block;
  }

  .head {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .name {
    font-size: 1.2rem;
    font-weight: 700;
    color: var(--lt-text);
  }

  .counter {
    display: grid;
    place-items: center;
    min-width: 28px;
    height: 28px;
    padding: 0 8px;
    border-radius: 999px;
    background: var(--lt-primary);
    color: var(--lt-on-primary);
    font-size: 0.9rem;
    font-weight: 700;
  }

  .approvals {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--lt-border);
  }

  .approvals-head {
    font-weight: 700;
    color: var(--lt-text);
  }

  .group {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .group-name {
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--lt-text-muted);
  }

  .approval {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 14px 16px;
    border-radius: var(--lt-radius-small);
    background: var(--lt-surface-alt);
  }

  .question {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--lt-text);
  }

  .meta {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    color: var(--lt-text-muted);
    font-size: 0.85rem;
  }

  .reward {
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--lt-success);
  }

  .actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .children {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--lt-border);
  }

  .child {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 14px 16px;
    border-radius: var(--lt-radius-small);
    background: var(--lt-surface-alt);
  }

  .child-head {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .child-name {
    font-weight: 700;
    color: var(--lt-text);
  }

  .level {
    padding: 2px 10px;
    border-radius: 999px;
    background: var(--lt-primary);
    color: var(--lt-on-primary);
    font-size: 0.8rem;
    font-weight: 700;
  }

  .points,
  .streak {
    color: var(--lt-text-muted);
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;
  }

  .child-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    color: var(--lt-text-muted);
    font-size: 0.85rem;
  }

  .phase {
    padding: 2px 10px;
    border-radius: 999px;
    background: var(--lt-surface);
    font-weight: 600;
  }

  .phase.locked {
    background: color-mix(in srgb, var(--lt-error) 18%, var(--lt-surface));
    color: var(--lt-error);
  }

  .week {
    display: flex;
    align-items: flex-end;
    gap: 4px;
    height: 36px;
  }

  .day {
    flex: 1;
    height: max(8%, var(--lt-day));
    min-height: 4px;
    border-radius: 4px;
    background: linear-gradient(180deg, var(--lt-primary), var(--lt-accent));
  }

  /* Ein Tag ohne Aufgabe ist kein gruener Balken, sondern ein leerer. */
  .day.empty {
    height: 4px;
    background: var(--lt-border);
  }

  .decision {
    padding: 12px 16px;
    border-radius: var(--lt-radius-small);
    background: color-mix(in srgb, var(--lt-success) 16%, var(--lt-surface));
    color: var(--lt-success);
    font-weight: 700;
    text-align: center;
  }

  .confirm {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
    padding: 12px 14px;
    border: 1px solid var(--lt-primary);
    border-radius: var(--lt-radius-small);
    background: color-mix(in srgb, var(--lt-primary) 10%, var(--lt-surface));
    font-weight: 600;
  }
`;
var LernTauschParentCard = class extends LernTauschElement {
  constructor() {
    super(...arguments);
    /** The configuration of the card. */
    this._config = {};
    /** Whether "approve all" waits for a second click. */
    this._confirmAll = false;
  }
  /** The card is asked for its configuration by the editor. */
  static getConfigForm() {
    return parentCardForm();
  }
  _onConfig(config) {
    const raw = config || {};
    const title = raw.title;
    this._config = { title: typeof title === "string" ? title : void 0 };
  }
  /** The view the card renders. */
  _view() {
    const { phases } = this.text;
    return buildParentView(this._document, phases);
  }
  render() {
    const view = this._view();
    if (!view.isParent) {
      return b2`
        <ha-card>
          <div class="lt">
            <div class="muted">${this.text.strings.parentOnly}</div>
          </div>
        </ha-card>
      `;
    }
    return b2`
      <ha-card>
        <div class="lt">
          ${this._renderHead(view)}
          ${this._renderConfirmAll(view)}
          ${this._renderApprovals(view)}
          ${this._renderChildren(view)}
          ${this._renderDecision()}
          ${this._error ? b2`<div class="error" role="alert"
                >${this.text.strings.error}: ${this._error}</div
              >` : A}
        </div>
      </ha-card>
    `;
  }
  /** The head: the title and how many answers wait. */
  _renderHead(view) {
    const { strings } = this.text;
    return b2`
      <div class="head">
        <div class="name">${this._config.title || strings.children}</div>
        <span class="counter">${view.pending}</span>
        <span class="grow"></span>
        ${view.pending > 0 && !this._confirmAll ? b2`<button
              class="secondary"
              ?disabled=${this._busy}
              @click=${() => this._confirmAll = true}
            >
              ${strings.approveAll}
            </button>` : A}
      </div>
    `;
  }
  /** A bulk approval asks once before approving every waiting answer. */
  _renderConfirmAll(view) {
    if (!this._confirmAll || view.pending <= 0) return A;
    const { strings } = this.text;
    return b2`
      <div class="confirm" role="alertdialog" aria-live="polite">
        <span>${fill(strings.approveAllConfirm, { count: view.pending })}</span>
        <span class="actions">
          <button ?disabled=${this._busy} @click=${() => void this._approveAll(view)}>
            ${strings.approveAll}
          </button>
          <button class="secondary" ?disabled=${this._busy} @click=${() => this._confirmAll = false}>
            ${strings.cancel}
          </button>
        </span>
      </div>
    `;
  }
  /** The waiting answers, grouped by child. */
  _renderApprovals(view) {
    const { strings } = this.text;
    if (!view.groups.length) {
      return b2`<div class="muted">${strings.noApprovals}</div>`;
    }
    return b2`
      <div class="approvals">
        <div class="approvals-head">${strings.approvals}</div>
        ${view.groups.map(
      (group) => b2`
            <div class="group">
              <div class="group-name">${group.childName}</div>
              ${group.entries.map((entry) => this._renderApproval(entry))}
            </div>
          `
    )}
      </div>
    `;
  }
  /** One waiting answer with its two decisions. */
  _renderApproval(entry) {
    const { strings } = this.text;
    return b2`
      <div class="approval">
        <div class="question">${entry.question}</div>
        <div class="meta">
          <span>${strings.answer}: ${entry.answer}</span>
          ${entry.attempts !== void 0 ? b2`<span>${strings.attempts} ${entry.attempts}</span>` : A}
          ${entry.resolvedAt ? b2`<span>${formatTime3(entry.resolvedAt)}</span>` : A}
        </div>
        ${entry.reward ? b2`<div class="reward">🔓 ${strings.unlockReward}: ${entry.reward}</div>` : A}
        <div class="actions">
          <button
            ?disabled=${this._busy}
            @click=${() => this._decide(entry.challengeId, true)}
          >
            ${strings.approve}
          </button>
          <button
            class="danger"
            ?disabled=${this._busy}
            @click=${() => this._decide(entry.challengeId, false)}
          >
            ${strings.deny}
          </button>
        </div>
      </div>
    `;
  }
  /** The children with their score and the week behind them. */
  _renderChildren(view) {
    if (!view.children.length) return b2``;
    return b2`
      <div class="children">
        ${view.children.map((child) => this._renderChild(child))}
        <div class="actions">
          <button class="secondary" @click=${() => this._openExercises()}>
            ${this.text.strings.manageExercises}
          </button>
        </div>
      </div>
    `;
  }
  /** One child in the overview. */
  _renderChild(child) {
    const { strings } = this.text;
    const max = Math.max(1, ...child.week);
    return b2`
      <div class="child">
        <div class="child-head">
          <span class="child-name">${child.name}</span>
          <span class="level">${strings.level} ${child.level}</span>
          <span class="points">${child.points} ${strings.points}</span>
          ${child.streak > 0 ? b2`<span class="streak">🔥 ${child.streak}</span>` : A}
        </div>
        <div class="child-meta">
          <span class="phase ${child.locked ? "locked" : ""}">${child.phaseLabel}</span>
          ${child.goal > 0 ? b2`<span>${strings.today}: ${child.today}/${child.goal}</span>` : A}
          ${child.exercise ? b2`<span
                >${child.exercise.name}: ${child.exercise.grade !== null && child.exercise.grade !== void 0 ? `${strings.grade} ${child.exercise.grade}` : `${child.exercise.right}/${child.exercise.count} ${strings.exerciseProgress}`}</span
              >` : A}
          ${child.subjects.map(
      (one) => b2`<span
              >${subjectLabel(one.subject, this.language())}: ${one.grade.toFixed(2)}</span
            >`
    )}
        </div>
        ${child.week.length ? b2`
              <div
                class="week"
                role="img"
                aria-label="${strings.week}: ${child.week.join(" / ")}"
              >
                ${child.week.map(
      (count3) => b2`
                    <span
                      class="day ${count3 ? "" : "empty"}"
                      style="--lt-day: ${Math.round(100 * count3 / max)}%"
                      title=${String(count3)}
                      aria-hidden="true"
                    ></span>
                  `
    )}
              </div>
            ` : A}
      </div>
    `;
  }
  /** The announced outcome of the last decision. */
  _renderDecision() {
    if (!this._decision) return b2``;
    return b2`<div class="decision" role="status" aria-live="polite">${this._decision}</div>`;
  }
  /** Decide about one waiting answer. */
  async _decide(challengeId, approve) {
    const { strings } = this.text;
    await this.run(async () => {
      await this.call({
        type: approve ? "lerntausch/approve_answer" : "lerntausch/deny_answer",
        challenge_id: challengeId
      });
      this._decision = approve ? strings.approved : strings.denied_answer;
    });
  }
  /**
   * Decide about every waiting answer.
   *
   * The decisions go one after the other, but the card reads the document
   **once** at the end -- a bulk approval must not make the card flicker.
   */
  async _approveAll(view) {
    const entries = [];
    for (const group of view.groups) entries.push(...group.entries);
    if (!entries.length) return;
    const hass = this.hass;
    if (!hass) return;
    this._confirmAll = false;
    await this.run(async () => {
      for (const entry of entries) {
        await hass.callWS(
          this.message({
            type: "lerntausch/approve_answer",
            challenge_id: entry.challengeId
          })
        );
      }
      this._decision = this.text.strings.approved;
      await this.refresh();
    });
  }
  /** Open the exercises page of the panel. */
  _openExercises() {
    navigate("/lerntausch#exercises");
  }
};
/** The reactive properties of the card. */
LernTauschParentCard.properties = __spreadProps(__spreadValues({}, LernTauschElement.properties), {
  _config: { state: true },
  _decision: { state: true },
  _confirmAll: { state: true }
});
LernTauschParentCard.styles = [tokens, base, cardStyles2];
function formatTime3(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  try {
    return date.toLocaleString(void 0, {
      hour: "2-digit",
      minute: "2-digit",
      day: "2-digit",
      month: "2-digit"
    });
  } catch (e6) {
    return date.toLocaleString();
  }
}

// node_modules/lit-html/directive.js
var t3 = { CHILD: 2};
var e4 = (t4) => (...e6) => ({ _$litDirective$: t4, values: e6 });
var i5 = class {
  constructor(t4) {
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AT(t4, e6, i6) {
    this._$Ct = t4, this._$AM = e6, this._$Ci = i6;
  }
  _$AS(t4, e6) {
    return this.update(t4, e6);
  }
  update(t4, e6) {
    return this.render(...e6);
  }
};

// node_modules/lit-html/directives/unsafe-html.js
var e5 = class extends i5 {
  constructor(i6) {
    if (super(i6), this.it = A, i6.type !== t3.CHILD) throw Error(this.constructor.directiveName + "() can only be used in child bindings");
  }
  render(r4) {
    if (r4 === A || null == r4) return this._t = void 0, this.it = r4;
    if (r4 === E) return r4;
    if ("string" != typeof r4) throw Error(this.constructor.directiveName + "() called with a non-string value");
    if (r4 === this.it) return this._t;
    this.it = r4;
    const s4 = [r4];
    return s4.raw = s4, this._t = { _$litType$: this.constructor.resultType, strings: s4, values: [] };
  }
};
e5.directiveName = "unsafeHTML", e5.resultType = 1;
var o5 = e4(e5);

// src/panel-model.ts
var PANEL_TYPE = "lerntausch-panel";
function text5(value) {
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
function childRow2(child) {
  var _a6;
  const id = text5(child.child_id);
  return {
    id,
    name: text5(child.name) || id,
    account: text5(child.ha_user_id),
    grade: optionalNumber(child.grade),
    birthYear: optionalNumber(child.birth_year),
    schoolType: text5(child.school_type) || void 0,
    taskIds: ids(child.task_ids),
    setTaskIds: ids((_a6 = child.set_task_ids) != null ? _a6 : child.task_ids),
    exceptions: ids(child.exceptions),
    generateMath: child.generate_math !== false,
    points: optionalNumber(child.points),
    level: optionalNumber(child.level),
    dayStreak: optionalNumber(child.day_streak)
  };
}
function taskRow2(task, privileges) {
  var _a6;
  const id = text5(task.task_id);
  return {
    id,
    question: text5(task.question),
    title: text5(task.title),
    schoolType: text5(task.school_type),
    kind: text5(task.kind),
    grade: optionalNumber(task.grade),
    subject: text5(task.subject),
    tags: list(task.tags).map((tag) => text5(tag)).filter((tag) => tag !== ""),
    ownTags: list(task.own_tags).map((tag) => text5(tag)).filter((tag) => tag !== ""),
    lang: text5(task.lang),
    image: text5(task.image),
    solutionHint: text5(task.solution_hint),
    tip: text5(task.tip),
    options: list(task.options).map((one) => String(one)),
    privileges: (_a6 = privileges.get(id)) != null ? _a6 : [],
    sets: ids(task.sets)
  };
}
function ruleRow(rule, questions) {
  const ids2 = Array.isArray(rule.task_ids) ? rule.task_ids : [];
  return {
    id: text5(rule.rule_id),
    privilege: text5(rule.privilege),
    tasks: ids2.map((id) => {
      var _a6;
      return (_a6 = questions.get(text5(id))) != null ? _a6 : text5(id);
    }),
    maxAttempts: optionalNumber(rule.max_attempts),
    expiryMinutes: optionalNumber(rule.expiry_minutes),
    lockoutMinutes: optionalNumber(rule.lockout_minutes),
    requiresApproval: rule.require_approval === true
  };
}
function rewardRow(reward) {
  return {
    privilege: text5(reward.privilege),
    entity: text5(reward.entity_id),
    action: text5(reward.action),
    value: text5(reward.value),
    revert: text5(reward.revert_action)
  };
}
function linkRow(link) {
  const cost = optionalNumber(link.cost_override);
  return {
    child: text5(link.child_id),
    privilege: text5(link.privilege),
    user: text5(link.user_name),
    reward: text5(link.reward_name),
    cost: cost === void 0 ? "" : String(cost),
    bonus: text5(link.bonus_name)
  };
}
function choreopsRewardRow(reward) {
  const cost = optionalNumber(reward.cost_override);
  return {
    privilege: text5(reward.privilege),
    reward: text5(reward.reward_name),
    cost: cost === void 0 ? "" : String(cost)
  };
}
function parentRow(parent) {
  return {
    id: text5(parent.parent_id) || text5(parent.ha_user_id),
    account: text5(parent.ha_user_id),
    notify: text5(parent.notify_service),
    // The switch on its own would say "on" for a parent without a target, which
    // reaches nobody -- the backend sends what actually happens.
    notifyEnabled: parent.notify_active === true,
    ownView: parent.own_view === true
  };
}
function resolvePanel(document2) {
  var _a6;
  const children = list(document2 == null ? void 0 : document2.children);
  const tasks = list(document2 == null ? void 0 : document2.tasks);
  const rules = list(document2 == null ? void 0 : document2.rules);
  const questions = /* @__PURE__ */ new Map();
  for (const task of tasks) {
    const id = text5(task.task_id);
    if (id) questions.set(id, text5(task.question));
  }
  const privileges = /* @__PURE__ */ new Map();
  for (const rule of rules) {
    const privilege = text5(rule.privilege);
    for (const id of list(rule.task_ids)) {
      const key = text5(id);
      const known = (_a6 = privileges.get(key)) != null ? _a6 : [];
      if (privilege && !known.includes(privilege)) known.push(privilege);
      privileges.set(key, known);
    }
  }
  const issues = list(document2 == null ? void 0 : document2.repair_issues);
  return {
    // The command is parent-only, so a document that carries no key at all is
    // not a parent's document: the panel says so instead of showing nothing.
    isParent: document2 !== void 0 && document2 !== null,
    children: children.map(childRow2),
    tasks: tasks.map((task) => taskRow2(task, privileges)),
    taskSets: list(document2 == null ? void 0 : document2.task_sets).map(taskSetRow),
    rules: rules.map((rule) => ruleRow(rule, questions)),
    rewards: list(document2 == null ? void 0 : document2.rewards).map(rewardRow),
    choreopsLinks: list(document2 == null ? void 0 : document2.choreops_links).map(linkRow),
    choreopsRewards: list(document2 == null ? void 0 : document2.choreops_rewards).map(
      choreopsRewardRow
    ),
    parents: list(document2 == null ? void 0 : document2.parents).map(parentRow),
    repairIssues: issues.map((issue) => text5(issue)).filter((issue) => issue !== ""),
    rewardPage: resolveRewardPage(document2),
    exercisePage: resolveExercisePage(document2),
    assignmentPage: resolveAssignmentPage(document2),
    people: resolvePeople(document2)
  };
}

// src/panel-strings-rewards.ts
var REWARDS_DE = {
  tabRewards: "Belohnungen",
  rwHowTitle: "So h\xE4ngt es zusammen",
  rwHowTask: "Eine \xDCbung legt fest, welche Aufgaben dein Kind wie gut l\xF6sen muss (Reiter \u201E\xDCbungen\u201C).",
  rwHowReward: "Eine Belohnung ist das, was es f\xFCr eine bestandene \xDCbung bekommt. Hier legst du sie an; welche \xDCbung sie gibt, w\xE4hlst du bei der \xDCbung.",
  rwHowChoreops: "Mit ChoreOps w\xE4hlst du einfach eine ChoreOps-Belohnung aus: LernTausch bucht sie dann direkt in ChoreOps. Daf\xFCr muss jedes Kind einmal unten mit seinem ChoreOps-Konto verbunden sein.",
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
  rwChildrenHint: "ChoreOps bucht eine Belohnung immer f\xFCr eine Person. W\xE4hle deshalb f\xFCr jedes Kind sein ChoreOps-Konto. Best\xE4tigen darf jedes Elternkonto; ChoreOps bucht dabei unter dem Namen des Elternteils, der best\xE4tigt.",
  rwUser: "ChoreOps-Konto des Kindes",
  rwNotConnected: "nicht verbunden",
  rwConnect: "Speichern",
  rwConnected: "%name% ist mit ChoreOps verbunden.",
  rwMissingChild: "In LernTausch noch nicht mit ihrem ChoreOps-Konto verkn\xFCpft: %name%. In ChoreOps selbst ist daf\xFCr nichts zu tun: LernTausch muss nur einmal wissen, welches ChoreOps-Konto zu welchem Kind geh\xF6rt. Bis dahin bucht LernTausch f\xFCr diese Kinder nichts in ChoreOps. W\xE4hle unten unter \u201EKinder mit ChoreOps verbinden\u201C das ChoreOps-Konto und tippe auf Speichern.",
  rwGotoChildren: "Jetzt verbinden",
  rwNoChoreops: "ChoreOps ist nicht installiert. Belohnungen funktionieren trotzdem: in der Karte und als Ereignis f\xFCr Automationen.",
  rwChoreopsEmpty: "ChoreOps zeigt noch keine Namen. Lege in ChoreOps Kinder und Belohnungen an und lade die Seite neu.",
  rwDetails: "Technische Details",
  rwDetailsHint: "So ist es intern gespeichert. Ger\xE4te-Aktionen, Versuche und Sperren \xE4nderst du unter Konfigurieren."
};
var REWARDS_EN = {
  tabRewards: "Rewards",
  rwHowTitle: "How it fits together",
  rwHowTask: "An exercise says which tasks your child solves and how well (the \u201CExercises\u201D tab).",
  rwHowReward: "A reward is what it gets for a passed exercise. You create it here; which exercise gives it is chosen on the exercise.",
  rwHowChoreops: "With ChoreOps you simply pick a ChoreOps reward: LernTausch then books it in ChoreOps directly. For that, connect every child once below with its ChoreOps account.",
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
  rwChildrenHint: "ChoreOps always books a reward for one person. Pick each child's ChoreOps account. Every parent account may confirm; ChoreOps books under the name of the parent who confirms.",
  rwUser: "The child's ChoreOps account",
  rwNotConnected: "not connected",
  rwConnect: "Save",
  rwConnected: "%name% is connected with ChoreOps.",
  rwMissingChild: "Not linked to their ChoreOps account in LernTausch yet: %name%. Nothing needs doing in ChoreOps itself: LernTausch only has to know once which ChoreOps account belongs to which child. Until then LernTausch books nothing in ChoreOps for these children. Below, under \u201CConnect children with ChoreOps\u201D, choose the ChoreOps account and tap Save.",
  rwGotoChildren: "Connect now",
  rwNoChoreops: "ChoreOps is not installed. Rewards still work: in the card and as an event for automations.",
  rwChoreopsEmpty: "ChoreOps shows no names yet. Add children and rewards in ChoreOps and reload the page.",
  rwDetails: "Technical details",
  rwDetailsHint: "This is how it is stored. Device actions, attempts and lockouts are changed under Configure."
};
function snake2(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var REWARD_STRING_NAMES = Object.keys(REWARDS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake2(field) }),
  {}
);

// src/panel-strings-exercises.ts
var EXERCISES_DE = {
  tabExercises: "\xDCbungen",
  exHowTitle: "So funktionieren \xDCbungen",
  exHowTasks: "Eine \xDCbung legt fest, welche Aufgaben drankommen: alle Treffer eines Filters (z. B. Fach Mathematik) oder einzeln angehakte Aufgaben.",
  exHowNote: "Daraus zieht LernTausch die Aufgaben einer Runde. Es z\xE4hlt nur der erste Versuch. Am Ende steht eine Note von 1 bis 6; ob die \xDCbung bestanden ist, entscheidet die Zuteilung.",
  exHowOnly: "Welches Kind \xFCbt, legst du allein unter \u201EZuteilungen\u201C fest. Abgelaufene Aufgaben z\xE4hlen nicht als falsch.",
  exListTitle: "\xDCbungen",
  exNone: "Noch keine \xDCbung. Lege eine an.",
  exNew: "Neue \xDCbung",
  exEdit: "Bearbeiten",
  exSave: "Speichern",
  exCancel: "Abbrechen",
  exDelete: "L\xF6schen",
  exDeleteConfirm: "\xDCbung \u201E%name%\u201C l\xF6schen? Ihre Fortschritt geht verloren, die Aufgaben bleiben.",
  exSaved: "\xDCbung \u201E%name%\u201C gespeichert.",
  exDeleted: "\xDCbung gel\xF6scht.",
  exName: "Name der \xDCbung",
  exSource: "Aufgaben",
  exSourceFilter: "Alle Treffer",
  exSourceTasks: "Einzeln ausw\xE4hlen",
  exAny: "beliebig",
  exGrade: "Klasse",
  exTags: "Themen",
  exFilterHint: "Leer gelassene Felder schr\xE4nken nicht ein.",
  exClearTasks: "Alle abw\xE4hlen",
  exCount: "Aufgaben pro Runde",
  exRepeat: "Wiederholen",
  exRepeatOnce: "Einmal: nach dem Bestehen ist Schluss",
  exRepeatAgain: "Immer wieder: nach dem Bestehen startet die n\xE4chste Runde",
  exRetry: "Wartezeit nach \u201Enicht bestanden\u201C (Minuten)",
  exRetryHint: "0: sofort neu. Beim Neustart zieht LernTausch neue Aufgaben, wenn es genug gibt.",
  exRetryNever: "Bei \u201EEinmal\u201C hei\xDFt 0: kein neuer Versuch.",
  exApproval: "Best\xE4tigung",
  exApprovalYes: "Ein Elternteil best\xE4tigt jede Antwort",
  exApprovalNo: "Ohne Best\xE4tigung",
  exShort: "Zu wenig Aufgaben f\xFCr %name%: %available% passen, %count% werden gebraucht. F\xFCr dieses Kind startet die \xDCbung erst, wenn es genug gibt.",
  exNeedName: "Gib der \xDCbung einen Namen.",
  exNeedTasks: "W\xE4hle mindestens eine Aufgabe.",
  exProgress: "%name%: %done% von %count% erledigt, %right% richtig",
  exPassed: "%name%: bestanden (Note %grade%, %right% von %count% richtig)",
  exFailed: "%name%: nicht bestanden (Note %grade%, %right% von %count% richtig)",
  exNotStarted: "%name%: noch nicht begonnen",
  exReset: "Neu starten",
  exResetDone: "\xDCbung f\xFCr %name% zur\xFCckgesetzt.",
  exGoal: "Umfang",
  exProgressTitle: "Stand",
  exFixedTasks: "%count% feste Aufgaben",
  exFilterAll: "alle Aufgaben",
  exRepeatDaily: "T\xE4glich: einmal pro Tag",
  exRepeatWeekly: "W\xF6chentlich: einmal pro Woche",
  exRepeatMonthly: "Monatlich: einmal pro Monat",
  exPeriodWeekday: "Neue Woche beginnt am",
  exPeriodDay: "Neuer Monat beginnt am Tag (1\u201328)",
  exPeriodTime: "um (HH:MM)",
  exPeriodHint: "Pro Zeitraum kann die \xDCbung einmal bestanden werden. Eine nicht fertige Runde verf\xE4llt am Ende des Zeitraums: sie z\xE4hlt nicht als \u201Enicht bestanden\u201C, und es startet eine neue.",
  exWeekdays: "Montag,Dienstag,Mittwoch,Donnerstag,Freitag,Samstag,Sonntag",
  exPeriodDaily: "t\xE4glich ab %time%",
  exPeriodWeekly: "w\xF6chentlich ab %day% %time%",
  exPeriodMonthly: "monatlich ab dem %day%. um %time%",
  exExpired: "%name%: letzte Runde verfallen (Note %grade%)",
  exHistory: "Verlauf",
  exHistoryNone: "Noch keine abgeschlossene Runde.",
  exRunPassed: "bestanden",
  exRunFailed: "nicht bestanden",
  exRunExpired: "verfallen",
  exHistoryLine: "%date% \xB7 %name%: %status% (Note %grade%)",
  exSourceFilterHint: "Neue passende Aufgaben kommen automatisch dazu",
  exSourceTasksHint: "Nur die angehakten Aufgaben",
  exStepFind: "1. Aufgaben finden",
  exStepTake: "2. \xDCbernehmen",
  exStepScope: "3. Umfang",
  exAddMore: "weitere \u2026",
  exDropFilter: "Filter \u201E%name%\u201C entfernen",
  exMatches: "%count% Treffer",
  exTickMatches: "Alle %count% Treffer anhaken",
  exOnlyChosen: "Nur ausgew\xE4hlte zeigen",
  exShowMore: "Weitere anzeigen (%count%)",
  exSumFilter: "%available% Aufgaben passen, %count% pro Runde.",
  exSumTasks: "%available% Aufgaben ausgew\xE4hlt, %count% pro Runde.",
  exSumWaits: "Das sind zu wenige: Die \xDCbung startet erst, wenn genug Aufgaben passen.",
  exSumShort: "Eine Runde hat dann nur %available% Aufgaben.",
  exSumOutside: "%count% davon liegen au\xDFerhalb der Treffer oben.",
  exSaveAssign: "Speichern und Kind zuteilen",
  exSaveOnly: "Nur speichern",
  exFromTasks: "\xDCbung daraus erstellen",
  exLegacySets: "Beachtet noch die Kinder-H\xE4kchen an den Aufgabens\xE4tzen. Einmal bearbeiten und speichern, dann z\xE4hlt nur die Zuteilung.",
  exLegacyForm: "Bisher bekam ein Kind hier nur Aufgaben aus S\xE4tzen, die f\xFCr es angehakt sind. Nach dem Speichern bekommt jedes zugeteilte Kind alle Treffer unten."
};
var EXERCISES_EN = {
  tabExercises: "Exercises",
  exHowTitle: "How exercises work",
  exHowTasks: "An exercise says which tasks come up: every match of a filter (e.g. the subject mathematics) or single ticked tasks.",
  exHowNote: "LernTausch draws the tasks of a round from them. Only the first try counts. At the end there is a grade from 1 to 6; the assignment says which grade passes.",
  exHowOnly: "Which child practises is decided under \u201CAssignments\u201D alone. Expired tasks do not count as wrong.",
  exListTitle: "Exercises",
  exNone: "No exercise yet. Create one.",
  exNew: "New exercise",
  exEdit: "Edit",
  exSave: "Save",
  exCancel: "Cancel",
  exDelete: "Delete",
  exDeleteConfirm: "Delete the exercise \u201C%name%\u201D? Its progress is lost, the tasks stay.",
  exSaved: "Exercise \u201C%name%\u201D saved.",
  exDeleted: "Exercise deleted.",
  exName: "Name of the exercise",
  exSource: "Tasks",
  exSourceFilter: "Every match",
  exSourceTasks: "Pick single tasks",
  exAny: "any",
  exGrade: "Class",
  exTags: "Topics",
  exFilterHint: "Empty fields do not narrow anything.",
  exClearTasks: "Clear",
  exCount: "Tasks per round",
  exRepeat: "Repeat",
  exRepeatOnce: "Once: it ends when passed",
  exRepeatAgain: "Again and again: a passed round starts the next one",
  exRetry: "Waiting time after \u201Cnot passed\u201D (minutes)",
  exRetryHint: "0: at once. A restart draws new tasks when there are enough.",
  exRetryNever: "With \u201COnce\u201D, 0 means: no new try.",
  exApproval: "Confirmation",
  exApprovalYes: "A parent confirms every answer",
  exApprovalNo: "Without confirmation",
  exShort: "Too few tasks for %name%: %available% match, %count% are needed. The exercise starts for this child once there are enough.",
  exNeedName: "Give the exercise a name.",
  exNeedTasks: "Choose at least one task.",
  exProgress: "%name%: %done% of %count% done, %right% right",
  exPassed: "%name%: passed (grade %grade%, %right% of %count% right)",
  exFailed: "%name%: not passed (grade %grade%, %right% of %count% right)",
  exNotStarted: "%name%: not started yet",
  exReset: "Restart",
  exResetDone: "Exercise reset for %name%.",
  exGoal: "Scope",
  exProgressTitle: "Progress",
  exFixedTasks: "%count% fixed tasks",
  exFilterAll: "all tasks",
  exRepeatDaily: "Daily: once a day",
  exRepeatWeekly: "Weekly: once a week",
  exRepeatMonthly: "Monthly: once a month",
  exPeriodWeekday: "A new week starts on",
  exPeriodDay: "A new month starts on day (1\u201328)",
  exPeriodTime: "at (HH:MM)",
  exPeriodHint: "The exercise can be passed once per period. An unfinished round expires at the end of the period: it does not count as \u201Cnot passed\u201D, and a new one starts.",
  exWeekdays: "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday",
  exPeriodDaily: "daily from %time%",
  exPeriodWeekly: "weekly from %day% %time%",
  exPeriodMonthly: "monthly from day %day% at %time%",
  exExpired: "%name%: last round expired (grade %grade%)",
  exHistory: "History",
  exHistoryNone: "No finished round yet.",
  exRunPassed: "passed",
  exRunFailed: "not passed",
  exRunExpired: "expired",
  exHistoryLine: "%date% \xB7 %name%: %status% (grade %grade%)",
  exSourceFilterHint: "New matching tasks join automatically",
  exSourceTasksHint: "Only the ticked tasks",
  exStepFind: "1. Find tasks",
  exStepTake: "2. Take them",
  exStepScope: "3. Scope",
  exAddMore: "more \u2026",
  exDropFilter: "Remove the filter \u201C%name%\u201D",
  exMatches: "%count% matches",
  exTickMatches: "Tick all %count% matches",
  exOnlyChosen: "Show ticked only",
  exShowMore: "Show more (%count%)",
  exSumFilter: "%available% tasks match, %count% per round.",
  exSumTasks: "%available% tasks ticked, %count% per round.",
  exSumWaits: "That is too few: the exercise starts once enough tasks match.",
  exSumShort: "A round then has only %available% tasks.",
  exSumOutside: "%count% of them are outside the matches above.",
  exSaveAssign: "Save and assign to a child",
  exSaveOnly: "Save only",
  exFromTasks: "Make an exercise of it",
  exLegacySets: "Still follows the children ticked on the task sets. Edit and save it once, then only the assignment counts.",
  exLegacyForm: "Until now a child only got tasks here from sets ticked for it. After saving, every assigned child gets all matches below."
};
function snake3(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var EXERCISE_STRING_NAMES = Object.keys(EXERCISES_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake3(field) }),
  {}
);

// src/panel-strings-reset.ts
var RESET_DE = {
  resetLink: "Werte zur\xFCcksetzen \u2026",
  resetTitle: "Werte zur\xFCcksetzen",
  resetHint: "Hier setzt du Werte eines Kindes zur\xFCck, zum Beispiel nach einem Test, um frisch zu beginnen. Einstellungen, Kinder, Aufgaben, \xDCbungen und Zuteilungen bleiben. Das Zur\xFCcksetzen l\xE4sst sich nicht r\xFCckg\xE4ngig machen.",
  resetChild: "Kind",
  resetPickChild: "Kind w\xE4hlen",
  resetNoChildren: "Es gibt noch kein Kind.",
  resetSubjectTitle: "Note eines Fachs zur\xFCcksetzen",
  resetSubjectText: "Entfernt alle \xDCbungsrunden des Kindes in diesem Fach, auch die laufende. Damit beginnt die Fachnote neu. Punkte und Abzeichen bleiben.",
  resetSubject: "Fach",
  resetPickSubject: "Fach w\xE4hlen",
  resetNoSubjects: "Dieses Kind hat noch keine \xDCbungsrunden in einem Fach.",
  resetSubjectButton: "Note zur\xFCcksetzen \u2026",
  resetSubjectConfirm: "Note von %name% im Fach \u201E%subject%\u201C wirklich zur\xFCcksetzen? %count% Runden werden gel\xF6scht.",
  resetSubjectDone: "Note von %name% im Fach \u201E%subject%\u201C zur\xFCckgesetzt (%count% Runden entfernt).",
  resetAllTitle: "Alle Werte eines Kindes zur\xFCcksetzen",
  resetAllText: "Entfernt alle \xDCbungsrunden, Aufgabenversuche, Punkte, Level, Serien, Abzeichen, freigeschaltete Privilegien und Sperren des Kindes. Name, Klasse, Konto und Aufgabenzuweisung bleiben. Belohnungen, die schon in ChoreOps stehen, bleiben dort unver\xE4ndert.",
  resetAllButton: "Alles zur\xFCcksetzen \u2026",
  resetAllConfirm: "Wirklich ALLE Werte von %name% zur\xFCcksetzen? Zur Best\xE4tigung tippe den Namen des Kindes.",
  resetAllTyped: "Name des Kindes",
  resetAllMismatch: "Der Name stimmt nicht. Tippe \u201E%name%\u201C, um das Zur\xFCcksetzen zu best\xE4tigen.",
  resetAllDone: "Alle Werte von %name% zur\xFCckgesetzt (%count% Runden entfernt).",
  resetYes: "Ja, zur\xFCcksetzen",
  resetCancel: "Abbrechen",
  resetBack: "Zur\xFCck",
  exResetConfirm: "\xDCbung f\xFCr %name% wirklich neu starten? Die laufende Runde und ihre Antworten gehen verloren."
};
var RESET_EN = {
  resetLink: "Reset values \u2026",
  resetTitle: "Reset values",
  resetHint: "Reset values of a child here, for example after a test, to start fresh. Settings, children, tasks, exercises and assignments stay. A reset cannot be undone.",
  resetChild: "Child",
  resetPickChild: "Choose a child",
  resetNoChildren: "There is no child yet.",
  resetSubjectTitle: "Reset the grade of a subject",
  resetSubjectText: "Removes all exercise rounds of the child in this subject, including the running one. The subject grade starts over. Points and badges stay.",
  resetSubject: "Subject",
  resetPickSubject: "Choose a subject",
  resetNoSubjects: "This child has no exercise rounds in a subject yet.",
  resetSubjectButton: "Reset grade \u2026",
  resetSubjectConfirm: "Really reset the grade of %name% in \u201C%subject%\u201D? %count% rounds will be deleted.",
  resetSubjectDone: "Grade of %name% in \u201C%subject%\u201D reset (%count% rounds removed).",
  resetAllTitle: "Reset all values of a child",
  resetAllText: "Removes all exercise rounds, task attempts, points, level, streaks, badges, unlocked privileges and lockouts of the child. Name, class, account and task assignment stay. Rewards already in ChoreOps stay there unchanged.",
  resetAllButton: "Reset everything \u2026",
  resetAllConfirm: "Really reset ALL values of %name%? To confirm, type the child's name.",
  resetAllTyped: "Name of the child",
  resetAllMismatch: "The name does not match. Type \u201C%name%\u201D to confirm the reset.",
  resetAllDone: "All values of %name% reset (%count% rounds removed).",
  resetYes: "Yes, reset",
  resetCancel: "Cancel",
  resetBack: "Back",
  exResetConfirm: "Restart the exercise for %name%? The running round and its answers are lost."
};
function snake4(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var RESET_STRING_NAMES = Object.keys(RESET_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake4(field) }),
  {}
);

// src/panel-strings-people.ts
var PEOPLE_DE = {
  navMenu: "Men\xFC von Home Assistant \xF6ffnen",
  navBack: "Zur\xFCck zur \xDCbersicht",
  navHome: "Zur Startseite von Home Assistant",
  pplStart: "Beginne mit einem Kind.",
  pplAddChild: "Kind hinzuf\xFCgen",
  pplAddParent: "Elternteil hinzuf\xFCgen",
  pplNewChild: "Neues Kind",
  pplNewParent: "Neues Elternteil",
  pplEdit: "Bearbeiten",
  pplEditTitle: "%name% bearbeiten",
  pplSave: "Speichern",
  pplCancel: "Abbrechen",
  pplSaved: "%name% gespeichert.",
  pplPickAccount: "Konto w\xE4hlen",
  pplNoNotify: "keine Benachrichtigung",
  pplGradeFromYear: "aus dem Geburtsjahr",
  pplOwnView: "Eigene Ansicht",
  pplChildHint: "Der Name kommt vom Konto. Die Klasse z\xE4hlt jedes Jahr am 1. September von selbst hoch.",
  pplParentHint: "Ein Elternteil darf Antworten und Belohnungen best\xE4tigen.",
  pplAccountHint: "Konto nicht in der Liste? Lege es in Home Assistant unter \u201EPersonen\u201C an. Bereits vergebene Konten und, bei Kindern, Administratoren stehen nicht zur Wahl.",
  pplOpenAccounts: "Personen \xF6ffnen",
  pplRemoveHint: "Entfernen kannst du Kinder und Eltern in den Einstellungen der Integration.",
  pplNeedAccount: "W\xE4hle ein Konto.",
  pplNeedClass: "Gib die Klasse oder das Geburtsjahr an.",
  pplBadYear: "Das Geburtsjahr passt zu keiner Klasse von 1 bis 12. Pr\xFCfe es oder w\xE4hle die Klasse.",
  pplChildIsParent: "Dieses Konto geh\xF6rt einem Elternteil und kann kein Kind sein.",
  pplParentIsChild: "Dieses Konto geh\xF6rt einem Kind und kann kein Elternteil sein.",
  pplChildExists: "F\xFCr dieses Konto oder diesen Namen gibt es schon ein Kind.",
  pplParentExists: "Dieses Konto ist schon als Elternteil eingerichtet.",
  pplNotifyTaken: "Diese Benachrichtigung nutzt schon ein anderes Kind."
};
var PEOPLE_EN = {
  navMenu: "Open the Home Assistant menu",
  navBack: "Back to the overview",
  navHome: "To the Home Assistant start page",
  pplStart: "Start with a child.",
  pplAddChild: "Add child",
  pplAddParent: "Add parent",
  pplNewChild: "New child",
  pplNewParent: "New parent",
  pplEdit: "Edit",
  pplEditTitle: "Edit %name%",
  pplSave: "Save",
  pplCancel: "Cancel",
  pplSaved: "%name% saved.",
  pplPickAccount: "Choose an account",
  pplNoNotify: "no notification",
  pplGradeFromYear: "from the birth year",
  pplOwnView: "Own view",
  pplChildHint: "The name comes from the account. The class moves up by itself every 1 September.",
  pplParentHint: "A parent may confirm answers and rewards.",
  pplAccountHint: "Account not on the list? Create it in Home Assistant under \u201CPeople\u201D. Accounts already in use and, for children, administrators are not offered.",
  pplOpenAccounts: "Open people",
  pplRemoveHint: "You can remove children and parents in the settings of the integration.",
  pplNeedAccount: "Choose an account.",
  pplNeedClass: "Enter the class or the birth year.",
  pplBadYear: "The birth year fits no class from 1 to 12. Check it or choose the class.",
  pplChildIsParent: "This account belongs to a parent and cannot be a child.",
  pplParentIsChild: "This account belongs to a child and cannot be a parent.",
  pplChildExists: "There is already a child for this account or this name.",
  pplParentExists: "This account is already set up as a parent.",
  pplNotifyTaken: "Another child already uses this notification."
};
function snake5(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var PEOPLE_STRING_NAMES = Object.keys(PEOPLE_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake5(field) }),
  {}
);

// src/panel-strings-assignments.ts
var ASSIGNMENTS_DE = {
  tabAssignments: "Zuteilungen",
  asHowTitle: "So funktionieren Zuteilungen",
  asHowText: "Eine Zuteilung sagt, wer welche \xDCbung bekommt: f\xFCr wie lange, wof\xFCr und ab welcher Note die \xDCbung bestanden ist. Ohne Zuteilung bekommt ein Kind keine \xDCbung.",
  asListTitle: "Zuteilungen",
  asNone: "Noch keine Zuteilung. Lege eine an.",
  asNew: "Neue Zuteilung",
  asEdit: "Bearbeiten",
  asSave: "Speichern",
  asCancel: "Abbrechen",
  asDelete: "L\xF6schen",
  asDeleteConfirm: "Zuteilung \u201E%name%\u201C l\xF6schen? Die \xDCbung selbst bleibt.",
  asSaved: "Zuteilung \u201E%name%\u201C gespeichert.",
  asDeleted: "Zuteilung gel\xF6scht.",
  asExercise: "\xDCbung",
  asChild: "Kind",
  asReward: "Belohnung",
  asRewardNone: "keine",
  asRewardNew: "oder neue Belohnung",
  asRewardHint: "Eine neue Belohnung wird beim Speichern angelegt. Mit ChoreOps verkn\xFCpfst du sie unter \u201EBelohnungen\u201C.",
  asPassGrade: "Bestanden ab Note",
  asPassGradeHint: "Die Note 1 ist die beste, die Note 6 die schlechteste. Bestanden ist, wenn die Note der \xDCbung gleich oder besser ist.",
  asStartDate: "Ab",
  asEndDate: "Bis",
  asDatesHint: "Leer: ohne Begrenzung. Au\xDFerhalb dieser Tage bekommt dein Kind die \xDCbung nicht.",
  asEnabled: "Aktiv",
  asPaused: "pausiert",
  asWindow: "Zeitraum",
  asNoWindow: "ohne Begrenzung",
  asNeedExercise: "W\xE4hle eine \xDCbung.",
  asNeedChild: "W\xE4hle ein Kind.",
  asGrades: "Noten",
  asGradeHint: "Die Fach-Note ist der Durchschnitt der letzten abgeschlossenen \xDCbungss\xE4tze.",
  asSubject: "Fach",
  asFrom: "ab %date%",
  asUntil: "bis %date%",
  asNoGrades: "Noch keine abgeschlossene \xDCbung: es gibt noch keine Note."
};
var ASSIGNMENTS_EN = {
  tabAssignments: "Assignments",
  asHowTitle: "How assignments work",
  asHowText: "An assignment says who gets which exercise: for how long, what for and from which grade the exercise is passed. Without an assignment a child gets no exercise.",
  asListTitle: "Assignments",
  asNone: "No assignment yet. Create one.",
  asNew: "New assignment",
  asEdit: "Edit",
  asSave: "Save",
  asCancel: "Cancel",
  asDelete: "Delete",
  asDeleteConfirm: "Delete the assignment \u201C%name%\u201D? The exercise itself stays.",
  asSaved: "Assignment \u201C%name%\u201D saved.",
  asDeleted: "Assignment deleted.",
  asExercise: "Exercise",
  asChild: "Child",
  asReward: "Reward",
  asRewardNone: "none",
  asRewardNew: "or a new reward",
  asRewardHint: "A new reward is created on saving. Connect it with ChoreOps under \u201CRewards\u201D.",
  asPassGrade: "Passed from grade",
  asPassGradeHint: "Grade 1 is the best, grade 6 the worst. The exercise is passed when its grade is equal or better.",
  asStartDate: "From",
  asEndDate: "Until",
  asDatesHint: "Empty: no limit. Outside these days your child does not get the exercise.",
  asEnabled: "Active",
  asNeedExercise: "Choose an exercise.",
  asNeedChild: "Choose a child.",
  asPaused: "paused",
  asWindow: "Period",
  asNoWindow: "without limit",
  asGrades: "Grades",
  asGradeHint: "The subject grade is the average of the last finished exercise rounds.",
  asSubject: "Subject",
  asFrom: "from %date%",
  asUntil: "until %date%",
  asNoGrades: "No finished exercise yet: there is no grade."
};
function snake6(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var ASSIGNMENT_STRING_NAMES = Object.keys(ASSIGNMENTS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake6(field) }),
  {}
);

// src/panel-strings-sets.ts
var TASK_SETS_DE = {
  taskSets: "Aufgabens\xE4tze",
  taskSetsHint: "Ein Kind bekommt genau die Aufgaben der aktiven S\xE4tze, die in seiner Spalte angehakt sind. \u201EAn Klasse anpassen\u201C gibt nur Aufgaben passend zur Klasse (\xB11), sonst alle des Satzes. Aufgaben ohne Satz bekommt niemand.",
  taskSetsFolder: "Ein Satz ist ein Ordner f\xFCr Aufgaben. Wer \xFCbt, legst du unter \u201EZuteilungen\u201C fest.",
  setDeleteFolder: "Aufgabensatz \u201E%name%\u201C l\xF6schen? Die Aufgaben bleiben erhalten. \xDCbungen, die nur diesen Satz nutzen, finden dann keine Aufgaben mehr.",
  noTaskSets: "Noch keine Aufgabens\xE4tze. Lege einen an und ordne ihm oben Aufgaben zu, oder importiere eine Datei mit Deck-Namen.",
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
  whoGetsHint: "Die S\xE4tze aus der Tabelle, abz\xFCglich der Aufgaben, die du f\xFCr ein Kind ausgeblendet hast (Aufgaben oben anhaken, \u201EF\xFCr Kind ausblenden\u201C).",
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
  taskSetsFolder: "A set is a folder of tasks. Who practises is decided under \u201CAssignments\u201D.",
  setDeleteFolder: "Delete the task set \u201C%name%\u201D? The tasks stay. Exercises that only use this set find no tasks any more.",
  noTaskSets: "No task sets yet. Create one and add tasks to it above, or import a file with a deck name.",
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
  whoGetsHint: "The sets of the table, minus the tasks you hid for a child (tick tasks above, \u201CHide for child\u201D).",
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
function snake7(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var TASK_SET_STRING_NAMES = Object.keys(TASK_SETS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake7(field) }),
  {}
);

// src/panel-strings-tasks.ts
var TASK_TOOLS_DE = {
  language: "Sprache",
  allLanguages: "Alle Sprachen",
  noLanguage: "Ohne Sprache",
  image: "Bild",
  solutionHint: "L\xF6sungshinweis",
  tip: "Tipp",
  title: "Titel",
  tagsManage: "Tags verwalten",
  tagsHint: "Tags ordnen Aufgaben zu, z. B. Bruchrechnen. Umbenennen, zusammenf\xFChren oder l\xF6schen gilt f\xFCr alle eigenen Aufgaben (und \xDCbungs-Filter). Die Tags des Katalogs sind fest.",
  noTags: "Noch keine Tags. Tags stehen im Feld \u201Etags\u201C einer Aufgabe, kommagetrennt.",
  tagRename: "Umbenennen",
  tagMerge: "Zusammenf\xFChren",
  tagNewName: "Neuer Name",
  tagMergeInto: "Zusammenf\xFChren mit Tag",
  tagApply: "\xDCbernehmen",
  preview: "Vorschau",
  previewHint: "So sieht das Kind die Aufgabe auf der Kinderkarte. Nichts wird gespeichert.",
  previewAnswer: "Antwort des Kindes",
  previewClose: "Schlie\xDFen",
  taskDetails: "Nur f\xFCr Eltern",
  taskId: "Kennung",
  moreFilters: "Weitere Filter und Ansicht",
  tagInvalid: "Ein Tag besteht aus Buchstaben, Ziffern und _ . - (ohne Leerzeichen, h\xF6chstens 40 Zeichen).",
  tagDeleteConfirm: "Tag \u201E%tag%\u201C von %count% Aufgaben entfernen?",
  tagRenamed: "Tag \u201E%tag%\u201C hei\xDFt jetzt \u201E%target%\u201C.",
  tagMerged: "Tag \u201E%tag%\u201C wurde mit \u201E%target%\u201C zusammengef\xFChrt.",
  tagDeleted: "Tag \u201E%tag%\u201C wurde entfernt.",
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
  solutionHint: "Solution hint",
  tip: "Tip",
  title: "Title",
  tagsManage: "Manage tags",
  tagsHint: "Tags group tasks, for example fractions. Rename, merge or delete applies to all your own tasks (and exercise filters). The catalog's tags are fixed.",
  noTags: 'No tags yet. Tags are the comma-separated "tags" field of a task.',
  tagRename: "Rename",
  tagMerge: "Merge",
  tagNewName: "New name",
  tagMergeInto: "Merge into tag",
  tagApply: "Apply",
  preview: "Preview",
  previewHint: "This is how the child sees the task on the child card. Nothing is saved.",
  previewAnswer: "The child's answer",
  previewClose: "Close",
  taskDetails: "For parents only",
  taskId: "Id",
  moreFilters: "More filters and view",
  tagInvalid: "A tag has letters, digits and _ . - only (no spaces, at most 40 characters).",
  tagDeleteConfirm: 'Remove the tag "%tag%" from %count% tasks?',
  tagRenamed: 'The tag "%tag%" is now "%target%".',
  tagMerged: 'The tag "%tag%" was merged into "%target%".',
  tagDeleted: 'The tag "%tag%" was removed.',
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
function snake8(field) {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}
var TASK_TOOL_STRING_NAMES = Object.keys(TASK_TOOLS_EN).reduce(
  (names2, field) => __spreadProps(__spreadValues({}, names2), { [field]: snake8(field) }),
  {}
);

// src/panel-i18n.ts
var PANEL_CATEGORY = "selector";
var PANEL_DOMAIN = "lerntausch";
var PANEL_BLOCK = "panel";
function panelKey(name) {
  return `component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${PANEL_BLOCK}.options.${name}`;
}
var PANEL_STRING_NAMES = __spreadProps(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues({}, TASK_TOOL_STRING_NAMES), TASK_SET_STRING_NAMES), REWARD_STRING_NAMES), EXERCISE_STRING_NAMES), RESET_STRING_NAMES), ASSIGNMENT_STRING_NAMES), PEOPLE_STRING_NAMES), NOTE_STRING_NAMES), {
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
  } catch (e6) {
    return { overrides };
  }
  for (const [field, name] of Object.entries(PANEL_STRING_NAMES)) {
    const value = localize(panelKey(name));
    if (value) overrides[field] = value;
  }
  const labels = (block, key) => {
    try {
      return localize(`component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${block}.options.${key}`) || "";
    } catch (e6) {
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
  async load(hass, language2) {
    if (this._language === language2) return false;
    this._language = language2;
    const { overrides, labels } = await loadPanelTranslations(hass);
    if (this._language !== language2) return false;
    this._overrides = overrides;
    this._labels = labels;
    return true;
  }
};

// src/panel-strings.ts
var DE2 = __spreadProps(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues({}, TASK_TOOLS_DE), TASK_SETS_DE), REWARDS_DE), NOTES_DE), EXERCISES_DE), RESET_DE), ASSIGNMENTS_DE), PEOPLE_DE), {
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
  tabOverview: "\xDCbersicht",
  tabChoreops: "ChoreOps",
  pages: "Bereiche",
  openSettings: "Einstellungen der Integration",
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
var EN2 = __spreadProps(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues(__spreadValues({}, TASK_TOOLS_EN), TASK_SETS_EN), REWARDS_EN), NOTES_EN), EXERCISES_EN), RESET_EN), ASSIGNMENTS_EN), PEOPLE_EN), {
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
  tabOverview: "Overview",
  tabChoreops: "ChoreOps",
  pages: "Sections",
  openSettings: "Integration settings",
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
function panelStringsFor(language2, overrides) {
  const base2 = (language2 || "en").toLowerCase().startsWith("de") ? DE2 : EN2;
  if (!overrides) return base2;
  const strings = __spreadValues({}, base2);
  for (const [field, value] of Object.entries(overrides)) {
    if (typeof value === "string" && value) {
      strings[field] = value;
    }
  }
  return strings;
}

// src/panel-dom.ts
function labelCells(root) {
  root.querySelectorAll("table").forEach((table) => {
    const names2 = Array.from(table.querySelectorAll("thead th")).map(
      (head) => {
        var _a6, _b2;
        return ((_b2 = (_a6 = head.dataset.label) != null ? _a6 : head.textContent) != null ? _b2 : "").replace(/\s+/g, " ").trim();
      }
    );
    table.querySelectorAll("tbody tr").forEach((row2) => {
      const cells = Array.from(row2.children);
      if (cells.some((cell) => cell.hasAttribute("colspan"))) return;
      cells.forEach((cell, index) => {
        if (names2[index]) cell.setAttribute("data-label", names2[index]);
      });
    });
  });
}
function revealTab(root) {
  const bar = root.querySelector(".tabs");
  const tab = bar == null ? void 0 : bar.querySelector('[aria-selected="true"]');
  if (!bar || !tab) return;
  bar.scrollLeft = tab.offsetLeft - bar.offsetLeft - (bar.clientWidth - tab.offsetWidth) / 2;
}

// src/panel-people.ts
var CMD_SAVE_CHILD = "lerntausch/save_child";
var CMD_SAVE_PARENT = "lerntausch/save_parent";
var EMPTY = {
  id: "",
  account: "",
  grade: "",
  birthYear: "",
  schoolType: "",
  notify: "",
  ownView: true
};
function childForm2(id, resolution) {
  var _a6, _b2, _c, _d, _e;
  const child = resolution.children.find((one) => one.id === id);
  return child && __spreadProps(__spreadValues({}, EMPTY), {
    id,
    account: child.account,
    grade: String((_a6 = child.grade) != null ? _a6 : ""),
    birthYear: String((_b2 = child.birthYear) != null ? _b2 : ""),
    schoolType: (_c = child.schoolType) != null ? _c : "",
    notify: (_e = (_d = resolution.people) == null ? void 0 : _d.childNotify[id]) != null ? _e : ""
  });
}
function parentForm(id, resolution) {
  const parent = resolution.parents.find((one) => one.id === id);
  return parent && __spreadProps(__spreadValues({}, EMPTY), {
    id,
    account: parent.account,
    notify: parent.notify.replace(/^notify\./, ""),
    ownView: parent.ownView
  });
}
function refusalText(message, strings) {
  var _a6;
  const known = {
    invalid_account: strings.pplNeedAccount,
    class_required: strings.pplNeedClass,
    invalid_birth_year: strings.pplBadYear,
    class_out_of_range: strings.pplBadYear,
    child_is_parent: strings.pplChildIsParent,
    parent_is_child: strings.pplParentIsChild,
    already_enrolled: strings.pplChildExists,
    already_configured: strings.pplParentExists,
    notify_target_taken: strings.pplNotifyTaken
  };
  return (_a6 = known[message.split(":", 1)[0]]) != null ? _a6 : message;
}
var PeopleEditor = class {
  constructor(kind, render, changed) {
    this.kind = kind;
    this.render = render;
    this.changed = changed;
    this.state = { busy: false };
  }
  set(patch) {
    this.state = __spreadValues(__spreadValues({}, this.state), patch);
    this.render();
  }
  /** A button of the page: ``new``, ``edit``, ``cancel`` or ``save``. */
  action(action, element, ctx) {
    var _a6;
    const fresh = { message: void 0, error: void 0 };
    if (action === "new") this.set(__spreadValues({ form: __spreadValues({}, EMPTY) }, fresh));
    else if (action === "edit") {
      const read = this.kind === "child" ? childForm2 : parentForm;
      this.set(__spreadValues({ form: read((_a6 = element.dataset.person) != null ? _a6 : "", ctx.resolution) }, fresh));
    } else if (action === "cancel") this.set(__spreadValues({ form: void 0 }, fresh));
    else if (action === "save") void this.save(ctx);
  }
  /** A field of the form changed; ``typing`` is an input event of a text field. */
  input(field, target2, typing) {
    var _a6;
    const form = this.state.form;
    if (!form || !(field in EMPTY) || field === "id") return;
    const value = field === "ownView" ? target2.checked : String((_a6 = target2.value) != null ? _a6 : "");
    const state = __spreadProps(__spreadValues({}, this.state), { form: __spreadProps(__spreadValues({}, form), { [field]: value }) });
    if (typing) this.state = state;
    else this.set(state);
  }
  /** The refusal of an incomplete form, in words; empty when it is complete. */
  check(form, strings) {
    if (!form.account) return strings.pplNeedAccount;
    if (this.kind === "parent") return "";
    const year = form.birthYear.trim();
    if (year && !/^\d{4}$/.test(year)) return strings.pplBadYear;
    return form.grade || year ? "" : strings.pplNeedClass;
  }
  message(form) {
    const shared = { ha_user_id: form.account, notify_service: form.notify || null };
    if (this.kind === "parent") {
      return __spreadProps(__spreadValues(__spreadValues({
        type: CMD_SAVE_PARENT
      }, form.id ? { parent_id: form.id } : {}), shared), {
        own_view: form.ownView
      });
    }
    return __spreadProps(__spreadValues(__spreadValues({
      type: CMD_SAVE_CHILD
    }, form.id ? { child_id: form.id } : {}), shared), {
      grade: form.grade ? Number(form.grade) : null,
      birth_year: form.birthYear.trim() ? Number(form.birthYear.trim()) : null,
      school_type: form.schoolType || null
    });
  }
  async save(ctx) {
    const form = this.state.form;
    if (!form || !ctx.hass || this.state.busy) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal, message: void 0 });
    const message = this.message(form);
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: void 0, error: void 0 });
    try {
      const saved = await ctx.hass.callWS(message);
      const text6 = ctx.strings.pplSaved.replace("%name%", () => {
        var _a6;
        return (_a6 = saved == null ? void 0 : saved.name) != null ? _a6 : "";
      });
      this.set({ busy: false, form: void 0, message: text6 });
      this.changed();
    } catch (error) {
      this.set({ busy: false, error: refusalText(errorMessage(error), ctx.strings) });
    }
  }
};

// src/panel.ts
var GET_CONFIG = "lerntausch/get_config";
var READ_TIMEOUT_MS = 1e4;
var LernTauschPanel = class extends i4 {
  constructor() {
    super(...arguments);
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
    /** Home Assistant is in its narrow (phone) layout and hides its sidebar. */
    this._narrow = false;
    /** The address of the panel while it is attached. */
    this._path = "";
    /** The search and filters of the task page. */
    this._taskQuery = defaultTaskQuery();
    /** The folded blocks (``data-fold``) the parent opened. */
    this._open = /* @__PURE__ */ new Set();
    /** The task exchange (AP81): an import that wrote reads the configuration again. */
    this._exchange = new TaskExchange(
      () => this._renderExchange(),
      () => void this._load(true)
    );
    /** The task generator: accepted tasks are imported, then the page reads again. */
    this._generator = new TaskGenerator(
      () => this._renderBlock(".task-generate", () => {
        var _a6;
        const view = this._view();
        return renderGenerate(this._generator.state, view.strings, (_a6 = view.aiEntities) != null ? _a6 : [], view.language, view.labels);
      }),
      () => void this._load(true)
    );
    /** The tag management: rename, merge, delete; a write reads again. */
    this._tags = new TagManager(
      () => this._renderBlock(".task-tags", () => renderTags(this._tags.state, this._resolution.tasks, this._view().strings)),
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
    /** The rewards, exercises and assignments pages: a write reads again. */
    this._rewards = new RewardEditor(() => this._rerender(), () => void this._load(true));
    this._exercises = new ExerciseEditor(
      () => this._rerender(),
      () => void this._load(true),
      (part) => this._renderPick(part),
      (exerciseId) => {
        this._assignments.start(exerciseId);
        this._showForm("assignments");
      }
    );
    this._reset = new ResetEditor(() => this._rerender(), () => void this._load(true));
    this._assignments = new AssignmentEditor(
      () => this._rerender(),
      () => void this._load(true)
    );
    /** The children and parents pages (v1.4.0): a write reads again. */
    this._children = new PeopleEditor("child", () => this._rerender(), () => void this._load(true));
    this._parents = new PeopleEditor("parent", () => this._rerender(), () => void this._load(true));
    /** The back button of the browser or the phone: show the page of the address. */
    this._onPopState = () => {
      if (location.pathname !== this._path) return;
      const tab = readTab();
      if (tab === this._tab) return;
      this._reset.leave();
      this._tab = tab;
      this._render();
    };
  }
  /**
   * The events of the panel come from the shadow root: the page renders its
   * buttons and fields with \`data-action\`, \`data-filter\` and friends.
   *
   * The shadow root is created by **Lit** -- with the first update, not in the
   * constructor -- so the listeners go there afterwards. A second
   * \`attachShadow\` would be an error.
   */
  firstUpdated() {
    const root = this.renderRoot;
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("input", (event) => this._onInput(event));
    root.addEventListener("change", (event) => this._onInput(event));
    root.addEventListener("keydown", (event) => this._onKeyDown(event));
    root.addEventListener("toggle", (event) => {
      var _a6;
      const fold2 = event.target;
      const name = (_a6 = fold2.dataset) == null ? void 0 : _a6.fold;
      if (!name) return;
      if (fold2.open) this._open.add(name);
      else this._open.delete(name);
    }, true);
  }
  /** The names of the columns and the tab in view: both need the finished DOM. */
  updated() {
    labelCells(this.renderRoot);
    revealTab(this.renderRoot);
  }
  /**
   * The panel was attached (again).
   *
   * The frontend keeps the element while the parent is on another page -- for
   * example adding a child under "Configure". Coming back reads the document
   * again, so the new child is there without pressing "Reload".
   */
  connectedCallback() {
    super.connectedCallback();
    this._path = location.pathname;
    window.addEventListener("popstate", this._onPopState);
    if (this._loaded) void this._load(true);
  }
  disconnectedCallback() {
    super.disconnectedCallback();
    window.removeEventListener("popstate", this._onPopState);
  }
  /** Home Assistant says whether it is in its narrow layout (a phone). */
  set narrow(narrow) {
    if (this._narrow === narrow) return;
    this._narrow = narrow;
    this._render();
  }
  /** Home Assistant hands the panel a fresh ``hass`` on every change. */
  set hass(hass) {
    var _a6, _b2;
    const wasConnected = ((_a6 = this._hass) == null ? void 0 : _a6.connected) !== false;
    if (((_b2 = this._hass) == null ? void 0 : _b2.dockedSidebar) !== hass.dockedSidebar) this._render();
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
    var _a6, _b2;
    const entryId = (_b2 = (_a6 = this._panel) == null ? void 0 : _a6.config) == null ? void 0 : _b2.config_entry_id;
    return typeof entryId === "string" && entryId.trim() !== "" ? entryId.trim() : void 0;
  }
  _language() {
    var _a6;
    return ((_a6 = this._hass) == null ? void 0 : _a6.language) || "en";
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
    var _a6;
    return {
      strings: panelStringsFor(this._language(), this._strings.overrides),
      resolution: this._resolution,
      // A page that is on screen stays there while it is read again.
      loading: (this._pending || this._waiting) && !this._loaded,
      refreshing: this._pending && this._loaded,
      open: this._open,
      error: this._error,
      noRights: this._noRights,
      language: this._language(),
      tab: this._tab,
      taskQuery: this._taskQuery,
      labels: this._strings.labels,
      exchange: this._exchange.state,
      tags: this._tags.state,
      generate: this._generator.state,
      aiEntities: aiTaskEntities(this._hass),
      imageError: this._imageError,
      manage: this._manager.state,
      preview: this._previewTask,
      rewards: this._rewards.state,
      exercises: this._exercises.state,
      assignments: this._assignments.state,
      reset: this._reset.state,
      childForm: this._children.state,
      parentForm: this._parents.state,
      bar: this._narrow || ((_a6 = this._hass) == null ? void 0 : _a6.dockedSidebar) === "always_hidden"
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
  /** What the assignments page needs for an action. */
  _assignmentContext() {
    return {
      hass: this._hass,
      entryId: this._entryId(),
      strings: this._view().strings,
      resolution: this._resolution
    };
  }
  /** Render the whole panel again, whatever the key says. */
  _rerender() {
    this._render();
  }
  /**
   * Render the panel.
   *
   * Lit decides whether a render is needed -- the panel only says that the
   * state changed. The markup comes from the page renderers (they are pure
   * functions and their tests stay).
   */
  render() {
    return b2`${o5(renderPanel(this._view()))}`;
  }
  /** Say that the state changed: Lit renders again. */
  _render() {
    this.requestUpdate();
  }
  /**
   * Render the results of the task page only.
   *
   * The toolbar stays as it is, so the search field keeps its focus and caret
   * while the parent types. Without the container the whole panel renders.
   */
  _renderResults() {
    void this.updateComplete.then(() => {
      var _a6;
      const container = (_a6 = this.shadowRoot) == null ? void 0 : _a6.querySelector(".task-results");
      if (!container) {
        this._render();
        return;
      }
      container.innerHTML = renderTaskResults(this._view());
      labelCells(container);
    });
  }
  /** Open or close the preview of a task; the focus stays on the button of its row. */
  _showPreview(taskId, focus) {
    this._previewTask = taskId;
    this._renderResults();
    void this.updateComplete.then(() => {
      var _a6;
      const buttons = this.renderRoot.querySelectorAll('[data-action="task-preview"]');
      (_a6 = Array.from(buttons).find((one) => one.dataset.task === focus)) == null ? void 0 : _a6.focus({ preventScroll: true });
    });
  }
  /** Render the exchange block only, so the pasted text keeps its caret. */
  _renderExchange() {
    this._renderBlock(".task-exchange", () => renderExchange(this._exchange.state, this._view().strings));
  }
  /** Render one block of the task page only; the whole panel when it is not there. */
  _renderBlock(selector, markup) {
    void this.updateComplete.then(() => {
      var _a6;
      const container = (_a6 = this.shadowRoot) == null ? void 0 : _a6.querySelector(selector);
      if (container) {
        container.innerHTML = markup();
        labelCells(container);
        return;
      }
      this._render();
    });
  }
  /** Render the head and the summary of the task picker, and its list when the tasks change. */
  _renderPick(part) {
    var _a6, _b2;
    const form = this._exercises.state.form;
    if (!form) return;
    const focus = (_b2 = (_a6 = this.shadowRoot) == null ? void 0 : _a6.activeElement) == null ? void 0 : _b2.dataset.exercise;
    this._renderBlock(".pick-head", () => renderPickHead(form, this._view()));
    if (part === "all") this._renderBlock(".pick-list", () => renderPickList(form, this._view()));
    this._renderBlock(".pick-sum", () => renderPickSummary(form, this._view()));
    if (focus !== "all" && focus !== "onlyChosen") return;
    void this.updateComplete.then(
      () => {
        var _a7;
        return (_a7 = this.renderRoot.querySelector(`[data-exercise="${focus}"]`)) == null ? void 0 : _a7.focus({ preventScroll: true });
      }
    );
  }
  /** Open the exercise form with tasks chosen on the task page. */
  _startExercise(patch) {
    this._exercises.start(patch);
    this._showForm("exercises");
  }
  /** Show a page with its form in view: the form stands below the list. */
  _showForm(tab) {
    this._showTab(tab);
    void this.updateComplete.then(
      () => {
        var _a6, _b2;
        return (_b2 = (_a6 = this.renderRoot.querySelector(".set-editor")) == null ? void 0 : _a6.scrollIntoView) == null ? void 0 : _b2.call(_a6, { block: "start" });
      }
    );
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
    var _a6, _b2, _c;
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
    else if ((action == null ? void 0 : action.startsWith("t-")) && element) {
      this._tags.action(action, element, this._hass, this._entryId(), this._view().strings);
    } else if (action === "m-exercise") this._startExercise(formOfTasks(this._manager.state.selected, this._resolution));
    else if (action === "m-set-exercise") this._startExercise(formOfSet((_a6 = element == null ? void 0 : element.dataset.set) != null ? _a6 : "", this._resolution));
    else if ((action == null ? void 0 : action.startsWith("m-")) && element) this._manager.action(action, element, this._manageContext());
    else if ((action == null ? void 0 : action.startsWith("r-")) && element) this._rewards.action(action, element, this._rewardContext());
    else if ((action == null ? void 0 : action.startsWith("x-")) && element) this._exercises.action(action, element, this._rewardContext());
    else if (action == null ? void 0 : action.startsWith("v-")) this._reset.action(action, __spreadProps(__spreadValues({}, this._rewardContext()), { language: this._language() }));
    else if ((action == null ? void 0 : action.startsWith("z-")) && element) this._assignments.action(action, element, this._assignmentContext());
    else if (((action == null ? void 0 : action.startsWith("c-")) || (action == null ? void 0 : action.startsWith("p-"))) && element) {
      const editor6 = action.startsWith("c-") ? this._children : this._parents;
      editor6.action(action.slice(2), element, this._rewardContext());
      if (editor6.state.form && /-(new|edit)$/.test(action)) this._showForm(this._tab);
    } else if (action === "menu") toggleMenu(this);
    else if (action === "back") {
      if (this._tab === "overview") navigate("/");
      else this._showTab("overview");
    } else if (action === "accounts") navigate(ACCOUNTS_PATH);
    else if (action === "filter-child") {
      this._taskQuery = __spreadProps(__spreadValues({}, this._taskQuery), { child: (_b2 = element == null ? void 0 : element.dataset.child) != null ? _b2 : "", page: 1 });
      this._render();
    } else if (action === "task-preview") {
      const id = element == null ? void 0 : element.dataset.task;
      this._showPreview(id && id !== this._previewTask ? id : void 0, id);
    } else if (action === "task-preview-close") {
      this._showPreview(void 0, this._previewTask);
    } else if (action === "filter-orphans") {
      this._taskQuery = __spreadProps(__spreadValues({}, defaultTaskQuery()), { group: this._taskQuery.group, set: NONE });
      this._render();
    } else if (action === "image-remove") void this._setImage((_c = element == null ? void 0 : element.dataset.task) != null ? _c : "", null);
    else if (action === "tab" && isPanelTab(element == null ? void 0 : element.dataset.tab)) this._showTab(element.dataset.tab);
    else if (action === "page") {
      this._taskQuery = __spreadProps(__spreadValues({}, this._taskQuery), { page: Number(element == null ? void 0 : element.dataset.page) || 1 });
      this._renderResults();
    } else if (action === "reset-filters") {
      this._taskQuery = __spreadProps(__spreadValues({}, defaultTaskQuery()), { group: this._taskQuery.group, pageSize: this._taskQuery.pageSize });
      this._render();
    } else if (action === "settings") {
      event.preventDefault();
      navigate(SETTINGS_PATH);
    }
  }
  /** The arrow keys walk the tab bar, as a tab list is expected to. */
  _onKeyDown(event) {
    const key = event.key;
    if (key !== "ArrowLeft" && key !== "ArrowRight" && key !== "Home" && key !== "End") return;
    const target2 = event.target;
    const tab = target2 == null ? void 0 : target2.closest('[role="tab"]');
    if (!tab) return;
    const tabs = Array.from(this.renderRoot.querySelectorAll('[role="tab"]'));
    const index = tabs.indexOf(tab);
    if (index < 0) return;
    event.preventDefault();
    let next = index;
    if (key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
    else if (key === "ArrowRight") next = (index + 1) % tabs.length;
    else if (key === "Home") next = 0;
    else next = tabs.length - 1;
    const name = tabs[next].dataset.tab;
    if (!isPanelTab(name) || name === "reset") return;
    this._showTab(name);
    void this.updateComplete.then(() => {
      var _a6;
      (_a6 = this.renderRoot.querySelector(`[role="tab"][data-tab="${name}"]`)) == null ? void 0 : _a6.focus();
    });
  }
  /** Show one page and remember it in the URL's hash. */
  _showTab(tab) {
    if (tab !== "reset") this._reset.leave();
    const from = this._tab;
    this._tab = tab;
    if (tab !== from) writeTab(tab, from);
    this._render();
  }
  /** A filter of the task page changed. */
  _onInput(event) {
    var _a6, _b2, _c, _d, _e, _f, _g, _h, _i, _j;
    const target2 = event.target;
    const exchange = (_a6 = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _a6.exchange;
    if (target2 && exchange) {
      this._onExchangeInput(exchange, target2, event.type);
      return;
    }
    if (target2 && ((_b2 = target2.dataset) == null ? void 0 : _b2.tags) === "target") {
      if (event.type === "input") this._tags.setTarget(String((_c = target2.value) != null ? _c : ""));
      return;
    }
    const gen = (_d = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _d.gen;
    if (target2 && gen) {
      this._generator.set(gen, target2);
      return;
    }
    const manage = (_e = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _e.manage;
    if (target2 && manage) {
      this._manager.input(manage, target2, this._manageContext(), event.type);
      return;
    }
    const { reward, exercise, assignment, reset, person } = (_f = target2 == null ? void 0 : target2.dataset) != null ? _f : {};
    if (target2 && (reward || exercise || assignment || reset || person)) {
      const typing = target2.tagName === "INPUT" && target2.type === "text";
      if (event.type !== (typing ? "input" : "change")) return;
      if (reset) this._reset.input(reset, target2, typing);
      else if (exercise) this._exercises.input(exercise, target2, typing, this._rewardContext());
      else if (assignment) this._assignments.input(assignment, target2, typing);
      else if (person) (this._tab === "children" ? this._children : this._parents).input(person, target2, typing);
      else if (reward) this._rewards.input(reward, target2, this._rewardContext());
      return;
    }
    const image = (_g = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _g.image;
    if (target2 && image) {
      const file = (_h = target2.files) == null ? void 0 : _h[0];
      if (event.type === "change" && file) void this._setImage(image, file);
      return;
    }
    const filter = (_i = target2 == null ? void 0 : target2.dataset) == null ? void 0 : _i.filter;
    if (!target2 || !filter) return;
    const value = String((_j = target2.value) != null ? _j : "");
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
    var _a6, _b2;
    if (field === "text" && type === "input") {
      this._exchange.setText(String((_a6 = target2.value) != null ? _a6 : ""));
    } else if (field === "file" && type === "change") {
      const file = (_b2 = target2.files) == null ? void 0 : _b2[0];
      if (file) readExchangeFile(file, this._exchange);
    }
  }
};

// src/registration.ts
function upsertEntry(list2, entry) {
  const index = list2.findIndex((one) => one.type === entry.type);
  if (index >= 0) {
    list2[index] = entry;
    return;
  }
  list2.push(entry);
}
function pruneEntries(list2, keep, prefix) {
  var _a6;
  const removed = [];
  for (let index = list2.length - 1; index >= 0; index -= 1) {
    const type = ((_a6 = list2[index]) == null ? void 0 : _a6.type) || "";
    if (!type.startsWith(prefix)) continue;
    if (keep.includes(type)) continue;
    removed.unshift(type);
    list2.splice(index, 1);
  }
  return removed;
}
function defineOnce(registry, tag, define) {
  if (registry.get(tag)) return false;
  define();
  return true;
}

// src/index.ts
defineOnce(
  customElements,
  CHILD_CARD_TYPE,
  () => customElements.define(CHILD_CARD_TYPE, LernTauschChildCard)
);
defineOnce(
  customElements,
  CHILD_CARD_EDITOR,
  () => customElements.define(CHILD_CARD_EDITOR, LernTauschChildCardEditor)
);
defineOnce(
  customElements,
  PARENT_CARD_TYPE,
  () => customElements.define(PARENT_CARD_TYPE, LernTauschParentCard)
);
defineOnce(
  customElements,
  CARD_TYPE,
  () => customElements.define(CARD_TYPE, LernTauschLegacyCard)
);
defineOnce(
  customElements,
  FEATURE_TYPE,
  () => customElements.define(FEATURE_TYPE, LernTauschProgressFeature)
);
defineOnce(
  customElements,
  PANEL_TYPE,
  () => customElements.define(PANEL_TYPE, LernTauschPanel)
);
var browserWindow = window;
var customCards = browserWindow.customCards || [];
browserWindow.customCards = customCards;
var language = navigator.language;
upsertEntry(customCards, {
  type: CHILD_CARD_TYPE,
  name: "LernTausch \u2013 Kind",
  // The description follows the language of the browser (AP50): it used to be
  // a hard-wired English sentence, so a German dashboard offered an English
  // card.
  description: pickerDescription(language),
  preview: false,
  // The version is in the URL, so a card that is loaded out of a stale module
  // still points a user at the docs of the build they actually got.
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`,
  // "Add card → by entity" with a LernTausch sensor offers this card, set
  // to the child of that sensor -- before, only foreign cards showed up.
  getEntitySuggestion: (hass, entityId) => childCardSuggestion(hass, entityId, CHILD_CARD_TYPE)
});
upsertEntry(customCards, {
  type: PARENT_CARD_TYPE,
  name: "LernTausch \u2013 Eltern",
  description: parentDescription(language),
  preview: false,
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`,
  getEntitySuggestion: (hass, entityId) => parentCardSuggestion(hass, entityId, PARENT_CARD_TYPE)
});
var CURRENT_CARD_TYPES = [CHILD_CARD_TYPE, PARENT_CARD_TYPE];
function prunePicker() {
  pruneEntries(customCards, CURRENT_CARD_TYPES, `custom:${DOMAIN}-`);
}
if (document.readyState === "complete") {
  window.setTimeout(prunePicker, 0);
} else {
  window.addEventListener("load", prunePicker);
}
function parentDescription(language2) {
  return (language2 || "en").toLowerCase().startsWith("de") ? "Offene Freigaben und der Stand aller Kinder" : "Open approvals and the progress of every child";
}
var customCardFeatures = browserWindow.customCardFeatures || [];
browserWindow.customCardFeatures = customCardFeatures;
upsertEntry(customCardFeatures, {
  type: FEATURE_TYPE,
  name: "LernTausch",
  isSupported: isProgressSupported,
  // The feature has no options of its own: it shows the status sensor the
  // card is about.
  configurable: false
});
pruneEntries(customCardFeatures, [FEATURE_TYPE], `custom:${DOMAIN}-`);
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
lit-html/directive.js:
lit-html/directives/unsafe-html.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/

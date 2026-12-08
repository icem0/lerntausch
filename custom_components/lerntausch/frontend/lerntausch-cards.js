/*! LernTausch dashboard module -- built from frontend/src by tsup.
 * Version 0.3.2: the integration registers it as
 * /lerntausch/frontend/lerntausch-cards.js?v=0.3.2, and that query is the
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
  pin: "PIN",
  unlock: "Entsperren",
  wrongPin: "Falsche PIN.",
  error: "Fehler",
  loading: "Lade \u2026",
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
  pin: "PIN",
  unlock: "Unlock",
  wrongPin: "Wrong PIN.",
  error: "Error",
  loading: "Loading \u2026",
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
var SCHOOL_TYPE_LABELS = {
  mittelschule: "Mittelschule",
  realschule: "Realschule",
  gymnasium: "Gymnasium"
};
function schoolTypeLabel(key) {
  const label = SCHOOL_TYPE_LABELS[key];
  return label === void 0 ? key : label;
}
var FORM_LABELS = {
  child_id: { de: "Kind-ID", en: "Child id" },
  pin: { de: "PIN (optional)", en: "PIN (optional)" },
  title: { de: "Titel (optional)", en: "Title (optional)" }
};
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
  input { flex: 1; min-width: 0; padding: 10px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font-size: 1rem; }
  button { padding: 10px 14px; border-radius: 8px; border: 1px solid var(--primary-color); background: var(--primary-color); color: var(--text-primary-color); font-size: 1rem; cursor: pointer; }
  button.secondary { background: transparent; color: var(--primary-color); }
  button:disabled { opacity: 0.6; cursor: default; }
  .verdict.ok { color: var(--success-color, #2e7d32); font-weight: 600; }
  .verdict.no { color: var(--error-color); font-weight: 600; }
  .locked, .error { color: var(--error-color); font-size: 0.95rem; }
  .muted { color: var(--secondary-text-color); }
`;
function stringsFor(language) {
  return (language || "en").toLowerCase().startsWith("de") ? DE : EN;
}
function configLabel(name, german) {
  const label = FORM_LABELS[name];
  return label ? german ? label.de : label.en : name;
}
function detectChildId(hass) {
  const entities = Object.values(hass.entities || {});
  const status = entities.find(
    (entity) => entity.platform === "lerntausch" && entity.translation_key === "status"
  );
  if (!(status == null ? void 0 : status.device_id)) return void 0;
  const device = (hass.devices || {})[status.device_id];
  const identifier = ((device == null ? void 0 : device.identifiers) || []).find(([domain]) => domain === "lerntausch");
  return identifier == null ? void 0 : identifier[1];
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

// src/card-state.ts
function resolveCardState(state, configuredChildId) {
  var _a;
  const viewer = trimmed(state == null ? void 0 : state.viewer);
  const configured = trimmed(configuredChildId);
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
    name: trimmed(child.name),
    grade: typeof child.grade === "number" ? child.grade : void 0,
    schoolType: trimmed(child.school_type),
    lockedUntil: typeof child.locked_until === "string" ? child.locked_until : null
  };
}
function statusFromChildView(status) {
  if (!status) return void 0;
  return {
    name: trimmed(status.child_name),
    grade: typeof status.grade === "number" ? status.grade : void 0,
    schoolType: trimmed(status.school_type),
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
    options: Array.isArray(newest.options) ? newest.options.filter((option) => typeof option === "string") : void 0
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
    options: Array.isArray(payload.options) ? payload.options.filter((option) => typeof option === "string") : void 0,
    attempts: newest.attempts_used,
    maxAttempts: newest.max_attempts
  };
}
function isOpenFor(challenge, childId) {
  return (challenge == null ? void 0 : challenge.child_id) === childId && typeof challenge.challenge_id === "string" && challenge.challenge_id.length > 0;
}
function trimmed(value) {
  return typeof value === "string" && value.trim() ? value.trim() : void 0;
}

// src/card-view.ts
function renderBody(view) {
  var _a;
  const { strings, challenge, busy } = view;
  if (!view.unlocked) {
    return `
      <form data-form="pin">
        <input data-input="pin" type="password" inputmode="numeric" placeholder="${escapeHtml(strings.pin)}" />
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
  let body = `<div class="question">${escapeHtml(challenge.question)}</div>`;
  if ((_a = challenge.options) == null ? void 0 : _a.length) {
    const buttons = challenge.options.map(
      (option) => `<button class="secondary" data-answer="${escapeHtml(option)}" ${busy ? "disabled" : ""}>${escapeHtml(option)}</button>`
    ).join("");
    return body + `<div class="options">${buttons}</div>`;
  }
  body += `
    <form data-form="answer">
      <input data-input="answer" autocomplete="off" placeholder="${escapeHtml(strings.answer)}"
        value="${escapeHtml(view.draft)}" ${busy ? "disabled" : ""} />
      <button type="submit" ${busy ? "disabled" : ""}>${escapeHtml(strings.submit)}</button>
    </form>`;
  return body;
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
  const verdict = view.verdict === void 0 ? "" : `<div class="verdict ${view.verdict ? "ok" : "no"}">${escapeHtml(
    view.verdict ? strings.correct : strings.wrong
  )}</div>`;
  const locked = (status == null ? void 0 : status.locked) && status.lockedUntil ? `<div class="locked">${escapeHtml(strings.locked)} ${escapeHtml(
    formatTime(status.lockedUntil, view.language)
  )}</div>` : "";
  const error = view.error ? `<div class="error">${escapeHtml(strings.error)}: ${escapeHtml(view.error)}</div>` : "";
  const grade = (status == null ? void 0 : status.grade) !== void 0 ? `<span class="grade">${escapeHtml(strings.grade)} ${status.grade}</span>` : "";
  const school = (status == null ? void 0 : status.schoolType) !== void 0 ? `<span class="school">${escapeHtml(strings.schoolType)} ${escapeHtml(
    schoolTypeLabel(status.schoolType)
  )}</span>` : "";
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
        ${verdict}
        ${error}
      </div>
    </ha-card>`;
}

// src/lerntausch-cards.ts
var CARD_TYPE = "lerntausch-cards";
var MODULE_VERSION = "0.3.2";
var LernTauschCardsCard = class extends HTMLElement {
  constructor() {
    super();
    this._unlocked = true;
    this._canOffer = false;
    this._draft = "";
    this._busy = false;
    this._subscribing = false;
    this._refreshing = false;
    this._renderKey = "";
    const root = this.attachShadow({ mode: "open" });
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("submit", (event) => this._onSubmit(event));
    root.addEventListener("input", (event) => {
      var _a;
      const target = event.target;
      if (((_a = target == null ? void 0 : target.dataset) == null ? void 0 : _a.input) === "answer") this._draft = target.value;
    });
  }
  static getStubConfig(hass) {
    const childId = hass ? detectChildId(hass) : void 0;
    return childId ? { child_id: childId } : {};
  }
  static getConfigForm() {
    const german = (navigator.language || "en").toLowerCase().startsWith("de");
    return {
      schema: [
        { name: "child_id", required: true, selector: { text: {} } },
        { name: "pin", selector: { text: { type: "password" } } },
        { name: "title", selector: { text: {} } }
      ],
      computeLabel: (schema) => configLabel(schema.name, german)
    };
  }
  setConfig(config) {
    var _a, _b;
    if (!config || typeof config !== "object") {
      throw new Error(`${CARD_TYPE}: a configuration object is required`);
    }
    if (config.child_id !== void 0 && typeof config.child_id !== "string") {
      throw new Error(`${CARD_TYPE}: child_id must be a string`);
    }
    this._config = __spreadProps(__spreadValues({}, config), {
      child_id: ((_a = config.child_id) == null ? void 0 : _a.trim()) || void 0,
      pin: ((_b = config.pin) == null ? void 0 : _b.trim()) || void 0
    });
    this._childId = this._config.child_id;
    this._unlocked = this._pinUnlocked();
    this._challenge = void 0;
    this._verdict = void 0;
    this._error = void 0;
    this._renderKey = "";
    if (this._hass) {
      this._resolveChild();
      this._render();
    }
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (!this._config) return;
    this._resolveChild();
    if (first) {
      void this._start();
    } else {
      this._updateFromEntities();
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
  _pinKey() {
    var _a;
    return `lerntausch-pin-${((_a = this._config) == null ? void 0 : _a.child_id) || this._childId || "unknown"}`;
  }
  _pinUnlocked() {
    var _a;
    if (!((_a = this._config) == null ? void 0 : _a.pin)) return true;
    try {
      return window.sessionStorage.getItem(this._pinKey()) === "1";
    } catch (e) {
      return false;
    }
  }
  _resolveChild() {
    var _a;
    if (!this._hass) return;
    if (!this._childId) {
      this._childId = ((_a = this._config) == null ? void 0 : _a.child_id) || detectChildId(this._hass);
    }
    if (!this._childId) return;
    const device = Object.values(this._hass.devices || {}).find(
      (candidate) => (candidate.identifiers || []).some(
        ([domain, identifier]) => domain === "lerntausch" && identifier === this._childId
      )
    );
    if (!device) return;
    for (const entity of Object.values(this._hass.entities || {})) {
      if (entity.device_id !== device.id || entity.platform !== "lerntausch") continue;
      if (entity.translation_key === "status") this._statusEntity = entity.entity_id;
    }
  }
  /**
   * The workflow facts of the status entity.
   *
   * Only the rotation is read here: the phase, the lockout state and the due
   * window of the open challenge. The **person** data -- the name, the class
   * and the school type -- is *not* in the attribute since AP35 (F9): an
   * entity attribute is visible to every browser user, a sibling included. That
   * data comes from the rights-filtered WebSocket view instead (see
   * `resolveCardState`).
   */
  _statusFromEntity() {
    if (!this._hass || !this._statusEntity) return void 0;
    const entity = this._hass.states[this._statusEntity];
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
  /**
   * Merge the workflow facts of the entity into the status.
   *
   * The entity knows the rotation; the person data comes from the view and
   * stays where it is.
   */
  _updateFromEntities() {
    var _a;
    const status = this._statusFromEntity();
    if (!status) return;
    this._status = __spreadProps(__spreadValues({}, (_a = this._status) != null ? _a : { phase: "", locked: false }), {
      phase: status.phase,
      locked: status.locked,
      attempts: status.attempts,
      maxAttempts: status.maxAttempts,
      dueAt: status.dueAt
    });
  }
  /**
   * Merge the person data of the view into the status.
   *
   * The name, the class, the school type and the end of the lockout are facts
   * about a *person*, so they travel in the rights-filtered WebSocket view
   * (AP35) and not in the shared entity attribute. They are replaced as a
   * whole -- a card that changes its child must not keep the old name.
   */
  _applyPersonStatus(person) {
    var _a, _b;
    this._person = person;
    this._status = __spreadProps(__spreadValues({}, (_a = this._status) != null ? _a : { phase: "", locked: false }), {
      name: person == null ? void 0 : person.name,
      grade: person == null ? void 0 : person.grade,
      schoolType: person == null ? void 0 : person.schoolType,
      lockedUntil: (_b = person == null ? void 0 : person.lockedUntil) != null ? _b : null
    });
  }
  async _start() {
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
    if (this._childId && message.child_id && message.child_id !== this._childId) return;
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
    var _a, _b, _c;
    if (!state) return;
    this._state = state;
    const resolved = resolveCardState(state, (_a = this._config) == null ? void 0 : _a.child_id);
    this._canOffer = resolved.canOffer;
    if (resolved.childId && resolved.childId !== this._childId) {
      this._adoptChild(resolved.childId);
    }
    this._applyPersonStatus(resolved.status);
    this._updateFromEntities();
    const previous = (_b = this._challenge) == null ? void 0 : _b.id;
    this._challenge = resolved.challenge;
    if (previous && ((_c = this._challenge) == null ? void 0 : _c.id) !== previous) {
      this._draft = "";
      if (this._challenge) this._verdict = void 0;
    }
  }
  /**
   * Point the card at another child.
   *
   * The status entity and the cached status belong to the child they were
   * read for, so both are dropped when the child changes -- otherwise the
   * card would show the previous child's name next to the new child's task.
   */
  _adoptChild(childId) {
    this._childId = childId;
    this._statusEntity = void 0;
    this._status = void 0;
    this._person = void 0;
    this._resolveChild();
  }
  _fail(error) {
    this._error = errorMessage(error);
    this._render();
  }
  _render() {
    var _a, _b, _c;
    const root = this.shadowRoot;
    if (!root) return;
    const status = this._status;
    const challenge = this._challenge;
    const unlocked = !((_a = this._config) == null ? void 0 : _a.pin) || this._unlocked;
    const key = JSON.stringify({
      status,
      challenge,
      verdict: this._verdict,
      error: this._error,
      unlocked,
      canOffer: this._canOffer,
      busy: this._busy,
      draft: this._draft,
      title: (_b = this._config) == null ? void 0 : _b.title,
      childId: this._childId
    });
    if (key === this._renderKey) return;
    this._renderKey = key;
    root.innerHTML = renderCard({
      strings: stringsFor(this._language()),
      status,
      challenge,
      title: (_c = this._config) == null ? void 0 : _c.title,
      childId: this._childId,
      unlocked,
      canOffer: this._canOffer,
      verdict: this._verdict,
      error: this._error,
      busy: this._busy,
      draft: this._draft,
      language: this._language()
    });
  }
  _onClick(event) {
    var _a, _b;
    const target = event.target;
    if (!target) return;
    const action = (_a = target.closest("[data-action]")) == null ? void 0 : _a.dataset.action;
    if (action === "offer") {
      void this._offer();
      return;
    }
    const answer = (_b = target.closest("[data-answer]")) == null ? void 0 : _b.dataset.answer;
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
      this._error = stringsFor(this._language()).wrongPin;
      this._render();
      return;
    }
    this._unlocked = true;
    this._error = void 0;
    try {
      window.sessionStorage.setItem(this._pinKey(), "1");
    } catch (e) {
    }
    this._render();
  }
  async _offer() {
    if (!this._hass || !this._childId || this._busy) return;
    this._busy = true;
    this._error = void 0;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/offer_challenge",
        child_id: this._childId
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
    const trimmed2 = answer.trim();
    if (!trimmed2) return;
    this._busy = true;
    this._error = void 0;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/submit_answer",
        challenge_id: this._challenge.id,
        answer: trimmed2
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
};

// src/index.ts
customElements.define(CARD_TYPE, LernTauschCardsCard);
var browserWindow = window;
var customCards = browserWindow.customCards || [];
browserWindow.customCards = customCards;
customCards.push({
  type: CARD_TYPE,
  name: "LernTausch",
  description: "Status, class, school type and the open challenge of one LernTausch child",
  preview: false,
  // The version is in the URL, so a card that is loaded out of a stale module
  // still points a user at the docs of the build they actually got.
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`
});

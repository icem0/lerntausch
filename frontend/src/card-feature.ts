/**
 * The LernTausch **card feature** -- the open half of AP21.
 *
 * A **card feature** is the small control at the bottom of a tile card: the
 * built-in ones are a brightness slider or a row of fan speeds. A feature is a
 * custom element, and the card creates it, hands it the ``hass`` object and the
 * **context** -- the entity the card is about -- and expects it to render
 * something or nothing. The feature picker of the card editor reads
 * ``window.customCardFeatures``, which is where this feature announces itself.
 *
 * This one shows the **progress** of the child whose status sensor the tile is
 * about: the phase in words, the attempts and the due window. It reads
 * ``hass.states`` and nothing else -- no round trip, no WebSocket, no rights
 * question: the attributes of a status sensor are the whitelist of AP35
 * (rule 2 of ``docs/WORKINGPLAN.md`` §5), so there is nothing in them that
 * may not be seen.
 *
 * The **render discipline** is the one of the card (rule 7): a render only
 * happens when something that is shown changed -- the card sets ``hass`` on
 * every change in the home, and a feature that re-rendered every time would
 * burn the browser for nothing.
 */

import { type Hass, escapeHtml, formatTime } from "./card-model";
import { loadDashboardText, textFor, type TextOverrides } from "./ui/i18n";

/** The tag of the feature: the type of the feature, without the ``custom:``. */
export const FEATURE_TYPE = "lerntausch-progress";

/** What the card tells the feature about the card it lives in. */
export interface FeatureContext {
  entity_id?: string;
  area_id?: string;
}

/** The configuration of the feature -- the card hands it over. */
export interface FeatureConfig {
  type: string;
}

/** The facts of a status sensor the feature shows. */
export interface StatusFacts {
  /** The phase of the rotation: ``offered``, ``locked_out``, ... */
  phase: string;
  /** The attempts the child **used** -- the one it is on comes next. */
  attempts?: number;
  /** The attempts the child has. */
  maxAttempts?: number;
  /** The moment the window of the open challenge ends. */
  dueAt?: string;
}

/**
 * Say whether the entity is a LernTausch status sensor.
 *
 * The attributes of a status sensor carry the whitelist of AP35 -- and the
 * phase is the one of them every status sensor has. A tile about another
 * entity therefore gets nothing from this feature.
 */
export function isProgressEntity(
  state: { attributes: Record<string, unknown> } | undefined,
): boolean {
  return typeof state?.attributes?.phase === "string";
}

/**
 * Say whether the feature works for the card it would go into.
 *
 * The feature picker only offers the feature when this is true, so it is
 * always defined: without it, the feature would be offered for every entity --
 * including the ones it does nothing for.
 */
export function isProgressSupported(
  hass: Hass | undefined,
  context: FeatureContext | undefined,
): boolean {
  const entityId = context?.entity_id;
  if (!hass || !entityId) return false;
  return isProgressEntity(hass.states[entityId]);
}

/** Read the facts of a status sensor -- ``undefined`` for any other entity. */
export function progressFacts(
  state: { attributes: Record<string, unknown> } | undefined,
): StatusFacts | undefined {
  if (!isProgressEntity(state)) return undefined;
  const attributes = state?.attributes || {};
  const attempts = attributes.attempts_used;
  const maxAttempts = attributes.max_attempts;
  const dueAt = attributes.challenge_due_at;
  return {
    phase: String(attributes.phase),
    attempts: typeof attempts === "number" ? attempts : undefined,
    maxAttempts: typeof maxAttempts === "number" ? maxAttempts : undefined,
    dueAt: typeof dueAt === "string" ? dueAt : undefined,
  };
}

/**
 * The key the render is guarded by.
 *
 * Only the facts that are shown belong into it: a change of the phase, of the
 * attempts or of the due window, and the language of the strings.
 */
export function progressKey(facts: StatusFacts | undefined, language?: string): string {
  if (!facts) return "";
  return [
    facts.phase,
    facts.attempts ?? "",
    facts.maxAttempts ?? "",
    facts.dueAt ?? "",
    language ?? "",
  ].join("|");
}

/** Render the facts of the child into the markup of the feature. */
export function renderProgress(
  facts: StatusFacts,
  strings: ReturnType<typeof textFor>["strings"],
  phases: ReturnType<typeof textFor>["phases"],
  language?: string,
): string {
  const phase = phases[facts.phase as keyof typeof phases] || facts.phase;
  const parts = [`<span class="phase">${escapeHtml(phase)}</span>`];
  if (typeof facts.attempts === "number" && typeof facts.maxAttempts === "number") {
    // The attribute counts the attempts the child **used** -- the one it is
    // on now comes next, exactly as on the child card ("Versuch 1/3" for a
    // fresh task). Without the step the tile showed "Versuch 0/3".
    parts.push(
      `<span>${escapeHtml(strings.attempts)} ${facts.attempts + 1}/${facts.maxAttempts}</span>`,
    );
  }
  if (facts.dueAt) {
    parts.push(
      `<span>${escapeHtml(strings.due)} ${escapeHtml(formatTime(facts.dueAt, language))}</span>`,
    );
  }
  return [
    "<style>",
    ":host{display:block}",
    ".row{display:flex;gap:12px;align-items:center;justify-content:center;",
    "min-height:var(--feature-height,42px);font-size:14px;color:var(--primary-text-color)}",
    ".phase{font-weight:600}",
    "</style>",
    `<div class="row">${parts.join("")}</div>`,
  ].join("");
}

/**
 * The feature element: ``custom:lerntausch-progress`` in the ``features:`` of
 * a tile card.
 *
 * It renders nothing when the entity of the card is not a status sensor --
 * that is what the feature picker promises the user.
 */
export class LernTauschProgressFeature extends HTMLElement {
  private _config?: FeatureConfig;
  private _hass?: Hass;
  private _context?: FeatureContext;
  private _renderKey = "";
  private _overrides?: TextOverrides;

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  setConfig(config: FeatureConfig): void {
    if (!config || typeof config !== "object") {
      throw new Error("Invalid configuration");
    }
    this._config = config;
    this._render();
  }

  set hass(hass: Hass) {
    this._hass = hass;
    // The strings of Home Assistant arrive asynchronously; the feature shows
    // its built-in fallback until they are there.
    void this._loadStrings();
    this._render();
  }

  set context(context: FeatureContext) {
    this._context = context;
    this._render();
  }

  private _language(): string {
    // The language of the browser is only a fallback: a card outside of a
    // browser (a test) has no `navigator`.
    const browser =
      typeof navigator === "undefined" ? undefined : navigator.language;
    return this._hass?.language || browser || "en";
  }

  private async _loadStrings(): Promise<void> {
    const hass = this._hass;
    if (!hass) return;
    this._overrides = await loadDashboardText(hass);
    this._renderKey = "";
    this._render();
  }

  private _render(): void {
    const root = this.shadowRoot;
    if (!root) return;
    const entityId = this._context?.entity_id;
    const state = entityId && this._hass ? this._hass.states[entityId] : undefined;
    const facts = progressFacts(state);
    const key = progressKey(facts, this._language());
    if (key === this._renderKey) return;
    this._renderKey = key;
    if (!this._config || !facts) {
      root.innerHTML = "";
      return;
    }
    const text = textFor(this._language(), this._overrides);
    root.innerHTML = renderProgress(facts, text.strings, text.phases, this._language());
  }
}

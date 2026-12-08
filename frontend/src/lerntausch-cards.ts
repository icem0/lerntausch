/**
 * LernTausch child card (AP19).
 *
 * A dashboard card is a custom element: Home Assistant calls `setConfig` when
 * the card is created or edited, and sets a fresh `hass` object on every change
 * in the home (`docs/dashboard_integration.md` §5). The card therefore:
 *
 *  - reads the child's name, class, school type, phase, attempts and due window
 *    from AP17's per-child `sensor.status` entity in `hass.states` -- no round
 *    trip;
 *  - opens **one** `lerntausch/subscribe_state` subscription for lifecycle
 *    events and refreshes the open challenge on those events, never per render
 *    (`docs/WORKINGPLAN.md` §5 rule 6);
 *  - offers a challenge and submits an answer through the integration's
 *    WebSocket commands, so the card and the actions UI cannot drift apart;
 *  - keeps the answers out of the browser: the only question text it ever sees
 *    is the one `ws_payload_filter` puts in the view (rule 2).
 *
 * The PIN is a card-level gate (WORKINGPLAN Q7): it compares what the user types
 * with the card's own `pin` option and never touches the WebSocket identity.
 */

import {
  type CardConfig,
  type ChallengeView,
  type Hass,
  type StatusView,
  type WireEvent,
  type WireState,
  configLabel,
  detectChildId,
  errorMessage,
  stringsFor,
} from "./card-model";
import { renderCard } from "./card-view";

/** The card type, which doubles as the custom element's tag name. */
export const CARD_TYPE = "lerntausch-cards";

/**
 * Version of this built module. It is the `?v=` cache handle the integration
 * registers (`custom_components/lerntausch/frontend_resources.py`).
 */
export const MODULE_VERSION = "0.3.0";

/**
 * The card element: `type: custom:lerntausch-cards` on a dashboard.
 *
 * A `setConfig` that throws is how Home Assistant shows an error card instead
 * of a blank one, so a missing `child_id` is rejected on the way in.
 */
export class LernTauschCardsCard extends HTMLElement {
  private _config?: CardConfig;
  private _hass?: Hass;
  private _childId?: string;
  private _statusEntity?: string;
  private _state?: WireState;
  private _status?: StatusView;
  private _challenge?: ChallengeView;
  private _verdict?: boolean;
  private _error?: string;
  private _unlocked = true;
  private _canOffer = false;
  private _draft = "";
  private _busy = false;
  private _unsub?: () => void;
  private _subscribing = false;
  private _refreshing = false;
  private _refreshTimer?: number;
  private _renderKey = "";

  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("submit", (event) => this._onSubmit(event));
    root.addEventListener("input", (event) => {
      const target = event.target as HTMLInputElement;
      if (target?.dataset?.input === "answer") this._draft = target.value;
    });
  }

  static getStubConfig(hass?: Hass): CardConfig {
    const childId = hass ? detectChildId(hass) : undefined;
    return childId ? { child_id: childId } : {};
  }

  static getConfigForm(): Record<string, unknown> {
    const german = (navigator.language || "en").toLowerCase().startsWith("de");
    return {
      schema: [
        { name: "child_id", required: true, selector: { text: {} } },
        { name: "pin", selector: { text: { type: "password" } } },
        { name: "title", selector: { text: {} } },
      ],
      computeLabel: (schema: { name: string }): string => configLabel(schema.name, german),
    };
  }

  setConfig(config: CardConfig): void {
    if (!config || typeof config !== "object") {
      throw new Error(`${CARD_TYPE}: a configuration object is required`);
    }
    if (config.child_id !== undefined && typeof config.child_id !== "string") {
      throw new Error(`${CARD_TYPE}: child_id must be a string`);
    }
    this._config = {
      ...config,
      child_id: config.child_id?.trim() || undefined,
      pin: config.pin?.trim() || undefined,
    };
    this._childId = this._config.child_id;
    this._unlocked = this._pinUnlocked();
    this._challenge = undefined;
    this._verdict = undefined;
    this._error = undefined;
    this._renderKey = "";
    if (this._hass) {
      this._resolveChild();
      this._render();
    }
  }

  set hass(hass: Hass) {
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

  connectedCallback(): void {
    if (this._hass && !this._unsub && !this._subscribing) void this._start();
  }

  disconnectedCallback(): void {
    if (this._refreshTimer) {
      window.clearTimeout(this._refreshTimer);
      this._refreshTimer = undefined;
    }
    this._unsub?.();
    this._unsub = undefined;
  }

  private _language(): string | undefined {
    return this._hass?.language || navigator.language;
  }

  private _pinKey(): string {
    return `lerntausch-pin-${this._childId || this._config?.child_id || "unknown"}`;
  }

  private _pinUnlocked(): boolean {
    if (!this._config?.pin) return true;
    try {
      return window.sessionStorage.getItem(this._pinKey()) === "1";
    } catch {
      return false;
    }
  }

  private _resolveChild(): void {
    if (!this._hass) return;
    if (!this._childId) {
      this._childId = this._config?.child_id || detectChildId(this._hass);
    }
    if (!this._childId) return;
    const device = Object.values(this._hass.devices || {}).find((candidate) =>
      (candidate.identifiers || []).some(
        ([domain, identifier]) => domain === "lerntausch" && identifier === this._childId,
      ),
    );
    if (!device) return;
    for (const entity of Object.values(this._hass.entities || {})) {
      if (entity.device_id !== device.id || entity.platform !== "lerntausch") continue;
      if (entity.translation_key === "status") this._statusEntity = entity.entity_id;
    }
  }

  private _statusFromEntity(): StatusView | undefined {
    if (!this._hass || !this._statusEntity) return undefined;
    const entity = this._hass.states[this._statusEntity];
    if (!entity) return undefined;
    const attributes = entity.attributes;
    return {
      phase: entity.state,
      name: typeof attributes.child_name === "string" ? attributes.child_name : undefined,
      grade: typeof attributes.grade === "number" ? attributes.grade : undefined,
      schoolType:
        typeof attributes.school_type === "string" ? attributes.school_type : undefined,
      locked: attributes.locked === true,
      lockedUntil: typeof attributes.locked_until === "string" ? attributes.locked_until : null,
      attempts: typeof attributes.attempts_used === "number" ? attributes.attempts_used : null,
      maxAttempts:
        typeof attributes.max_attempts === "number" ? attributes.max_attempts : null,
      dueAt:
        typeof attributes.challenge_due_at === "string" ? attributes.challenge_due_at : null,
    };
  }

  private _updateFromEntities(): void {
    const status = this._statusFromEntity();
    if (status) this._status = status;
  }

  private async _start(): Promise<void> {
    await this._subscribe();
    await this._refresh();
  }

  private async _subscribe(): Promise<void> {
    if (this._unsub || this._subscribing || !this._hass?.connection) return;
    this._subscribing = true;
    try {
      this._unsub = await this._hass.connection.subscribeMessage<WireEvent>(
        (message) => this._onEvent(message),
        { type: "lerntausch/subscribe_state" },
      );
    } catch (error) {
      this._fail(error);
    } finally {
      this._subscribing = false;
    }
  }

  private _onEvent(message: WireEvent): void {
    if (!message || message.type !== "lerntausch/state") return;
    if (this._childId && message.child_id && message.child_id !== this._childId) return;
    if (
      message.event === "graded" &&
      message.challenge_id &&
      message.challenge_id === this._challenge?.id
    ) {
      this._verdict = message.correct === true;
    }
    this._scheduleRefresh();
  }

  private _scheduleRefresh(): void {
    if (this._refreshTimer) return;
    this._refreshTimer = window.setTimeout(() => {
      this._refreshTimer = undefined;
      void this._refresh();
    }, 120);
  }

  private async _refresh(): Promise<void> {
    if (!this._hass || this._refreshing) return;
    this._refreshing = true;
    try {
      const state = await this._hass.callWS<WireState>({ type: "lerntausch/get_state" });
      this._applyState(state);
      this._error = undefined;
    } catch (error) {
      this._fail(error);
    } finally {
      this._refreshing = false;
    }
    this._render();
  }

  private _applyState(state: WireState): void {
    if (!state) return;
    this._state = state;
    this._updateFromEntities();
    this._canOffer = Array.isArray(state.children);
    const childId = this._childId || state.viewer;
    if (!childId) return;
    this._childId = childId;

    let challenge: ChallengeView | undefined;
    if (Array.isArray(state.open_challenges)) {
      const open = state.open_challenges.find((item) => Boolean(item?.challenge_id));
      if (open) {
        challenge = {
          id: String(open.challenge_id),
          kind: open.kind,
          question: String(open.question || ""),
        };
      }
    } else if (Array.isArray(state.challenges)) {
      const resolved = new Set(
        (state.results || []).map((result) => result.challenge_id).filter(Boolean),
      );
      const open = state.challenges
        .filter(
          (item) => item.child_id === childId && item.challenge_id && !resolved.has(item.challenge_id),
        )
        .pop();
      if (open) {
        const payload = open.task?.payload || {};
        challenge = {
          id: String(open.challenge_id),
          kind: open.task?.kind,
          question: typeof payload.question === "string" ? payload.question : "",
          options: Array.isArray(payload.options)
            ? payload.options.filter((option): option is string => typeof option === "string")
            : undefined,
          attempts: open.attempts_used,
          maxAttempts: open.max_attempts,
        };
      }
    }

    const previous = this._challenge?.id;
    this._challenge = challenge;
    if (previous && challenge?.id !== previous) {
      this._draft = "";
      if (challenge) this._verdict = undefined;
    }
  }

  private _fail(error: unknown): void {
    this._error = errorMessage(error);
    this._render();
  }

  private _render(): void {
    const root = this.shadowRoot;
    if (!root) return;
    const status = this._status;
    const challenge = this._challenge;
    const unlocked = !this._config?.pin || this._unlocked;
    const key = JSON.stringify({
      status,
      challenge,
      verdict: this._verdict,
      error: this._error,
      unlocked,
      canOffer: this._canOffer,
      busy: this._busy,
      draft: this._draft,
      title: this._config?.title,
      childId: this._childId,
    });
    if (key === this._renderKey) return;
    this._renderKey = key;
    root.innerHTML = renderCard({
      strings: stringsFor(this._language()),
      status,
      challenge,
      title: this._config?.title,
      childId: this._childId,
      unlocked,
      canOffer: this._canOffer,
      verdict: this._verdict,
      error: this._error,
      busy: this._busy,
      draft: this._draft,
      language: this._language(),
    });
  }

  private _onClick(event: Event): void {
    const target = event.target as HTMLElement | null;
    if (!target) return;
    const action = target.closest<HTMLElement>("[data-action]")?.dataset.action;
    if (action === "offer") {
      void this._offer();
      return;
    }
    const answer = target.closest<HTMLElement>("[data-answer]")?.dataset.answer;
    if (answer !== undefined) void this._submit(answer);
  }

  private _onSubmit(event: Event): void {
    event.preventDefault();
    const form = event.target as HTMLFormElement | null;
    if (!form) return;
    if (form.dataset.form === "answer") {
      void this._submit(this._draft);
    } else if (form.dataset.form === "pin") {
      const input = form.querySelector<HTMLInputElement>('[data-input="pin"]');
      this._unlock(input?.value || "");
    }
  }

  private _unlock(pin: string): void {
    if (!this._config?.pin || pin !== this._config.pin) {
      this._error = stringsFor(this._language()).wrongPin;
      this._render();
      return;
    }
    this._unlocked = true;
    this._error = undefined;
    try {
      window.sessionStorage.setItem(this._pinKey(), "1");
    } catch {
      // Private mode: the gate still unlocks for this element's lifetime.
    }
    this._render();
  }

  private async _offer(): Promise<void> {
    if (!this._hass || !this._childId || this._busy) return;
    this._busy = true;
    this._error = undefined;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/offer_challenge",
        child_id: this._childId,
      });
      this._verdict = undefined;
      this._draft = "";
    } catch (error) {
      this._fail(error);
    } finally {
      this._busy = false;
      this._render();
      this._scheduleRefresh();
    }
  }

  private async _submit(answer: string): Promise<void> {
    if (!this._hass || !this._challenge || this._busy) return;
    const trimmed = answer.trim();
    if (!trimmed) return;
    this._busy = true;
    this._error = undefined;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/submit_answer",
        challenge_id: this._challenge.id,
        answer: trimmed,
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
}

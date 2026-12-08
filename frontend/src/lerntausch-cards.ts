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
  type ChildStatus,
  type Hass,
  type StatusView,
  type WireEvent,
  type WireState,
  configLabel,
  detectChildId,
  errorMessage,
  stringsFor,
} from "./card-model";
import { resolveCardState } from "./card-state";
import { renderCard } from "./card-view";

/** The card type, which doubles as the custom element's tag name. */
export const CARD_TYPE = "lerntausch-cards";

/**
 * Version of this built module. It is the `?v=` cache handle the integration
 * registers (`custom_components/lerntausch/frontend_resources.py`).
 */
export const MODULE_VERSION = "0.3.1";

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
  /** The person data of the child, from the rights-filtered view (AP35). */
  private _person?: ChildStatus;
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
    // The scope is the **configured** child: it must not change when the card
    // adopts the viewer of a child view (AP47), or the unlock would be read
    // under one key and written under another -- the PIN would be asked again
    // after every reload.
    return `lerntausch-pin-${this._config?.child_id || this._childId || "unknown"}`;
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
  private _statusFromEntity(): StatusView | undefined {
    if (!this._hass || !this._statusEntity) return undefined;
    const entity = this._hass.states[this._statusEntity];
    if (!entity) return undefined;
    const attributes = entity.attributes;
    return {
      phase: entity.state,
      locked: attributes.locked === true,
      attempts: typeof attributes.attempts_used === "number" ? attributes.attempts_used : null,
      maxAttempts:
        typeof attributes.max_attempts === "number" ? attributes.max_attempts : null,
      dueAt:
        typeof attributes.challenge_due_at === "string" ? attributes.challenge_due_at : null,
    };
  }

  /**
   * Merge the workflow facts of the entity into the status.
   *
   * The entity knows the rotation; the person data comes from the view and
   * stays where it is.
   */
  private _updateFromEntities(): void {
    const status = this._statusFromEntity();
    if (!status) return;
    this._status = {
      ...(this._status ?? { phase: "", locked: false }),
      phase: status.phase,
      locked: status.locked,
      attempts: status.attempts,
      maxAttempts: status.maxAttempts,
      dueAt: status.dueAt,
    };
  }

  /**
   * Merge the person data of the view into the status.
   *
   * The name, the class, the school type and the end of the lockout are facts
   * about a *person*, so they travel in the rights-filtered WebSocket view
   * (AP35) and not in the shared entity attribute. They are replaced as a
   * whole -- a card that changes its child must not keep the old name.
   */
  private _applyPersonStatus(person?: ChildStatus): void {
    this._person = person;
    this._status = {
      ...(this._status ?? { phase: "", locked: false }),
      name: person?.name,
      grade: person?.grade,
      schoolType: person?.schoolType,
      lockedUntil: person?.lockedUntil ?? null,
    };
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
    // AP47: the wire document is the authority about *which* child the card
    // speaks for. A child view names its own child (`viewer`) and wins over
    // the configuration; a parent view is read for the configured child. The
    // offer button follows the role, not the mere existence of some child.
    //
    // The fallback is the *configuration*, never the id the entity registry
    // happens to name: with several children that guess is arbitrary, and a
    // card that shows an arbitrary child's task is exactly the bug (AP49
    // replaces the guess with a real picker).
    const resolved = resolveCardState(state, this._config?.child_id);
    this._canOffer = resolved.canOffer;
    if (resolved.childId && resolved.childId !== this._childId) {
      this._adoptChild(resolved.childId);
    }
    // The person data (name, class, school type) belongs to the child the
    // view names -- it comes from the rights-filtered view, not from the
    // shared entity attribute (AP35).
    this._applyPersonStatus(resolved.status);
    this._updateFromEntities();
    const previous = this._challenge?.id;
    this._challenge = resolved.challenge;
    if (previous && this._challenge?.id !== previous) {
      this._draft = "";
      if (this._challenge) this._verdict = undefined;
    }
  }

  /**
   * Point the card at another child.
   *
   * The status entity and the cached status belong to the child they were
   * read for, so both are dropped when the child changes -- otherwise the
   * card would show the previous child's name next to the new child's task.
   */
  private _adoptChild(childId: string): void {
    this._childId = childId;
    this._statusEntity = undefined;
    this._status = undefined;
    this._person = undefined;
    this._resolveChild();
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

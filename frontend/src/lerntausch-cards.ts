/**
 * LernTausch card (AP19, AP47-AP50, AP62).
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
 *
 * **The child** (AP48/AP49): the card is addressed by the status sensor of the
 * child -- the entity dropdown of the visual editor picks it, exactly as the
 * action menu does -- and the `child_id` is resolved from it (see
 * `card-child.ts`). The resolution never throws: a card whose child is not
 * known *yet* is a valid card that shows an empty state until the first
 * WebSocket document arrives.
 *
 * **The parent** (AP62): a parent document carries the answers that wait for a
 * confirmation (`pending_approvals`), a child document never does. When the
 * card is configured to show them (`show_approvals`), the card lists them
 * grouped by child and offers the two decisions -- `approve` and `deny` -- that
 * the backend commands expect. The child experience does not change: the
 * switch is off by default and a child never sees a waiting answer.
 */

import {
  CARD_TYPE,
  type CardConfig,
  type ChallengeView,
  type Hass,
  type WireEvent,
  type WireState,
  errorMessage,
  stringsFor,
} from "./card-model";
import { type ApprovalView, resolveApprovals } from "./card-approvals";
import { ChildBinding } from "./card-binding";
import { resolveStatistics } from "./card-statistics";
import { configForm, normalizeCardConfig, sameChild, stubConfig } from "./card-config";
import { CardStrings } from "./card-i18n";
import { pinUnlocked, rememberUnlock } from "./card-pin";
import { resolveCardState } from "./card-state";
import { type CardViewState, renderKey } from "./card-view";
import { renderInto } from "./card-render";

/** The card type, which doubles as the custom element's tag name. */
export { CARD_TYPE };

/**
 * Version of this built module. It is the `?v=` cache handle the integration
 * registers (`custom_components/lerntausch/frontend_resources.py`).
 */
export const MODULE_VERSION = "0.13.0";

/**
 * The card element: `type: custom:lerntausch-cards` on a dashboard.
 *
 * A `setConfig` that throws is how Home Assistant shows an error card instead
 * of a blank one -- so it refuses a **broken** configuration, but never a
 * missing child: the registries are loaded asynchronously and a card that
 * throws until they are there is the race AP49 is about.
 */
export class LernTauschCardsCard extends HTMLElement {
  private _config?: CardConfig;
  private _hass?: Hass;
  /** The child the card speaks for, with the status it shows (AP48). */
  private readonly _child = new ChildBinding();
  private _state?: WireState;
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
  /** The answers that wait for a confirmation (AP62). */
  private _approvals?: ApprovalView;
  /** The announced outcome of the last decision (AP62). */
  private _decision?: string;
  /**
   * The strings of Home Assistant (AP52).
   *
   * They arrive asynchronously: until they are there the card shows its
   * built-in fallback.
   */
  private readonly _strings = new CardStrings();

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
    // Only with exactly one child (AP48): with several children a guess would
    // show the wrong child, so the dropdown asks the user instead.
    return stubConfig(hass);
  }

  static getConfigForm(): Record<string, unknown> {
    const german = (navigator.language || "en").toLowerCase().startsWith("de");
    return configForm(german);
  }

  setConfig(config: CardConfig): void {
    const normalized = normalizeCardConfig(config);
    const previous = this._config;
    this._config = normalized;
    this._unlocked = pinUnlocked(normalized);
    this._error = undefined;
    // A card that is re-configured for the **same** child keeps its state: the
    // editor writes the resolved child id back into the configuration, and
    // that must not throw away the open task.
    if (previous && !sameChild(previous, normalized)) {
      this._challenge = undefined;
      this._verdict = undefined;
    }
    this._renderKey = "";
    if (this._hass) {
      this._resolveChild();
      this._render();
      // A card that is configured while the home is already running has to
      // open its subscription and read the state -- otherwise it would wait
      // for the next event that may never come.
      if (!this._unsub && !this._subscribing) void this._start();
    }
  }

  set hass(hass: Hass) {
    const first = !this._hass;
    this._hass = hass;
    if (!this._config) return;
    this._resolveChild();
    // The strings of Home Assistant (AP52) are loaded **asynchronously**:
    // the card shows its built-in fallback until they arrive, and renders
    // again with them.
    void this._loadStrings();
    if (first) {
      void this._start();
    } else {
      this._child.updateFromEntities(this._hass);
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

  /**
   * Load the strings of the card from Home Assistant (AP52).
   *
   * The load is **asynchronous**: the card keeps its built-in fallback until
   * the translations have arrived, and renders again once they are there.
   * A load that fails leaves the fallback in place -- a card in English is
   * better than a card in nothing.
   */
  private async _loadStrings(): Promise<void> {
    const hass = this._hass;
    if (!hass) return;
    if (!(await this._strings.load(hass, this._language() || "en"))) return;
    this._renderKey = "";
    this._render();
  }

  /**
   * Find the child the card speaks for and name it in the configuration.
   *
   * The resolution itself lives in `card-binding.ts`; what is left here is the
   * writing back into the configuration, because that is a DOM event.
   */
  private _resolveChild(): void {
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
  private _publishChildId(childId: string): void {
    if (!this._config || this._config.child_id === childId) return;
    const config: CardConfig = { ...this._config, child_id: childId };
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config },
        bubbles: true,
        composed: true,
      }),
    );
  }

  private async _start(): Promise<void> {
    // The PIN gate is not only a display gate (AP41): while the card is
    // locked, nothing is read at all -- neither the subscription nor the
    // state. Before, the data was fetched anyway and the gate only hid it,
    // so a child with the dashboard open saw everything in the developer
    // tools.
    if (!pinUnlocked(this._config)) return;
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
    if (this._child.childId && message.child_id && message.child_id !== this._child.childId) {
      return;
    }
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
    // The fallback is the *resolved* child -- the one the entity dropdown
    // named (AP48) -- and never the id the entity registry happens to name:
    // with several children that guess is arbitrary, and a card that shows an
    // arbitrary child's task is exactly the bug AP49 is about.
    this._resolveChild();
    const resolved = resolveCardState(state, this._child.childId);
    this._canOffer = resolved.canOffer;
    if (resolved.childId && resolved.childId !== this._child.childId) {
      this._child.adopt(resolved.childId, undefined, this._hass);
    }
    // The person data (name, class, school type) belongs to the child the
    // view names -- it comes from the rights-filtered view, not from the
    // shared entity attribute (AP35).
    this._child.applyPersonStatus(resolved.status);
    this._child.updateFromEntities(this._hass);
    // The answers that wait for a confirmation (AP62): the list is the
    // parent's alone -- a child document carries none.
    this._approvals = resolveApprovals(state);
    const previous = this._challenge?.id;
    this._challenge = resolved.challenge;
    if (previous && this._challenge?.id !== previous) {
      this._draft = "";
      if (this._challenge) this._verdict = undefined;
    }
  }

  private _fail(error: unknown): void {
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
  private _render(): void {
    const root = this.shadowRoot;
    if (!root) return;
    const view: CardViewState = {
      strings: stringsFor(this._language(), this._strings.overrides),
      status: this._child.status,
      challenge: this._challenge,
      title: this._config?.title,
      childId: this._child.childId,
      unlocked: !this._config?.pin || this._unlocked,
      canOffer: this._canOffer,
      verdict: this._verdict,
      error: this._error,
      busy: this._busy,
      draft: this._draft,
      language: this._language(),
      // The approvals are the parent's opt-in (AP62): without the switch the
      // card says nothing about them.
      approvals: this._config?.show_approvals ? this._approvals : undefined,
      decision: this._decision,
      // The statistics are the parent's opt-in too (AP20).
      statistics: this._config?.show_statistics
        ? resolveStatistics(this._state, new Date())
        : undefined,
    };
    const key = renderKey(view);
    if (key === this._renderKey) return;
    this._renderKey = key;
    renderInto(root, view);
  }

  private _onClick(event: Event): void {
    const target = event.target as HTMLElement | null;
    if (!target) return;
    const element = target.closest<HTMLElement>("[data-action]");
    const action = element?.dataset.action;
    if (action === "offer") {
      void this._offer();
      return;
    }
    // The two decisions of a waiting answer (AP62): they address the
    // challenge they are written on.
    if (action === "approve" || action === "deny") {
      const challengeId = element?.dataset.challenge;
      if (challengeId) void this._decide(challengeId, action === "approve");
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
      this._error = stringsFor(this._language(), this._strings.overrides).wrongPin;
      this._render();
      return;
    }
    this._unlocked = true;
    this._error = undefined;
    rememberUnlock(this._config);
    // The data was not read while the card was locked (AP41) -- now it is.
    void this._start();
    this._render();
  }

  private async _offer(): Promise<void> {
    if (!this._hass || !this._child.childId || this._busy) return;
    this._busy = true;
    this._error = undefined;
    this._render();
    try {
      await this._hass.callWS({
        type: "lerntausch/offer_challenge",
        child_id: this._child.childId,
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

  /**
   * Decide about a waiting answer (AP62).
   *
   * The two commands are the ones the backend already knows -- the card adds
   * no state transition of its own. While the decision runs the card is busy
   * (the buttons are disabled), the outcome is announced, and the state is
   * read again so the decided answer leaves the list.
   */
  private async _decide(challengeId: string, approve: boolean): Promise<void> {
    if (!this._hass || this._busy) return;
    this._busy = true;
    this._error = undefined;
    this._decision = undefined;
    this._render();
    try {
      await this._hass.callWS({
        type: approve ? "lerntausch/approve_answer" : "lerntausch/deny_answer",
        challenge_id: challengeId,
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
}

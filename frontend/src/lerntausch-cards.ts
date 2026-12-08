/**
 * LernTausch child card (AP19, AP47-AP50).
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
 */

import {
  CARD_TYPE,
  type CardConfig,
  type ChallengeView,
  type ChildStatus,
  type Hass,
  type StatusView,
  type WireEvent,
  type WireState,
  errorMessage,
  stringsFor,
} from "./card-model";
import { statusFromEntity, withEntityStatus, withPersonStatus } from "./card-entity";
import {
  resolveConfiguredChild,
  statusEntityOfChild,
} from "./card-child";
import { configForm, normalizeCardConfig, pinKey, sameChild, stubConfig } from "./card-config";
import { CardStrings } from "./card-i18n";
import { resolveCardState } from "./card-state";
import { type CardViewState, renderKey } from "./card-view";
import { renderInto } from "./card-render";

/** The card type, which doubles as the custom element's tag name. */
export { CARD_TYPE };

/**
 * Version of this built module. It is the `?v=` cache handle the integration
 * registers (`custom_components/lerntausch/frontend_resources.py`).
 */
export const MODULE_VERSION = "0.3.2";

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
    this._unlocked = this._pinUnlocked();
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

  private _pinUnlocked(): boolean {
    if (!this._config?.pin) return true;
    try {
      return window.sessionStorage.getItem(pinKey(this._config)) === "1";
    } catch {
      return false;
    }
  }

  /**
   * Find the child the card speaks for.
   *
   * The resolution runs from the configured sensor to the child id (AP48) and
   * never depends on the registries being loaded already: the view names the
   * children too, and if neither is known yet the card simply has no child
   * for the moment (AP49).
   */
  private _resolveChild(): void {
    if (!this._hass) return;
    const resolution = resolveConfiguredChild(this._config, this._state, this._hass);
    // The child view names its own child (AP47): the configuration may not
    // take that child away from the card -- the viewer is the authority.
    const viewer = this._state?.viewer;
    const target = viewer || resolution.childId;
    if (target && target !== this._childId) {
      this._adoptChild(target, viewer ? undefined : resolution.entityId);
    } else if (!viewer && resolution.entityId) {
      this._statusEntity = resolution.entityId;
    }
    // The child id belongs into the configuration: it is what the card needs
    // internally, and the configuration should name the child and not only
    // its sensor (AP48).
    if (resolution.childId && resolution.exact) {
      this._publishChildId(resolution.childId);
    }
  }

  /**
   * Point the card at another child.
   *
   * The status entity and the cached status belong to the child they were
   * read for, so both are dropped when the child changes -- otherwise the
   * card would show the previous child's name next to the new child's task.
   */
  private _adoptChild(childId: string, entityId?: string): void {
    this._childId = childId;
    this._statusEntity = entityId || statusEntityOfChild(this._hass, childId);
    this._status = undefined;
    this._person = undefined;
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

  /**
   * Merge the workflow facts of the entity into the status.
   *
   * The entity knows the rotation; the person data comes from the view and
   * stays where it is.
   */
  private _updateFromEntities(): void {
    const status = statusFromEntity(this._hass, this._statusEntity);
    if (!status) return;
    this._status = withEntityStatus(this._status, status);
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
    this._status = withPersonStatus(this._status, person);
  }

  private async _start(): Promise<void> {
    // The PIN gate is not only a display gate (AP41): while the card is
    // locked, nothing is read at all -- neither the subscription nor the
    // state. Before, the data was fetched anyway and the gate only hid it,
    // so a child with the dashboard open saw everything in the developer
    // tools.
    if (!this._pinUnlocked()) return;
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
    // The fallback is the *resolved* child -- the one the entity dropdown
    // named (AP48) -- and never the id the entity registry happens to name:
    // with several children that guess is arbitrary, and a card that shows an
    // arbitrary child's task is exactly the bug AP49 is about.
    this._resolveChild();
    const resolved = resolveCardState(state, this._childId);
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
      status: this._status,
      challenge: this._challenge,
      title: this._config?.title,
      childId: this._childId,
      unlocked: !this._config?.pin || this._unlocked,
      canOffer: this._canOffer,
      verdict: this._verdict,
      error: this._error,
      busy: this._busy,
      draft: this._draft,
      language: this._language(),
    };
    const key = renderKey(view);
    if (key === this._renderKey) return;
    this._renderKey = key;
    renderInto(root, view);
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
      this._error = stringsFor(this._language(), this._strings.overrides).wrongPin;
      this._render();
      return;
    }
    this._unlocked = true;
    this._error = undefined;
    try {
      window.sessionStorage.setItem(pinKey(this._config), "1");
    } catch {
      // Private mode: the gate still unlocks for this element's lifetime.
    }
    // The data was not read while the card was locked (AP41) -- now it is.
    void this._start();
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

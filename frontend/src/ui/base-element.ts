/**
 * The **base element** of the two cards of the dashboard.
 *
 * Both cards do the same four things, and they do them here:
 *
 * 1. they read the **dashboard document** (``lerntausch/get_dashboard``) --
 *    one command, one document, one role;
 * 2. they keep **one** subscription to the lifecycle events and refresh the
 *    document when something happened (never a read per render -- Home
 *    Assistant hands a new ``hass`` object on every change in the home);
 * 3. they load their **texts** from Home Assistant (the translations of the
 *    integration) and fall back to their own;
 * 4. they show a **failure** in a sentence instead of an empty card.
 *
 * The element is written **without decorators** (the repository builds with
 * ``useDefineForClassFields: false`` and the stable decorators are still in
 * flux): the reactive properties are declared in ``static properties``.
 */

import { LitElement } from "lit";

import { type Hass, errorMessage } from "../card-model";
import { TextController, type DashboardText } from "./i18n";

/** The document the dashboard command answers with. */
export interface DashboardDocument {
  role?: "child" | "parent";
  child_id?: string;
  name?: string;
  grade?: number;
  school_type?: string;
  phase?: string;
  locked?: boolean;
  locked_until?: string | null;
  attempts_used?: number | null;
  max_attempts?: number | null;
  due_at?: string | null;
  expired?: boolean;
  challenge?: DashboardChallenge;
  points?: number;
  level?: number;
  level_into?: number;
  level_needed?: number;
  level_progress?: number;
  day_streak?: number;
  badges?: DashboardBadge[];
  today?: number;
  goal?: number;
  privileges?: string[];
  exercise?: DashboardExercise;
  /** The subject grades of the child (v0.20.0): the average of its finished runs. */
  subjects?: Record<string, DashboardSubject>;
  children?: DashboardDocument[];
  pending_approvals?: DashboardApproval[];
  week?: Record<string, number[]>;
}

/** The open task of a child. */
export interface DashboardChallenge {
  id: string;
  kind?: string;
  question: string;
  options?: string[];
  image?: string;
  /** How the result is to be entered (``12,4 g``). */
  solution_hint?: string;
  /** Whether the child can ask for a tip. */
  has_tip?: boolean;
}

/** One badge a child has earned. */
export interface DashboardBadge {
  id: string;
  icon: string;
}

/** The exercise a child is working on. */
export interface DashboardExercise {
  exercise_id: string;
  name: string;
  count: number;
  right: number;
  wrong: number;
  reward: string;
  status: string;
  /** The grade 1..6 of a finished run (v0.20.0). */
  grade?: number | null;
  /** The grade the run had to reach to pass (v0.20.0). */
  pass_grade?: number | null;
}

/** One subject grade of a child (v0.20.0). */
export interface DashboardSubject {
  /** The average of the finished runs in this subject. */
  grade: number;
  /** The grade of the last run. */
  last_grade?: number | null;
  /** The grade of the run before it. */
  previous_grade?: number | null;
  /** Whether the last run was better than the one before. */
  improved?: boolean;
  /** The run the grade comes from. */
  run_id?: string;
}

/** One answer that waits for a parent's confirmation. */
export interface DashboardApproval {
  challenge_id: string;
  child_id: string;
  child_name: string;
  kind: string;
  question: string;
  options?: string[];
  given_answer?: unknown;
  attempts?: number;
  resolved_at?: string;
  reward?: string;
}

/** The message the card sends to the backend. */
export interface OfferMessage {
  type: string;
  child_id?: string;
  challenge_id?: string;
  answer?: unknown;
  config_entry_id?: string;
  [key: string]: unknown;
}

/** The base class of the two cards. */
export abstract class LernTauschElement extends LitElement {
  /** The reactive properties of every card (no decorators in this repository). */
  static properties = {
    hass: { attribute: false },
    _document: { state: true },
    _error: { state: true },
    _busy: { state: true },
    _note: { state: true },
  };

  /** The Home Assistant object -- a new one on every change in the home. */
  declare hass?: Hass;

  /** The document of the dashboard command. */
  protected declare _document?: DashboardDocument;

  /** The message of the last failure, if there was one. */
  protected declare _error?: string;

  /** A hint the card shows above everything else (a migration note). */
  protected declare _note?: string;

  /** Whether an action is running (the buttons are disabled meanwhile). */
  protected _busy = false;

  /** The texts of the card. */
  protected readonly _text = new TextController(this);

  /** The unsubscription of the lifecycle events. */
  private _unsub?: () => void;

  /** Whether the subscription is being opened (it is async). */
  private _subscribing = false;

  /** The timer that bundles the refreshes of the events. */
  private _refreshTimer?: number;

  /** The language the texts were loaded for. */
  private _loadedLanguage?: string;

  /** Whether a read is running (two reads at once are one). */
  private _refreshing = false;

  /** The entry the card works on -- read from the entity registry. */
  protected _entryId?: string;

  /** The texts of the card. */
  protected get text(): DashboardText {
    return this._text.text;
  }

  /** The language of the card: the one of Home Assistant, not the des Browsers. */
  protected language(): string {
    return this.hass?.language || navigator.language || "en";
  }

  /** Set by Home Assistant when the card is created or edited. */
  setConfig(config: unknown): void {
    this._onConfig(config);
  }

  /**
   * Read the configuration of the card.
   *
   * The two cards read different fields, so the base class leaves the work to
   * the card itself.
   */
  protected abstract _onConfig(config: unknown): void;

  /** The entry the card works on (the card may override it). */
  protected configEntryId(): string | undefined {
    return this._entryId;
  }

  /** The message the card sends to the backend. */
  protected message(message: OfferMessage): OfferMessage {
    const entry = this.configEntryId();
    return entry ? { ...message, config_entry_id: entry } : message;
  }

  /** Called when Home Assistant hands a new ``hass`` object to the card. */
  protected hassChanged(): void {
    // The cards use this to read the entity registry.
  }

  override connectedCallback(): void {
    super.connectedCallback();
    void this._start();
  }

  override disconnectedCallback(): void {
    if (this._refreshTimer) {
      window.clearTimeout(this._refreshTimer);
      this._refreshTimer = undefined;
    }
    this._unsub?.();
    this._unsub = undefined;
    super.disconnectedCallback();
  }

  /** A new ``hass`` object arrived: read the document again. */
  protected override updated(changed: Map<string, unknown>): void {
    super.updated(changed);
    if (changed.has("hass")) void this._start();
  }

  /** Open the subscription and read the document the first time. */
  protected async _start(): Promise<void> {
    if (!this.hass) return;
    const language = this.language();
    if (language !== this._loadedLanguage) {
      this._loadedLanguage = language;
      void this._text.load(this.hass, language);
    }
    this.hassChanged();
    await this._subscribe();
    await this.refresh();
  }

  /** Open the one subscription to the lifecycle events. */
  private async _subscribe(): Promise<void> {
    const hass = this.hass;
    if (!hass?.connection || this._unsub || this._subscribing) return;
    this._subscribing = true;
    try {
      this._unsub = await hass.connection.subscribeMessage((message: unknown) => {
        this._onEvent(message);
      }, { type: "lerntausch/subscribe_state" });
    } catch {
      // A card without a subscription still works: it reads on every change
      // of the home.
    } finally {
      this._subscribing = false;
    }
  }

  /** A lifecycle event arrived: read the document again (bundled). */
  protected _onEvent(_message: unknown): void {
    this._scheduleRefresh();
  }

  /** Bundle the refreshes: several events in a row cause one read. */
  protected _scheduleRefresh(): void {
    if (this._refreshTimer) return;
    this._refreshTimer = window.setTimeout(() => {
      this._refreshTimer = undefined;
      void this.refresh();
    }, 120);
  }

  /** Read the dashboard document. */
  protected async refresh(): Promise<void> {
    const hass = this.hass;
    if (!hass || this._refreshing) return;
    this._refreshing = true;
    try {
      this._document = await hass.callWS<DashboardDocument>(
        this.message({ type: "lerntausch/get_dashboard" }),
      );
      this._error = undefined;
    } catch (error) {
      this._error = errorMessage(error);
    } finally {
      this._refreshing = false;
    }
  }

  /** Run an action of the card and report a failure in a sentence. */
  protected async run(action: () => Promise<void>): Promise<void> {
    if (this._busy) return;
    this._busy = true;
    this._error = undefined;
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
  protected async call(message: OfferMessage): Promise<void> {
    const hass = this.hass;
    if (!hass) return;
    await hass.callWS(this.message(message));
    await this.refresh();
  }
}

/**
 * Types, strings, styles and small helpers of the LernTausch child card.
 *
 * Kept apart from the element (`lerntausch-cards.ts`) and its markup
 * (`card-view.ts`) so each file stays reviewable and under the project's line
 * budget. Nothing here touches the DOM or the Home Assistant connection.
 */

/**
 * The card type, which doubles as the custom element's tag name.
 *
 * It lives here, in the shared module, because the element and the
 * configuration surface both name it -- and one name in one place is what
 * keeps the built module free of a renamed duplicate.
 */
export const CARD_TYPE = "lerntausch-cards";

/**
 * The domain of the integration -- the platform its own entities belong to.
 *
 * The entity dropdown of the card filters on it
 * (``integration: lerntausch, domain: sensor``), just like the action menu
 * does.
 */
export const DOMAIN = "lerntausch";

/**
 * The version of this built module.
 *
 * It is the ``?v=`` cache handle the integration registers
 * (``custom_components/lerntausch/frontend_resources.py``) and the version the
 * picker points its documentation at.
 */
export const MODULE_VERSION = "0.29.0";

/** The configuration one LernTausch card takes. */
export interface CardConfig {
  /**
   * The status sensor of the child -- what the entity dropdown writes (AP48).
   *
   * The card addresses a child by the entity that belongs to them, exactly as
   * the action menu does (``services.yaml`` offers the entry's own status
   * sensors and ``entities_lookup.child_id_of_entity`` maps the choice back):
   * the user picks "Anna" from a dropdown of the real children and never types
   * a slug. The ``child_id`` is resolved from this at render time.
   */
  child_entity?: string;
  /**
   * The child the card speaks for (the child config subentry id).
   *
   * It is what the card needs internally -- the offer command and the rights
   * model work with the child id, not with an entity. The card derives it
   * from ``child_entity`` and writes it back into the configuration, so the
   * stored card names the child and not only its sensor.
   */
  child_id?: string;
  /** Card-level PIN gate, never the WebSocket identity (WORKINGPLAN Q7). */
  pin?: string;
  /** Optional heading override; the child name is the default. */
  title?: string;
  /**
   * Whether the card shows the answers that wait for a confirmation (AP62).
   *
   * The switch is **off** by default: the card is used by children today, and
   * a child document carries no waiting answers at all. A parent who wants
   * to decide about them turns it on -- the card then lists them grouped by
   * child.
   */
  show_approvals?: boolean;
  /**
   * Whether the card shows the learning statistics of every child (AP20).
   *
   * Off by default, like the approvals: only the parent document carries the
   * result history the statistics are counted from.
   */
  show_statistics?: boolean;
}

export interface HassEntityState {
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassRegistryEntity {
  entity_id: string;
  device_id?: string | null;
  platform?: string;
  translation_key?: string | null;
  /** The entry the entity belongs to -- the card names it in its messages. */
  config_entry_id?: string | null;
}

export interface HassDevice {
  id?: string;
  name?: string | null;
  name_by_user?: string | null;
  identifiers?: [string, string][];
}

/**
 * The part of `hass` the child resolution reads (AP48/AP49).
 *
 * The registries are the only thing the resolution needs, and they are the
 * part that is `null` until Home Assistant has loaded them -- so they are a
 * type of their own: the resolution takes them and never the whole `hass`.
 */
export interface HassRegistries {
  entities?: Record<string, HassRegistryEntity>;
  devices?: Record<string, HassDevice>;
}

export interface HassConnection {
  subscribeMessage<T>(
    callback: (message: T) => void,
    message: Record<string, unknown>,
  ): Promise<() => void>;
}

/** The subset of the `hass` object this card reads. */
export interface Hass {
  states: Record<string, HassEntityState>;
  entities?: Record<string, HassRegistryEntity>;
  devices?: Record<string, HassDevice>;
  language?: string;
  callWS<T = unknown>(message: Record<string, unknown>): Promise<T>;
  connection?: HassConnection;
  /**
   * The backend translations of Home Assistant (AP52).
   *
   * ``loadBackendTranslation(category, domain)`` asks the backend for the
   * *category* of the integration -- the second level of its translation
   * file -- and answers with a function that localizes a key of it. The
   * promise resolves when the translations have arrived, so the card keeps
   * its own fallback until then.
   *
   * It is optional: a frontend that does not know the API (or a card that
   * is used outside of Home Assistant) simply has no translations.
   */
  loadBackendTranslation?(
    category: string,
    domain?: string | string[],
  ): Promise<(key: string) => string>;
}

export interface StatusView {
  phase: string;
  name?: string;
  /** The class (Jahrgangsstufe) the child is in. */
  grade?: number;
  /** The school type key (`mittelschule`, `realschule`, ...). */
  schoolType?: string;
  locked: boolean;
  lockedUntil?: string | null;
  attempts?: number | null;
  maxAttempts?: number | null;
  dueAt?: string | null;
}

export interface ChallengeView {
  id: string;
  kind?: string;
  question: string;
  options?: string[];
  /** The picture of the task: a same-origin path or an https URL. */
  image?: string;
  attempts?: number;
  maxAttempts?: number;
}

/**
 * The data of the person behind the rotation (AP35).
 *
 * The name, the class and the school type are facts about a *person*, so they
 * travel in the rights-filtered WebSocket view and not in the entity
 * attribute: an entity attribute is visible to every browser user, a sibling
 * included. The card therefore reads them from the view -- for a child from
 * their own status, for a parent from the child they configured.
 */
export interface ChildStatus {
  name?: string;
  grade?: number;
  schoolType?: string;
  /** The end of the child's own lockout -- in the view since AP35. */
  lockedUntil?: string | null;
}

export interface WireChallenge {
  challenge_id?: string;
  child_id?: string;
  task?: { kind?: string; payload?: { question?: unknown; options?: unknown; image?: unknown } };
  attempts_used?: number;
  max_attempts?: number;
}

export interface WireResult {
  challenge_id?: string;
  child_id?: string;
  correct?: boolean;
  /** The parent document only: the attempts and the moment of the result. */
  attempts?: number;
  resolved_at?: string;
}

/**
 * The status of one child in the rights-filtered view (AP35).
 *
 * The child view carries the data of the child themselves
 * (``ws_payload_filter.child_status_view``): their name, their class and
 * their school type. Those are facts about a *person*, so they travel in the
 * WebSocket document and not in the entity attribute -- an entity attribute is
 * visible to every browser user, a sibling included.
 */
export interface WireChildStatus {
  child_name?: string;
  grade?: number;
  school_type?: string;
  locked_until?: string | null;
}

/**
 * One answer that waits for a parent's confirmation (AP62).
 *
 * The record is a whitelist of the backend (``ws_parent_view``): the challenge
 * the decision is about, the child it belongs to, the question, the answer the
 * child gave, the attempts it took and the moment it came in.
 */
export interface WireApproval {
  challenge_id?: string;
  child_id?: string;
  child_name?: string;
  kind?: string;
  question?: string;
  /** The alternatives of a multiple-choice task -- without the right one. */
  options?: string[];
  /**
   * The answer as the state holds it: a number for a math task, the **option
   * index list** for a multiple-choice task (``[1]``) and a text for a
   * vocabulary task -- the card maps an index against the options itself.
   */
  given_answer?: unknown;
  attempts?: number;
  resolved_at?: string;
}

export interface WireState {
  viewer?: string;
  /** The status of the viewer themselves -- the child view only. */
  status?: WireChildStatus;
  open_challenges?: Array<{
    challenge_id?: string;
    kind?: string;
    question?: string;
    /** The alternatives of a multiple-choice task -- without the right one. */
    options?: string[];
    image?: string;
    solution_hint?: string;
    has_tip?: boolean;
  }>;
  children?: Array<{
    child_id?: string;
    name?: string;
    grade?: number;
    school_type?: string;
    locked_until?: string | null;
    /**
     * The status sensor of the child -- the backend may deliver it (AP48).
     *
     * The frontend reads it when it is there and falls back to the entity
     * registry otherwise, so the card keeps working with a backend that does
     * not name the entity yet.
     */
    entity_id?: string;
    status_entity?: string;
  }>;
  challenges?: WireChallenge[];
  results?: WireResult[];
  /**
   * The answers that wait for a confirmation (AP62).
   *
   * Only the **parent** document carries this key -- a child may not see a
   * waiting answer, not even their own. The list is empty when nothing waits.
   */
  pending_approvals?: WireApproval[];
}

export interface WireEvent {
  type?: string;
  event?: string;
  challenge_id?: string;
  child_id?: string;
  correct?: boolean;
}

/** Escape a value for interpolation into the card's markup. */
export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/**
 * Turn an unknown thrown value into a displayable message.
 *
 * Home Assistant answers a refused websocket command with an **object**
 * (``{code, message}``), not with an `Error`: without unwrapping it the page
 * showed "[object Object]" instead of what went wrong. The code is the
 * fallback for an error that carries no message.
 */
export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (error && typeof error === "object") {
    const record = error as { message?: unknown; code?: unknown };
    if (typeof record.message === "string" && record.message !== "") return record.message;
    if (typeof record.code === "string" && record.code !== "") return record.code;
  }
  return String(error);
}

/** Format an ISO timestamp in the user's locale. */
export function formatTime(value: string, language?: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  try {
    return date.toLocaleString(language, {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return date.toLocaleString();
  }
}

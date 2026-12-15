/**
 * Types, strings, styles and small helpers of the LernTausch child card.
 *
 * Kept apart from the element (`lerntausch-cards.ts`) and its markup
 * (`card-view.ts`) so each file stays reviewable and under the project's line
 * budget. Nothing here touches the DOM or the Home Assistant connection.
 */

import { EXERCISE_CARD_DE, EXERCISE_CARD_EN, type ExerciseCardStrings } from "./card-exercise-strings";
import type { ExerciseProgress, WireExerciseBlock, WireExerciseProgress, WireRun } from "./card-exercise";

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
  exercise?: ExerciseProgress;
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
  /** Where the child stands in its exercise (v0.17.2). */
  exercise?: ExerciseProgress;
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
  exercise?: WireExerciseProgress | null;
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
  /** The parent document: every child's exercise and the stored runs (v0.17.2). */
  exercise_progress?: WireExerciseBlock;
  exercise_runs?: WireRun[];
}

export interface WireEvent {
  type?: string;
  event?: string;
  challenge_id?: string;
  child_id?: string;
  correct?: boolean;
}

export interface Strings extends ExerciseCardStrings {
  noChild: string;
  noChallenge: string;
  offer: string;
  submit: string;
  answer: string;
  correct: string;
  wrong: string;
  locked: string;
  attempts: string;
  due: string;
  /** The label of the class (Jahrgangsstufe): "Klasse" / "Class". */
  grade: string;
  /** The label of the school type: "Schulart" / "School type". */
  schoolType: string;
  pin: string;
  unlock: string;
  wrongPin: string;
  error: string;
  loading: string;
  // The strings of the parent's waiting answers (AP62): the heading of the
  // list, the two decisions, the empty case and the two outcomes.
  approvals: string;
  approve: string;
  deny: string;
  noApprovals: string;
  approved: string;
  denied: string;
  // The learning statistics of the parent card (AP20).
  statistics: string;
  statChild: string;
  statToday: string;
  statWeek: string;
  statTotal: string;
  statRate: string;
  statAttempts: string;
  statOpen: string;
  noStatistics: string;
  statNote: string;
  phases: Record<string, string>;
}

/**
 * The strings of Home Assistant, as far as they were found (AP52).
 *
 * Only the strings that were really delivered are in here -- the card
 * merges them over its fallback, so a missing one keeps the built-in text.
 */
export interface StringOverrides {
  /** The plain strings of the card, by their field name. */
  strings: Partial<Omit<Strings, "phases">>;
  /** The phase names of the card, by their phase. */
  phases: Record<string, string>;
}

/** The fields of `Strings` that are plain texts (the phases are a map). */
export type PlainField = Exclude<keyof Strings, "phases">;

const DE: Strings = {
  ...EXERCISE_CARD_DE,
  noChild: "Kein LernTausch-Kind gefunden. Bitte die Integration einrichten.",
  noChallenge: "Keine offene Aufgabe.",
  offer: "Aufgabe stellen",
  submit: "Antwort senden",
  answer: "Antwort",
  correct: "Richtig!",
  wrong: "Leider falsch. Neuer Versuch?",
  locked: "Gesperrt bis",
  attempts: "Versuch",
  due: "Fällig",
  grade: "Klasse",
  schoolType: "Schulart",
  pin: "PIN (nur Anzeigeschutz)",
  unlock: "Entsperren",
  wrongPin: "Falsche PIN.",
  error: "Fehler",
  loading: "Lade …",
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
  statAttempts: "Ø Versuche",
  statOpen: "Offen",
  noStatistics: "Noch keine Ergebnisse.",
  statNote: "Richtig/gelöst; Gesamt im Verlaufsfenster der Integration.",
  phases: {
    idle: "Bereit",
    offered: "Aufgabe offen",
    answered: "Antwort abgegeben",
    unlocked: "Freigeschaltet",
    graded: "Bewertet",
    locked_out: "Gesperrt",
    expired: "Aufgabe abgelaufen",
  },
};

const EN: Strings = {
  ...EXERCISE_CARD_EN,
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
  loading: "Loading …",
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
    expired: "Challenge expired",
  },
};

/**
 * The description of the card in the dashboard picker (AP50).
 *
 * It used to be a hard-wired English sentence, so a German dashboard offered
 * an English card. Two trees, like every other text of the card.
 */
const PICKER_DESCRIPTION: { de: string; en: string } = {
  de: "Status, Klasse, Schulart und die offene Aufgabe eines LernTausch-Kindes",
  en: "Status, class, school type and the open challenge of one LernTausch child",
};

/** Return the picker description for a Home Assistant language code. */
export function pickerDescription(language?: string): string {
  return (language || "en").toLowerCase().startsWith("de")
    ? PICKER_DESCRIPTION.de
    : PICKER_DESCRIPTION.en;
}

/**
 * Return the strings for a Home Assistant language code.
 *
 * The **translations of Home Assistant win** (AP52): they are the ones the
 * HA translators maintain and they cover every language the frontend knows.
 * The built-in trees are the fallback -- they answer while the translations
 * are still loading and for every string Home Assistant does not know.
 *
 * The overrides arrive in the shape of the card: the plain strings by their
 * field name and the phases by their phase. The phases of the fallback stay
 * for the phases that were not delivered.
 */
export function stringsFor(language?: string, overrides?: StringOverrides): Strings {
  const base = (language || "en").toLowerCase().startsWith("de") ? DE : EN;
  if (!overrides) return base;
  const strings: Strings = { ...base, phases: { ...base.phases } };
  const plain = overrides.strings as Partial<Record<PlainField, string>>;
  for (const field of Object.keys(plain) as PlainField[]) {
    const value = plain[field];
    if (typeof value === "string" && value) strings[field] = value;
  }
  for (const [phase, value] of Object.entries(overrides.phases)) {
    if (value) strings.phases[phase] = value;
  }
  return strings;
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

/** Turn an unknown thrown value into a displayable message. */
export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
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

/**
 * The **strings** of the dashboard: the texts of the two cards.
 *
 * The texts live in the **backend translations** of the integration
 * (``translations/<language>.json``, the block ``selector`` -> ``card`` ->
 * ``options``) and are loaded through the core API
 * ``hass.loadBackendTranslation(category, domain)``. That is the only place
 * Home Assistant's translators maintain, so a Home Assistant in French shows
 * a French card.
 *
 * The **fallback** stays here: two hand-written trees (German and English)
 * that answer while the load is pending and for every string Home Assistant
 * does not know. The order is always *the translations of Home Assistant
 * first, the fallback second*.
 *
 * The module is a **Lit reactive controller**: the card asks it for the
 * strings, and it asks the card for a new render when the strings have
 * arrived. That way the card does not have to know how the texts come.
 */

import type { ReactiveControllerHost } from "lit";

import type { Hass } from "../card-model";

/** The category of the integration the card strings live in. */
export const CARD_CATEGORY = "selector";

/** The domain of the integration the card belongs to. */
export const CARD_DOMAIN = "lerntausch";

/** The block of the category the card strings live in. */
export const CARD_BLOCK = "card";

/** Every text of the two cards of the dashboard. */
export interface DashboardStrings {
  // The head of the child card.
  level: string;
  points: string;
  streak: string;
  streakDays: string;
  class: string;
  schoolType: string;
  // The task.
  noChallenge: string;
  manageExercises: string;
  answer: string;
  submit: string;
  correct: string;
  wrong: string;
  tryAgain: string;
  giveTip: string;
  attempts: string;
  due: string;
  remaining: string;
  // The states of the rotation.
  locked: string;
  expired: string;
  expiredHint: string;
  awaitingApproval: string;
  awaitingApprovalHint: string;
  denied: string;
  deniedHint: string;
  unlocked: string;
  allDone: string;
  // The progress.
  today: string;
  goal: string;
  badges: string;
  noBadges: string;
  exercise: string;
  exerciseProgress: string;
  reward: string;
  // The subject grades (v0.20.0).
  grades: string;
  noGrades: string;
  grade: string;
  gradeImproved: string;
  // The parent card.
  approvals: string;
  noApprovals: string;
  approve: string;
  deny: string;
  approved: string;
  denied_answer: string;
  approveAll: string;
  approveAllConfirm: string;
  cancel: string;
  parentOnly: string;
  chooseChild: string;
  unknownChild: string;
  noChildren: string;
  children: string;
  week: string;
  openTasks: string;
  unlockReward: string;
  // The gate and the errors.
  pin: string;
  unlock: string;
  wrongPin: string;
  error: string;
  loading: string;
}

/** The phases of the rotation, by their phase. */
export interface PhaseStrings {
  idle: string;
  offered: string;
  answered: string;
  unlocked: string;
  graded: string;
  locked_out: string;
  expired: string;
  awaiting_approval: string;
  denied: string;
}

const DE: DashboardStrings = {
  level: "Level",
  points: "Punkte",
  streak: "Serie",
  streakDays: "Tage in Folge",
  class: "Klasse",
  schoolType: "Schulart",
  noChallenge: "Keine offene Aufgabe.",
  manageExercises: "Übungen verwalten",
  answer: "Deine Antwort",
  submit: "Antwort senden",
  correct: "Richtig!",
  wrong: "Leider falsch.",
  tryAgain: "Nochmal versuchen",
  giveTip: "Gib mir einen Tipp",
  attempts: "Versuch",
  due: "Fällig",
  remaining: "Noch",
  locked: "Gesperrt bis",
  expired: "Die Aufgabe ist abgelaufen.",
  expiredHint: "Frag deine Eltern nach einer neuen Aufgabe.",
  awaitingApproval: "Deine Antwort wartet auf die Freigabe.",
  awaitingApprovalHint: "Mama oder Papa entscheidet – du bekommst gleich Bescheid.",
  denied: "Die Antwort wurde abgelehnt.",
  deniedHint: "Frag deine Eltern, was daran nicht passt.",
  unlocked: "Freigeschaltet!",
  allDone: "Alles erledigt – stark!",
  today: "Heute",
  goal: "Tagesziel",
  badges: "Abzeichen",
  noBadges: "Noch keine Abzeichen – die erste Aufgabe bringt eins.",
  exercise: "Übung",
  exerciseProgress: "geschafft",
  reward: "Belohnung",
  grades: "Noten",
  noGrades: "Noch keine abgeschlossene Übung: es gibt noch keine Note.",
  grade: "Note",
  gradeImproved: "Besser geworden!",
  approvals: "Offene Freigaben",
  noApprovals: "Alles freigegeben – nichts wartet auf dich.",
  approve: "Freigeben",
  deny: "Ablehnen",
  approved: "Antwort freigegeben.",
  denied_answer: "Antwort abgelehnt.",
  approveAll: "Alle freigeben",
  approveAllConfirm: "Alle %count% offenen Antworten freigeben?",
  cancel: "Abbrechen",
  parentOnly: "Diese Karte ist für Elternkonten.",
  chooseChild: "Welches Kind soll diese Karte zeigen? Bearbeite die Karte und wähle das Kind aus der Liste.",
  unknownChild: "Diese Entität gibt es nicht. Bearbeite die Karte und wähle das Kind aus der Liste.",
  noChildren: "Noch kein Kind angelegt: Einstellungen → Geräte & Dienste → LernTausch → Kind hinzufügen.",
  children: "Deine Kinder",
  week: "Diese Woche",
  openTasks: "Offen",
  unlockReward: "Löst aus",
  pin: "PIN (nur Anzeigeschutz)",
  unlock: "Entsperren",
  wrongPin: "Falsche PIN.",
  error: "Fehler",
  loading: "Lade …",
};

const EN: DashboardStrings = {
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
  awaitingApprovalHint: "Mum or dad decides – you will hear soon.",
  denied: "The answer was denied.",
  deniedHint: "Ask your parents what was not right.",
  unlocked: "Unlocked!",
  allDone: "All done – well done!",
  today: "Today",
  goal: "Daily goal",
  badges: "Badges",
  noBadges: "No badge yet – the first task brings one.",
  exercise: "Exercise",
  exerciseProgress: "done",
  reward: "Reward",
  grades: "Grades",
  noGrades: "No finished exercise yet: there is no grade.",
  grade: "Grade",
  gradeImproved: "You got better!",
  approvals: "Open approvals",
  noApprovals: "Everything approved – nothing waits for you.",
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
  noChildren: "No child yet: Settings → Devices & services → LernTausch → add a child.",
  children: "Your children",
  week: "This week",
  openTasks: "Open",
  unlockReward: "Unlocks",
  pin: "PIN (display guard only)",
  unlock: "Unlock",
  wrongPin: "Wrong PIN.",
  error: "Error",
  loading: "Loading …",
};

const DE_PHASES: PhaseStrings = {
  idle: "Bereit",
  offered: "Aufgabe offen",
  answered: "Antwort abgegeben",
  unlocked: "Freigeschaltet",
  graded: "Bewertet",
  locked_out: "Gesperrt",
  expired: "Aufgabe abgelaufen",
  awaiting_approval: "Wartet auf Freigabe",
  denied: "Abgelehnt",
};

const EN_PHASES: PhaseStrings = {
  idle: "Ready",
  offered: "Challenge open",
  answered: "Answer sent",
  unlocked: "Unlocked",
  graded: "Graded",
  locked_out: "Locked",
  expired: "Challenge expired",
  awaiting_approval: "Waiting for approval",
  denied: "Denied",
};

/**
 * The key of one card string in the backend translations.
 *
 * The core flattens the translation file, so the key of a string is
 * ``component.<domain>.<category>.<block>.options.<name>``.
 */
export function cardKey(name: string): string {
  return `component.${CARD_DOMAIN}.${CARD_CATEGORY}.${CARD_BLOCK}.options.${name}`;
}

/** The name of every plain string of the cards in the backend translations. */
export const STRING_NAMES: Record<keyof DashboardStrings, string> = {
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
  loading: "loading",
};

/** The name of every phase of the rotation in the backend translations. */
export const PHASE_NAMES: Record<keyof PhaseStrings, string> = {
  idle: "phases_idle",
  offered: "phases_offered",
  answered: "phases_answered",
  unlocked: "phases_unlocked",
  graded: "phases_graded",
  locked_out: "phases_locked_out",
  expired: "phases_expired",
  awaiting_approval: "phases_awaiting_approval",
  denied: "phases_denied",
};

/** The texts the card shows: the plain ones and the phases. */
export interface DashboardText {
  strings: DashboardStrings;
  phases: PhaseStrings;
}

/** The texts Home Assistant delivered, over the built-in ones. */
export interface TextOverrides {
  strings?: Partial<Record<keyof DashboardStrings, string>>;
  phases?: Partial<Record<keyof PhaseStrings, string>>;
}

/**
 * Return the texts for a language, with the translations of Home Assistant
 * over the built-in fallback.
 */
export function textFor(
  language?: string,
  overrides?: TextOverrides,
): DashboardText {
  const german = (language || "en").toLowerCase().startsWith("de");
  const strings = { ...(german ? DE : EN) };
  const phases = { ...(german ? DE_PHASES : EN_PHASES) };
  for (const [field, value] of Object.entries(overrides?.strings ?? {})) {
    if (typeof value === "string" && value) {
      (strings as Record<string, string>)[field] = value;
    }
  }
  for (const [phase, value] of Object.entries(overrides?.phases ?? {})) {
    if (typeof value === "string" && value) {
      (phases as Record<string, string>)[phase] = value;
    }
  }
  return { strings, phases };
}

/**
 * Load the texts of the cards from Home Assistant.
 *
 * The load is **asynchronous**: the card keeps its fallback until it resolves,
 * and renders again once the texts are there. A frontend without the API and
 * a failed load both leave the fallback in place.
 */
export async function loadDashboardText(hass: Hass): Promise<TextOverrides> {
  const overrides: TextOverrides = { strings: {}, phases: {} };
  const load = hass.loadBackendTranslation;
  if (!load) return overrides;
  let localize: (key: string) => string;
  try {
    localize = await load(CARD_CATEGORY, CARD_DOMAIN);
  } catch {
    return overrides;
  }
  for (const [field, name] of Object.entries(STRING_NAMES)) {
    const value = localize(cardKey(name));
    if (value && overrides.strings) {
      overrides.strings[field as keyof DashboardStrings] = value;
    }
  }
  for (const [phase, name] of Object.entries(PHASE_NAMES)) {
    const value = localize(cardKey(name));
    if (value && overrides.phases) {
      overrides.phases[phase as keyof PhaseStrings] = value;
    }
  }
  return overrides;
}

/**
 * The reactive controller that holds the texts of a card.
 *
 * The card asks it for :func:`textFor` and it asks the card for a new render
 * when the texts have arrived. The load happens **once per language**: a card
 * whose language does not change does not ask again, and a load that arrives
 * after the language changed is dropped -- its texts would be the wrong ones.
 */
export class TextController {
  /** The reactive controller interface asks for the host (Lit's own type). */
  readonly host!: ReactiveControllerHost;

  private _host: ReactiveControllerHost;
  private _language?: string;
  private _overrides?: TextOverrides;

  constructor(host: ReactiveControllerHost) {
    this._host = host;
    this.host = host;
    host.addController(this as unknown as Parameters<ReactiveControllerHost["addController"]>[0]);
  }

  /** The texts of the current language. */
  get text(): DashboardText {
    return textFor(this._language, this._overrides);
  }

  /** Load the texts of a language; the host renders again when they arrive. */
  async load(hass: Hass, language: string): Promise<void> {
    if (this._language === language) return;
    this._language = language;
    const overrides = await loadDashboardText(hass);
    if (this._language !== language) return;
    this._overrides = overrides;
    this._host.requestUpdate();
  }
}

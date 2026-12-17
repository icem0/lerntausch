/**
 * The **view model** of the child card.
 *
 * The card renders a view, not a document: this module turns the dashboard
 * document into the facts the card shows, and it does that **purely** -- no
 * DOM, no Home Assistant. That way the rules of the card (which state is
 * shown, what the progress bar says, how much time is left) are testable
 * without a browser.
 *
 * The states of the rotation are the heart of it. The backend knows nine of
 * them (``logic/workflow_phases.ChallengePhase``), and the card has to say
 * something for **each** of them -- including the two the old card forgot:
 * ``awaiting_approval`` (the answer waits for the parent) and ``denied``.
 */

import type {
  DashboardBadge,
  DashboardChallenge,
  DashboardDocument,
  DashboardExercise,
  DashboardSubject,
} from "../ui/base-element";
import { schoolTypeLabel } from "../card-school";
import type { PhaseStrings } from "../ui/i18n";

/** The phase of the rotation, as the card knows it. */
export type CardPhase =
  | "idle"
  | "offered"
  | "answered"
  | "unlocked"
  | "graded"
  | "locked_out"
  | "expired"
  | "awaiting_approval"
  | "denied";

/** One subject grade of the child (v0.20.0). */
export interface SubjectGrade {
  subject: string;
  /** The average of the finished runs in this subject. */
  grade: number;
  /** The grade of the last run. */
  lastGrade?: number;
  /** Whether the last run was better than the one before. */
  improved: boolean;
}

/** What the card shows. */
export interface ChildView {
  name: string;
  grade?: number;
  /** The **name** of the school type (not its key) -- the card shows words. */
  schoolType?: string;
  phase: CardPhase;
  /** The text of the phase in the language of the card. */
  phaseLabel: string;
  level: number;
  points: number;
  levelInto: number;
  levelNeeded: number;
  /** How far the child is towards the next level, 0..1. */
  levelProgress: number;
  /** The days in a row the child has been at it. */
  streak: number;
  badges: DashboardBadge[];
  /** The tasks the child solved today and the goal of the day. */
  today: number;
  goal: number;
  exercise?: DashboardExercise;
  /** The subject grades of the child (v0.20.0). */
  subjects: SubjectGrade[];
  /** What the exercise brings. */
  reward: string;
  /** Whether the child waits for the confirmation of a parent. */
  awaitingApproval: boolean;
  /** Whether the parent's word was "no". */
  denied: boolean;
  /** Whether the child is locked out and until when. */
  locked: boolean;
  lockedUntil?: string | null;
  /** The open task. */
  challenge?: DashboardChallenge;
  attemptsUsed?: number | null;
  maxAttempts?: number | null;
  /** The moment the task runs out. */
  dueAt?: string | null;
  /** The minutes that are left, if the task has a window. */
  remainingMinutes?: number;
  /** Whether the task ran out. */
  expired: boolean;
  /** Whether the child is waiting for a task. */
  idle: boolean;
}

/**
 * Turn the dashboard document of a child into the view the card shows.
 *
 * A document that names nobody is the view of a card that waits: the card
 * shows what it has and nothing more.
 */
export function buildChildView(
  document: DashboardDocument | undefined,
  phases: PhaseStrings,
  language?: string,
  now: Date = new Date(),
): ChildView {
  const phase = phaseOf(document);
  const exercise = document?.exercise;
  return {
    name: document?.name || "",
    grade: document?.grade,
    schoolType: document?.school_type
      ? schoolTypeLabel(document.school_type, language)
      : undefined,
    phase,
    phaseLabel: phases[phase] || phase,
    level: document?.level ?? 1,
    points: document?.points ?? 0,
    levelInto: document?.level_into ?? 0,
    levelNeeded: document?.level_needed ?? 0,
    levelProgress: clamp01(document?.level_progress ?? 0),
    streak: document?.day_streak ?? 0,
    badges: document?.badges || [],
    today: document?.today ?? 0,
    goal: document?.goal ?? 0,
    exercise,
    subjects: subjectGrades(document?.subjects),
    reward: exercise?.reward || "",
    awaitingApproval: phase === "awaiting_approval",
    denied: phase === "denied",
    locked: phase === "locked_out" || Boolean(document?.locked),
    lockedUntil: document?.locked_until,
    challenge: document?.challenge,
    attemptsUsed: document?.attempts_used ?? undefined,
    maxAttempts: document?.max_attempts ?? undefined,
    dueAt: document?.due_at ?? undefined,
    remainingMinutes: minutesLeft(document?.due_at, now),
    expired: Boolean(document?.expired) || phase === "expired",
    idle: phase === "idle",
  };
}

/**
 * The subject grades of the document, as the card shows them.
 *
 * The average is the number the card shows; the effect belongs to the run
 * that improved it (a better grade than the one before).
 */
export function subjectGrades(
  subjects: Record<string, DashboardSubject> | undefined,
): SubjectGrade[] {
  return Object.entries(subjects ?? {})
    .map(([subject, one]) => ({
      subject,
      grade: one.grade,
      lastGrade: typeof one.last_grade === "number" ? one.last_grade : undefined,
      improved: one.improved === true,
    }))
    .sort((a, b) => a.subject.localeCompare(b.subject));
}

/** The phase of the document, as the card knows it. */
export function phaseOf(document: DashboardDocument | undefined): CardPhase {
  const phase = document?.phase;
  if (phase === "idle" || phase === "offered" || phase === "answered") return phase;
  if (phase === "unlocked" || phase === "graded") return phase;
  if (phase === "locked_out" || phase === "expired") return phase;
  if (phase === "awaiting_approval" || phase === "denied") return phase;
  return "idle";
}

/**
 * The minutes that are left until the task runs out.
 *
 * A task without a window has no countdown -- the window is the rule's own
 * ``expiry_minutes``, and a task the parent offered by hand may have none.
 */
export function minutesLeft(dueAt: string | null | undefined, now: Date): number | undefined {
  if (!dueAt) return undefined;
  const due = new Date(dueAt).getTime();
  if (Number.isNaN(due)) return undefined;
  const minutes = Math.ceil((due - now.getTime()) / 60000);
  return minutes > 0 ? minutes : 0;
}

/**
 * The text of the answer the child gave, for the parent card.
 *
 * A multiple-choice task stores the **index** of the chosen option, so the
 * index is mapped back to the text of the option -- the parent wants to read
 * the answer, not to count options.
 */
export function answerText(
  given: unknown,
  options: string[] | undefined,
): string {
  if (typeof given === "number") {
    const option = options?.[given];
    return option ?? String(given);
  }
  if (Array.isArray(given)) {
    return given
      .map((one) => (typeof one === "number" ? (options?.[one] ?? String(one)) : String(one)))
      .join(", ");
  }
  if (given === null || given === undefined) return "";
  return String(given);
}

/**
 * The picture of a task, when it is one the card may show.
 *
 * Only a path of this Home Assistant (``/lerntausch/media/...``, ``/local/...``)
 * or an ``https`` URL: never ``javascript:`` or another scheme.
 */
export function taskImage(value: unknown): string | undefined {
  if (typeof value !== "string") return undefined;
  const text = value.trim();
  return /^(\/(?!\/)|https:\/\/)/.test(text) ? text : undefined;
}

/** Keep a number between 0 and 1. */
function clamp01(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(1, value));
}

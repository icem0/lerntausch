/**
 * The **view model** of the parent card.
 *
 * The parent card answers two questions at once:
 *
 * 1. *What waits for me?* -- the answers that need a confirmation, grouped by
 *    child, each with the answer the child gave **and what the confirmation
 *    would unlock** (the reward behind it). A parent decides faster when they
 *    see what their word is worth.
 * 2. *How is it going?* -- every child with its level, its points, its streak
 *    and the week behind it.
 *
 * The module is pure: it turns the dashboard document into the facts the card
 * shows, without a DOM and without Home Assistant.
 */

import type {
  DashboardApproval,
  DashboardBadge,
  DashboardDocument,
  DashboardExercise,
} from "../ui/base-element";
import type { PhaseStrings } from "../ui/i18n";
import {
  answerText,
  type CardPhase,
  type SubjectGrade,
  subjectGrades,
} from "../child-card/child-view";

/** One answer that waits for a confirmation. */
export interface ApprovalEntry {
  challengeId: string;
  question: string;
  /** The answer the child gave, as text. */
  answer: string;
  attempts?: number;
  resolvedAt?: string;
  /** What the confirmation would unlock. */
  reward: string;
}

/** The waiting answers of one child. */
export interface ApprovalGroup {
  childId: string;
  childName: string;
  entries: ApprovalEntry[];
}

/** One child in the overview of the parent card. */
export interface ParentChildRow {
  childId: string;
  name: string;
  grade?: number;
  phase: CardPhase;
  phaseLabel: string;
  level: number;
  points: number;
  streak: number;
  badges: DashboardBadge[];
  /** The tasks the child solved today and the goal of the day. */
  today: number;
  goal: number;
  locked: boolean;
  lockedUntil?: string | null;
  exercise?: DashboardExercise;
  /** The subject grades of the child (v0.20.0): the average of its finished runs. */
  subjects: SubjectGrade[];
  /** The tasks of the last seven days (the oldest first). */
  week: number[];
}

/** What the parent card shows. */
export interface ParentView {
  /** The waiting answers, grouped by child. */
  groups: ApprovalGroup[];
  /** How many answers wait. */
  pending: number;
  /** The children of the entry. */
  children: ParentChildRow[];
  /** Whether the account behind the card may decide at all. */
  isParent: boolean;
}

/**
 * Turn the dashboard document of a parent into the view the card shows.
 *
 * A document of a child (the card is used by a child account) is **not** a
 * parent document: the card then says in a sentence that it is for parents.
 */
export function buildParentView(
  document: DashboardDocument | undefined,
  phases: PhaseStrings,
): ParentView {
  const isParent = document?.role === "parent";
  // A document of a child carries no waiting answers -- and the card must not
  // show any of them even if it did.
  const groups = isParent ? groupApprovals(document?.pending_approvals || []) : [];
  const week = document?.week || {};
  return {
    groups,
    pending: groups.reduce((sum, group) => sum + group.entries.length, 0),
    children: (document?.children || []).map((child) => childRow(child, phases, week)),
    isParent,
  };
}

/** Group the waiting answers by the child they belong to. */
export function groupApprovals(approvals: DashboardApproval[]): ApprovalGroup[] {
  const groups: ApprovalGroup[] = [];
  for (const approval of approvals) {
    const childId = approval.child_id || "";
    let group = groups.find((one) => one.childId === childId);
    if (!group) {
      group = { childId, childName: approval.child_name || childId, entries: [] };
      groups.push(group);
    }
    group.entries.push({
      challengeId: approval.challenge_id,
      question: approval.question,
      answer: answerText(approval.given_answer, approval.options),
      attempts: approval.attempts,
      resolvedAt: approval.resolved_at,
      reward: approval.reward || "",
    });
  }
  return groups;
}

/** The row of one child in the overview. */
function childRow(
  child: DashboardDocument,
  phases: PhaseStrings,
  week: Record<string, number[]>,
): ParentChildRow {
  const phase = (child.phase || "idle") as CardPhase;
  return {
    childId: child.child_id || "",
    name: child.name || "",
    grade: child.grade,
    phase,
    phaseLabel: phases[phase] || phase,
    level: child.level ?? 1,
    points: child.points ?? 0,
    streak: child.day_streak ?? 0,
    badges: child.badges || [],
    today: child.today ?? 0,
    goal: child.goal ?? 0,
    locked: Boolean(child.locked),
    lockedUntil: child.locked_until,
    exercise: child.exercise,
    subjects: subjectGrades(child.subjects),
    week: week[child.child_id || ""] || [],
  };
}

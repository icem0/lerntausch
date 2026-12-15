/**
 * The learning statistics of the parent card (AP20).
 *
 * The parent document carries the whole result history of the entry (the
 * results inside the history window of the Options dialog). This module
 * counts it per child: what was solved today, in the last seven days and in
 * the whole window, how much of it was right, how many attempts a correct
 * answer took on average, and how many challenges are still open.
 *
 * A child document carries no history at all -- no results, no other
 * children -- so it yields no statistics; the card tells the two apart the
 * same way it does for the approvals.
 *
 * The counting is a pure function of the wire document and the current
 * moment, so it is tested without a browser. "Today" is the calendar day of
 * the browser, the clock the parent reads the card by.
 */

import { type ExerciseTally, tallyExercises } from "./card-exercise";
import type { WireResult, WireState } from "./card-model";

/** A count of solved challenges and how many of them were right. */
export interface Tally {
  solved: number;
  correct: number;
}

/** The statistics of one child. */
export interface ChildStatistics {
  childId: string;
  name: string;
  today: Tally;
  week: Tally;
  total: Tally;
  /** The share of correct results in the whole window, 0..100, or undefined without results. */
  rate?: number;
  /** The average attempts of a correct result, or undefined without one. */
  attempts?: number;
  /** The challenges handed out and not resolved yet. */
  open: number;
}

/** What the card may show about the statistics. */
export interface StatisticsView {
  /** Whether the document carries the history at all (parent: yes, child: no). */
  present: boolean;
  children: ChildStatistics[];
  /** The finished runs per exercise (v0.17.2). */
  exercises?: ExerciseTally[];
}

const DAY_MS = 24 * 60 * 60 * 1000;

/**
 * Count the statistics of a wire document at the moment ``now``.
 *
 * The rows follow the order of the children in the document. A result of a
 * child the document does not list (a child that was removed) is not shown:
 * the parent cannot act on it any more.
 */
export function resolveStatistics(state: WireState | undefined, now: Date): StatisticsView {
  if (!state || !Array.isArray(state.results) || !Array.isArray(state.children)) {
    return { present: false, children: [] };
  }
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  // Seven calendar days including today.
  const startOfWeek = startOfToday - 6 * DAY_MS;
  const resolved = new Set(
    state.results.map((result) => result?.challenge_id).filter((id) => typeof id === "string"),
  );
  const rows: ChildStatistics[] = [];
  for (const child of state.children) {
    const childId = typeof child?.child_id === "string" ? child.child_id : "";
    if (!childId) continue;
    // An expired task without an answer is "not tried": it counts neither way (v0.17.2).
    const results = state.results.filter(
      (result) => result?.child_id === childId && !(result.correct !== true && result.attempts === 0),
    );
    const total = tally(results);
    const today = tally(results.filter((result) => since(result, startOfToday)));
    const week = tally(results.filter((result) => since(result, startOfWeek)));
    const attempts = results
      .filter((result) => result.correct === true && typeof result.attempts === "number")
      .map((result) => result.attempts as number);
    const open = (state.challenges ?? []).filter(
      (challenge) =>
        challenge?.child_id === childId &&
        typeof challenge.challenge_id === "string" &&
        !resolved.has(challenge.challenge_id),
    ).length;
    rows.push({
      childId,
      name: typeof child.name === "string" && child.name.trim() ? child.name.trim() : childId,
      today,
      week,
      total,
      rate: total.solved > 0 ? Math.round((100 * total.correct) / total.solved) : undefined,
      attempts: attempts.length > 0 ? roundOne(average(attempts)) : undefined,
      open,
    });
  }
  const exercises = tallyExercises(state.exercise_runs, state.exercise_progress?.exercises);
  return { present: true, children: rows, exercises };
}

/** Count the results and the correct ones among them. */
function tally(results: WireResult[]): Tally {
  return {
    solved: results.length,
    correct: results.filter((result) => result.correct === true).length,
  };
}

/** Whether a result came in at or after ``start`` (milliseconds). */
function since(result: WireResult, start: number): boolean {
  if (typeof result.resolved_at !== "string" || !result.resolved_at) return false;
  const moment = new Date(result.resolved_at).getTime();
  return !Number.isNaN(moment) && moment >= start;
}

function average(values: number[]): number {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function roundOne(value: number): number {
  return Math.round(value * 10) / 10;
}

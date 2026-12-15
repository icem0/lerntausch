/**
 * The exercise of a child on the card (v0.17.2).
 *
 * Above the task the child sees where it stands in its current exercise
 * ("Mathe-Woche: 5 von 7 richtig, noch 4 Aufgaben") and, once a run ended,
 * the outcome ("Geschafft! Belohnung: Tablet" or "Nicht geschafft. Neuer
 * Anlauf ab 15:30"). The record is the backend's
 * ``logic/exercise_progress.run_progress``: counts and names, no task id.
 * The parent card counts the runs per exercise for its statistics.
 */

import { escapeHtml, formatTime } from "./card-model";
import type { ExerciseCardStrings } from "./card-exercise-strings";

/** One wire record of a run (``status.exercise`` or ``exercise_progress.children``). */
export interface WireExerciseProgress {
  exercise_id?: string;
  exercise?: string;
  status?: string;
  right?: number;
  wrong?: number;
  done?: number;
  left?: number;
  count?: number;
  required?: number;
  needed?: number;
  reward?: string;
  retry_at?: string | null;
}

/** The parent document's progress block. */
export interface WireExerciseBlock {
  children?: Record<string, WireExerciseProgress | null>;
  exercises?: Record<string, string>;
}

/** One stored run as the parent document holds it (``exercise_runs``). */
export interface WireRun {
  exercise_id?: string;
  child_id?: string;
  status?: string;
}

/** The progress the card shows. */
export interface ExerciseProgress {
  name: string;
  status: string;
  right: number;
  required: number;
  left: number;
  count: number;
  reward: string;
  retryAt?: string;
}

function whole(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

/** Read one wire record; nothing for a missing or broken one. */
export function exerciseFrom(wire: WireExerciseProgress | null | undefined): ExerciseProgress | undefined {
  if (!wire || typeof wire !== "object" || typeof wire.status !== "string") return undefined;
  return {
    name: typeof wire.exercise === "string" ? wire.exercise : "",
    status: wire.status,
    right: whole(wire.right),
    required: whole(wire.required),
    left: whole(wire.left),
    count: whole(wire.count),
    reward: typeof wire.reward === "string" ? wire.reward : "",
    retryAt: typeof wire.retry_at === "string" ? wire.retry_at : undefined,
  };
}

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/%(\w+)%/g, (whole, key: string) => (key in values ? String(values[key]) : whole));
}

/** The line above the task; empty without an exercise. */
export function renderExercise(
  progress: ExerciseProgress | undefined,
  strings: ExerciseCardStrings,
  language?: string,
): string {
  if (!progress || progress.status === "not_started") return "";
  const values = { name: progress.name, right: progress.right, required: progress.required, left: progress.left };
  let line = fill(strings.exerciseProgress, values);
  let tone = "";
  if (progress.status === "passed") {
    line = fill(strings.exercisePassed, values);
    if (progress.reward) line += ` ${fill(strings.exerciseReward, { reward: progress.reward })}`;
    tone = " ok";
  } else if (progress.status === "failed") {
    line = fill(strings.exerciseFailed, values);
    if (progress.retryAt) line += ` ${fill(strings.exerciseRetry, { time: formatTime(progress.retryAt, language) })}`;
    tone = " no";
  } else if (progress.status === "expired") {
    line = fill(strings.exerciseExpired, values);
  }
  return `<div class="exercise${tone}" role="status">${escapeHtml(line)}</div>`;
}

/** The runs of one exercise, counted for the parent's statistics. */
export interface ExerciseTally {
  name: string;
  passed: number;
  failed: number;
  expired: number;
}

/** Count the stored runs per exercise; open runs are not counted yet. */
export function tallyExercises(runs: WireRun[] | undefined, names: Record<string, string> = {}): ExerciseTally[] {
  const rows = new Map<string, ExerciseTally>();
  for (const run of Array.isArray(runs) ? runs : []) {
    const id = typeof run?.exercise_id === "string" ? run.exercise_id : "";
    if (!id || !["passed", "failed", "expired"].includes(String(run.status))) continue;
    const row = rows.get(id) ?? { name: names[id] || id, passed: 0, failed: 0, expired: 0 };
    row[run.status as "passed" | "failed" | "expired"] += 1;
    rows.set(id, row);
  }
  return [...rows.values()];
}

/**
 * The exercises page of the panel, as data (v0.17.0, v0.20.0).
 *
 * An exercise says which tasks a child works through (a filter or a fixed
 * list) and how many of them it draws. **Who** gets it, **when**, **what for**
 * and **which grade passes** live on an assignment
 * (:mod:`./panel-assignments-model`). This module turns the document into the
 * rows the page shows; it is pure, so it is tested without a browser.
 */

import type { PanelDocument, PanelExercise, PanelRun } from "./panel-model";

/** How an exercise repeats (``daily``/``weekly``/``monthly`` since v0.17.1). */
export const REPEAT_MODES = ["once", "again", "daily", "weekly", "monthly"] as const;
export type RepeatMode = (typeof REPEAT_MODES)[number];

/** Whether a value names a repeat mode. */
export function isRepeatMode(value: unknown): value is RepeatMode {
  return typeof value === "string" && (REPEAT_MODES as readonly string[]).includes(value);
}

/** One exercise as the page shows and edits it. */
export interface ExerciseItem {
  id: string;
  name: string;
  enabled: boolean;
  source: "filter" | "tasks";
  taskIds: string[];
  filterSubject: string;
  /** The class of the filter; empty for any class. */
  filterGrade: string;
  /** The school type of the filter; empty for any school type. */
  filterSchoolType: string;
  filterTags: string[];
  filterSetIds: string[];
  filterLang: string;
  count: number;
  repeat: RepeatMode;
  retryMinutes: number;
  requireApproval: boolean;
  /** The period of a recurring exercise (v0.17.1): weekday 0 = Monday, day of month, HH:MM. */
  periodWeekday: number;
  periodDay: number;
  periodTime: string;
  /** A filter from before v1.3.0 that still follows the children ticked on the sets. */
  legacySets: boolean;
  /** Per child it reaches: how many tasks it could draw now. */
  available: Record<string, number>;
}

/** One run of a child, ready to be shown. */
export interface RunRow {
  exerciseId: string;
  name: string;
  status: string;
  current: boolean;
  count: number;
  right: number;
  wrong: number;
  /** The grade 1..6 of a finished run (v0.20.0). */
  grade?: number;
  /** The grade the run had to reach to pass (v0.20.0). */
  passGrade?: number;
  /** The subject the run counts for (v0.20.0). */
  subject?: string;
  startedAt: string;
  finishedAt: string;
}

/** One child and its runs, newest first. */
export interface ExerciseChild {
  id: string;
  name: string;
  runs: RunRow[];
}

/** Everything the exercises page reads from the document. */
export interface ExercisePage {
  items: ExerciseItem[];
  children: ExerciseChild[];
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

function count(value: unknown, fallback = 0): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function texts(value: unknown): string[] {
  return Array.isArray(value) ? value.map(text).filter((one) => one !== "") : [];
}

function item(exercise: PanelExercise): ExerciseItem {
  const available: Record<string, number> = {};
  for (const [child, number] of Object.entries(exercise.available ?? {})) available[child] = count(number);
  const grade = exercise.filter_grade;
  return {
    id: text(exercise.exercise_id),
    name: text(exercise.name) || text(exercise.exercise_id),
    enabled: exercise.enabled !== false,
    source: exercise.source === "tasks" ? "tasks" : "filter",
    taskIds: texts(exercise.task_ids),
    filterSubject: text(exercise.filter_subject),
    filterGrade: typeof grade === "number" ? String(grade) : "",
    filterSchoolType: text(exercise.filter_school_type),
    filterTags: texts(exercise.filter_tags),
    filterSetIds: texts(exercise.filter_set_ids),
    filterLang: text(exercise.filter_lang),
    count: count(exercise.count, 10),
    repeat: isRepeatMode(exercise.repeat) ? exercise.repeat : "once",
    retryMinutes: count(exercise.retry_minutes),
    requireApproval: exercise.require_approval === true,
    periodWeekday: count(exercise.period_weekday),
    periodDay: count(exercise.period_day, 1),
    periodTime: text(exercise.period_time) || "00:00",
    legacySets: exercise.source !== "tasks" && exercise.legacy_sets === true,
    available,
  };
}

function run(one: PanelRun): RunRow {
  const grade = one.grade;
  const passGrade = one.pass_grade;
  return {
    exerciseId: text(one.exercise_id),
    name: text(one.name) || text(one.exercise_id),
    status: text(one.status) || "open",
    current: one.current === true,
    count: count(one.count),
    right: count(one.right),
    wrong: count(one.wrong),
    grade: typeof grade === "number" ? grade : undefined,
    passGrade: typeof passGrade === "number" ? passGrade : undefined,
    subject: text(one.subject),
    startedAt: text(one.started_at),
    finishedAt: text(one.finished_at),
  };
}

/** Resolve the exercises page from the document. */
export function resolveExercisePage(document?: PanelDocument): ExercisePage {
  const items = (Array.isArray(document?.exercises) ? document.exercises : []).map(item);
  const children = (Array.isArray(document?.children) ? document.children : []).map((child) => ({
    id: text(child.child_id),
    name: text(child.name) || text(child.child_id),
    runs: (Array.isArray(child.runs) ? child.runs : []).map(run),
  }));
  return { items, children };
}

/**
 * Whether the children ticked on the task sets still decide anything (v1.3.0):
 * in an entry without exercises, and for a filter from before v1.3.0.
 */
export function setTicksMatter(page: ExercisePage): boolean {
  return !page.items.length || page.items.some((one) => one.legacySets);
}

/** Whether an exercise repeats once per period. */
export function periodic(mode: RepeatMode): boolean {
  return mode === "daily" || mode === "weekly" || mode === "monthly";
}

/** The finished runs of a child for an exercise, newest first: its history. */
export function history(child: ExerciseChild, exerciseId: string): RunRow[] {
  return child.runs.filter((one) => one.exerciseId === exerciseId && one.status !== "open");
}

/** The newest run of a child for an exercise, if it has one. */
export function latestRun(child: ExerciseChild, exerciseId: string): RunRow | undefined {
  return child.runs.find((one) => one.exerciseId === exerciseId);
}

/** The share of right answers of a run, in whole percent. */
export function percent(right: number, total: number): number {
  return total > 0 ? Math.round((right / total) * 100) : 0;
}

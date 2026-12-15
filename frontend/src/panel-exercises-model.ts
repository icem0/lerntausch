/**
 * The exercises page of the panel, as data (v0.17.0).
 *
 * An exercise says which tasks a child works through (a filter or a fixed
 * list), how many of them it draws (X), how many have to be right at the
 * first try (Y), and which reward a passed exercise gives. This module turns
 * the document into the rows the page shows; it is pure, so it is tested
 * without a browser.
 */

import type { PanelDocument, PanelExercise, PanelRun } from "./panel-model";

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
  filterTags: string[];
  filterSetIds: string[];
  filterLang: string;
  count: number;
  required: number;
  allChildren: boolean;
  childIds: string[];
  reward: string;
  repeat: "once" | "again";
  retryMinutes: number;
  requireApproval: boolean;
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
  required: number;
  right: number;
  wrong: number;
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
  /** The names of the rewards an exercise can give. */
  rewards: string[];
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
    filterTags: texts(exercise.filter_tags),
    filterSetIds: texts(exercise.filter_set_ids),
    filterLang: text(exercise.filter_lang),
    count: count(exercise.count, 10),
    required: count(exercise.required, 7),
    allChildren: exercise.all_children !== false,
    childIds: texts(exercise.child_ids),
    reward: text(exercise.reward),
    repeat: exercise.repeat === "again" ? "again" : "once",
    retryMinutes: count(exercise.retry_minutes),
    requireApproval: exercise.require_approval === true,
    available,
  };
}

function run(one: PanelRun): RunRow {
  return {
    exerciseId: text(one.exercise_id),
    name: text(one.name) || text(one.exercise_id),
    status: text(one.status) || "open",
    current: one.current === true,
    count: count(one.count),
    required: count(one.required),
    right: count(one.right),
    wrong: count(one.wrong),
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
  return { items, children, rewards: texts(document?.reward_defs) };
}

/** Whether an exercise is meant for a child. */
export function reaches(item: ExerciseItem, childId: string): boolean {
  return item.allChildren || item.childIds.includes(childId);
}

/** The newest run of a child for an exercise, if it has one. */
export function latestRun(child: ExerciseChild, exerciseId: string): RunRow | undefined {
  return child.runs.find((one) => one.exerciseId === exerciseId);
}

/** How many right answers a run still needs: never below zero. */
export function stillNeeded(row: RunRow): number {
  return Math.max(0, row.required - row.right);
}

/** The share of right answers an exercise asks for, in whole percent. */
export function percent(required: number, total: number): number {
  return total > 0 ? Math.round((required / total) * 100) : 0;
}

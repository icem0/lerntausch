/**
 * The query of the task page of the config panel (December 2026).
 *
 * An entry may hold **hundreds** of tasks -- the catalog, imported
 * ``lerntausch.tasks`` decks, tasks a parent wrote by hand -- for many Fächer
 * and classes. A single table of all of them is unusable, so the task page
 * filters (search, Fach, class, kind, topic), groups (by Fach, class or kind)
 * and pages the list.
 *
 * Everything here is a **pure function** of the resolved tasks and the query,
 * so the page can be tested without a browser (``panel-tasks.test.ts``) and
 * the element only keeps the query as its state.
 */

import type { PanelTaskRow } from "./panel-model";

/** The value of a select that keeps every task. */
export const ALL = "";
/** The value of a select that keeps the tasks **without** that key. */
export const NONE = "-";

/** How the task page groups the tasks. */
export type TaskGrouping = "subject" | "grade" | "kind" | "none";

/** The page sizes the task page offers. */
export const PAGE_SIZES = [25, 50, 100] as const;

/** What the parent asked the task page for. */
export interface TaskQuery {
  /** Free text: matched against the question, the id and the topics. */
  search: string;
  /** A Fach key, {@link ALL} or {@link NONE}. */
  subject: string;
  /** A class as text, {@link ALL} or {@link NONE}. */
  grade: string;
  /** A kind (``math``, ``mc``, ``vocab``) or {@link ALL}. */
  kind: string;
  /** A topic or {@link ALL}. */
  topic: string;
  /** A language code, {@link ALL} or {@link NONE}. */
  lang: string;
  /** A task set id, {@link ALL} or {@link NONE} (the tasks in no set). */
  set: string;
  /** A child id ({@link ALL}): the tasks the rotation may offer that child. */
  child: string;
  group: TaskGrouping;
  /** The page, counted from 1. */
  page: number;
  pageSize: number;
}

/** The query of a page that was just opened: everything, grouped by Fach. */
export function defaultTaskQuery(): TaskQuery {
  return {
    search: "",
    subject: ALL,
    grade: ALL,
    kind: ALL,
    topic: ALL,
    lang: ALL,
    set: ALL,
    child: ALL,
    group: "subject",
    page: 1,
    pageSize: PAGE_SIZES[0],
  };
}

/** One group of tasks on the current page. */
export interface TaskGroup {
  /** The grouping key: a Fach, a class as text, a kind -- or {@link NONE}. */
  key: string;
  /** How many tasks of the **whole** filtered list fall into this group. */
  total: number;
  rows: PanelTaskRow[];
}

/** The values the selects offer: only the ones the tasks really carry. */
export interface TaskOptions {
  subjects: string[];
  grades: number[];
  kinds: string[];
  topics: string[];
  langs: string[];
  /** Whether some task has no Fach (the select offers "without Fach"). */
  withoutSubject: boolean;
  withoutGrade: boolean;
  /** Whether some task names no language (the select offers "without language"). */
  withoutLang: boolean;
}

/** The answer of one query. */
export interface TaskPage {
  /** All tasks of the entry. */
  total: number;
  /** The tasks the filters keep. */
  matched: number;
  /** The page shown -- the query's page, clamped to the pages there are. */
  page: number;
  pages: number;
  /** The position of the first and the last shown task, counted from 1. */
  from: number;
  to: number;
  groups: TaskGroup[];
  options: TaskOptions;
  /** Whether any filter is set (the page offers to reset them). */
  filtered: boolean;
  /** The ids of every task the filters keep, in the order shown. */
  matchedIds: string[];
}

/** The text a search is matched against, lower case. */
function haystack(task: PanelTaskRow): string {
  return [task.question, task.id, task.subject, ...task.tags].join(" ").toLowerCase();
}

/** Whether one task passes the filters of the query. */
function matches(
  task: PanelTaskRow,
  query: TaskQuery,
  words: string[],
  offered?: ReadonlySet<string>,
): boolean {
  if (query.set === NONE ? task.sets.length > 0 : query.set && !task.sets.includes(query.set)) {
    return false;
  }
  if (query.child && offered && !offered.has(task.id)) return false;
  if (query.subject === NONE ? task.subject !== "" : query.subject && task.subject !== query.subject) {
    return false;
  }
  if (query.grade === NONE) {
    if (task.grade !== undefined) return false;
  } else if (query.grade && String(task.grade) !== query.grade) {
    return false;
  }
  if (query.kind && task.kind !== query.kind) return false;
  if (query.topic && !task.tags.includes(query.topic)) return false;
  if (query.lang === NONE ? task.lang !== "" : query.lang && task.lang !== query.lang) return false;
  if (words.length) {
    const text = haystack(task);
    if (!words.every((word) => text.includes(word))) return false;
  }
  return true;
}

/** The grouping key of one task. */
export function groupKey(task: PanelTaskRow, group: TaskGrouping): string {
  if (group === "subject") return task.subject || NONE;
  if (group === "grade") return task.grade === undefined ? NONE : String(task.grade);
  if (group === "kind") return task.kind || NONE;
  return "";
}

/** Compare two group keys: the tasks without a key go last, classes numerically. */
function compareKeys(a: string, b: string, group: TaskGrouping): number {
  if (a === b) return 0;
  if (a === NONE) return 1;
  if (b === NONE) return -1;
  if (group === "grade") return Number(a) - Number(b);
  return a.localeCompare(b);
}

/** The order inside a group: by class, then by question. */
function compareTasks(a: PanelTaskRow, b: PanelTaskRow): number {
  const ga = a.grade ?? Number.MAX_SAFE_INTEGER;
  const gb = b.grade ?? Number.MAX_SAFE_INTEGER;
  if (ga !== gb) return ga - gb;
  return (a.question || a.id).localeCompare(b.question || b.id, undefined, { numeric: true });
}

/** The values the selects offer for a list of tasks. */
export function taskOptions(tasks: PanelTaskRow[]): TaskOptions {
  const subjects = new Set<string>();
  const grades = new Set<number>();
  const kinds = new Set<string>();
  const topics = new Set<string>();
  const langs = new Set<string>();
  let withoutSubject = false;
  let withoutGrade = false;
  let withoutLang = false;
  for (const task of tasks) {
    if (task.subject) subjects.add(task.subject);
    else withoutSubject = true;
    if (task.grade !== undefined) grades.add(task.grade);
    else withoutGrade = true;
    if (task.kind) kinds.add(task.kind);
    for (const tag of task.tags) topics.add(tag);
    if (task.lang) langs.add(task.lang);
    else withoutLang = true;
  }
  return {
    subjects: [...subjects].sort(),
    grades: [...grades].sort((a, b) => a - b),
    kinds: [...kinds].sort(),
    topics: [...topics].sort(),
    langs: [...langs].sort(),
    withoutSubject,
    withoutGrade,
    withoutLang,
  };
}

/**
 * Answer one query: filter, sort, group and page the tasks.
 *
 * The list is sorted by group first, so a group never spreads over pages in a
 * different order; a group that starts on one page and continues on the next
 * is named again on the next page, with its total.
 */
export function queryTasks(
  tasks: PanelTaskRow[],
  query: TaskQuery,
  offered?: ReadonlySet<string>,
): TaskPage {
  const words = query.search.toLowerCase().split(/\s+/).filter((word) => word !== "");
  const kept = tasks.filter((task) => matches(task, query, words, offered));
  const sorted = kept
    .map((task) => ({ task, key: groupKey(task, query.group) }))
    .sort((a, b) => compareKeys(a.key, b.key, query.group) || compareTasks(a.task, b.task));
  const totals = new Map<string, number>();
  for (const { key } of sorted) totals.set(key, (totals.get(key) ?? 0) + 1);

  const pageSize = Math.max(1, Math.floor(query.pageSize) || PAGE_SIZES[0]);
  const pages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const page = Math.min(Math.max(1, Math.floor(query.page) || 1), pages);
  const start = (page - 1) * pageSize;
  const slice = sorted.slice(start, start + pageSize);

  const groups: TaskGroup[] = [];
  for (const { task, key } of slice) {
    const last = groups[groups.length - 1];
    if (last && last.key === key) last.rows.push(task);
    else groups.push({ key, total: totals.get(key) ?? 0, rows: [task] });
  }
  return {
    total: tasks.length,
    matched: sorted.length,
    page,
    pages,
    from: slice.length ? start + 1 : 0,
    to: start + slice.length,
    groups,
    options: taskOptions(tasks),
    filtered:
      words.length > 0 ||
      query.subject !== ALL ||
      query.grade !== ALL ||
      query.kind !== ALL ||
      query.topic !== ALL ||
      query.lang !== ALL ||
      query.set !== ALL ||
      query.child !== ALL,
    matchedIds: sorted.map(({ task }) => task.id),
  };
}

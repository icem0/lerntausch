/**
 * The task picker of the exercise form (v1.3.0).
 *
 * One list for both ways to choose: the filters above it narrow the tasks, and
 * the parent takes **every match** (also later ones) or ticks **single tasks**.
 * The matches are computed here with the rule the backend draws by
 * (``logic/exercise_candidates.py``), so what the list shows is what a round
 * may contain. The search only helps to find tasks to tick; it is not part of
 * an exercise, so it is offered with the ticks only.
 *
 * The head, the list and the summary are rendered on their own: a tick must
 * not scroll the list back to its top, and typing must keep its caret.
 */

import { escapeHtml } from "./card-model";
import type { ExerciseForm } from "./panel-exercises";
import { fill, languageLabel, schoolTypeLabel, subjectLabel, topicLabel } from "./panel-labels";
import type { PanelTaskRow } from "./panel-model";
import type { PanelViewState } from "./panel-view";

/** How many tasks the list shows before it offers more. */
export const PICK_STEP = 50;

function esc(value: string): string {
  return escapeHtml(value);
}

/** The tasks an exercise can hold: a calculation made at runtime belongs to one child. */
export function pickable(tasks: PanelTaskRow[]): PanelTaskRow[] {
  return tasks.filter((task) => task.grade !== undefined || !/^math:g\d+:/.test(task.id));
}

function fits(task: PanelTaskRow, form: ExerciseForm, words: string[]): boolean {
  if (form.filterSubject && task.subject !== form.filterSubject) return false;
  if (form.filterGrade && String(task.grade ?? "") !== form.filterGrade) return false;
  if (form.filterSchoolType && task.schoolType !== form.filterSchoolType) return false;
  if (form.filterLang && task.lang !== form.filterLang) return false;
  if (form.filterTags.length && !form.filterTags.some((tag) => task.tags.includes(tag))) return false;
  if (form.filterSetIds.length && !form.filterSetIds.some((set) => task.sets.includes(set))) return false;
  const text = `${task.title} ${task.question} ${task.id} ${task.tags.join(" ")}`.toLowerCase();
  return words.every((word) => text.includes(word));
}

/** The tasks that match the filters (and, with ticks, the search), sorted to be read. */
export function pickMatches(tasks: PanelTaskRow[], form: ExerciseForm): PanelTaskRow[] {
  const words = form.source === "tasks" ? form.search.toLowerCase().split(/\s+/).filter((word) => word) : [];
  return pickable(tasks)
    .filter((task) => fits(task, form, words))
    .sort(
      (a, b) =>
        a.subject.localeCompare(b.subject) ||
        (a.grade ?? 0) - (b.grade ?? 0) ||
        a.question.localeCompare(b.question, undefined, { numeric: true }),
    );
}

function choices(values: string[], selected: string, label: (value: string) => string, first: string): string {
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return (
    `<option value="">${esc(first)}</option>` +
    all
      .map((value) => `<option value="${esc(value)}"${value === selected ? " selected" : ""}>${esc(label(value))}</option>`)
      .join("")
  );
}

function unique(values: string[]): string[] {
  return [...new Set(values.filter((one) => one !== ""))].sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
}

/** The chosen topics or sets, each with a button that takes it out. */
function chosenChips(action: string, values: string[], label: (value: string) => string, view: PanelViewState): string {
  return values
    .map(
      (value) =>
        `<button class="plain small" data-action="${action}" data-value="${esc(value)}" aria-label="${esc(
          fill(view.strings.exDropFilter, { name: label(value) }),
        )}">${esc(label(value))} ✕</button>`,
    )
    .join("");
}

/** Step 1: the filters. */
function filters(form: ExerciseForm, view: PanelViewState): string {
  const { strings, resolution } = view;
  const tasks = pickable(resolution.tasks);
  const field = (name: string, label: string, options: string): string =>
    `<label>${esc(label)}<select data-exercise="${name}">${options}</select></label>`;
  const tags = unique(tasks.reduce((all, task) => all.concat(task.tags), [] as string[]));
  const setName = (id: string): string => resolution.taskSets.find((set) => set.id === id)?.name ?? id;
  const tagName = (tag: string): string => topicLabel(tag, view.labels);
  const adder = (name: string, label: string, all: string[], chosen: string[], text: (value: string) => string): string =>
    all.length
      ? field(name, label, choices(all.filter((one) => !chosen.includes(one)), "", text, chosen.length ? strings.exAddMore : strings.exAny))
      : "";
  const schoolTypes = unique(tasks.map((task) => task.schoolType));
  const langs = unique(tasks.map((task) => task.lang));
  const chips =
    chosenChips("x-drop-tag", form.filterTags, tagName, view) + chosenChips("x-drop-set", form.filterSetIds, setName, view);
  return `<div class="toolbar">
      ${field("filterSubject", strings.subject, choices(unique(tasks.map((task) => task.subject)), form.filterSubject, (key) => subjectLabel(key, view.language, view.labels), strings.exAny))}
      ${field("filterGrade", strings.exGrade, choices(unique(tasks.map((task) => String(task.grade ?? ""))), form.filterGrade, (grade) => fill(strings.gradeN, { grade }), strings.exAny))}
      ${adder("addTag", strings.exTags, tags, form.filterTags, tagName)}
      ${adder("addSet", strings.setColumn, resolution.taskSets.map((set) => set.id), form.filterSetIds, setName)}
      ${schoolTypes.length || form.filterSchoolType ? field("filterSchoolType", strings.schoolType, choices(schoolTypes, form.filterSchoolType, (key) => schoolTypeLabel(key, view.labels), strings.exAny)) : ""}
      ${langs.length > 1 || form.filterLang ? field("filterLang", strings.language, choices(langs, form.filterLang, (code) => languageLabel(code, view.language), strings.exAny)) : ""}
    </div>
    ${chips ? `<div class="exchange-row">${chips}</div>` : ""}`;
}

/** The line above the list: tick every match, and how many are ticked. */
export function renderPickHead(form: ExerciseForm, view: PanelViewState): string {
  const { strings } = view;
  const matches = pickMatches(view.resolution.tasks, form);
  if (form.source !== "tasks") return `<strong>${esc(fill(strings.exMatches, { count: matches.length }))}</strong>`;
  const chosen = new Set(form.taskIds);
  const all = matches.length > 0 && matches.every((task) => chosen.has(task.id));
  return `<label class="check"><input type="checkbox" data-exercise="all"${all ? " checked" : ""}${
    matches.length ? "" : " disabled"
  }> <strong>${esc(fill(strings.exTickMatches, { count: matches.length }))}</strong></label>
    <span class="exchange-row">
      <label class="check"><input type="checkbox" data-exercise="onlyChosen"${form.onlyChosen ? " checked" : ""}> ${esc(strings.exOnlyChosen)} (${chosen.size})</label>
      ${chosen.size ? `<button class="plain small" data-action="x-clear">${esc(strings.exClearTasks)}</button>` : ""}
    </span>`;
}

/** The tasks themselves: with a tick each, or as the plain list of the matches. */
export function renderPickList(form: ExerciseForm, view: PanelViewState): string {
  const { strings, resolution } = view;
  const chosen = new Set(form.taskIds);
  const ticks = form.source === "tasks";
  const tasks =
    ticks && form.onlyChosen
      ? pickable(resolution.tasks).filter((task) => chosen.has(task.id))
      : pickMatches(resolution.tasks, form);
  if (!tasks.length) return `<p class="muted pick-row">${esc(resolution.tasks.length ? strings.noMatch : strings.noTasks)}</p>`;
  const names = new Map(resolution.taskSets.map((set) => [set.id, set.name]));
  const rows = tasks
    .slice(0, form.shown)
    .map((task) => {
      const facts = [
        task.subject ? subjectLabel(task.subject, view.language, view.labels) : "",
        task.grade === undefined ? "" : fill(strings.gradeN, { grade: task.grade }),
        task.tags.map((tag) => topicLabel(tag, view.labels)).join(", "),
        task.sets.map((id) => names.get(id) ?? id).join(", "),
      ].filter((fact) => fact);
      const box = ticks
        ? `<input type="checkbox" data-exercise="task" data-task="${esc(task.id)}"${chosen.has(task.id) ? " checked" : ""}>`
        : "";
      const tag = ticks ? "label" : "div";
      return `<${tag} class="pick-row">${box}<span class="pick-text">${esc(
        task.title || task.question || task.id,
      )}</span><span class="muted small">${esc(facts.join(" · "))}</span></${tag}>`;
    })
    .join("");
  const rest = tasks.length - form.shown;
  const more =
    rest > 0
      ? `<div class="pick-row"><button class="plain small" data-action="x-more">${esc(fill(strings.exShowMore, { count: rest }))}</button></div>`
      : "";
  return rows + more;
}

/** The sentence below the form: how many tasks there are, and whether they are enough. */
export function renderPickSummary(form: ExerciseForm, view: PanelViewState): string {
  const { strings } = view;
  const ticks = form.source === "tasks";
  const matches = pickMatches(view.resolution.tasks, form);
  const available = ticks ? form.taskIds.length : matches.length;
  const count = Number.parseInt(form.count, 10) || 0;
  const parts = [fill(ticks ? strings.exSumTasks : strings.exSumFilter, { available, count })];
  if (ticks && !available) parts.push(strings.exNeedTasks);
  else if (available < count) parts.push(ticks ? fill(strings.exSumShort, { available }) : strings.exSumWaits);
  const found = new Set(matches.map((task) => task.id));
  const outside = ticks ? form.taskIds.filter((id) => !found.has(id)).length : 0;
  if (outside) parts.push(fill(strings.exSumOutside, { count: outside }));
  return `<p class="${available < count || !available ? "notice" : "pick-ok"}" role="status">${esc(parts.join(" "))}</p>`;
}

/** Steps 1 and 2 of the form: find the tasks, take them. */
export function renderPick(form: ExerciseForm, view: PanelViewState): string {
  const { strings } = view;
  const way = (source: string, label: string, hint: string): string =>
    `<button data-action="x-source" data-source="${source}" aria-pressed="${form.source === source}"><strong>${esc(
      label,
    )}</strong><span class="small">${esc(hint)}</span></button>`;
  const search =
    form.source === "tasks"
      ? `<div class="toolbar"><label>${esc(strings.search)}<input type="text" data-exercise="search" value="${esc(
          form.search,
        )}" placeholder="${esc(strings.searchPlaceholder)}"></label></div>`
      : "";
  return `<h4>${esc(strings.exStepFind)}</h4>
    ${filters(form, view)}
    <p class="hint small">${esc(strings.exFilterHint)}</p>
    <h4>${esc(strings.exStepTake)}</h4>
    <div class="ways">${way("filter", strings.exSourceFilter, strings.exSourceFilterHint)}${way(
      "tasks",
      strings.exSourceTasks,
      strings.exSourceTasksHint,
    )}</div>
    ${search}
    <div class="pick">
      <div class="pick-head">${renderPickHead(form, view)}</div>
      <div class="pick-list">${renderPickList(form, view)}</div>
    </div>`;
}

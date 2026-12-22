/**
 * Markup of the task page of the config panel (December 2026).
 *
 * The page has two parts, rendered separately: the **toolbar** (search and
 * filters) and the **results** (the grouped, paged table). Typing in the search
 * field re-renders only the results, so the field keeps its focus and caret.
 */

import { escapeHtml } from "./card-model";
import { emptyExchange, renderExchange } from "./panel-exchange";
import { emptyTags, renderTags } from "./panel-tags";
import { schoolTypeLabel } from "./card-school";
import { taskImage } from "./child-card/child-view";
import type { PanelTaskRow } from "./panel-model";
import { setTicksMatter } from "./panel-exercises-model";
import { orphanIds } from "./panel-sets-model";
import { emptyGenerate, renderGenerate } from "./panel-generate";
import { IMAGE_ACCEPT } from "./panel-images";
import { fill, kindLabel, languageLabel, subjectLabel, topicLabel } from "./panel-labels";
import {
  ALL,
  NONE,
  PAGE_SIZES,
  type TaskGroup,
  type TaskGrouping,
  type TaskOptions,
  queryTasks,
  taskOptions,
} from "./panel-tasks";
import type { PanelStrings } from "./panel-strings";
import {
  renderPageCheckbox,
  renderRowCheckbox,
  renderSelectionBar,
  renderSetChips,
  renderSetsBlock,
} from "./panel-sets";
import type { PanelViewState } from "./panel-view";
import { renderTaskPreview } from "./panel-task-preview";

function option(value: string, label: string, selected: string): string {
  const mark = value === selected ? " selected" : "";
  return `<option value="${escapeHtml(value)}"${mark}>${escapeHtml(label)}</option>`;
}

function select(name: string, label: string, options: string): string {
  return `<label>${escapeHtml(label)}<select data-filter="${name}">${options}</select></label>`;
}

/** The search field and the selects, offering only the values the tasks carry. */
export function renderTaskToolbar(view: PanelViewState, options: TaskOptions): string {
  const { strings } = view;
  const query = view.taskQuery;
  const subjects =
    option(ALL, strings.allSubjects, query.subject) +
    options.subjects
      .map((key) => option(key, subjectLabel(key, view.language, view.labels), query.subject))
      .join("") +
    (options.withoutSubject ? option(NONE, strings.noSubject, query.subject) : "");
  const grades =
    option(ALL, strings.allGrades, query.grade) +
    options.grades
      .map((grade) => option(String(grade), fill(strings.gradeN, { grade }), query.grade))
      .join("") +
    (options.withoutGrade ? option(NONE, strings.noGrade, query.grade) : "");
  const kinds =
    option(ALL, strings.allKinds, query.kind) +
    options.kinds.map((kind) => option(kind, kindLabel(kind, strings), query.kind)).join("");
  const topics =
    option(ALL, strings.allTopics, query.topic) +
    options.topics
      .map((tag) => option(tag, topicLabel(tag, view.labels), query.topic))
      .join("");
  const langs =
    option(ALL, strings.allLanguages, query.lang) +
    options.langs.map((code) => option(code, languageLabel(code, view.language), query.lang)).join("") +
    (options.withoutLang ? option(NONE, strings.noLanguage, query.lang) : "");
  const sets =
    option(ALL, strings.allSets, query.set) +
    view.resolution.taskSets.map((set) => option(set.id, set.name, query.set)).join("") +
    option(NONE, strings.noSet, query.set);
  const children =
    option(ALL, strings.allChildren, query.child) +
    view.resolution.children.map((child) => option(child.id, child.name, query.child)).join("");
  const groupings: Array<[TaskGrouping, string]> = [
    ["subject", strings.subject],
    ["grade", strings.grade],
    ["kind", strings.kind],
    ["none", strings.groupNone],
  ];
  const group = groupings.map(([key, label]) => option(key, label, query.group)).join("");
  const sizes = PAGE_SIZES.map((size) =>
    option(String(size), `${size} ${strings.perPage}`, String(query.pageSize)),
  ).join("");
  // The three filters a parent uses first are in sight, the others in a fold
  // that is open as long as one of them is set.
  const extra =
    [query.kind, query.topic, query.lang, query.child].some((value) => value !== ALL) || isOpen(view, "filters");
  return `<div role="search">
      <div class="toolbar">
        <label>${escapeHtml(strings.search)}<input type="search" data-filter="search"
          value="${escapeHtml(query.search)}" placeholder="${escapeHtml(strings.searchPlaceholder)}"></label>
        ${select("subject", strings.subject, subjects)}
        ${select("grade", strings.grade, grades)}
        ${view.resolution.taskSets.length ? select("set", strings.setColumn, sets) : ""}
      </div>
      <details class="filters" data-fold="filters"${extra ? " open" : ""}>
        <summary>${escapeHtml(strings.moreFilters)}</summary>
        <div class="toolbar">
          ${select("kind", strings.kind, kinds)}
          ${options.topics.length ? select("topic", strings.topics, topics) : ""}
          ${options.langs.length ? select("lang", strings.language, langs) : ""}
          ${view.resolution.children.length ? select("child", strings.childFilter, children) : ""}
          ${select("group", strings.groupBy, group)}
          ${select("pageSize", strings.perPage, sizes)}
        </div>
      </details>
    </div>`;
}

/** Whether the parent opened a folded block. */
function isOpen(view: PanelViewState, fold: string): boolean {
  return view.open?.has(fold) === true;
}

/** The number of columns of the task table. */
const COLUMNS = 4;

/** The heading row of one group. */
function groupHeading(group: TaskGroup, grouping: TaskGrouping, view: PanelViewState): string {
  if (grouping === "none") return "";
  const { strings } = view;
  let label: string;
  if (grouping === "subject") {
    label = group.key === NONE ? strings.noSubject : subjectLabel(group.key, view.language, view.labels);
  } else if (grouping === "grade") {
    label = group.key === NONE ? strings.noGrade : fill(strings.gradeN, { grade: group.key });
  } else {
    label = kindLabel(group.key, strings);
  }
  return `<tr class="group"><td colspan="${COLUMNS}">${escapeHtml(label)}<span class="count">${group.total}</span></td></tr>`;
}

/** The grouped, paged table and the pager. */
export function renderTaskResults(view: PanelViewState): string {
  const { strings } = view;
  const tasks = view.resolution.tasks;
  if (!tasks.length) return `<div class="muted">${escapeHtml(strings.noTasks)}</div>`;
  const child = view.resolution.children.find((one) => one.id === view.taskQuery.child);
  const page = queryTasks(tasks, view.taskQuery, child ? new Set(child.taskIds) : undefined);
  const summary = page.filtered
    ? fill(strings.filtered, { count: page.matched, total: page.total })
    : `${page.total} ${strings.tasks}`;
  const reset = page.filtered
    ? `<button class="plain" data-action="reset-filters">${escapeHtml(strings.resetFilters)}</button>`
    : "";
  if (!page.matched) {
    return `<p class="muted">${escapeHtml(strings.noMatch)}</p>${reset}`;
  }
  const rows = page.groups
    .map(
      (group) =>
        groupHeading(group, view.taskQuery.group, view) +
        group.rows
          .map(
            (task) => taskRow(task, view),
          )
          .join(""),
    )
    .join("");
  return `<div class="pager"><span class="muted">${escapeHtml(summary)}</span>${reset}</div>
    ${renderSelectionBar(view, page)}
    <div class="scroll"><table class="tasks">
      <thead><tr>
        <th class="pick">${renderPageCheckbox(view, page)}</th>
        <th>${escapeHtml(strings.question)}</th>
        <th>${escapeHtml(strings.setColumn)}</th>
        <th></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="pager">
      <span class="muted">${escapeHtml(fill(strings.range, { from: page.from, to: page.to, count: page.matched }))}</span>
      <span class="buttons">
        <button class="plain" data-action="page" data-page="${page.page - 1}"${page.page <= 1 ? " disabled" : ""}>${escapeHtml(strings.previous)}</button>
        <span>${escapeHtml(fill(strings.pageOf, { page: page.page, pages: page.pages }))}</span>
        <button class="plain" data-action="page" data-page="${page.page + 1}"${page.page >= page.pages ? " disabled" : ""}>${escapeHtml(strings.next)}</button>
      </span>
    </div>`;
}

/** One task: what it is, its sets and its buttons -- and its preview below it, when it is open. */
function taskRow(task: PanelTaskRow, view: PanelViewState): string {
  const { strings } = view;
  const id = escapeHtml(task.id);
  const name = task.title || task.question || task.id;
  const open = view.preview === task.id;
  const image = taskImage(task.image);
  const facts = [
    task.subject ? subjectLabel(task.subject, view.language, view.labels) : strings.noSubject,
    task.grade === undefined ? "" : fill(strings.gradeN, { grade: task.grade }),
    kindLabel(task.kind, strings),
    task.lang ? languageLabel(task.lang, view.language) : "",
    task.schoolType ? schoolTypeLabel(task.schoolType, view.language) : "",
  ].filter((fact) => fact);
  const tags = task.tags.map((tag) => `<span class="chip">${escapeHtml(topicLabel(tag, view.labels))}</span>`).join("");
  const sets = renderSetChips(view, task) || `<span class="muted small">${escapeHtml(strings.noSet)}</span>`;
  const row = `<tr>
      <td class="pick">${renderRowCheckbox(view, task)}</td>
      <td><div class="task-line">${image ? `<img class="thumb" src="${escapeHtml(image)}" alt="" loading="lazy">` : ""}<div>
        <div class="task-title">${escapeHtml(name)}</div>
        ${task.title ? `<div class="small">${escapeHtml(task.question)}</div>` : ""}
        <div class="task-meta"><span>${escapeHtml(facts.join(" · "))}</span><span>${tags}</span></div>
      </div></div></td>
      <td>${sets}</td>
      <td class="actions"><button class="plain small" data-action="task-preview" data-task="${id}" aria-expanded="${open}"
          aria-label="${escapeHtml(`${strings.preview}: ${name}`)}">${escapeHtml(open ? strings.previewClose : strings.preview)}</button><button class="plain small" data-action="m-delete" data-task="${id}"
          aria-label="${escapeHtml(`${strings.delete}: ${name}`)}">${escapeHtml(strings.delete)}</button></td>
    </tr>`;
  if (!open) return row;
  return `${row}<tr class="preview-row"><td colspan="${COLUMNS}">${renderTaskPreview(
    task,
    strings,
    view.language,
    parentDetails(task, view),
  )}</td></tr>`;
}

/** What only the parent sees beside the preview: the id, the tip, where it is used, the picture. */
function parentDetails(task: PanelTaskRow, view: PanelViewState): string {
  const { strings } = view;
  const facts: Array<[string, string]> = [
    [strings.title, task.title],
    [strings.solutionHint, task.solutionHint],
    [strings.tip, task.tip],
    [strings.usedBy, task.privileges.join(", ")],
    [strings.taskId, task.id],
  ];
  const lines = facts
    .filter(([, value]) => value)
    .map(([label, value]) => `<dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd>`)
    .join("");
  const error = view.imageError ? `<pre class="error" role="alert">${escapeHtml(view.imageError)}</pre>` : "";
  return `<div class="preview-parent small"><strong>${escapeHtml(strings.taskDetails)}</strong>
      <dl>${lines}</dl>${imageControl(task, strings)}${error}</div>`;
}

/** The picture of one task: "remove", or the upload. */
function imageControl(task: PanelTaskRow, strings: PanelStrings): string {
  const id = escapeHtml(task.id);
  if (task.image) {
    return `<div><button class="plain small" data-action="image-remove" data-task="${id}">${escapeHtml(strings.imageRemove)}</button></div>`;
  }
  return `<label class="file small">${escapeHtml(strings.imageAdd)}
    <input type="file" accept="${IMAGE_ACCEPT}" data-image="${id}"></label>`;
}

/** A folded block of the task page; it stays open when the page renders again. */
function fold(view: PanelViewState, name: string, title: string, body: string): string {
  return `<details class="block" data-fold="${name}"${isOpen(view, name) ? " open" : ""}>
      <summary>${escapeHtml(title)}</summary>
      ${body}
    </details>`;
}

/** The tasks that reach nobody, with the way to them. */
function orphanNotice(view: PanelViewState): string {
  const { strings, resolution } = view;
  // With exercises a task needs no set to be practised.
  if (!setTicksMatter(resolution.exercisePage)) return "";
  const count = orphanIds(resolution.tasks.map((task) => task.id), resolution.taskSets).length;
  if (!count) return "";
  return `<div class="notice small"><span>${escapeHtml(fill(strings.orphanHint, { count }))}</span>
      <button class="plain small" data-action="filter-orphans">${escapeHtml(strings.showTasks)}</button></div>`;
}

/** The whole task page: the tasks first, then the sets and the tools, each folded. */
export function renderTaskPage(view: PanelViewState): string {
  const { strings } = view;
  const toolbar = view.resolution.tasks.length ? renderTaskToolbar(view, taskOptions(view.resolution.tasks)) : "";
  const sets = view.resolution.taskSets.length;
  return `<section class="block">
      <h2>${escapeHtml(strings.tasks)}</h2>
      ${toolbar}
      ${orphanNotice(view)}
      <div class="task-results">${renderTaskResults(view)}</div>
    </section>
    ${fold(view, "sets", `${strings.taskSets} (${sets})`, `<div class="task-sets">${renderSetsBlock(view)}</div>`)}
    ${fold(view, "generate", strings.generate, `<div class="task-generate">${renderGenerate(
      view.generate ?? emptyGenerate(), strings, view.aiEntities ?? [], view.language, view.labels,
    )}</div>`)}
    ${fold(view, "tags", strings.tagsManage, `<div class="task-tags">${renderTags(
      view.tags ?? emptyTags(), view.resolution.tasks, strings,
    )}</div>`)}
    ${fold(view, "exchange", strings.exchange, `<div class="task-exchange">${renderExchange(
      view.exchange ?? emptyExchange(), strings,
    )}</div>`)}`;
}

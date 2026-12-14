/**
 * Markup of the task page of the config panel (December 2026).
 *
 * The page has two parts, rendered separately: the **toolbar** (search and
 * filters) and the **results** (the grouped, paged table). Typing in the search
 * field re-renders only the results, so the field keeps its focus and caret.
 */

import { escapeHtml } from "./card-model";
import { emptyExchange, renderExchange } from "./panel-exchange";
import { fill, kindLabel, subjectLabel, topicLabel } from "./panel-labels";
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
import type { PanelViewState } from "./panel-view";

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
  return `<div class="toolbar" role="search">
      <label>${escapeHtml(strings.search)}<input type="search" data-filter="search"
        value="${escapeHtml(query.search)}" placeholder="${escapeHtml(strings.searchPlaceholder)}"></label>
      ${select("subject", strings.subject, subjects)}
      ${select("grade", strings.grade, grades)}
      ${select("kind", strings.kind, kinds)}
      ${options.topics.length ? select("topic", strings.topics, topics) : ""}
      ${select("group", strings.groupBy, group)}
      ${select("pageSize", strings.perPage, sizes)}
    </div>`;
}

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
  return `<tr class="group"><td colspan="5">${escapeHtml(label)}<span class="count">${group.total}</span></td></tr>`;
}

/** The grouped, paged table and the pager. */
export function renderTaskResults(view: PanelViewState): string {
  const { strings } = view;
  const tasks = view.resolution.tasks;
  if (!tasks.length) return `<div class="muted">${escapeHtml(strings.noTasks)}</div>`;
  const page = queryTasks(tasks, view.taskQuery);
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
            (task) => `<tr>
        <td>${escapeHtml(task.question || task.id)}<div class="muted small">${escapeHtml(task.id)}</div></td>
        <td>${task.grade === undefined ? "" : escapeHtml(String(task.grade))}</td>
        <td>${escapeHtml(task.subject ? subjectLabel(task.subject, view.language, view.labels) : strings.none)}
          ${task.tags.map((tag) => `<span class="chip">${escapeHtml(topicLabel(tag, view.labels))}</span>`).join("")}</td>
        <td>${escapeHtml(kindLabel(task.kind, strings))}</td>
        <td>${
          task.privileges.length
            ? task.privileges.map((name) => `<span class="chip">${escapeHtml(name)}</span>`).join("")
            : `<span class="muted">${escapeHtml(strings.notUsed)}</span>`
        }</td>
      </tr>`,
          )
          .join(""),
    )
    .join("");
  return `<div class="pager"><span class="muted">${escapeHtml(summary)}</span>${reset}</div>
    <div class="scroll"><table>
      <thead><tr>
        <th>${escapeHtml(strings.question)}</th>
        <th>${escapeHtml(strings.grade)}</th>
        <th>${escapeHtml(strings.subject)} / ${escapeHtml(strings.topics)}</th>
        <th>${escapeHtml(strings.kind)}</th>
        <th>${escapeHtml(strings.usedBy)}</th>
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

/** The whole task page: the toolbar and, in its own container, the results. */
export function renderTaskPage(view: PanelViewState): string {
  const { strings } = view;
  const toolbar = view.resolution.tasks.length
    ? renderTaskToolbar(view, taskOptions(view.resolution.tasks))
    : "";
  return `<section class="block">
      <h2>${escapeHtml(strings.tasks)}</h2>
      ${toolbar}
      <div class="task-results">${renderTaskResults(view)}</div>
    </section>
    <section class="block task-exchange">${renderExchange(view.exchange ?? emptyExchange(), strings)}</section>`;
}

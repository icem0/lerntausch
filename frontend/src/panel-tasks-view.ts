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
  return `<div class="toolbar" role="search">
      <label>${escapeHtml(strings.search)}<input type="search" data-filter="search"
        value="${escapeHtml(query.search)}" placeholder="${escapeHtml(strings.searchPlaceholder)}"></label>
      ${select("subject", strings.subject, subjects)}
      ${select("grade", strings.grade, grades)}
      ${select("kind", strings.kind, kinds)}
      ${options.topics.length ? select("topic", strings.topics, topics) : ""}
      ${options.langs.length ? select("lang", strings.language, langs) : ""}
      ${view.resolution.taskSets.length ? select("set", strings.setColumn, sets) : ""}
      ${view.resolution.children.length ? select("child", strings.childFilter, children) : ""}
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
  return `<tr class="group"><td colspan="9">${escapeHtml(label)}<span class="count">${group.total}</span></td></tr>`;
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
            (task) => `<tr>
        <td class="pick">${renderRowCheckbox(view, task)}</td>
        <td>${escapeHtml(task.title || task.question || task.id)}${
          task.title ? `<div class="muted small">${escapeHtml(task.question)}</div>` : ""
        }<div class="muted small">${escapeHtml(task.id)}${
          task.lang ? ` · ${escapeHtml(languageLabel(task.lang, view.language))}` : ""
        }${
          task.schoolType ? ` · ${escapeHtml(schoolTypeLabel(task.schoolType, view.language))}` : ""
        }</div>${
          task.solutionHint
            ? `<div class="muted small">${escapeHtml(strings.solutionHint)}: ${escapeHtml(task.solutionHint)}</div>`
            : ""
        }${
          task.tip
            ? `<div class="muted small">${escapeHtml(strings.tip)}: ${escapeHtml(task.tip)}</div>`
            : ""
        }</td>
        <td class="number">${task.grade === undefined ? "" : escapeHtml(String(task.grade))}</td>
        <td>${escapeHtml(task.subject ? subjectLabel(task.subject, view.language, view.labels) : strings.none)}
          ${task.tags.map((tag) => `<span class="chip">${escapeHtml(topicLabel(tag, view.labels))}</span>`).join("")}</td>
        <td>${escapeHtml(kindLabel(task.kind, strings))}</td>
        <td>${
          task.privileges.length
            ? task.privileges.map((name) => `<span class="chip">${escapeHtml(name)}</span>`).join("")
            : `<span class="muted">${escapeHtml(strings.notUsed)}</span>`
        }</td>
        <td>${renderSetChips(view, task)}</td>
        <td>${imageCell(task.id, task.image, strings)}</td>
        <td><button class="plain small" data-action="task-preview" data-task="${escapeHtml(task.id)}">${escapeHtml(strings.preview)}</button>
          <button class="plain small" data-action="m-delete" data-task="${escapeHtml(task.id)}"
          aria-label="${escapeHtml(`${strings.delete}: ${task.question || task.id}`)}">${escapeHtml(strings.delete)}</button></td>
      </tr>`,
          )
          .join(""),
    )
    .join("");
  const imageError = view.imageError
    ? `<pre class="error" role="alert">${escapeHtml(view.imageError)}</pre>`
    : "";
  const previewed = view.preview ? tasks.find((task) => task.id === view.preview) : undefined;
  const preview = previewed ? renderTaskPreview(previewed, strings) : "";
  return `${imageError}${preview}<div class="pager"><span class="muted">${escapeHtml(summary)}</span>${reset}</div>
    ${renderSelectionBar(view, page)}
    <div class="scroll"><table>
      <thead><tr>
        <th class="pick">${renderPageCheckbox(view, page)}</th>
        <th>${escapeHtml(strings.question)}</th>
        <th class="number">${escapeHtml(strings.grade)}</th>
        <th>${escapeHtml(strings.subject)} / ${escapeHtml(strings.topics)}</th>
        <th>${escapeHtml(strings.kind)}</th>
        <th>${escapeHtml(strings.usedBy)}</th>
        <th>${escapeHtml(strings.setColumn)}</th>
        <th>${escapeHtml(strings.image)}</th>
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

/** The picture of one task: a thumbnail with "remove", or the upload. */
function imageCell(taskId: string, image: string, strings: PanelStrings): string {
  const id = escapeHtml(taskId);
  const upload = `<label class="file small">${escapeHtml(strings.imageAdd)}
    <input type="file" accept="${IMAGE_ACCEPT}" data-image="${id}"></label>`;
  if (!image) return upload;
  return `<img class="thumb" src="${escapeHtml(image)}" alt="" loading="lazy"
      style="max-width:64px;max-height:48px;border-radius:4px;display:block">
    <button class="plain small" data-action="image-remove" data-task="${id}">${escapeHtml(strings.imageRemove)}</button>`;
}

/** The whole task page: the toolbar and, in its own container, the results. */
export function renderTaskPage(view: PanelViewState): string {
  const { strings } = view;
  const toolbar = view.resolution.tasks.length
    ? renderTaskToolbar(view, taskOptions(view.resolution.tasks))
    : "";
  return `<section class="block task-sets">${renderSetsBlock(view)}</section>
    <section class="block">
      <h2>${escapeHtml(strings.tasks)}</h2>
      ${toolbar}
      <div class="task-results">${renderTaskResults(view)}</div>
    </section>
    <details class="block">
      <summary>${escapeHtml(strings.generate)}</summary>
      <div class="task-generate">${renderGenerate(
        view.generate ?? emptyGenerate(), strings, view.aiEntities ?? [], view.language, view.labels,
      )}</div>
    </details>
    <details class="block">
      <summary>${escapeHtml(strings.tagsManage)}</summary>
      <div class="task-tags">${renderTags(
        view.tags ?? emptyTags(), view.resolution.tasks, strings,
      )}</div>
    </details>
    <details class="block">
      <summary>${escapeHtml(strings.exchange)}</summary>
      <div class="task-exchange">${renderExchange(view.exchange ?? emptyExchange(), strings)}</div>
    </details>`;
}

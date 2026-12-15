/**
 * Markup of the exercises page (v0.17.0).
 *
 * Pure functions of the view state (``panel-exercises.ts`` keeps the state):
 * the short explanation, the list of exercises with where every child stands,
 * and the form of a new or a changed exercise.
 */

import { escapeHtml } from "./card-model";
import { type ExerciseForm, type ExerciseState, emptyExercises } from "./panel-exercises";
import {
  type ExerciseChild,
  type ExerciseItem,
  type ExercisePage,
  type RunRow,
  history,
  latestRun,
  percent,
  periodic,
  reaches,
  stillNeeded,
} from "./panel-exercises-model";
import { fill, languageLabel, subjectLabel } from "./panel-labels";
import type { PanelStrings } from "./panel-strings";
import type { PanelViewState } from "./panel-view";

function esc(value: string): string {
  return escapeHtml(value);
}

function status(state: ExerciseState): string {
  const message = state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : "";
  return message + error;
}

function how(strings: PanelStrings): string {
  return `<section class="block">
      <h2>${esc(strings.exHowTitle)}</h2>
      <ol class="list"><li>${esc(strings.exHowTasks)}</li><li>${esc(strings.exHowQuota)}</li><li>${esc(strings.exHowOnly)}</li></ol>
    </section>`;
}

/** Which tasks an exercise draws from, in words. */
function source(item: ExerciseItem, view: PanelViewState): string {
  const { strings, resolution } = view;
  if (item.source === "tasks") return fill(strings.exFixedTasks, { count: item.taskIds.length });
  const sets = resolution.taskSets.filter((one) => item.filterSetIds.includes(one.id)).map((one) => one.name);
  const parts = [
    item.filterSubject ? subjectLabel(item.filterSubject, view.language, view.labels) : "",
    item.filterGrade ? `${strings.exGrade} ${item.filterGrade}` : "",
    item.filterTags.join(", "),
    sets.join(", "),
    item.filterLang ? languageLabel(item.filterLang, view.language) : "",
  ].filter((one) => one !== "");
  return parts.length ? parts.join(" · ") : strings.exFilterAll;
}

/** Where one child stands in one exercise, with its restart button. */
function standing(item: ExerciseItem, child: ExerciseChild, strings: PanelStrings, busy: boolean): string {
  const run = latestRun(child, item.id);
  const values = run && {
    name: child.name,
    count: run.count,
    right: run.right,
    done: run.right + run.wrong,
    needed: stillNeeded(run),
  };
  let line = fill(strings.exNotStarted, { name: child.name });
  if (run && values) {
    const templates: Record<string, string> = { passed: strings.exPassed, failed: strings.exFailed, expired: strings.exExpired };
    const template = templates[run.status] ?? strings.exProgress;
    line = fill(template, values);
  }
  const reset =
    run && run.status !== "passed"
      ? ` <button class="plain small" data-action="x-reset" data-exercise-id="${esc(item.id)}" data-child="${esc(child.id)}"${
          busy ? " disabled" : ""
        }>${esc(strings.exReset)}</button>`
      : "";
  const short = item.enabled && (item.available[child.id] ?? item.count) < item.count
    ? `<div class="error small">${esc(
        fill(strings.exShort, { name: child.name, available: item.available[child.id] ?? 0, count: item.count }),
      )}</div>`
    : "";
  return `<div>${esc(line)}${reset}${short}</div>`;
}

/** A day or a moment in the viewer's language; the text itself when it is not one. */
function when(value: string, language?: string, time = true): string {
  const moment = new Date(time ? value : `${value}T12:00:00`);
  if (!value || Number.isNaN(moment.getTime())) return value;
  const options: Intl.DateTimeFormatOptions = { day: "2-digit", month: "2-digit", year: "numeric" };
  if (time) Object.assign(options, { hour: "2-digit", minute: "2-digit" });
  return moment.toLocaleString(language || "de", options);
}

/** How an exercise repeats and when it is offered, in words. */
function schedule(item: ExerciseItem, view: PanelViewState): string {
  const { strings } = view;
  const day = strings.exWeekdays.split(",")[item.periodWeekday] ?? "";
  const modes: Record<string, string> = {
    once: strings.exRepeatOnce,
    again: strings.exRepeatAgain,
    daily: fill(strings.exPeriodDaily, { time: item.periodTime }),
    weekly: fill(strings.exPeriodWeekly, { day, time: item.periodTime }),
    monthly: fill(strings.exPeriodMonthly, { day: item.periodDay, time: item.periodTime }),
  };
  const dates = [
    item.startDate ? fill(strings.exFrom, { date: when(item.startDate, view.language, false) }) : "",
    item.endDate ? fill(strings.exUntil, { date: when(item.endDate, view.language, false) }) : "",
  ].filter((one) => one !== "");
  return [modes[item.repeat], ...dates].join(", ");
}

/** The finished rounds of every child, newest first. */
function historyBlock(item: ExerciseItem, children: ExerciseChild[], view: PanelViewState): string {
  const { strings } = view;
  const statuses: Record<string, string> = {
    passed: strings.exRunPassed,
    failed: strings.exRunFailed,
    expired: strings.exRunExpired,
  };
  const rows: Array<{ child: ExerciseChild; run: RunRow }> = [];
  for (const child of children) for (const run of history(child, item.id)) rows.push({ child, run });
  rows.sort((a, b) => (b.run.finishedAt || b.run.startedAt).localeCompare(a.run.finishedAt || a.run.startedAt));
  const lines = rows
    .map(({ child, run }) =>
      `<li>${esc(
        fill(strings.exHistoryLine, {
          date: when(run.finishedAt || run.startedAt, view.language),
          name: child.name,
          status: statuses[run.status] ?? run.status,
          right: run.right,
          count: run.count,
        }),
      )}</li>`,
    )
    .join("");
  return `<details class="small"><summary>${esc(strings.exHistory)}</summary>${
    lines ? `<ul class="list">${lines}</ul>` : `<p class="muted">${esc(strings.exHistoryNone)}</p>`
  }</details>`;
}

function itemRow(item: ExerciseItem, page: ExercisePage, view: PanelViewState, state: ExerciseState): string {
  const { strings } = view;
  const id = ` data-exercise-id="${esc(item.id)}"`;
  const children = page.children.filter((child) => reaches(item, child.id));
  const confirm =
    state.confirmDelete === item.id
      ? `<tr><td colspan="5"><div class="confirm" role="alertdialog">${esc(
          fill(strings.exDeleteConfirm, { name: item.name }),
        )} <button class="danger" data-action="x-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc(
          strings.exDelete,
        )}</button> <button class="plain small" data-action="x-cancel">${esc(strings.exCancel)}</button></div></td></tr>`
      : "";
  const quota = fill(strings.exQuota, {
    required: item.required,
    count: item.count,
    percent: percent(item.required, item.count),
  });
  const reward = item.reward ? `<div class="muted small">${esc(strings.exReward)}: ${esc(item.reward)}</div>` : "";
  return `<tr>
      <td><strong>${esc(item.name)}</strong>${item.enabled ? "" : ` <span class="chip">${esc(strings.exPaused)}</span>`}${reward}</td>
      <td>${esc(source(item, view))}</td>
      <td>${esc(quota)}<div class="muted small">${esc(schedule(item, view))}</div></td>
      <td>${children.map((child) => standing(item, child, strings, state.busy)).join("")}${historyBlock(item, children, view)}</td>
      <td class="actions"><button class="plain small" data-action="x-edit"${id}>${esc(strings.exEdit)}</button><button class="plain small" data-action="x-delete"${id}>${esc(
        strings.exDelete,
      )}</button></td>
    </tr>${confirm}`;
}

function choices(values: string[], selected: string, label: (value: string) => string, first: string): string {
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return (
    `<option value="">${esc(first)}</option>` +
    all.map((value) => `<option value="${esc(value)}"${value === selected ? " selected" : ""}>${esc(label(value))}</option>`).join("")
  );
}

function unique(values: string[]): string[] {
  return [...new Set(values.filter((one) => one !== ""))].sort();
}

function filterFields(form: ExerciseForm, view: PanelViewState): string {
  const { strings, resolution } = view;
  const subjects = unique(resolution.tasks.map((task) => task.subject));
  const langs = unique(resolution.tasks.map((task) => task.lang));
  const sets = resolution.taskSets
    .map(
      (set) => `<label class="check"><input type="checkbox" data-exercise="filterSet" data-set="${esc(set.id)}"${
        form.filterSetIds.includes(set.id) ? " checked" : ""
      }> ${esc(set.name)}</label>`,
    )
    .join(" ");
  return `<div class="toolbar">
      <label>${esc(strings.subject)}<select data-exercise="filterSubject">${choices(
        subjects,
        form.filterSubject,
        (key) => subjectLabel(key, view.language, view.labels),
        strings.exAny,
      )}</select></label>
      <label>${esc(strings.exGrade)}<input type="text" inputmode="numeric" data-exercise="filterGrade" value="${esc(form.filterGrade)}" placeholder="${esc(strings.exAny)}" style="min-width:60px"></label>
      <label>${esc(strings.exTags)}<input type="text" data-exercise="filterTags" value="${esc(form.filterTags)}"></label>
      <label>${esc(strings.language)}<select data-exercise="filterLang">${choices(
        langs,
        form.filterLang,
        (code) => languageLabel(code, view.language),
        strings.exAny,
      )}</select></label>
    </div>
    ${sets ? `<div class="toolbar"><strong>${esc(strings.exSets)}</strong> ${sets}</div>` : ""}
    <p class="hint small">${esc(strings.exFilterHint)}</p>`;
}

function taskFields(form: ExerciseForm, view: PanelViewState): string {
  const { strings, resolution } = view;
  const chosen = new Set(form.taskIds);
  const tasks = [...resolution.tasks].sort((a, b) => Number(chosen.has(b.id)) - Number(chosen.has(a.id)));
  const boxes = tasks
    .map(
      (task) => `<label class="check"><input type="checkbox" data-exercise="task" data-task="${esc(task.id)}"${
        chosen.has(task.id) ? " checked" : ""
      }> ${esc(task.question || task.id)}</label>`,
    )
    .join("<br>");
  const sets = resolution.taskSets.length
    ? `<label>${esc(strings.exFromSet)}<select data-exercise="set"><option value="">—</option>${resolution.taskSets
        .map((set) => `<option value="${esc(set.id)}"${set.id === form.set ? " selected" : ""}>${esc(set.name)}</option>`)
        .join("")}</select></label>
      <button class="plain small" data-action="x-take-set">${esc(strings.exTakeSet)}</button>`
    : "";
  return `<div class="exchange-row"><span class="muted">${esc(fill(strings.exTasksCount, { count: form.taskIds.length }))}</span></div>
    <div class="toolbar">${sets}<button class="plain small" data-action="x-clear">${esc(strings.exClearTasks)}</button></div>
    <div class="task-pick">${boxes || `<span class="muted">${esc(strings.noTasks)}</span>`}</div>`;
}

function childFields(form: ExerciseForm, page: ExercisePage, strings: PanelStrings): string {
  const each = form.allChildren
    ? ""
    : page.children
        .map(
          (child) => `<label class="check"><input type="checkbox" data-exercise="child" data-child="${esc(child.id)}"${
            form.childIds.includes(child.id) ? " checked" : ""
          }> ${esc(child.name)}</label>`,
        )
        .join(" ");
  return `<div class="toolbar"><strong>${esc(strings.exFor)}</strong>
      <label class="check"><input type="checkbox" data-exercise="allChildren"${form.allChildren ? " checked" : ""}> ${esc(
        strings.exAllChildren,
      )}</label> ${each}</div>`;
}

function previewLine(state: ExerciseState, page: ExercisePage, strings: PanelStrings): string {
  if (!state.preview) return "";
  const lines = page.children
    .filter((child) => child.id in (state.preview ?? {}))
    .map((child) => fill(strings.exPreviewResult, { name: child.name, count: state.preview?.[child.id] ?? 0 }));
  return lines.length ? `<p class="hint small" role="status">${esc(lines.join(" · "))}</p>` : "";
}

/** When a period of a recurring exercise begins (v0.17.1). */
function periodFields(form: ExerciseForm, strings: PanelStrings): string {
  if (!periodic(form.repeat)) return "";
  const days = strings.exWeekdays.split(",");
  const weekday =
    form.repeat === "weekly"
      ? `<label>${esc(strings.exPeriodWeekday)}<select data-exercise="periodWeekday">${days
          .map((day, index) => `<option value="${index}"${String(index) === form.periodWeekday ? " selected" : ""}>${esc(day)}</option>`)
          .join("")}</select></label>`
      : "";
  const day =
    form.repeat === "monthly"
      ? `<label>${esc(strings.exPeriodDay)}<input type="text" inputmode="numeric" data-exercise="periodDay" value="${esc(form.periodDay)}" style="min-width:50px"></label>`
      : "";
  return `<div class="toolbar">${weekday}${day}
      <label>${esc(strings.exPeriodTime)}<input type="text" data-exercise="periodTime" value="${esc(form.periodTime)}" placeholder="00:00" style="min-width:70px"></label>
    </div>
    <p class="hint small">${esc(strings.exPeriodHint)}</p>`;
}

function editor(view: PanelViewState, state: ExerciseState): string {
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const page = view.resolution.exercisePage;
  const count = Number.parseInt(form.count, 10) || 0;
  const required = Number.parseInt(form.required, 10) || 0;
  const option = (value: string, label: string, on: boolean): string =>
    `<option value="${value}"${on ? " selected" : ""}>${esc(label)}</option>`;
  return `<div class="set-editor">
      <h3>${esc(form.id ? strings.exEdit : strings.exNew)}</h3>
      <div class="toolbar">
        <label>${esc(strings.exName)}<input type="text" maxlength="80" data-exercise="name" value="${esc(form.name)}"></label>
        <label class="check"><input type="checkbox" data-exercise="enabled"${form.enabled ? " checked" : ""}> ${esc(strings.exEnabled)}</label>
      </div>
      <div class="toolbar"><label>${esc(strings.exSource)}<select data-exercise="source">
        ${option("filter", strings.exSourceFilter, form.source === "filter")}${option("tasks", strings.exSourceTasks, form.source === "tasks")}
      </select></label></div>
      ${form.source === "tasks" ? taskFields(form, view) : filterFields(form, view)}
      <div class="toolbar">
        <label>${esc(strings.exCount)}<input type="text" inputmode="numeric" data-exercise="count" value="${esc(form.count)}" style="min-width:60px"></label>
        <label>${esc(strings.exRequired)}<input type="text" inputmode="numeric" data-exercise="required" value="${esc(form.required)}" style="min-width:60px"></label>
        <span class="muted small">${esc(fill(strings.exQuota, { required, count, percent: percent(required, count) }))}</span>
      </div>
      ${childFields(form, page, strings)}
      <div class="toolbar">
        <label>${esc(strings.exReward)}<select data-exercise="reward">${choices(page.rewards, form.reward, (name) => name, strings.exRewardNone)}</select></label>
        <label>${esc(strings.exRewardNew)}<input type="text" maxlength="80" data-exercise="newReward" value="${esc(form.newReward)}"></label>
      </div>
      <p class="hint small">${esc(strings.exRewardHint)}</p>
      <div class="toolbar">
        <label>${esc(strings.exRepeat)}<select data-exercise="repeat">
          ${option("once", strings.exRepeatOnce, form.repeat === "once")}${option("again", strings.exRepeatAgain, form.repeat === "again")}
          ${option("daily", strings.exRepeatDaily, form.repeat === "daily")}${option("weekly", strings.exRepeatWeekly, form.repeat === "weekly")}
          ${option("monthly", strings.exRepeatMonthly, form.repeat === "monthly")}
        </select></label>
        <label>${esc(strings.exRetry)}<input type="text" inputmode="numeric" data-exercise="retryMinutes" value="${esc(form.retryMinutes)}" style="min-width:60px"></label>
      </div>
      <p class="hint small">${esc(strings.exRetryHint)} ${esc(form.repeat === "once" ? strings.exRetryNever : "")}</p>
      ${periodFields(form, strings)}
      <div class="toolbar">
        <label>${esc(strings.exStartDate)}<input type="date" data-exercise="startDate" value="${esc(form.startDate)}"></label>
        <label>${esc(strings.exEndDate)}<input type="date" data-exercise="endDate" value="${esc(form.endDate)}"></label>
      </div>
      <p class="hint small">${esc(strings.exDatesHint)}</p>
      <div class="toolbar"><label>${esc(strings.exApproval)}<select data-exercise="approval">
        ${option("no", strings.exApprovalNo, !form.requireApproval)}${option("yes", strings.exApprovalYes, form.requireApproval)}
      </select></label></div>
      ${previewLine(state, page, strings)}
      <div class="exchange-row">
        <button data-action="x-save"${state.busy ? " disabled" : ""}>${esc(strings.exSave)}</button>
        <button class="plain small" data-action="x-preview"${state.busy ? " disabled" : ""}>${esc(strings.exPreview)}</button>
        <button class="plain small" data-action="x-cancel">${esc(strings.exCancel)}</button>
      </div>
    </div>`;
}

/** The whole exercises page. */
export function renderExercisePage(view: PanelViewState): string {
  const { strings } = view;
  const state = view.exercises ?? emptyExercises();
  const page = view.resolution.exercisePage;
  const table = page.items.length
    ? `<div class="scroll"><table>
        <thead><tr><th>${esc(strings.exName)}</th><th>${esc(strings.exSource)}</th><th>${esc(strings.exGoal)}</th>
          <th>${esc(strings.exProgressTitle)}</th><th></th></tr></thead>
        <tbody>${page.items.map((item) => itemRow(item, page, view, state)).join("")}</tbody>
      </table></div>`
    : `<p class="muted">${esc(strings.exNone)}</p>`;
  const create = state.form
    ? ""
    : `<div class="exchange-row"><button data-action="x-new">${esc(strings.exNew)}</button></div>`;
  return `${how(strings)}
    <section class="block exercises">
      <h2>${esc(strings.exListTitle)}</h2>
      ${status(state)}${table}${create}${editor(view, state)}
    </section>`;
}

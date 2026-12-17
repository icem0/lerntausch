/**
 * Markup of the assignments page (v0.20.0).
 *
 * Pure functions of the view state (``panel-assignments.ts`` keeps the
 * state): the short explanation, the list of assignments with their child,
 * their exercise, their reward and their pass grade, the grades of every
 * child, and the form of a new or a changed assignment.
 */

import { escapeHtml } from "./card-model";
import {
  type AssignmentForm,
  type AssignmentState,
  emptyAssignments,
} from "./panel-assignments";
import {
  type AssignmentPage,
  childName,
  exerciseName,
} from "./panel-assignments-model";
import { fill, subjectLabel } from "./panel-labels";
import type { PanelStrings } from "./panel-strings";
import type { PanelViewState } from "./panel-view";

function esc(value: string): string {
  return escapeHtml(value);
}

function status(state: AssignmentState): string {
  const message = state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : "";
  return message + error;
}

function how(strings: PanelStrings): string {
  return `<section class="block">
      <h2>${esc(strings.asHowTitle)}</h2>
      <p class="hint">${esc(strings.asHowText)}</p>
    </section>`;
}

/** The names of the grades 1 to 6, best first. */
const GRADES = ["1", "2", "3", "4", "5", "6"];

/** The date window of an assignment, in words. */
function windowText(item: { startDate: string; endDate: string }, strings: PanelStrings): string {
  const parts = [
    item.startDate ? fill(strings.asFrom, { date: item.startDate }) : "",
    item.endDate ? fill(strings.asUntil, { date: item.endDate }) : "",
  ].filter((one) => one !== "");
  return parts.length ? parts.join(", ") : strings.asNoWindow;
}

/** One assignment as a row of the table. */
function itemRow(
  item: AssignmentPage["items"][number],
  page: AssignmentPage,
  view: PanelViewState,
  state: AssignmentState,
): string {
  const { strings } = view;
  const id = ` data-assignment-id="${esc(item.id)}"`;
  const name = exerciseName(page, item.exerciseId);
  const confirm =
    state.confirmDelete === item.id
      ? `<tr><td colspan="5"><div class="confirm" role="alertdialog">${esc(
          fill(strings.asDeleteConfirm, { name }),
        )} <button class="danger" data-action="z-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc(
          strings.asDelete,
        )}</button> <button class="plain small" data-action="z-cancel">${esc(strings.asCancel)}</button></div></td></tr>`
      : "";
  const reward = item.reward
    ? `<div class="muted small">${esc(strings.asReward)}: ${esc(item.reward)}</div>`
    : `<div class="muted small">${esc(strings.asReward)}: ${esc(strings.asRewardNone)}</div>`;
  return `<tr>
      <td><strong>${esc(name)}</strong>${item.enabled ? "" : ` <span class="chip">${esc(strings.asPaused)}</span>`}${reward}</td>
      <td>${esc(childName(page, item.childId))}</td>
      <td>${esc(String(item.passGrade))}</td>
      <td>${esc(windowText(item, strings))}</td>
      <td class="actions"><button class="plain small" data-action="z-edit"${id}>${esc(strings.asEdit)}</button><button class="plain small" data-action="z-delete"${id}>${esc(
        strings.asDelete,
      )}</button></td>
    </tr>${confirm}`;
}

/** The subject grades of every child: the average of its finished runs. */
function gradesBlock(page: AssignmentPage, view: PanelViewState): string {
  const { strings } = view;
  const rows = page.children
    .map((child) => {
      const grades = page.grades[child.id] ?? [];
      const text = grades.length
        ? grades
            .map((one) =>
              `${subjectLabel(one.subject, view.language, view.labels)}: ${one.grade.toFixed(2)}`,
            )
            .join(" · ")
        : strings.asNoGrades;
      return `<tr><td>${esc(child.name)}</td><td>${esc(text)}</td></tr>`;
    })
    .join("");
  if (!rows) return "";
  return `<section class="block">
      <h2>${esc(strings.asGrades)}</h2>
      <p class="hint">${esc(strings.asGradeHint)}</p>
      <div class="scroll"><table>
        <thead><tr><th>${esc(strings.asChild)}</th><th>${esc(strings.asGrades)}</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>`;
}

/** The form of a new or a changed assignment. */
function editor(view: PanelViewState, state: AssignmentState): string {
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const page = view.resolution.assignmentPage;
  const option = (value: string, label: string, on: boolean): string =>
    `<option value="${esc(value)}"${on ? " selected" : ""}>${esc(label)}</option>`;
  const exercises = page.exercises
    .map((one) => option(one.id, one.name, one.id === form.exerciseId))
    .join("");
  const children = page.children
    .map((one) => option(one.id, one.name, one.id === form.childId))
    .join("");
  const rewards = page.rewards
    .map((name) => option(name, name, name === form.reward))
    .join("");
  return `<div class="set-editor">
      <h3>${esc(form.id ? strings.asEdit : strings.asNew)}</h3>
      <div class="toolbar">
        <label>${esc(strings.asExercise)}<select data-assignment="exerciseId">
          ${option("", strings.asExercise, form.exerciseId === "")}${exercises}
        </select></label>
        <label>${esc(strings.asChild)}<select data-assignment="childId">
          ${option("", strings.asChild, form.childId === "")}${children}
        </select></label>
      </div>
      <div class="toolbar">
        <label>${esc(strings.asReward)}<select data-assignment="reward">${option("", strings.asRewardNone, form.reward === "")}${rewards}</select></label>
        <label>${esc(strings.asRewardNew)}<input type="text" maxlength="80" data-assignment="newReward" value="${esc(form.newReward)}"></label>
      </div>
      <p class="hint small">${esc(strings.asRewardHint)}</p>
      <div class="toolbar">
        <label>${esc(strings.asPassGrade)}<select data-assignment="passGrade">
          ${GRADES.map((grade) => option(grade, grade, grade === form.passGrade)).join("")}
        </select></label>
        <label class="check"><input type="checkbox" data-assignment="enabled"${form.enabled ? " checked" : ""}> ${esc(strings.asEnabled)}</label>
      </div>
      <p class="hint small">${esc(strings.asPassGradeHint)}</p>
      <div class="toolbar">
        <label>${esc(strings.asStartDate)}<input type="date" data-assignment="startDate" value="${esc(form.startDate)}"></label>
        <label>${esc(strings.asEndDate)}<input type="date" data-assignment="endDate" value="${esc(form.endDate)}"></label>
      </div>
      <p class="hint small">${esc(strings.asDatesHint)}</p>
      <div class="exchange-row">
        <button data-action="z-save"${state.busy ? " disabled" : ""}>${esc(strings.asSave)}</button>
        <button class="plain small" data-action="z-cancel">${esc(strings.asCancel)}</button>
      </div>
    </div>`;
}

/** The whole assignments page. */
export function renderAssignmentPage(view: PanelViewState): string {
  const { strings } = view;
  const state = view.assignments ?? emptyAssignments();
  const page = view.resolution.assignmentPage;
  const table = page.items.length
    ? `<div class="scroll"><table>
        <thead><tr><th>${esc(strings.asExercise)}</th><th>${esc(strings.asChild)}</th>
          <th>${esc(strings.asPassGrade)}</th><th>${esc(strings.asWindow)}</th><th></th></tr></thead>
        <tbody>${page.items.map((item) => itemRow(item, page, view, state)).join("")}</tbody>
      </table></div>`
    : `<p class="muted">${esc(strings.asNone)}</p>`;
  const create = state.form
    ? ""
    : `<div class="exchange-row"><button data-action="z-new">${esc(strings.asNew)}</button></div>`;
  return `${how(strings)}
    <section class="block assignments">
      <h2>${esc(strings.asListTitle)}</h2>
      ${status(state)}${table}${create}${editor(view, state)}
    </section>
    ${gradesBlock(page, view)}`;
}

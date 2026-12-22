/**
 * Markup of the task management: the task-set block, the selection bar, the
 * question before deleting and the cells of the task table.
 *
 * Pure functions of the view state (``panel-manage.ts`` keeps the state), so
 * they are tested without a browser (``panel-sets.test.ts``).
 */

import { escapeHtml } from "./card-model";
import { fill } from "./panel-labels";
import type { ManageState } from "./panel-manage";
import { emptyManage } from "./panel-manage";
import type { PanelResolution, PanelTaskRow } from "./panel-model";
import type { PanelChildRow } from "./panel-model";
import { type PanelTaskSetRow, orphanIds, setReaches } from "./panel-sets-model";
import { setTicksMatter } from "./panel-exercises-model";
import type { PanelStrings } from "./panel-strings";
import type { TaskPage } from "./panel-tasks";

/** What the markup of the task management reads. */
export interface ManageView {
  strings: PanelStrings;
  resolution: PanelResolution;
  manage?: ManageState;
}

function button(action: string, label: string, extra = "", disabled = false): string {
  // A danger button keeps its own class; every other one is a plain one.
  const cls = extra.includes('class="danger"') ? "" : ' class="plain small"';
  return `<button${cls} data-action="${action}"${extra}${disabled ? " disabled" : ""}>${escapeHtml(label)}</button>`;
}

function status(state: ManageState, where: "results" | "sets"): string {
  if (state.where !== where) return "";
  const message = state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : "";
  return message + error;
}

function check(field: string, attrs: string, label: string, checked: boolean, disabled: boolean): string {
  return `<input type="checkbox" data-manage="${field}"${attrs} aria-label="${escapeHtml(label)}"${
    checked ? " checked" : ""
  }${disabled ? " disabled" : ""}>`;
}

function setRow(set: PanelTaskSetRow, view: ManageView, state: ManageState): string {
  const { strings } = view;
  // Once an exercise exists a set is a folder: only the assignment says who practises.
  const ticks = setTicksMatter(view.resolution.exercisePage);
  const children = ticks ? view.resolution.children : [];
  const id = ` data-set="${escapeHtml(set.id)}"`;
  const confirm =
    state.confirmSet === set.id
      ? `<tr><td colspan="${children.length + (ticks ? 6 : 3)}"><div class="confirm" role="alertdialog">${escapeHtml(
          fill(ticks ? strings.setDeleteConfirm : strings.setDeleteFolder, { name: set.name }),
        )} ${button("m-set-delete-yes", strings.delete, `${id} class="danger"`, state.busy)}
          ${button("m-set-cancel", strings.setCancel)}</div></td></tr>`
      : "";
  const cells = children
    .map(
      (child) =>
        `<td class="pick">${check(
          "set-child",
          `${id} data-child="${escapeHtml(child.id)}"`,
          `${set.name}: ${child.name}`,
          set.allChildren || set.childIds.includes(child.id),
          state.busy || set.allChildren,
        )}</td>`,
    )
    .join("");
  const active = set.enabled || !ticks;
  const switches = ticks
    ? `<td class="pick">${check("set-enabled", id, strings.setActive, set.enabled, state.busy)}</td>
      <td class="pick">${check("set-match", id, strings.setMatchGrade, set.matchGrade, state.busy)}</td>
      <td class="pick">${check("set-all", id, strings.setAllColumn, set.allChildren, state.busy)}</td>`
    : "";
  return `<tr${active ? "" : ' class="inactive"'}>
      <td>${escapeHtml(set.name)}${active ? "" : ` <span class="chip">${escapeHtml(strings.setInactive)}</span>`}</td>
      <td class="number">${set.taskIds.length}</td>
      ${switches}${cells}
      <td class="actions">${set.taskIds.length ? button("m-set-exercise", strings.exFromTasks, id) : ""}${button("m-set-edit", strings.setEdit, id)}${button("m-set-export", strings.setExport, id)}${button(
        "m-set-delete",
        strings.delete,
        id,
      )}</td>
    </tr>${confirm}`;
}

function editor(view: ManageView, state: ManageState): string {
  const form = state.editor;
  if (!form) return "";
  const { strings } = view;
  const ticks = setTicksMatter(view.resolution.exercisePage);
  return `<div class="set-editor">
      <h3>${escapeHtml(form.setId ? strings.setEdit : strings.setNew)}</h3>
      <div class="toolbar">
        <label>${escapeHtml(strings.setName)}<input type="text" maxlength="80" data-manage="editor-name"
          value="${escapeHtml(form.name)}"></label>
        ${ticks ? `<label class="check"><input type="checkbox" data-manage="editor-enabled"${form.enabled ? " checked" : ""}> ${escapeHtml(
          strings.setActive,
        )}</label>
        <label class="check"><input type="checkbox" data-manage="editor-match"${form.matchGrade ? " checked" : ""}> ${escapeHtml(
          strings.setMatchGrade,
        )}</label>` : ""}
      </div>
      ${ticks ? `<p class="hint small">${escapeHtml(strings.setChildrenHint)}</p>` : ""}
      <div class="exchange-row">
        <button data-action="m-set-save"${state.busy ? " disabled" : ""}>${escapeHtml(strings.setSave)}</button>
        ${button("m-set-cancel", strings.setCancel)}
      </div>
    </div>`;
}

/** The exceptions of one child: hidden tasks, each with "show again". */
function exceptionList(child: PanelChildRow, view: ManageView, busy: boolean): string {
  if (!child.exceptions.length) return "";
  const questions = new Map(view.resolution.tasks.map((task) => [task.id, task.question]));
  const items = child.exceptions
    .map(
      (id) =>
        `<li>${escapeHtml(questions.get(id) || id)} ${button(
          "m-show-again",
          view.strings.showAgain,
          ` data-child="${escapeHtml(child.id)}" data-task="${escapeHtml(id)}"`,
          busy,
        )}</li>`,
    )
    .join("");
  return `<details><summary>${escapeHtml(view.strings.exceptions)} (${child.exceptions.length})</summary>
    <ul class="list">${items}</ul></details>`;
}

/** What each child practises: its sets, its counts, its exceptions, its switch. */
function whoGets(view: ManageView, state: ManageState): string {
  const { strings, resolution } = view;
  if (!resolution.children.length) return "";
  if (!setTicksMatter(resolution.exercisePage)) {
    // Who practises stands on the assignments; only the hidden tasks are kept here.
    return resolution.children
      .filter((child) => child.exceptions.length)
      .map((child) => `<div><strong>${escapeHtml(child.name)}</strong>${exceptionList(child, view, state.busy)}</div>`)
      .join("");
  }
  const items = resolution.children
    .map((child) => {
      const sets = resolution.taskSets.filter((set) => setReaches(set, child.id)).map((set) => set.name);
      const practises = sets.length ? fill(strings.childSets, { sets: sets.join(", ") }) : strings.childNoSets;
      const count = child.setTaskIds.length;
      const what = count
        ? fill(strings.childCounts, { count, fit: child.taskIds.length })
        : strings.childNone;
      const show = child.taskIds.length
        ? ` ${button("filter-child", strings.showTasks, ` data-child="${escapeHtml(child.id)}"`)}`
        : "";
      const grade = child.grade === undefined ? "" : ` (${fill(strings.gradeN, { grade: child.grade })})`;
      const math = `<label class="check small">${check(
        "child-math",
        ` data-child="${escapeHtml(child.id)}"`,
        strings.generateMath,
        child.generateMath,
        state.busy,
      )} ${escapeHtml(strings.generateMath)}</label>`;
      return `<li><strong>${escapeHtml(child.name)}</strong>${escapeHtml(grade)} ${escapeHtml(practises)}. ${escapeHtml(
        what,
      )}${show}<br>${math}${exceptionList(child, view, state.busy)}</li>`;
    })
    .join("");
  return `<h3>${escapeHtml(strings.whoGets)}</h3>
    <p class="hint small">${escapeHtml(strings.whoGetsHint)}</p>
    <ul class="list">${items}</ul>`;
}

function setOptions(sets: PanelTaskSetRow[], selected: string, first: string): string {
  const options = sets.map(
    (set) =>
      `<option value="${escapeHtml(set.id)}"${set.id === selected ? " selected" : ""}>${escapeHtml(set.name)}</option>`,
  );
  return `<option value="">${escapeHtml(first)}</option>${options.join("")}`;
}

/** The block of the task sets: the list, the form, who gets what, the import target. */
export function renderSetsBlock(view: ManageView): string {
  const { strings, resolution } = view;
  const state = view.manage ?? emptyManage();
  const sets = resolution.taskSets;
  const ticks = setTicksMatter(resolution.exercisePage);
  const heads = (ticks ? resolution.children : [])
    .map(
      (child) =>
        `<th class="center" data-label="${escapeHtml(child.name)}">${escapeHtml(child.name)}<br><span class="muted small">${child.setTaskIds.length}/${
          child.taskIds.length
        }</span></th>`,
    )
    .join("");
  const orphans = orphanIds(
    resolution.tasks.map((task) => task.id),
    sets,
  );
  const orphanRow = orphans.length && ticks
    ? `<tr class="inactive"><td>${escapeHtml(strings.orphanRow)}</td><td>${orphans.length}</td>
        <td colspan="${resolution.children.length + 4}" class="muted">${escapeHtml(
          fill(strings.orphanHint, { count: orphans.length }),
        )}</td></tr>`
    : "";
  const table = sets.length
    ? `<div class="scroll"><table>
        <thead><tr><th>${escapeHtml(strings.setName)}</th><th class="number">${escapeHtml(strings.tasks)}</th>
          ${ticks ? `<th>${escapeHtml(strings.setActive)}</th><th>${escapeHtml(strings.setMatchGrade)}</th>
          <th>${escapeHtml(strings.setAllColumn)}</th>` : ""}${heads}<th></th></tr></thead>
        <tbody>${sets.map((set) => setRow(set, view, state)).join("")}${orphanRow}</tbody>
      </table></div>`
    : `<p class="muted">${escapeHtml(strings.noTaskSets)}</p>`;
  const target = sets.length
    ? `<div class="toolbar"><label>${escapeHtml(strings.importTarget)}<select data-manage="target">${setOptions(
        sets,
        state.target,
        strings.importTargetNone,
      )}</select></label></div>`
    : "";
  return `<p class="hint">${escapeHtml(ticks ? strings.taskSetsHint : strings.taskSetsFolder)}</p>
    ${status(state, "sets")}${table}
    ${state.editor ? editor(view, state) : `<div class="exchange-row"><button data-action="m-set-new">${escapeHtml(strings.setNew)}</button></div>`}
    ${target}
    ${whoGets(view, state)}`;
}

/** The bar above the table: what is ticked and what can be done with it. */
export function renderSelectionBar(view: ManageView, page: TaskPage): string {
  const { strings, resolution } = view;
  const state = view.manage ?? emptyManage();
  const count = state.selected.length;
  const matches =
    page.matched > count || !page.matchedIds.every((id) => state.selected.includes(id))
      ? button("m-select-matches", fill(strings.selectMatches, { count: page.matched }))
      : "";
  const tools = count
    ? `<button class="small" data-action="m-exercise">${escapeHtml(strings.exFromTasks)}</button>
      <select data-manage="bulk-set" aria-label="${escapeHtml(strings.chooseSet)}">${setOptions(
        resolution.taskSets,
        state.bulkSet,
        strings.chooseSet,
      )}</select>
      ${resolution.taskSets.length ? button("m-add", strings.addToSet, "", state.busy) + button("m-remove", strings.removeFromSet, "", state.busy) : ""}
      <select data-manage="bulk-child" aria-label="${escapeHtml(strings.chooseChild)}"><option value="">${escapeHtml(
        strings.chooseChild,
      )}</option>${resolution.children
        .map(
          (child) =>
            `<option value="${escapeHtml(child.id)}"${child.id === state.bulkChild ? " selected" : ""}>${escapeHtml(
              child.name,
            )}</option>`,
        )
        .join("")}</select>
      ${resolution.children.length ? button("m-hide", strings.hideForChild, "", state.busy) : ""}
      ${button("m-delete", strings.delete, ' class="danger"', state.busy)}
      ${button("m-select-none", strings.selectNone)}`
    : "";
  return `<div class="bulk exchange-row"><span class="muted">${escapeHtml(
    fill(strings.selected, { count }),
  )}</span>${matches}${tools}</div>${renderDeleteConfirm(view, state)}${status(state, "results")}`;
}

/** The question before tasks are deleted, with the rules that use them. */
function renderDeleteConfirm(view: ManageView, state: ManageState): string {
  const ids = state.confirmDelete;
  if (!ids?.length) return "";
  const { strings, resolution } = view;
  const wanted = new Set(ids);
  const rules = new Set<string>();
  for (const task of resolution.tasks) {
    if (wanted.has(task.id)) for (const privilege of task.privileges) rules.add(privilege);
  }
  const ruleText = rules.size ? ` ${fill(strings.deleteRules, { rules: [...rules].join(", ") })}` : "";
  return `<div class="confirm" role="alertdialog">${escapeHtml(
    fill(strings.deleteConfirm, { count: ids.length }) + ruleText,
  )}
    <span class="buttons">${button("m-delete-yes", strings.deleteYes, ' class="danger"', state.busy)}${button(
      "m-delete-cancel",
      strings.setCancel,
    )}</span></div>`;
}

/** The checkbox of the table head: every task of the page. */
export function renderPageCheckbox(view: ManageView, page: TaskPage): string {
  const state = view.manage ?? emptyManage();
  const ids = page.groups.reduce((all, group) => all.concat(group.rows.map((row) => row.id)), [] as string[]);
  const all = ids.length > 0 && ids.every((id) => state.selected.includes(id));
  return `<input type="checkbox" data-manage="select-page" aria-label="${escapeHtml(view.strings.selectPage)}"${
    all ? " checked" : ""
  }>`;
}

/** The checkbox of one row. */
export function renderRowCheckbox(view: ManageView, task: PanelTaskRow): string {
  const selected = (view.manage ?? emptyManage()).selected.includes(task.id);
  return `<input type="checkbox" data-manage="select" data-task="${escapeHtml(task.id)}" aria-label="${escapeHtml(
    task.question || task.id,
  )}"${selected ? " checked" : ""}>`;
}

/** The task sets of one row, as chips. */
export function renderSetChips(view: ManageView, task: PanelTaskRow): string {
  const names = new Map(view.resolution.taskSets.map((set) => [set.id, set]));
  const ticks = setTicksMatter(view.resolution.exercisePage);
  return task.sets
    .map((id) => {
      const set = names.get(id);
      const label = set ? set.name : id;
      return `<span class="chip${set && ticks && !set.enabled ? " off" : ""}">${escapeHtml(label)}</span>`;
    })
    .join("");
}

/**
 * Markup of the children and parents pages (v1.4.0).
 *
 * Pure functions of the view state: the list, the button that adds, the button
 * per row that changes, and the form (``panel-people.ts`` keeps its state).
 * Without the choices of an admin (``resolution.people``) the pages are lists.
 */

import { escapeHtml } from "./card-model";
import { SCHOOL_TYPE_KEYS, schoolTypeLabel } from "./card-school";
import type { PanelChildRow, PanelParentRow } from "./panel-model";
import { emptyRow } from "./panel-pages";
import { type PeopleState, type PersonForm } from "./panel-people";
import { type PeopleAccount, type PeopleChoices, accountName } from "./panel-people-model";
import type { PanelViewState } from "./panel-view";

const esc = escapeHtml;

/** The classes a child can be in. */
const GRADES = Array.from({ length: 12 }, (_, index) => String(index + 1));

function option(value: string, label: string, current: string): string {
  return `<option value="${esc(value)}"${value === current ? " selected" : ""}>${esc(label)}</option>`;
}

/** The options of a list; a stored value that is not on it stays selectable. */
function options(items: { id: string; name: string }[], current: string, empty: string): string {
  const known = !current || items.some((one) => one.id === current);
  return [
    option("", empty, current),
    ...items.map((one) => option(one.id, one.name, current)),
    ...(known ? [] : [option(current, current, current)]),
  ].join("");
}

/** The accounts a form offers: a child's is no parent's, and nobody is there twice. */
function freeAccounts(kind: "c" | "p", form: PersonForm, view: PanelViewState): PeopleAccount[] {
  const { children, parents, people } = view.resolution;
  const taken = new Set([...children, ...parents].map((one) => one.account));
  return (people?.accounts ?? []).filter(
    (one) => one.id === form.account || (!taken.has(one.id) && !(kind === "c" && one.admin)),
  );
}

function editor(kind: "c" | "p", state: PeopleState, people: PeopleChoices, view: PanelViewState): string {
  const form = state.form;
  if (!form) return "";
  const { strings } = view;
  const child = kind === "c";
  const accounts = freeAccounts(kind, form, view);
  const title = form.id
    ? strings.pplEditTitle.replace("%name%", () => (child
        ? view.resolution.children.find((one) => one.id === form.id)?.name
        : accountName(form.account, people)) ?? form.id)
    : child ? strings.pplNewChild : strings.pplNewParent;
  const account = `<label>${esc(strings.account)}<select data-person="account">${options(accounts, form.account, strings.pplPickAccount)}</select></label>`;
  const notify = `<label>${esc(strings.notify)}<select data-person="notify">${options(people.notifyServices, form.notify, strings.pplNoNotify)}</select></label>`;
  // A stored class cannot be taken away again, only changed: no empty choice then.
  const stored = view.resolution.children.find((one) => one.id === form.id)?.grade !== undefined;
  const grades = `${stored ? "" : option("", strings.pplGradeFromYear, form.grade)}${GRADES.map((one) => option(one, one, form.grade)).join("")}`;
  const school = [
    option("", strings.none, form.schoolType),
    ...SCHOOL_TYPE_KEYS.map((key) => option(key, schoolTypeLabel(key, view.language), form.schoolType)),
  ].join("");
  const fields = child
    ? `<div class="toolbar">${account}
        <label>${esc(strings.grade)}<select data-person="grade">${grades}</select></label>
        <label>${esc(strings.birthYear)}<input type="text" inputmode="numeric" maxlength="4" data-person="birthYear" value="${esc(form.birthYear)}"></label>
        <label>${esc(strings.schoolType)}<select data-person="schoolType">${school}</select></label>
        ${notify}</div>
      <p class="hint small">${esc(strings.pplChildHint)}</p>`
    : `<div class="toolbar">${account}${notify}
        <label class="check"><input type="checkbox" data-person="ownView"${form.ownView ? " checked" : ""}> ${esc(strings.pplOwnView)}</label></div>
      <p class="hint small">${esc(strings.pplParentHint)}</p>`;
  return `<div class="set-editor">
      <h3>${esc(title)}</h3>
      ${fields}
      <div class="exchange-row"><span class="hint small">${esc(strings.pplAccountHint)}</span><button class="plain small" data-action="accounts">${esc(strings.pplOpenAccounts)}</button></div>
      ${state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : ""}
      <div class="exchange-row">
        <button data-action="${kind}-save"${state.busy ? " disabled" : ""}>${esc(strings.pplSave)}</button>
        <button class="plain small" data-action="${kind}-cancel">${esc(strings.pplCancel)}</button>
      </div>
    </div>`;
}

/** The page around a table: its title, the add button, the message and the form. */
function page(kind: "c" | "p", title: string, table: string, view: PanelViewState): string {
  const { strings } = view;
  const people = view.resolution.people;
  const state = (kind === "c" ? view.childForm : view.parentForm) ?? { busy: false };
  const add = people && !state.form
    ? `<button data-action="${kind}-new">${esc(kind === "c" ? strings.pplAddChild : strings.pplAddParent)}</button>`
    : "";
  return `<section class="block people">
      <div class="block-head"><h2>${esc(title)}</h2>${add}</div>
      ${state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : ""}
      ${table}
      ${people ? editor(kind, state, people, view) : ""}
    </section>
    <div class="exchange-row people-foot"><span class="hint">${esc(strings.pplRemoveHint)}</span>
      <button class="plain small" data-action="settings">${esc(strings.openSettings)}</button></div>`;
}

/** The cell with the button that changes a row, and its column. */
function editCell(kind: "c" | "p", id: string, name: string, view: PanelViewState): string {
  if (!view.resolution.people) return "";
  const { strings } = view;
  return `<td class="actions"><button class="plain small" data-action="${kind}-edit" data-person="${esc(id)}" aria-label="${esc(
    strings.pplEditTitle.replace("%name%", () => name),
  )}">${esc(strings.pplEdit)}</button></td>`;
}

/** The children of the entry: name, account, class, birth year and school type. */
export function renderChildren(children: PanelChildRow[], view: PanelViewState): string {
  const { strings } = view;
  const people = view.resolution.people;
  const rows = children
    .map(
      (child) => `<tr>
        <td>${esc(child.name)}${scoreOf(child)}</td>
        <td>${esc(child.account ? accountName(child.account, people) : strings.noAccount)}</td>
        <td>${child.grade === undefined ? "" : esc(String(child.grade))}</td>
        <td>${child.birthYear === undefined ? "" : esc(String(child.birthYear))}</td>
        <td>${esc(schoolTypeLabel(child.schoolType || "", view.language))}</td>
        ${editCell("c", child.id, child.name, view)}
      </tr>`,
    )
    .join("");
  const table = `<div class="scroll"><table>
        <thead><tr>
          <th>${esc(strings.name)}</th>
          <th>${esc(strings.account)}</th>
          <th>${esc(strings.grade)}</th>
          <th>${esc(strings.birthYear)}</th>
          <th>${esc(strings.schoolType)}</th>${people ? "<th></th>" : ""}
        </tr></thead>
        <tbody>${rows || emptyRow(people ? 6 : 5, strings.noChildren)}</tbody>
      </table></div>`;
  return page("c", strings.children, table, view);
}

/**
 * The score of a child (AP87): the level and the points next to its name.
 *
 * The panel is a page of parents -- the level of a child belongs next to its
 * name. The streak (the days in a row) is a number of its own.
 */
function scoreOf(child: PanelChildRow): string {
  if (child.points === undefined && child.level === undefined) return "";
  const level = child.level === undefined ? "" : `L${child.level}`;
  const points = child.points === undefined ? "" : `${child.points}`;
  const streak = child.dayStreak ? ` 🔥 ${child.dayStreak}` : "";
  return `<span class="score"><span class="level">${esc(level)}</span
    ><span class="points">${esc(points)}${streak}</span></span>`;
}

/** The parents of the entry: their account, their target and their switches. */
export function renderParents(parents: PanelParentRow[], view: PanelViewState): string {
  const { strings } = view;
  const people = view.resolution.people;
  const flag = (on: boolean): string =>
    `<td class="center"><span class="flag${on ? " yes" : " no"}">${esc(on ? strings.on : strings.off)}</span></td>`;
  const rows = parents
    .map((parent) => {
      const name = accountName(parent.account, people);
      return `<tr>
        <td>${esc(name)}</td>
        <td>${esc(parent.notify || strings.none)}</td>
        ${flag(parent.notifyEnabled)}
        ${flag(parent.ownView)}
        ${editCell("p", parent.id, name, view)}
      </tr>`;
    })
    .join("");
  const table = `<div class="scroll"><table>
        <thead><tr>
          <th>${esc(strings.account)}</th>
          <th>${esc(strings.notify)}</th>
          <th class="center">${esc(strings.notifyEnabled)}</th>
          <th class="center">${esc(strings.ownView)}</th>${people ? "<th></th>" : ""}
        </tr></thead>
        <tbody>${rows || emptyRow(people ? 5 : 4, strings.noParents)}</tbody>
      </table></div>`;
  return page("p", strings.parents, table, view);
}

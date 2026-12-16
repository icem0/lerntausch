/**
 * Markup of the rewards page (December 2026).
 *
 * Pure functions of the view state (``panel-rewards.ts`` keeps the state):
 * the short explanation, the list of rewards (with the exercises that give
 * them) and their form, the children's
 * ChoreOps connection and -- folded away -- the stored objects behind it.
 */

import { escapeHtml } from "./card-model";
import { fill } from "./panel-labels";
import { renderChoreOpsRewards, renderLinks, renderRewards, renderRules } from "./panel-pages";
import {
  type ChildConnection,
  type ChildForm,
  type ChoreOpsInstance,
  type RewardForm,
  type RewardItem,
  type RewardPage,
  type RewardState,
  approverRows,
  childForm,
  emptyRewards,
  perParentApprovers,
} from "./panel-rewards";
import type { PanelStrings } from "./panel-strings";
import type { PanelViewState } from "./panel-view";

function esc(value: string): string {
  return escapeHtml(value);
}

function options(values: string[], selected: string, first?: string): string {
  const head = first === undefined ? "" : `<option value="">${esc(first)}</option>`;
  const all = selected && !values.includes(selected) ? [selected, ...values] : values;
  return (
    head +
    all.map((value) => `<option value="${esc(value)}"${value === selected ? " selected" : ""}>${esc(value)}</option>`).join("")
  );
}

function instanceOf(page: RewardPage, id: string): ChoreOpsInstance | undefined {
  return page.instances.find((one) => one.id === id) ?? (page.instances.length === 1 ? page.instances[0] : undefined);
}

function status(state: RewardState): string {
  const message = state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : "";
  return message + error;
}

/** The short explanation at the top of the page. */
function how(strings: PanelStrings, page: RewardPage): string {
  const choreops = page.installed ? `<li>${esc(strings.rwHowChoreops)}</li>` : "";
  return `<section class="block">
      <h2>${esc(strings.rwHowTitle)}</h2>
      <ol class="list"><li>${esc(strings.rwHowTask)}</li><li>${esc(strings.rwHowReward)}</li>${choreops}</ol>
      ${page.installed ? "" : `<p class="hint small">${esc(strings.rwNoChoreops)}</p>`}
    </section>`;
}

function itemRow(item: RewardItem, view: PanelViewState, state: RewardState): string {
  const { strings } = view;
  const id = ` data-privilege="${esc(item.privilege)}"`;
  const booked = item.choreopsReward
    ? `${item.choreopsReward}${item.cost ? ` (${strings.rwCost}: ${item.cost})` : ""}`
    : strings.none;
  const confirm =
    state.confirmDelete === item.privilege
      ? `<tr><td colspan="4"><div class="confirm" role="alertdialog">${esc(
          fill(strings.rwDeleteConfirm, { name: item.privilege }),
        )} <button class="danger" data-action="r-delete-yes"${id}${state.busy ? " disabled" : ""}>${esc(
          strings.rwDelete,
        )}</button> <button class="plain small" data-action="r-cancel">${esc(strings.rwCancel)}</button></div></td></tr>`
      : "";
  return `<tr>
      <td><strong>${esc(item.privilege)}</strong>${item.device ? `<div class="muted small">${esc(strings.rwDevice)}: ${esc(item.device)}</div>` : ""}</td>
      <td>${
        item.exercises.length
          ? esc(fill(strings.rwUsedBy, { names: item.exercises.join(", ") }))
          : `<span class="error small">${esc(strings.rwUnused)}</span>`
      }</td>
      <td>${esc(booked)}</td>
      <td class="actions"><button class="plain small" data-action="r-edit"${id}>${esc(strings.rwEdit)}</button><button class="plain small" data-action="r-delete"${id}>${esc(
        strings.rwDelete,
      )}</button></td>
    </tr>${confirm}`;
}

function choreopsChoice(form: RewardForm, page: RewardPage, strings: PanelStrings): string {
  if (!page.installed) return "";
  if (!page.instances.length) return `<p class="hint small">${esc(strings.rwChoreopsEmpty)}</p>`;
  const instance = instanceOf(page, form.choreopsEntry);
  const pickInstance =
    page.instances.length > 1
      ? `<label>${esc(strings.rwInstance)}<select data-reward="choreopsEntry">${page.instances
          .map((one) => `<option value="${esc(one.id)}"${one.id === instance?.id ? " selected" : ""}>${esc(one.title)}</option>`)
          .join("")}</select></label>`
      : "";
  const empty = instance && !instance.rewards.length ? `<p class="hint small">${esc(strings.rwChoreopsEmpty)}</p>` : "";
  return `<div class="toolbar">${pickInstance}
      <label>${esc(strings.rwChoreops)}<select data-reward="choreopsReward">${options(
        instance?.rewards ?? [],
        form.choreopsReward,
        strings.rwChoreopsNone,
      )}</select></label>
      <label>${esc(strings.rwCost)}<input type="text" inputmode="decimal" data-reward="cost" value="${esc(form.cost)}" style="min-width:80px"></label>
    </div>
    <p class="hint small">${esc(strings.rwCostHint)}</p>${empty}`;
}

function editor(view: PanelViewState, state: RewardState): string {
  const form = state.form;
  if (!form) return "";
  const { strings, resolution } = view;
  const name = form.existing
    ? `<p><strong>${esc(form.privilege)}</strong></p>`
    : `<label>${esc(strings.rwName)}<input type="text" maxlength="80" data-reward="privilege" value="${esc(form.privilege)}"></label>`;
  return `<div class="set-editor">
      <h3>${esc(form.existing ? strings.rwEdit : strings.rwNew)}</h3>
      <div class="toolbar">${name}</div>
      ${form.existing ? "" : `<p class="hint small">${esc(strings.rwNameHint)}</p>`}
      ${choreopsChoice(form, resolution.rewardPage, strings)}
      <div class="exchange-row">
        <button data-action="r-save"${state.busy ? " disabled" : ""}>${esc(strings.rwSave)}</button>
        <button class="plain small" data-action="r-cancel">${esc(strings.rwCancel)}</button>
      </div>
    </div>`;
}

/**
 * The approver cell of one child: the default and, with several parents, the
 * approver of every parent account (v0.19.2).
 *
 * ChoreOps confirms in a name, not in an account, so every row is free text
 * with the same suggestions; an empty row means "this parent uses the default".
 */
function approverCell(child: ChildConnection, form: ChildForm, page: RewardPage, strings: PanelStrings): string {
  const id = ` data-child="${esc(child.childId)}"`;
  const head = `<input type="text" maxlength="80" list="rw-approvers" data-reward="child-approver"${id} aria-label="${esc(
    strings.rwApprover,
  )}" placeholder="${esc(strings.rwApproverNone)}" value="${esc(form.approver)}">${page.approverSuggestions
    .map(
      (name) =>
        `<button class="plain small${name === form.approver ? " active" : ""}" data-action="r-approver"${id} data-name="${esc(
          name,
        )}">${esc(name)}</button>`,
    )
    .join("")}`;
  const rows = perParentApprovers(page)
    ? approverRows(page, form)
        .map((account) => {
          const name = form.parentApprovers[account.id] ?? "";
          return `<div class="approver-row">
            <label>${esc(fill(strings.rwParentApprover, { name: account.name }))}<input type="text" maxlength="80" list="rw-approvers" data-reward="child-parent"${id} data-account="${esc(
              account.id,
            )}" value="${esc(name)}"></label>${
              name ? `<button class="plain small" data-action="r-parent-remove"${id} data-account="${esc(account.id)}">${esc(strings.rwApproverRemove)}</button>` : ""
            }
          </div>`;
        })
        .join("")
    : "";
  return head + rows;
}

/** The connection of the children with ChoreOps. */
function childrenBlock(view: PanelViewState, state: RewardState): string {
  const { strings } = view;
  const page = view.resolution.rewardPage;
  if (!page.installed || !page.children.length) return "";
  if (!page.instances.length) {
    return `<section class="block" id="rw-children" tabindex="-1"><h2>${esc(strings.rwChildrenTitle)}</h2><p class="hint">${esc(strings.rwChoreopsEmpty)}</p></section>`;
  }
  const rows = page.children
    .map((child) => {
      const form = childForm(state, page, child);
      const instance = instanceOf(page, form.entry);
      const id = ` data-child="${esc(child.childId)}"`;
      const pickInstance =
        page.instances.length > 1
          ? `<select data-reward="child-entry"${id}>${page.instances
              .map((one) => `<option value="${esc(one.id)}"${one.id === instance?.id ? " selected" : ""}>${esc(one.title)}</option>`)
              .join("")}</select> `
          : "";
      return `<tr>
        <td><strong>${esc(child.name)}</strong>${
          child.user && child.approver ? "" : ` <span class="chip">${esc(strings.rwNotConnected)}</span>`
        }</td>
        <td>${pickInstance}<select data-reward="child-user"${id} aria-label="${esc(strings.rwUser)}">${options(
          instance?.users ?? [],
          form.user,
          strings.rwNotConnected,
        )}</select></td>
        <td>${approverCell(child, form, page, strings)}</td>
        <td class="actions"><button class="plain small" data-action="r-connect"${id}${state.busy ? " disabled" : ""}>${esc(
          strings.rwConnect,
        )}</button></td>
      </tr>`;
    })
    .join("");
  const suggestions = page.approverSuggestions.map((one) => `<option value="${esc(one)}"></option>`).join("");
  const parents = perParentApprovers(page) ? `<p class="hint small">${esc(strings.rwParentApproversHint)}</p>` : "";
  return `<section class="block" id="rw-children" tabindex="-1">
      <h2>${esc(strings.rwChildrenTitle)}</h2>
      <p class="hint">${esc(strings.rwChildrenHint)}</p>
      <datalist id="rw-approvers">${suggestions}</datalist>
      <div class="scroll"><table>
        <thead><tr><th>${esc(strings.child)}</th><th>${esc(strings.rwUser)}</th><th>${esc(strings.rwApprover)}</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      ${parents}
      <p class="hint small">${esc(strings.rwApproverHint)}</p>
    </section>`;
}

/**
 * The note about children who can earn a ChoreOps reward but are not connected.
 *
 * Only a child of an active exercise whose reward books in ChoreOps needs the
 * connection (v0.18.6); without ChoreOps, or without such a reward, there is
 * nothing to say. The note names what is missing and leads to the form.
 */
function missing(page: RewardPage, strings: PanelStrings): string {
  if (!page.installed || !page.instances.length) return "";
  const names = page.children
    .filter((child) => page.bookingChildren.includes(child.childId) && !(child.user && child.approver))
    .map((child) => child.name);
  if (!names.length) return "";
  return `<div class="error small" role="status">${esc(fill(strings.rwMissingChild, { name: names.join(", ") }))}
      <button class="plain small" data-action="r-goto-children">${esc(strings.rwGotoChildren)}</button></div>`;
}

/** The whole rewards page. */
export function renderRewardPage(view: PanelViewState): string {
  const { strings, resolution } = view;
  const state = view.rewards ?? emptyRewards();
  const page = resolution.rewardPage;
  const table = page.items.length
    ? `<div class="scroll"><table>
        <thead><tr><th>${esc(strings.rwName)}</th><th>${esc(strings.tabExercises)}</th>
          <th>${esc(strings.rwChoreops)}</th><th></th></tr></thead>
        <tbody>${page.items.map((item) => itemRow(item, view, state)).join("")}</tbody>
      </table></div>`
    : `<p class="muted">${esc(strings.rwNone)}</p>`;
  const create = state.form
    ? ""
    : `<div class="exchange-row"><button data-action="r-new">${esc(strings.rwNew)}</button></div>`;
  return `${how(strings, page)}
    <section class="block task-sets">
      <h2>${esc(strings.rwListTitle)}</h2>
      ${status(state)}${missing(page, strings)}${table}${create}${editor(view, state)}
    </section>
    ${childrenBlock(view, state)}
    <details class="block"><summary>${esc(strings.rwDetails)}</summary>
      <p class="hint small">${esc(strings.rwDetailsHint)}</p>
      ${renderRules(resolution.rules, view)}${renderRewards(resolution.rewards, view)}
      ${renderLinks(resolution.choreopsLinks, view)}${renderChoreOpsRewards(resolution.choreopsRewards, view)}
    </details>`;
}

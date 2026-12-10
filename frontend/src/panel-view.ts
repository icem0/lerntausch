/**
 * Markup of the LernTausch config panel (AP21).
 *
 * A pure function: it receives the already-resolved document and returns the
 * shadow-root HTML. Keeping the markup here leaves the element
 * (`panel.ts`) responsible only for the lifecycle and the one read of the
 * document.
 *
 * The panel is a **read-only overview**: it shows what is configured and
 * points at the forms that change it. It never offers to write anything --
 * the config subentries are the one place where the configuration changes.
 */

import { escapeHtml } from "./card-model";
import { schoolTypeLabel } from "./card-school";
import {
  PANEL_STYLE,
  type PanelChildRow,
  type PanelResolution,
  type PanelRuleRow,
  type PanelStrings,
  type PanelTaskRow,
} from "./panel-model";

/** Everything the panel's markup needs; resolved by the element before render. */
export interface PanelViewState {
  strings: PanelStrings;
  resolution: PanelResolution;
  loading: boolean;
  error?: string;
  language?: string;
}

/** The key that decides whether the panel has to be rendered again. */
export function panelRenderKey(view: PanelViewState): string {
  return JSON.stringify({
    resolution: view.resolution,
    loading: view.loading,
    error: view.error,
  });
}

/** Render the whole panel for one resolved view state. */
export function renderPanel(view: PanelViewState): string {
  const { strings, resolution } = view;
  const error = view.error
    ? `<div class="error" role="alert">${escapeHtml(strings.error)}: ${escapeHtml(
        view.error,
      )}</div>`
    : "";
  const loading = view.loading
    ? `<div class="muted" role="status">${escapeHtml(strings.loading)}</div>`
    : "";
  // A document that is not a parent's carries no configuration at all: the
  // panel then shows the empty state and nothing else.
  const body = resolution.isParent
    ? renderSections(resolution, view)
    : `<div class="muted">${escapeHtml(strings.empty)}</div>`;
  return `<style>${PANEL_STYLE}</style>
    <div class="panel">
      <div class="head">
        <h1>${escapeHtml(strings.heading)}</h1>
        <button data-action="reload" ${view.loading ? "disabled" : ""}>${escapeHtml(
          strings.reload,
        )}</button>
      </div>
      <p class="hint">${escapeHtml(strings.hint)}</p>
      ${error}${loading}${body}
    </div>`;
}

/** The three sections of the configuration plus the repair notes. */
function renderSections(resolution: PanelResolution, view: PanelViewState): string {
  return [
    renderChildren(resolution.children, view),
    renderTasks(resolution.tasks, view),
    renderRules(resolution.rules, view),
    renderIssues(resolution.repairIssues, view),
  ].join("");
}

/** The children of the entry: name, account, class, birth year and school type. */
function renderChildren(children: PanelChildRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = children
    .map(
      (child) => `<tr>
        <td>${escapeHtml(child.name)}</td>
        <td>${
          child.account ? escapeHtml(child.account) : escapeHtml(strings.noAccount)
        }</td>
        <td>${child.grade === undefined ? "" : escapeHtml(String(child.grade))}</td>
        <td>${
          child.birthYear === undefined ? "" : escapeHtml(String(child.birthYear))
        }</td>
        <td>${escapeHtml(schoolTypeLabel(child.schoolType || "", view.language))}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.children)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.name)}</th>
          <th>${escapeHtml(strings.account)}</th>
          <th>${escapeHtml(strings.grade)}</th>
          <th>${escapeHtml(strings.birthYear)}</th>
          <th>${escapeHtml(strings.schoolType)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(5, strings.noChildren)}</tbody>
      </table>
    </section>`;
}

/** The tasks of the entry: the question, the kind and the class they are for. */
function renderTasks(tasks: PanelTaskRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = tasks
    .map(
      (task) => `<tr>
        <td>${escapeHtml(task.question)}</td>
        <td>${escapeHtml(task.kind)}</td>
        <td>${task.grade === undefined ? "" : escapeHtml(String(task.grade))}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.tasks)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.question)}</th>
          <th>${escapeHtml(strings.kind)}</th>
          <th>${escapeHtml(strings.grade)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(3, strings.noTasks)}</tbody>
      </table>
    </section>`;
}

/** The rules of the entry: the privilege, its tasks, its budgets and the approval. */
function renderRules(rules: PanelRuleRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = rules
    .map(
      (rule) => `<tr>
        <td>${escapeHtml(rule.privilege)}</td>
        <td>${escapeHtml(rule.tasks.join(", "))}</td>
        <td>${
          rule.maxAttempts === undefined ? "" : escapeHtml(String(rule.maxAttempts))
        }</td>
        <td>${
          rule.expiryMinutes === undefined ? "" : escapeHtml(String(rule.expiryMinutes))
        }</td>
        <td>${
          rule.lockoutMinutes === undefined ? "" : escapeHtml(String(rule.lockoutMinutes))
        }</td>
        <td>${escapeHtml(
          rule.requiresApproval ? strings.approval : strings.noApproval,
        )}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.rules)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.ruleTasks)}</th>
          <th>${escapeHtml(strings.attempts)}</th>
          <th>${escapeHtml(strings.expiry)}</th>
          <th>${escapeHtml(strings.lockout)}</th>
          <th>${escapeHtml(strings.approval)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(6, strings.noRules)}</tbody>
      </table>
    </section>`;
}

/** The repair notes of the entry, if the coordinator found any. */
function renderIssues(issues: string[], view: PanelViewState): string {
  if (!issues.length) return "";
  const { strings } = view;
  const items = issues.map((issue) => `<li>${escapeHtml(issue)}</li>`).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.repairIssues)}</h2>
      <ul class="notes">${items}</ul>
    </section>`;
}

/** One row that says that a list is empty. */
function emptyRow(columns: number, text: string): string {
  return `<tr><td colspan="${columns}" class="muted">${escapeHtml(text)}</td></tr>`;
}

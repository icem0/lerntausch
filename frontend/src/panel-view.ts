/**
 * Markup of the LernTausch config panel (AP21, reworked in **AP80**).
 *
 * A pure function: it receives the already-resolved document and returns the
 * shadow-root HTML. Keeping the markup here leaves the element
 * (``panel.ts``) responsible only for the lifecycle and the one read of the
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
  type PanelChoreOpsRewardRow,
  type PanelLinkRow,
  type PanelParentRow,
  type PanelResolution,
  type PanelRewardRow,
  type PanelRuleRow,
  type PanelTaskRow,
} from "./panel-model";
import { type PanelStrings } from "./panel-strings";

/** Everything the panel's markup needs; resolved by the element before render. */
export interface PanelViewState {
  strings: PanelStrings;
  resolution: PanelResolution;
  loading: boolean;
  error?: string;
  /**
   * The viewer is not a parent.
   *
   * The command that hands the document out is parent-only, so a viewer
   * without the parent's rights gets a refusal instead of a document -- and
   * the panel says that in words instead of showing an empty page.
   */
  noRights?: boolean;
  language?: string;
}

/** The key that decides whether the panel has to be rendered again. */
export function panelRenderKey(view: PanelViewState): string {
  return JSON.stringify({
    resolution: view.resolution,
    loading: view.loading,
    error: view.error,
    noRights: view.noRights,
  });
}

/** Render the whole panel for one resolved view state. */
export function renderPanel(view: PanelViewState): string {
  const { strings, resolution } = view;
  const error = view.error
    ? `<div class="error" role="alert">${escapeHtml(strings.error)}: ${escapeHtml(
        view.error === "timeout" ? strings.timeout : view.error,
      )}</div>`
    : "";
  const loading = view.loading
    ? `<div class="muted" role="status">${escapeHtml(strings.loading)}</div>`
    : "";
  // While the read is pending there is nothing to say yet; a finished read
  // either has a document or has a reason why there is none.
  const body = view.loading
    ? ""
    : view.noRights
      ? `<div class="muted">${escapeHtml(strings.noRights)}</div>`
      : view.error
        ? ""
        : renderSections(resolution, view);
  return `<style>${PANEL_STYLE}</style>
    <div class="panel">
      <div class="head">
        <h1>${escapeHtml(strings.heading)}</h1>
        <button data-action="reload">${escapeHtml(strings.reload)}</button>
      </div>
      <p class="hint">${escapeHtml(strings.hint)}</p>
      ${error}${loading}${body}
    </div>`;
}

/** The sections of the configuration plus the repair notes. */
function renderSections(resolution: PanelResolution, view: PanelViewState): string {
  const { strings } = view;
  if (!resolution.isParent) {
    return `<div class="muted">${escapeHtml(strings.noRights)}</div>`;
  }
  const empty =
    resolution.children.length === 0 &&
    resolution.tasks.length === 0 &&
    resolution.rules.length === 0 &&
    resolution.rewards.length === 0 &&
    resolution.choreopsLinks.length === 0 &&
    resolution.choreopsRewards.length === 0 &&
    resolution.parents.length === 0 &&
    resolution.approvers.length === 0;
  if (empty) {
    return `<div class="block"><div class="muted">${escapeHtml(strings.empty)}</div></div>`;
  }
  return [
    renderChildren(resolution.children, view),
    renderTasks(resolution.tasks, view),
    renderRules(resolution.rules, view),
    renderRewards(resolution.rewards, view),
    renderLinks(resolution.choreopsLinks, view),
    renderChoreOpsRewards(resolution.choreopsRewards, view),
    renderParents(resolution.parents, view),
    renderApprovers(resolution.approvers, view),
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
        <td>${escapeHtml(task.question || task.id)}</td>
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

/** The rewards of the entry: the entity action behind a privilege (AP60). */
function renderRewards(rewards: PanelRewardRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = rewards
    .map(
      (reward) => `<tr>
        <td>${escapeHtml(reward.privilege)}</td>
        <td>${escapeHtml(reward.entity)}</td>
        <td>${escapeHtml(reward.action)}</td>
        <td>${escapeHtml(reward.value || strings.none)}</td>
        <td>${escapeHtml(reward.revert || strings.none)}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.rewards)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.entity)}</th>
          <th>${escapeHtml(strings.action)}</th>
          <th>${escapeHtml(strings.value)}</th>
          <th>${escapeHtml(strings.revert)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(5, strings.noRewards)}</tbody>
      </table>
    </section>`;
}

/** The ChoreOps mappings of the entry: the names ChoreOps knows (AP75). */
function renderLinks(links: PanelLinkRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = links
    .map(
      (link) => `<tr>
        <td>${escapeHtml(link.child)}</td>
        <td>${escapeHtml(link.privilege)}</td>
        <td>${escapeHtml(link.user)}</td>
        <td>${escapeHtml(link.reward)}</td>
        <td>${escapeHtml(link.approver || strings.none)}</td>
        <td>${escapeHtml(link.cost || strings.none)}</td>
        <td>${escapeHtml(link.bonus || strings.none)}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.choreopsLinks)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.child)}</th>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.choreopsUser)}</th>
          <th>${escapeHtml(strings.choreopsReward)}</th>
          <th>${escapeHtml(strings.approverName)}</th>
          <th>${escapeHtml(strings.cost)}</th>
          <th>${escapeHtml(strings.bonus)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(7, strings.noLinks)}</tbody>
      </table>
    </section>`;
}

/** The ChoreOps rewards of the entry: the privilege they fulfil (AP79). */
function renderChoreOpsRewards(
  rewards: PanelChoreOpsRewardRow[],
  view: PanelViewState,
): string {
  const { strings } = view;
  const rows = rewards
    .map(
      (reward) => `<tr>
        <td>${escapeHtml(reward.privilege)}</td>
        <td>${escapeHtml(reward.reward)}</td>
        <td>${escapeHtml(reward.cost || strings.none)}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.choreopsRewards)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.choreopsReward)}</th>
          <th>${escapeHtml(strings.cost)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(3, strings.noChoreOpsRewards)}</tbody>
      </table>
    </section>`;
}

/** The parents of the entry: their account, their target and their switches. */
function renderParents(parents: PanelParentRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = parents
    .map(
      (parent) => `<tr>
        <td>${escapeHtml(parent.account)}</td>
        <td>${escapeHtml(parent.notify || strings.none)}</td>
        <td>${escapeHtml(parent.notifyEnabled ? strings.on : strings.off)}</td>
        <td>${escapeHtml(parent.ownView ? strings.on : strings.off)}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.parents)}</h2>
      <table>
        <thead><tr>
          <th>${escapeHtml(strings.account)}</th>
          <th>${escapeHtml(strings.notify)}</th>
          <th>${escapeHtml(strings.notifyEnabled)}</th>
          <th>${escapeHtml(strings.ownView)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(4, strings.noParents)}</tbody>
      </table>
    </section>`;
}

/** The accounts that hold the parent role without being an admin (AP36). */
function renderApprovers(approvers: string[], view: PanelViewState): string {
  const { strings } = view;
  const items = approvers
    .map((id) => `<li>${escapeHtml(id)}</li>`)
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.approvers)}</h2>
      ${items ? `<ul class="list">${items}</ul>` : `<div class="muted">${escapeHtml(strings.noApprovers)}</div>`}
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

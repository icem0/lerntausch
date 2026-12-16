/**
 * The pages of the config panel besides the task page (December 2026).
 *
 * Until December 2026 every section stood below the other on one page. The
 * renderers are the same; the element now shows one page at a time.
 */

import { escapeHtml } from "./card-model";
import { schoolTypeLabel } from "./card-school";
import { fill } from "./panel-labels";
import type {
  PanelChildRow,
  PanelChoreOpsRewardRow,
  PanelLinkRow,
  PanelParentRow,
  PanelRewardRow,
  PanelRuleRow,
} from "./panel-model";
import type { PanelStrings } from "./panel-strings";
import { noteField, parseNote } from "./panel-strings-notes";
import type { PanelViewState } from "./panel-view";

/** How many task questions a rule shows before it says "… and N more". */
const RULE_TASKS_SHOWN = 3;

/** The children of the entry: name, account, class, birth year and school type. */
export function renderChildren(children: PanelChildRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = children
    .map(
      (child) => `<tr>
        <td>${escapeHtml(child.name)}${scoreOf(child)}</td>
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
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.name)}</th>
          <th>${escapeHtml(strings.account)}</th>
          <th>${escapeHtml(strings.grade)}</th>
          <th>${escapeHtml(strings.birthYear)}</th>
          <th>${escapeHtml(strings.schoolType)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(5, strings.noChildren)}</tbody>
      </table></div>
    </section>`;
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
  return `<span class="score"><span class="level">${escapeHtml(level)}</span
    ><span class="points">${escapeHtml(points)}${streak}</span></span>`;
}

/** The rules of the entry: the privilege, its tasks, its budgets and the approval. */
export function renderRules(rules: PanelRuleRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = rules
    .map(
      (rule) => `<tr>
        <td>${escapeHtml(rule.privilege)}</td>
        <td>${escapeHtml(ruleTasks(rule.tasks, view))}</td>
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
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.ruleTasks)}</th>
          <th>${escapeHtml(strings.attempts)}</th>
          <th>${escapeHtml(strings.expiry)}</th>
          <th>${escapeHtml(strings.lockout)}</th>
          <th>${escapeHtml(strings.approval)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(6, strings.noRules)}</tbody>
      </table></div>
    </section>`;
}

/** The tasks of a rule: the first questions and how many more there are. */
function ruleTasks(tasks: string[], view: PanelViewState): string {
  const shown = tasks.slice(0, RULE_TASKS_SHOWN).join(", ");
  const rest = tasks.length - RULE_TASKS_SHOWN;
  return rest > 0 ? `${shown} ${fill(view.strings.more, { count: rest })}` : shown;
}

/** The rewards of the entry: the entity action behind a privilege (AP60). */
export function renderRewards(rewards: PanelRewardRow[], view: PanelViewState): string {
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
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.entity)}</th>
          <th>${escapeHtml(strings.action)}</th>
          <th>${escapeHtml(strings.value)}</th>
          <th>${escapeHtml(strings.revert)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(5, strings.noRewards)}</tbody>
      </table></div>
    </section>`;
}

/** The ChoreOps mappings of the entry: the names ChoreOps knows (AP75). */
export function renderLinks(links: PanelLinkRow[], view: PanelViewState): string {
  const { strings } = view;
  const rows = links
    .map(
      (link) => `<tr>
        <td>${escapeHtml(link.child)}</td>
        <td>${escapeHtml(link.privilege)}</td>
        <td>${escapeHtml(link.user)}</td>
        <td>${escapeHtml(link.reward)}</td>
        <td>${escapeHtml(link.approver || strings.none)}${
          link.parentApprovers ? `<div class="muted small">${escapeHtml(link.parentApprovers)}</div>` : ""
        }</td>
        <td>${escapeHtml(link.cost || strings.none)}</td>
        <td>${escapeHtml(link.bonus || strings.none)}</td>
      </tr>`,
    )
    .join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.choreopsLinks)}</h2>
      <div class="scroll"><table>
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
      </table></div>
    </section>`;
}

/** The ChoreOps rewards of the entry: the privilege they fulfil (AP79). */
export function renderChoreOpsRewards(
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
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.privilege)}</th>
          <th>${escapeHtml(strings.choreopsReward)}</th>
          <th>${escapeHtml(strings.cost)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(3, strings.noChoreOpsRewards)}</tbody>
      </table></div>
    </section>`;
}

/** The parents of the entry: their account, their target and their switches. */
export function renderParents(parents: PanelParentRow[], view: PanelViewState): string {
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
      <div class="scroll"><table>
        <thead><tr>
          <th>${escapeHtml(strings.account)}</th>
          <th>${escapeHtml(strings.notify)}</th>
          <th>${escapeHtml(strings.notifyEnabled)}</th>
          <th>${escapeHtml(strings.ownView)}</th>
        </tr></thead>
        <tbody>${rows || emptyRow(4, strings.noParents)}</tbody>
      </table></div>
    </section>`;
}

/** The accounts that hold the parent role without being an admin (AP36). */
export function renderApprovers(approvers: string[], view: PanelViewState): string {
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
export function renderIssues(issues: string[], view: PanelViewState): string {
  if (!issues.length) return "";
  const { strings } = view;
  const names = new Map(view.resolution.children.map((child) => [child.id, child.name]));
  const items = issues.map((issue) => `<li>${noteHtml(issue, strings, names)}</li>`).join("");
  return `<section class="block">
      <h2>${escapeHtml(strings.repairIssues)}</h2>
      <ul class="notes">${items}</ul>
    </section>`;
}

/**
 * One repair note as a sentence (v0.18.6): the readable text of its key in
 * the language of Home Assistant, the technical text in small print below.
 * A child id at the start of the detail becomes the child's name.
 */
export function noteHtml(note: string, strings: PanelStrings, names: Map<string, string>): string {
  const { key, detail } = parseNote(note);
  const field = noteField(key);
  if (!field) return escapeHtml(note);
  const named = detail.replace(/^[^\s(]+/, (first) => names.get(first) ?? first);
  return `${escapeHtml(fill(strings[field], { detail: named }))}<div class="muted small">${escapeHtml(
    fill(strings.noteTechnical, { detail: note }),
  )}</div>`;
}

/** One row that says that a list is empty. */
function emptyRow(columns: number, text: string): string {
  return `<tr><td colspan="${columns}" class="muted">${escapeHtml(text)}</td></tr>`;
}

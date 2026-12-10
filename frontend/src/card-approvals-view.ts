/**
 * The markup of the parent's waiting answers (AP62).
 *
 * A pure function: it receives the already-resolved approvals and returns the
 * HTML of the section, the way ``card-view.ts`` does for the rest of the card.
 *
 * **Accessibility**: the two buttons are the shared ``button`` of the card --
 * at least 44px tall (WCAG 2.5.8) -- and the outcome of a decision is
 * announced by a screen reader (``role="status"``/``aria-live="polite"``), the
 * way the verdict of the child's answer is.
 */

import type { ApprovalEntry, ApprovalGroup, ApprovalView } from "./card-approvals";
import { type Strings, escapeHtml, formatTime } from "./card-model";

/** Everything the markup of the approvals needs. */
export interface ApprovalsViewState {
  /** The waiting answers of the document -- undefined when the card hides them. */
  approvals?: ApprovalView;
  strings: Strings;
  /** Whether a decision is running: the buttons are disabled meanwhile. */
  busy: boolean;
  /** The announced outcome of the last decision. */
  outcome?: string;
  language?: string;
}

/**
 * Render the section of the waiting answers.
 *
 * Nothing is rendered without a list: a child document carries none, and a
 * card that does not show the approvals says nothing about them either.
 */
export function renderApprovals(state: ApprovalsViewState): string {
  const approvals = state.approvals;
  if (!approvals || !approvals.present) return "";
  const groups = approvals.groups.map((group) => renderGroup(group, state)).join("");
  const empty = groups
    ? ""
    : `<div class="muted">${escapeHtml(state.strings.noApprovals)}</div>`;
  const outcome = state.outcome
    ? `<div class="decision" role="status" aria-live="polite">${escapeHtml(
        state.outcome,
      )}</div>`
    : "";
  return `<div class="approvals">
      <div class="approvals-head">${escapeHtml(state.strings.approvals)}</div>
      ${groups}${empty}${outcome}
    </div>`;
}

/** Render the waiting answers of one child. */
function renderGroup(group: ApprovalGroup, state: ApprovalsViewState): string {
  const name = group.childName || group.childId;
  const entries = group.entries.map((entry) => renderEntry(entry, state)).join("");
  return `<div class="approval-group">
      <div class="approval-child">${escapeHtml(name)}</div>
      ${entries}
    </div>`;
}

/** Render one waiting answer with its two decisions. */
function renderEntry(entry: ApprovalEntry, state: ApprovalsViewState): string {
  const { strings, busy } = state;
  const meta = [`${strings.answer}: ${entry.answer}`];
  if (entry.attempts !== undefined) meta.push(`${strings.attempts} ${entry.attempts}`);
  if (entry.resolvedAt) meta.push(formatTime(entry.resolvedAt, state.language));
  const disabled = busy ? "disabled" : "";
  const challenge = escapeHtml(entry.challengeId);
  // The buttons carry the question in their label: a list of answers with two
  // buttons each would otherwise offer the same name a dozen times.
  const approve = escapeHtml(`${strings.approve}: ${entry.question}`);
  const deny = escapeHtml(`${strings.deny}: ${entry.question}`);
  return `<div class="approval">
      <div class="approval-question">${escapeHtml(entry.question)}</div>
      <div class="approval-meta">${meta
        .map((item) => `<span>${escapeHtml(item)}</span>`)
        .join("")}</div>
      <div class="approval-actions">
        <button data-action="approve" data-challenge="${challenge}" aria-label="${approve}" ${disabled}>${escapeHtml(
          strings.approve,
        )}</button>
        <button class="secondary" data-action="deny" data-challenge="${challenge}" aria-label="${deny}" ${disabled}>${escapeHtml(
          strings.deny,
        )}</button>
      </div>
    </div>`;
}

/**
 * The **card of the parent** -- ``custom:lerntausch-parent-card`` (AP91).
 *
 * The parent card is the surface a parent looks at when they come home: it
 * answers two questions -- *what waits for me?* and *how is it going?* -- and
 * it does that with as few clicks as possible.
 *
 * What it shows:
 *
 * * the **waiting answers**, grouped by child, each with the answer the child
 *   gave and **what the confirmation unlocks**;
 * * the **children** with their level, their points, their streak and the
 *   week behind them, plus the quick actions (a task, the lockout).
 *
 * Two rules shape it:
 *
 * * the card speaks for **every** child -- it needs no selection, because the
 *   parent has to see all of them at once;
 * * an account that is **no parent** gets a sentence instead of an empty
 *   card -- the rights are the backend's, the card only shows what the
 *   document carries.
 */

import { css, html, nothing, type TemplateResult } from "lit";

import type { CardConfig } from "../card-model";
import { subjectLabel } from "../card-subject";
import { navigate } from "../panel-nav";
import { fill } from "../panel-labels";
import { parentCardForm } from "../dashboard/dashboard-config";
import { LernTauschElement, type DashboardApproval } from "../ui/base-element";
import { base, tokens } from "../ui/theme";
import { buildParentView, type ApprovalEntry, type ParentView } from "./parent-view";

/** The type of the card, which doubles as the custom element's tag name. */
export const PARENT_CARD_TYPE = "lerntausch-parent-card";

/** The styles of the parent card. */
const cardStyles = css`
  :host {
    display: block;
  }

  .head {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .name {
    font-size: 1.2rem;
    font-weight: 700;
    color: var(--lt-text);
  }

  .counter {
    display: grid;
    place-items: center;
    min-width: 28px;
    height: 28px;
    padding: 0 8px;
    border-radius: 999px;
    background: var(--lt-primary);
    color: var(--lt-on-primary);
    font-size: 0.9rem;
    font-weight: 700;
  }

  .approvals {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--lt-border);
  }

  .approvals-head {
    font-weight: 700;
    color: var(--lt-text);
  }

  .group {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .group-name {
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--lt-text-muted);
  }

  .approval {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 14px 16px;
    border-radius: var(--lt-radius-small);
    background: var(--lt-surface-alt);
  }

  .question {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--lt-text);
  }

  .meta {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    color: var(--lt-text-muted);
    font-size: 0.85rem;
  }

  .reward {
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--lt-success);
  }

  .actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .children {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--lt-border);
  }

  .child {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 14px 16px;
    border-radius: var(--lt-radius-small);
    background: var(--lt-surface-alt);
  }

  .child-head {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .child-name {
    font-weight: 700;
    color: var(--lt-text);
  }

  .level {
    padding: 2px 10px;
    border-radius: 999px;
    background: var(--lt-primary);
    color: var(--lt-on-primary);
    font-size: 0.8rem;
    font-weight: 700;
  }

  .points,
  .streak {
    color: var(--lt-text-muted);
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;
  }

  .child-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    color: var(--lt-text-muted);
    font-size: 0.85rem;
  }

  .phase {
    padding: 2px 10px;
    border-radius: 999px;
    background: var(--lt-surface);
    font-weight: 600;
  }

  .phase.locked {
    background: color-mix(in srgb, var(--lt-error) 18%, var(--lt-surface));
    color: var(--lt-error);
  }

  .week {
    display: flex;
    align-items: flex-end;
    gap: 4px;
    height: 36px;
  }

  .day {
    flex: 1;
    height: max(8%, var(--lt-day));
    min-height: 4px;
    border-radius: 4px;
    background: linear-gradient(180deg, var(--lt-primary), var(--lt-accent));
  }

  /* Ein Tag ohne Aufgabe ist kein gruener Balken, sondern ein leerer. */
  .day.empty {
    height: 4px;
    background: var(--lt-border);
  }

  .decision {
    padding: 12px 16px;
    border-radius: var(--lt-radius-small);
    background: color-mix(in srgb, var(--lt-success) 16%, var(--lt-surface));
    color: var(--lt-success);
    font-weight: 700;
    text-align: center;
  }

  .confirm {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
    padding: 12px 14px;
    border: 1px solid var(--lt-primary);
    border-radius: var(--lt-radius-small);
    background: color-mix(in srgb, var(--lt-primary) 10%, var(--lt-surface));
    font-weight: 600;
  }
`;

/**
 * The card of the parent.
 *
 * The card reads the same document as the card of the child -- the role of the
 * caller decides what it carries.
 */
export class LernTauschParentCard extends LernTauschElement {
  /** The reactive properties of the card. */
  static properties = {
    ...LernTauschElement.properties,
    _config: { state: true },
    _decision: { state: true },
    _confirmAll: { state: true },
  };

  /** The configuration of the card. */
  private _config: CardConfig = {};

  /** The announced outcome of the last decision. */
  private _decision?: string;

  /** Whether "approve all" waits for a second click. */
  private _confirmAll = false;

  static override styles = [tokens, base, cardStyles];

  /** The card is asked for its configuration by the editor. */
  static getConfigForm(): Record<string, unknown> {
    return parentCardForm();
  }

  protected _onConfig(config: unknown): void {
    const raw = (config || {}) as Record<string, unknown>;
    const title = raw.title;
    this._config = { title: typeof title === "string" ? title : undefined };
  }

  /** The view the card renders. */
  private _view(): ParentView {
    const { phases } = this.text;
    return buildParentView(this._document, phases);
  }

  override render(): TemplateResult {
    const view = this._view();
    if (!view.isParent) {
      return html`
        <ha-card>
          <div class="lt">
            <div class="muted">${this.text.strings.parentOnly}</div>
          </div>
        </ha-card>
      `;
    }
    return html`
      <ha-card>
        <div class="lt">
          ${this._renderHead(view)}
          ${this._renderConfirmAll(view)}
          ${this._renderApprovals(view)}
          ${this._renderChildren(view)}
          ${this._renderDecision()}
          ${this._error
            ? html`<div class="error" role="alert"
                >${this.text.strings.error}: ${this._error}</div
              >`
            : nothing}
        </div>
      </ha-card>
    `;
  }

  /** The head: the title and how many answers wait. */
  private _renderHead(view: ParentView): TemplateResult {
    const { strings } = this.text;
    return html`
      <div class="head">
        <div class="name">${this._config.title || strings.children}</div>
        <span class="counter">${view.pending}</span>
        <span class="grow"></span>
        ${view.pending > 0 && !this._confirmAll
          ? html`<button
              class="secondary"
              ?disabled=${this._busy}
              @click=${() => (this._confirmAll = true)}
            >
              ${strings.approveAll}
            </button>`
          : nothing}
      </div>
    `;
  }

  /** A bulk approval asks once before approving every waiting answer. */
  private _renderConfirmAll(view: ParentView): TemplateResult | typeof nothing {
    if (!this._confirmAll || view.pending <= 0) return nothing;
    const { strings } = this.text;
    return html`
      <div class="confirm" role="alertdialog" aria-live="polite">
        <span>${fill(strings.approveAllConfirm, { count: view.pending })}</span>
        <span class="actions">
          <button ?disabled=${this._busy} @click=${() => void this._approveAll(view)}>
            ${strings.approveAll}
          </button>
          <button class="secondary" ?disabled=${this._busy} @click=${() => (this._confirmAll = false)}>
            ${strings.cancel}
          </button>
        </span>
      </div>
    `;
  }

  /** The waiting answers, grouped by child. */
  private _renderApprovals(view: ParentView): TemplateResult {
    const { strings } = this.text;
    if (!view.groups.length) {
      return html`<div class="muted">${strings.noApprovals}</div>`;
    }
    return html`
      <div class="approvals">
        <div class="approvals-head">${strings.approvals}</div>
        ${view.groups.map(
          (group) => html`
            <div class="group">
              <div class="group-name">${group.childName}</div>
              ${group.entries.map((entry) => this._renderApproval(entry))}
            </div>
          `,
        )}
      </div>
    `;
  }

  /** One waiting answer with its two decisions. */
  private _renderApproval(entry: ApprovalEntry): TemplateResult {
    const { strings } = this.text;
    return html`
      <div class="approval">
        <div class="question">${entry.question}</div>
        <div class="meta">
          <span>${strings.answer}: ${entry.answer}</span>
          ${entry.attempts !== undefined
            ? html`<span>${strings.attempts} ${entry.attempts}</span>`
            : nothing}
          ${entry.resolvedAt
            ? html`<span>${formatTime(entry.resolvedAt)}</span>`
            : nothing}
        </div>
        ${entry.reward
          ? html`<div class="reward">🔓 ${strings.unlockReward}: ${entry.reward}</div>`
          : nothing}
        <div class="actions">
          <button
            ?disabled=${this._busy}
            @click=${() => this._decide(entry.challengeId, true)}
          >
            ${strings.approve}
          </button>
          <button
            class="danger"
            ?disabled=${this._busy}
            @click=${() => this._decide(entry.challengeId, false)}
          >
            ${strings.deny}
          </button>
        </div>
      </div>
    `;
  }

  /** The children with their score and the week behind them. */
  private _renderChildren(view: ParentView): TemplateResult {
    if (!view.children.length) return html``;
    return html`
      <div class="children">
        ${view.children.map((child) => this._renderChild(child))}
        <div class="actions">
          <button class="secondary" @click=${() => this._openExercises()}>
            ${this.text.strings.manageExercises}
          </button>
        </div>
      </div>
    `;
  }

  /** One child in the overview. */
  private _renderChild(child: ParentView["children"][number]): TemplateResult {
    const { strings } = this.text;
    const max = Math.max(1, ...child.week);
    return html`
      <div class="child">
        <div class="child-head">
          <span class="child-name">${child.name}</span>
          <span class="level">${strings.level} ${child.level}</span>
          <span class="points">${child.points} ${strings.points}</span>
          ${child.streak > 0 ? html`<span class="streak">🔥 ${child.streak}</span>` : nothing}
        </div>
        <div class="child-meta">
          <span class="phase ${child.locked ? "locked" : ""}">${child.phaseLabel}</span>
          ${child.goal > 0
            ? html`<span>${strings.today}: ${child.today}/${child.goal}</span>`
            : nothing}
          ${child.exercise
            ? html`<span
                >${child.exercise.name}: ${
                  child.exercise.grade !== null && child.exercise.grade !== undefined
                    ? `${strings.grade} ${child.exercise.grade}`
                    : `${child.exercise.right}/${child.exercise.count} ${strings.exerciseProgress}`
                }</span
              >`
            : nothing}
          ${child.subjects.map(
            (one) => html`<span
              >${subjectLabel(one.subject, this.language())}: ${one.grade.toFixed(2)}</span
            >`,
          )}
        </div>
        ${child.week.length
          ? html`
              <div
                class="week"
                role="img"
                aria-label="${strings.week}: ${child.week.join(" / ")}"
              >
                ${child.week.map(
                  (count) => html`
                    <span
                      class="day ${count ? "" : "empty"}"
                      style="--lt-day: ${Math.round((100 * count) / max)}%"
                      title=${String(count)}
                      aria-hidden="true"
                    ></span>
                  `,
                )}
              </div>
            `
          : nothing}
      </div>
    `;
  }

  /** The announced outcome of the last decision. */
  private _renderDecision(): TemplateResult {
    if (!this._decision) return html``;
    return html`<div class="decision" role="status" aria-live="polite">${this._decision}</div>`;
  }

  /** Decide about one waiting answer. */
  private async _decide(challengeId: string, approve: boolean): Promise<void> {
    const { strings } = this.text;
    await this.run(async () => {
      await this.call({
        type: approve ? "lerntausch/approve_answer" : "lerntausch/deny_answer",
        challenge_id: challengeId,
      });
      this._decision = approve ? strings.approved : strings.denied_answer;
    });
  }

  /**
   * Decide about every waiting answer.
   *
   * The decisions go one after the other, but the card reads the document
   **once** at the end -- a bulk approval must not make the card flicker.
   */
  private async _approveAll(view: ParentView): Promise<void> {
    const entries: ApprovalEntry[] = [];
    for (const group of view.groups) entries.push(...group.entries);
    if (!entries.length) return;
    const hass = this.hass;
    if (!hass) return;
    this._confirmAll = false;
    await this.run(async () => {
      for (const entry of entries) {
        await hass.callWS(
          this.message({
            type: "lerntausch/approve_answer",
            challenge_id: entry.challengeId,
          }),
        );
      }
      this._decision = this.text.strings.approved;
      await this.refresh();
    });
  }

  /** Open the exercises page of the panel. */
  private _openExercises(): void {
    navigate("/lerntausch#exercises");
  }
}

/** The waiting answers of a document (used by the tests). */
export function approvalsOf(document: { pending_approvals?: DashboardApproval[] }): DashboardApproval[] {
  return document.pending_approvals || [];
}

/** Format a timestamp in the language of the browser. */
function formatTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  try {
    return date.toLocaleString(undefined, {
      hour: "2-digit",
      minute: "2-digit",
      day: "2-digit",
      month: "2-digit",
    });
  } catch {
    return date.toLocaleString();
  }
}

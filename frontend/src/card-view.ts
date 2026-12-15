/**
 * Markup of the LernTausch child card.
 *
 * A pure function: it receives the already-resolved view state and returns the
 * shadow-root HTML. Keeping the markup here leaves the element
 * (`lerntausch-cards.ts`) responsible only for the lifecycle, the single
 * subscription and the WebSocket actions.
 *
 * **Accessibility** (AP50): the buttons are at least 44px tall (WCAG 2.5.8),
 * the answer field is a numeric field with a label and no autofill, and the
 * verdict is announced by a screen reader (``role="status"``).
 */

import {
  type ChallengeView,
  type StatusView,
  type Strings,
  escapeHtml,
  formatTime,
} from "./card-model";
import { STYLE } from "./card-style";
import { type ApprovalView } from "./card-approvals";
import { renderApprovals } from "./card-approvals-view";
import { type StatisticsView } from "./card-statistics";
import { renderStatistics } from "./card-statistics-view";
import { schoolTypeLabel } from "./card-school";
import { renderExercise } from "./card-exercise";

/** Everything the card's markup needs; resolved by the element before render. */
export interface CardViewState {
  strings: Strings;
  status?: StatusView;
  challenge?: ChallengeView;
  title?: string;
  childId?: string;
  unlocked: boolean;
  canOffer: boolean;
  verdict?: boolean;
  error?: string;
  busy: boolean;
  draft: string;
  language?: string;
  /** The answers that wait for a confirmation (AP62). */
  approvals?: ApprovalView;
  /** The announced outcome of the last decision (AP62). */
  decision?: string;
  /** The learning statistics of every child (AP20). */
  statistics?: StatisticsView;
}

export function renderBody(view: CardViewState): string {
  const { strings, challenge, busy } = view;
  if (!view.unlocked) {
    return `
      <form data-form="pin">
        <input data-input="pin" type="password" inputmode="numeric" autocomplete="off"
          aria-label="${escapeHtml(strings.pin)}" placeholder="${escapeHtml(strings.pin)}" />
        <button type="submit">${escapeHtml(strings.unlock)}</button>
      </form>`;
  }
  if (!challenge) {
    let body = `<div class="muted">${escapeHtml(strings.noChallenge)}</div>`;
    if (view.canOffer) {
      body += `<button data-action="offer" ${busy ? "disabled" : ""}>${escapeHtml(strings.offer)}</button>`;
    }
    return body;
  }
  let body = challenge.image
    ? `<img class="task-image" src="${escapeHtml(challenge.image)}" alt=""
        style="display:block;max-width:100%;max-height:240px;margin:0 auto 8px;border-radius:8px" />`
    : "";
  body += `<div class="question">${escapeHtml(challenge.question)}</div>`;
  if (challenge.options?.length) {
    const buttons = challenge.options
      .map(
        (option) =>
          `<button class="secondary" data-answer="${escapeHtml(option)}" ${
            busy ? "disabled" : ""
          }>${escapeHtml(option)}</button>`,
      )
      .join("");
    return body + `<div class="options">${buttons}</div>`;
  }
  body += `
    <form data-form="answer">
      <input data-input="answer" inputmode="numeric" autocomplete="off"
        aria-label="${escapeHtml(strings.answer)}" placeholder="${escapeHtml(strings.answer)}"
        value="${escapeHtml(view.draft)}" ${busy ? "disabled" : ""} />
      <button type="submit" ${busy ? "disabled" : ""}>${escapeHtml(strings.submit)}</button>
    </form>`;
  return body;
}

/**
 * The key that decides whether the card has to be rendered again.
 *
 * The **draft is not part of it** (AP50): the answer field is written by the
 * child, and a render that replaces the field would throw away the cursor
 * position and the focus -- very noticeable on a tablet. A render therefore
 * only happens when something *else* changed.
 */
export function renderKey(view: CardViewState): string {
  return JSON.stringify({
    status: view.status,
    challenge: view.challenge,
    verdict: view.verdict,
    error: view.error,
    unlocked: view.unlocked,
    canOffer: view.canOffer,
    busy: view.busy,
    title: view.title,
    childId: view.childId,
    approvals: view.approvals,
    decision: view.decision,
    statistics: view.statistics,
  });
}

/** Render the whole card for one resolved view state. */
export function renderCard(view: CardViewState): string {
  const { strings, status } = view;
  const name = status?.name || view.title || view.childId;
  const phase = status?.phase ? strings.phases[status.phase] || status.phase : "";
  const meta: string[] = [];
  // The entity sends ``null`` for the attempt facts when no challenge is open,
  // so the counts are shown only when both of them are real numbers.
  if (typeof status?.attempts === "number" && typeof status?.maxAttempts === "number") {
    meta.push(`${strings.attempts} ${status.attempts}/${status.maxAttempts}`);
  }
  if (status?.dueAt) meta.push(`${strings.due} ${formatTime(status.dueAt, view.language)}`);

  const verdict =
    view.verdict === undefined
      ? ""
      : `<div class="verdict ${view.verdict ? "ok" : "no"}" role="status" aria-live="polite">${escapeHtml(
          view.verdict ? strings.correct : strings.wrong,
        )}</div>`;
  const locked =
    status?.locked && status.lockedUntil
      ? `<div class="locked">${escapeHtml(strings.locked)} ${escapeHtml(
          formatTime(status.lockedUntil, view.language),
        )}</div>`
      : "";
  const error = view.error
    ? `<div class="error">${escapeHtml(strings.error)}: ${escapeHtml(view.error)}</div>`
    : "";
  const grade =
    status?.grade !== undefined
      ? `<span class="grade">${escapeHtml(strings.grade)} ${status.grade}</span>`
      : "";
  const school =
    status?.schoolType !== undefined
      ? `<span class="school">${escapeHtml(strings.schoolType)} ${escapeHtml(
          schoolTypeLabel(status.schoolType, view.language),
        )}</span>`
      : "";
  // The parent's waiting answers (AP62): they are their own section, and the
  // outcome of a decision is announced inside it. The PIN gate covers them
  // like the rest of the card (AP41) -- a locked card shows nothing.
  const approvals = view.unlocked
    ? renderApprovals({
        approvals: view.approvals,
        strings,
        busy: view.busy,
        outcome: view.decision,
        language: view.language,
      })
    : "";
  const statistics = view.unlocked
    ? renderStatistics(view.statistics, strings, view.language)
    : "";

  return `<style>${STYLE}</style>
    <ha-card>
      <div class="lt">
        <div class="head">
          <div class="who">
            <span class="name">${escapeHtml(name || strings.noChild)}</span>
            ${grade}
            ${school}
          </div>
          <span class="badge ${status?.locked ? "bad" : ""}">${escapeHtml(phase)}</span>
        </div>
        ${meta.length ? `<div class="meta">${meta.map(escapeHtml).join("")}</div>` : ""}
        ${locked}
        ${view.unlocked ? renderExercise(status?.exercise, strings, view.language) : ""}
        ${renderBody(view)}
        ${approvals}
        ${statistics}
        ${verdict}
        ${error}
      </div>
    </ha-card>`;
}
